# import json
# import logging
# from datetime import datetime, timezone
# from fastapi import FastAPI, Request, Depends, HTTPException, status
# from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
# from starlette.middleware.sessions import SessionMiddleware
# from sqlalchemy.orm import Session
# from sqlalchemy import text
# from prometheus_fastapi_instrumentator import Instrumentator
# from app.config import settings
# from app.database import Base, engine, get_db
# from app.models import AuditEvent
# from app.oidc import oauth
# from app.security import create_session, get_active_session, revoke_session

# logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
# logger = logging.getLogger("openauth")

# app = FastAPI(title=settings.app_name, version="1.0.0")
# # This signed, short-lived middleware cookie is used only for OIDC state/nonce during redirect.
# # The durable login session is a separate opaque ID stored server-side in PostgreSQL.
# app.add_middleware(
#     SessionMiddleware,
#     secret_key=settings.session_secret,
#     same_site="lax",
#     https_only=settings.cookie_secure,
#     session_cookie="openauth_oidc_state",
#     max_age=600,
# )
# Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

# # @app.on_event("startup")
# # def startup():
# #     Base.metadata.create_all(bind=engine)
# #     logger.info("OpenAuth API started")

# @app.on_event("startup")
# def startup():
#     Base.metadata.create_all(bind=engine)

#     with engine.begin() as conn:
#         conn.execute(text("""
#             ALTER TABLE app_sessions
#             ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMPTZ
#         """))

#         conn.execute(text("""
#             UPDATE app_sessions
#             SET last_activity_at = created_at
#             WHERE last_activity_at IS NULL
#         """))

#         conn.execute(text("""
#             ALTER TABLE app_sessions
#             ALTER COLUMN last_activity_at SET NOT NULL
#         """))

#     logger.info("OpenAuth API started")

# @app.get("/", response_class=HTMLResponse)
# def home():
#     return HTMLResponse("""
#     <!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
#     <title>OpenAuth</title><style>
#     body{font:16px system-ui;background:#101827;color:#eef2ff;display:grid;place-items:center;min-height:90vh}
#     main{max-width:560px;padding:40px;border:1px solid #34445d;border-radius:18px;background:#172338}
#     a,button{display:inline-block;padding:12px 18px;margin:8px 8px 0 0;border-radius:9px;background:#2878d0;color:white;text-decoration:none;border:0}
#     p{color:#bdc9dc;line-height:1.6}</style></head><body><main>
#     <h1>OpenAuth SSO</h1><p>Central sign-in powered by OpenID Connect. Create an account, sign in, or recover your password on the identity provider.</p>
#     <a href="/login">Sign in / Sign up</a><a href="/me">My identity</a>
#     </main></body></html>
#     """)

# @app.get("/login")
# async def login(request: Request):
#     request.session.clear()
#     return await oauth.keycloak.authorize_redirect(request, settings.oidc_redirect_uri)

# @app.get("/auth/callback")
# async def auth_callback(request: Request, db: Session = Depends(get_db)):
#     try:
#         token = await oauth.keycloak.authorize_access_token(request)
#         claims = token.get("userinfo")
#         if not claims:
#             claims = await oauth.keycloak.userinfo(token=token)
#         if not claims or not claims.get("sub"):
#             raise HTTPException(status_code=401, detail="OIDC provider did not return a valid user identity")
#         session = create_session(db, dict(claims))
#         request.session.clear()
#         response = RedirectResponse(url="/me", status_code=303)
#         response.set_cookie(
#             key="openauth_session",
#             value=session.session_id,
#             httponly=True,
#             secure=settings.cookie_secure,
#             samesite="lax",
#             max_age=settings.session_ttl_seconds,
#             path="/",
#         )
#         return response
#     except HTTPException:
#         raise
#     except Exception as exc:
#         logger.exception("OIDC callback failed")
#         db.add(AuditEvent(event_type="login", subject=None, outcome="failure", detail=type(exc).__name__))
#         db.commit()
#         return JSONResponse({"error": "authentication_failed", "message": "Sign-in could not be completed. Please retry."}, status_code=401)

# @app.get("/me")
# def me(request: Request, db: Session = Depends(get_db)):
#     session = get_active_session(db, request.cookies.get("openauth_session"))
#     if not session:
#         return JSONResponse({"authenticated": False, "login_url": "/login"}, status_code=401)
#     return {
#         "authenticated": True,
#         "user": {
#             "id": session.subject,
#             "name": session.display_name,
#             "email": session.email,
#             "roles": json.loads(session.roles_json),
#         },
#         "session": {
#     "id": session.session_id,
#     "created_at": session.created_at.isoformat(),
#     "last_activity_at": session.last_activity_at.isoformat(),
#     "expires_at": session.expires_at.isoformat(),
# },
#         # "session": {
#         #     "id": session.session_id,
#         #     "created_at": session.created_at.isoformat(),
#         #     "expires_at": session.expires_at.isoformat(),
#         # },
#     }

