"""
=============================================================================
  LT Code Comparison Experiments
  GradLT vs Standard LT — NONE Network Research
=============================================================================

Runs Monte Carlo experiments comparing:
  1. Standard LT (RSD baseline)
  2. Novel GradLT (our contribution)

Metrics:
  - Decoding success rate vs overhead ratio (received/k)
  - Average overhead needed for 99% success
  - Tier-wise recovery rates (GradLT)
  - Decoding time comparison

Usage:
  python lt_experiment.py
  
Output:
  - lt_results.json  — raw results
  - plots/           — all comparison plots (PNG)
"""

import json
import time
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')   # non-interactive backend for VS Code
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from concurrent.futures import ProcessPoolExecutor, as_completed

from lt_standard import LTEncoder, LTDecoder
from lt_gradlt import GradLTEncoder, GradLTDecoder


# ============================================================================
# Experiment Configuration
# ============================================================================

N_TRIALS       = 500        # Monte Carlo trials per (k, overhead) point
K_VALUES       = [20, 50, 100, 200]  # Source symbol counts to test
OVERHEAD_RANGE = np.arange(1.00, 1.20, 0.01)  # overhead = received / k
SYMBOL_SIZE    = 64         # Bytes per symbol (small for fast experiments)
PACKET_LOSS_RATES = [0.0, 0.05, 0.10, 0.20]  # Simulate lossy channels

OUTPUT_DIR = "plots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

COLORS = {
    "GradLT":   "#4CAF50",   # Green  — our novel method
    "Standard": "#F44336",   # Red    — baseline
}


# ============================================================================
# Single Trial Runner
# ============================================================================

def run_single_trial_standard(k: int, n_received: int, symbol_size: int,
                               loss_rate: float, trial_id: int) -> bool:
    """Run one Standard LT trial. Returns True if decoding succeeded."""
    try:
        # Generate random data
        rng = np.random.default_rng(trial_id)
        data = bytes(rng.integers(0, 256, k * symbol_size, dtype=np.uint8))

        encoder = LTEncoder(k, symbol_size)
        n_send = int(n_received / (1 - loss_rate + 1e-9)) + 5
        symbols = encoder.encode(data)
        packets = [encoder.encode_packet(symbols, pid) for pid in range(n_send)]

        # Simulate packet loss
        received = []
        for p in packets:
            if np.random.random() > loss_rate:
                received.append(p)
            if len(received) >= n_received:
                break

        if len(received) < k:
            return False

        decoder = LTDecoder(k, symbol_size)
        for p in received:
            decoder.add_packet(p)
        result = decoder.decode()
        return result is not None and result[:len(data)] == data[:len(data)]
    except Exception:
        return False


def run_single_trial_gradlt(k: int, n_received: int, symbol_size: int,
                             loss_rate: float, trial_id: int) -> dict:
    """Run one GradLT trial. Returns dict with success + tier stats."""
    try:
        rng = np.random.default_rng(trial_id)
        data = bytes(rng.integers(0, 256, k * symbol_size, dtype=np.uint8))

        encoder = GradLTEncoder(k, symbol_size)
        n_send = int(n_received / (1 - loss_rate + 1e-9)) + 5
        packets = encoder.encode_stream(data, n_send)

        received = []
        for p in packets:
            if np.random.random() > loss_rate:
                received.append(p)
            if len(received) >= n_received:
                break

        if len(received) < k:
            return {"success": False, "tier_stats": {}}

        decoder = GradLTDecoder(k, symbol_size)
        for p in received:
            decoder.add_packet(p)
        result = decoder.decode()
        success = result is not None and result[:len(data)] == data[:len(data)]
        tier_stats = decoder.get_tier_recovery_stats()
        return {"success": success, "tier_stats": tier_stats}
    except Exception:
        return {"success": False, "tier_stats": {}}


# ============================================================================
# Main Experiment Loops
# ============================================================================

