#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════════════
# Voive Agent - Production Health Check Script
# Validates all critical dependencies and configurations
# ═══════════════════════════════════════════════════════════════════════════

set -euo pipefail

# Configuration
HEALTH_ENDPOINT="${HEALTH_ENDPOINT:-http://localhost:8000/api/v1/health}"
TIMEOUT=10

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Track failures
FAILURES=0

log_pass() {
    echo -e "${GREEN}✓${NC} $1"
}

log_fail() {
    echo -e "${RED}✗${NC} $1"
    FAILURES=$((FAILURES + 1))
}

log_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

log_info() {
    echo "ℹ $1"
}

check_http_endpoint() {
    local url=$1
    local expected_code=${2:-200}
    
    if ! command -v curl &> /dev/null; then
        log_warn "curl not available, skipping HTTP checks"
        return 0
    fi
    
    local response_code
    response_code=$(curl -s -o /dev/null -w "%{http_code}" --max-time "$TIMEOUT" "$url" || echo "000")
    
    if [ "$response_code" = "$expected_code" ]; then
        log_pass "HTTP endpoint $url returned $response_code"
        return 0
    else
        log_fail "HTTP endpoint $url returned $response_code (expected $expected_code)"
        return 1
    fi
}

check_env_var() {
    local var_name=$1
    local required=${2:-true}
    
    if [ -n "${!var_name:-}" ]; then
        # Mask sensitive values
        if [[ "$var_name" =~ (KEY|SECRET|PASSWORD|TOKEN|CERTIFICATE) ]]; then
            log_pass "Environment variable $var_name is set (value masked)"
        else
            log_pass "Environment variable $var_name = ${!var_name}"
        fi
        return 0
    else
        if [ "$required" = true ]; then
            log_fail "Environment variable $var_name is not set"
            return 1
        else
            log_warn "Optional environment variable $var_name is not set"
            return 0
        fi
    fi
}

check_redis_connection() {
    local redis_url=${REDIS_URL:-redis://localhost:6379/0}
    
    log_info "Checking Redis connection..."
    
    if ! command -v redis-cli &> /dev/null; then
        log_warn "redis-cli not available, skipping Redis check"
        return 0
    fi
    
    # Extract host and port from URL
    local host=$(echo "$redis_url" | sed -E 's|redis://([^:]+):.*|\1|')
    local port=$(echo "$redis_url" | sed -E 's|redis://[^:]+:([0-9]+).*|\1|')
    
    if timeout "$TIMEOUT" redis-cli -h "$host" -p "$port" ping > /dev/null 2>&1; then
        log_pass "Redis connection successful"
        return 0
    else
        log_fail "Redis connection failed"
        return 1
    fi
}

check_postgres_connection() {
    local db_url=${DATABASE_URL:-}
    
    if [ -z "$db_url" ]; then
        log_info "DATABASE_URL not set, skipping PostgreSQL check"
        return 0
    fi
    
    log_info "Checking PostgreSQL connection..."
    
    if ! command -v psql &> /dev/null; then
        log_warn "psql not available, skipping PostgreSQL check"
        return 0
    fi
    
    if timeout "$TIMEOUT" psql "$db_url" -c "SELECT 1" > /dev/null 2>&1; then
        log_pass "PostgreSQL connection successful"
        return 0
    else
        log_fail "PostgreSQL connection failed"
        return 1
    fi
}

check_python_imports() {
    log_info "Checking critical Python imports..."
    
    if ! command -v python &> /dev/null && ! command -v python3 &> /dev/null; then
        log_warn "Python not available, skipping import checks"
        return 0
    fi
    
    local python_cmd
    python_cmd=$(command -v python3 || command -v python)
    
    local modules=("fastapi" "langchain" "langgraph" "torch" "numpy")
    
    for module in "${modules[@]}"; do
        if $python_cmd -c "import $module" 2>/dev/null; then
            log_pass "Python module $module is importable"
        else
            log_fail "Python module $module cannot be imported"
        fi
    done
}

# Main health check
main() {
    echo "═══════════════════════════════════════════════════════════════"
    echo "  Voive Agent - Production Health Check"
    echo "═══════════════════════════════════════════════════════════════"
    echo ""
    
    # 1. Check HTTP health endpoint
    log_info "1. Checking API health endpoint..."
    check_http_endpoint "$HEALTH_ENDPOINT"
    echo ""
    
    # 2. Check environment variables
    log_info "2. Checking environment variables..."
    check_env_var "GEMINI_API_KEY" true
    check_env_var "AGORA_APP_ID" false
    check_env_var "AGORA_APP_CERTIFICATE" false
    check_env_var "SARVAM_API_KEY" false
    check_env_var "LLM_PROVIDER" false
    check_env_var "ENVIRONMENT" false
    echo ""
    
    # 3. Check database connections
    log_info "3. Checking database connections..."
    check_redis_connection
    check_postgres_connection
    echo ""
    
    # 4. Check Python environment
    log_info "4. Checking Python environment..."
    check_python_imports
    echo ""
    
    # 5. Summary
    echo "═══════════════════════════════════════════════════════════════"
    if [ $FAILURES -eq 0 ]; then
        echo -e "${GREEN}All health checks passed!${NC}"
        echo "═══════════════════════════════════════════════════════════════"
        exit 0
    else
        echo -e "${RED}$FAILURES health check(s) failed!${NC}"
        echo "═══════════════════════════════════════════════════════════════"
        exit 1
    fi
}

main
