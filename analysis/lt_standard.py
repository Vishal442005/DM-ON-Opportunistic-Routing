"""
=============================================================================
  Standard LT (Luby Transform) Code — Baseline Implementation
  NONE Network Research — LT Coding Component
=============================================================================

This implements the standard LT code with Robust Soliton Distribution (RSD)
as the baseline for comparison with the novel GradLT code.

References:
  - Luby, M. (2002). LT codes. FOCS 2002.
  - Shokrollahi, A. (2006). Raptor codes. IEEE Trans. Info. Theory.

Standard LT requires ~1.05×k encoded packets to decode k source symbols
with high probability (Bell curve of decoding success).
"""

import numpy as np
import hashlib
import random
from typing import List, Tuple, Optional

# ============================================================================
# Degree Distribution: Robust Soliton Distribution (RSD)
# ============================================================================

def ideal_soliton(k: int) -> np.ndarray:
    """
    Compute the Ideal Soliton Distribution (ISD) for k source symbols.
    rho(1) = 1/k
    rho(d) = 1/(d*(d-1)) for d = 2..k
    
    Args:
        k: Number of source symbols
    Returns:
        Probability array of shape (k+1,), index = degree
    """
    rho = np.zeros(k + 1)
    rho[1] = 1.0 / k
    for d in range(2, k + 1):
        rho[d] = 1.0 / (d * (d - 1))
    return rho


def robust_soliton(k: int, c: float = 0.1, delta: float = 0.05) -> np.ndarray:
    """
    Compute the Robust Soliton Distribution (RSD).
    Adds a "spike" at pivot R to the Ideal Soliton to improve decoding.
    
    mu(d) = rho(d) + tau(d)   then normalized
    
    Where:
        R = c * ln(k/delta) * sqrt(k)
        tau(d) = R/(d*k) for d = 1..R-1
        tau(R) = R*ln(R/delta)/k
        tau(d) = 0 for d > R
    
    Args:
        k: Number of source symbols
        c: Constant controlling the spike (default 0.1)
        delta: Failure probability target (default 0.05)
    Returns:
        Probability array of shape (k+1,), normalized
    """
    rho = ideal_soliton(k)
    tau = np.zeros(k + 1)
    
    R = int(c * np.log(k / delta) * np.sqrt(k))
    R = max(1, min(R, k))
    
    for d in range(1, R):
        tau[d] = R / (d * k)
    if R <= k:
        tau[R] = R * np.log(R / delta) / k
    
    mu = rho + tau
    mu[0] = 0  # degree 0 not valid
    
    # Normalize
    total = mu.sum()
    if total > 0:
        mu /= total
    
    return mu


# ============================================================================
# LT Encoder
# ============================================================================

