"""Read-only checks and operator next steps for warehouse exceptions."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models.models import Forecast, Inventory, Product, ProductBatch, WarehouseIncident


def preview_stock_change(db: Session, product: Product, change: int, warehouse_id: int | None) -> dict:
    query = db.query(Inventory).filter(Inventory.product_id == product.id)
    if warehouse_id is not None:
        query = query.filter(Inventory.warehouse_id == warehouse_id)
    records = query.order_by(Inventory.warehouse_id).limit(6).all()
    result = {
        "sources": ["Inventory records"], "actions": ["inventory"],
        "confidence_score": None, "provider": "Warehouse records",
    }
    if not records:
        return {**result, "text": f"There’s no stock record for {product.name} in that scope. Verify stock in Inventory before previewing a change."}
    if len(records) > 1:
        return {**result, "text": f"{product.name} has multiple stock records. Add a warehouse number to preview one location, for example ‘at warehouse 1’."}

    record = records[0]
    projected = record.quantity_on_hand + change
    if not 0 <= projected <= 2_000_000_000:
        return {**result, "text": f"That scenario would move {product.name} outside the allowed stock range. Start with its recorded {record.quantity_on_hand:,} on-hand units."}

    threshold = record.reorder_point
    difference = projected - threshold
    threshold_status = (f"{abs(difference):,} units {'below' if difference < 0 else 'above'} the reorder point"
                        if difference else "at the reorder point")
    reserved = record.reserved_quantity or 0
    available = max(0, projected - reserved)
    location = f" · warehouse {record.warehouse_id}" if record.warehouse_id is not None else ""
    return {**result, "text": "\n\n".join([
        f"Stock scenario · {product.name} ({product.sku}){location}",
        f"On hand: {record.quantity_on_hand:,} → {projected:,} units ({change:+,}).\n"
        f"Reorder point: {threshold:,} units · projected stock is {threshold_status}.\n"
        f"Projected unreserved stock: {available:,} units, assuming reservations stay at {reserved:,}.",
        "Preview only. Use Inventory to reconcile a physical stock change after it happens.",
    ])}


def diagnose_warehouse(db: Session, product: Product | None = None) -> dict:
    checked_at = datetime.now(timezone.utc)
    today = checked_at.replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    after_week = today + timedelta(days=7)
    sources = ["Inventory records", "Batch expiry records", "Stored demand forecasts", "Active incident log"]
    sections: list[tuple[int, str]] = []
    actions = []

    stock = db.query(Inventory, Product).join(Product, Inventory.product_id == Product.id)
    batches = db.query(ProductBatch, Product).join(Product, ProductBatch.product_id == Product.id)
    incidents = db.query(WarehouseIncident).filter(func.lower(WarehouseIncident.status) == "active")
    forecast_rows = db.query(Forecast.product_id, Forecast.forecast_date, Forecast.forecasted_quantity).join(Product).filter(
        Forecast.forecast_date >= today, Forecast.forecast_date < after_week,
    )
    if product is not None:
        stock = stock.filter(Inventory.product_id == product.id)
        batches = batches.filter(ProductBatch.product_id == product.id)
        forecast_rows = forecast_rows.filter(Forecast.product_id == product.id)
        incidents = incidents.filter(WarehouseIncident.product_id == product.id)

    catalog_size = 1 if product is not None else db.query(func.count(Product.id)).scalar()
    inventory_rows = stock.all()
    low_stock = sorted(
        ((record, item) for record, item in inventory_rows if record.quantity_on_hand <= record.reorder_point),
        key=lambda row: (row[0].quantity_on_hand > 0, row[0].quantity_on_hand - row[0].reorder_point, row[1].sku),
    )
    if low_stock:
        lines = [f"Stock shortfalls · {len(low_stock):,} {'record' if len(low_stock) == 1 else 'records'} at or below reorder point"]
        for record, item in low_stock[:5]:
            gap = record.reorder_point - record.quantity_on_hand
            detail = f"{gap:,} below threshold" if gap else "at threshold"
            location = f" · warehouse {record.warehouse_id}" if record.warehouse_id is not None else ""
            lines.append(f"• {item.name} ({item.sku}){location}: {record.quantity_on_hand:,} on hand, reorder point {record.reorder_point:,} ({detail}).")
        lines.append("Next: recount priority items, check inbound stock, and confirm supplier lead time before approving a replenishment.")
        actions.extend(["inventory", "recommendations"])
        sections.append((2 if low_stock[0][0].quantity_on_hand <= 0 else 4, "\n".join(lines)))

    expiring = batches.filter(
        ProductBatch.remaining_quantity > 0, ProductBatch.expiry_date < after_week,
    )
    expiry_rows = expiring.order_by(ProductBatch.expiry_date, ProductBatch.id).limit(5).all()
    if expiry_rows:
        expiry_count = expiring.count()
        lines = [f"Expiry risk · {expiry_count:,} {'batch' if expiry_count == 1 else 'batches'} already expired or expiring in the next 7 days"]
        for batch, item in expiry_rows:
            status = "expired" if batch.expiry_date < today else "due"
            lines.append(f"• {item.name} · batch {batch.batch_number}: {batch.remaining_quantity:,} recorded units, {status} {batch.expiry_date:%d %b %Y}.")
        lines.append("Next: verify dates on the physical labels, hold expired batches for review, and pick the earliest eligible expiry first.")
        actions.append("expiry")
        sections.append((1 if expiry_rows[0][0].expiry_date < today else 5, "\n".join(lines)))

    forecasts = {}
    for product_id, prediction_date, quantity in forecast_rows.order_by(Forecast.created_at.desc(), Forecast.id.desc()):
        forecasts.setdefault(product_id, {}).setdefault(prediction_date.date(), quantity)
    full_forecasts = {product_id: sum(days.values()) for product_id, days in forecasts.items()
                      if len(days) == 7 and min(days.values()) >= 0}
    stock_by_product = {}
    for record, item in inventory_rows:
        on_hand = max(0, record.quantity_on_hand - (record.reserved_quantity or 0))
        units, _ = stock_by_product.get(item.id, (0, item))
        stock_by_product[item.id] = (units + on_hand, item)
    demand_risks = sorted(
        ((predicted - stock_by_product[product_id][0], predicted, stock_by_product[product_id]) for product_id, predicted in full_forecasts.items()
         if product_id in stock_by_product and predicted > stock_by_product[product_id][0]),
        key=lambda row: (-row[0], row[2][1].sku),
    )
    if demand_risks:
        lines = ["Demand risk · next 7 days"]
        for gap, predicted, (on_hand, item) in demand_risks[:5]:
            lines.append(f"• {item.name} ({item.sku}): {predicted:,} forecast units vs {on_hand:,} unreserved on hand ({gap:,} gap).")
        lines.append("Next: verify inbound deliveries and the forecast before scheduling replenishment.")
        sections.append((3, "\n".join(lines)))
        actions.append("forecasts")

    severity = case(
        (func.lower(WarehouseIncident.severity) == "critical", 0),
        (func.lower(WarehouseIncident.severity) == "high", 1), else_=2,
    )
    incident_rows = incidents.order_by(severity, WarehouseIncident.created_at.desc(), WarehouseIncident.id.desc()).limit(3).all()
    if incident_rows:
        incident_count = incidents.count()
        lines = [f"Active incidents · {incident_count:,} in the log"]
        for incident in incident_rows:
            lines.append(f"• {incident.severity} · {incident.incident_type} · {incident.created_at:%d %b %Y}: {incident.description[:260]}")
        lines.append("Next: review the most severe incidents and verify the observations before acting.")
        sections.append((0 if incident_rows[0].severity.lower() == "critical" else 6, "\n".join(lines)))
        actions.append("incidents")

    stock_coverage = len(stock_by_product)
    if not sections:
        sections.append((0, "These checks found no flagged stock shortfalls, expiry batches, demand gaps, or active incidents in the available records."))
    coverage = [
        f"Stock recorded for {stock_coverage:,} of {catalog_size:,} catalog items.",
        f"Complete 7-day forecast and stock records for {len(full_forecasts.keys() & stock_by_product.keys()):,} of {catalog_size:,}.",
    ]
    if not batches.first():
        coverage.append("No batch records are available for this scope.")
    if not full_forecasts or len(full_forecasts) < catalog_size:
        coverage.append("A missing forecast is unknown demand. Run or review forecasts before relying on the demand check.")
        actions.append("forecasts")
    if stock_coverage < catalog_size:
        coverage.append("Check catalog items with no stock record before assuming they are available.")
        actions.append("inventory")

    scope = f"{product.name} ({product.sku})" if product is not None else "Warehouse"
    return {
        "text": "\n\n".join([f"{scope} diagnosis · {checked_at:%d %b %Y %H:%M} UTC", *(text for _, text in sorted(sections)),
                              "Data coverage\n" + " ".join(coverage)]),
        "sources": sources,
        "actions": list(dict.fromkeys(actions)),
        "confidence_score": None,
        "provider": "Warehouse records",
    }
