#!/usr/bin/env bash
# run_tests.sh — One command to run the entire Enterprise Assistant test suite.
#
# Usage:
#   bash tests/run_tests.sh
#
# Prerequisites:
#   - Backend running:  cd backend && uvicorn main:app --reload
#   - Frontend running: cd frontend && npm run dev
#   - Python deps:      pip install -r tests/requirements-test.txt
#   - Playwright:       npx playwright install chromium  (from tests/frontend/)

set -euo pipefail

# ── Colour codes ──────────────────────────────────────────────────────────────
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'  # No colour

echo ""
echo -e "${CYAN}════════════════════════════════════════════════════${NC}"
echo -e "${CYAN}   Enterprise Assistant — Full Automated Test Suite ${NC}"
echo -e "${CYAN}════════════════════════════════════════════════════${NC}"
echo ""

# ── 1. Pre-flight: check backend ─────────────────────────────────────────────
echo -e "${YELLOW}[1/4] Checking backend is reachable...${NC}"
if curl -sf http://localhost:8000/health > /dev/null; then
  echo -e "${GREEN}  ✓  Backend is up on http://localhost:8000${NC}"
else
  echo -e "${RED}  ✗  Backend NOT running.${NC}"
  echo -e "     Start it with:  cd backend && uvicorn main:app --reload"
  exit 1
fi

# ── 2. Pre-flight: check frontend ─────────────────────────────────────────────
echo -e "\n${YELLOW}[2/4] Checking frontend is reachable...${NC}"
if curl -sf http://localhost:5173 > /dev/null; then
  echo -e "${GREEN}  ✓  Frontend is up on http://localhost:5173${NC}"
else
  echo -e "${RED}  ✗  Frontend NOT running.${NC}"
  echo -e "     Start it with:  cd frontend && npm run dev"
  exit 1
fi

# ── 3. Backend tests ──────────────────────────────────────────────────────────
echo -e "\n${YELLOW}[3/4] Running backend tests...${NC}"

cd tests

# 3a — Unit tests (no LLM needed, runs offline)
echo -e "\n${CYAN}  [3a] Unit tests — tools.py (no server/LLM needed)${NC}"
pytest backend/test_tools.py -v --tb=short
UNIT_EXIT=$?

# 3b — Health + validation (fast, no tool calls)
echo -e "\n${CYAN}  [3b] Health & validation tests${NC}"
pytest backend/test_health.py backend/test_validation.py -v --tb=short
FAST_EXIT=$?

# 3c — Ask endpoint (tool calling — LLM required)
echo -e "\n${CYAN}  [3c] Ask endpoint integration tests (tool calling)${NC}"
pytest backend/test_ask_endpoint.py -v --tb=short
ASK_EXIT=$?

# 3d — Memory and session isolation
echo -e "\n${CYAN}  [3d] Memory & session isolation tests${NC}"
pytest backend/test_memory.py -v --tb=short
MEMORY_EXIT=$?

# 3e — Error handling
echo -e "\n${CYAN}  [3e] Error handling tests${NC}"
pytest backend/test_error_handling.py -v --tb=short
ERROR_EXIT=$?

BACKEND_EXIT=$(( UNIT_EXIT + FAST_EXIT + ASK_EXIT + MEMORY_EXIT + ERROR_EXIT ))

# ── 4. Frontend Playwright tests ──────────────────────────────────────────────
echo -e "\n${YELLOW}[4/4] Running frontend Playwright tests...${NC}"
cd frontend
npx playwright test --config=playwright.config.ts
FRONTEND_EXIT=$?
cd ..

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}════════════════════════════════════════════════════${NC}"
echo -e "${CYAN}   TEST SUMMARY                                     ${NC}"
echo -e "${CYAN}════════════════════════════════════════════════════${NC}"

report() {
  local label="$1"
  local code="$2"
  if [ "$code" -eq 0 ]; then
    echo -e "  ${GREEN}✓  ${label} passed${NC}"
  else
    echo -e "  ${RED}✗  ${label} failed (exit ${code})${NC}"
  fi
}

report "Unit tests (tools.py)"              "$UNIT_EXIT"
report "Health & validation tests"          "$FAST_EXIT"
report "Ask endpoint integration tests"     "$ASK_EXIT"
report "Memory & session isolation tests"   "$MEMORY_EXIT"
report "Error handling tests"               "$ERROR_EXIT"
report "Frontend Playwright tests"          "$FRONTEND_EXIT"

echo ""
TOTAL=$(( BACKEND_EXIT + FRONTEND_EXIT ))
if [ "$TOTAL" -eq 0 ]; then
  echo -e "${GREEN}  ALL TESTS PASSED${NC}"
else
  echo -e "${RED}  SOME TESTS FAILED — see output above for details${NC}"
fi
echo ""

exit "$TOTAL"
