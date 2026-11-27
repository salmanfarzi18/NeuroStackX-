"""Read-only answers for common warehouse questions, independent of an AI provider."""

from datetime import date, datetime, timedelta, timezone
import re

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.models import Forecast, Inventory, Product, ProductBatch
from app.services.warehouse_diagnostics import diagnose_warehouse, preview_stock_change


STOCK = re.compile(r"\b(?:how many|how much|in stock|stock|inventory|units? left|available|remaining)\b", re.I)
EXPIRY = re.compile(r"\b(?:expir\w*|expries|batches?)\b", re.I)
DEMAND = re.compile(r"\b(?:demand|forecast\w*)\b", re.I)
BEFORE_EXPIRY = re.compile(r"\b(?:sell|clear)\b.*\bbefore\b.*\bexpir\w*", re.I | re.S)
LOW_STOCK = re.compile(r"\b(?:low stock|(?:inventory|stock).{0,12}\blow|below.{0,12}reorder)\b", re.I)
STOCK_SUMMARY = re.compile(r"\b(?:summary|overview|overall|total)\b", re.I)
DEFINITION = re.compile(r"^\s*(?:define\b|what (?:is|are|does)\s+(?:an?\s+|the term\s+)|what does .+ mean\b)", re.I)
WRITE_REQUEST = re.compile(r"^\s*(?:please\s+)?(?:(?:can|could|would) you\s+)?(?:adjust|change|update|set|delete|remove|approve|order|reorder|replenish|add|receive|ship)\b", re.I)
REPLENISH = re.compile(r"^\s*(?:please\s+)?(?:(?:can|could|would) you\s+)?(?:place an order for|reorder|replenish|order)\s+(.+?[\w)])\s*[.?!]*$", re.I)
SCENARIO = re.compile(
    r"\b(?:what if|simulate|preview)\s+(?:(?:i|we|you)\s+)?"
    r"(add(?:ing)?|receiv(?:e|ing)|order(?:ing)?|remov(?:e|ing)|sell(?:ing)?|shipp?(?:ing)?)\s+"
    r"([0-9]+(?:,[0-9]{3})*)\s+(?:(?:units?|packs?|bags?|boxes|cartons?|cases?)\s+"
    r"(?:(?:of|to|from)\s+)?|(?:of|to|from)\s+)(.+?)\s*[.?!]*$",
    re.I,
)
REPHRASE = re.compile(r"^\s*(?:i (?:didn['’]?t|don['’]?t) (?:get|understand)(?: (?:it|that))?|explain (?:again|simply)|say (?:that|it) (?:more simply|again))[.!?\s]*$", re.I)
FINANCIAL_REPORT = re.compile(r"\b(?:financial|finacial)\s+(?:document|report|statement|summary)\b", re.I)
DETAIL_REQUEST = re.compile(
    r"^\s*(?:i (?:need|want) (?:it )?(?:in )?detail(?:s|ed)?|(?:show (?:me )?)?more details?|"
    r"(?:explain|expand on) (?:it|that|this)(?: in detail)?|(?:give me )?(?:more detail|an action plan)|"
    r"what should (?:i|we) do(?: next)?|why(?: is that)?|(?:how (?:do|can) (?:i|we) )?(?:fix|solve) (?:it|that|this))[.!?\s]*$",
    re.I,
)
DIAGNOSE = re.compile(
    r"\b(?:diagnos\w*|problems?|issues?|what(?:'s| is) wrong|what needs attention|what should (?:i|we) fix|"
    r"(?:how (?:do|can|should) (?:i|we) )?(?:solve|fix|prioriti[sz]e)|why (?:is|are).{1,80}\blow)\b",
    re.I,
)
WORDS = re.compile(r"[a-z0-9]+", re.I)
FORECAST_PERIOD = re.compile(r"\b(?:(?:next|for)\s+(\d{1,4})\s+days?|(\d{1,4})[-\s]+day(?=\s+demand\b|\s+forecast\b))\b", re.I)
IGNORED = set("""
    a about across all also amount an and are available batch batches before best by can check count could current currently
    date dates day days do does earliest executive expire expires expired expiring expiry expiration expries explain for forecast
    forecasted forecasting from get give going got has have here how i in information inventory is it its know left low
    let like list me month much many my name near need newest next of on or our over overview pack packet packets packs pieces
    please predicted product products quantities quantity recent recorded remaining reorder right sell shelf show sku stock
    summary tell that the their them there these they this those to today together tomorrow total unit units us want warehouse we week
    weeks what whats s when which will with would you your demand window first set
    attention can causes diagnose diagnosis fix issue issues wrong needs problem problems risk risks solve why should prioritize
    bags bag boxes box bottle bottles carton cartons case cases now
""".split())