# @app.get("/api/protected")
# def protected(request: Request, db: Session = Depends(get_db)):
#     session = get_active_session(db, request.cookies.get("openauth_session"))
#     if not session:
#         raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
#     return {"message": "Access granted", "subject": session.subject}

# @app.post("/logout")
# def logout(request: Request, db: Session = Depends(get_db)):
#     sid = request.cookies.get("openauth_session")
#     revoke_session(db, sid)
#     response = RedirectResponse(url="/", status_code=303)
#     response.delete_cookie("openauth_session", path="/")
#     response.delete_cookie("openauth_oidc_state", path="/")
#     return response

# @app.get("/health/live")
# def live():
#     return {"status": "alive"}

# @app.get("/health/ready")
# def ready(db: Session = Depends(get_db)):
#     try:
#         db.execute(text("SELECT 1"))
#         return {"status": "ready", "database": "reachable"}
#     except Exception:
#         logger.exception("Readiness check failed")
#         raise HTTPException(status_code=503, detail="Database unavailable")

# @app.get("/api/admin/audit")
# def audit_events(request: Request, db: Session = Depends(get_db)):
#     session = get_active_session(db, request.cookies.get("openauth_session"))
#     if not session:
#         raise HTTPException(status_code=401, detail="Authentication required")
#     roles = json.loads(session.roles_json)
#     if "admin" not in roles:
#         raise HTTPException(status_code=403, detail="Administrator role required")
#     rows = db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(100).all()
#     return [{"type": r.event_type, "subject": r.subject, "outcome": r.outcome, "created_at": r.created_at.isoformat()} for r in rows]

##################################################################








import json
import logging
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from fastapi import (
    FastAPI, Request, Depends, HTTPException, status
)
from fastapi.responses import (
    HTMLResponse, RedirectResponse, JSONResponse
)
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text, func, distinct
from app.security import record_audit_event
from prometheus_fastapi_instrumentator import Instrumentator
from app.kafka_worker import start_outbox_worker, stop_outbox_worker

from app.config import settings
from app.database import Base, engine, get_db
from app.models import AuditEvent, AppSession
from app.oidc import oauth
from app.security import (
    create_session,
    get_active_session,
    revoke_session,
    IDLE_TIMEOUT_SECONDS,
)


# ---------------------------------------------------------
# APPLICATION CONFIGURATION
# ---------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO)
)

logger = logging.getLogger("openauth")

app = FastAPI(
    title=settings.app_name,
    version="1.1.0",
    description="OpenAuth Enterprise Single Sign-On Platform",
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    same_site="lax",
    https_only=settings.cookie_secure,
    session_cookie="openauth_oidc_state",
    max_age=600,
)

Instrumentator().instrument(app).expose(
    app,
    endpoint="/metrics",
    include_in_schema=False,
)


# ---------------------------------------------------------
# DATABASE INITIALIZATION
# ---------------------------------------------------------

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE app_sessions
            ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMPTZ
        """))

        conn.execute(text("""
            UPDATE app_sessions
            SET last_activity_at = created_at
            WHERE last_activity_at IS NULL
        """))

        conn.execute(text("""
            ALTER TABLE app_sessions
            ALTER COLUMN last_activity_at SET NOT NULL
        """))

    logger.info("OpenAuth API started successfully")


# ---------------------------------------------------------
# SESSION AND AUTHORIZATION HELPERS
# ---------------------------------------------------------

def get_readonly_session(
    request: Request,
    db: Session,
):
    """
    Validate a session without refreshing its activity.

    This is important because dashboard background polling
    must not keep an inactive user logged in.
    """

    session_id = request.cookies.get("openauth_session")

    if not session_id:
        return None

    session = db.get(AppSession, session_id)

    if not session:
        return None

    now = datetime.now(timezone.utc)

    if session.revoked_at is not None:
        return None

    if session.expires_at <= now:
        return None

    if session.last_activity_at <= now - timedelta(
        seconds=IDLE_TIMEOUT_SECONDS
    ):
        return None

    return session


def require_user(request: Request, db: Session):
    session = get_readonly_session(request, db)

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    return session


def require_admin(request: Request, db: Session):
    session = require_user(request, db)

    roles = json.loads(session.roles_json or "[]")

    if "admin" not in roles:
        raise HTTPException(
            status_code=403,
            detail="Administrator role required",
        )

    return session


def serialize_session(session: AppSession):
    return {
        "id": session.session_id[:12] + "...",
        "name": session.display_name,
        "email": session.email,
        "subject": session.subject,
        "roles": json.loads(session.roles_json or "[]"),
        "created_at": session.created_at.isoformat(),
        "last_activity_at": session.last_activity_at.isoformat(),
        "expires_at": session.expires_at.isoformat(),
    }


# ---------------------------------------------------------
# DASHBOARD HTML
# ---------------------------------------------------------

SHARED_STYLE = """
<style>
:root {
    --bg: #0b1120;
    --panel: #141f33;
    --panel2: #1a2942;
    --border: #293a54;
    --text: #edf3ff;
    --muted: #92a4bf;
    --blue: #4c8dff;
    --green: #25c58a;
    --red: #f16b75;
    --amber: #f5b94c;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: Inter, system-ui, Arial, sans-serif;
}

