"""Inference and backtesting for the OS command center."""

from datetime import date, timedelta
from functools import lru_cache
from io import BytesIO
from math import ceil
from pathlib import Path
from re import findall
from threading import Lock

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings

_vision_lock = Lock()
_demand_lock = Lock()


@lru_cache(maxsize=1)
def cold_chain_model():
    from sklearn.ensemble import IsolationForest

    rng = np.random.default_rng(47)
    baseline = np.column_stack((rng.normal(4, 0.6, 200), rng.normal(0.45, 0.1, 200),
                                rng.normal(23, 6, 200)))
    return IsolationForest(n_estimators=48, random_state=47, contamination=0.04, n_jobs=1).fit(baseline)


def detect_anomaly(temperature, vibration, latency):
    model = cold_chain_model()
    score = float(model.decision_function([[temperature, vibration, latency]])[0])
    return {"flagged": score < 0, "score": round(score, 3), "calibration": "Simulated normal-operation baseline"}


def lag_rows(values, width=7):
    return np.lib.stride_tricks.sliding_window_view(values, width + 1)


@lru_cache(maxsize=128)
def boosted_demand(history):
    from xgboost import XGBRegressor

    raw = np.asarray(history, dtype=np.float32)
    rows = lag_rows(raw)
    train, test = rows[:-7], rows[-7:]
    # Use a chronological holdout. The latest seven actual observations never enter either training fit.
    xgb = XGBRegressor(n_estimators=45, max_depth=3, learning_rate=0.08, n_jobs=1,
                       random_state=17, objective="reg:squarederror")
    xgb.fit(train[:, :-1], train[:, -1])
    xgb_mae = float(np.abs(xgb.predict(test[:, :-1]) - test[:, -1]).mean())
    baseline = float(np.abs(test[:, -2] - test[:, -1]).mean())
    context = list(raw[-7:])
    estimates = []
    for _ in range(7):
        estimate = max(0, round(float(xgb.predict(np.asarray([context[-7:]], dtype=np.float32))[0]), 1))
        estimates.append(estimate)
        context.append(estimate)
    return estimates, xgb_mae, baseline


@lru_cache(maxsize=32)
def _train_demand(history):
    import torch
    from torch import nn

    xgb_predictions, xgb_mae, baseline = boosted_demand(history)
    raw = np.asarray(history, dtype=np.float32)
    scale = max(float(raw[:-7].max()), 1)
    rows = lag_rows(raw)
    train, test = rows[:-7], rows[-7:]

    class DemandLSTM(nn.Module):
        def __init__(self):
            super().__init__()
            self.sequence = nn.LSTM(1, 8, batch_first=True)
            self.output = nn.Linear(8, 1)

        def forward(self, features):
            result, _ = self.sequence(features)
            return self.output(result[:, -1, :]).squeeze(-1)

    with _demand_lock, torch.random.fork_rng(devices=[]), torch.backends.mkldnn.flags(enabled=False):
        torch.manual_seed(17)
        model = DemandLSTM()
        optimizer = torch.optim.Adam(model.parameters(), lr=0.035)
        inputs = torch.tensor(train[:, :-1].copy() / scale).unsqueeze(-1)
        targets = torch.tensor(train[:, -1].copy() / scale)
        for _ in range(25):
            optimizer.zero_grad()
            loss = nn.functional.mse_loss(model(inputs), targets)
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            test_predictions = model(torch.tensor(test[:, :-1].copy() / scale).unsqueeze(-1)).numpy() * scale
            lstm_mae = float(np.abs(np.maximum(test_predictions, 0) - test[:, -1]).mean())
            lstm_context = list(raw[-7:])
            lstm_predictions = []
            for _ in range(7):
                model_input = torch.tensor(np.asarray(lstm_context[-7:], dtype=np.float32) / scale).view(1, 7, 1)
                lstm_next = max(0, round(float(model(model_input)[0]) * scale, 1))
                lstm_context.append(lstm_next)
                lstm_predictions.append(lstm_next)
    return lstm_predictions, xgb_predictions, lstm_mae, xgb_mae, baseline


