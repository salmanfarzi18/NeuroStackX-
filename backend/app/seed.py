"""Seed a fresh, fictional Indian quick-commerce warehouse for local use."""

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from random import Random

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, is_sqlite
from app.core.security import get_password_hash
from app.models import models as m
from app.quick_commerce_catalog import CATALOG, RACKS, STORES, SUPPLIERS, CatalogItem

IST = timezone(timedelta(hours=5, minutes=30))
HISTORY_DAYS = 168
FORECAST_DAYS = 14


def utc_clock(day: date, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=IST).astimezone(timezone.utc).replace(tzinfo=None)


def barcode_for(index: int) -> str:
    digits = f"20{index:010d}"
    checksum = (-sum(int(digit) * (3 if i % 2 else 1) for i, digit in enumerate(digits))) % 10
    return f"{digits}{checksum}"


def seed_network(db: Session) -> tuple[list[m.Warehouse], dict[str, m.WarehouseRack]]:
    network = m.WarehouseNetwork(
        network_name="NeuroStack Chennai Quick Commerce",
        description="Fictional development dataset for three Chennai dark stores.",
    )
    db.add(network)
    db.flush()
    stores = [m.Warehouse(network_id=network.id, name=name, location=location, latitude=lat, longitude=lon)
              for name, location, lat, lon in STORES]
    db.add_all(stores)
    db.flush()
    racks = {}
    for code, (store_index, zone, capacity) in RACKS.items():
        racks[code] = m.WarehouseRack(rack_code=code, rack_name=f"{stores[store_index].name} · {code}",
                                     warehouse_id=stores[store_index].id, zone=zone, capacity=capacity)
    db.add_all(racks.values())
    db.flush()
    return stores, racks


def seed_catalog(db: Session, today: datetime, racks: dict[str, m.WarehouseRack]):
    suppliers = {
        key: m.Supplier(name=name, address=address, contact_name="Demo operations desk",
                        email=f"{key}.dispatch@neurostack.example")
        for key, (name, address) in SUPPLIERS.items()
    }
    db.add_all(suppliers.values())
    db.flush()
    products = {}
    batch_index = {}
    for i, item in enumerate(CATALOG, 1):
        supplier = suppliers[item.supplier]
        rack = racks[item.rack]
        product = m.Product(
            name=item.name, sku=item.sku, category=item.category, price=Decimal(item.price),
            rack_location=rack.rack_code, supplier_id=supplier.id,
            description=f"Demo retail pack stocked at {rack.rack_name}. Values in INR.",
        )
        db.add(product)
        db.flush()
        products[item.sku] = product
        db.add(m.Inventory(
            product_id=product.id, warehouse_id=rack.warehouse_id, quantity_on_hand=item.stock,
            reserved_quantity=item.reserved, reorder_point=item.reorder_point,
        ))
        batches = []
        if item.next_expiry is not None:
            batches.append((item.next_expiry_units, item.next_expiry))
        regular = item.stock - item.next_expiry_units
        if regular:
            batches.append((regular, item.expiry_days))
        for suffix, (quantity, expiry_days) in enumerate(batches, 1):
            expiry = today + timedelta(days=expiry_days)
            manufactured = expiry - timedelta(days=max(item.expiry_days + 3, 7))
            received = max(manufactured, min(today - timedelta(days=1), expiry - timedelta(days=1)))
            status = "EXPIRED" if expiry_days < 0 else "CRITICAL" if expiry_days <= 2 else "EXPIRING_SOON" if expiry_days <= 7 else "ACTIVE"
            batch = m.ProductBatch(
                product_id=product.id, supplier_id=supplier.id, barcode=barcode_for(i),
                batch_number=f"CHN-{item.sku}-{today:%y%m%d}-{suffix}", quantity=quantity,
                remaining_quantity=quantity, manufacturing_date=manufactured,
                received_date=received, expiry_date=expiry, status=status,
            )
            db.add(batch)
            db.flush()
            batch_index.setdefault(item.sku, []).append(batch)
            db.add(m.RackProduct(rack_id=rack.id, product_id=product.id, batch_id=batch.id, quantity=quantity))
            db.add(m.InventoryRegistrationLog(
                product_id=product.id, batch_id=batch.id, action="CREATE_BATCH", quantity=quantity,
                performed_by="staff", timestamp=received,
            ))
            if expiry_days <= 7:
                expired = expiry_days < 0
                urgent = expiry_days <= 2
                db.add(m.ExpiryAssessment(
                    batch_id=batch.id, product_id=product.id, batch_number=batch.batch_number,
                    expiry_date=expiry, remaining_quantity=quantity, days_remaining=expiry_days,
                    risk_score=99.0 if expired else 87.0 if urgent else 64.0,
                    risk_level="EXPIRED" if expired else "CRITICAL" if urgent else "HIGH",
                    priority_level="Critical" if urgent else "High", estimated_loss=float(product.price * quantity),
                    estimated_recovery_value=0 if expired else float(product.price * quantity) * 0.75,
                    recommendation="Quarantine and verify the expired batch." if expired else "Pick earliest eligible expiry first.",
                    action_required="QUARANTINE" if expired else "FEFO_REVIEW",
                ))
        rack.current_utilization = (rack.current_utilization or 0) + item.stock

    per_zone = {}
    for rack in racks.values():
        count = rack.current_utilization or 0
        rack.utilization_percentage = round(count * 100 / rack.capacity, 1)
        rack.status = "OVERLOADED" if count > rack.capacity else "WARNING" if rack.utilization_percentage >= 85 else "HEALTHY"
        rack.health_score = 65 if rack.status == "OVERLOADED" else 85 if rack.status == "WARNING" else 100
        per_zone.setdefault((rack.warehouse_id, rack.zone), []).append(rack)
    for (warehouse_id, kind), zone_racks in per_zone.items():
        capacity = sum(rack.capacity for rack in zone_racks)
        stock = sum(rack.current_utilization for rack in zone_racks)
        store_name = zone_racks[0].rack_name.split(" · ")[0]
        db.add(m.WarehouseZone(
            zone_name=f"{store_name} · {kind.replace('_', ' ').title()}", zone_type=kind,
            warehouse_id=warehouse_id, capacity=capacity, utilization=stock,
            utilization_percentage=round(stock * 100 / capacity, 1),
            health_score=min(rack.health_score for rack in zone_racks),
        ))
    return products, batch_index