nav {
    height: 68px;
    padding: 0 5%;
    background: #111c30;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.brand {
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -0.5px;
}

.brand span { color: var(--blue); }

.nav-right {
    display: flex;
    align-items: center;
    gap: 15px;
}

.container {
    max-width: 1450px;
    margin: auto;
    padding: 30px 5%;
}

h1 { font-size: 28px; margin: 0 0 8px; }
h2 { font-size: 18px; margin: 0 0 18px; }

.subtitle { color: var(--muted); margin-bottom: 28px; }

.grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 17px;
    margin: 22px 0;
}

.card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 13px;
    padding: 21px;
    min-width: 0;
}

.metric-label {
    font-size: 13px;
    color: var(--muted);
}

.metric-value {
    font-size: 30px;
    font-weight: 800;
    margin-top: 12px;
}

.metric-note {
    color: var(--muted);
    font-size: 12px;
    margin-top: 6px;
}

.blue { color: var(--blue); }
.green { color: var(--green); }
.red { color: var(--red); }
.amber { color: var(--amber); }

.two-columns {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: 17px;
    margin: 18px 0;
}

.chart-container {
    height: 280px;
    position: relative;
}

.table-wrap { overflow-x: auto; }

table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
    white-space: nowrap;
}

th {
    color: var(--muted);
    text-align: left;
    padding: 13px 12px;
    border-bottom: 1px solid var(--border);
    font-weight: 600;
}

td {
    padding: 14px 12px;
    border-bottom: 1px solid #24344b;
}

tr:last-child td { border-bottom: 0; }

.pill {
    display: inline-block;
    border-radius: 20px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 700;
}

.pill-green {
    background: #123b34;
    color: #5be0ad;
}

.pill-red {
    background: #48252e;
    color: #ff929b;
}

.pill-blue {
    background: #1d3457;
    color: #8bb9ff;
}

.pill-amber {
    background: #46391f;
    color: #f9cf78;
}

button, a.btn {
    cursor: pointer;
    border: 0;
    border-radius: 8px;
    padding: 10px 15px;
    color: white;
    background: var(--blue);
    font-weight: 650;
    text-decoration: none;
    font-size: 13px;
}

button:hover, a.btn:hover { opacity: .85; }

.logout { background: #a83b4c; }

.toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 15px;
    flex-wrap: wrap;
}

input, select {
    background: #0c1729;
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 7px;
    padding: 10px;
}

.status-dot {
    width: 8px;
    height: 8px;
    display: inline-block;
    border-radius: 50%;
    background: var(--green);
    margin-right: 6px;
}

.profile-row {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 20px;
}

.avatar {
    width: 54px;
    height: 54px;
    border-radius: 14px;
    background: #254779;
    display: grid;
    place-items: center;
    font-size: 21px;
    font-weight: 800;
}

.info-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
}

.info-item {
    background: var(--panel2);
    padding: 16px;
    border-radius: 9px;
    overflow-wrap: anywhere;
}

.info-item small {
    color: var(--muted);
    display: block;
    margin-bottom: 8px;
}

footer {
    color: var(--muted);
    font-size: 12px;
    padding: 25px 0;
}

@media(max-width: 900px) {
    .grid { grid-template-columns: repeat(2, 1fr); }
    .two-columns { grid-template-columns: 1fr; }
}

@media(max-width: 550px) {
    .grid { grid-template-columns: 1fr 1fr; gap: 9px; }
    .metric-value { font-size: 23px; }
    .card { padding: 14px; }
    .container { padding: 22px 4%; }
    h1 { font-size: 23px; }
    .info-grid { grid-template-columns: 1fr; }
}
</style>
"""


ACTIVITY_SCRIPT = """
<script>
let lastActivitySent = 0;

async function recordActivity() {
    const now = Date.now();

    if (now - lastActivitySent < 30000) return;

    lastActivitySent = now;

    try {
        const response = await fetch('/api/activity', {
            method: 'POST',
            credentials: 'same-origin'
        });

        if (response.status === 401) {
            window.location.href = '/login';
        }
    } catch (error) {
        console.error('Activity update failed', error);
    }
}

['pointerdown', 'keydown', 'scroll', 'touchstart'].forEach(event => {
    document.addEventListener(event, recordActivity, {
        passive: true
    });
});

async function logoutUser() {
    await fetch('/logout', {
        method: 'POST',
        credentials: 'same-origin'
    });

    window.location.href = '/';
}

