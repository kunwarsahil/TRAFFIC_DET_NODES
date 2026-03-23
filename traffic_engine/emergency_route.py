"""
emergency_route.py
==================
Green corridor generator for emergency vehicles.

When an ambulance / fire truck / police car is detected, this module:
  1. Looks up the road network graph (``build_city_graph``).
  2. Computes the fastest route via **Dijkstra** (``calculate_fastest_route``).
  3. Generates a signal plan that turns every intersection along the
     route to GREEN (``generate_green_corridor``).
  4. Overrides the normal signal optimizer (``activate_emergency_mode``).
  5. Returns visualisation-ready coordinate data for the dashboard.

City graph model
----------------
  • **Nodes** = intersections, each with ``(lat, lon)`` for map display.
  • **Edges** = road segments, weighted by travel time in seconds.

Usage
-----
    from traffic_engine.emergency_route import (
        build_city_graph,
        calculate_fastest_route,
        generate_green_corridor,
        activate_emergency_mode,
    )

    graph = build_city_graph()
    route = calculate_fastest_route(graph, "A", "Hospital")
    corridor = generate_green_corridor(route, graph)
    override = activate_emergency_mode(route, graph)

Standalone test:
    python -m traffic_engine.emergency_route
    python traffic_engine/emergency_route.py
"""

from typing import Dict, List, Any, Optional, Tuple
import networkx as nx

from utils.logger import get_logger

logger = get_logger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
# CITY GRAPH — build_city_graph()
# ═══════════════════════════════════════════════════════════════════════════════

# Simulated GPS coordinates for dashboard map visualisation
# (lat, lon) — placed around a fictional downtown grid
INTERSECTION_COORDS: Dict[str, Tuple[float, float]] = {
    "A":        (28.6139, 77.2090),   # north-west
    "B":        (28.6145, 77.2120),   # north
    "C":        (28.6130, 77.2150),   # north-east
    "D":        (28.6110, 77.2090),   # west
    "E":        (28.6115, 77.2125),   # centre
    "F":        (28.6105, 77.2155),   # east
    "G":        (28.6090, 77.2100),   # south-west
    "H":        (28.6085, 77.2135),   # south
    "Hospital": (28.6070, 77.2160),   # south-east  (destination)
}


def build_city_graph() -> nx.Graph:
    """
    Build a weighted undirected road network for the simulated city.

    Returns
    -------
    nx.Graph
        Nodes carry ``pos`` (lat, lon) as metadata.
        Edges carry ``weight`` = travel time in seconds and ``distance``
        in metres (approximate).

    Graph layout::

        A ──── B ──── C
        │      │      │
        D ──── E ──── F
        │      │      │
        G ──── H ── Hospital

    TODO: Replace with real OpenStreetMap data via ``osmnx`` for production.
    """
    G = nx.Graph()

    # ── Add intersections (nodes) ────────────────────────────────────────────
    for node_id, (lat, lon) in INTERSECTION_COORDS.items():
        G.add_node(node_id, pos=(lat, lon))

    # ── Add roads (edges) ────────────────────────────────────────────────────
    # (node_a, node_b, travel_time_seconds, distance_metres)
    roads = [
        # Row 1: A — B — C
        ("A", "B", 30, 400),
        ("B", "C", 25, 350),
        # Row 2: D — E — F
        ("D", "E", 20, 300),
        ("E", "F", 25, 350),
        # Row 3: G — H — Hospital
        ("G", "H", 30, 400),
        ("H", "Hospital", 20, 280),
        # Column 1: A — D — G
        ("A", "D", 35, 450),
        ("D", "G", 30, 400),
        # Column 2: B — E — H
        ("B", "E", 25, 350),
        ("E", "H", 20, 280),
        # Column 3: C — F — Hospital
        ("C", "F", 30, 380),
        ("F", "Hospital", 25, 320),
        # Diagonal shortcut: A — E (fast inner road)
        ("A", "E", 22, 280),
        # Diagonal shortcut: E — Hospital
        ("E", "Hospital", 35, 500),
    ]

    for u, v, travel_time, distance in roads:
        G.add_edge(u, v, weight=travel_time, distance=distance)

    logger.info(
        f"City graph built — {G.number_of_nodes()} intersections, "
        f"{G.number_of_edges()} road segments"
    )
    return G


