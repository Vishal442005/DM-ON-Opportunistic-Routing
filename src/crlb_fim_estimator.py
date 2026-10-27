"""
Cramér-Rao Lower Bound (CRLB) and Fisher Information Estimator
Inspired by Han, Wu, Xia, Zhang et al. (2025) [arXiv:2508.12248]

Provides mathematical verification linking SemInfo-DTN's D-optimality
bundle scheduling criterion with the minimization of the Mean Squared Error (MSE)
and Cramér-Rao Lower Bound (CRLB = Tr(M^-1)) for remote state monitoring.
"""

import numpy as np
from typing import Dict, List, Tuple


class CRLBStateEstimator:
    """
    Evaluates remote monitoring state estimation error covariance:
    x_{k+1} = A x_k + w_k
    y_k = C x_k + v_k
    CRLB bound = Tr(M_t^-1) where M_t is the cumulative Fisher Information Matrix.
    """
    def __init__(self, state_dim: int = 4, obs_noise_var: float = 0.1, seed: int = 42):
        self.d = state_dim
        self.obs_noise = obs_noise_var
        self.rng = np.random.RandomState(seed)
        
        # State transition and initial FIM
        self.M_prior = 0.5 * np.eye(self.d)
        self.M_t = self.M_prior.copy()
        
    def add_measurement(self, observation_vector: np.ndarray) -> float:
        """
        Adds observation and updates FIM: M_t = M_t + (1/sigma^2) * h h^T.
        Returns the new trace of M^-1 (A-optimality / CRLB MSE bound).
        """
        h = observation_vector.reshape(-1, 1)
        fim_delta = (1.0 / self.obs_noise) * (h @ h.T)
        self.M_t += fim_delta
        
        # Invert to find CRLB trace
        cov = np.linalg.inv(self.M_t)
        return float(np.trace(cov))

    def evaluate_bundle_impact(self, candidate_vectors: List[np.ndarray]) -> List[Dict[str, float]]:
        """
        Compares D-optimality gain (log det) vs A-optimality reduction (Tr(M^-1)).
        """
        results = []
        curr_det = float(np.linalg.det(self.M_t))
        curr_trace = float(np.trace(np.linalg.inv(self.M_t)))
        
        for idx, vec in enumerate(candidate_vectors):
            h = vec.reshape(-1, 1)
            M_cand = self.M_t + (1.0 / self.obs_noise) * (h @ h.T)
            cand_det = float(np.linalg.det(M_cand))
            cand_trace = float(np.trace(np.linalg.inv(M_cand)))
            
            d_gain = np.log(cand_det) - np.log(curr_det)
            crlb_reduction = curr_trace - cand_trace
            
            results.append({
                "candidate_idx": idx,
                "d_optimality_gain": float(d_gain),
                "crlb_trace_reduction": float(crlb_reduction),
                "remaining_crlb_mse": float(cand_trace)
            })
        return results