class LTEncoder:
    """
    Standard LT Encoder using Robust Soliton Distribution.
    
    Encoding Process:
    1. Split input data into k source symbols of equal size
    2. For each encoded packet i:
       a. Sample degree d ~ RSD
       b. Pick d random source symbols (using packet ID as seed)
       c. XOR them together → encoded packet
    3. Each packet is (id, degree, neighbor_set, data)
    """

    def __init__(self, k: int, symbol_size: int = 1024,
                 c: float = 0.1, delta: float = 0.05):
        """
        Args:
            k: Number of source symbols
            symbol_size: Bytes per source symbol
            c: RSD constant
            delta: RSD failure probability
        """
        self.k = k
        self.symbol_size = symbol_size
        self.degree_dist = robust_soliton(k, c, delta)
        self.degrees = np.arange(len(self.degree_dist))

    def _get_neighbors(self, packet_id: int, degree: int) -> List[int]:
        """
        Deterministically select `degree` source symbols for packet_id.
        Uses seeded RNG so receiver can reproduce without sending neighbor list.
        """
        rng = random.Random(packet_id)
        neighbors = rng.sample(range(self.k), min(degree, self.k))
        return neighbors

    def _sample_degree(self, packet_id: int) -> int:
        """Sample degree from RSD using packet_id as seed."""
        rng = random.Random(packet_id + 99999)  # offset to differ from neighbor selection
        degree = rng.choices(self.degrees, weights=self.degree_dist, k=1)[0]
        return max(1, min(degree, self.k))

    def encode(self, data: bytes) -> List[Tuple[int, bytes]]:
        """
        Encode raw bytes into a list of LT encoded packets.
        
        Args:
            data: Raw bytes to encode
        Returns:
            List of (packet_id, encoded_bytes) tuples
        """
        # Pad data to fill exactly k symbols
        total_size = self.k * self.symbol_size
        padded = data.ljust(total_size, b'\x00')
        
        # Split into k source symbols
        symbols = [
            bytearray(padded[i * self.symbol_size:(i + 1) * self.symbol_size])
            for i in range(self.k)
        ]
        
        return symbols

    def encode_packet(self, symbols: List[bytearray], packet_id: int) -> Tuple[int, int, List[int], bytes]:
        """
        Generate a single encoded packet.
        
        Args:
            symbols: List of source symbol bytearrays
            packet_id: Unique identifier for this packet
        Returns:
            (packet_id, degree, neighbors, encoded_data)
        """
        degree = self._sample_degree(packet_id)
        neighbors = self._get_neighbors(packet_id, degree)
        
        # XOR all selected source symbols
        encoded = bytearray(self.symbol_size)
        for idx in neighbors:
            for j in range(self.symbol_size):
                encoded[j] ^= symbols[idx][j]
        
        return (packet_id, degree, neighbors, bytes(encoded))

    def encode_stream(self, data: bytes, n_packets: int) -> List[Tuple[int, int, List[int], bytes]]:
        """
        Generate n_packets encoded packets from data.
        
        Args:
            data: Raw input bytes
            n_packets: Number of encoded packets to generate
        Returns:
            List of encoded packets
        """
        symbols = self.encode(data)
        packets = []
        for pid in range(n_packets):
            packets.append(self.encode_packet(symbols, pid))
        return packets


# ============================================================================
# LT Decoder — Belief Propagation (Peeling Algorithm)
# ============================================================================

