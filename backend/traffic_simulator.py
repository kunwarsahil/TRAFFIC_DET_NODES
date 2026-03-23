"""
traffic_simulator.py
====================
Generates simulated random vehicle counts for every intersection node,
runs them through the density/signal pipeline, and stores the results
for the dashboard to consume.

This allows the dashboard to show live-looking traffic data even when
no video feeds are connected.  One node can still be overridden with
real detection data from a video upload.
"""

import random
import asyncio
import time
from typing import Dict, Any, Optional

from traffic_engine.density_calculator import calculate_density
from traffic_engine.signal_optimizer import optimize_signal_timings
from traffic_engine.emergency_route import INTERSECTION_COORDS
from utils.logger import get_logger

logger = get_logger(__name__)

# All intersection node IDs from the city graph
NODE_IDS = list(INTERSECTION_COORDS.keys())

# Realistic random ranges for vehicle counts per node
# Calibrated so weighted PCU load stays 1–16 out of lane_capacity=20
#   → density 5–80%, giving a mix of LOW / MEDIUM / HIGH, rarely SEVERE
# PCU weights: cars=1.0, buses=2.5, trucks=2.0, motorcycles=0.5
VEHICLE_RANGES = {
    "cars":        (1, 8),     # 1–8 PCU
    "buses":       (0, 2),     # 0–5 PCU
    "trucks":      (0, 1),     # 0–2 PCU
    "motorcycles": (0, 6),     # 0–3 PCU
}
# Max weighted load ≈ 8 + 5 + 2 + 3 = 18 PCU → 90% (HIGH)
# Average weighted load ≈ 4.5 + 2.5 + 1 + 1.5 = 9.5 PCU → 47% (MEDIUM)
# Min weighted load ≈ 1 + 0 + 0 + 0 = 1 PCU → 5% (LOW)


# ═══════════════════════════════════════════════════════════════════════════════
# SIMULATION STATE
# ═══════════════════════════════════════════════════════════════════════════════

simulation_state: Dict[str, Any] = {
    "running": False,
    "tick": 0,
    "last_updated": None,
    "nodes": {},           # node_id -> { vehicle_counts, density, congestion_level }
    "signal_plan": None,   # aggregated signal plan across all nodes
    "override_node": None, # node_id that uses real video data (skip sim for it)
}

_sim_task: Optional[asyncio.Task] = None


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _random_vehicle_counts() -> Dict[str, int]:
    """Generate random vehicle counts within realistic ranges."""
    counts = {}
    for vtype, (lo, hi) in VEHICLE_RANGES.items():
        counts[vtype] = random.randint(lo, hi)
    counts["total_vehicles"] = sum(counts.values())
    return counts


def _vary_counts(prev: Dict[str, int], drift: float = 0.25) -> Dict[str, int]:
    """
    Generate new counts by applying small random drift (±drift%) to previous
    values, keeping the data looking like a smooth live feed.
    """
    counts = {}
    for vtype, (lo, hi) in VEHICLE_RANGES.items():
        old_val = prev.get(vtype, random.randint(lo, hi))
        delta = int(old_val * drift)
        new_val = old_val + random.randint(-delta, delta)
        counts[vtype] = max(lo, min(hi, new_val))
    counts["total_vehicles"] = sum(counts.values())
    return counts


# ═══════════════════════════════════════════════════════════════════════════════
# CORE: run one simulation tick
# ═══════════════════════════════════════════════════════════════════════════════

def run_simulation_tick() -> Dict[str, Any]:
    """
    Generate (or update) random vehicle data for every node,
    compute density + signal plan, and update simulation_state.
    """
    override = simulation_state.get("override_node")
    nodes: Dict[str, Any] = {}

    for node_id in NODE_IDS:
        # Skip the override node — it gets real data from video detection
        if node_id == override and node_id in simulation_state.get("nodes", {}):
            nodes[node_id] = simulation_state["nodes"][node_id]
            continue

        # Get previous counts for smooth drift, or generate fresh
        prev_node = simulation_state.get("nodes", {}).get(node_id)
        if prev_node and "vehicle_counts" in prev_node:
            counts = _vary_counts(prev_node["vehicle_counts"])
        else:
            counts = _random_vehicle_counts()

        # Run through density calculator
        density = calculate_density(counts, lane_capacity=20)

        nodes[node_id] = {
            "vehicle_counts": counts,
            "density_percent": density["density_percent"],
            "congestion_level": density["congestion_level"],
            "weighted_load": density["weighted_load"],
            "density_result": density,
        }

    # Build a lane-density dict for the signal optimizer
    # Map each node to a "lane" so the signal optimizer can generate timings
    lane_density_data = {}
    for node_id, node_data in nodes.items():
        lane_density_data[f"lane_{node_id}"] = {
            "density_percent": node_data["density_percent"],
            "congestion_level": node_data["congestion_level"],
        }

    signal_plan = optimize_signal_timings(lane_density_data)

    # Update state
    simulation_state["tick"] += 1
    simulation_state["last_updated"] = time.time()
    simulation_state["nodes"] = nodes
    simulation_state["signal_plan"] = signal_plan

    logger.info(
        f"Simulation tick #{simulation_state['tick']} — "
        f"{len(nodes)} nodes updated"
    )

    return simulation_state


# ═══════════════════════════════════════════════════════════════════════════════
# BACKGROUND LOOP
# ═══════════════════════════════════════════════════════════════════════════════

async def _simulation_loop(interval: float = 5.0):
    """Background async loop that runs a simulation tick every `interval` seconds."""
    logger.info(f"Simulation loop started (interval={interval}s)")
    while simulation_state["running"]:
        try:
            run_simulation_tick()
        except Exception as e:
            logger.error(f"Simulation tick error: {e}")
        await asyncio.sleep(interval)
    logger.info("Simulation loop stopped")


def start_simulation(interval: float = 5.0):
    """Start the background simulation task."""
    global _sim_task

    if simulation_state["running"]:
        return {"status": "already_running", "tick": simulation_state["tick"]}

    simulation_state["running"] = True
    # Run first tick immediately so there's data right away
    run_simulation_tick()

    loop = asyncio.get_event_loop()
    _sim_task = loop.create_task(_simulation_loop(interval))

    return {"status": "started", "tick": simulation_state["tick"]}


def stop_simulation():
    """Stop the background simulation task."""
    global _sim_task

    simulation_state["running"] = False
    if _sim_task and not _sim_task.done():
        _sim_task.cancel()
    _sim_task = None

    return {"status": "stopped", "tick": simulation_state["tick"]}


def get_simulation_state() -> Dict[str, Any]:
    """Return the current simulation state for the API."""
    return {
        "running": simulation_state["running"],
        "tick": simulation_state["tick"],
        "last_updated": simulation_state["last_updated"],
        "nodes": simulation_state["nodes"],
        "signal_plan": simulation_state["signal_plan"],
    }


def set_override_node(node_id: Optional[str]):
    """Mark a node as overridden by real video detection data."""
    simulation_state["override_node"] = node_id


def update_node_with_real_data(node_id: str, vehicle_counts: Dict[str, int], density_result: Dict[str, Any]):
    """Update a specific node with real detection data (from video)."""
    simulation_state["nodes"][node_id] = {
        "vehicle_counts": vehicle_counts,
        "density_percent": density_result["density_percent"],
        "congestion_level": density_result["congestion_level"],
        "weighted_load": density_result["weighted_load"],
        "density_result": density_result,
        "source": "video_detection",
    }
