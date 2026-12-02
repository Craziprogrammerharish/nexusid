# Low-Level Design (LLD)

## Data model
`app_sessions`
- `session_id`: random opaque identifier (primary key).
- `subject`: stable OIDC `sub` identifier.
- `email`, `display_name`: profile snapshots.
- `roles_json`: role snapshot for authorization decisions.
- `created_at`, `expires_at`, `revoked_at`: lifecycle timestamps.

`audit_events`
- `id`: generated primary key.
- `event_type`: login/logout.
- `subject`: OIDC subject where known.
- `outcome`: success/failure.
- `detail`: non-secret diagnostic label.
- `created_at`: UTC timestamp.

Identity credentials remain in Keycloak's own schema and must not be copied into the application database.

## API contracts
- `GET /login`: starts OIDC authorization-code flow.
- `GET /auth/callback`: exchanges code, creates application session.
- `GET /me`: returns current identity and session metadata.
- `POST /logout`: revokes local session and clears cookie.
- `GET /api/protected`: sample protected resource.
- `GET /health/live`: process liveness.
- `GET /health/ready`: database readiness.
- `GET /metrics`: Prometheus metrics.
- `GET /api/admin/audit`: role-protected audit listing.

## Security controls
- OIDC authorization-code flow; no implicit or password grant.
- OIDC state/nonce handled by Authlib.
- Exact redirect URI allowlisting.
- Opaque high-entropy app session ID.
- HttpOnly + SameSite cookie; Secure enabled in production.
- Server-side session expiry and revocation.
- No passwords or OAuth secrets in application database/logs.
- Admin endpoint requires `admin` realm role.
- Production requires HTTPS, CSRF strategy for state-changing browser actions, rate limiting, MFA, secret management and security review.

## Error handling
- OIDC callback failures return a generic authentication error; details are logged server-side.
- Database readiness failure returns HTTP 503.
- Missing/expired/revoked session returns HTTP 401.
- Missing admin role returns HTTP 403.
- Never log authorization codes, access tokens, refresh tokens, passwords, reset links or client secrets.