def reply(text: str, *sources: str) -> dict:
    return {"text": text, "sources": list(sources), "confidence_score": None, "provider": "Warehouse records"}


def terms(question: str) -> list[str]:
    question = re.sub(r"\bjim[\s-]+jam\b", "jimjam", question, flags=re.I)
    question = FORECAST_PERIOD.sub("", question)
    return [word for word in WORDS.findall(question.lower()) if word not in IGNORED][:12]


def lookup_products(db: Session, words: list[str]) -> list[Product]:
    query = db.query(Product)
    compact_name = func.replace(func.replace(Product.name, " ", ""), "-", "")
    for word in dict.fromkeys(words):
        query = query.filter(or_(
            compact_name.icontains(word, autoescape=True),
            Product.sku.icontains(word, autoescape=True),
        ))
    matches = query.order_by(Product.name, Product.sku).limit(6).all()
    normalized = "".join(words)
    for field in ("sku", "name"):
        exact = [item for item in matches if "".join(WORDS.findall(getattr(item, field).lower())) == normalized]
        if exact:
            return exact
    return matches


def forecast_window(question: str) -> int:
    match = FORECAST_PERIOD.search(question)
    if match:
        return int(match[1] or match[2])
    if re.search(r"\b(?:today|tomorrow)\b", question, re.I):
        return 1
    return 30 if re.search(r"\bnext month\b", question, re.I) else 7


def forecast_start(question: str, today: date) -> date:
    return today + timedelta(days=1) if re.search(r"\btomorrow\b", question, re.I) else today


def warehouse_demand(db: Session, question: str, *, simpler: bool = False) -> dict:
    days = forecast_window(question)
    if not 1 <= days <= 30:
        return reply("Choose a forecast period of 1 to 30 days.")

    start = forecast_start(question, datetime.now(timezone.utc).date())
    end = start + timedelta(days=days)
    rows = db.query(Forecast.product_id, Forecast.forecast_date, Forecast.forecasted_quantity).join(Product).filter(
        Forecast.forecast_date >= datetime.combine(start, datetime.min.time()),
        Forecast.forecast_date < datetime.combine(end, datetime.min.time()),
    ).order_by(Forecast.created_at.desc(), Forecast.id.desc())
    predicted = {}
    for product_id, forecast_date, quantity in rows:
        predicted.setdefault((product_id, forecast_date.date()), quantity)
    if not predicted:
        return reply(f"There’s no demand forecast saved for the warehouse for the {days}-day period starting {start:%d %b}.", "Stored demand forecasts")

    catalog_size = db.query(func.count(Product.id)).scalar()
    products_with_forecasts = len({product_id for product_id, _ in predicted})
    total = sum(predicted.values())
    period = f"{start:%d %b}–{end - timedelta(days=1):%d %b %Y}"
    full = len(predicted) == catalog_size * days
    if simpler:
        text = f"In simple terms: the saved forecast predicts {total:,} units may sell during {period}."
        if not full:
            text += " Some products or days have no forecast, so this is only a partial picture."
    else:
        coverage = f"Coverage: {products_with_forecasts} of {catalog_size} products and {len(predicted)} of {catalog_size * days} product-days."
        text = f"Warehouse demand forecast for {period}: {total:,} units.\n\n{coverage}"
        if not full:
            text += " This is a partial forecast. Missing records are excluded from the total."
        text += "\n\nYou can ask for a specific product or a different period."
    return reply(text, "Stored demand forecasts")


