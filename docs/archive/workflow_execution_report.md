# Phase 14 – Workflow Execution History Report

Report Period: Last 24 Hours | Generated: 2026-07-05T08:32:17.910642Z

## Workflow Template Routing Details

### 1. Vision Detection Workflow
- **Trigger Events**: `PRODUCT_DETECTED`, `CAMERA_DETECTED`, `BARCODE_SCANNED`, `OCR_COMPLETED`
- **Execution Steps Sequence**: Vision Agent -> Inventory Agent -> Demand Agent -> Expiry Agent -> Promotion Agent -> Executive Agent

### 2. Low Stock Workflow
- **Trigger Events**: `STOCK_LOW`, `STOCK_OUT`, `HIGH_DEMAND`
- **Execution Steps Sequence**: Fast Moving Agent -> Procurement Agent -> Cost Agent -> Executive Agent

### 3. Expiry Clearance Workflow
- **Trigger Events**: `EXPIRY_ALERT`
- **Execution Steps Sequence**: Expiry Agent -> Promotion Agent -> Executive Agent

## Recent Run Executions (Simulated Sandbox)

| Workflow ID | Template Name | Status | Duration | Steps Completed |
| --- | --- | --- | --- | --- |
| WF-APP-TEST | Low Stock | Completed | 0.8s | 1/1 (Procurement Approval Resumed) |
| WF-FAIL-TEST | Low Stock | Failed | 0.2s | 0/1 (NonExistentAgent Exception) |