def experiment_overhead_vs_success(k: int, loss_rate: float = 0.0) -> dict:
    """
    For a given k, sweep overhead ratio and measure decoding success rate.
    
    Returns dict with keys: "overhead_ratios", "gradlt_rates", "standard_rates"
    """
    print(f"\n[Experiment] k={k}, loss_rate={loss_rate:.0%}")

    gradlt_rates   = []
    standard_rates = []

    for overhead in OVERHEAD_RANGE:
        n_received = int(overhead * k)
        grad_success = 0
        std_success  = 0

        for trial_id in range(N_TRIALS):
            # Standard LT
            if run_single_trial_standard(k, n_received, SYMBOL_SIZE, loss_rate, trial_id):
                std_success += 1
            # GradLT
            result = run_single_trial_gradlt(k, n_received, SYMBOL_SIZE, loss_rate, trial_id)
            if result["success"]:
                grad_success += 1

        gradlt_rates.append(grad_success / N_TRIALS)
        standard_rates.append(std_success / N_TRIALS)

        print(f"  Overhead {overhead:.2f}x: GradLT={grad_success/N_TRIALS:.3f}  "
              f"Standard={std_success/N_TRIALS:.3f}")

    return {
        "k": k,
        "loss_rate": loss_rate,
        "overhead_ratios": list(OVERHEAD_RANGE),
        "gradlt_rates":    gradlt_rates,
        "standard_rates":  standard_rates,
    }


def experiment_tier_recovery(k: int = 100, overhead: float = 1.02) -> dict:
    """
    Analyze per-tier recovery rate at fixed overhead.
    Shows that GradLT preferentially recovers critical symbols first.
    """
    print(f"\n[Tier Recovery] k={k}, overhead={overhead:.2f}x")
    n_received = int(overhead * k)

    tier_stats_agg = {
        "critical_rate":  [],
        "standard_rate":  [],
        "redundant_rate": [],
        "overall_rate":   [],
    }

    for trial_id in range(N_TRIALS):
        result = run_single_trial_gradlt(k, n_received, SYMBOL_SIZE, 0.0, trial_id)
        stats = result.get("tier_stats", {})
        for key in tier_stats_agg:
            tier_stats_agg[key].append(stats.get(key, 0.0))

    return {
        "k": k,
        "overhead": overhead,
        "mean_critical_rate":  float(np.mean(tier_stats_agg["critical_rate"])),
        "mean_standard_rate":  float(np.mean(tier_stats_agg["standard_rate"])),
        "mean_redundant_rate": float(np.mean(tier_stats_agg["redundant_rate"])),
        "mean_overall_rate":   float(np.mean(tier_stats_agg["overall_rate"])),
    }


def compute_overhead_for_target(success_rates: list, overhead_ratios: list,
                                 target: float = 0.99) -> float:
    """Find minimum overhead ratio that achieves target success rate."""
    for i, rate in enumerate(success_rates):
        if rate >= target:
            return overhead_ratios[i]
    return float('inf')


# ============================================================================
# Plotting
# ============================================================================

