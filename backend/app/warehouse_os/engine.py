"""Deterministic fulfillment and AGV operations in the isolated warehouse simulator."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from math import ceil
from statistics import mean

from .layout import CHARGERS, DEPTH, DISPATCH, DOCK, PACK, RACKS, WIDTH, ZONES, route, zone_at

INDIA = timezone(timedelta(hours=5, minutes=30))
TICK_SECONDS = 2.5
PIPELINE = (
    "Goods received", "Receiving checks", "Inventory reconciled", "Stock slotted",
    "Order received", "Pick and pack", "Dispatch and label", "Learning feedback",
)

# ID, name, policy label, default, minimum, maximum, unit.
AGENTS = (
    ("twin", "Warehouse Digital Twin Agent", "Alert at utilization", 85, 50, 100, "%"),
    ("inventory", "Inventory Agent", "Flag count variance", 1, 1, 50, "units"),
    ("cost", "Cost Agent", "Comparison cost per pick", 7, 0, 100, "₹"),
    ("risk", "Risk Agent", "Cold-chain alert", 6, 3, 12, "°C"),
    ("slow", "Slow Moving Agent", "Slow velocity", 3, 0, 30, "units/day"),
    ("fast", "Fast Moving Agent", "Fast velocity", 12, 1, 100, "units/day"),
    ("expiry", "Expiry Center Agent", "Expiry alert horizon", 14, 1, 90, "days"),
    ("promotion", "Promotion Center Agent", "Markdown review horizon", 4, 1, 14, "days"),
    ("purchase", "Purchase Agent", "Reorder safety margin", 15, 0, 100, "%"),
    ("maintenance", "Maintenance Agent", "Send to charge below", 18, 10, 60, "%"),
    ("quality", "Quality Agent", "Minimum remaining shelf life", 1, 1, 30, "days"),
    ("logistics", "Logistics Agent", "Express SLA target", 90, 40, 600, "seconds"),
    ("notification", "Notification Agent", "Alert repeat interval", 20, 5, 180, "ticks"),
    ("energy", "Energy Agent", "Cold set point", 4, 2, 6, "°C"),
    ("dashboard", "Dashboard Agent", "Throughput chart window", 30, 10, 60, "ticks"),
)
POLICIES = {entry[0]: entry[2:] for entry in AGENTS}
TERMINAL = {"dispatched", "rejected"}


def local_day(now):
    return now.astimezone(INDIA).date()


def new_state(catalog, histories, imported_at):
    state = {
        "mode": "simulation",
        "autopilot": False, "manual_run": False,
        "tick": 0, "version": 0, "next_cycle": 0, "next_order": 0, "last_step": 0,
        "next_auto_tick": 1, "date": str(local_day(imported_at)), "last_update": imported_at.isoformat(),
        "temperature": 4.2, "cooling": False, "vibration": 0.35, "pick_latency": 16,
        "sensor_source": "simulated equipment", "anomaly": None,
        "products": catalog, "histories": histories, "orders": [], "cycles": [], "decisions": [],
        "throughput": [], "last_alert": {}, "purchase_drafts": {}, "promotions": [],
        "learning": {"samples": 0, "recent_seconds": [], "estimate": None, "mae": None,
                     "last_outcome": None, "stage": "Collect data"},
        "daily": {"orders": 0, "picked": 0, "dispatched": 0, "on_time": 0, "baseline": 0.0, "cost": 0.0},
        "agents": {
            id: {"id": id, "name": name, "policy": label, "threshold": default,
                 "min": minimum, "max": maximum, "unit": unit, "runs": 0, "successes": 0,
                 "status": "ready", "last_action": None}
            for id, name, label, default, minimum, maximum, unit in AGENTS
        },
        "vehicles": [
            {"id": f"AGV-{index+1:02}", "x": charger[0], "z": charger[1], "battery": 100.0,
             "charger": charger, "goal": None, "route": [], "status": "idle", "order": None,
             "payload": 0, "steps": 0, "waits": 0}
            for index, charger in enumerate(CHARGERS)
        ],
    }
    review_stock(state, imported_at)
    return state


def threshold(state, agent):
    return state["agents"][agent]["threshold"]


def record(state, agent_id, message, *, ok=True, severity="info", show=True):
    agent = state["agents"][agent_id]
    agent["runs"] += 1
    agent["successes"] += int(ok)
    agent["status"] = "ready" if severity == "info" else severity
    agent["last_action"] = message
    if show:
        state["decisions"].append({"tick": state["tick"], "agent": agent["name"], "text": message, "severity": severity})
        state["decisions"] = state["decisions"][-40:]


def mark_cycle(state, cycle, stage, text):
    cycle["stage"] = stage
    cycle["events"].append({"step": stage, "text": text, "tick": state["tick"]})


def find_cycle(state, order):
    return next((cycle for cycle in state["cycles"] if cycle["id"] == order["cycle"]), None)


def product_stock(product):
    return sum(batch["units"] for batch in product["batches"])


def saleable(batch, day):
    return batch["units"] > 0 and not batch["hold"] and (batch["expiry"] is None or batch["expiry"] >= day)


def sellable_stock(state, product, day):
    if state["cooling"] and product["zone"] == "cold":
        return 0
    return max(0, sum(batch["units"] for batch in product["batches"] if saleable(batch, day)) - product["reserved"])


def queue_order(state, sku, units, express=False, cycle=None):
    state["next_order"] += 1
    order = {
        "id": f"NSX-{state['next_order']:05}", "sku": sku, "units": units,
        "priority": "express" if express else "standard", "status": "queued", "vehicle": None,
        "cycle": cycle, "placed_tick": state["tick"], "sla": threshold(state, "logistics") * (1 if express else 2),
        "label": None, "steps": 0, "picked_from": [], "picked_stage": False,
    }
    state["orders"].append(order)
    state["daily"]["orders"] += 1
    return order


def receive_cycle(state, now, sku=None, units=8, barcode=None, expiry=None, damaged=False):
    if not state["products"]:
        raise ValueError("The warehouse catalogue is empty. Load stock into the workspace first.")
    state["next_cycle"] += 1
    sequence = state["next_cycle"]
    if sku is None:
        sku = list(state["products"])[(sequence - 1) % len(state["products"])]
    product = state["products"].get(sku)
    if product is None:
        raise ValueError("This SKU is not in the warehouse catalogue.")
    batch_id = f"R-{sequence:05}"
    today = local_day(now)
    best_before = expiry or (today + timedelta(days=12 if product["zone"] == "cold" else 45)).isoformat()
    scanned = barcode if barcode is not None else product["barcode"]
    cycle = {"id": batch_id, "sku": sku, "stage": 0, "status": "receiving", "events": [], "order": None}
    state["cycles"].append(cycle)
    mark_cycle(state, cycle, 0, f"Dock received {units} units of {sku}.")
    accepted = scanned == product["barcode"] and not damaged and (
        best_before >= (today + timedelta(days=threshold(state, "quality"))).isoformat()
    )
    mark_cycle(state, cycle, 1, f"Barcode, shelf life and condition {'passed' if accepted else 'failed'} the receiving checks.")
    record(state, "quality", f"{batch_id} {'passed receiving checks' if accepted else 'quarantined after receiving checks'}.",
           ok=accepted, severity="info" if accepted else "warning")
    product["batches"].append({"id": batch_id, "units": units, "expiry": best_before, "hold": not accepted})
    if not accepted:
        cycle["status"] = "quarantined"
        return cycle
    mark_cycle(state, cycle, 2, f"{units} units registered. Stock total is {product_stock(product)} units.")
    record(state, "inventory", f"{batch_id} posted to the simulated inventory. {product_stock(product)} on hand.")
    mark_cycle(state, cycle, 3, f"Placed into {product['bin']} in {product['zone']} storage.")
    record(state, "twin", f"{sku} mapped to rack {product['bin']}.", show=False)
    order = queue_order(state, sku, min(2, units), cycle=batch_id)
    cycle["order"] = order["id"]
    cycle["status"] = "fulfillment"
    mark_cycle(state, cycle, 4, f"{order['id']} queued for {order['units']} units.")
    state["manual_run"] = True
    return cycle


def review_stock(state, now):
    day = str(local_day(now))
    cutoff = (local_day(now) + timedelta(days=threshold(state, "expiry"))).isoformat()
    promo_cutoff = (local_day(now) + timedelta(days=threshold(state, "promotion"))).isoformat()
    expiring, held, slow, fast, low, discrepancies = [], [], [], [], [], []
    promos, drafts = [], {}
    zone_stock = Counter()
    for sku, product in state["products"].items():
        zone_stock[product["zone"]] += product_stock(product)
        velocity = product["velocity"]
        available = sellable_stock(state, product, day)
        if abs(product["imported_stock"] - product["imported_batches"]) >= threshold(state, "inventory"):
            discrepancies.append(sku)
        reorder = ceil(max(product["reorder"], product.get("xgb_reorder") or velocity * product["lead_days"])
                       * (1 + threshold(state, "purchase") / 100))
        if available < reorder:
            low.append(sku)
            drafts[sku] = {"sku": sku, "units": reorder - available, "point": reorder, "supplier": product["supplier"]}
        if velocity >= threshold(state, "fast"):
            fast.append(sku)
        if velocity <= threshold(state, "slow"):
            slow.append(sku)
        for batch in product["batches"]:
            expiry = batch["expiry"]
            if not batch["units"]:
                continue
            if batch["hold"] or (expiry and expiry < day):
                held.append(batch["id"])
            elif expiry and expiry <= cutoff:
                expiring.append(batch["id"])
            if expiry and day <= expiry <= promo_cutoff and saleable(batch, day) and available:
                promos.append({"sku": sku, "batch": batch["id"], "expiry": expiry, "units": batch["units"]})
    state["purchase_drafts"] = drafts
    state["promotions"] = promos
    over_capacity = [zone["name"] for zone in ZONES if zone_stock[zone["id"]] * 100 >= zone["capacity"] * threshold(state, "twin")]
    for agent, message, severity in (
        ("twin", f"{len(over_capacity)} zones at or above the utilization threshold.", "warning" if over_capacity else "info"),
        ("inventory", f"{len(discrepancies)} catalogue-to-batch discrepancies at import.", "warning" if discrepancies else "info"),
        ("risk", f"{len(low)} SKUs are below the simulated reorder target.", "warning" if low else "info"),
        ("slow", f"{len(slow)} slow-moving SKUs meet the bulk-slotting threshold.", "info"),
        ("fast", f"{len(fast)} fast-moving SKUs meet the forward-slotting threshold.", "info"),
        ("expiry", f"{len(expiring)} near-expiry lots. {len(held)} held or expired lots excluded from picking.", "warning" if held else "info"),
        ("promotion", f"{len(promos)} sellable lots are eligible for a markdown review.", "info"),
        ("purchase", f"{len(drafts)} simulated replenishment drafts calculated from stock and demand.", "info"),
    ):
        record(state, agent, message, severity=severity, show=False)


def send_to_charge(vehicle):
    vehicle.update(goal=vehicle["charger"], status="returning", route=[])


def vehicle_fault(state):
    vehicle, replacement = state["vehicles"][1], state["vehicles"][4]
    job = next((order for order in state["orders"] if order["id"] == vehicle["order"]), None)
    vehicle.update(battery=6.0, order=None, payload=0)
    send_to_charge(vehicle)
    if job is not None:
        job.update(vehicle=None, status="queued")
        if replacement["status"] == "idle" and replacement["battery"] >= threshold(state, "maintenance"):
            assign(state, replacement, job)
            record(state, "maintenance", f"AGV-02 sent to charge. AGV-05 took over {job['id']}.", severity="warning")
            return
    record(state, "maintenance", "AGV-02 sent to charge. Any unfinished task stays in the dispatch queue.", severity="warning")


def apply_scenario(state, scenario, now):
    state["manual_run"] = True
    if scenario == "flash_surge":
        if not state["products"]:
            raise ValueError("The warehouse catalogue is empty.")
        day = str(local_day(now))
        eligible = sorted((sku for sku, item in state["products"].items() if sellable_stock(state, item, day)),
                          key=lambda sku: -state["products"][sku]["velocity"])
        if not eligible:
            raise ValueError("There is no sellable inventory for the express scenario.")
        for index in range(45):
            queue_order(state, eligible[index % len(eligible)], 1 + index % 2, express=True)
        record(state, "logistics", "Flash surge added 45 express orders. Dispatch priority updated.", severity="warning")
    elif scenario == "temp_spike":
        state.update(temperature=9.4, sensor_source="cold-chain scenario")
        update_cold_chain(state, now)
    elif scenario == "agv_fault":
        vehicle_fault(state)


def update_cold_chain(state, now):
    temperature = state["temperature"]
    if temperature > threshold(state, "risk") and not state["cooling"]:
        state["cooling"] = True
        record(state, "risk", f"Cold storage reached {temperature:.1f} °C. Cold SKUs placed on a simulated picking hold.", severity="critical")
        record(state, "energy", f"Cooling requested. Target {threshold(state, 'energy'):.1f} °C.")
        previous = state["last_alert"].get("cold", -10000)
        if state["tick"] - previous >= threshold(state, "notification"):
            state["last_alert"]["cold"] = state["tick"]
            record(state, "notification", "Cold-chain alert delivered to the operations feed.", severity="warning")
        review_stock(state, now)
    if state["cooling"] and temperature <= min(threshold(state, "risk"), 6):
        state["cooling"] = False
        record(state, "energy", f"Cold storage recovered to {temperature:.1f} °C. Picking hold released.")
        review_stock(state, now)


def assign(state, vehicle, order):
    product = state["products"][order["sku"]]
    vehicle.update(order=order["id"], status="to_pack" if order["picked_stage"] else "to_pick",
                   goal=PACK if order["picked_stage"] else product["access"],
                   payload=order["units"] if order["picked_stage"] else 0)
    order.update(status="assigned", vehicle=vehicle["id"])


def pick(state, vehicle, order, now):
    product = state["products"][order["sku"]]
    day = str(local_day(now))
    if product["zone"] == "cold" and state["cooling"]:
        order.update(status="queued", vehicle=None)
        vehicle.update(order=None, payload=0)
        send_to_charge(vehicle)
        return
    if sellable_stock(state, product, day) < order["units"]:
        order["status"] = "rejected"
        vehicle.update(order=None, payload=0)
        send_to_charge(vehicle)
        record(state, "risk", f"{order['id']} blocked. Insufficient sellable stock for {order['sku']}.", ok=False, severity="warning")
        cycle = find_cycle(state, order)
        if cycle:
            cycle["status"] = "stock exception"
        return
    remaining = order["units"]
    for batch in sorted(product["batches"], key=lambda item: (item["expiry"] or "9999", item["id"])):
        if saleable(batch, day):
            allocated = min(remaining, batch["units"])
            batch["units"] -= allocated
            order["picked_from"].append({"batch": batch["id"], "units": allocated})
            remaining -= allocated
        if not remaining:
            break
    state["daily"]["picked"] += order["units"]
    order.update(status="picked", picked_stage=True)
    vehicle.update(status="to_pack", goal=PACK, payload=order["units"])
    record(state, "expiry", f"{order['id']} picked by earliest sellable expiry.", show=False)


def record_learning(state, seconds, passed):
    model = state["learning"]
    predicted = model["estimate"]
    model["samples"] += 1
    model["recent_seconds"] = (model["recent_seconds"] + [seconds])[-30:]
    model["estimate"] = round(mean(model["recent_seconds"]), 1)
    if predicted is not None:
        error = abs(predicted - seconds)
        model["mae"] = round(error if model["mae"] is None else 0.8 * model["mae"] + 0.2 * error, 1)
    model["last_outcome"] = "SLA met" if passed else "SLA missed"
    model["stage"] = "Update ETA model"


def arrive(state, vehicle, order_lookup, now):
    status = vehicle["status"]
    if status == "returning":
        vehicle.update(goal=None, status="charging", route=[])
        return
    order = order_lookup[vehicle["order"]]
    cycle = find_cycle(state, order)
    if status in {"to_pack", "to_dispatch"} and state["cooling"] and state["products"][order["sku"]]["zone"] == "cold":
        return
    if status == "to_pick":
        pick(state, vehicle, order, now)
    elif status == "to_pack":
        order["status"] = "packed"
        vehicle.update(status="to_dispatch", goal=DISPATCH)
        if cycle:
            mark_cycle(state, cycle, 5, f"{order['units']} units picked by expiry and packed.")
    elif status == "to_dispatch":
        elapsed = (state["tick"] - order["placed_tick"] + 1) * TICK_SECONDS
        passed = elapsed <= order["sla"]
        order.update(status="dispatched", label=f"NSX-SIM-{order['id'].removeprefix('NSX-')}",
                     duration_seconds=elapsed, on_time=passed)
        vehicle.update(order=None, payload=0)
        send_to_charge(vehicle)
        state["daily"]["dispatched"] += 1
        state["daily"]["on_time"] += int(passed)
        state["daily"]["baseline"] += order["units"] * threshold(state, "cost")
        state["daily"]["cost"] += order["steps"] * 0.18 + order["units"] * 1.25
        record(state, "logistics", f"{order['id']} dispatched with test label {order['label']}.")
        record(state, "cost", f"Simulated pick cost for {order['id']} was ₹{order['steps'] * 0.18 + order['units'] * 1.25:.2f}.", show=False)
        record_learning(state, elapsed, passed)
        if cycle:
            mark_cycle(state, cycle, 6, f"Test label {order['label']} recorded.")
            mark_cycle(state, cycle, 7, f"{elapsed:g}s measured. The rolling ETA now uses {len(state['learning']['recent_seconds'])} outcomes.")
            cycle["status"] = "completed"


def advance(state, now):
    previous_day = state["date"]
    state["date"] = str(local_day(now))
    if previous_day != state["date"]:
        state["daily"] = {metric: 0 for metric in state["daily"]}
        state["throughput"] = []
        for agent in state["agents"].values():
            agent.update(runs=0, successes=0)
    if not (state["autopilot"] or state["manual_run"]):
        return
    state["tick"] += 1
    if state["autopilot"] and state["tick"] >= state["next_auto_tick"] and state["products"] and (
        sum(order["status"] not in TERMINAL for order in state["orders"]) < 6
    ):
        receive_cycle(state, now)
        state["next_auto_tick"] = state["tick"] + 8
    if state["cooling"]:
        target = min(threshold(state, "energy"), threshold(state, "risk"))
        state["temperature"] = round(max(target, state["temperature"] - 0.35), 2)
        update_cold_chain(state, now)
    day = state["date"]
    orders = {order["id"]: order for order in state["orders"] if order["status"] not in TERMINAL}
    waiting = sorted((order for order in orders.values() if order["status"] == "queued" and (
        order["picked_stage"] or not (state["cooling"] and state["products"][order["sku"]]["zone"] == "cold")
    )), key=lambda order: order["priority"] != "express")
    for vehicle in state["vehicles"]:
        if vehicle["status"] == "charging":
            vehicle["battery"] = min(vehicle["battery"] + 12, 100.0)
            if vehicle["battery"] >= 80:
                vehicle["status"] = "idle"
        if vehicle["status"] == "idle":
            if vehicle["battery"] < threshold(state, "maintenance"):
                send_to_charge(vehicle)
                record(state, "maintenance", f"{vehicle['id']} routed to its charging bay.", show=False)
            elif waiting:
                assign(state, vehicle, waiting.pop(0))
    congestion = Counter()
    for step in range(5):
        occupied = {(vehicle["x"], vehicle["z"]) for vehicle in state["vehicles"]}
        fleet = state["vehicles"]
        for vehicle in fleet[step % len(fleet):] + fleet[:step % len(fleet)]:
            if vehicle["goal"] is None:
                continue
            start, goal = (vehicle["x"], vehicle["z"]), tuple(vehicle["goal"])
            if start == goal:
                arrive(state, vehicle, orders, now)
                continue
            path = route(start, goal, occupied, congestion)
            vehicle["route"] = path
            if len(path) < 2:
                vehicle["waits"] += 1
                continue
            next_cell = path[1]
            occupied.add(next_cell)
            congestion[next_cell] += 1
            vehicle["x"], vehicle["z"] = next_cell
            vehicle["route"] = path[1:]
            vehicle["steps"] += 1
            vehicle["battery"] = round(max(0.0, vehicle["battery"] - 0.2), 1)
            if vehicle["order"]:
                orders[vehicle["order"]]["steps"] += 1
            if next_cell == goal:
                arrive(state, vehicle, orders, now)
                vehicle["route"] = []
    state["pick_latency"] = state["learning"]["estimate"] or state["pick_latency"]
    state["vibration"] = round(0.25 + max(congestion.values(), default=0) * 0.13, 2)
    state["throughput"] = (state["throughput"] + [{"tick": state["tick"], "dispatched": state["daily"]["dispatched"],
                                                 "units": state["daily"]["picked"]}])[-60:]
    if state["tick"] % 5 == 0 or day != previous_day:
        review_stock(state, now)
    if not state["cooling"] and all(order["status"] in TERMINAL for order in state["orders"]) and all(
        vehicle["status"] == "idle" for vehicle in state["vehicles"]
    ):
        state["manual_run"] = False
    active = [order for order in state["orders"] if order["status"] not in TERMINAL]
    closed = [order for order in state["orders"] if order["status"] in TERMINAL]
    state["orders"] = closed[-100:] + active
    state["cycles"] = [cycle for cycle in state["cycles"] if cycle["status"] == "fulfillment"] + [
        cycle for cycle in state["cycles"] if cycle["status"] != "fulfillment"
    ][-25:]
    record(state, "dashboard", f"Updated {len(active)} open orders and {state['daily']['dispatched']} completed shipments.", show=False)


def snapshot(state, now):
    day = str(local_day(now))
    stored = Counter()
    counts = Counter()
    available = 0
    skus = []
    for sku, product in state["products"].items():
        units = product_stock(product)
        sellable = sellable_stock(state, product, day)
        available += sellable
        stored[product["zone"]] += units
        counts[product["bin"]] += units
        skus.append({key: product[key] for key in ("name", "category", "bin", "zone", "price", "velocity", "barcode")} |
                    {"sku": sku, "units": units, "available": sellable, "batches": product["batches"]})
    occupancy = Counter(zone_at(vehicle["x"], vehicle["z"]) for vehicle in state["vehicles"])
    waits = Counter()
    for vehicle in state["vehicles"]:
        if vehicle["route"] == [] and vehicle["goal"] and vehicle["status"] != "charging":
            waits[zone_at(vehicle["x"], vehicle["z"])] += 1
    zones = [zone | {"units": stored[zone["id"]], "vehicles": occupancy[zone["id"]],
                     "blocked": waits[zone["id"]],
                     "utilization": (round(100 * stored[zone["id"]] / zone["capacity"], 1) if zone["id"] != "charging"
                                     else round(100 * occupancy[zone["id"]] / 6, 1))}
             for zone in ZONES]
    storage_capacity = sum(zone["capacity"] for zone in ZONES if zone["id"] in {"cold", "golden", "bulk"})
    day_counts = state["daily"] if state["date"] == day else {key: 0 for key in state["daily"]}
    total_stock = sum(stored.values())
    return {
        "mode": state["mode"], "version": state["version"], "autopilot": state["autopilot"],
        "manual_run": state["manual_run"], "last_update": state["last_update"], "tick": state["tick"],
        "kpis": {"orders": day_counts["orders"], "units": day_counts["picked"],
                 "otif": (round(100 * day_counts["on_time"] / day_counts["dispatched"], 1) if day_counts["dispatched"] else None),
                 "utilization": round(100 * total_stock / storage_capacity, 1),
                 "active_agvs": sum(vehicle["status"] not in {"idle", "charging"} for vehicle in state["vehicles"]),
                 "cost_saved": round(day_counts["baseline"] - day_counts["cost"], 2)},
        "warehouse": {"width": WIDTH, "depth": DEPTH, "dock": DOCK, "packing": PACK,
                      "dispatch": DISPATCH, "chargers": CHARGERS},
        "agv_fleet": state["vehicles"], "zones_heatmap": zones,
        "racks": [rack | {"units": counts[rack["id"]]} for rack in RACKS],
        "agents": [agent | {"confidence": round(100 * agent["successes"] / agent["runs"], 1) if agent["runs"] else None}
                   for agent in state["agents"].values()],
        "decisions": state["decisions"][::-1], "pipeline_state": state["cycles"][-12:][::-1],
        "intelligence_metrics": {"temperature": state["temperature"], "cooling": state["cooling"],
                                 "vibration": state["vibration"], "pick_latency": state["pick_latency"],
                                 "source": state["sensor_source"], "anomaly": state["anomaly"]},
        "learning_loop": state["learning"], "throughput": state["throughput"][-threshold(state, "dashboard"):],
        "catalog": skus, "inventory_health": {"available": available, "unavailable": total_stock - available},
        "orders": state["orders"][-60:][::-1], "purchase_drafts": list(state["purchase_drafts"].values()),
        "promotions": state["promotions"],
    }
