# Architecture

```mermaid
flowchart LR
  Browser --> Website[Next.js public pages]
  Browser --> Workspace[Next.js private workspace]
  Browser --> Gateway[Same-origin service proxy]
  Workspace -->|Validate session| API[FastAPI]
  Gateway --> API
  API --> Database[(MySQL production / SQLite development)]
  API --> Modules[Inventory, forecasting, risk, and vision]
  API --> Model[Optional language model]
  Model --> Tools[Validated read-only warehouse tools]
  Tools --> Database
  API --> Mail[Optional SMTP recovery]
```

FastAPI validates the session and current role. The browser uses an HttpOnly cookie backed by signed tokens and SQL grants. REST clients can receive bearer tokens using the existing login endpoints. The same operational guard runs before eligible WebSocket connections.

Public inquiries use a validated endpoint and return their reference after commit. The public warehouse map uses clearly labeled examples. It has no access to private warehouse data.

Current access is scoped by global role within a single workspace. Multiple warehouses are application entities, with organization-level isolation still pending.
