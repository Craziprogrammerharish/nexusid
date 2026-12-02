# Deployment guide

## Local Docker Compose
1. `cp .env.example .env`
2. Generate strong secrets, update `.env`.
3. `docker compose up -d --build`
4. Check `docker compose ps` and `docker compose logs -f`.
5. Verify `http://localhost:8000/health/ready`, Keycloak at `http://localhost:8080`, Prometheus at `http://localhost:9090`, Grafana at `http://localhost:3000`.

## Linux + systemd
See `deploy/systemd/README.md`. Place repository at `/opt/openauth`; create production `.env`; install unit and enable it.

## Public HTTPS
Use a real domain and TLS certificate. Set Keycloak hostname and OIDC issuer/redirect URI to public HTTPS origins. Update Keycloak client redirect URI and Google/GitHub callback URLs. Set `COOKIE_SECURE=true`. Configure Nginx proxy headers and Keycloak proxy/hostname settings according to current Keycloak reverse-proxy documentation. Do not publish Keycloak admin endpoints to the internet.
