#!/usr/bin/env python3
"""
Experiment: Lyapunov Drift-Plus-Penalty [O(1/V), O(V)] Pareto Trade-off
Inspired by Hu, Chen, Larsson (2024) [arXiv:2405.12046]
Sweeps control parameter V in [0.01, 1000] to evaluate the Pareto front
between Energy Consumption (preserving battery lifetime) and Queue Backlog (delay).
"""

import sys
import os
import numpy as np
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.lyapunov_semantic_scheduler import LyapunovSemanticScheduler, BundleSemanticItem


def run_experiment():
    print("Running Lyapunov DPP Trade-off Analysis across V values...")
    np.random.seed(42)
    
    v_values = [0.01, 0.1, 0.5, 1.0, 5.0, 10.0, 25.0, 50.0, 100.0, 250.0, 500.0, 1000.0]
    num_slots = 200
    
    tradeoff_results = {
        "V_values": v_values,
        "avg_energy_mj": [],
        "avg_queue_delay": [],
        "avg_utility": [],
        "virtual_queue_Z": []
    }
    
    for V in v_values:
        scheduler = LyapunovSemanticScheduler(feature_dim=5, V_param=V, energy_budget_per_slot=30.0)
        
        # Simulate arrival process and contact slots
        for t in range(num_slots):
            # Arrival: Poisson bundle generation (1-4 bundles per slot)
            num_arrivals = np.random.poisson(lam=2.5)
            for a in range(num_arrivals):
                feat = np.random.randn(5)
                feat = feat / np.linalg.norm(feat)
                size_kb = np.random.uniform(10.0, 50.0)
                tx_energy_mj = size_kb * 0.8 + np.random.uniform(5.0, 15.0)
                item = BundleSemanticItem(f"b_{t}_{a}", feat, size_kb, tx_energy_mj, creation_time=float(t))
                scheduler.enqueue(item)
                
            # Intermittent contact service (opportunity occurs with prob 0.7)
            if np.random.rand() < 0.70:
                channel_cap = np.random.randint(2, 5)
                scheduler.step_contact_slot(current_time=float(t), channel_capacity_bundles=channel_cap)
            else:
                scheduler.step_contact_slot(current_time=float(t), channel_capacity_bundles=0)
                
        # Steady-state statistics (last 100 slots)
        tradeoff_results["avg_energy_mj"].append(float(np.mean(scheduler.history_energies[-100:])))
        tradeoff_results["avg_queue_delay"].append(float(np.mean(scheduler.history_delays[-100:])))
        tradeoff_results["avg_utility"].append(float(np.mean(scheduler.history_utilities[-100:])))
        tradeoff_results["virtual_queue_Z"].append(float(scheduler.Z_virtual_energy))
        
    out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "lyapunov_tradeoff_results.json")
    with open(out_path, "w") as f:
        json.dump(tradeoff_results, f, indent=2)
        
    print(f"Lyapunov Pareto trade-off results saved to: {out_path}")
    print("V = 0.01  -> Delay:", tradeoff_results["avg_queue_delay"][0], "Energy (mJ):", tradeoff_results["avg_energy_mj"][0])
    print("V = 10.0  -> Delay:", tradeoff_results["avg_queue_delay"][5], "Energy (mJ):", tradeoff_results["avg_energy_mj"][5])
    print("V = 1000  -> Delay:", tradeoff_results["avg_queue_delay"][-1], "Energy (mJ):", tradeoff_results["avg_energy_mj"][-1])


if __name__ == "__main__":
    run_experiment()
