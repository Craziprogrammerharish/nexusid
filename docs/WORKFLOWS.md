# Workflows

## Sign up
Browser → Keycloak login page → Register → Keycloak validates required fields and email policy → account persisted by Keycloak → user signs in → OIDC callback → app session created.

## Sign in
Browser → `/login` → Keycloak → local credentials or social provider → OIDC callback → server-side app session → protected application.

## Forgot password
User selects Forgot password on Keycloak login page → enters registered email → Keycloak sends time-limited reset action email using configured SMTP → user chooses a new password → Keycloak updates credential → user signs in again.

## Google / GitHub
Browser → Keycloak → selected identity provider → provider consent/authentication → broker callback to Keycloak → Keycloak maps/links identity → OIDC callback to FastAPI.

## Logout
Browser POST `/logout` → FastAPI marks application session revoked → clears app cookie. For full IdP SSO logout across all relying parties, configure and invoke OIDC RP-Initiated Logout with an ID-token hint and registered post-logout redirect URI; this starter implements local application logout.

## Session expiry
Every request resolves the opaque session server-side. Expired or revoked sessions are rejected. The application cookie lifetime should not exceed the server-side expiry.
