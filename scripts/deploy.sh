#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════════════
# Voive Agent - Production Deployment Script
# One-command deployment to Kubernetes with validation and rollback
# ═══════════════════════════════════════════════════════════════════════════

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
IMAGE_NAME="voive-agent"
IMAGE_TAG="${IMAGE_TAG:-latest}"
NAMESPACE="${NAMESPACE:-default}"
REGISTRY=""
SKIP_BUILD=false
SKIP_PUSH=false
DRY_RUN=false

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

usage() {
    cat <<EOF
Usage: $0 [OPTIONS]

Deploy Voive Agent to Kubernetes

OPTIONS:
    --registry REGISTRY     Container registry (e.g., docker.io/myuser, gcr.io/myproject)
    --tag TAG              Image tag (default: latest)
    --namespace NS         Kubernetes namespace (default: default)
    --skip-build           Skip Docker image build
    --skip-push            Skip Docker image push
    --dry-run              Print commands without executing
    -h, --help             Show this help message

EXAMPLES:
    # Local deployment (minikube/kind)
    $0 --skip-push

    # Deploy to Docker Hub
    $0 --registry docker.io/myusername

    # Deploy to GCR
    $0 --registry gcr.io/my-project --tag v1.0.0

    # Deploy to AWS ECR
    $0 --registry 123456789.dkr.ecr.us-east-1.amazonaws.com/voive-agent

EOF
    exit 0
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    local missing_tools=()
    
    if ! command -v docker &> /dev/null; then
        missing_tools+=("docker")
    fi
    
    if ! command -v kubectl &> /dev/null; then
        missing_tools+=("kubectl")
    fi
    
    if [ ${#missing_tools[@]} -ne 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        log_info "Please install missing tools and try again"
        exit 1
    fi
    
    # Check kubectl connection
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        log_info "Make sure kubectl is configured correctly"
        exit 1
    fi
    
    log_success "All prerequisites satisfied"
}

build_image() {
    if [ "$SKIP_BUILD" = true ]; then
        log_info "Skipping image build"
        return 0
    fi
    
    log_info "Building Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"
    
    cd "$PROJECT_ROOT"
    
    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -f Dockerfile ."
        return 0
    fi
    
    if docker build -t "${IMAGE_NAME}:${IMAGE_TAG}" -f Dockerfile .; then
        log_success "Image built successfully"
    else
        log_error "Image build failed"
        exit 1
    fi
}

tag_and_push_image() {
    if [ "$SKIP_PUSH" = true ] || [ -z "$REGISTRY" ]; then
        log_info "Skipping image push (local deployment)"
        return 0
    fi
    
    local full_image="${REGISTRY}/${IMAGE_NAME}:${IMAGE_TAG}"
    
    log_info "Tagging image: ${full_image}"
    
    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${full_image}"
        log_info "[DRY RUN] docker push ${full_image}"
        return 0
    fi
    
    if ! docker tag "${IMAGE_NAME}:${IMAGE_TAG}" "${full_image}"; then
        log_error "Failed to tag image"
        exit 1
    fi
    
    log_info "Pushing image to registry..."
    if docker push "${full_image}"; then
        log_success "Image pushed successfully"
    else
        log_error "Failed to push image"
        exit 1
    fi
}

apply_manifests() {
    log_info "Applying Kubernetes manifests to namespace: ${NAMESPACE}"
    
    cd "$PROJECT_ROOT"
    
    # Create namespace if it doesn't exist
    if [ "$DRY_RUN" = false ]; then
        kubectl create namespace "$NAMESPACE" 2>/dev/null || true
    fi
    
    # Update image in deployment if using registry
    local image_to_use="${IMAGE_NAME}:${IMAGE_TAG}"
    if [ -n "$REGISTRY" ]; then
        image_to_use="${REGISTRY}/${IMAGE_NAME}:${IMAGE_TAG}"
    fi
    
    # Apply in order: ConfigMap → Secrets → Deployment → Service → Ingress
    local manifests=(
        "k8s/configmap.yaml"
        "k8s/deployment.yaml"
        "k8s/service.yaml"
        "k8s/ingress.yaml"
    )
    
    for manifest in "${manifests[@]}"; do
        if [ ! -f "$manifest" ]; then
            log_warn "Manifest not found: $manifest"
            continue
        fi
        
        log_info "Applying $manifest..."
        
        if [ "$DRY_RUN" = true ]; then
            log_info "[DRY RUN] kubectl apply -f $manifest -n $NAMESPACE"
        else
            # Temporarily replace image in deployment
            if [[ "$manifest" == *"deployment.yaml" ]]; then
                kubectl apply -f "$manifest" -n "$NAMESPACE" || {
                    log_error "Failed to apply $manifest"
                    exit 1
                }
                # Update image
                kubectl set image deployment/voive-agent voive-agent="$image_to_use" -n "$NAMESPACE"
            else
                kubectl apply -f "$manifest" -n "$NAMESPACE" || {
                    log_error "Failed to apply $manifest"
                    exit 1
                }
            fi
        fi
    done
    
    log_success "Manifests applied successfully"
}

wait_for_rollout() {
    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] Waiting for rollout..."
        return 0
    fi
    
    log_info "Waiting for deployment to complete..."
    
    if kubectl rollout status deployment/voive-agent -n "$NAMESPACE" --timeout=5m; then
        log_success "Deployment rolled out successfully"
    else
        log_error "Deployment rollout failed"
        log_info "Rolling back to previous version..."
        kubectl rollout undo deployment/voive-agent -n "$NAMESPACE"
        exit 1
    fi
}

run_smoke_tests() {
    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] Running smoke tests..."
        return 0
    fi
    
    log_info "Running smoke tests..."
    
    # Get service endpoint
    local service_ip
    service_ip=$(kubectl get svc voive-agent -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "")
    
    if [ -z "$service_ip" ]; then
        log_warn "LoadBalancer IP not yet assigned, using port-forward for testing"
        kubectl port-forward -n "$NAMESPACE" svc/voive-agent 8000:80 &
        local port_forward_pid=$!
        sleep 3
        service_ip="localhost:8000"
        trap "kill $port_forward_pid 2>/dev/null || true" EXIT
    else
        service_ip="$service_ip:80"
    fi
    
    # Test health endpoint
    log_info "Testing health endpoint: http://${service_ip}/api/v1/health"
    
    local max_retries=5
    local retry=0
    
    while [ $retry -lt $max_retries ]; do
        if curl -sf "http://${service_ip}/api/v1/health" > /dev/null; then
            log_success "Health check passed"
            break
        else
            retry=$((retry + 1))
            if [ $retry -lt $max_retries ]; then
                log_warn "Health check failed, retrying ($retry/$max_retries)..."
                sleep 5
            else
                log_error "Health check failed after $max_retries attempts"
                log_info "To rollback: kubectl rollout undo deployment/voive-agent -n $NAMESPACE"
                exit 1
            fi
        fi
    done
}