def dated_forecasts(db: Session, product_id: int, start: date, end: date) -> dict[date, int]:
    result = {}
    rows = db.query(Forecast.forecast_date, Forecast.forecasted_quantity).filter(
        Forecast.product_id == product_id,
        Forecast.forecast_date >= datetime.combine(start, datetime.min.time()),
        Forecast.forecast_date < datetime.combine(end, datetime.min.time()),
    ).order_by(Forecast.created_at.desc(), Forecast.id.desc())
    for forecast_date, quantity in rows:
        result.setdefault(forecast_date.date(), quantity)
    return result


def product_answer(db: Session, product: Product, question: str, *, stock: bool, expiry: bool, demand: bool) -> dict:
    today = datetime.now(timezone.utc).date()
    lines = [f"{product.name} ({product.sku})"]
    sources = ["Product catalog"]
    if stock:
        records, count, reorder_point = db.query(
            func.count(Inventory.id), func.sum(Inventory.quantity_on_hand), func.min(Inventory.reorder_point),
        ).filter(
            Inventory.product_id == product.id,
        ).one()
        lines.append(f"Recorded stock: {count:,} units on hand." if records else "Recorded stock: no stock record.")
        if records == 1 and LOW_STOCK.search(question):
            lines.append(f"Reorder point: {reorder_point:,} units.")
        sources.append("Inventory records")

    if expiry:
        batches = db.query(ProductBatch.expiry_date, ProductBatch.remaining_quantity, ProductBatch.batch_number).filter(
            ProductBatch.product_id == product.id,
            ProductBatch.remaining_quantity > 0,
        ).order_by(ProductBatch.expiry_date, ProductBatch.batch_number).all()
        upcoming = [row for row in batches if row.expiry_date.date() >= today]
        expired = sum(row.remaining_quantity for row in batches if row.expiry_date.date() < today)
        lines.append("Upcoming batch expiry:" if upcoming else "No upcoming expiry is recorded for batches with stock.")
        for row in upcoming[:6]:
            lines.append(f"• {row.expiry_date:%d %b %Y} · {row.remaining_quantity:,} units · batch {row.batch_number}")
        if len(upcoming) > 6:
            lines.append(f"{len(upcoming) - 6} more batches are listed in Expiry Center.")
        if expired:
            lines.append(f"Already expired: {expired:,} units remain in batch records.")
        sources.append("Batch expiry records")

    if demand:
        before_expiry = bool(BEFORE_EXPIRY.search(question))
        if before_expiry and not upcoming:
            lines.append("I need an upcoming batch expiry date to compare demand before expiry.")
            return reply("\n\n".join(lines), *sources)
        days = (upcoming[0].expiry_date.date() - today).days if before_expiry else forecast_window(question)
        if days == 0 and before_expiry:
            lines.append("The earliest batch expires today. There are no full forecast days before its expiry date.")
            return reply("\n\n".join(lines), *sources)
        if not 1 <= days <= 30:
            lines.append("I can check a demand forecast window of 1 to 30 days. Please choose a period within that range.")
            return reply("\n\n".join(lines), *sources)
        start = today if before_expiry else forecast_start(question, today)
        end = start + timedelta(days=days)
        predictions = dated_forecasts(db, product.id, start, end)
        total = sum(predictions.values())
        span = f"{start:%d %b %Y}" if days == 1 else f"{start:%d %b}–{end - timedelta(days=1):%d %b %Y}"
        if not predictions:
            lines.append(f"No demand forecast is recorded for {span}.")
        elif len(predictions) < days:
            lines.append(f"Forecast demand for {span}: {total:,} units across {len(predictions)} of {days} days. The remaining days have no forecast.")
        else:
            lines.append(f"Forecast demand for {span}: {total:,} units over {days} {'day' if days == 1 else 'days'}.")
            if before_expiry:
                earliest = upcoming[0].expiry_date.date()
                expiring = sum(row.remaining_quantity for row in upcoming if row.expiry_date.date() == earliest)
                comparison = "covers" if total >= expiring else "falls short of"
                lines.append(f"Predicted demand {comparison} the {expiring:,} units expiring first, assuming those units are sold first.")
        sources.append("Stored demand forecasts")

    return reply("\n\n".join(lines), *sources)


