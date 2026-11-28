"""In-app notifications and Server-Sent Events (SSE) pub/sub."""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Notification

# In-memory per-user SSE subscriber queues
_subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)


def subscribe(user_id: UUID) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue()
    _subscribers[str(user_id)].add(q)
    return q


def unsubscribe(user_id: UUID, q: asyncio.Queue) -> None:
    key = str(user_id)
    _subscribers[key].discard(q)
    if not _subscribers[key]:
        _subscribers.pop(key, None)


def _publish_event(user_id: UUID, event_name: str, payload: dict) -> None:
    queues = _subscribers.get(str(user_id))
    if not queues:
        return
    msg = {"event": event_name, "data": payload}
    for q in list(queues):
        try:
            q.put_nowait(msg)
        except asyncio.QueueFull:
            pass


def create_notification(
    db: Session,
    *,
    user_id: UUID,
    notif_type: str,
    title: str,
    body: str | None = None,
    entity_type: str | None = None,
    entity_id: UUID | None = None,
    commit: bool = False,
) -> Notification:
    n = Notification(
        user_id=user_id,
        type=notif_type,
        title=title,
        body=body,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    db.add(n)
    db.flush()
    if commit:
        db.commit()
        db.refresh(n)

    _publish_event(
        user_id,
        "notification",
        {
            "id": str(n.id),
            "type": n.type,
            "title": n.title,
            "body": n.body,
            "entity_type": n.entity_type,
            "entity_id": str(n.entity_id) if n.entity_id else None,
            "read_at": None,
            "created_at": n.created_at.isoformat() if n.created_at else datetime.now(timezone.utc).isoformat(),
        },
    )
    return n


def list_notifications(db: Session, user_id: UUID, limit: int = 30) -> dict:
    items = db.scalars(
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
    ).all()
    unread_count = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == user_id, Notification.read_at.is_(None))
    ) or 0

    return {
        "unread_count": unread_count,
        "notifications": [
            {
                "id": str(n.id),
                "type": n.type,
                "title": n.title,
                "body": n.body,
                "entity_type": n.entity_type,
                "entity_id": str(n.entity_id) if n.entity_id else None,
                "read_at": n.read_at.isoformat() if n.read_at else None,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
    }


def mark_read(db: Session, user_id: UUID, notification_id: UUID) -> dict:
    n = db.get(Notification, notification_id)
    if not n or n.user_id != user_id:
        raise AppError(404, "NOT_FOUND")
    if n.read_at is None:
        n.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(n)
    return {
        "id": str(n.id),
        "read_at": n.read_at.isoformat() if n.read_at else None,
    }


def format_sse(event_name: str, data: dict) -> str:
    return f"event: {event_name}\ndata: {json.dumps(data)}\n\n"
