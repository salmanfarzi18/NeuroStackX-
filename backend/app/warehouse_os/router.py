"""HTTP operations and authenticated bidirectional simulator telemetry."""

import asyncio
import json
import logging
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, File, Header, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from app.core.database import SessionLocal
from app.routers.auth import authenticate_socket, verify_telemetry_session

from .engine import (
    POLICIES, TERMINAL, TICK_SECONDS, apply_scenario, local_day, receive_cycle, record,
    review_stock, sellable_stock, snapshot, update_cold_chain,
)
from .intelligence import cold_chain_model, demand_inference, detect_anomaly, inspect_receiving_image
from .store import utc_now, warehouse_store

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Warehouse OS"])
MAX_QUEUE = 180
MAX_IMAGE_BYTES = 6 * 1024 * 1024
Scenario = Literal["flash_surge", "temp_spike", "agv_fault"]
RequestKey = Annotated[str | None, Header(alias="Idempotency-Key", max_length=100)]


class AutopilotRequest(BaseModel):
    enabled: bool


class CycleRequest(BaseModel):
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    units: int = Field(default=8, ge=1, le=250)
    barcode: str | None = Field(default=None, min_length=1, max_length=100)
    expiry: date | None = None
    damaged: bool = False


class PolicyRequest(BaseModel):
    threshold: int


class SensorRequest(BaseModel):
    temperature: float = Field(ge=-30, le=65)
    vibration: float = Field(ge=0, le=30)
    picking_seconds: float = Field(ge=0, le=3600)


def queue_size(state):
    return sum(order["status"] not in TERMINAL for order in state["orders"])


def checked_update(operation, action, key):
    def change(state, now):
        requests = state.setdefault("command_receipts", {})
        command = action + ":" + key if key else None
        if command and command in requests:
            return requests[command], False
        result = operation(state, now)
        if command:
            requests[command] = result
            while len(requests) > 60:
                requests.pop(next(iter(requests)))
        return result, True
    return change


async def run_command(operation, action, key=None):
    try:
        result, state = await warehouse_store.update(checked_update(operation, action, key))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return {"result": result, "snapshot": state}


@router.get("/warehouse-os/state")
async def state():
    return snapshot(await warehouse_store.read(), utc_now())


@router.post("/autopilot/toggle")
async def set_autopilot(body: AutopilotRequest):
    def change(state, _):
        state["autopilot"] = body.enabled
        if not body.enabled:
            state["manual_run"] = False
        record(state, "dashboard", "Auto-Pilot resumed." if body.enabled else "Auto-Pilot paused.")
        return {"enabled": body.enabled}
    return await run_command(change, "autopilot")


@router.post("/workflow/trigger", status_code=202)
async def trigger_cycle(body: CycleRequest | None = None, key: RequestKey = None):
    request = body or CycleRequest()

    def trigger(state, now):
        if queue_size(state) >= MAX_QUEUE:
            raise ValueError("The simulation queue is full. Let active orders finish.")
        return receive_cycle(state, now, request.sku, request.units, request.barcode,
                             request.expiry.isoformat() if request.expiry else None, request.damaged)

    return await run_command(trigger, "cycle", key)


@router.post("/simulate/{scenario}", status_code=202)
async def simulate(scenario: Scenario, key: RequestKey = None):
    if scenario == "temp_spike":
        await asyncio.to_thread(cold_chain_model)

    def trigger(state, now):
        if scenario == "flash_surge" and queue_size(state) + 45 > MAX_QUEUE:
            raise ValueError("The simulation queue is full. Let active orders finish before starting another surge.")
        apply_scenario(state, scenario, now)
        if scenario == "temp_spike":
            state["anomaly"] = detect_anomaly(state["temperature"], state["vibration"], state["pick_latency"])
        return {"scenario": scenario, "queued": queue_size(state)}

    return await run_command(trigger, scenario, key)


@router.put("/warehouse-os/agents/{agent}/policy")
async def set_policy(agent: str, body: PolicyRequest):
    if agent not in POLICIES:
        raise HTTPException(status_code=404, detail="No agent matches this identifier.")
    _, _, minimum, maximum, unit = POLICIES[agent]
    if not minimum <= body.threshold <= maximum:
        raise HTTPException(status_code=422, detail=f"Enter a whole number from {minimum} to {maximum} {unit}.")

    def change(state, now):
        state["agents"][agent]["threshold"] = body.threshold
        if agent in {"risk", "energy"}:
            update_cold_chain(state, now)
        review_stock(state, now)
        record(state, agent, f"Policy updated to {body.threshold} {unit}.")
        return {"agent": agent, "threshold": body.threshold}

    return await run_command(change, "policy")


@router.post("/warehouse-os/sensors")
async def ingest_reading(body: SensorRequest):
    anomaly = await asyncio.to_thread(detect_anomaly, body.temperature, body.vibration, body.picking_seconds)

    def change(state, now):
        state.update(temperature=body.temperature, vibration=body.vibration, pick_latency=body.picking_seconds,
                     sensor_source="operator submitted", anomaly=anomaly)
        update_cold_chain(state, now)
        if anomaly["flagged"]:
            record(state, "risk", f"Isolation Forest flagged a submitted reading (score {anomaly['score']:.3f}).",
                   severity="warning")
        return anomaly

    return await run_command(change, "reading")


@router.get("/warehouse-os/intelligence/{sku}")
async def forecast(sku: str):
    current = await warehouse_store.read()
    product = current["products"].get(sku)
    if product is None:
        raise HTTPException(status_code=404, detail="This SKU is not in the warehouse catalogue.")
    units = sellable_stock(current, product, str(local_day(utc_now())))
    return await asyncio.to_thread(demand_inference, sku, product, current["histories"][sku], units)


@router.post("/warehouse-os/vision")
async def inspect_image(image: Annotated[UploadFile, File()]):
    content = await image.read(MAX_IMAGE_BYTES + 1)
    await image.close()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Use a photo no larger than 6 MB.")
    try:
        return await asyncio.to_thread(inspect_receiving_image, content)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


def open_telemetry_session(websocket):
    with SessionLocal() as db:
        user, session_id, protocol = authenticate_socket(websocket, db)
        return user.id, session_id, protocol


async def telemetry(websocket: WebSocket):
    try:
        user_id, session_id, protocol = await asyncio.to_thread(open_telemetry_session, websocket)
    except HTTPException:
        await websocket.close(code=1008)
        return
    await websocket.accept(subprotocol=protocol)
    event_clock = asyncio.get_running_loop()
    authenticated = event_clock.time()
    next_snapshot = authenticated
    try:
        while True:
            now = event_clock.time()
            if now - authenticated >= 30:
                await asyncio.to_thread(verify_telemetry_session, user_id, session_id)
                authenticated = now
            if now >= next_snapshot:
                await websocket.send_json({"type": "snapshot", **snapshot(await warehouse_store.read(), utc_now())})
                next_snapshot = now + 1.5
            try:
                raw = await asyncio.wait_for(websocket.receive_text(), timeout=max(0.01, next_snapshot - now))
            except TimeoutError:
                continue
            try:
                message = json.loads(raw) if len(raw) <= 512 else None
            except ValueError:
                message = None
            if isinstance(message, dict) and message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            else:
                await websocket.send_json({"type": "error", "message": "Use the ping message to check the connection."})
    except WebSocketDisconnect:
        return
    except HTTPException:
        await websocket.close(code=1008)


async def run_simulator():
    while True:
        try:
            await warehouse_store.step()
        except Exception:
            logger.exception("Warehouse OS simulation update failed.")
        await asyncio.sleep(TICK_SECONDS)
