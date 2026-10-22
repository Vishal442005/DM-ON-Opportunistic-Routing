"""
=============================================================================
  GradLT Codec — Shared Library for WiFi Transfer
  NONE Network Research — LT Coding Component
=============================================================================

This module is imported by both app_sender.py and app_receiver.py.
It provides a high-level encode/decode interface using GradLT,
optimized for real WiFi transmission with:
  - Metadata header (magic, k, symbol_size, data_len, total_packets)
  - Per-packet header (4-byte packet_id + 2-byte n_neighbors + neighbor list)
  - Checksum validation
"""

import struct
import hashlib
from typing import List, Tuple, Optional

from lt_gradlt import GradLTEncoder, GradLTDecoder


# ============================================================================
# Protocol Constants
# ============================================================================

MAGIC_BYTES    = b'GRADLT01'    # 8-byte protocol magic
SYMBOL_SIZE    = 256            # Default bytes per LT source symbol
OVERHEAD_RATIO = 1.05           # Legacy flat overhead ratio (kept for any
                                 # caller that still wants a fixed multiplier
                                 # via GradLTCodec(overhead_ratio=...)).
                                 # By default we now use compute_min_overhead()
                                 # below instead, which sends far fewer extra
                                 # packets while remaining reliable — see that
                                 # function's docstring for how it was tuned.
MAX_K          = 2200           # Soft cap on source symbols per session.
                                 # NOT a hard data-size limit — see
                                 # GradLTCodec.compute_effective_symbol_size().
                                 # Chosen because the Gaussian-elimination
                                 # decoder fallback (lt_gradlt.py) scales
                                 # roughly O(k^2.3); above ~2000-2500 symbols
                                 # decode time grows from ~1-13s into tens of
                                 # seconds. NEIGHBOR_FMT packs symbol indices
                                 # as unsigned 16-bit, so the true hard limit
                                 # is k < 65536 regardless.
HEADER_FMT     = '!8sIIIId'    # magic, k, symbol_size, data_len, total_packets, checksum_placeholder
PACKET_HDR_FMT = '!IH'         # packet_id (4B), n_neighbors (2B)
NEIGHBOR_FMT   = '!H'          # each neighbor index (2B)

HEADER_SIZE  = struct.calcsize(HEADER_FMT)
PKT_HDR_SIZE = struct.calcsize(PACKET_HDR_FMT)


# ============================================================================
# Minimal Overhead Calculation
# ============================================================================

def compute_min_overhead_packets(k: int) -> int:
    """
    Compute the minimum number of *extra* packets (beyond k) needed for
    GradLTDecoder to reliably reconstruct all k symbols, now that the
    decoder falls back to GF(2) Gaussian elimination whenever peeling
    stalls (see lt_gradlt.py). Because that fallback can use ANY
    full-rank set of packets — not just ones that happen to peel — far
    less overhead is needed than the old flat 1.05-1.40x ratio.

    This formula was empirically tuned by sweeping k from 10 to 1000+
    and measuring decode success rate over many random trials at each
    (k, extra) pair; the chosen constants gave 20/20 successes at every
    tested k with some safety margin above the observed minimum:

        k=10   -> ratio ~3.0x   (tiny files inherently need more relative
                                  redundancy — expected for LT-style codes)
        k=100  -> ratio ~1.22x
        k=596  -> ratio ~1.065x  (vs. 1.40x previously configured)
        k=1000 -> ratio ~1.047x

    Returns:
        Number of extra packets to send in addition to k.
    """
    extra = max(20, int(1.2 * (k ** 0.5)) + 10)
    return extra


# ============================================================================
# Session Header
# ============================================================================