def answer_from_records(db: Session, question: str, history: list[dict]) -> dict | None:
    scenario = SCENARIO.search(question)
    if scenario:
        direction, raw_units, target = scenario.groups()
        units = int(raw_units.replace(",", ""))
        if not 1 <= units <= 2_000_000_000:
            return reply("Enter a positive quantity within the stock range to preview the change.")
        location = re.search(r"\s+(?:in|at) warehouse\s+#?(\d{1,9})$", target, re.I)
        candidates = terms(target[:location.start()] if location else target)
        matches = lookup_products(db, candidates) if candidates else []
        if len(matches) != 1:
            return reply("Use one exact product name or SKU in the scenario, for example ‘What if I add 20 units of [SKU]?’")
        change = -units if direction.lower().startswith(("remov", "sell", "ship")) else units
        return preview_stock_change(db, matches[0], change, int(location[1]) if location else None)

    replenish = REPLENISH.search(question)
    if replenish:
        candidates = terms(replenish[1])
        matches = lookup_products(db, candidates) if candidates else []
        if len(matches) == 1:
            result = diagnose_warehouse(db, matches[0])
            result["text"] = ("Replenishment review · check physical stock, inbound deliveries, and supplier lead time before placing an order.\n\n"
                              + result["text"])
            result["actions"] = list(dict.fromkeys([*result["actions"], "inventory", "recommendations"]))
            return result
        return reply("Which product do you want to review for replenishment? Enter the SKU, for example ‘Reorder FOOD-RIC-10K’.")

    if WRITE_REQUEST.search(question):
        return {**reply("Review the changes in Inventory or Recommendations. To compare first, ask ‘What if I add 20 units of [SKU]?’"),
                "actions": ["inventory", "recommendations"]}

    detail = bool(DETAIL_REQUEST.search(question))
    prior_question = next((turn["content"] for turn in reversed(history)
                           if turn["role"] == "user" and not DETAIL_REQUEST.search(turn["content"])
                           and not REPHRASE.search(turn["content"])), "")
    if detail or DIAGNOSE.search(question):
        candidates = terms(prior_question if detail else question)
        matches = lookup_products(db, candidates) if candidates else []
        if len(matches) > 1:
            options = "\n".join(f"• {item.name} ({item.sku})" for item in matches[:5])
            return reply(f"Which product do you mean? Reply with the SKU.\n\n{options}", "Product catalog")
        if not detail and candidates and not matches and not re.search(r"\bwarehouse\b", question, re.I):
            return reply("I couldn’t match that issue to a product. Give me the product name or SKU, or ask me to diagnose the warehouse.")
        return diagnose_warehouse(db, matches[0] if matches else None)

    simpler = bool(REPHRASE.search(question))
    if simpler:
        question = next((turn["content"] for turn in reversed(history)
                         if turn["role"] == "user" and not REPHRASE.search(turn["content"])), question)
    if FINANCIAL_REPORT.search(question):
        return reply("Choose the dates for your financial report. Open Reports below and select Financial, then enter the start and end dates. I can generate it from recorded sales and expenses.")
    lookup_text = question
    product_selection = not (STOCK.search(question) or EXPIRY.search(question) or DEMAND.search(question)) and 0 < len(terms(question)) <= 4
    if product_selection and not DEFINITION.search(question) and not WRITE_REQUEST.search(question):
        if STOCK.search(prior_question) or EXPIRY.search(prior_question) or DEMAND.search(prior_question):
            question = prior_question
        elif lookup_products(db, terms(question)):
            question = f"Stock for {question}"
    if history and history[-1]["role"] == "assistant" and history[-1]["content"].startswith("Which product do you mean?"):
        previous = next((turn["content"] for turn in reversed(history) if turn["role"] == "user"), "")
        if len(terms(question)) <= 4 and not (STOCK.search(question) or EXPIRY.search(question) or DEMAND.search(question)):
            question = previous
    compare_expiry = bool(BEFORE_EXPIRY.search(question))
    stock = bool(STOCK.search(question))
    expiry = bool(EXPIRY.search(question)) or compare_expiry
    demand = bool(DEMAND.search(question)) or compare_expiry
    if DEFINITION.search(question) or not (stock or expiry or demand):
        return None

    keywords = terms(lookup_text)
    if LOW_STOCK.search(question) and not keywords:
        rows = db.query(Product.name, Product.sku, Inventory.quantity_on_hand, Inventory.reorder_point).join(Inventory).filter(
            Inventory.quantity_on_hand <= Inventory.reorder_point,
        ).order_by(Inventory.quantity_on_hand, Product.sku).limit(10).all()
        lines = [f"• {name} ({sku}): {quantity} on hand · reorder point {threshold}" for name, sku, quantity, threshold in rows]
        return reply("Stock records at or below their reorder point:\n" + "\n".join(lines) if lines
                     else "No recorded stock is at or below its reorder point.", "Inventory records")
    if stock and STOCK_SUMMARY.search(question) and not keywords:
        products = db.query(func.count(Product.id)).scalar()
        units, records = db.query(func.sum(Inventory.quantity_on_hand), func.count(Inventory.id)).one()
        low_stock = db.query(func.count(Inventory.id)).filter(Inventory.quantity_on_hand <= Inventory.reorder_point).scalar()
        stock_total = f"{units:,} units on hand across {records:,} stock records." if records else "There are no recorded stock counts."
        return reply(f"{products:,} products in the catalog. {stock_total}\n\n"
                     f"{low_stock:,} stock records are at or below their reorder point.", "Product catalog", "Inventory records")

    if not keywords:
        for turn in reversed(history):
            if turn["role"] != "user":
                continue
            previous = turn["content"]
            if STOCK.search(previous) or EXPIRY.search(previous) or DEMAND.search(previous):
                if simpler and previous == lookup_text:
                    continue
                keywords = terms(previous)
                break
            previous_terms = terms(previous)
            if 0 < len(previous_terms) <= 4 and lookup_products(db, previous_terms):
                keywords = previous_terms
                break
    if demand and not expiry and not keywords:
        return warehouse_demand(db, question, simpler=simpler)
    if not keywords:
        return None
    matches = lookup_products(db, keywords)
    if not matches:
        return None
    if len(matches) > 1:
        options = "\n".join(f"• {item.name} ({item.sku})" for item in matches[:5])
        return reply(f"Which product do you mean? Reply with the SKU.\n\n{options}", "Product catalog")
    return product_answer(db, matches[0], question, stock=stock, expiry=expiry, demand=demand)


