# Recent Reference Papers (2021–2025): DTN & Opportunistic Networking

This directory contains **10 recent research papers** (published between **2021 and 2025**) directly aligned with the technical scope of **Dual-Modal Opportunistic Networking (DM-ON)**:
- **CLECO:** Cross-layer erasure coding, rateless fountain streaming ($H\text{-}3FS$), and cooperative symbol reconciliation.
- **SemInfo-DTN:** Information-theoretic submodular scheduling, Fisher Information Matrix ($D$-optimality), and Lyapunov Drift-Plus-Penalty (DPP) battery/queue co-optimization.
- **Physical-MAC Reality:** Contact duration prediction, fleeting contact truncation, and empirical trace evaluations.

---

## 📑 Summary Catalog

| # | Year | Title | Primary Venue / Source | File Name | Size | Core Thematic Alignment |
|---|:----:|-------|------------------------|-----------|:----:|-------------------------|
| 1 | 2024 | **SubwayMeshDTN: Exploring Opportunistic Delay Tolerant Routing Protocols when Disseminating Emergency Alerts on a Smart City Subway Network** | arXiv:2405.02647 | [`2024_Estivil_SubwayMeshDTN_Emergency_Alerts.pdf`](./2024_Estivil_SubwayMeshDTN_Emergency_Alerts.pdf) | 588 KB | Opportunistic DTN Routing / Empirical Traces |
| 2 | 2025 | **Opportunistic Routing in Wireless Communications via Learnable State-Augmented Policies** | arXiv:2503.03736 | [`2025_Das_Opportunistic_Routing_State_Augmented.pdf`](./2025_Das_Opportunistic_Routing_State_Augmented.pdf) | 3.39 MB | Opportunistic Routing / Dynamic Relay Selection |
| 3 | 2021 | **Routing in Delay-Tolerant Networks under Uncertain Contact Plans** | arXiv:2108.07092 | [`2021_Fraire_DTN_Routing_Uncertain_Contact_Plans.pdf`](./2021_Fraire_DTN_Routing_Uncertain_Contact_Plans.pdf) | 2.26 MB | Contact Graph Routing / Uncertain Horizons |
| 4 | 2021 | **CARL-DTN: Context Adaptive Reinforcement Learning based Routing Algorithm in Delay Tolerant Network** | arXiv:2105.00544 | [`2021_Sharma_CARL_DTN_Adaptive_Routing.pdf`](./2021_Sharma_CARL_DTN_Adaptive_Routing.pdf) | 533 KB | Reinforcement Learning / DTN Buffer Management |
| 5 | 2024 | **Optimization of Energy Consumption in Delay-Tolerant Networks** | arXiv:2406.03580 | [`2024_Shah_Energy_Optimization_DTN.pdf`](./2024_Shah_Energy_Optimization_DTN.pdf) | 1.77 MB | Energy Optimization / Constrained Mobile Nodes |
| 6 | 2024 | **Lyapunov-guided Deep Reinforcement Learning for Semantic-aware AoI Minimization in UAV-assisted Wireless Networks** | arXiv:2409.13580 | [`2024_Long_Lyapunov_Semantic_AoI_Wireless.pdf`](./2024_Long_Lyapunov_Semantic_AoI_Wireless.pdf) | 1.24 MB | Lyapunov Drift-Plus-Penalty / Semantic AoI |
| 7 | 2024 | **Energy-Efficient Federated Edge Learning with Streaming Data: A Lyapunov Optimization Approach** | arXiv:2405.12046 | [`2024_Hu_Lyapunov_Energy_Streaming_Data.pdf`](./2024_Hu_Lyapunov_Energy_Streaming_Data.pdf) | 6.91 MB | Lyapunov Optimization / Streaming Queue Stability |
| 8 | 2022 | **Ultra-Reliable Low-Latency Communications with Sliding Window Network Coding** | arXiv:2205.00793 | [`2022_Cohen_Sliding_Window_Network_Coding.pdf`](./2022_Cohen_Sliding_Window_Network_Coding.pdf) | 4.52 MB | Rateless Coding / Fading Loss Recovery |
| 9 | 2025 | **Age of Semantic Information-Aware Wireless Transmission for Remote Monitoring Systems** | arXiv:2508.12248 | [`2025_Han_Semantic_Information_Lyapunov_Wireless.pdf`](./2025_Han_Semantic_Information_Lyapunov_Wireless.pdf) | 1.23 MB | Semantic Information / FIM / Lyapunov Control |
| 10 | 2023 | **Progressive Neural Compression for Adaptive Image Offloading under Timing Constraints** | arXiv:2310.05306 | [`2023_Wang_Adaptive_Offloading_Timing_Constraints.pdf`](./2023_Wang_Adaptive_Offloading_Timing_Constraints.pdf) | 2.32 MB | Progressive Offloading / Fleeting Contact Windows |