# ═══════════════════════════════════════════════════════════════════════════════
# ROUTE: calculate_fastest_route()
# ═══════════════════════════════════════════════════════════════════════════════

def calculate_fastest_route(
    graph: nx.Graph,
    start: str,
    destination: str = "Hospital",
) -> List[str]:
    """
    Compute the fastest route (minimum travel time) using **Dijkstra**.

    Parameters
    ----------
    graph : nx.Graph
        City road network from ``build_city_graph()``.
    start : str
        Source intersection ID.
    destination : str
        Target intersection ID (default ``"Hospital"``).

    Returns
    -------
    list[str]
        Ordered list of intersection IDs forming the shortest path.
        Empty list if no path exists.
    """
    try:
        route = nx.dijkstra_path(graph, source=start, target=destination, weight="weight")
        travel_time = nx.dijkstra_path_length(graph, source=start, target=destination, weight="weight")
        logger.info(
            f"Fastest route: {' → '.join(route)}  "
            f"(estimated {travel_time}s)"
        )
        return route
    except nx.NetworkXNoPath:
        logger.error(f"No path from {start} to {destination}")
        return []
    except nx.NodeNotFound as e:
        logger.error(f"Node not found: {e}")
        return []


# ═══════════════════════════════════════════════════════════════════════════════
# CORRIDOR: generate_green_corridor()
# ═══════════════════════════════════════════════════════════════════════════════

