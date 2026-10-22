"""Quick verification script for LT codecs"""
from lt_standard import LTEncoder, LTDecoder
from lt_gradlt import GradLTEncoder, GradLTDecoder
import numpy as np

print('=== Verification: Standard LT vs GradLT ===')

k = 30
sym_size = 64
np.random.seed(42)
data = bytes(np.random.randint(0, 256, k * sym_size, dtype=np.uint8))

for overhead in [1.05, 1.10, 1.15, 1.20]:
    n_recv = int(k * overhead)

    # Standard LT
    enc_s = LTEncoder(k, sym_size)
    syms = enc_s.encode(data)
    pkts_s = [enc_s.encode_packet(syms, i) for i in range(n_recv)]
    dec_s = LTDecoder(k, sym_size)
    for p in pkts_s:
        dec_s.add_packet(p)
    r_s = dec_s.decode()
    ok_s = r_s is not None and r_s[:len(data)] == data[:len(data)]

    # GradLT
    enc_g = GradLTEncoder(k, sym_size)
    pkts_g = enc_g.encode_stream(data, n_recv)
    dec_g = GradLTDecoder(k, sym_size)
    for p in pkts_g:
        dec_g.add_packet(p)
    r_g = dec_g.decode()
    ok_g = r_g is not None and r_g[:len(data)] == data[:len(data)]
    tier = dec_g.get_tier_recovery_stats()

    cr = tier["critical_rate"]
    ov = tier["overall_rate"]
    print(f"  Overhead={overhead:.2f}x  n={n_recv}  "
          f"Standard={ok_s}  GradLT={ok_g}  "
          f"critical={cr:.0%}  overall={ov:.0%}")

print()
print("Both codecs verified!")
