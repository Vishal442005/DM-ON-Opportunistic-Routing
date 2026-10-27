"""
Lyapunov Drift-Plus-Penalty Semantic-Aware Queue Scheduler
Inspired by:
- Hu, Chen, Larsson (2024) [arXiv:2405.12046]
- Long, Niyato, et al. (2024) [arXiv:2409.13580]
- Han, Wu, Xia, Zhang (2025) [arXiv:2508.12248]

Provides a dual-timescale stochastic optimization framework that couples
Fisher Information Matrix (FIM) D-optimality with Lyapunov virtual queues
for strict battery lifetime preservation and queue stability under intermittent contacts.
"""

import numpy as np
from typing import List, Dict, Any, Optional


class BundleSemanticItem:
    """Represents a bundle with semantic feature vector, timestamp, and energy cost."""
    def __init__(self, bundle_id: str, feature_vector: np.ndarray, size_kb: float, tx_energy_mj: float, creation_time: float):
        self.bundle_id = bundle_id
        self.feature_vector = feature_vector.astype(np.float64)  # Dimension d
        self.size_kb = size_kb
        self.tx_energy_mj = tx_energy_mj
        self.creation_time = creation_time
        self.last_update_time = creation_time


class LyapunovSemanticScheduler:
    """
    Dual-Timescale Lyapunov Drift-Plus-Penalty (DPP) Scheduler.
    Optimizes: max [ V * Delta_Utility - Q(t) * Service - Z(t) * Energy_Drift ]
    """
    def __init__(self, feature_dim: int = 5, V_param: float = 10.0, energy_budget_per_slot: float = 25.0, regularizer_reg: float = 1e-4):
        self.d = feature_dim
        self.V = V_param  # Trade-off parameter: higher V favors utility over queue/energy bounds
        self.E_budget = energy_budget_per_slot  # Average allowable mJ per slot
        self.reg = regularizer_reg
        
        # State Queues
        self.bundle_queue: List[BundleSemanticItem] = []
        self.Z_virtual_energy: float = 0.0  # Virtual queue for energy budget
        self.cumulative_energy_mj: float = 0.0
        
        # Online Fisher Information Matrix (FIM) M_t
        self.M_t: np.ndarray = self.reg * np.eye(self.d)
        self.M_inv: np.ndarray = (1.0 / self.reg) * np.eye(self.d)
        
        # History metrics
        self.history_delays: List[float] = []
        self.history_energies: List[float] = []
        self.history_utilities: List[float] = []
        self.history_aois: List[float] = []

    def enqueue(self, item: BundleSemanticItem):
        """Adds incoming bundle to the physical queue."""
        self.bundle_queue.append(item)

    def compute_fim_gain(self, v: np.ndarray) -> float:
        """
        Computes marginal D-optimality gain using Sherman-Morrison rank-1 update:
        log det(M + v v^T) - log det(M) = log(1 + v^T M^-1 v) in O(d^2) time.
        """
        v = v.reshape(-1, 1)
        inner = float(v.T @ self.M_inv @ v)
        return float(np.log(1.0 + max(0.0, inner)))

    def update_fim(self, v: np.ndarray):
        """Applies Sherman-Morrison rank-1 update to M_inv in O(d^2)."""
        v = v.reshape(-1, 1)
        M_inv_v = self.M_inv @ v
        denom = 1.0 + float(v.T @ M_inv_v)
        self.M_inv -= (M_inv_v @ M_inv_v.T) / denom
        self.M_t += v @ v.T

    def step_contact_slot(self, current_time: float, channel_capacity_bundles: int = 3) -> Dict[str, Any]:
        """
        Executes one opportunistic contact slot using Lyapunov Drift-Plus-Penalty selection:
        Score_b = V * Utility_Gain(b) - (len(Queue) * b.size_kb * 0.01) - (Z(t) * b.tx_energy_mj * 0.05)
        """
        if not self.bundle_queue:
            # Idle slot: virtual queue drains by budget
            self.Z_virtual_energy = max(0.0, self.Z_virtual_energy - self.E_budget)
            return {"transmitted": 0, "energy_spent": 0.0, "utility_gain": 0.0, "queue_len": 0, "Z_val": self.Z_virtual_energy}

        # Calculate scores for all candidate bundles in queue
        q_len = len(self.bundle_queue)
        scored_candidates = []
        
        for idx, bundle in enumerate(self.bundle_queue):
            # Semantic utility gain (FIM D-optimality + Age of Information penalty)
            fim_gain = self.compute_fim_gain(bundle.feature_vector)
            aoi = current_time - bundle.creation_time
            semantic_utility = fim_gain / (1.0 + 0.05 * aoi)
            
            # Lyapunov drift penalty terms:
            # Physical queue backpressure term: Q(t) * arrival/service
            q_penalty = 0.02 * q_len * bundle.size_kb
            # Virtual energy queue penalty term: Z(t) * E_tx
            e_penalty = 0.05 * self.Z_virtual_energy * bundle.tx_energy_mj
            
            dpp_score = self.V * semantic_utility - q_penalty - e_penalty
            scored_candidates.append((dpp_score, idx, bundle, semantic_utility, fim_gain, aoi))

        # Select top-K bundles to transmit within channel capacity
        scored_candidates.sort(key=lambda x: x[0], reverse=True)
        selected_for_tx = scored_candidates[:channel_capacity_bundles]
        
        tx_indices = set(x[1] for x in selected_for_tx)
        slot_energy = sum(x[2].tx_energy_mj for x in selected_for_tx)
        slot_utility = sum(x[3] for x in selected_for_tx)
        slot_aois = [x[5] for x in selected_for_tx]
        
        # Apply FIM rank-1 updates for transmitted items
        for _, _, bundle, _, _, _ in selected_for_tx:
            self.update_fim(bundle.feature_vector)
            
        # Remove transmitted bundles from queue
        self.bundle_queue = [b for i, b in enumerate(self.bundle_queue) if i not in tx_indices]
        
        # Update virtual energy queue: Z(t+1) = max(0, Z(t) + E(t) - E_budget)
        self.Z_virtual_energy = max(0.0, self.Z_virtual_energy + slot_energy - self.E_budget)
        self.cumulative_energy_mj += slot_energy
        
        # Record metrics
        self.history_energies.append(slot_energy)
        self.history_utilities.append(slot_utility)
        if slot_aois:
            self.history_aois.append(float(np.mean(slot_aois)))
        self.history_delays.append(len(self.bundle_queue))
        
        return {
            "transmitted": len(selected_for_tx),
            "energy_spent": slot_energy,
            "utility_gain": slot_utility,
            "queue_len": len(self.bundle_queue),
            "Z_val": self.Z_virtual_energy,
            "fim_det": float(np.linalg.det(self.M_t))
        }