function escapeHTML(value) {
    return String(value ?? '').replace(/[&<>"']/g, char => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[char]);
}
</script>
"""


USER_DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OpenAuth | My Dashboard</title>
""" + SHARED_STYLE + """
</head>
<body>

<nav>
    <div class="brand">Open<span>Auth</span></div>
    <div class="nav-right">
        <span class="pill pill-green">
            <span class="status-dot"></span>Session
        </span>
        <button class="logout" onclick="logoutUser()">Logout</button>
    </div>
</nav>

<div class="container">

    <h1>My Security Dashboard</h1>
    <p class="subtitle">
        Your identity, authentication and active session information.
    </p>

    <div class="card">
        <div class="profile-row">
            <div class="avatar" id="avatar">U</div>
            <div>
                <h2 id="username">Loading...</h2>
                <div class="metric-label" id="email"></div>
            </div>
        </div>

        <div class="metric-label">Assigned roles</div>
        <div id="roles" style="margin-top:10px"></div>
    </div>

    <div class="grid">
        <div class="card">
            <div class="metric-label">Session status</div>
            <div class="metric-value green" id="session-status">Active</div>
            <div class="metric-note">Server-validated session</div>
        </div>

        <div class="card">
            <div class="metric-label">Idle timeout</div>
            <div class="metric-value blue">2 min</div>
            <div class="metric-note">Based on last activity</div>
        </div>

        <div class="card">
            <div class="metric-label">Session created</div>
            <div class="metric-value" style="font-size:16px" id="created">--</div>
            <div class="metric-note">Login timestamp</div>
        </div>

        <div class="card">
            <div class="metric-label">Session expiry</div>
            <div class="metric-value" style="font-size:16px" id="expires">--</div>
            <div class="metric-note">Absolute expiry</div>
        </div>
    </div>

    <div class="card">
        <h2>Session Information</h2>
        <div class="info-grid">
            <div class="info-item">
                <small>Last activity</small>
                <strong id="last-activity">--</strong>
            </div>
            <div class="info-item">
                <small>Session identifier</small>
                <strong id="session-id">--</strong>
            </div>
            <div class="info-item">
                <small>Identity provider</small>
                <strong>Keycloak / OpenID Connect</strong>
            </div>
            <div class="info-item">
                <small>Storage</small>
                <strong>PostgreSQL server-side session</strong>
            </div>
        </div>
    </div>

    <footer>
        OpenAuth · Secure identity and session management
        <span id="updated"></span>
    </footer>

</div>

""" + ACTIVITY_SCRIPT + """
<script>
function formatDate(value) {
    return new Date(value).toLocaleString();
}

async function loadDashboard() {
    try {
        const response = await fetch('/api/dashboard/me', {
            credentials: 'same-origin',
            cache: 'no-store'
        });

        if (response.status === 401) {
            window.location.href = '/login';
            return;
        }

        const data = await response.json();
        const user = data.user;
        const session = data.session;

        document.getElementById('username').textContent =
            user.name || 'OpenAuth User';

        document.getElementById('email').textContent =
            user.email || '';

        document.getElementById('avatar').textContent =
            (user.name || 'U').charAt(0).toUpperCase();

        document.getElementById('roles').innerHTML =
            user.roles.map(role =>
                `<span class="pill pill-blue">${escapeHTML(role)}</span>`
            ).join(' ');

        document.getElementById('created').textContent =
            formatDate(session.created_at);

        document.getElementById('expires').textContent =
            formatDate(session.expires_at);

        document.getElementById('last-activity').textContent =
            formatDate(session.last_activity_at);

        document.getElementById('session-id').textContent =
            session.id;

        document.getElementById('updated').textContent =
            ' · Updated ' + new Date().toLocaleTimeString();

    } catch (error) {
        console.error(error);
    }
}

loadDashboard();
setInterval(loadDashboard, 5000);
</script>

</body>
</html>
"""


ADMIN_DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OpenAuth | Admin Console</title>
""" + SHARED_STYLE + """
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>

<nav>
    <div class="brand">Open<span>Auth</span> <span style="color:#92a4bf;font-size:12px">ADMIN</span></div>
    <div class="nav-right">
        <span class="pill pill-green">
            <span class="status-dot"></span>Live monitoring
        </span>
        <button class="logout" onclick="logoutUser()">Logout</button>
    </div>
</nav>

<div class="container">

    <h1>Administration Console</h1>
    <p class="subtitle">
        Identity analytics, session monitoring and security events.
        <span class="pill pill-green">Auto refresh: 5 seconds</span>
    </p>

    <div class="grid">
        <div class="card">
            <div class="metric-label">Active sessions</div>
            <div class="metric-value blue" id="active">--</div>
            <div class="metric-note">Currently valid sessions</div>
        </div>

        <div class="card">
            <div class="metric-label">Known users</div>
            <div class="metric-value" id="users">--</div>
            <div class="metric-note">Users who signed into OpenAuth</div>
        </div>

        <div class="card">
            <div class="metric-label">Successful logins (24h)</div>
            <div class="metric-value green" id="success">--</div>
            <div class="metric-note">Successful authentication events</div>
        </div>

        <div class="card">
            <div class="metric-label">Failed logins (24h)</div>
            <div class="metric-value red" id="failures">--</div>
            <div class="metric-note">Failed authentication events</div>
        </div>
    </div>

    <div class="two-columns">
        <div class="card">
            <h2>Authentication Activity</h2>
            <div class="chart-container">
                <canvas id="activityChart"></canvas>
            </div>
        </div>

        <div class="card">
            <h2>Authentication Outcomes (24h)</h2>
            <div class="chart-container">
                <canvas id="outcomeChart"></canvas>
            </div>
        </div>
    </div>

    <div class="card" style="margin-bottom:18px">
        <div class="toolbar">
            <h2>Active Sessions</h2>
            <span class="pill pill-green">Live database data</span>
        </div>
        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>User</th>
                        <th>Email</th>
                        <th>Roles</th>
                        <th>Login</th>
                        <th>Last Activity</th>
                        <th>Expiry</th>
                    </tr>
                </thead>
                <tbody id="sessions">
                    <tr><td colspan="6">Loading sessions...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <div class="card" style="margin-bottom:18px">
        <div class="toolbar">
            <h2>Known Users</h2>
            <input id="userSearch" placeholder="Search users..." oninput="renderUsers()">
        </div>
        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Roles</th>
                        <th>Last Login</th>
                        <th>Total Sessions</th>
                    </tr>
                </thead>
                <tbody id="userRows">
                    <tr><td colspan="5">Loading users...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <div class="card">
        <div class="toolbar">
            <h2>Security Audit Events</h2>
            <select id="eventFilter" onchange="renderEvents()">
                <option value="all">All events</option>
                <option value="login">Login</option>
                <option value="logout">Logout</option>
            </select>
        </div>
        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Event</th>
                        <th>Subject</th>
                        <th>Outcome</th>
                        <th>Time</th>
                    </tr>
                </thead>
                <tbody id="eventRows">
                    <tr><td colspan="4">Loading events...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <footer>
        OpenAuth Administration · PostgreSQL-backed analytics
        <span id="updated"></span>
    </footer>

</div>

""" + ACTIVITY_SCRIPT + """
<script>
let activityChart = null;
let outcomeChart = null;
let currentUsers = [];
let currentEvents = [];

function dateText(value) {
    return value ? new Date(value).toLocaleString() : '--';
}

function showError(message) {
    console.error(message);
}

async function api(url) {
    const response = await fetch(url, {
        credentials: 'same-origin',
        cache: 'no-store'
    });

    if (response.status === 401) {
        window.location.href = '/login';
        throw new Error('Authentication expired');
    }

    if (response.status === 403) {
        document.body.innerHTML =
            '<div class="container"><h1>Administrator access required</h1>' +
            '<p>Your Keycloak account needs the admin role.</p>' +
            '<a class="btn" href="/">Return home</a></div>';
        throw new Error('Administrator access required');
    }

    if (!response.ok) {
        throw new Error('Dashboard API returned ' + response.status);
    }

    return response.json();
}

function renderCharts(data) {
    if (typeof Chart === 'undefined') {
        return;
    }

    const labels = data.hourly_activity.map(item => item.hour);

    const success = data.hourly_activity.map(item => item.success);
    const failures = data.hourly_activity.map(item => item.failures);

    const activityConfig = {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'Successful logins',
                    data: success,
                    borderColor: '#25c58a',
                    backgroundColor: 'rgba(37,197,138,.12)',
                    fill: true,
                    tension: .35
                },
                {
                    label: 'Failed logins',
                    data: failures,
                    borderColor: '#f16b75',
                    backgroundColor: 'rgba(241,107,117,.10)',
                    fill: true,
                    tension: .35
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#c5d2e5' } }
            },
            scales: {
                x: {
                    ticks: { color: '#92a4bf' },
                    grid: { color: '#293a54' }
                },
                y: {
                    beginAtZero: true,
                    ticks: { color: '#92a4bf', precision: 0 },
                    grid: { color: '#293a54' }
                }
            }
        }
    };

    if (!activityChart) {
        activityChart = new Chart(
            document.getElementById('activityChart'),
            activityConfig
        );
    } else {
        activityChart.data = activityConfig.data;
        activityChart.update();
    }

    const outcomeConfig = {
        type: 'doughnut',
        data: {
            labels: ['Successful', 'Failed'],
            datasets: [{
                data: [
                    data.successful_logins,
                    data.failed_logins
                ],
                backgroundColor: ['#25c58a', '#f16b75'],
                borderColor: '#141f33',
                borderWidth: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#c5d2e5' } }
            }
        }
    };

    if (!outcomeChart) {
        outcomeChart = new Chart(
            document.getElementById('outcomeChart'),
            outcomeConfig
        );
    } else {
        outcomeChart.data = outcomeConfig.data;
        outcomeChart.update();
    }
}

function renderSessions(sessions) {
    const body = document.getElementById('sessions');

    if (!sessions.length) {
        body.innerHTML =
            '<tr><td colspan="6">No active sessions found.</td></tr>';
        return;
    }

    body.innerHTML = sessions.map(s => `
        <tr>
            <td>${escapeHTML(s.name || 'Unknown')}</td>
            <td>${escapeHTML(s.email || '--')}</td>
            <td>${escapeHTML((s.roles || []).join(', '))}</td>
            <td>${escapeHTML(dateText(s.created_at))}</td>
            <td>${escapeHTML(dateText(s.last_activity_at))}</td>
            <td>${escapeHTML(dateText(s.expires_at))}</td>
        </tr>
    `).join('');
}

function renderUsers() {
    const search = document.getElementById('userSearch')
        .value.toLowerCase();

    const filtered = currentUsers.filter(u =>
        (u.name || '').toLowerCase().includes(search) ||
        (u.email || '').toLowerCase().includes(search)
    );

    document.getElementById('userRows').innerHTML =
        filtered.length ? filtered.map(u => `
            <tr>
                <td>${escapeHTML(u.name || 'Unknown')}</td>
                <td>${escapeHTML(u.email || '--')}</td>
                <td>${escapeHTML((u.roles || []).join(', '))}</td>
                <td>${escapeHTML(dateText(u.last_login))}</td>
                <td>${escapeHTML(u.total_sessions)}</td>
            </tr>
        `).join('') :
        '<tr><td colspan="5">No matching users.</td></tr>';
}

function renderEvents() {
    const filter = document.getElementById('eventFilter').value;

    const filtered = currentEvents.filter(e =>
        filter === 'all' || e.type === filter
    );

    document.getElementById('eventRows').innerHTML =
        filtered.length ? filtered.map(e => `
            <tr>
                <td>${escapeHTML(e.type)}</td>
                <td>${escapeHTML(e.subject || 'Unknown')}</td>
                <td>
                    <span class="pill ${
                        e.outcome === 'success'
                            ? 'pill-green' : 'pill-red'
                    }">${escapeHTML(e.outcome)}</span>
                </td>
                <td>${escapeHTML(dateText(e.created_at))}</td>
            </tr>
        `).join('') :
        '<tr><td colspan="4">No matching events.</td></tr>';
}

async function loadDashboard() {
    try {
        const [overview, sessions, users, events] = await Promise.all([
            api('/api/admin/overview'),
            api('/api/admin/sessions'),
            api('/api/admin/users'),
            api('/api/admin/audit')
        ]);

        document.getElementById('active').textContent =
            overview.active_sessions;

        document.getElementById('users').textContent =
            overview.total_users;

        document.getElementById('success').textContent =
            overview.successful_logins;

        document.getElementById('failures').textContent =
            overview.failed_logins;

        renderCharts(overview);
        renderSessions(sessions.items);

        currentUsers = users.items;
        currentEvents = events.items;

        renderUsers();
        renderEvents();

        document.getElementById('updated').textContent =
            ' · Updated ' + new Date().toLocaleTimeString();

    } catch (error) {
        showError(error);
    }
}

loadDashboard();
setInterval(loadDashboard, 5000);
</script>

</body>
</html>
"""


# ---------------------------------------------------------
# HOME PAGE
# ---------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse("""
    <!doctype html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>OpenAuth SSO</title>
        """ + SHARED_STYLE + """
    </head>
    <body>
        <div class="container" style="max-width:750px;padding-top:12vh">
            <div class="card">
                <div class="brand">Open<span>Auth</span></div>
                <h1 style="margin-top:28px">Identity. Security. Access.</h1>
                <p class="subtitle">
                    Centralized authentication and session management
                    powered by OpenID Connect.
                </p>
                <a class="btn" href="/login">Sign in / Sign up</a>
                <a class="btn" href="/dashboard">My dashboard</a>
            </div>
        </div>
    </body>
    </html>
    """)


# ---------------------------------------------------------
# OIDC LOGIN
# ---------------------------------------------------------

@app.get("/login")
async def login(request: Request):
    request.session.clear()

    return await oauth.keycloak.authorize_redirect(
        request,
        settings.oidc_redirect_uri,
    )


# ---------------------------------------------------------
# OIDC CALLBACK
# ---------------------------------------------------------

@app.get("/auth/callback")
async def auth_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    try:
        token = await oauth.keycloak.authorize_access_token(request)

        claims = token.get("userinfo")

        if not claims:
            claims = await oauth.keycloak.userinfo(token=token)

        if not claims or not claims.get("sub"):
            raise HTTPException(
                status_code=401,
                detail="OIDC provider did not return a valid user identity",
            )

        session = create_session(db, dict(claims))

        request.session.clear()

        response = RedirectResponse(
            url="/dashboard",
            status_code=303,
        )

        response.set_cookie(
            key="openauth_session",
            value=session.session_id,
            httponly=True,
            secure=settings.cookie_secure,
            samesite="lax",
            max_age=settings.session_ttl_seconds,
            path="/",
        )

        return response

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("OIDC callback failed")

        

        db.add(
            AuditEvent(
                event_type="login",
                subject=None,
                outcome="failure",
                detail=type(exc).__name__,
            )
        )

        db.commit()

        return JSONResponse(
            {
                "error": "authentication_failed",
                "message": "Sign-in could not be completed. Please retry.",
            },
            status_code=401,
        )


# ---------------------------------------------------------
# USER DASHBOARD PAGE
# ---------------------------------------------------------

@app.get("/dashboard", response_class=HTMLResponse)
def user_dashboard(
    request: Request,
    db: Session = Depends(get_db),
):
    session = get_active_session(
        db,
        request.cookies.get("openauth_session"),
    )

    if not session:
        return RedirectResponse("/login", status_code=303)

    return HTMLResponse(
        USER_DASHBOARD_HTML,
        headers={"Cache-Control": "no-store"},
    )


# ---------------------------------------------------------
# ADMIN DASHBOARD PAGE
# ---------------------------------------------------------

@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
):
    session = get_active_session(
        db,
        request.cookies.get("openauth_session"),
    )

    if not session:
        return RedirectResponse("/login", status_code=303)

    roles = json.loads(session.roles_json or "[]")

    if "admin" not in roles:
        raise HTTPException(
            status_code=403,
            detail="Administrator role required",
        )

    return HTMLResponse(
        ADMIN_DASHBOARD_HTML,
        headers={"Cache-Control": "no-store"},
    )


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE app_sessions
            ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMPTZ
        """))

        conn.execute(text("""
            UPDATE app_sessions
            SET last_activity_at = created_at
            WHERE last_activity_at IS NULL
        """))

        conn.execute(text("""
            ALTER TABLE app_sessions
            ALTER COLUMN last_activity_at SET NOT NULL
        """))

    start_outbox_worker()

    logger.info("OpenAuth API started successfully")


