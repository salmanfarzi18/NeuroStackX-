# Goal Classification Design

The Goal Classification Engine (`classification/classifier.py`) translates unstructured text goals into structured business metadata to drive planning.

## Taxonomy

The engine supports an 8-domain taxonomy:
1. `inventory`
2. `finance`
3. `vision`
4. `supply_chain`
5. `promotion`
6. `iot`
7. `security`
8. `business_intelligence`

Special categories include `multi_domain` (if multiple domains score highly) and `unknown`.

## Metadata Extraction

Beyond category, the classifier assigns vital business context:
- **Priority:** `critical`, `high`, `medium`, `low` (derived from keyword matching).
- **Business Value:** Expected ROI or impact.
- **Urgency (Hours):** Expected timeframe for completion.
- **Risk Level:** Potential negative impact if delayed or failed.
- **Expected Outcome:** Human-readable text describing the target end state.

## Implementation

The classifier uses a weighted keyword heuristic. Specific phrases (e.g. "reduce expiry") trigger precise, template-driven metadata overrides, while general queries fall back to category-level defaults.
