#!/bin/bash

echo "============================================================"
echo "Redis Cache Ablation Study - Quick Test"
echo "============================================================"
echo ""
echo "This will run a quick cache performance test with 10 queries"
echo ""

# Activate virtual environment
source .venv/bin/activate

# Run quick cache ablation study
python evaluation/run_cache_ablation.py --quick

echo ""
echo "============================================================"
echo "Test completed! Check the evaluation folder for results."
echo "============================================================"
