"""Warehouse coordinates used by both the simulator and digital twin."""

from heapq import heappop, heappush

WIDTH, DEPTH = 24, 16
DOCK, PACK, DISPATCH = (1, 1), (21, 10), (22, 14)
CHARGERS = tuple((2 + index * 3, 14) for index in range(6))

ZONES = (
    {"id": "receiving", "name": "Receiving", "x": 0, "z": 0, "w": 4, "d": 5, "capacity": 240, "colour": "#2187c9"},
    {"id": "cold", "name": "Cold storage", "x": 4, "z": 0, "w": 7, "d": 6, "capacity": 420, "colour": "#06b6d4"},
    {"id": "golden", "name": "Golden zone", "x": 11, "z": 0, "w": 12, "d": 6, "capacity": 1_700, "colour": "#3b82f6"},
    {"id": "bulk", "name": "Bulk storage", "x": 4, "z": 7, "w": 15, "d": 5, "capacity": 2_600, "colour": "#6366f1"},
    {"id": "packing", "name": "Packing", "x": 19, "z": 7, "w": 5, "d": 4, "capacity": 80, "colour": "#14b8a6"},
    {"id": "dispatch", "name": "Dispatch", "x": 19, "z": 11, "w": 5, "d": 5, "capacity": 100, "colour": "#0ea5e9"},
    {"id": "charging", "name": "Charging", "x": 0, "z": 13, "w": 19, "d": 3, "capacity": 6, "colour": "#a78bfa"},
)
RACKS = tuple(
    {"id": f"{prefix}{index+1:02}", "zone": zone, "x": x, "z": z,
     "access": (x, z + 1)}
    for zone, prefix, row, columns in (
        ("cold", "C", 2, (5, 7, 9)),
        ("golden", "G", 2, (12, 14, 16, 18, 20)),
        ("bulk", "B", 8, (5, 7, 9, 11, 13, 15, 17)),
    )
    for index, (x, z) in enumerate((x, z) for z in (row, row + 2) for x in columns)
)
BLOCKED = frozenset((rack["x"], rack["z"]) for rack in RACKS)


def zone_at(x: int, z: int) -> str | None:
    return next((zone["id"] for zone in ZONES
                 if zone["x"] <= x < zone["x"] + zone["w"] and zone["z"] <= z < zone["z"] + zone["d"]), None)


def route(start: tuple[int, int], goal: tuple[int, int], occupied=(), congestion=None) -> list:
    """Return an A* route excluding occupied cells and static rack footprints."""
    unavailable = BLOCKED.union(occupied) - {start}
    if goal in unavailable:
        return []
    costs = congestion or {}
    previous = {}
    distances = {start: 0}
    frontier = [(0, 0, start)]
    while frontier:
        _, distance, cell = heappop(frontier)
        if distance != distances[cell]:
            continue
        if cell == goal:
            result = [cell]
            while cell != start:
                cell = previous[cell]
                result.append(cell)
            return result[::-1]
        x, z = cell
        for neighbour in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            nx, nz = neighbour
            if not (0 <= nx < WIDTH and 0 <= nz < DEPTH) or neighbour in unavailable:
                continue
            cost = distance + 1 + min(costs.get(neighbour, 0), 3)
            if cost < distances.get(neighbour, float("inf")):
                distances[neighbour] = cost
                previous[neighbour] = cell
                heuristic = abs(nx - goal[0]) + abs(nz - goal[1])
                heappush(frontier, (cost + heuristic, cost, neighbour))
    return []
