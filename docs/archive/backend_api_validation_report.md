# Backend API Validation Report

- **Total APIs Tested**: 199
- **Successful (200)**: 156
- **Not Found (404)**: 14
- **Internal Server Error (500)**: 1
- **Unauthorized (401)**: 0
- **Other Errors**: 28

## ❌ 404 Not Found
- DELETE http://127.0.0.1:8000/api/batch/1
- DELETE http://127.0.0.1:8000/api/expenses/1
- DELETE http://127.0.0.1:8000/api/iot/devices/1
- GET http://127.0.0.1:8000/api/batch/1
- GET http://127.0.0.1:8000/api/business/alerts${severity
- GET http://127.0.0.1:8000/api/business/board-meeting${type
- GET http://127.0.0.1:8000/api/business/financial${period
- GET http://127.0.0.1:8000/api/business/reports${type
- GET http://127.0.0.1:8000/api/iot/devices/1
- GET http://127.0.0.1:8000/api/orchestrator/workflows/1
- GET http://127.0.0.1:8000/api/predictive-center/predictions${queryStr
- POST http://127.0.0.1:8000/api/business/generate-report${type
- PUT http://127.0.0.1:8000/api/iot/devices/1
- PUT http://127.0.0.1:8000/api/orchestrator/incidents/1/resolve

## 💥 500 Internal Server Error
- DELETE http://127.0.0.1:8000/api/products/1

## ⚠️ Other Errors
- [400] DELETE http://127.0.0.1:8000/api/suppliers/1
- [400] DELETE http://127.0.0.1:8000/api/users/1
- [422] GET http://127.0.0.1:8000/api/business/query
- [422] GET http://127.0.0.1:8000/api/enterprise/search
- [422] POST http://127.0.0.1:8000/api/ai/chat
- [422] POST http://127.0.0.1:8000/api/batch/lookup
- [422] POST http://127.0.0.1:8000/api/batch/register
- [422] POST http://127.0.0.1:8000/api/digital-twin/simulate
- [307] POST http://127.0.0.1:8000/api/expenses
- [422] POST http://127.0.0.1:8000/api/iot/devices
- [422] POST http://127.0.0.1:8000/api/iot/devices/1/action
- [422] POST http://127.0.0.1:8000/api/iot/replay/play/stop
- [422] POST http://127.0.0.1:8000/api/iot/replay/start
- [422] POST http://127.0.0.1:8000/api/iot/simulation/speed
- [422] POST http://127.0.0.1:8000/api/network/transfer
- [422] POST http://127.0.0.1:8000/api/orchestrator/approvals/1/respond
- [422] POST http://127.0.0.1:8000/api/orchestrator/publish
- [422] POST http://127.0.0.1:8000/api/predictive-center/feedback
- [422] POST http://127.0.0.1:8000/api/predictive-center/what-if
- [307] POST http://127.0.0.1:8000/api/products
- [307] POST http://127.0.0.1:8000/api/sales
- [307] POST http://127.0.0.1:8000/api/suppliers
- [307] POST http://127.0.0.1:8000/api/users
- [422] POST http://127.0.0.1:8000/api/vision/capture
- [422] PUT http://127.0.0.1:8000/api/agents/orchestrator/recommendations/1/status
- [422] PUT http://127.0.0.1:8000/api/batch/1
- [422] PUT http://127.0.0.1:8000/api/enterprise/notifications/1/status
- [422] PUT http://127.0.0.1:8000/api/network/transfer/1