def plot_overhead_vs_success(results: list):
    """Plot decoding success rate vs overhead ratio for all k values."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("GradLT vs Standard LT — Decoding Success Rate vs Overhead Ratio\n"
                 "(NONE Network Research — Novel LT Code Comparison)",
                 fontsize=14, fontweight='bold')

    for ax, r in zip(axes.flat, results):
        k = r["k"]
        ax.plot(r["overhead_ratios"], r["gradlt_rates"],
                color=COLORS["GradLT"], linewidth=2.5, marker='o', markersize=4,
                label=f"GradLT (Novel)")
        ax.plot(r["overhead_ratios"], r["standard_rates"],
                color=COLORS["Standard"], linewidth=2.5, marker='s', markersize=4,
                linestyle='--', label="Standard LT (RSD)")

        # Mark 99% threshold
        ax.axhline(0.99, color='gray', linestyle=':', linewidth=1.5, label='99% threshold')

        # Find crossover points
        grad_oh  = compute_overhead_for_target(r["gradlt_rates"],   r["overhead_ratios"])
        std_oh   = compute_overhead_for_target(r["standard_rates"],  r["overhead_ratios"])
        if grad_oh < float('inf'):
            ax.axvline(grad_oh, color=COLORS["GradLT"], linestyle='-.', alpha=0.6)
        if std_oh < float('inf'):
            ax.axvline(std_oh, color=COLORS["Standard"], linestyle='-.', alpha=0.6)

        ax.set_title(f"k = {k} source symbols", fontweight='bold')
        ax.set_xlabel("Overhead Ratio (received / k)")
        ax.set_ylabel("Decoding Success Rate")
        ax.set_ylim(-0.05, 1.05)
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1))

        # Annotation
        if grad_oh < float('inf') and std_oh < float('inf'):
            saving = (std_oh - grad_oh) / std_oh * 100
            ax.text(0.97, 0.15, f"GradLT saves {saving:.1f}%\nless overhead",
                    transform=ax.transAxes, ha='right', fontsize=8,
                    bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.5))

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "overhead_vs_success.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {path}")
    plt.close()


def plot_tier_recovery(tier_results: list):
    """Plot per-tier recovery rate comparison."""
    fig, ax = plt.subplots(figsize=(10, 6))

    overheads = [r["overhead"] for r in tier_results]
    crit_rates = [r["mean_critical_rate"]  for r in tier_results]
    std_rates  = [r["mean_standard_rate"]  for r in tier_results]
    red_rates  = [r["mean_redundant_rate"] for r in tier_results]
    overall    = [r["mean_overall_rate"]   for r in tier_results]

    ax.plot(overheads, crit_rates, color='#2196F3', lw=2.5, marker='D',
            label='Critical Tier (top 20%)', zorder=3)
    ax.plot(overheads, std_rates,  color='#FF9800', lw=2.5, marker='o',
            label='Standard Tier (middle 60%)', zorder=2)
    ax.plot(overheads, red_rates,  color='#9C27B0', lw=2.5, marker='s',
            label='Redundant Tier (bottom 20%)', zorder=1)
    ax.plot(overheads, overall,    color='#4CAF50', lw=2.5, marker='^',
            linestyle='--', label='Overall Recovery', zorder=4)

    ax.set_title("GradLT — Per-Tier Symbol Recovery Rate\n"
                 "(Critical symbols decoded first — novel DTN fidelity guarantee)",
                 fontweight='bold')
    ax.set_xlabel("Overhead Ratio (received / k)")
    ax.set_ylabel("Symbol Recovery Rate")
    ax.set_ylim(-0.05, 1.05)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1))
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)

    path = os.path.join(OUTPUT_DIR, "tier_recovery.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {path}")
    plt.close()


def plot_overhead_bar_chart(results: list):
    """Bar chart: Minimum overhead for 99% success across k values."""
    k_vals   = [r["k"] for r in results]
    grad_ohs = [compute_overhead_for_target(r["gradlt_rates"],   r["overhead_ratios"]) for r in results]
    std_ohs  = [compute_overhead_for_target(r["standard_rates"],  r["overhead_ratios"]) for r in results]

    x = np.arange(len(k_vals))
    width = 0.35
    fig, ax = plt.subplots(figsize=(10, 6))

    bars1 = ax.bar(x - width/2, std_ohs,  width, label='Standard LT',
                   color=COLORS["Standard"], edgecolor='black', linewidth=0.8)
    bars2 = ax.bar(x + width/2, grad_ohs, width, label='GradLT (Novel)',
                   color=COLORS["GradLT"], edgecolor='black', linewidth=0.8)

    for bar in bars1:
        v = bar.get_height()
        if v < float('inf'):
            ax.text(bar.get_x() + bar.get_width()/2, v + 0.001, f'{v:.3f}',
                    ha='center', va='bottom', fontsize=9)

    for bar in bars2:
        v = bar.get_height()
        if v < float('inf'):
            ax.text(bar.get_x() + bar.get_width()/2, v + 0.001, f'{v:.3f}',
                    ha='center', va='bottom', fontsize=9, color='darkgreen',
                    fontweight='bold')

    ax.set_title("Minimum Overhead for 99% Decoding Success\n"
                 "GradLT vs Standard LT — Lower is Better",
                 fontweight='bold')
    ax.set_xlabel("Source Symbols (k)")
    ax.set_ylabel("Overhead Ratio (received / k)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"k={k}" for k in k_vals])
    ax.legend(fontsize=11)
    ax.grid(True, axis='y', alpha=0.3)
    ax.set_ylim(1.0, 1.25)

    path = os.path.join(OUTPUT_DIR, "overhead_bar.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {path}")
    plt.close()


def plot_loss_robustness(k: int = 100):
    """Plot success rate vs overhead at different packet loss rates."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Loss Robustness Comparison (k={k})\n"
                 "GradLT vs Standard LT under Varying Packet Loss", fontweight='bold')

    ax_grad, ax_std = axes

    for loss in PACKET_LOSS_RATES:
        r = experiment_overhead_vs_success(k, loss_rate=loss)
        label = f"Loss={loss:.0%}"
        ax_grad.plot(r["overhead_ratios"], r["gradlt_rates"],   lw=2, label=label)
        ax_std.plot(r["overhead_ratios"],  r["standard_rates"], lw=2, linestyle='--', label=label)

    for ax, title in zip([ax_grad, ax_std], ["GradLT (Novel)", "Standard LT (Baseline)"]):
        ax.set_title(title, fontweight='bold')
        ax.set_xlabel("Overhead Ratio")
        ax.set_ylabel("Decoding Success Rate")
        ax.set_ylim(-0.05, 1.05)
        ax.axhline(0.99, color='gray', linestyle=':', lw=1.5)
        ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1))
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "loss_robustness.png")
    plt.savefig(path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {path}")
    plt.close()
    return r


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  NONE Network — LT Code Comparison Experiment")
    print("  GradLT (Novel) vs Standard LT (Baseline RSD)")
    print("=" * 60)

    all_results = []

    # --- Experiment 1: Overhead vs Success for k=20,50,100,200 ---
    print("\n[Phase 1] Overhead vs Success Rate...")
    for k in K_VALUES:
        r = experiment_overhead_vs_success(k, loss_rate=0.0)
        all_results.append(r)

    # --- Experiment 2: Tier Recovery Analysis ---
    print("\n[Phase 2] Tier Recovery Analysis...")
    tier_results = []
    for overhead in np.arange(1.00, 1.12, 0.02):
        tr = experiment_tier_recovery(k=100, overhead=float(overhead))
        tier_results.append(tr)
        print(f"  Overhead {overhead:.2f}x — Critical: {tr['mean_critical_rate']:.3f}  "
              f"Standard: {tr['mean_standard_rate']:.3f}  "
              f"Redundant: {tr['mean_redundant_rate']:.3f}")

    # --- Experiment 3: Loss Robustness ---
    print("\n[Phase 3] Loss Robustness...")
    plot_loss_robustness(k=100)

    # --- Save raw results ---
    results_data = {
        "overhead_experiments": all_results,
        "tier_recovery":        tier_results,
    }
    with open("lt_results.json", "w") as f:
        json.dump(results_data, f, indent=2)
    print("\n  Raw results saved: lt_results.json")

    # --- Generate all plots ---
    print("\n[Plotting]")
    plot_overhead_vs_success(all_results)
    plot_tier_recovery(tier_results)
    plot_overhead_bar_chart(all_results)

    # --- Print Summary Table ---
    print("\n" + "=" * 60)
    print("  SUMMARY: Minimum Overhead for 99% Decoding Success")
    print("=" * 60)
    print(f"{'k':>8}  {'Standard LT':>14}  {'GradLT':>10}  {'Saving':>10}")
    print("-" * 50)
    for r in all_results:
        k = r["k"]
        std_oh = compute_overhead_for_target(r["standard_rates"], r["overhead_ratios"])
        glt_oh = compute_overhead_for_target(r["gradlt_rates"],   r["overhead_ratios"])
        if std_oh < float('inf') and glt_oh < float('inf'):
            saving = (std_oh - glt_oh) / std_oh * 100
            print(f"{k:>8}  {std_oh:>14.4f}  {glt_oh:>10.4f}  {saving:>9.2f}%")
        else:
            print(f"{k:>8}  {'N/A':>14}  {'N/A':>10}  {'N/A':>10}")

    print("\n  Plots saved to:", os.path.abspath(OUTPUT_DIR))
    print("  Experiment complete.")
