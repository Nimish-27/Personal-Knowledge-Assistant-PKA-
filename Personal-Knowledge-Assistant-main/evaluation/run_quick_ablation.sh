#!/bin/bash

# Quick Ablation Study Runner
# Simplified script to run ablation study with common options

echo "🔬 Personal Knowledge Assistant - Ablation Study"
echo "================================================"
echo ""

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Warning: No virtual environment detected"
    echo "   Consider activating your venv first"
    echo ""
fi

# Check if test dataset exists
if [ ! -f "evaluation/test_dataset.json" ]; then
    echo "❌ Error: evaluation/test_dataset.json not found"
    echo "   Please ensure test dataset exists"
    exit 1
fi

# Parse arguments
QUICK_MODE=false
SUBSET=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --quick|-q)
            QUICK_MODE=true
            shift
            ;;
        --subset)
            SUBSET="--subset $2"
            shift 2
            ;;
        --help|-h)
            echo "Usage: ./run_quick_ablation.sh [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --quick, -q         Quick mode (5 test cases)"
            echo "  --subset N          Use N test cases"
            echo "  --help, -h          Show this help"
            echo ""
            echo "Examples:"
            echo "  ./run_quick_ablation.sh --quick"
            echo "  ./run_quick_ablation.sh --subset 10"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Build command
CMD="python evaluation/run_ablation_study.py"

if [ "$QUICK_MODE" = true ]; then
    CMD="$CMD --quick"
    echo "🚀 Running in QUICK mode (5 test cases)"
elif [ -n "$SUBSET" ]; then
    CMD="$CMD $SUBSET"
    echo "🚀 Running with custom subset"
else
    echo "🚀 Running FULL ablation study (all test cases)"
fi

echo ""
echo "This will test ~20 configurations and may take some time..."
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Starting ablation study..."
    echo ""
    
    # Run the study
    $CMD
    
    EXITCODE=$?
    
    if [ $EXITCODE -eq 0 ]; then
        echo ""
        echo "✅ Ablation study completed successfully!"
        echo ""
        echo "Next steps:"
        echo "  1. Find your results: evaluation/ablation_study_*.json"
        echo "  2. Analyze results: python evaluation/analyze_ablation.py <results_file>"
        echo "  3. Export to CSV: python evaluation/analyze_ablation.py <results_file> --csv"
        echo ""
    else
        echo ""
        echo "❌ Ablation study failed with exit code: $EXITCODE"
        echo ""
    fi
else
    echo ""
    echo "Aborted."
fi
