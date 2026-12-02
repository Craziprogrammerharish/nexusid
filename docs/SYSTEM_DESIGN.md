# System Design

## Functional requirements
- Register account and authenticate.
- Recover forgotten password by verified email.
- Federate Google and GitHub identities.
- Maintain central SSO session at Keycloak.
- Establish/revoke app-local sessions.
- Expose authenticated identity and protected APIs.
- Record authentication outcomes without secrets.

## Non-functional requirements
- Security: OIDC, HTTPS, secure cookies, brute-force defenses, least privilege.
- Availability: health checks, restart policy, database persistence.
- Scalability: stateless API replicas and shared session database.
- Observability: latency, throughput, error rate, readiness, audit events.
- Maintainability: modular services, pinned dependencies, tests and documentation.

## Capacity model
Estimate request rate from expected active users and request frequency. Load-test login bursts separately from steady-state authenticated API traffic. Keycloak login is cryptographically and database intensive; do not infer capacity from a trivial `/health/live` benchmark.

## Failure modes
- Keycloak unavailable: new logins fail; existing local sessions remain valid until app expiry unless online revocation checks are added.
- PostgreSQL unavailable: readiness fails; session lookup and audit writes fail closed.
- SMTP unavailable: password reset email cannot be delivered; alert on provider errors.
- Social provider unavailable: that provider's login path fails; local login remains available.
- Clock skew: can cause token/session validity errors; synchronize hosts with NTP.