def build_session_header(k: int, symbol_size: int, data_len: int,
                         total_packets: int, data_checksum: bytes) -> bytes:
    """
    Build the session header sent before any data packets.
    
    Format (big-endian):
        8B  magic
        4B  k (source symbols)
        4B  symbol_size
        4B  data_len (original bytes)
        4B  total_packets
        8B  data_checksum (first 8 bytes of SHA256)
    """
    checksum_int = int.from_bytes(data_checksum[:8], 'big')
    hdr = struct.pack('!8sIIII',
                      MAGIC_BYTES, k, symbol_size, data_len, total_packets)
    hdr += data_checksum[:8]
    return hdr


def parse_session_header(raw: bytes) -> Optional[dict]:
    """
    Parse session header bytes.
    
    Returns:
        dict with keys: magic, k, symbol_size, data_len, total_packets, checksum
        or None if invalid magic
    """
    expected_size = 8 + 4 + 4 + 4 + 4 + 8  # = 32 bytes
    if len(raw) < expected_size:
        return None

    magic   = raw[0:8]
    k       = int.from_bytes(raw[8:12],  'big')
    sym_sz  = int.from_bytes(raw[12:16], 'big')
    dlen    = int.from_bytes(raw[16:20], 'big')
    total   = int.from_bytes(raw[20:24], 'big')
    chk     = raw[24:32]

    if magic != MAGIC_BYTES:
        return None

    return {
        "magic":         magic,
        "k":             k,
        "symbol_size":   sym_sz,
        "data_len":      dlen,
        "total_packets": total,
        "checksum":      chk,
    }


# ============================================================================
# Packet Serialization
# ============================================================================

def serialize_packet(packet_id: int, neighbors: List[int], data: bytes) -> bytes:
    """
    Serialize one encoded packet to bytes for network transmission.
    
    Format:
        4B  packet_id
        2B  n_neighbors
        2B  × n_neighbors  neighbor indices
        NB  XOR data (symbol_size bytes)
    
    Args:
        packet_id: Unique packet identifier
        neighbors: List of source symbol indices
        data: XOR-encoded data bytes
    Returns:
        Raw bytes for transmission
    """
    n = len(neighbors)
    header = struct.pack('!IH', packet_id, n)
    neighbor_bytes = struct.pack(f'!{n}H', *neighbors)
    return header + neighbor_bytes + data


def deserialize_packet(raw: bytes, symbol_size: int) -> Optional[Tuple[int, int, List[int], bytes]]:
    """
    Deserialize a received packet.
    
    Returns:
        (packet_id, degree, neighbors, data) or None if malformed
    """
    if len(raw) < 6:
        return None

    packet_id = int.from_bytes(raw[0:4], 'big')
    n_neighbors = int.from_bytes(raw[4:6], 'big')

    if n_neighbors < 1 or n_neighbors > 500:
        return None

    neighbor_end = 6 + 2 * n_neighbors
    if len(raw) < neighbor_end + symbol_size:
        return None

    neighbors = list(struct.unpack(f'!{n_neighbors}H', raw[6:neighbor_end]))
    data = raw[neighbor_end:neighbor_end + symbol_size]

    return (packet_id, n_neighbors, neighbors, bytes(data))


# ============================================================================
# High-Level Codec Interface
# ============================================================================

