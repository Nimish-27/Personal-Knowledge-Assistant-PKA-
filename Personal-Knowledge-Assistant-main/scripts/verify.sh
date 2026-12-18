#!/bin/bash

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "           PERSONAL KNOWLEDGE ASSISTANT"
echo "             Verification & Test Report"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check FastAPI health
echo " FastAPI Backend:"
HEALTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/)
if [ "$HEALTH_STATUS" = "200" ]; then
    echo "    Running on http://localhost:8000"
    echo "    API Docs: http://localhost:8000/docs"
else
    echo "    Not running (start with: ./start.sh)"
fi

echo ""

echo " Authentication:"
AUTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/status)
if [ "$AUTH_STATUS" = "401" ]; then
    echo "    Protected API routes require a signed-in account"
else
    echo "    Unexpected status from protected API: $AUTH_STATUS"
fi

CONFIG_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/auth/config)
if [ "$CONFIG_STATUS" = "200" ]; then
    echo "    Public auth configuration endpoint is reachable"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "                    SYSTEM STATUS "
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "    Access Points:"
echo "      • API: http://localhost:8000"
echo "      • Docs: http://localhost:8000/docs"
echo "      • Frontend: http://localhost:3000 (if running)"
echo ""
echo "   📁 Files:"
echo "      • Uploads and indexes are stored per account"
echo ""
echo "   🎯 Quick Commands:"
echo "      • Start Backend: ./start.sh"
echo "      • Start Frontend: cd frontend && ./start-frontend.sh"
echo "      • Stop All: ./stop.sh"
echo "      • View Logs: tail -f api.log"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
