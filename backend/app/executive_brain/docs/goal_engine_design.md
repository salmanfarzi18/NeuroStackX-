# Goal Engine Design

**Module:** `app.executive_brain.goal_engine`

---

## Purpose

The Goal Engine is the front door of the Executive Brain. It accepts unstructured business goals from operators or calling systems, validates them, classifies them into a domain category, and assigns a priority level.

---

## Components

### `GoalClassifier` (`classifiers.py`)
Stateless keyword-based heuristic classifier.

**Category Classification:**
- Scans goal text for domain-specific keyword phrases.
- Returns `(GoalCategory, confidence: float)`.
- Confidence is normalised from keyword hit ratio (0.0–0.99).
- When two domains score within 70% of each other → `MULTI_DOMAIN`.

**Priority Classification:**
- Checks for urgency keywords in priority order: CRITICAL → HIGH → LOW.
- Defaults to MEDIUM when no signal is detected.

**Supported Categories:**

| Category | Signal Keywords (sample) |
|---|---|
| `inventory` | stock, reorder, shelf, SKU, safety stock, replenish |
| `vision` | camera, yolo, detect, ocr, barcode, bounding box |
| `prediction` | forecast, predict, ML, model, regression, demand trend |
| `iot` | sensor, temperature, MQTT, threshold, telemetry |
| `business_intelligence` | report, dashboard, KPI, revenue, analytics |
| `demand` | sales, velocity, seasonal, promotion |
| `risk` | expiry, shortage, hazard, critical, loss |
| `cost` | budget, margin, pricing, reduce cost |
| `procurement` | supplier, purchase order, lead time, sourcing |
| `multi_domain` | Multiple domains fire simultaneously |
| `unknown` | No domain keywords detected |

---

### `GoalEngine` (`engine.py`)
Stateless processing pipeline.

**`submit(goal_input: GoalInput) → GoalClassified`**

Pipeline:
1. **Validation** — runs `_validate()`: length check, blocked pattern detection, soft warnings.
2. **Classification** — calls `GoalClassifier.classify_category()` (overridden by `category_hint` if provided).
3. **Prioritization** — calls `GoalClassifier.classify_priority()` (overridden by `priority_hint` if provided).
4. **Response** — returns `GoalClassified` with `status=CLASSIFIED` or `status=REJECTED`.

**`reclassify(goal, new_category, new_priority)`** — Override classification post-hoc without re-running the full pipeline.

---

## Schemas

```python
class GoalInput(BaseModel):
    goal_text: str          # 10–2000 characters, stripped
    requested_by: str       # "system" | user identifier
    category_hint: Optional[GoalCategory]
    priority_hint: Optional[GoalPriority]
    metadata: Optional[Dict[str, Any]]
    tags: List[str]

class GoalClassified(BaseModel):
    goal_id: str            # UUID v4
    goal_text: str
    requested_by: str
    category: GoalCategory
    priority: GoalPriority
    status: GoalStatus      # CLASSIFIED | REJECTED
    confidence: float       # 0.0–1.0
    tags: List[str]
    metadata: Optional[Dict[str, Any]]
    validation: ValidationResult
    created_at: datetime
    updated_at: datetime
```

---

## Validation Rules

| Rule | Severity | Description |
|---|---|---|
| Minimum 10 chars | Hard (REJECTED) | Goal text too short |
| Blocked patterns | Hard (REJECTED) | "delete all", "drop database", "shutdown server" |
| Text length > 1000 | Soft (WARNING) | Advises summarisation |
| No tags | Soft (WARNING) | Advises tagging for discoverability |

---

## Goal Lifecycle

```
GoalInput → Validation → (REJECTED if invalid)
                       → Classification → Prioritization → GoalClassified(CLASSIFIED)
                                                                    ↓
                                                          Planner.create_plan()
```
