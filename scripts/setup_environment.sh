#!/usr/bin/env bash
set -e

echo "=== [1/3] Checking Java Environment ==="
java -version
javac -version

echo "=== [2/3] Checking Python Dependencies ==="
python3 -m pip install -r requirements.txt

echo "=== [3/3] Checking NS-3 Environment ==="
if [ -d "/home/jarvis/ns-3-dev" ]; then
    echo "NS-3 directory found at /home/jarvis/ns-3-dev"
else
    echo "Note: NS-3 directory not detected at /home/jarvis/ns-3-dev. Please update paths in scripts/run_ns3_simulations.sh if needed."
fi

echo "=== Environment Check Completed Successfully ==="
