
import json
import logging
import os
import threading
import time

from datetime import datetime, timezone, timedelta

from kafka import KafkaProducer
from kafka.errors import KafkaError
from sqlalchemy import select

from app.database import SessionLocal
from app.models import OutboxEvent


logger = logging.getLogger("openauth.kafka")

BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS",
    "kafka:9092",
)

AUDIT_TOPIC = "openauth.audit.v1"

POLL_INTERVAL_SECONDS = 2
MAX_RETRY_DELAY_SECONDS = 300

_producer = None
_producer_lock = threading.Lock()

_worker_thread = None
_worker_stop_event = threading.Event()
_worker_lock = threading.Lock()


# ---------------------------------------------------------
# KAFKA PRODUCER
# ---------------------------------------------------------

def get_producer():
    """Create and reuse one Kafka producer."""

    global _producer

    with _producer_lock:
        if _producer is None:
            _producer = KafkaProducer(
                bootstrap_servers=BOOTSTRAP_SERVERS,
                value_serializer=lambda value: json.dumps(
                    value
                ).encode("utf-8"),
                key_serializer=lambda key: (
                    str(key).encode("utf-8")
                    if key is not None
                    else None
                ),
                acks="all",
                retries=5,
                request_timeout_ms=10000,
                max_block_ms=10000,
            )

            logger.info(
                "Kafka producer initialized: %s",
                BOOTSTRAP_SERVERS,
            )

        return _producer


# ---------------------------------------------------------
# DIRECT EVENT PUBLISHING
# ---------------------------------------------------------

def publish_event(
    event_type: str,
    subject: str | None,
    outcome: str,
    detail: str | None = None,
    event_id: str | None = None,
):
    """Publish an event directly to the audit topic."""

    payload = {
        "event_id": event_id,
        "event_type": event_type,
        "subject": subject,
        "outcome": outcome,
        "detail": detail,
    }

    try:
        producer = get_producer()

        future = producer.send(
            AUDIT_TOPIC,
            key=subject or event_id or event_type,
            value=payload,
        )

        metadata = future.get(timeout=15)

        logger.info(
            "Kafka event published: topic=%s partition=%s offset=%s",
            metadata.topic,
            metadata.partition,
            metadata.offset,
        )

        return True

    except Exception:
        logger.exception(
            "Kafka event publication failed: %s",
            event_type,
        )
        return False


# ---------------------------------------------------------
# POSTGRESQL OUTBOX PROCESSOR
# ---------------------------------------------------------

def process_one_outbox_event():
    """
    Fetch one pending PostgreSQL outbox event,
    publish it to Kafka, and update its status.
    """

    with SessionLocal() as db:

        event = db.execute(
            select(OutboxEvent)
            .where(
                OutboxEvent.status == "pending",
                OutboxEvent.available_at <= datetime.now(timezone.utc),
            )
            .order_by(OutboxEvent.id.asc())
            .limit(1)
        ).scalar_one_or_none()

        if event is None:
            return False

        event_id = event.id

        try:
            payload = json.loads(event.payload)

            if not isinstance(payload, dict):
                raise ValueError("Outbox payload must be a JSON object")

            # Include the outbox ID for consumer-side deduplication.
            payload.setdefault("outbox_id", event.id)

            producer = get_producer()

            future = producer.send(
                event.topic,
                key=event.event_key,
                value=payload,
            )

            metadata = future.get(timeout=15)

            event.status = "published"
            event.published_at = datetime.now(timezone.utc)
            event.last_error = None

            db.commit()

            logger.info(
                "Outbox event published: id=%s topic=%s partition=%s offset=%s",
                event_id,
                metadata.topic,
                metadata.partition,
                metadata.offset,
            )

            return True

        except Exception as exc:
            logger.exception(
                "Failed to publish outbox event: id=%s",
                event_id,
            )

            db.rollback()

            # Re-fetch after rollback before recording the retry.
            failed_event = db.get(OutboxEvent, event_id)

            if failed_event is not None:
                failed_event.attempts += 1

                retry_delay = min(
                    2 ** min(failed_event.attempts, 8),
                    MAX_RETRY_DELAY_SECONDS,
                )

                failed_event.available_at = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=retry_delay)
                )

                failed_event.last_error = str(exc)[:4000]

                db.commit()

                logger.warning(
                    "Outbox retry scheduled: id=%s attempts=%s delay=%ss",
                    event_id,
                    failed_event.attempts,
                    retry_delay,
                )

            return True


# ---------------------------------------------------------
# BACKGROUND WORKER
# ---------------------------------------------------------

def _outbox_worker_loop():
    logger.info("PostgreSQL-to-Kafka outbox worker started")

    while not _worker_stop_event.is_set():

        try:
            processed = process_one_outbox_event()

            if not processed:
                _worker_stop_event.wait(POLL_INTERVAL_SECONDS)

        except Exception:
            logger.exception("Unexpected outbox worker error")
            _worker_stop_event.wait(POLL_INTERVAL_SECONDS)

    logger.info("PostgreSQL-to-Kafka outbox worker stopped")


def start_outbox_worker():
    """Start the background outbox worker once."""

    global _worker_thread

    with _worker_lock:

        if _worker_thread and _worker_thread.is_alive():
            logger.info("Outbox worker is already running")
            return

        _worker_stop_event.clear()

        _worker_thread = threading.Thread(
            target=_outbox_worker_loop,
            name="openauth-kafka-outbox",
            daemon=True,
        )

        _worker_thread.start()

        logger.info("Outbox worker startup requested")


def stop_outbox_worker():
    """Stop the background worker and close Kafka cleanly."""

    global _worker_thread

    _worker_stop_event.set()

    if _worker_thread and _worker_thread.is_alive():
        _worker_thread.join(timeout=20)

    if _worker_thread and _worker_thread.is_alive():
        logger.warning(
            "Outbox worker has not stopped yet; producer left open"
        )
        return

    _worker_thread = None
    close_producer()

    logger.info("Outbox worker shutdown completed")


# ---------------------------------------------------------
# KAFKA PRODUCER SHUTDOWN
# ---------------------------------------------------------

def close_producer():
    """Flush and close the Kafka producer."""

    global _producer

    with _producer_lock:

        if _producer is not None:
            try:
                _producer.flush(timeout=10)
                _producer.close(timeout=10)

            except Exception:
                logger.exception("Error closing Kafka producer")

            finally:
                _producer = None
