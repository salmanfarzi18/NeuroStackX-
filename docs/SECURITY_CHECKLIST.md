# Security checklist

- Production requires a deployment-specific signing key and dedicated MySQL credentials.
- Private browser sessions use HttpOnly and SameSite cookies, with Secure set in production. A required trusted origin protects cookie-authenticated writes. Backend checks both the current user and the stored grant.
- Public forms are validated, rate-limited per worker, and return the reference only after persistence. Stable distributed limits still require trusted proxy and rate-limit configuration.
- Protect API access with user and role checks. Verify each operational endpoint against its required business permission before public rollout.
- Demo mutations and the test lab require development opt-in plus administrator access. Do not put a demo database behind a public route.
- Camera captures require authentication and use private, non-cacheable responses. Validate real footage boundaries, data retention, and storage configuration before launch.
- Assistant tools are read-only, validate input, and restrict output. The system lacks verified tenant isolation. Keep production data inside the agreed organizational boundary and review the model provider before enabling it.
- The npm audit initially reported six advisories affecting production dependencies. Next.js and related dependencies were updated in the lockfile, and the subsequent full npm audit reported zero known advisories.
- Complete Python dependency scanning, secrets rotation for historical deployments, membership isolation, remaining upload review, SMTP delivery, distributed throttling, and broader audit event coverage during staging.