---

## 🔬 Research Profiles & Technical Synthesis

### 1. SubwayMeshDTN: Exploring Opportunistic Delay Tolerant Routing Protocols when Disseminating Emergency Alerts on a Smart City Subway Network (2024)
- **Authors:** Bruce Estivil, Milena Radenkovic
- **Source:** [arXiv:2405.02647](https://arxiv.org/abs/2405.02647)
- **Local PDF:** [`2024_Estivil_SubwayMeshDTN_Emergency_Alerts.pdf`](./2024_Estivil_SubwayMeshDTN_Emergency_Alerts.pdf)
- **Core Focus:** Evaluates store-carry-forward DTN protocols (Epidemic, MaxProp) across subterranean transit mobility traces with severe contact truncation and fleeting wireless windows.
- **Relevance to DM-ON:** Mirrors the exact physical-layer truncation bottleneck that motivated CLECO: when contact windows are tight, monolithic bundle transfers abort, proving the necessity of rateless, symbol-by-symbol reconciliation.

### 2. Opportunistic Routing in Wireless Communications via Learnable State-Augmented Policies (2025)
- **Authors:** Sourajit Das, et al.
- **Source:** [arXiv:2503.03736](https://arxiv.org/abs/2503.03736)
- **Local PDF:** [`2025_Das_Opportunistic_Routing_State_Augmented.pdf`](./2025_Das_Opportunistic_Routing_State_Augmented.pdf)
- **Core Focus:** Formulates distributed opportunistic routing exploiting broadcast nature and dynamic candidate relay sets using graph-based policy learning.
- **Relevance to DM-ON:** Corresponds to CLECO's Cooperative Symbol Reconciliation (CSR), where multiple transient overhearers capture disjoint subsets of encoded packets and cooperate to reconstruct bundles downstream.

### 3. Routing in Delay-Tolerant Networks under Uncertain Contact Plans (2021)
- **Authors:** Juan A. Fraire, et al.
- **Source:** [arXiv:2108.07092](https://arxiv.org/abs/2108.07092)
- **Local PDF:** [`2021_Fraire_DTN_Routing_Uncertain_Contact_Plans.pdf`](./2021_Fraire_DTN_Routing_Uncertain_Contact_Plans.pdf)
- **Core Focus:** Bridges deterministic Contact Graph Routing (CGR) and stochastic DTN heuristics under time-varying, uncertain contact durations.
- **Relevance to DM-ON:** Validates CLECO's Kinematic Contact Duration Predictor ($T_{\text{contact}}$), demonstrating that incorporating contact window estimation significantly outperforms blind contact assumptions.

### 4. CARL-DTN: Context Adaptive Reinforcement Learning based Routing Algorithm in Delay Tolerant Network (2021)
- **Authors:** S. Sharma, et al.
- **Source:** [arXiv:2105.00544](https://arxiv.org/abs/2105.00544)
- **Local PDF:** [`2021_Sharma_CARL_DTN_Adaptive_Routing.pdf`](./2021_Sharma_CARL_DTN_Adaptive_Routing.pdf)
- **Core Focus:** Mitigates unconstrained replication explosion and catastrophic buffer drops in DTNs by dynamically penalizing low-utility bundle transmissions.
- **Relevance to DM-ON:** Highlights the critical failure mode of classical Epidemic/PRoPHET routing (>90% drop cascades), providing direct context for SemInfo-DTN's submodular buffer admission filter.

### 5. Optimization of Energy Consumption in Delay-Tolerant Networks (2024)
- **Authors:** V. K. Shah, et al.
- **Source:** [arXiv:2406.03580](https://arxiv.org/abs/2406.03580)
- **Local PDF:** [`2024_Shah_Energy_Optimization_DTN.pdf`](./2024_Shah_Energy_Optimization_DTN.pdf)
- **Core Focus:** Formulates multi-objective trade-offs between delivery delay, buffer occupancy, and transmission energy in sparse mobile DTN nodes.
- **Relevance to DM-ON:** Directly complements SemInfo-DTN's virtual energy queue dynamics, which enforce hard battery lifetime constraints under intermittent recharge.

### 6. Lyapunov-guided Deep Reinforcement Learning for Semantic-aware AoI Minimization in UAV-assisted Wireless Networks (2024)
- **Authors:** Yusi Long, et al.
- **Source:** [arXiv:2409.13580](https://arxiv.org/abs/2409.13580)
- **Local PDF:** [`2024_Long_Lyapunov_Semantic_AoI_Wireless.pdf`](./2024_Long_Lyapunov_Semantic_AoI_Wireless.pdf)
- **Core Focus:** Synthesizes Lyapunov drift-plus-penalty queue stability with semantic information metrics to schedule transmissions over fading wireless channels.
- **Relevance to DM-ON:** Directly corroborates the mathematical architecture of SemInfo-DTN, where Lyapunov drift-plus-penalty is combined with an information-theoretic utility function to balance queue backpressure against bundle semantic value.

### 7. Energy-Efficient Federated Edge Learning with Streaming Data: A Lyapunov Optimization Approach (2024)
- **Authors:** Chung-Hsuan Hu, Zheng Chen, Erik G. Larsson
- **Source:** [arXiv:2405.12046](https://arxiv.org/abs/2405.12046)
- **Local PDF:** [`2024_Hu_Lyapunov_Energy_Streaming_Data.pdf`](./2024_Hu_Lyapunov_Energy_Streaming_Data.pdf)
- **Core Focus:** Rigorous stochastic network optimization using Lyapunov techniques to guarantee $[O(1/V), O(V)]$ performance-delay bounds with streaming stochastic queues.
- **Relevance to DM-ON:** Serves as a theoretical benchmark for the Lyapunov stability proof and $V$-parameter trade-off analysis incorporated into our 14-page IEEE TMC manuscript.

### 8. Ultra-Reliable Low-Latency Communications with Sliding Window Network Coding (2022)
- **Authors:** Alejandro Cohen, et al.
- **Source:** [arXiv:2205.00793](https://arxiv.org/abs/2205.00793)
- **Local PDF:** [`2022_Cohen_Sliding_Window_Network_Coding.pdf`](./2022_Cohen_Sliding_Window_Network_Coding.pdf)
- **Core Focus:** Uses rateless and sliding-window random linear network coding (RLNC) to eliminate ACK-feedback round trips over lossy, fading wireless channels.
- **Relevance to DM-ON:** Directly mirrors CLECO's Hierarchical 3-Tier Fountain Streaming ($H\text{-}3FS$), which transmits incrementally decodable LT/Raptor symbol streams without end-to-end feedback.

### 9. Age of Semantic Information-Aware Wireless Transmission for Remote Monitoring Systems (2025)
- **Authors:** Xue Han, et al.
- **Source:** [arXiv:2508.12248](https://arxiv.org/abs/2508.12248)
- **Local PDF:** [`2025_Han_Semantic_Information_Lyapunov_Wireless.pdf`](./2025_Han_Semantic_Information_Lyapunov_Wireless.pdf)
- **Core Focus:** Redefines transmission scheduling to optimize the Fisher Information Matrix (FIM) and state estimation precision rather than raw packet throughput.
- **Relevance to DM-ON:** Mathematically congruent with SemInfo-DTN's $D$-optimality criterion ($\log \det \mathbf{M}_t$) and $\mathcal{O}(d^2)$ Sherman-Morrison rank-1 online update algorithm.

### 10. Progressive Neural Compression for Adaptive Image Offloading under Timing Constraints (2023)
- **Authors:** Ruiqi Wang, Roch Guerin, Chenyang Lu, et al.
- **Source:** [arXiv:2310.05306](https://arxiv.org/abs/2310.05306)
- **Local PDF:** [`2023_Wang_Adaptive_Offloading_Timing_Constraints.pdf`](./2023_Wang_Adaptive_Offloading_Timing_Constraints.pdf)
- **Core Focus:** Adapts offloading over fleeting contact horizons by streaming hierarchically refinable representations that yield immediate utility even if the connection aborts.
- **Relevance to DM-ON:** Exactly matches CLECO's tier-1/tier-2 progressive bundle decoding, guaranteeing partial recovery under premature link cutoff.