def offline_help(question: str, *, warehouse_only: bool = False) -> dict:
    if DEFINITION.search(question) and re.search(r"\breorder point\b", question, re.I):
        text = "A reorder point is the stock level at which you should consider replenishing. It usually covers expected demand during supplier lead time plus a buffer for uncertainty."
    elif DEFINITION.search(question) and re.search(r"\bdemand forecast\b", question, re.I):
        text = "A demand forecast estimates how much of a product customers may buy during a future period. Compare it with actual sales and use the forecast as one input for stocking decisions."
    elif EXPIRY.search(question) or DEMAND.search(question) or re.search(r"\b(?:stock|inventory|sku)\b", question, re.I):
        text = "I couldn’t match that question to a warehouse record. Try the product name as it appears in Products, or enter its SKU. For example: “How many units of [SKU] are in stock, when do they expire, and what’s the 7-day demand?”"
    elif re.fullmatch(r"\s*(?:hi|hey|hello)[!.\s]*", question, re.I):
        text = "Hi! I can look up recorded stock, batch expiry dates, and demand forecasts. Which product would you like to check?"
    else:
        text = (
            "Ask me to diagnose the warehouse, list urgent issues, or investigate a product by name or SKU."
            if warehouse_only
            else "I can answer warehouse questions from your records. General AI answers are currently unavailable."
        )
    return {"text": text, "sources": [], "confidence_score": None, "provider": "NeuroStack guide"}
