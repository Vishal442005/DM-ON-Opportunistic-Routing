"""
Sliding-Window Hierarchical Fountain Streaming Engine (H-3FS)
Inspired by Cohen et al. (2022) [arXiv:2205.00793] & Wang et al. (2023) [arXiv:2310.05306]

Implements progressive rateless packet streaming with multi-tier priority encoding
and incremental Gaussian elimination over GF(2) / GF(256), yielding partial utility
even when contact horizons terminate prematurely.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional


class FountainSymbol:
    """Represents an encoded fountain symbol with degree and neighbor indices."""
    def __init__(self, symbol_id: int, tier: int, degree: int, neighbors: List[int], data: bytes):
        self.symbol_id = symbol_id
        self.tier = tier  # 1: Core/Metadata, 2: Intermediate features, 3: High-res payload
        self.degree = degree
        self.neighbors = neighbors
        self.data = data


class SlidingWindowFountainCodec:
    """
    Progressive Sliding-Window Fountain Codec.
    Eliminates monolithic bundle block-transfer failure modes under fleeting contact windows.
    """
    def __init__(self, raw_data_size_bytes: int = 100000, symbol_size_bytes: int = 1000, seed: int = 42):
        self.rng = np.random.RandomState(seed)
        self.symbol_size = symbol_size_bytes
        self.k_total = int(np.ceil(raw_data_size_bytes / symbol_size_bytes))
        
        # Partition into 3 hierarchical tiers:
        # Tier-1 (Core headers/critical state): 20% of symbols, 60% utility weight
        # Tier-2 (Intermediate features/models): 40% of symbols, 30% utility weight
        # Tier-3 (Fine-grained refinement/raw data): 40% of symbols, 10% utility weight
        self.k1 = max(1, int(0.20 * self.k_total))
        self.k2 = max(1, int(0.40 * self.k_total))
        self.k3 = self.k_total - self.k1 - self.k2
        
        self.tier_slices = {
            1: (0, self.k1),
            2: (self.k1, self.k1 + self.k2),
            3: (self.k1 + self.k2, self.k_total)
        }
        self.tier_weights = {1: 0.60, 2: 0.30, 3: 0.10}

    def generate_symbol_stream(self, max_symbols: int) -> List[FountainSymbol]:
        """
        Generates an ordered hierarchical 3-tier stream of encoded symbols.
        Uses a fixed per-tier schedule independent of max_symbols:
          1. Tier-1 (Critical, 20% symbols, 60% weight) transmitted first (systematic + rateless).
          2. Tier-2 (Primary, 40% symbols, 30% weight) transmitted second.
          3. Tier-3 (Refinement, 40% symbols, 10% weight) transmitted third.
          4. Excess symbols (> k_total) cycle across tiers for rateless erasure protection.
        """
        symbols = []
        t1_budget = self.k1
        t2_budget = self.k1 + self.k2
        t3_budget = self.k_total

        for s_id in range(max_symbols):
            if s_id < t1_budget:
                tier = 1
                local_offset = s_id
            elif s_id < t2_budget:
                tier = 2
                local_offset = s_id - t1_budget
            elif s_id < t3_budget:
                tier = 3
                local_offset = s_id - t2_budget
            else:
                # Rateless parity symbols cycling proportionally across tiers
                rem = (s_id - t3_budget) % 5
                tier = 1 if rem == 0 else (2 if rem in (1, 2) else 3)
                local_offset = -1

            start_idx, end_idx = self.tier_slices[tier]
            tier_len = end_idx - start_idx

            # Systematic head followed by low-degree sliding-window parity combinations
            if 0 <= local_offset < tier_len:
                deg = 1
                neighbors = [start_idx + local_offset]
            else:
                deg = min(tier_len, int(self.rng.choice([1, 2, 3], p=[0.4, 0.4, 0.2])))
                neighbors = list(self.rng.choice(range(start_idx, end_idx), size=deg, replace=False))

            symbols.append(FountainSymbol(s_id, tier, deg, neighbors, b"x" * self.symbol_size))
        return symbols

    def evaluate_partial_recovery(self, received_symbols: List[FountainSymbol]) -> Dict[str, float]:
        """
        Simulates belief propagation (peeling) followed by GF(2) Gaussian elimination
        and computes the resulting progressive Information Yield Y(t).
        """
        decoded_symbols = set()
        tier_decoded = {1: 0, 2: 0, 3: 0}

        # Step 1: Fast belief propagation (peeling)
        symbol_map = {}
        for s in received_symbols:
            symbol_map[s.symbol_id] = {
                "tier": s.tier,
                "degree": len(s.neighbors),
                "neighbors": set(s.neighbors)
            }

        singletons = [s_id for s_id, s_data in symbol_map.items() if len(s_data["neighbors"]) == 1]

        while singletons:
            curr_id = singletons.pop(0)
            if curr_id not in symbol_map:
                continue
            s_data = symbol_map[curr_id]
            if len(s_data["neighbors"]) != 1:
                continue

            target_idx = next(iter(s_data["neighbors"]))
            if target_idx not in decoded_symbols:
                decoded_symbols.add(target_idx)
                for other_id, other_data in list(symbol_map.items()):
                    if target_idx in other_data["neighbors"]:
                        other_data["neighbors"].remove(target_idx)
                        other_data["degree"] = len(other_data["neighbors"])
                        if other_data["degree"] == 1:
                            singletons.append(other_id)
            del symbol_map[curr_id]

        # Step 2: GF(2) Gaussian elimination on any remaining un-peeled equations
        basis: Dict[int, int] = {}
        for s_data in symbol_map.values():
            if not s_data["neighbors"]:
                continue
            mask = 0
            for idx in s_data["neighbors"]:
                mask |= (1 << idx)
            while mask:
                pivot = mask.bit_length() - 1
                if pivot in basis:
                    mask ^= basis[pivot]
                else:
                    basis[pivot] = mask
                    break

        # Back-substitute to identify uniquely solvable source symbols in basis
        pivots_sorted = sorted(basis.keys())
        for p in pivots_sorted:
            row = basis[p]
            for q in pivots_sorted:
                if q != p and ((row >> q) & 1):
                    row ^= basis[q]
            basis[p] = row
            if row == (1 << p):
                decoded_symbols.add(p)

        for idx in decoded_symbols:
            for tier, (st, en) in self.tier_slices.items():
                if st <= idx < en:
                    tier_decoded[tier] += 1

        # Compute tier completion percentages
        t1_ratio = min(1.0, tier_decoded[1] / self.k1)
        t2_ratio = min(1.0, tier_decoded[2] / self.k2)
        t3_ratio = min(1.0, tier_decoded[3] / self.k3)
        
        # Cumulative progressive utility Y(t) in [0, 1]
        total_utility = (
            self.tier_weights[1] * t1_ratio +
            self.tier_weights[2] * t2_ratio +
            self.tier_weights[3] * t3_ratio
        )
        
        return {
            "tier1_recovery": float(t1_ratio),
            "tier2_recovery": float(t2_ratio),
            "tier3_recovery": float(t3_ratio),
            "overall_utility_yield": float(total_utility),
            "total_decoded": len(decoded_symbols),
            "total_source_symbols": self.k_total
        }
