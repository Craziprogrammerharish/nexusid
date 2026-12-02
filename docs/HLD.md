# High-Level Design (HLD)

## Goals
- Central identity across independent applications.
- Standards-based OIDC authorization-code flow.
- Registration, sign-in, sign-out and password recovery.
- Google and GitHub identity-provider brokering.
- Server-side application sessions and auditability.
- Observable, containerized deployment.

## Components
1. Browser: user agent; receives only secure, HttpOnly session cookie.
2. Keycloak: identity provider, realm, user directory, credential lifecycle, social IdP broker, SSO sessions and OIDC endpoints.
3. FastAPI: OIDC relying party, protected API, application-session manager and audit writer.
4. PostgreSQL: Keycloak persistence plus separate `openauth` application database.
5. Prometheus: scrapes FastAPI `/metrics`.
6. Grafana: metrics visualization.
7. Nginx: public reverse proxy; TLS termination must be configured for production.

## Trust boundaries
- Browser ↔ public HTTPS gateway.
- FastAPI ↔ Keycloak OIDC endpoints over private network.
- Keycloak ↔ PostgreSQL.
- FastAPI ↔ application PostgreSQL.
- Keycloak ↔ Google/GitHub over provider OAuth.

## Authentication sequence
1. Browser requests `/login`.
2. FastAPI redirects to Keycloak authorization endpoint with OIDC state/nonce.
3. Keycloak authenticates local account or brokers Google/GitHub.
4. Keycloak redirects browser to the exact registered callback with authorization code.
5. Authlib exchanges code server-to-server and validates OIDC response.
6. FastAPI obtains user claims and creates a random opaque app session in PostgreSQL.
7. Browser receives HttpOnly, SameSite cookie; no bearer token is placed in browser storage.
8. Protected routes resolve the opaque session against PostgreSQL and enforce expiry/revocation.
9. Logout revokes the local app session and clears the cookie.

## Availability and scaling
- Run multiple stateless API replicas behind a load balancer; session state is shared in PostgreSQL.
- Run Keycloak in a supported production topology with shared external PostgreSQL and appropriate cache/cluster configuration.
- Use PostgreSQL backups, restore drills, connection pooling and monitoring.
- Do not use the included `start-dev` Keycloak mode in production.
