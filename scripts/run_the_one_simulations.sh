#!/usr/bin/env bash
set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
THE_ONE_DIR="/home/jarvis/the-one-1.6.0"

echo "=== Deploying Java Routers into The ONE Simulator ==="
cp "${REPO_ROOT}/src/the-one/routing/"*.java "${THE_ONE_DIR}/routing/"
cp "${REPO_ROOT}/src/the-one/routing/maxprop/MeetingProbabilitySet.java" "${THE_ONE_DIR}/routing/maxprop/"

echo "=== Compiling Java Classes ==="
cd "${THE_ONE_DIR}"
./compile.sh

echo "=== Executing 75-Run Macro-Scale Simulation Campaign ==="
python3 run_dual_modal_research.py

echo "=== Copying Updated Results ==="
cp "${THE_ONE_DIR}/real_experiment_results.json" "${REPO_ROOT}/data/"
echo "Macro simulation campaign completed successfully."