def generate_green_corridor(
    route: List[str],
    graph: nx.Graph,
) -> Dict[str, Any]:
    """
    Create a signal override plan that turns every intersection on the
    emergency route to GREEN and everything else to RED.

    Parameters
    ----------
    route : list[str]
        Ordered intersection IDs from ``calculate_fastest_route()``.
    graph : nx.Graph
        City graph (used to enumerate all intersections).

    Returns
    -------
    dict
        {
            "corridor_signals": {
                "A": "GREEN",       ← on route
                "B": "GREEN",
                "D": "RED",         ← not on route
                ...
            },
            "route": ["A", "B", ...],
            "estimated_travel_time": int,     # seconds
            "total_distance": int,            # metres
        }
    """
    if not route:
        return {
            "corridor_signals": {},
            "route": [],
            "estimated_travel_time": 0,
            "total_distance": 0,
        }

    all_nodes = list(graph.nodes)
    route_set = set(route)

    # ── Signal plan ──────────────────────────────────────────────────────────
    corridor_signals: Dict[str, str] = {}
    for node in all_nodes:
        corridor_signals[node] = "GREEN" if node in route_set else "RED"

    # ── Travel stats ─────────────────────────────────────────────────────────
    travel_time = 0
    total_distance = 0
    for i in range(len(route) - 1):
        edge_data = graph.get_edge_data(route[i], route[i + 1], default={})
        travel_time += edge_data.get("weight", 0)
        total_distance += edge_data.get("distance", 0)

    logger.info(
        f"Green corridor → {len(route)} intersections GREEN, "
        f"{len(all_nodes) - len(route)} RED  "
        f"(ETA {travel_time}s, {total_distance}m)"
    )

    return {
        "corridor_signals": corridor_signals,
        "route": route,
        "estimated_travel_time": travel_time,
        "total_distance": total_distance,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# OVERRIDE: activate_emergency_mode()
# ═══════════════════════════════════════════════════════════════════════════════

def activate_emergency_mode(
    route: List[str],
    graph: nx.Graph,
) -> Dict[str, Any]:
    """
    Full emergency activation — generates the green corridor **and**
    produces all data needed by the signal controller and the dashboard.

    This is the single entry-point that the API / detection callback
    should call.

    Parameters
    ----------
    route : list[str]
        Emergency route from ``calculate_fastest_route()``.
    graph : nx.Graph
        City graph.

    Returns
    -------
    dict
        {
            "status": "EMERGENCY_ACTIVE",
            "corridor": { ...green_corridor dict... },
            "visualization": {
                "route_coords": [(lat, lon), ...],
                "all_intersection_coords": { id: (lat, lon), ...},
                "red_intersections": [ids...],
                "green_intersections": [ids...],
            },
        }
    """
    logger.warning("🚨 EMERGENCY MODE ACTIVATED")

    # ── Corridor ─────────────────────────────────────────────────────────────
    corridor = generate_green_corridor(route, graph)

    # ── Visualisation data ───────────────────────────────────────────────────
    route_coords = []
    for node in route:
        pos = graph.nodes[node].get("pos")
        if pos:
            route_coords.append({"id": node, "lat": pos[0], "lon": pos[1]})

    all_coords = {}
    for node in graph.nodes:
        pos = graph.nodes[node].get("pos")
        if pos:
            all_coords[node] = {"lat": pos[0], "lon": pos[1]}

    green_intersections = [n for n, s in corridor["corridor_signals"].items() if s == "GREEN"]
    red_intersections   = [n for n, s in corridor["corridor_signals"].items() if s == "RED"]

    result = {
        "status": "EMERGENCY_ACTIVE",
        "corridor": corridor,
        "visualization": {
            "route_coords": route_coords,
            "all_intersection_coords": all_coords,
            "green_intersections": green_intersections,
            "red_intersections": red_intersections,
        },
    }

    logger.warning(
        f"🚑 Green corridor: {' → '.join(route)}  |  "
        f"ETA {corridor['estimated_travel_time']}s  |  "
        f"{corridor['total_distance']}m"
    )

    return result


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER: deactivate emergency mode
# ═══════════════════════════════════════════════════════════════════════════════

def deactivate_emergency_mode(graph: nx.Graph) -> Dict[str, str]:
    """
    Reset all intersections back to normal (signal optimizer takes over).

    Returns
    -------
    dict
        { intersection_id: "NORMAL", ... }
    """
    normal_state = {node: "NORMAL" for node in graph.nodes}
    logger.info("✅ Emergency mode deactivated — signals returned to normal")
    return normal_state


# ═══════════════════════════════════════════════════════════════════════════════
# STANDALONE TEST — python traffic_engine/emergency_route.py
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import json

    print("=" * 62)
    print("  🚨 Emergency Route Engine (test mode)")
    print("=" * 62)

    # ── Build city ───────────────────────────────────────────────────────────
    print("\n🏙️  Building city road network …")
    city = build_city_graph()
    print(f"   Intersections: {list(city.nodes)}")
    print(f"   Roads:         {city.number_of_edges()}")

    # ── Scenario 1: Ambulance at A → Hospital ────────────────────────────────
    print("\n" + "─" * 62)
    print("  🚑 SCENARIO 1 — Ambulance at intersection A → Hospital")
    print("─" * 62)

    route = calculate_fastest_route(city, "A", "Hospital")
    if route:
        print(f"\n  ✅ Route: {' → '.join(route)}")

        result = activate_emergency_mode(route, city)
        corridor = result["corridor"]

        print(f"\n  🕐 Estimated travel time: {corridor['estimated_travel_time']}s")
        print(f"  📏 Total distance:        {corridor['total_distance']}m")

        print("\n  🚦 Signal states:")
        for intersection, signal in corridor["corridor_signals"].items():
            icon = "🟢" if signal == "GREEN" else "🔴"
            print(f"     {icon} {intersection:<12} → {signal}")

        print("\n  🗺️  Route coordinates (for dashboard map):")
        for point in result["visualization"]["route_coords"]:
            print(f"     📍 {point['id']:<12} ({point['lat']:.4f}, {point['lon']:.4f})")

    # ── Scenario 2: Fire truck at G → Hospital ───────────────────────────────
    print("\n" + "─" * 62)
    print("  🚒 SCENARIO 2 — Fire truck at intersection G → Hospital")
    print("─" * 62)

    route2 = calculate_fastest_route(city, "G", "Hospital")
    if route2:
        print(f"\n  ✅ Route: {' → '.join(route2)}")
        result2 = activate_emergency_mode(route2, city)
        print(f"  🕐 ETA: {result2['corridor']['estimated_travel_time']}s")

        print("\n  🚦 Signal states:")
        for intersection, signal in result2["corridor"]["corridor_signals"].items():
            icon = "🟢" if signal == "GREEN" else "🔴"
            print(f"     {icon} {intersection:<12} → {signal}")

    # ── Deactivate ───────────────────────────────────────────────────────────
    print("\n" + "─" * 62)
    print("  ✅ Deactivating emergency mode …")
    normal = deactivate_emergency_mode(city)
    print(f"  All intersections reset: {list(normal.values())[0]}")

    print("\n" + "=" * 62)
    print("  ✅ All scenarios completed successfully")
    print("=" * 62)
