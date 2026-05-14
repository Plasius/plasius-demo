import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.websocket_manager import manager
from backend.models.events import AlertBanner
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])

_live_subscriptions: dict[WebSocket, set[str]] = {}


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    _live_subscriptions[websocket] = set()

    # Send current active alerts on connect
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        active_alerts = db.query(AlertBanner).filter(
            AlertBanner.dismissed == False,  # noqa: E712
            AlertBanner.expires_at > datetime.utcnow(),
        ).all()
        for alert in active_alerts:
            await manager.send_to(websocket, {
                "type": "alert",
                "payload": {
                    "id": alert.id,
                    "alert_type": alert.alert_type,
                    "ticker": alert.ticker,
                    "message": alert.message,
                    "expires_at": alert.expires_at.isoformat(),
                },
            })
    finally:
        db.close()

    try:
        while True:
            data = await websocket.receive_json()
            if "subscribe" in data:
                tickers = [t.upper() for t in data["subscribe"] if isinstance(t, str)]
                _live_subscriptions[websocket] = set(tickers)
                # Acknowledge subscription
                await manager.send_to(websocket, {"type": "subscribed", "tickers": tickers})
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
        _live_subscriptions.pop(websocket, None)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await manager.disconnect(websocket)
        _live_subscriptions.pop(websocket, None)
