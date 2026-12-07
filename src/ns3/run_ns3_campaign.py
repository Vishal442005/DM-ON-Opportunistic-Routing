#!/usr/bin/env python3
"""
=============================================================================
 NS-3 Physical & MAC Layer Simulation Campaign for DTN Research
 Runs:
   - CLECO (Modal A)
   - SemInfo (Modal B)
   - OPTIMA-R (Model 0 Benchmark)
   - Monolithic (Baseline)
 Across vehicle speeds: 20 km/h, 40 km/h, 60 km/h
 Outputs results to: /home/jarvis/none_network/ns3_experiment_results.csv
 Generates publication plot: /home/jarvis/none_network/plots_real/fig4_ns3_speed_vs_recovery.png
=============================================================================
"""

import subprocess
import shutil
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NS3_DIR = "/home/jarvis/ns-3-dev"
SRC_CC = os.path.join(os.path.dirname(__file__), "scratch", "dtn-crosslayer-wifi.cc")
DST_CC = os.path.join(NS3_DIR, "scratch", "dtn-crosslayer-wifi.cc")
if os.path.exists(SRC_CC) and os.path.exists(os.path.dirname(DST_CC)):
    shutil.copy2(SRC_CC, DST_CC)
    print(f"[SYNC] Copied {SRC_CC} -> {DST_CC}")

CSV_PATH = os.path.join(REPO_ROOT, "data", "ns3_experiment_results.csv")
PLOTS_DIR = os.path.join(REPO_ROOT, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

# Remove old CSV if exists
if os.path.exists(CSV_PATH):
    os.remove(CSV_PATH)

PROTOCOLS = ["CLECO", "SemInfo", "OPTIMA-R", "RFC9171_ReactiveFrag", "RLNC", "Monolithic"]
SPEEDS = [20, 30, 40, 50, 60]

print("=" * 70)
print("  EXECUTING NS-3 PHYSICAL/MAC LAYER EXPERIMENTAL CAMPAIGN")
print("=" * 70)

for proto in PROTOCOLS:
    for spd in SPEEDS:
        cmd = [
            "./ns3", "run",
            f"dtn-crosslayer-wifi --protocol={proto} --speed={spd} --outputFile={CSV_PATH}"
        ]
        print(f"  [RUNNING] NS-3: {proto} at {spd} km/h...")
        res = subprocess.run(cmd, cwd=NS3_DIR, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0:
            for line in res.stdout.strip().split("\n"):
                if "[NS3]" in line:
                    print("   ", line)
        else:
            print(f"   [ERROR] Failed on {proto} at {spd} km/h: {res.stderr}")

print(f"\n[DONE] NS-3 simulation data saved to: {CSV_PATH}")

# Generate Publication Plots from NS-3 Results
df = pd.read_csv(CSV_PATH)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

colors = {
    "CLECO": "#0072B2",                # Deep Blue
    "SemInfo": "#D55E00",              # Vermilion
    "OPTIMA-R": "#009E73",             # Green
    "RFC9171_ReactiveFrag": "#CC79A7", # Purple
    "RLNC": "#E69F00",                 # Amber
    "Monolithic": "#999999"            # Gray
}

# Subplot 1: Vehicle Speed vs. Tier-1 Critical Packet Recovery Ratio
for proto in PROTOCOLS:
    sub = df[df['protocol'] == proto]
    ax1.plot(sub['speedKmh'], sub['tier1CriticalRecovery'], marker='o',
             color=colors[proto], label=proto, linewidth=2.4, markersize=8)

ax1.set_xlabel('Vehicle Velocity (km/h)', fontsize=12, fontweight='bold')
ax1.set_ylabel('Critical Tier Data Recovery (%)', fontsize=12, fontweight='bold')
ax1.set_title('NS-3 PHY/MAC: Critical Data Recovery vs Speed', fontsize=12, fontweight='bold')
ax1.set_ylim(-5, 105)
ax1.grid(True, linestyle='--', alpha=0.5)
ax1.legend(loc='lower left', fontsize=10)

# Subplot 2: Vehicle Speed vs. Wasted Aborted Transmission Ratio
for proto in PROTOCOLS:
    sub = df[df['protocol'] == proto]
    ax2.plot(sub['speedKmh'], sub['abortedTransferWastagePercent'], marker='s',
             color=colors[proto], label=proto, linewidth=2.4, markersize=8)

ax2.set_xlabel('Vehicle Velocity (km/h)', fontsize=12, fontweight='bold')
ax2.set_ylabel('Aborted Transfer Wastage (%)', fontsize=12, fontweight='bold')
ax2.set_title('NS-3 PHY/MAC: Airtime Wastage under Fleeting Contacts', fontsize=12, fontweight='bold')
ax2.set_ylim(-5, 105)
ax2.grid(True, linestyle='--', alpha=0.5)
ax2.legend(loc='upper left', fontsize=10)

plt.tight_layout()
out_plot = os.path.join(PLOTS_DIR, "fig4_ns3_speed_vs_recovery.png")
plt.savefig(out_plot, dpi=300)
plt.close()

print(f"[PLOT] NS-3 validation plot saved to: {out_plot}")