@app.on_event("shutdown")
def shutdown():
    stop_outbox_worker()
    logger.info("OpenAuth API shutdown completed")

# ---------------------------------------------------------
# USER IDENTITY API
# ---------------------------------------------------------

@app.get("/me")
def me(
    request: Request,
    db: Session = Depends(get_db),
):
    session = get_active_session(
        db,
        request.cookies.get("openauth_session"),
    )

    if not session:
        return JSONResponse(
            {"authenticated": False, "login_url": "/login"},
            status_code=401,
        )

    return {
        "authenticated": True,
        "user": {
            "id": session.subject,
            "name": session.display_name,
            "email": session.email,
            "roles": json.loads(session.roles_json or "[]"),
        },
        "session": {
            "id": session.session_id,
            "created_at": session.created_at.isoformat(),
            "last_activity_at": session.last_activity_at.isoformat(),
            "expires_at": session.expires_at.isoformat(),
        },
    }


@app.get("/api/dashboard/me")
def dashboard_me(
    request: Request,
    db: Session = Depends(get_db),
):
    session = require_user(request, db)

    return {
        "user": {
            "id": session.subject,
            "name": session.display_name,
            "email": session.email,
            "roles": json.loads(session.roles_json or "[]"),
        },
        "session": {
            "id": session.session_id[:12] + "...",
            "created_at": session.created_at.isoformat(),
            "last_activity_at": session.last_activity_at.isoformat(),
            "expires_at": session.expires_at.isoformat(),
        },
    }


