"""A separate, transactional store for the OS simulator and its telemetry."""

import asyncio
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import time
from math import ceil

from sqlalchemy import JSON, Integer, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.orm.attributes import flag_modified

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.models import Forecast, Inventory, Product, ProductBatch, Sale, Supplier

from .engine import TICK_SECONDS, advance, local_day, new_state, snapshot
from .intelligence import boosted_demand
from .layout import RACKS


class OSBase(DeclarativeBase):
    pass


class WarehouseState(OSBase):
    __tablename__ = "warehouse_os_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)


def utc_now():
    return datetime.now(timezone.utc)


def database_url():
    url = settings.WAREHOUSE_OS_DATABASE_URL or settings.DATABASE_URL
    if url:
        parsed = make_url(url)
        if parsed.drivername in {"postgres", "postgresql"}:
            parsed = parsed.set(drivername="postgresql+psycopg")
        if parsed.drivername not in {"postgresql+asyncpg", "postgresql+psycopg", "sqlite+aiosqlite"}:
            raise ValueError("The OS simulator uses an async PostgreSQL or SQLite connection.")
        return parsed
    return "sqlite+aiosqlite:///" + (Path(__file__).resolve().parents[2] / "neurostackx.db").as_posix()


def import_catalog():
    """Read existing WMS data without posting simulator changes back to it."""
    with SessionLocal() as db:
        products = db.execute(select(Product, Supplier.name).outerjoin(Supplier)).all()
        batches = defaultdict(list)
        for row in db.scalars(select(ProductBatch).order_by(ProductBatch.expiry_date)):
            batches[row.product_id].append({
                "id": row.batch_number, "units": row.remaining_quantity, "expiry": row.expiry_date.date().isoformat(),
                "hold": (row.status or "").upper() in {"HOLD", "QUARANTINED", "EXPIRED"}, "barcode": row.barcode,
            })
        inventory = defaultdict(list)
        for row in db.scalars(select(Inventory)):
            inventory[row.product_id].append(row)
        history_anchor = db.scalar(select(func.max(Sale.sale_date)))
        history_end = history_anchor.date() if history_anchor else local_day(utc_now())
        first = history_end - timedelta(days=83)
        sales = defaultdict(Counter)
        for product_id, sale_day, quantity in db.execute(
            select(Sale.product_id, func.date(Sale.sale_date), func.sum(Sale.quantity))
            .where(Sale.sale_date >= datetime.combine(first, datetime.min.time()))
            .group_by(Sale.product_id, func.date(Sale.sale_date))
        ):
            sales[product_id][str(sale_day)] = quantity
        forecasts = defaultdict(list)
        cutoff = datetime.combine(local_day(utc_now()), datetime.min.time())
        for pid, forecast_day, qty in db.execute(
            select(Forecast.product_id, Forecast.forecast_date, Forecast.forecasted_quantity)
            .where(Forecast.forecast_date >= cutoff, Forecast.forecast_date < cutoff + timedelta(days=7))
            .order_by(Forecast.created_at.desc())
        ):
            forecasts[pid].append((forecast_day.date(), qty))
        catalog, histories = {}, {}
        slots = Counter()
        by_zone = {zone: [rack for rack in RACKS if rack["zone"] == zone] for zone in ("cold", "golden", "bulk")}
        for item, supplier in sorted(products, key=lambda pair: pair[0].sku):
            stock = sum(row.quantity_on_hand for row in inventory[item.id])
            reserved = sum(row.reserved_quantity or 0 for row in inventory[item.id])
            reorder = sum(row.reorder_point for row in inventory[item.id])
            daily = [{"day": str(first + timedelta(days=index)), "units": sales[item.id][str(first + timedelta(days=index))]}
                     for index in range(84)] if item.id in sales else []
            velocity = round(sum(point["units"] for point in daily[-28:]) / 28, 1)
            category = (item.category or "General").lower()
            chilled = any(word in category for word in ("dairy", "fresh", "frozen", "produce", "egg", "bakery"))
            zone = "cold" if chilled else "golden" if velocity >= 12 else "bulk"
            rack = by_zone[zone][slots[zone] % len(by_zone[zone])]
            slots[zone] += 1
            lots = batches[item.id]
            recorded_batches = sum(lot["units"] for lot in lots)
            if not lots and stock:
                lots = [{"id": f"{item.sku}-OPENING", "units": stock, "expiry": None, "hold": chilled}]
            model_forecast = {}
            for day, units in forecasts[item.id]:
                model_forecast.setdefault(day, units)
            catalog[item.sku] = {
                "name": item.name, "category": item.category or "General", "price": float(item.price),
                "supplier": supplier, "reserved": reserved, "reorder": reorder,
                "velocity": velocity, "lead_days": 1 if chilled else 3,
                "zone": zone, "bin": rack["id"], "access": rack["access"],
                "barcode": next((lot["barcode"] for lot in lots if "barcode" in lot), item.sku),
                "imported_stock": stock, "imported_batches": recorded_batches, "batches": lots,
            }
            histories[item.sku] = {"sales": daily, "forecast": [{"day": str(day), "units": value}
                                                              for day, value in sorted(model_forecast.items())]}
        return catalog, histories


