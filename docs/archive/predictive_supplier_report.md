# Phase 16 - Supplier delay & Performance Diagnostic

**Validated At:** 2026-07-05 13:59:38  
**Supplier Forecast Status:** 🟢 **PASS**

## Supplier Risk Calculations

The `SupplierPredictionEngine` tracks shipment history inside `procurement_plans`:
- **Late Delivery Risk**: Classified as Low, Medium, High based on delayed shipment ratios.
- **Delay Probability**: Calculated from actual late deliveries or simulated baseline probability.
- **Reliability Score**: $100 - DelayProbability$.
- **Performance Score**: Multi-criteria index incorporating delivery times and item fill rates.

## Dashboard Integration
- Projections join supplier tables to render names and detail performance on the dashboard.