show_deployment_info() {
    log_info "Deployment Information:"
    echo ""
    echo "Namespace:   $NAMESPACE"
    echo "Image:       ${REGISTRY:+$REGISTRY/}${IMAGE_NAME}:${IMAGE_TAG}"
    echo ""
    
    if [ "$DRY_RUN" = false ]; then
        log_info "Getting service details..."
        kubectl get svc voive-agent -n "$NAMESPACE" || true
        echo ""
        
        log_info "Getting pod status..."
        kubectl get pods -n "$NAMESPACE" -l app=voive-agent || true
        echo ""
        
        log_success "Deployment complete!"
        echo ""
        echo "Next steps:"
        echo "  • Monitor pods: kubectl get pods -n $NAMESPACE -l app=voive-agent -w"
        echo "  • View logs: kubectl logs -n $NAMESPACE -l app=voive-agent -f"
        echo "  • Scale: kubectl scale deployment/voive-agent --replicas=5 -n $NAMESPACE"
        echo "  • Rollback: kubectl rollout undo deployment/voive-agent -n $NAMESPACE"
    fi
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --registry)
            REGISTRY="$2"
            shift 2
            ;;
        --tag)
            IMAGE_TAG="$2"
            shift 2
            ;;
        --namespace)
            NAMESPACE="$2"
            shift 2
            ;;
        --skip-build)
            SKIP_BUILD=true
            shift
            ;;
        --skip-push)
            SKIP_PUSH=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        -h|--help)
            usage
            ;;
        *)
            log_error "Unknown option: $1"
            usage
            ;;
    esac
done

# Main execution
main() {
    log_info "═══════════════════════════════════════════════════════════════"
    log_info "  Voive Agent - Production Deployment"
    log_info "═══════════════════════════════════════════════════════════════"
    echo ""
    
    check_prerequisites
    build_image
    tag_and_push_image
    apply_manifests
    wait_for_rollout
    run_smoke_tests
    show_deployment_info
}

main
