#!/bin/bash
# Load Test Automation Script
# Starts monitoring, runs load tests, collects metrics, generates report

set -e

WORKSPACE="/Users/urjitupadhyay/Desktop/Voive agent"
cd "$WORKSPACE"

echo "============================================================================"
echo "🚀 Voice Agent Load Test Suite"
echo "============================================================================"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
LOCUST_USERS=100
LOCUST_SPAWN_RATE=10
LOCUST_DURATION="5m"
API_HOST="http://localhost:8000"

# Check if API is running
echo -e "\n${YELLOW}📡 Checking if API server is running...${NC}"
if curl -s "${API_HOST}/api/v1/health" > /dev/null 2>&1; then
    echo -e "${GREEN}✅ API server is running${NC}"
else
    echo -e "${RED}❌ API server is not running at ${API_HOST}${NC}"
    echo "Please start the API server first:"
    echo "  cd $WORKSPACE && uvicorn api.app:app --reload"
    exit 1
fi

# Start monitoring (if available)
echo -e "\n${YELLOW}📊 Starting monitoring stack...${NC}"
if [ -f "docker-compose.monitoring.yml" ]; then
    docker-compose -f docker-compose.monitoring.yml up -d
    echo -e "${GREEN}✅ Monitoring stack started${NC}"
else
    echo -e "${YELLOW}⚠️  Monitoring stack not configured (optional)${NC}"
fi

# Run pytest concurrent tests
echo -e "\n${YELLOW}🧪 Running concurrent call tests...${NC}"
python3 -m pytest tests/load/test_concurrent_calls.py -v -s

# Check if Locust is installed
if ! command -v locust &> /dev/null; then
    echo -e "${YELLOW}⚠️  Locust not installed. Installing...${NC}"
    pip3 install locust
fi

# Run Locust load test
echo -e "\n${YELLOW}🔥 Running Locust load test...${NC}"
echo "  Users: $LOCUST_USERS"
echo "  Spawn rate: $LOCUST_SPAWN_RATE users/sec"
echo "  Duration: $LOCUST_DURATION"

locust -f tests/load/locustfile.py \
    --headless \
    --users $LOCUST_USERS \
    --spawn-rate $LOCUST_SPAWN_RATE \
    --run-time $LOCUST_DURATION \
    --host $API_HOST \
    --html load_test_report.html \
    --csv load_test_results

# Collect metrics
echo -e "\n${YELLOW}📈 Collecting metrics...${NC}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RESULTS_DIR="load_test_results_${TIMESTAMP}"
mkdir -p "$RESULTS_DIR"

# Move reports
if [ -f "load_test_report.html" ]; then
    mv load_test_report.html "$RESULTS_DIR/"
    echo -e "${GREEN}✅ HTML report saved${NC}"
fi

if [ -f "load_test_report.json" ]; then
    mv load_test_report.json "$RESULTS_DIR/"
    echo -e "${GREEN}✅ JSON report saved${NC}"
fi

if [ -f "concurrent_test_report.json" ]; then
    mv concurrent_test_report.json "$RESULTS_DIR/"
    echo -e "${GREEN}✅ Concurrent test report saved${NC}"
fi

# Move CSV results
mv load_test_results*.csv "$RESULTS_DIR/" 2>/dev/null || true

# Generate summary report
echo -e "\n${YELLOW}📝 Generating summary report...${NC}"
cat > "$RESULTS_DIR/summary.txt" << EOF
Voice Agent Load Test Summary
Generated: $(date)
================================================================================

Configuration:
- Concurrent Users: $LOCUST_USERS
- Spawn Rate: $LOCUST_SPAWN_RATE users/second
- Duration: $LOCUST_DURATION
- Target API: $API_HOST

SLA Targets:
- Latency P95: < 2000ms
- Cost per Call: < \$0.10
- Success Rate: > 99%

Results:
See detailed reports in this directory:
- load_test_report.html (Locust HTML report)
- load_test_report.json (JSON metrics)
- concurrent_test_report.json (Concurrent test results)
- load_test_results_*.csv (Raw data)

================================================================================
EOF

echo -e "${GREEN}✅ Summary report generated${NC}"

# Display report location
echo ""
echo "============================================================================"
echo -e "${GREEN}✅ Load Test Complete!${NC}"
echo "============================================================================"
echo ""
echo "📊 Results saved to: $RESULTS_DIR/"
echo ""
echo "View reports:"
echo "  HTML Report: open $RESULTS_DIR/load_test_report.html"
echo "  JSON Report: cat $RESULTS_DIR/load_test_report.json"
echo "  Summary: cat $RESULTS_DIR/summary.txt"
echo ""

# Check SLA compliance
echo "🎯 SLA Compliance:"
if [ -f "$RESULTS_DIR/load_test_report.json" ]; then
    python3 -c "
import json
import sys

with open('$RESULTS_DIR/load_test_report.json') as f:
    report = json.load(f)

latency_ok = report.get('latency_p95_ms', 9999) < 2000
cost_ok = report.get('average_cost_usd', 1.0) < 0.10
success_ok = report.get('success_rate', 0) >= 0.99

print(f\"  {'✅' if latency_ok else '❌'} Latency P95: {report.get('latency_p95_ms', 'N/A')}ms\")
print(f\"  {'✅' if cost_ok else '❌'} Cost per Call: \${report.get('average_cost_usd', 'N/A')}\")
print(f\"  {'✅' if success_ok else '❌'} Success Rate: {report.get('success_rate', 'N/A')*100:.2f}%\")

if latency_ok and cost_ok and success_ok:
    print(\"\\n✅ All SLAs PASSED\")
    sys.exit(0)
else:
    print(\"\\n❌ Some SLAs FAILED\")
    sys.exit(1)
"
    SLA_EXIT_CODE=$?
else
    echo "  ⚠️  Could not verify SLAs (report not found)"
    SLA_EXIT_CODE=0
fi

# Cleanup
echo ""
echo "🧹 Cleanup:"
echo "  To stop monitoring: docker-compose -f docker-compose.monitoring.yml down"
echo ""
echo "============================================================================"

exit $SLA_EXIT_CODE
