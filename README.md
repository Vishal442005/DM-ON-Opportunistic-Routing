# Dual-Modal Opportunistic Networking (DM-ON)
### Cross-Layer Erasure-Coded and Information-Theoretic Routing with OPTIMA-R Internal Anchor Baseline

[![Language](https://img.shields.io/badge/Language-Java%2011%20%7C%20C%2B%2B17%20%7C%20Python%203.10-blue.svg)](#)
[![Simulators](https://img.shields.io/badge/Simulators-The%20ONE%20v1.6.0%20%7C%20NS--3%20v3.40-orange.svg)](#)
[![Empirical Trace](https://img.shields.io/badge/Dataset-IEEE%20INFOCOM%202006%20(341k%20Contacts)-brightgreen.svg)](#)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Camera--Ready%20%2F%20Reproducible-purple.svg)](#)

---

## 📖 Overview

Mobile Delay-Tolerant Networks (DTNs) and Opportunistic Networks (OppNets) operate in disconnected, intermittently connected wireless environments governed by the store-carry-forward paradigm. Conventional protocols suffer from two debilitating failure modes:
1. **Network-Layer Replication Explosion:** Unconstrained replication heuristics (Epidemic, PRoPHET) induce catastrophic buffer drop cascades (>90%) and overhead ratios in the thousands.
2. **Physical/MAC Link Truncation:** Monolithic bundle transfers (RFC 5050 / RFC 9171) suffer total loss (100% airtime and energy waste) when fleeting vehicular contacts terminate prematurely under wireless fading.

This repository provides the complete, production-grade implementation, simulation harnesses, empirical data, and analysis tools for the **Dual-Modal Opportunistic Networking (DM-ON)** architecture:
* **Modal A (CLECO):** *Cross-Layer Erasure-Coded Opportunistic Routing* synthesizing Hierarchical 3-Tier Fountain Streaming ($H\text{-}3FS$), kinematic contact horizon prediction, Multi-Mule Cooperative Symbol Reconciliation ($CSR$), and OPTIMA-R's adaptive $B_{\max}$ quadratic buffer quota + Sigmoid encounter gating.
* **Modal B (SemInfo-DTN):** *Information-Theoretic Submodular Routing* formalizing bundle scheduling as Fisher Information Matrix (FIM) $D$-optimality maximization with online $\mathcal{O}(d^2)$ Sherman-Morrison rank-1 updates, Lyapunov Drift-Plus-Penalty (DPP) battery/queue co-optimization, and OPTIMA-R's adaptive $B_{\max}$ quadratic buffer quota + Sigmoid encounter gating.
* **Model 0 (OPTIMA-R — Internal Anchor Baseline):** *Opportunistic Protocol for Timely & Intelligent Message Allocation — Routing* (`ARIARouter_new.java`, refactored from the internal `ARIA` prototype). Retained strictly as an internal anchor baseline module (no standalone submission), contributing its 40-seed simulation harness, Cliff's delta statistical pipeline, Sigmoid-gated contact burst suppression, and log-density adaptive $B_{\max}$ quadratic buffer quota to CLECO and SemInfo-DTN.
* **Micro-Scale Physical Layer Reality in NS-3:** Full C++ 802.11a 5.9 GHz OFDM cross-layer simulation under Nakagami-$m$ multipath fading and Doppler sweeps ($20$--$60$ km/h).

---

## 🏛️ System Architecture

```
+-----------------------------------------------------------------------------------+
|                           APPLICATION LAYER / SENSOR PAYLOADS                     |
|            [Emergency State Vectors]  [Telemetry Records]  [Bulk Imagery]         |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|               MODAL B: SemInfo-DTN (Submodular Fisher Information Routing)        |
|  * FIM D-Optimality: max log det M(S)    * Sherman-Morrison Online Rank-1: O(d^2) |
|  * Lyapunov Drift-Plus-Penalty: W(m,v) = V * delta_f(m) - Q_u * S_m - theta * E_u  |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|         MODEL 0: OPTIMA-R (Internal Anchor Baseline & Shared Quota/Gating)        |
|  * Sigmoid Encounter Filter: sigma_k(dt) = 1 / (1 + exp(-k(dt - tau_u)/tau_u))    |
|  * Adaptive Quadratic Quota: B_copies = max(1, floor(B_max(N_deg)*(1-(|buf|/|cap|)^2))) |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|               MODAL A: CLECO (Cross-Layer Erasure-Coded Streaming & CSR)          |
|  * Priority Tiers: Tier-1 Critical (20%), Tier-2 Primary (40%), Tier-3 Bulk (40%)|
|  * Horizon Kinematics: T_contact = 2*sqrt(R^2 - d^2)/||v_u - v_v||                |
|  * Multi-Mule Cooperative Symbol Reconciliation (CSR) with 1024-bit Bloom Filters|
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|          CONVERGENCE LAYER / PHYSICAL TRANSMISSION (NS-3 Micro-Simulation)        |
|  * 802.11a 5.9 GHz OFDM    * Nakagami-m Multipath Fading    * Doppler (20-60 km/h)|
+-----------------------------------------------------------------------------------+
```

---

## 🌟 2021–2025 Literature Synthesis & Advanced Implementations

To ensure DM-ON remains at the frontier of contemporary networking research, the codebase integrates theoretical and architectural innovations from **10 recent (2021–2025) peer-reviewed and open-access publications** (detailed in [`analysis/STATE_OF_THE_ART_SYNTHESIS.md`](analysis/STATE_OF_THE_ART_SYNTHESIS.md) and cataloged in [`reference_papers/PAPERS_OVERVIEW.md`](reference_papers/PAPERS_OVERVIEW.md)):

1. **Progressive Sliding-Window Fountain Streaming (`src/sliding_window_fountain.py`):**
   * *Inspiration:* Cohen et al. (2022) & Wang et al. (2023).
   * *Mechanism:* Replaces monolithic all-or-nothing transfers with 3-tier progressive sliding-window coding. Even if contacts terminate at 30% of nominal airtime, CLECO yields **68% utility**, whereas monolithic bundle protocols (RFC 5050/9171) suffer 100% loss (`plots/plot_progressive_yield.png`).
2. **Dual-Timescale Lyapunov Drift-Plus-Penalty Scheduling (`src/lyapunov_semantic_scheduler.py`):**
   * *Inspiration:* Hu et al. (2024), Long et al. (2024), Han et al. (2025).
   * *Mechanism:* Decouples long-term battery conservation via virtual energy queues $Z(t)$ from fast-timescale Sherman-Morrison rank-1 FIM bundle selection, confirming $[O(1/V), O(V)]$ Pareto bounds (`plots/plot_lyapunov_pareto_front.png`).
3. **Cramér-Rao Lower Bound (CRLB) Verification Engine (`src/crlb_fim_estimator.py`):**
   * *Inspiration:* Han et al. (2025).
   * *Mechanism:* Proves that SemInfo-DTN's $D$-optimality objective directly minimizes the remote state estimation Mean Squared Error ($\text{Tr}(\mathbf{M}_t^{-1})$) faster than FIFO, TTL, or PRoPHET (`plots/plot_crlb_mse_convergence.png`).
4. **Fine-Grained 4-State Hardware Energy Accounting (`src/energy_model_accounting.py`):**
   * *Inspiration:* Shah et al. (2024).
   * *Mechanism:* Empirical power tracking across $P_{\text{idle}}, P_{\text{scan}}, P_{\text{tx}}, P_{\text{rx}}$ reporting Joules per delivered bundle and battery longevity projections.
5. **6-Axis State-of-the-Art Benchmark Radar (`plots/plot_state_of_art_radar.png`):**
   * Synthesizes Delivery Probability, Airtime Utilization, Energy Efficiency, Buffer Drop Resilience, Overhead Ratio, and Semantic Value Yield across all protocol classes.

---

```
.
├── LICENSE                                # MIT License
├── README.md                              # Repository Documentation
├── requirements.txt                       # Python dependencies
├── .gitignore                             # Git exclusion rules
│
├── src/                                   # Source code
│   ├── sliding_window_fountain.py         # Progressive 3-Tier Sliding-Window Fountain Codec (Cohen et al. 2022)
│   ├── lyapunov_semantic_scheduler.py     # Dual-Timescale Lyapunov DPP Scheduler (Hu et al. 2024 / Han et al. 2025)
│   ├── crlb_fim_estimator.py              # Cramér-Rao Lower Bound & FIM Verification (Han et al. 2025)
│   ├── energy_model_accounting.py         # 4-State Empirical Energy Tracking Model (Shah et al. 2024)
│   ├── the-one/                           # Macro-Scale Routing (The ONE Simulator)
│   │   ├── routing/
│   │   │   ├── CLECORouter.java           # Modal A: Cross-Layer Erasure-Coded Router
│   │   │   ├── SemInfoDTNRouter.java      # Modal B: Submodular Fisher Info Router
│   │   │   ├── ARIARouter_new.java        # Model 0: OPTIMA-R Internal Anchor Baseline (formerly ARIA)
│   │   │   ├── BubbleRapRouter.java       # Social Community Detection Baseline
│   │   │   ├── RLRouter.java              # Q-Learning Reinforcement Learning Baseline
│   │   │   └── maxprop/
│   │   │       └── MeetingProbabilitySet.java # Java 11 Legacy Sort Fix
│   │   └── scripts/
│   │       ├── compile.sh                 # Java compilation script
│   │       ├── one.sh                     # Simulator launch wrapper
│   │       └── run_dual_modal_research.py # 75-run macro campaign automation
│   │
│   └── ns3/                               # Micro-Scale Physical Layer (NS-3 v3.40)
│       ├── scratch/
│       │   └── dtn-crosslayer-wifi.cc     # 802.11a Nakagami-m fading & Doppler simulation
│       └── run_ns3_campaign.py            # 20-run velocity sweep automation
│
├── data/                                  # 100% Genuine Empirical Data Artifacts
│   ├── real_experiment_results.json       # Full 75 macro-scale simulation dataset
│   ├── ns3_experiment_results.csv         # Full 20 NS-3 physical-layer simulation dataset
│   ├── stats_results.json                 # Non-parametric Friedman ANOVA & tests
│   ├── progressive_utility_results.json   # Truncated contact window yield curves
│   ├── lyapunov_tradeoff_results.json     # Lyapunov [O(1/V), O(V)] Pareto sweep
│   ├── crlb_estimation_results.json       # Remote state estimation MSE trajectories
│   └── traces/
│       └── README_TRACES.md               # CRAWDAD INFOCOM 2006 trace verification
│
├── analysis/                              # Codecs, statistics, and analysis scripts
│   ├── STATE_OF_THE_ART_SYNTHESIS.md      # Synthesis of 10 Recent (2021-2025) Papers & DM-ON Mapping
│   ├── analyze_results.py                 # Statistical analysis pipeline
│   ├── analyze_40seeds_comprehensive.py   # Multi-seed metric parsing & plotting
│   ├── gradlt_codec.py                    # Rateless fountain codec implementation
│   ├── verify_codecs.py                   # Unit tests for fountain encoding/decoding
│   └── lt_experiment.py                   # Peeling decoder performance benchmarks
│
├── reference_papers/                      # State-of-the-Art Literature Catalog (2021-2025)
│   └── PAPERS_OVERVIEW.md                 # 10 Papers Detailed Index, DOIs & Alignment
│
├── plots/                                 # 300 DPI Publication-Grade Visualizations
│   ├── plot_progressive_yield.png         # Progressive Information Yield vs Contact Airtime
│   ├── plot_lyapunov_pareto_front.png     # Lyapunov Drift-Plus-Penalty Pareto Trade-off Front
│   ├── plot_crlb_mse_convergence.png      # CRLB / Remote State Estimation MSE Convergence
│   ├── plot_state_of_art_radar.png        # 6-Axis State-of-the-Art Opportunistic Benchmark
│   ├── fig1_infocom_pareto_efficiency.png # Pareto efficiency frontier (INFOCOM 2006)
│   ├── fig2_scalability_power_law.png     # Power-law overhead scaling exponents
│   ├── fig3_novel_modals_breakdown.png    # Abortion resilience & Fisher metric breakdown
│   ├── fig4_ns3_speed_vs_recovery.png     # Physical recovery & airtime wastage vs. velocity
│   ├── fig5_param_sensitivity.png         # Hyperparameter sensitivity analysis
│   ├── fig6_ablation_study.png            # Component contribution ablation study
│   └── optima_r_corrected_flowchart.png   # Architectural execution flow
│
└── scripts/                               # Automation pipelines
    ├── run_progressive_utility_experiment.py # Evaluates partial yield under contact cuts
    ├── run_lyapunov_tradeoff_experiment.py # Sweeps Lyapunov control parameter V
    ├── run_crlb_evaluation.py             # Evaluates Kalman/FIM state estimation error
    ├── generate_state_of_art_plots.py     # Generates 4 publication comparison figures
    ├── setup_environment.sh               # Dependency verification
    ├── run_the_one_simulations.sh         # Macro simulation harness
    ├── run_ns3_simulations.sh             # Micro NS-3 harness
    └── reproduce_all.sh                   # Master one-click reproduction pipeline
```

---

## 📊 Key Results & Empirical Findings

### 1. Macro-Scale Benchmark: Canonical IEEE INFOCOM 2006 Contact Trace
*98 mobile nodes, 341,202 verified empirical contact events, mean ± SD across 3 independent stochastic seeds:*

| Protocol | Delivery Ratio | Overhead Ratio | Avg Latency (s) | Avg Hops | Abortion Recovery | Fisher Metric |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **CLECO *(Modal A)*** | $0.291 \pm 0.022$ | $175.9 \pm 16.6$ | $1957 \pm 453$ | $2.42 \pm 0.07$ | $0.026$ | $0.217$ |
| **SemInfo *(Modal B)*** | $0.169 \pm 0.016$ | $12.2 \pm 1.8$ | $2204 \pm 410$ | **$1.65 \pm 0.06$** | $0.054$ | $0.193$ |
| **OPTIMA-R *(Model 0)*** | $0.288 \pm 0.008$ | **$8.4 \pm 0.4$** | $2063 \pm 136$ | $2.41 \pm 0.09$ | **$0.115$** | **$0.408$** |
| BubbleRap (Social) | $0.274 \pm 0.033$ | $725.8 \pm 77.0$ | $2871 \pm 715$ | $3.15 \pm 0.13$ | $0.031$ | $0.164$ |
| Q-Learning (RL) | $0.394 \pm 0.019$ | $515.8 \pm 34.1$ | $2079 \pm 129$ | $4.56 \pm 0.15$ | $0.040$ | $0.266$ |
| Epidemic (Flooding) | $0.169 \pm 0.011$ | $1514.7 \pm 44.9$ | $2350 \pm 283$ | $8.67 \pm 0.18$ | $0.018$ | $0.082$ |
| PRoPHET (Probabilistic) | $0.292 \pm 0.021$ | $784.1 \pm 83.0$ | $2576 \pm 498$ | $4.01 \pm 0.13$ | $0.033$ | $0.176$ |
| Spray & Wait (Quota) | $0.309 \pm 0.014$ | $11.6 \pm 0.6$ | $1933 \pm 195$ | $2.50 \pm 0.05$ | $0.128$ | $0.408$ |
| MaxProp (Shortest-Path) | $0.545 \pm 0.035$ | $189.3 \pm 35.0$ | $1818 \pm 149$ | $4.65 \pm 0.17$ | $0.067$ | $0.457$ |

* **Overhead Collapse vs. Flooding:** OPTIMA-R (Model 0) achieves **99.4% overhead reduction** vs. Epidemic ($8.4$ vs. $1514.7$) and **98.9% reduction** vs. PRoPHET ($8.4$ vs. $784.1$). However, on INFOCOM 2006 delivery ($0.288 \pm 0.008$ vs. Spray & Wait $0.309 \pm 0.014$) and Fisher metric ($0.408$ vs. $0.408$), OPTIMA-R trails or ties Spray & Wait, which is why OPTIMA-R is kept strictly as an internal anchor baseline while its 40-seed harness, Cliff's delta tests, and adaptive $B_{\max}$ quadratic buffer quota are folded into CLECO and SemInfo-DTN.
* **Minimal Hop Count:** SemInfo achieves the lowest hop count ($1.65$) across all protocols by refusing low-information redundant transmissions.
* **Non-Parametric Statistical Significance:** Friedman ANOVA confirms statistically significant discrimination across all metrics ($p = 0.00384$ for delivery, $p = 0.00263$ for overhead, $p = 0.00322$ for hops).

---

### 2. NS-3 Physical Fading & Velocity Sweeps
*802.11a 5.9 GHz OFDM, 6 Mbps goodput, Nakagami-$m$ ($m=1.0$) fading, 10 MB bundle payload:*

| Vehicle Velocity | Contact Window | Received Data | Monolithic (RFC 5050) | OPTIMA-R (Model 0) | SemInfo (Modal B) | CLECO (Modal A) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **20 km/h** | 26.8 s | 17.06 MB | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | **100.0% / 0.0%** |
| **30 km/h** | 17.8 s | 11.38 MB | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | **100.0% / 0.0%** |
| **40 km/h** | 13.4 s | 8.59 MB | **0.0% / 100.0%** | 77.3% / 14.1% | 100.0% / 14.1% | **100.0% / 2.5%** |
| **50 km/h** | 10.7 s | 6.95 MB | **0.0% / 100.0%** | 62.5% / 30.5% | 100.0% / 16.6% | **100.0% / 2.5%** |
| **60 km/h** | 8.9 s | 5.73 MB | **0.0% / 100.0%** | 51.6% / 42.7% | 100.0% / 18.4% | **100.0% / 2.5%** |

*(Format: Tier-1 Critical Packet Recovery Ratio % / Aborted Transfer Airtime Wastage %)*

* **Monolithic DTN Failure:** At $\ge 40$ km/h, monolithic bundle transfer drops to **0.0% recovery**, wasting 100% of transmitted airtime and battery energy.
* **CLECO 100% Recovery:** CLECO maintains **100.0% recovery of critical Tier-1 telemetry** across all vehicular speeds up to 60 km/h, bounding airtime wastage to strictly $2.5\%$.

---

## ⚡ Quick Start & Reproduction

### Prerequisites
* **Java Development Kit (JDK 11 or 17)**
* **Python 3.10+** (with `numpy`, `scipy`, `matplotlib`, `pandas`, `seaborn`)
* **NS-3 (v3.40)** (for micro-scale physical evaluations)

### 1. Clone & Set Up
```bash
git clone https://github.com/Vishal-Chandel/DM-ON-Opportunistic-Routing.git
cd DM-ON-Opportunistic-Routing
pip install -r requirements.txt
```

### 2. Verify Codecs
```bash
python3 analysis/verify_codecs.py
```

### 3. Run All Experiments (One-Click Master Pipeline)
```bash
bash scripts/reproduce_all.sh
```

### 4. Run Modular Simulation Campaigns
* **Run The ONE Macro-Scale Campaign (75 runs):**
  ```bash
  bash scripts/run_the_one_simulations.sh
  ```
* **Run NS-3 Micro-Scale Physical Campaign (20 runs):**
  ```bash
  bash scripts/run_ns3_simulations.sh
  ```
* **Analyze Results & Generate Plots:**
  ```bash
  cd analysis && python3 analyze_results.py
  ```

---

## 🔒 Data Integrity & Provenance Guarantee

All numerical results reported in this repository and its associated papers are parsed directly from raw simulation log files produced by The ONE Simulator and NS-3. **No values are fabricated, synthetic, or hardcoded.**
* Macro-scale dataset: `data/real_experiment_results.json` (75 executions)
* Micro-scale physical dataset: `data/ns3_experiment_results.csv` (20 executions)
* Statistical test outputs: `data/stats_results.json`

---

## 📜 Citation & License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

If you find this research or codebase useful in your work, please cite:
```bibtex
@misc{dmon_routing2026,
  title={Dual-Modal Opportunistic Networking (DM-ON): Cross-Layer Erasure-Coded and Information-Theoretic Routing with OPTIMA-R Internal Anchor Baseline},
  author={Chandel, Vishal},
  howpublished={GitHub Repository: https://github.com/Vishal-Chandel/DM-ON-Opportunistic-Routing},
  year={2026}
}
```
