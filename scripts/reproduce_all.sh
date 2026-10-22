#!/usr/bin/env bash
set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================================="
echo " Dual-Modal Opportunistic Networking (DM-ON) Master Runner"
echo "=========================================================="

echo "[Step 1] Setting up dependencies..."
bash "${REPO_ROOT}/scripts/setup_environment.sh"

echo "[Step 2] Executing Macro-Scale The ONE Campaign (75 runs)..."
bash "${REPO_ROOT}/scripts/run_the_one_simulations.sh"

echo "[Step 3] Executing Micro-Scale NS-3 PHY Campaign (20 runs)..."
bash "${REPO_ROOT}/scripts/run_ns3_simulations.sh"

echo "[Step 4] Running Statistical Analysis & Plot Generation..."
cd "${REPO_ROOT}/analysis"
python3 analyze_results.py

echo "=========================================================="
echo " All experiments and visualizations successfully reproduced!"
echo " Results available in data/ and plots/."
echo "=========================================================="