def initialize_reorder_targets(state):
    """Train against imported sales for automated reorder drafts."""
    for sku, product in state["products"].items():
        history = state["histories"][sku]["sales"]
        target = None
        if len(history) >= 28:
            curve, mae, _ = boosted_demand(tuple(point["units"] for point in history))
            lead_days = product["lead_days"]
            target = ceil(sum(curve[:lead_days]) + mae * lead_days)
        product["xgb_reorder"] = target


class WarehouseStore:
    def __init__(self, url, catalog_loader=import_catalog):
        self.engine = create_async_engine(url, pool_pre_ping=True, hide_parameters=True)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        self.sqlite = self.engine.dialect.name == "sqlite"
        self.catalog_loader = catalog_loader
        self.init_lock = asyncio.Lock()
        self.ready = False

    async def prepare(self):
        if self.ready:
            return
        async with self.init_lock:
            if self.ready:
                return
            async with self.engine.begin() as connection:
                await connection.run_sync(OSBase.metadata.create_all)
            async with self.sessions() as session:
                row = await session.get(WarehouseState, 1)
                if row is None:
                    catalog, histories = await asyncio.to_thread(self.catalog_loader)
                    payload = new_state(catalog, histories, utc_now())
                    await asyncio.to_thread(initialize_reorder_targets, payload)
                    session.add(WarehouseState(id=1, payload=payload))
                    try:
                        await session.commit()
                    except IntegrityError:
                        await session.rollback()
                        if await session.get(WarehouseState, 1) is None:
                            raise
                elif any("xgb_reorder" not in product for product in row.payload["products"].values()):
                    await asyncio.to_thread(initialize_reorder_targets, row.payload)
                    flag_modified(row, "payload")
                    await session.commit()
            self.ready = True

    async def read(self):
        await self.prepare()
        async with self.sessions() as session:
            return (await session.get(WarehouseState, 1)).payload

    async def update(self, operation):
        await self.prepare()
        async with self.sessions() as session:
            if self.sqlite:
                await session.execute(text("BEGIN IMMEDIATE"))
            row = await session.scalar(select(WarehouseState).where(WarehouseState.id == 1).with_for_update())
            state = row.payload
            now = utc_now()
            result, changed = operation(state, now)
            if changed:
                state["version"] += 1
                state["last_update"] = now.isoformat()
                row.payload = dict(state)
                # The JSON attribute is modified in place by the engine.
                flag_modified(row, "payload")
                await session.commit()
            return result, snapshot(state, now)

    async def step(self):
        def advance_if_due(state, now):
            stamp = time()
            if not (state["autopilot"] or state["manual_run"]) or stamp - state["last_step"] < TICK_SECONDS:
                return None, False
            state["last_step"] = stamp
            advance(state, now)
            return None, True
        return await self.update(advance_if_due)


warehouse_store = WarehouseStore(database_url())