# ---------------------------------------------------------
# REAL USER ACTIVITY ENDPOINT
# ---------------------------------------------------------

@app.post("/api/activity")
def record_activity(
    request: Request,
    db: Session = Depends(get_db),
):
    session = get_active_session(
        db,
        request.cookies.get("openauth_session"),
    )

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Session expired",
        )

    return {
        "status": "active",
        "last_activity_at": session.last_activity_at.isoformat(),
    }


# ---------------------------------------------------------
# PROTECTED API
# ---------------------------------------------------------

@app.get("/api/protected")
def protected(
    request: Request,
    db: Session = Depends(get_db),
):
    session = get_active_session(
        db,
        request.cookies.get("openauth_session"),
    )

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    return {
        "message": "Access granted",
        "subject": session.subject,
    }


# ---------------------------------------------------------
# LOGOUT
# ---------------------------------------------------------

@app.post("/logout")
def logout(
    request: Request,
    db: Session = Depends(get_db),
):
    sid = request.cookies.get("openauth_session")

    revoke_session(db, sid)

    response = RedirectResponse(
        url="/",
        status_code=303,
    )

    response.delete_cookie(
        "openauth_session",
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )

    response.delete_cookie(
        "openauth_oidc_state",
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )

    return response


# ---------------------------------------------------------
# ADMIN OVERVIEW ANALYTICS API
# ---------------------------------------------------------

