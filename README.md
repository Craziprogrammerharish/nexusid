# NexusID
### Enterprise Identity & Access Management Platform

**Designed and Developed by Harish B**  
*Generative AI Engineer | Forward Deployed Engineer (FDE)*

NexusID is a self-hosted identity and authentication platform built with Keycloak and FastAPI. It provides OpenID Connect (OIDC) Single Sign-On, role-based access control, PostgreSQL-backed session and audit storage, Kafka event streaming, and monitoring through Prometheus and Grafana.

---

## Features

- **Single Sign-On (SSO):** Centralized sign-up and sign-in using Keycloak and OpenID Connect.
- **Identity Management:** Password reset and account management through Keycloak.
- **Social Authentication:** Google and GitHub identity-provider integration.
- **Role-Based Access Control (RBAC):** Protected application routes and API access.
- **Session Management:** Server-side application sessions with PostgreSQL persistence.
- **Audit Logging:** Persistent authentication and application audit events.
- **Event Streaming:** Kafka integration with a PostgreSQL transactional outbox.
- **API Security:** JWT/JWKS-protected API example.
- **Observability:** Prometheus metrics and Grafana dashboards.
- **Health Monitoring:** Liveness and readiness endpoints.
- **Containerization:** Docker Compose-based service orchestration.

## Architecture

NexusID uses Keycloak as its identity provider and FastAPI as the relying-party application.

**Core technologies:**

| Component | Technology |
|---|---|
| Identity Provider | Keycloak |
| Backend | Python, FastAPI |
| Authentication | OpenID Connect (OIDC), OAuth 2.0 |
| Database | PostgreSQL |
| Event Streaming | Apache Kafka |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Reverse Proxy | Nginx |
| Containerization | Docker, Docker Compose |
| Deployment | Linux, systemd |

**Architecture boundary:** Keycloak owns user credentials, password hashing, password reset tokens, MFA, and upstream social-provider credentials. FastAPI acts as an OIDC client / relying party. Passwords and reset tokens are not stored by the FastAPI application.

## Quick Start

### Prerequisites

- Docker Desktop
- Docker Compose v2
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Craziprogrammerharish/nexusid.git
cd nexusid
```

### 2. Configure environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

Update `.env` with your own strong secrets and configuration values. Never commit `.env` to Git.

### 3. Start the services

```bash
docker compose up -d --build
```

### 4. Access the application

| Service | URL |
|---|---|
| NexusID Application | http://localhost:8000 |
| Keycloak Admin Console | http://localhost:8080/admin |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

Use the Keycloak administrator credentials configured in `.env`.

### 5. Test authentication

1. Open the NexusID application.
2. Select **Sign in**.
3. Complete authentication through Keycloak.
4. Verify the authenticated application session.

The local realm import creates:

- Realm: `openauth`
- OIDC client: `openauth-python`
- Redirect URI: `http://localhost:8000/auth/callback`

The local Keycloak client secret must match `OIDC_CLIENT_SECRET` in `.env`.

## Identity Provider Configuration

### Password Reset and Gmail SMTP

Configure email through:

**Keycloak Admin Console → openauth → Realm settings → Email**

Example Gmail SMTP settings:

| Setting | Value |
|---|---|
| Host | `smtp.gmail.com` |
| Port | `587` |
| Authentication | Enabled |
| SSL | Disabled |
| Encryption | STARTTLS |
| Username | Authorized Gmail address |
| Password | Google App Password |

Enable **Forgot password** under Realm settings → Login.

Use a Google App Password rather than your normal Gmail password. Never commit SMTP credentials to Git.

### Google Sign-In

1. Create a Web application OAuth client in Google Cloud Console.
2. Configure the authorized redirect URI:

```text
http://localhost:8080/realms/openauth/broker/google/endpoint
```

3. Open Keycloak → `openauth` → Identity providers → Google.
4. Configure the Google Client ID and Client Secret.

Google Cloud Console: https://console.cloud.google.com/

### GitHub Sign-In

1. Open GitHub → Settings → Developer settings → OAuth Apps.
2. Create a new OAuth application.
3. Configure the callback URL:

```text
http://localhost:8080/realms/openauth/broker/github/endpoint
```

4. Open Keycloak → `openauth` → Identity providers → GitHub.
5. Configure the GitHub Client ID and Client Secret.

GitHub OAuth settings: https://github.com/settings/developers

For production, replace local callback URLs with the corresponding HTTPS URLs.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application landing page |
| GET | `/login` | Initiate OIDC authentication |
| GET | `/auth/callback` | OIDC callback |
| POST | `/logout` | Log out of the application session |
| GET | `/me` | Retrieve authenticated identity |
| GET | `/api/protected` | Protected API example |
| GET | `/health/live` | Liveness check |
| GET | `/health/ready` | Readiness and database check |
| GET | `/metrics` | Prometheus metrics |

## Testing

Run the backend test suite:

```bash
docker compose exec api pytest -q
```

## Production Deployment

The included Docker Compose configuration is intended for local development. Before exposing NexusID publicly:

- Configure Keycloak for production mode.
- Set public HTTPS hostnames and trusted proxy settings.
- Enable secure cookies using `COOKIE_SECURE=true`.
- Replace all development credentials and secrets.
- Use hardened PostgreSQL with restricted network access and backups.
- Configure SMTP and verify password reset delivery.
- Configure Google and GitHub OAuth callbacks using HTTPS.
- Restrict administrative access and enable MFA.
- Configure rate limiting and bot protection.
- Verify audit-event delivery and Kafka monitoring.
- Configure log retention, alerting, backup and recovery procedures.

See the [`docs/`](docs/) directory for deployment and architecture documentation.

## Project Structure

```text
nexusid/
├── backend/
│   ├── app/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── deploy/
│   └── systemd/
├── docs/
├── infra/
│   ├── grafana/
│   ├── keycloak/
│   ├── nginx/
│   ├── postgres/
│   └── prometheus/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Documentation

- [System Design](docs/SYSTEM_DESIGN.md)
- [High-Level Design](docs/HLD.md)
- [Low-Level Design](docs/LLD.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Threat Model](docs/THREAT_MODEL.md)
- [Workflows](docs/WORKFLOWS.md)
- [Metrics](docs/METRICS.md)
- [Database Schema](docs/SQL_SCHEMA.sql)

## Author

**Harish B**  
Generative AI Engineer | Forward Deployed Engineer (FDE)

- GitHub: [@Craziprogrammerharish](https://github.com/Craziprogrammerharish)
- LinkedIn: [Harish Balachandran](https://www.linkedin.com/in/harish-joy/)

## License

This project is licensed under the MIT License. See the upstream component licenses and notices separately.