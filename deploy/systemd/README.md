# systemd deployment

Copy the project to `/opt/openauth`, create `/opt/openauth/.env` with production secrets, and install Docker Engine + Compose plugin.

```bash
sudo cp deploy/systemd/openauth-compose.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now openauth-compose
sudo systemctl status openauth-compose
```

Logs:
```bash
docker compose logs -f api
docker compose logs -f keycloak
journalctl -u openauth-compose -f
```

This unit manages the Compose stack at boot. It is not a substitute for production hardening, TLS, secret management, database backup or monitoring.
