#!/usr/bin/env bash
set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS3_DIR="/home/jarvis/ns-3-dev"

echo "=== Deploying NS-3 C++ Scenario ==="
cp "${REPO_ROOT}/src/ns3/scratch/dtn-crosslayer-wifi.cc" "${NS3_DIR}/scratch/"

echo "=== Building NS-3 Target ==="
cd "${NS3_DIR}"
./ns3 build dtn-crosslayer-wifi

echo "=== Executing 20-Run Physical Doppler Campaign ==="
python3 run_ns3_campaign.py

echo "=== Copying Updated NS-3 CSV Results ==="
cp "${NS3_DIR}/ns3_experiment_results.csv" "${REPO_ROOT}/data/"
echo "NS-3 simulation campaign completed successfully."
