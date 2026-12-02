# # import secrets
# # from datetime import datetime, timezone, timedelta
# # from sqlalchemy.orm import Session
# # from app.config import settings
# # from app.models import AppSession, AuditEvent

# # def new_session_id() -> str:
# #     # Opaque, unguessable browser session identifier; never use the user's ID as a session ID.
# #     return secrets.token_urlsafe(40)

# # def create_session(db: Session, claims: dict) -> AppSession:
# #     now = datetime.now(timezone.utc)
# #     realm_access = claims.get("realm_access") or {}
# #     roles = realm_access.get("roles") or []
# #     session = AppSession(
# #         session_id=new_session_id(),
# #         subject=str(claims["sub"]),
# #         email=claims.get("email"),
# #         display_name=claims.get("name") or claims.get("preferred_username"),
# #         roles_json=__import__("json").dumps(roles),
# #         created_at=now,
# #         expires_at=now + timedelta(seconds=settings.session_ttl_seconds),
# #     )
# #     db.add(session)
# #     db.add(AuditEvent(event_type="login", subject=session.subject, outcome="success"))
# #     db.commit()
# #     db.refresh(session)
# #     return session

# # def get_active_session(db: Session, session_id: str | None):
# #     if not session_id:
# #         return None
# #     now = datetime.now(timezone.utc)
# #     row = db.get(AppSession, session_id)
# #     if not row or row.revoked_at is not None or row.expires_at <= now:
# #         return None
# #     return row

# # def revoke_session(db: Session, session_id: str | None):
# #     row = get_active_session(db, session_id)
# #     if row:
# #         row.revoked_at = datetime.now(timezone.utc)
# #         db.add(AuditEvent(event_type="logout", subject=row.subject, outcome="success"))
# #         db.commit()
# #         return True
# #     return False




# import secrets
# import json
# from datetime import datetime, timezone, timedelta

# from sqlalchemy.orm import Session

# from app.config import settings
# from app.models import AppSession, AuditEvent

# IDLE_TIMEOUT_SECONDS = 120


# def new_session_id() -> str:
#     # Opaque, unguessable browser session identifier.
#     return secrets.token_urlsafe(40)


# def create_session(db: Session, claims: dict) -> AppSession:
#     now = datetime.now(timezone.utc)

#     realm_access = claims.get("realm_access") or {}
#     roles = realm_access.get("roles") or []

#     session = AppSession(
#         session_id=new_session_id(),
#         subject=str(claims["sub"]),
#         email=claims.get("email"),
#         display_name=claims.get("name") or claims.get("preferred_username"),
#         roles_json=json.dumps(roles),
#         created_at=now,
#         last_activity_at=now,
#         expires_at=now + timedelta(seconds=settings.session_ttl_seconds),
#     )

#     db.add(session)
#     db.add(
#         AuditEvent(
#             event_type="login",
#             subject=session.subject,
#             outcome="success",
#         )
#     )

#     db.commit()
#     db.refresh(session)

#     return session


# def get_active_session(db: Session, session_id: str | None):
#     if not session_id:
#         return None

#     now = datetime.now(timezone.utc)
#     row = db.get(AppSession, session_id)

#     if not row:
#         return None

#     if row.revoked_at is not None or row.expires_at <= now:
#         return None

#     # Reject sessions inactive for more than 2 minutes.
#     if row.last_activity_at <= now - timedelta(seconds=IDLE_TIMEOUT_SECONDS):
#         return None

#     # Record activity and refresh the idle timeout.
#     row.last_activity_at = now
#     db.commit()
#     db.refresh(row)

#     return row


# def revoke_session(db: Session, session_id: str | None):
#     if not session_id:
#         return False

#     row = db.get(AppSession, session_id)

#     if not row or row.revoked_at is not None:
#         return False

#     row.revoked_at = datetime.now(timezone.utc)

#     db.add(
#         AuditEvent(
#             event_type="logout",
#             subject=row.subject,
#             outcome="success",
#         )
#     )

#     db.commit()

#     return True




import secrets
import json
from datetime import datetime, timezone, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AppSession, AuditEvent, OutboxEvent

IDLE_TIMEOUT_SECONDS = 120
KAFKA_AUDIT_TOPIC = "openauth.audit.v1"


def new_session_id() -> str:
    return secrets.token_urlsafe(40)


def record_audit_event(
    db: Session,
    event_type: str,
    subject: str | None,
    outcome: str,
    detail: str | None = None,
) -> AuditEvent:
    now = datetime.now(timezone.utc)

    audit_event = AuditEvent(
        event_type=event_type,
        subject=subject,
        outcome=outcome,
        detail=detail,
    )

    db.add(audit_event)
    db.flush()

    payload = {
        "event_id": audit_event.id,
        "event_type": event_type,
        "subject": subject,
        "outcome": outcome,
        "detail": detail,
        "occurred_at": now.isoformat(),
    }

    db.add(
        OutboxEvent(
            topic=KAFKA_AUDIT_TOPIC,
            event_key=str(subject) if subject else None,
            payload=json.dumps(payload),
            status="pending",
            attempts=0,
            created_at=now,
            available_at=now,
        )
    )

    return audit_event


def create_session(db: Session, claims: dict) -> AppSession:
    now = datetime.now(timezone.utc)

    realm_access = claims.get("realm_access") or {}
    roles = realm_access.get("roles") or []

    session = AppSession(
        session_id=new_session_id(),
        subject=str(claims["sub"]),
        email=claims.get("email"),
        display_name=claims.get("name") or claims.get("preferred_username"),
        roles_json=json.dumps(roles),
        created_at=now,
        last_activity_at=now,
        expires_at=now + timedelta(seconds=settings.session_ttl_seconds),
    )

    db.add(session)

    record_audit_event(
        db, "login", session.subject, "success"
    )

    db.commit()
    db.refresh(session)

    return session


def get_active_session(db: Session, session_id: str | None):
    if not session_id:
        return None

    now = datetime.now(timezone.utc)
    row = db.get(AppSession, session_id)

    if not row:
        return None

    if row.revoked_at is not None or row.expires_at <= now:
        return None

    if row.last_activity_at <= now - timedelta(seconds=IDLE_TIMEOUT_SECONDS):
        return None

    row.last_activity_at = now
    db.commit()
    db.refresh(row)

    return row


def revoke_session(db: Session, session_id: str | None):
    if not session_id:
        return False

    row = db.get(AppSession, session_id)

    if not row or row.revoked_at is not None:
        return False

    row.revoked_at = datetime.now(timezone.utc)

    record_audit_event(
        db, "logout", row.subject, "success"
    )

    db.commit()

    return True
