from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.warehouse_os.engine import advance, apply_scenario, new_state, receive_cycle, snapshot
from app.warehouse_os.layout import BLOCKED, route
from app.warehouse_os.store import WarehouseStore

NOW = datetime(2026, 11, 26, 9, tzinfo=timezone.utc)


def catalogue():
    return {
        "SKU-TEST": {
            "name": "Fresh yoghurt", "category": "Dairy", "price": 52.0, "supplier": "Fictional dairy",
            "reserved": 0, "reorder": 15, "velocity": 15.0, "lead_days": 1,
            "zone": "cold", "bin": "C01", "access": (5, 3), "barcode": "111222333444",
            "imported_stock": 100, "imported_batches": 100,
            "batches": [
                {"id": "expired", "units": 3, "expiry": "2026-11-25", "hold": False},
                {"id": "first", "units": 12, "expiry": "2026-11-27", "hold": False},
                {"id": "later", "units": 85, "expiry": "2026-12-15", "hold": False},
            ],
        },
    }, {"SKU-TEST": {"sales": [], "forecast": []}}


class WarehouseEngineTests(unittest.TestCase):
    def setUp(self):
        self.state = new_state(*catalogue(), NOW)

    def test_receipt_to_dispatch_picks_earliest_sellable_batch(self):
        cycle = receive_cycle(self.state, NOW, sku="SKU-TEST")
        for _ in range(40):
            advance(self.state, NOW)
        order = self.state["orders"][0]
        self.assertEqual(order["picked_from"], [{"batch": "first", "units": 2}])
        self.assertEqual(order["status"], "dispatched")
        self.assertEqual(order["label"], "NSX-SIM-00001")
        self.assertEqual([event["step"] for event in cycle["events"]], list(range(8)))
        self.assertEqual(self.state["learning"]["samples"], 1)
        self.assertEqual(snapshot(self.state, NOW)["kpis"]["otif"], 100)

    def test_invalid_barcode_creates_hold_without_order(self):
        cycle = receive_cycle(self.state, NOW, sku="SKU-TEST", barcode="WRONG")
        self.assertEqual(cycle["status"], "quarantined")
        self.assertFalse(self.state["orders"])
        self.assertTrue(self.state["products"]["SKU-TEST"]["batches"][-1]["hold"])

    def test_surge_routes_unique_vehicles_without_traversing_racks(self):
        apply_scenario(self.state, "flash_surge", NOW)
        self.assertEqual(len(self.state["orders"]), 45)
        for index in range(260):
            advance(self.state, NOW)
            if index == 1:
                apply_scenario(self.state, "agv_fault", NOW)
            positions = {(vehicle["x"], vehicle["z"]) for vehicle in self.state["vehicles"]}
            self.assertEqual(len(positions), 6)
            self.assertFalse(positions & BLOCKED)
        self.assertEqual(self.state["daily"]["dispatched"], 45)
        self.assertEqual(self.state["daily"]["picked"], sum(order["units"] for order in self.state["orders"]))

    def test_cooling_holds_and_releases_work_and_route_respects_occupancy(self):
        apply_scenario(self.state, "temp_spike", NOW)
        self.assertTrue(self.state["cooling"])
        self.assertEqual(snapshot(self.state, NOW)["inventory_health"]["available"], 0)
        for _ in range(30):
            advance(self.state, NOW)
        self.assertFalse(self.state["cooling"])
        self.assertGreater(snapshot(self.state, NOW)["inventory_health"]["available"], 0)
        path = route((0, 0), (2, 0), {(1, 0)})
        self.assertTrue(path)
        self.assertNotIn((1, 0), path)
        self.assertEqual(path[-1], (2, 0))

    def test_cold_hold_also_stops_picked_loads_from_shipping(self):
        receive_cycle(self.state, NOW, sku="SKU-TEST")
        for _ in range(30):
            advance(self.state, NOW)
            if self.state["orders"][0]["picked_stage"]:
                break
        self.assertTrue(self.state["orders"][0]["picked_stage"])
        apply_scenario(self.state, "temp_spike", NOW)
        for _ in range(6):
            advance(self.state, NOW)
        self.assertTrue(self.state["cooling"])
        self.assertEqual(self.state["daily"]["dispatched"], 0)
        for _ in range(40):
            advance(self.state, NOW)
        self.assertEqual(self.state["daily"]["dispatched"], 1)


class WarehouseStoreTests(unittest.IsolatedAsyncioTestCase):
    async def test_state_survives_reopen(self):
        with TemporaryDirectory() as directory:
            url = "sqlite+aiosqlite:///" + (Path(directory) / "test.db").as_posix()
            first = WarehouseStore(url, catalogue)
            await first.update(lambda state, now: (receive_cycle(state, now, sku="SKU-TEST"), True))
            await first.engine.dispose()
            second = WarehouseStore(url, catalogue)
            try:
                state = await second.read()
                self.assertEqual(state["version"], 1)
                self.assertEqual(state["orders"][0]["id"], "NSX-00001")
            finally:
                await second.engine.dispose()
