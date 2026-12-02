# OpenAuth SSO

A self-hosted authentication service built around Keycloak (OpenID Connect), with a Python/FastAPI relying-party service, PostgreSQL audit/session storage, Prometheus metrics, Grafana, Docker Compose, Nginx and systemd deployment examples.

## Scope

- Central sign-up/sign-in and SSO through Keycloak.
- Password reset through Keycloak's built-in reset-credentials flow.
- Google and GitHub login through Keycloak identity-provider brokering.
- FastAPI OIDC client with server-side application sessions.
- JWT/JWKS-protected API example.
- PostgreSQL audit events and opaque application session IDs.
- Health/readiness endpoints, structured logs and Prometheus metrics.

**Important architecture boundary:** Keycloak is the identity provider and owns passwords, password hashing, reset tokens, MFA and upstream social-provider credentials. FastAPI is an OIDC client / relying party. Do not implement password storage or reset tokens in the FastAPI application.

## Quick start (local)

Requirements: Docker Desktop with Compose v2.

1. Copy `.env.example` to `.env` and change every secret.
2. Start:
   ```bash
   docker compose up -d --build
   ```
3. Open Keycloak Admin Console: http://localhost:8080/admin
   - Username/password: values in `.env` (`KEYCLOAK_ADMIN`, `KEYCLOAK_ADMIN_PASSWORD`)
4. Open the application: http://localhost:8000
5. Select **Sign in**. Keycloak serves the sign-in and registration screens.
6. Enable password recovery and email settings in Keycloak as described below.
7. Configure Google/GitHub identity providers in Keycloak as described below.

Local realm import creates:
- Realm: `openauth`
- OIDC client: `openauth-python`
- Client redirect URI: `http://localhost:8000/auth/callback`
- Client secret: local placeholder from `.env.example`

The realm import uses the local development client secret shown in `.env.example`. Keep the two values identical for local startup. If you rotate `OIDC_CLIENT_SECRET`, update the Keycloak client secret in the Admin Console to match. The local Compose setup uses an internal discovery/token endpoint and a browser-reachable authorization URL.

## Configure password reset / Gmail SMTP

Keycloak Admin Console → `openauth` realm → Realm settings → Email.

Use Gmail SMTP:
- Host: `smtp.gmail.com`
- Port: `587`
- From: your authorized Gmail address
- Enable authentication: yes
- Enable SSL: no (STARTTLS on port 587)
- Username: full Gmail address
- Password: Google App Password (not your normal Gmail password)

A Google App Password requires 2-Step Verification and may be unavailable for some managed/workspace accounts. Never commit it to Git. Configure it in the Keycloak admin console or inject it using a protected secret-management mechanism. Then go to Realm settings → Login and enable **Forgot password** / reset credentials. Test with a real mailbox.

## Configure Google sign-in

1. In Google Cloud Console, create an OAuth client of type **Web application**.
2. Add this authorized redirect URI (for local):
   `http://localhost:8080/realms/openauth/broker/google/endpoint`
3. In Keycloak Admin Console → `openauth` → Identity providers → Google:
   - Client ID: Google OAuth client ID
   - Client secret: Google OAuth client secret
   - Save.
4. In production, use the HTTPS broker redirect URI:
   `https://YOUR_AUTH_DOMAIN/realms/openauth/broker/google/endpoint`

Google Cloud setup: https://console.cloud.google.com/

## Configure GitHub sign-in

1. GitHub → Settings → Developer settings → OAuth Apps → New OAuth App.
2. Set callback URL:
   `http://localhost:8080/realms/openauth/broker/github/endpoint`
3. In Keycloak Admin Console → `openauth` → Identity providers → GitHub:
   - Client ID: GitHub OAuth client ID
   - Client secret: GitHub OAuth client secret
   - Save.
4. For production, use:
   `https://YOUR_AUTH_DOMAIN/realms/openauth/broker/github/endpoint`

GitHub settings: https://github.com/settings/developers

Do not paste OAuth secrets into chat, source code or Git.

## Production deployment checklist

This Compose file is a local development stack. Before exposing it to the internet:

- Use a supported Keycloak production deployment (`start --optimized` after building/configuring a production image), not `start-dev`.
- Use HTTPS for every public endpoint; set `KC_HOSTNAME` to the public HTTPS origin.
- Set `COOKIE_SECURE=true`; configure trusted proxy headers correctly.
- Replace all development secrets; store secrets outside Git.
- Use a managed or hardened PostgreSQL deployment with backups, restricted network access and TLS.
- Configure Gmail SMTP and verify password reset delivery.
- Configure Google/GitHub callbacks with HTTPS URLs.
- Restrict Keycloak admin access (VPN/IP allowlist), enable MFA for administrators and create named admin accounts.
- Configure rate limiting / bot protection at the edge; monitor failed logins and account lockouts.
- Configure Keycloak event listeners / event export for identity audit requirements.
- Configure backups, restore tests, alerting, log retention and patching.
- Review the threat model and security checklist in `docs/`.

## Useful endpoints

- `GET /` – landing page
- `GET /login` – begin OIDC authorization-code flow
- `GET /auth/callback` – OIDC callback
- `POST /logout` – revoke local application session
- `GET /me` – current authenticated identity
- `GET /api/protected` – protected example API
- `GET /health/live` – liveness
- `GET /health/ready` – readiness incl. database
- `GET /metrics` – Prometheus metrics

## Tests

```bash
docker compose exec api pytest -q
```

## License

MIT. Review upstream component licenses and notices separately.