@app.get("/api/admin/overview")
def admin_overview(
    request: Request,
    db: Session = Depends(get_db),
):
    require_admin(request, db)

    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=24)
    idle_cutoff = now - timedelta(seconds=IDLE_TIMEOUT_SECONDS)

    active_sessions = db.query(AppSession).filter(
        AppSession.revoked_at.is_(None),
        AppSession.expires_at > now,
        AppSession.last_activity_at > idle_cutoff,
    ).count()

    total_users = db.query(
        func.count(distinct(AppSession.subject))
    ).scalar() or 0

    recent_events = db.query(AuditEvent).filter(
        AuditEvent.created_at >= since
    ).order_by(AuditEvent.created_at.asc()).all()

    successful_logins = sum(
        1 for event in recent_events
        if event.event_type == "login"
        and event.outcome == "success"
    )

    failed_logins = sum(
        1 for event in recent_events
        if event.event_type == "login"
        and event.outcome == "failure"
    )

    hourly = defaultdict(
        lambda: {"success": 0, "failures": 0}
    )

    for i in range(12):
        hour = now.replace(
            minute=0,
            second=0,
            microsecond=0,
        ) - timedelta(hours=11 - i)

        hourly[hour.strftime("%H:%M")]

    for event in recent_events:
        if event.event_type != "login":
            continue

        bucket = event.created_at.replace(
            minute=0,
            second=0,
            microsecond=0,
        ).strftime("%H:%M")

        if event.outcome == "success":
            hourly[bucket]["success"] += 1

        elif event.outcome == "failure":
            hourly[bucket]["failures"] += 1

    hourly_activity = []

    for i in range(12):
        hour = now.replace(
            minute=0,
            second=0,
            microsecond=0,
        ) - timedelta(hours=11 - i)

        label = hour.strftime("%H:%M")

        hourly_activity.append({
            "hour": label,
            "success": hourly[label]["success"],
            "failures": hourly[label]["failures"],
        })

    return {
        "active_sessions": active_sessions,
        "total_users": total_users,
        "successful_logins": successful_logins,
        "failed_logins": failed_logins,
        "hourly_activity": hourly_activity,
        "generated_at": now.isoformat(),
    }


