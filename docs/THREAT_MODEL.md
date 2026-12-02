# Threat Model

Assets: user credentials (Keycloak only), identity tokens, OIDC client secret, app session cookies, email reset links, database records, admin console.

Threats and mitigations:
- Credential stuffing/brute force: Keycloak brute-force protection, rate limiting, MFA, breached-password policy.
- Session theft: HTTPS, Secure/HttpOnly/SameSite cookies, short expiry, revocation, XSS prevention.
- CSRF: SameSite cookies plus CSRF tokens/origin checks for state-changing endpoints; do not expose cookie-authenticated write endpoints without CSRF protection.
- OAuth redirect abuse: exact redirect URI allowlists; no wildcard production redirects.
- Secret leakage: environment/secret manager; redact logs; rotate compromised secrets.
- Account takeover via email: verified email, protected Gmail SMTP App Password, short-lived single-use reset actions.
- Privilege escalation: least-privilege realm roles, admin MFA, server-side authorization.
- Database compromise: private network, least-privilege DB roles, encryption at rest/backups, patching.
- Supply-chain risk: pinned dependencies, image scanning, patch cadence and SBOM.

This is an engineering starter, not a security certification. Perform a professional security review before production use.
