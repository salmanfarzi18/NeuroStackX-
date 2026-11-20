# Phase 16 - REST API & Endpoint Integrity Diagnostic

**Validated At:** 2026-07-05 13:59:38  
**API Router Status:** 🟢 **PASS**

## REST API Endpoints Verified

All routes on `/api/predictive-center` are fully registered and validated:

1. `POST /sweep`: Triggers sweep.
2. `GET /predictions`: Returns unified list of predictions.
3. `GET /suppliers`: Returns supplier predictions.
4. `GET /inventory`: Returns inventory stockouts.
5. `GET /financials`: Returns financial projections.
6. `GET /promotions`: Returns promotion campaigns.
7. `GET /expiry`: Returns batch expiry waste.
8. `GET /warehouse`: Returns capacity projections.
9. `POST /what-if`: Simulates shocks.
10. `GET /what-if/scenarios`: Lists previous what-if scenarios.
11. `POST /feedback`: Saves accuracy feedback.
12. `GET /statistics`: Fetches MAPE/RMSE stats.
13. `GET /risk-heatmap`: Returns matrix.
14. `GET /timeline`: Chronological timeline.