class LTDecoder:
    """
    Standard LT Decoder using Belief Propagation (Peeling Algorithm).
    
    Decoding Process (Gaussian Elimination / Peeling):
    1. Find any degree-1 encoded packet (check node with single edge)
    2. The value of that check node = the source symbol it covers
    3. XOR this source symbol out of all other check nodes connected to it
    4. Reduce degrees accordingly
    5. Repeat until all k source symbols are decoded or failure
    """

    def __init__(self, k: int, symbol_size: int = 1024):
        self.k = k
        self.symbol_size = symbol_size
        self.received_packets = []
        self.decoded_symbols = {}  # {symbol_idx: bytearray}
        self.decoded_count = 0

    def add_packet(self, packet: Tuple[int, int, List[int], bytes]):
        """Add a received encoded packet to the decoder."""
        pid, degree, neighbors, data = packet
        self.received_packets.append([list(neighbors), bytearray(data)])

    def decode(self) -> Optional[bytes]:
        """
        Run the peeling (belief propagation) decoder to convergence.

        The peeling algorithm works by:
          1. Maintaining a queue of degree-1 check nodes (ripple).
          2. When a check node has degree 1, its single neighbor is decoded.
          3. XOR the decoded symbol out of all other check nodes that cover it,
             reducing their degree. If any drop to degree 1, add to ripple queue.
          4. Repeat until ripple is empty.

        Returns:
            Reconstructed bytes if all k symbols decoded, None if failed.
        """
        # Working copies: [remaining_neighbor_list, current_xor_data]
        check_nodes = [[list(p[0]), bytearray(p[1])] for p in self.received_packets]
        source_symbols: dict = {}  # {symbol_index: bytearray}

        # Build adjacency: for each source symbol, which check nodes cover it
        sym_to_cn: dict = {}
        for ci, (nbrs, _) in enumerate(check_nodes):
            for s in nbrs:
                sym_to_cn.setdefault(s, []).append(ci)

        # Seed the ripple with any degree-1 check nodes
        from collections import deque
        ripple = deque()
        for ci, (nbrs, _) in enumerate(check_nodes):
            if len(nbrs) == 1:
                ripple.append(ci)

        while ripple and len(source_symbols) < self.k:
            ci = ripple.popleft()
            nbrs, data = check_nodes[ci]

            # Remove already-decoded neighbors from this check node first
            still_unknown = []
            cur_data = bytearray(data)
            for s in nbrs:
                if s in source_symbols:
                    for j in range(self.symbol_size):
                        cur_data[j] ^= source_symbols[s][j]
                else:
                    still_unknown.append(s)
            check_nodes[ci][0] = still_unknown
            check_nodes[ci][1] = cur_data

            if len(still_unknown) == 1:
                sym_idx = still_unknown[0]
                if sym_idx not in source_symbols:
                    # Decode this symbol
                    source_symbols[sym_idx] = bytearray(cur_data)
                    check_nodes[ci][0] = []

                    # Propagate: XOR sym_idx out of all check nodes that cover it
                    for other_ci in sym_to_cn.get(sym_idx, []):
                        if other_ci == ci:
                            continue
                        on, od = check_nodes[other_ci]
                        if sym_idx in on:
                            on.remove(sym_idx)
                            for j in range(self.symbol_size):
                                od[j] ^= source_symbols[sym_idx][j]
                            check_nodes[other_ci][0] = on
                            check_nodes[other_ci][1] = od
                            if len(on) == 1:
                                ripple.append(other_ci)

        # Gaussian-elimination fallback ("inactivation decoding"): the
        # peeling algorithm above can stall even when the received
        # packets contain full-rank, mathematically sufficient
        # information to solve for every remaining symbol. Resolve
        # whatever peeling couldn't via GF(2) elimination on the
        # still-unresolved check nodes, matching real LT/Raptor decoders.
        if len(source_symbols) < self.k:
            source_symbols = self._gaussian_elimination_fallback(
                check_nodes, source_symbols)

        if len(source_symbols) < self.k:
            return None  # Decoding failed

        # Reconstruct ordered data
        result = bytearray()
        for i in range(self.k):
            result.extend(source_symbols.get(i, bytearray(self.symbol_size)))
        return bytes(result)

    def _gaussian_elimination_fallback(self, check_nodes, source_symbols):
        """Solve remaining unknown symbols via GF(2) Gaussian elimination
        on the still-unresolved check nodes (post-peeling)."""
        unknown_syms = sorted({s for nbrs, _ in check_nodes for s in nbrs
                               if s not in source_symbols})
        if not unknown_syms:
            return source_symbols

        col_index = {s: i for i, s in enumerate(unknown_syms)}
        n_cols = len(unknown_syms)

        rows = []
        row_data = []
        for nbrs, data in check_nodes:
            if len(nbrs) == 0:
                continue
            bitrow = 0
            for s in nbrs:
                bitrow |= (1 << col_index[s])
            rows.append(bitrow)
            row_data.append(bytearray(data))

        pivot_row_for_col = {}
        rank = 0
        n_rows = len(rows)
        for col in range(n_cols):
            pivot = None
            for r in range(rank, n_rows):
                if (rows[r] >> col) & 1:
                    pivot = r
                    break
            if pivot is None:
                continue
            rows[rank], rows[pivot] = rows[pivot], rows[rank]
            row_data[rank], row_data[pivot] = row_data[pivot], row_data[rank]

            for r in range(n_rows):
                if r != rank and ((rows[r] >> col) & 1):
                    rows[r] ^= rows[rank]
                    d1, d2 = row_data[r], row_data[rank]
                    for j in range(len(d1)):
                        d1[j] ^= d2[j]

            pivot_row_for_col[col] = rank
            rank += 1

        for col, r in pivot_row_for_col.items():
            if rows[r] == (1 << col):
                sym_idx = unknown_syms[col]
                source_symbols[sym_idx] = row_data[r]

        return source_symbols

    def can_decode(self) -> bool:
        """Quick check: do we have enough packets to attempt decoding?"""
        return len(self.received_packets) >= self.k
