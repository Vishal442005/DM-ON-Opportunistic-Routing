"""
Fine-Grained 4-State Energy Accounting Model for DTN Mules
Inspired by Shah et al. (2024) [arXiv:2406.03580]

Provides empirical energy modeling across 4 distinct operational states:
1. P_idle (Deep sleep / low power radio listening)
2. P_scan (Active beacon discovery and neighbor handshaking)
3. P_tx (Active RF packet transmission under Nakagami-m fading)
4. P_rx (Active RF packet reception and symbol buffer processing)
"""

from typing import Dict


class MuleEnergyTracker:
    """
    Tracks energy expenditure across states and computes energy efficiency metrics.
    Default parameters based on standard 802.11p / BLE mobile IoT hardware:
    P_idle = 15 mW, P_scan = 120 mW, P_tx = 380 mW, P_rx = 210 mW, Battery = 36000 Joules (10 Wh)
    """
    def __init__(self, p_idle_mw: float = 15.0, p_scan_mw: float = 120.0, p_tx_mw: float = 380.0, p_rx_mw: float = 210.0, battery_joules: float = 36000.0):
        self.P_idle = p_idle_mw / 1000.0  # Watts (J/s)
        self.P_scan = p_scan_mw / 1000.0
        self.P_tx = p_tx_mw / 1000.0
        self.P_rx = p_rx_mw / 1000.0
        self.battery_capacity = battery_joules
        
        # State duration accumulators (seconds)
        self.t_idle = 0.0
        self.t_scan = 0.0
        self.t_tx = 0.0
        self.t_rx = 0.0
        
        # Metrics
        self.bundles_delivered = 0
        self.symbols_transmitted = 0

    def record_activity(self, state: str, duration_sec: float):
        """Records duration spent in an operational state."""
        if state == "idle":
            self.t_idle += duration_sec
        elif state == "scan":
            self.t_scan += duration_sec
        elif state == "tx":
            self.t_tx += duration_sec
        elif state == "rx":
            self.t_rx += duration_sec

    def record_delivery(self, num_bundles: int = 1):
        self.bundles_delivered += num_bundles

    def get_energy_breakdown(self) -> Dict[str, float]:
        """Calculates energy spent in Joules per state and overall."""
        e_idle = self.t_idle * self.P_idle
        e_scan = self.t_scan * self.P_scan
        e_tx = self.t_tx * self.P_tx
        e_rx = self.t_rx * self.P_rx
        e_total = e_idle + e_scan + e_tx + e_rx
        
        remaining_battery = max(0.0, self.battery_capacity - e_total)
        battery_pct = (remaining_battery / self.battery_capacity) * 100.0
        
        j_per_bundle = (e_total / self.bundles_delivered) if self.bundles_delivered > 0 else float("inf")
        
        return {
            "energy_idle_joules": float(e_idle),
            "energy_scan_joules": float(e_scan),
            "energy_tx_joules": float(e_tx),
            "energy_rx_joules": float(e_rx),
            "energy_total_joules": float(e_total),
            "remaining_battery_pct": float(battery_pct),
            "joules_per_delivered_bundle": float(j_per_bundle)
        }