def demand_inference(sku, product, history, available):
    sales = history["sales"]
    base = {"sku": sku, "history": sales[-21:], "stored_forecast": history["forecast"], "available": available}
    if len(sales) < 28:
        return base | {"status": "insufficient_history", "required_days": 28}
    lstm, boosted, lstm_error, xgb_error, baseline = _train_demand(tuple(point["units"] for point in sales))
    last_day = date.fromisoformat(sales[-1]["day"])
    horizon = min(product["lead_days"], 7)
    target = ceil(sum(boosted[:horizon]) + xgb_error * horizon)
    return base | {
        "status": "evaluated",
        "forecast": [{"day": str(last_day + timedelta(days=index + 1)), "lstm": estimate, "xgboost": boosted[index]}
                     for index, estimate in enumerate(lstm)],
        "metrics": {"lstm_mae": round(lstm_error, 2), "xgboost_mae": round(xgb_error, 2),
                    "baseline_mae": round(baseline, 2), "holdout_days": 7, "training_days": len(sales) - 7},
        "reorder": {"lead_days": horizon, "target": target, "shortfall": max(0, target - available)},
    }


@lru_cache(maxsize=1)
def ocr_reader():
    import easyocr

    return easyocr.Reader(["en"], gpu=False, model_storage_directory=settings.WAREHOUSE_OS_OCR_PATH or None,
                          download_enabled=settings.WAREHOUSE_OS_OCR_DOWNLOAD)


@lru_cache(maxsize=1)
def vision_model():
    from ultralytics import YOLO

    if settings.WAREHOUSE_OS_YOLO_PATH:
        path = Path(settings.WAREHOUSE_OS_YOLO_PATH)
    else:
        path = Path(__file__).resolve().parents[3] / "models" / "vision" / "best.pt"
    if not path.is_file():
        raise FileNotFoundError("The configured YOLO weights file is missing.")
    return YOLO(str(path)), path.name


def inspect_receiving_image(content):
    import cv2

    try:
        with Image.open(BytesIO(content)) as original:
            if original.format not in {"JPEG", "PNG", "WEBP"} or original.width * original.height > 16_000_000:
                raise ValueError("Use a JPEG, PNG, or WebP image with at most 16 megapixels.")
            photo = ImageOps.exif_transpose(original).convert("RGB")
            photo.thumbnail((1280, 1280))
    except (UnidentifiedImageError, Image.DecompressionBombError) as error:
        raise ValueError("The file could not be read as a supported image.") from error
    frame = cv2.cvtColor(np.asarray(photo), cv2.COLOR_RGB2BGR)
    height, width = frame.shape[:2]
    detections, text_lines, barcodes = [], [], []
    with _vision_lock:
        detector, weight_name = vision_model()
        for result in detector.predict(frame, imgsz=640, device="cpu", verbose=False):
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                detections.append({"label": result.names[int(box.cls[0])], "score": float(box.conf[0]),
                                   "box": [x1 / width, y1 / height, x2 / width, y2 / height]})
        try:
            for _, line, score in ocr_reader().readtext(frame, detail=1):
                text_lines.append({"text": str(line), "score": round(float(score), 3)})
            ocr_status = "read"
        except (OSError, ImportError, RuntimeError):
            ocr_status = "unavailable"
        if hasattr(cv2, "barcode_BarcodeDetector"):
            ok, values, _, _ = cv2.barcode_BarcodeDetector().detectAndDecodeWithType(frame)
            if ok:
                barcodes.extend(value for value in values if value)
        qr_value, _, _ = cv2.QRCodeDetector().detectAndDecode(frame)
        if qr_value:
            barcodes.append(qr_value[:100])
    dates = []
    for item in text_lines:
        for year, month, day in findall(r"\b(20\d\d)[./-](\d{1,2})[./-](\d{1,2})\b", item["text"]):
            try:
                dates.append(date(int(year), int(month), int(day)).isoformat())
            except ValueError:
                continue
    return {"weights": weight_name, "objects": detections[:100], "text": text_lines[:100],
            "barcodes": sorted(set(barcodes)), "label_dates": sorted(set(dates)), "ocr_status": ocr_status}