def demand_for(item: CatalogItem, day: date) -> int:
    return item.daily_sales + (max(1, item.daily_sales // 4) if day.weekday() >= 5 else 0)


def seed_sales_and_forecasts(db: Session, products: dict[str, m.Product], as_of: date, today: datetime):
    random = Random(20261126)
    for i in range(HISTORY_DAYS, 0, -1):
        day = as_of - timedelta(days=i)
        for item in CATALOG:
            product = products[item.sku]
            daily = max(1, demand_for(item, day) + random.randint(-2, 3))
            for hour, sold in ((10, daily // 3), (19, daily - daily // 3)):
                if sold:
                    at = utc_clock(day, hour, random.randrange(60))
                    db.add(m.Sale(product_id=product.id, quantity=sold, unit_price=product.price,
                                  total_price=product.price * sold, sale_date=at, created_at=at))
    for item in CATALOG:
        product = products[item.sku]
        for offset in range(FORECAST_DAYS):
            target = today + timedelta(days=offset)
            db.add(m.Forecast(
                product_id=product.id, forecast_date=target, forecasted_quantity=demand_for(item, target.date()),
                agent_id="demand_agent", confidence_score=0.81, created_at=today - timedelta(hours=1),
            ))

    # Book only completed dates in the same period as the recorded sales.
    recurring = (
        (1, "rent", 134000, "Combined leases for three Chennai dark stores"),
        (5, "labor", 187000, "Picking, packing, dispatch, and receiving payroll"),
        (8, "utilities", 32400, "Power, water, and refrigeration"),
        (12, "procurement", 142500, "First replenishment cycle"),
        (19, "procurement", 158000, "Second replenishment cycle"),
        (22, "packaging", 24950, "Paper bags, labels, liners, and insulated packaging"),
        (26, "logistics", 72600, "Contract delivery and inter-store transport"),
    )
    earliest = as_of - timedelta(days=HISTORY_DAYS)
    for offset in range(7):
        index = as_of.year * 12 + as_of.month - 1 - offset
        year, month = divmod(index, 12)
        for day, category, amount, description in recurring:
            booked = date(year, month + 1, day)
            if earliest <= booked < as_of:
                db.add(m.Expense(category=category, amount=Decimal(amount), expense_date=utc_clock(booked, 12),
                                 description=f"Demo · {description}"))


def seed_workflows(db: Session, products, batches, stores, racks, today: datetime):
    for sku, quantity, cost, priority in (
        ("DAI-MILK-500", 72, 23, "Critical"), ("DAI-EGGS-6", 48, 41, "Critical"),
        ("GRN-PONNI-5K", 30, 279, "High"), ("BIS-JIMJAM-100", 42, 27, "High"),
    ):
        product = products[sku]
        item = next(item for item in CATALOG if item.sku == sku)
        expected = sum(demand_for(item, (today + timedelta(days=d)).date()) for d in range(7))
        reason = (f"{item.stock} on hand, {item.reserved} reserved, reorder point {item.reorder_point}. "
                  f"Stored seven-day forecast: {expected} units.")
        db.add(m.InventoryRecommendation(product_id=product.id, current_stock=item.stock, forecast_demand=expected,
                                         safety_stock=item.reorder_point, recommended_order_quantity=quantity,
                                         inventory_health_score=45 if priority == "Critical" else 66, confidence_score=0.81))
        db.add(m.Recommendation(
            product_id=product.id, type="low_stock" if item.stock <= item.reorder_point else "demand_risk",
            title=f"Review replenishment for {product.name}", description=reason, agent_id="inventory_agent",
            action_status="pending", priority=priority, impact_score=0.87, confidence_score=0.81,
        ))
        decision = m.ExecutiveDecision(
            product_id=product.id, decision_type="procure", final_decision=f"Review a draft for {quantity} units.",
            decision_reason=reason, status="Pending", priority=priority, requires_approval=True,
            confidence_score=0.81, executive_score=83,
        )
        db.add(decision)
        db.flush()
        db.add(m.ProcurementPlan(
            product_id=product.id, supplier_id=product.supplier_id, executive_decision_id=decision.id,
            quantity=quantity, expected_cost=quantity * cost, expected_delivery_date=today + timedelta(days=1 if priority == "Critical" else 2),
            status="Pending", priority=priority, procurement_risk="Medium",
            explanation="Demo draft. Confirm supplier availability and approval before dispatch.",
        ))

    bread = batches["BAK-BREAD-400"][0]
    chocolate = products["SNK-CHOC-180"]
    db.add_all([
        m.PromotionRecommendation(product_id=bread.product_id, batch_id=bread.id, risk_source="EXPIRY",
                                  risk_level="HIGH", recommended_campaign="discount", expected_revenue=507,
                                  expected_loss_prevented=507, status="PENDING"),
        m.PromotionRecommendation(product_id=chocolate.id, risk_source="SLOW_MOVING", risk_level="MEDIUM",
                                  recommended_campaign="bundle", expected_revenue=5584,
                                  expected_loss_prevented=0, status="PENDING"),
        m.WarehouseIncident(product_id=products["DAI-CURD-400"].id, incident_type="Expired batch awaiting quarantine",
                            severity="Critical", description="Demo cycle count found six expired curd packs in the B3 stock record.",
                            recommended_action="Hold the specific batch in the expiry zone and reconcile the count."),
        m.WarehouseIncident(product_id=products["DAI-EGGS-6"].id, incident_type="Stockout during picking",
                            severity="High", description="Demo pick face A2 has zero farm egg packs on hand at Adyar.",
                            recommended_action="Check the next inbound delivery and review replenishment."),
        m.WarehouseIncident(incident_type="Receiving rack over capacity", severity="High",
                            description="Demo Velachery receiving rack C3 is holding more units than its recorded capacity.",
                            recommended_action="Reconcile received cartons and move eligible stock to available storage."),
    ])

    for source, destination, distance, hours, cost in (
        (0, 1, 7, 1.0, 275), (1, 2, 15, 1.8, 520), (2, 0, 14, 1.6, 485),
    ):
        db.add(m.WarehouseRoute(source_warehouse_id=stores[source].id, destination_warehouse_id=stores[destination].id,
                                distance_km=distance, estimated_hours=hours, transit_cost=cost))
    transfer = m.WarehouseTransferRequest(
        source_warehouse_id=stores[1].id, destination_warehouse_id=stores[0].id,
        requested_by="manager", urgency="Medium", distance_km=7, estimated_hours=1, shipping_cost=275,
        status="Pending_Approval",
    )
    transfer.items = [m.WarehouseTransferItem(product_id=products["GRN-SUGAR-1K"].id, quantity=24, status="Pending")]
    db.add(transfer)
    for store in stores:
        local_racks = [rack for rack in racks.values() if rack.warehouse_id == store.id]
        db.add(m.WarehouseCapacity(
            warehouse_id=store.id, rack_capacity=sum(rack.capacity for rack in local_racks),
            rack_utilization=sum(rack.current_utilization for rack in local_racks),
        ))


def seed_telemetry(db: Session, products, stores, today: datetime):
    sample = today + timedelta(hours=1)
    for index, (rack, name, high) in enumerate((("A1", "Adyar dairy chiller", 7.8), ("A4", "Adyar freezer", -18.5)), 1):
        device_id = f"CHN-DEMO-TEMP-{index}"
        db.add(m.IoTDevice(
            device_id=device_id, device_name=name, device_type="DHT22", mode="SIMULATION", status="Online",
            warehouse_id=stores[0].id, warehouse_zone="FAST_MOVING", rack_code=rack,
            mac_address=f"02:00:00:00:26:{index:02X}", last_heartbeat=sample, last_communication=sample,
            config_json=json.dumps({"source": "seeded demo", "rack": rack}),
        ))
        for minute, value in enumerate((high - 0.6, high - 0.2, high)):
            db.add(m.SensorReading(device_id=device_id, sensor_type="TEMPERATURE", value=value,
                                   unit="°C", rack_id=rack, warehouse_id=stores[0].id, source="SIMULATED",
                                   created_at=sample - timedelta(minutes=12 - minute * 5)))
    db.add(m.SensorAnomaly(
        type="TEMPERATURE_ANOMALY", severity="HIGH", device_id="CHN-DEMO-TEMP-1", zone_id="A1",
        observed_value=7.8, expected_range="2–5 °C (demo operating target)",
        explanation="Seeded simulated chiller excursion. Verify with a physical thermometer.",
        status="OPEN", created_at=sample,
    ))
    for label, sku in (("jimjam", "BIS-JIMJAM-100"), ("oreo", "BIS-OREO-120"), ("lays", "SNK-LAYS-50")):
        db.add(m.VisionProductMapping(yolo_label=label, product_id=products[sku].id))


def seed_session(db: Session, as_of: date) -> None:
    # All caller-controlled dates use the same day as the forecast date filters.
    today = datetime.combine(as_of, datetime.min.time())
    if any(db.query(model).first() for model in (m.User, m.Product, m.Supplier, m.Warehouse, m.GeneratedReport)):
        raise RuntimeError("Choose a fresh database. The seed leaves existing records intact.")
    for role, password in (("admin", "AdminPass123"), ("manager", "ManagerPass123"), ("staff", "StaffPass123")):
        db.add(m.User(username=role, email=f"{role}@neurostack.example", role=role,
                      hashed_password=get_password_hash(password)))
    stores, racks = seed_network(db)
    products, batches = seed_catalog(db, today, racks)
    seed_sales_and_forecasts(db, products, as_of, today)
    seed_workflows(db, products, batches, stores, racks, today)
    seed_telemetry(db, products, stores, today)
    db.flush()

    for model, quantity in ((m.ProductBatch, m.ProductBatch.remaining_quantity), (m.RackProduct, m.RackProduct.quantity)):
        totals = dict(db.query(model.product_id, func.sum(quantity)).group_by(model.product_id).all())
        if any(totals.get(products[item.sku].id, 0) != item.stock for item in CATALOG):
            raise RuntimeError(f"{model.__tablename__} does not reconcile with seeded stock.")


def seed_db(as_of: date | None = None) -> None:
    if settings.is_production or not is_sqlite:
        raise RuntimeError("The demo seed is available only on a local SQLite database.")
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as db:
        seed_session(db, as_of or datetime.now(IST).date())
    print(f"Seeded {len(CATALOG)} SKUs across {len(STORES)} fictional Chennai dark stores.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat, help="Demo reference date (YYYY-MM-DD). Defaults to today in India.")
    seed_db(parser.parse_args().as_of)