# ---------------------------------------------------------
# ADMIN ACTIVE SESSIONS API
# ---------------------------------------------------------

@app.get("/api/admin/sessions")
def admin_sessions(
    request: Request,
    db: Session = Depends(get_db),
):
    require_admin(request, db)

    now = datetime.now(timezone.utc)
    idle_cutoff = now - timedelta(seconds=IDLE_TIMEOUT_SECONDS)

    rows = db.query(AppSession).filter(
        AppSession.revoked_at.is_(None),
        AppSession.expires_at > now,
        AppSession.last_activity_at > idle_cutoff,
    ).order_by(
        AppSession.last_activity_at.desc()
    ).limit(200).all()

    return {
        "items": [serialize_session(row) for row in rows],
        "count": len(rows),
    }


# ---------------------------------------------------------
# ADMIN USER ANALYTICS API
# ---------------------------------------------------------

@app.get("/api/admin/users")
def admin_users(
    request: Request,
    db: Session = Depends(get_db),
):
    require_admin(request, db)

    rows = db.query(AppSession).order_by(
        AppSession.created_at.desc()
    ).limit(5000).all()

    users = {}

    for row in rows:
        if row.subject not in users:
            users[row.subject] = {
                "name": row.display_name,
                "email": row.email,
                "roles": json.loads(row.roles_json or "[]"),
                "last_login": row.created_at.isoformat(),
                "total_sessions": 1,
            }
        else:
            users[row.subject]["total_sessions"] += 1

            if row.created_at.isoformat() > users[row.subject]["last_login"]:
                users[row.subject]["last_login"] = row.created_at.isoformat()

    return {
        "items": list(users.values()),
        "count": len(users),
    }


# ---------------------------------------------------------
# ADMIN AUDIT API
# ---------------------------------------------------------

@app.get("/api/admin/audit")
def audit_events(
    request: Request,
    db: Session = Depends(get_db),
):
    require_admin(request, db)

    rows = db.query(AuditEvent).order_by(
        AuditEvent.created_at.desc()
    ).limit(100).all()

    return {
        "items": [
            {
                "type": row.event_type,
                "subject": row.subject,
                "outcome": row.outcome,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
        "count": len(rows),
    }


# ---------------------------------------------------------
# HEALTH CHECKS
# ---------------------------------------------------------

@app.get("/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
def ready(
    db: Session = Depends(get_db),
):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "reachable",
        }

    except Exception:
        logger.exception("Readiness check failed")

        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )
