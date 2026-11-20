# Step 13: Multi-Warehouse Audit Report
**NeuroStackX (NSX) Platform Health Audit**

## 1. Inventory Visibility
- Multi-warehouse inventory summaries count 2 active warehouses (Chennai and Bangalore).
- Tracks Qty on Hand, Available Qty, and Outgoing transfers dynamically.

## 2. Stock Rebalancing & Transfers
- Stock Balancing Engine identifies deficits/surplus across nodes.
- Auto-rebalancing creates 11 transfer requests ( Bangalore and Hyderabad deficits).
- Route Optimization maps shipping distances (350.0 km Bangalore-Chennai) and evaluates optimal route costs.
- Risk engine maps warehouse composite risk scores (Chennai 34.8%, Bangalore 47.6%).
