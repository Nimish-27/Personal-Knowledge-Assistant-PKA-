#!/bin/bash

echo "============================================================"
echo "Comprehensive Ablation Study - Quick Test"
echo "============================================================"
echo ""
echo "This will run a quick test with 5 test cases across"
echo "all 40+ configurations (~10-15 minutes)"
echo ""
read -p "Press Enter to continue..."

# Activate virtual environment
source .venv/bin/activate

# Run comprehensive ablation study
python evaluation/run_comprehensive_ablation.py --quick

echo ""
echo "============================================================"
echo "Test completed! Check the evaluation folder for results:"
echo "- comprehensive_ablation_*.json (full results)"
echo "- comprehensive_ablation_*.csv (summary spreadsheet)"
echo "============================================================"