class GradLTCodec:
    """
    High-level GradLT encoder/decoder interface for WiFi transfer.
    """

    def __init__(self, symbol_size: int = SYMBOL_SIZE,
                 overhead_ratio: Optional[float] = None):
        """
        Args:
            symbol_size: Bytes per LT source symbol.
            overhead_ratio: If given, use this flat multiplier (k * ratio)
                for total packet count — same behavior as before. If left
                as None (the default), use compute_min_overhead_packets()
                instead, which sends substantially fewer packets while
                remaining reliable thanks to the decoder's Gaussian-
                elimination fallback.
        """
        self.symbol_size = symbol_size
        self.overhead_ratio = overhead_ratio

    def compute_k(self, data_len: int, symbol_size: Optional[int] = None) -> int:
        """Compute number of source symbols needed for given data length,
        at a given symbol_size (defaults to self.symbol_size)."""
        sym = symbol_size if symbol_size is not None else self.symbol_size
        k = (data_len + sym - 1) // sym
        return max(2, k)

    def compute_effective_symbol_size(self, data_len: int) -> int:
        """
        Pick the symbol_size actually used for this transfer.

        BUG FIX: previously, compute_k() silently clamped k to MAX_K,
        which meant any file bigger than MAX_K * symbol_size (e.g. with
        the default 256-byte symbols, anything over ~500KB) had the
        excess bytes silently dropped before encoding even started —
        no error, just quiet data loss/truncation on transfer.

        Instead, if the requested symbol_size would push k above
        MAX_K, we scale symbol_size up just enough to keep k within
        the fast/well-tested range. The receiver always reads the
        actual symbol_size back out of the session header, so this is
        fully transparent — no data is ever dropped.
        """
        sym = self.symbol_size
        k = self.compute_k(data_len, sym)
        if k <= MAX_K:
            return sym
        # Scale symbol_size up so k drops to MAX_K (round up to be safe)
        sym = max(sym, (data_len + MAX_K - 1) // MAX_K)
        return sym

    def encode_file(self, data: bytes) -> Tuple[bytes, List[bytes], dict]:
        """
        Encode raw data into session header + list of serialized packets.
        
        Args:
            data: Raw bytes to transmit
        Returns:
            (session_header_bytes, [packet_bytes, ...], info_dict)
        """
        effective_symbol_size = self.compute_effective_symbol_size(len(data))
        k = self.compute_k(len(data), effective_symbol_size)
        if self.overhead_ratio is not None:
            total_packets = int(k * self.overhead_ratio) + 5
        else:
            total_packets = k + compute_min_overhead_packets(k)

        # Compute checksum of original data
        checksum = hashlib.sha256(data).digest()

        # Encode
        encoder = GradLTEncoder(k, effective_symbol_size)
        encoded_packets = encoder.encode_stream(data, total_packets)
        coverage = encoder.get_tier_coverage()

        # Build session header
        header = build_session_header(k, effective_symbol_size, len(data),
                                      total_packets, checksum)

        # Serialize each packet
        serialized = []
        for pid, degree, neighbors, pkt_data in encoded_packets:
            raw = serialize_packet(pid, neighbors, pkt_data)
            serialized.append(raw)

        info = {
            "k": k,
            "symbol_size": effective_symbol_size,
            "data_len": len(data),
            "total_packets": total_packets,
            "tier_coverage": coverage,
            "checksum_hex": checksum.hex(),
        }

        return header, serialized, info

    def decode_packets(self, header_info: dict,
                       packets_raw: List[bytes]) -> Tuple[Optional[bytes], bool, str]:
        """
        Decode received packets back to original data.
        
        Args:
            header_info: Parsed session header dict
            packets_raw: List of raw serialized packet bytes
        Returns:
            (reconstructed_data, success, message)
        """
        k           = header_info["k"]
        symbol_size = header_info["symbol_size"]
        data_len    = header_info["data_len"]
        expected_ck = header_info["checksum"]

        decoder = GradLTDecoder(k, symbol_size)

        for raw in packets_raw:
            parsed = deserialize_packet(raw, symbol_size)
            if parsed is not None:
                decoder.add_packet(parsed)

        result = decoder.decode()

        if result is None:
            tier_stats = decoder.get_tier_recovery_stats()
            msg = (f"Decoding failed. Received {len(packets_raw)} packets for k={k}. "
                   f"Tier stats: {tier_stats}")
            return None, False, msg

        # Trim to original size
        reconstructed = result[:data_len]

        # Verify checksum
        actual_ck = hashlib.sha256(reconstructed).digest()[:8]
        if actual_ck != expected_ck:
            return reconstructed, False, "Checksum mismatch — data may be corrupted"

        tier_stats = decoder.get_tier_recovery_stats()
        msg = (f"Success! Decoded {data_len} bytes from {len(packets_raw)} packets (k={k}). "
               f"Critical tier: {tier_stats.get('critical_rate', 0):.1%}")

        return reconstructed, True, msg
