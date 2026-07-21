"""
websocket_router.py — FastAPI WebSocket Implementation

Production-ready WebSocket endpoints with:
- ConnectionManager for tracking active connections
- Room-based chat with join/leave/broadcast
- Per-user notification channels
- JWT authentication on connect
- Redis Pub/Sub support for multi-instance deployments

Install: pip install "redis[asyncio]"
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from datetime import datetime
from typing import Any, Optional

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websockets"])


# ---------------------------------------------------------------------------
# Token verification (replace with your real auth logic)
# ---------------------------------------------------------------------------


async def verify_ws_token(token: str) -> Optional[dict[str, Any]]:
    """
    Verify a JWT token for WebSocket authentication.

    Args:
        token: JWT access token (passed as query parameter).

    Returns:
        Decoded payload dict if valid, None if invalid/expired.
    """
    try:
        # Replace with your actual JWT verification:
        # from app.core.security import decode_token
        # return decode_token(token)

        # Stub for demonstration
        if token == "valid-test-token":
            return {"sub": "1", "name": "Alice"}
        return None
    except Exception as exc:
        logger.warning("WebSocket token verification failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# ConnectionManager — Single-Instance Connection Tracking
# ---------------------------------------------------------------------------


class ConnectionManager:
    """
    Manages WebSocket connections for a single application instance.

    For multi-instance deployments (multiple containers/servers), use
    DistributedRoomManager (below) which uses Redis Pub/Sub.

    Thread safety: uses asyncio.Lock to prevent race conditions on
    the connections dict under concurrent coroutines.
    """

    def __init__(self) -> None:
        # user_id → set of WebSocket connections (user may have multiple tabs)
        self._user_connections: dict[int, set[WebSocket]] = defaultdict(set)
        # room_id → set of (WebSocket, user_id) tuples
        self._room_connections: dict[str, set[tuple[WebSocket, int]]] = defaultdict(set)
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    async def connect_user(self, user_id: int, websocket: WebSocket) -> None:
        """Accept a WebSocket connection and register it under a user ID."""
        await websocket.accept()
        async with self._lock:
            self._user_connections[user_id].add(websocket)
        logger.info(
            "User %d connected (total connections: %d)",
            user_id,
            self.total_connections(),
        )

    async def disconnect_user(self, user_id: int, websocket: WebSocket) -> None:
        """Remove a WebSocket connection for a user."""
        async with self._lock:
            conns = self._user_connections.get(user_id, set())
            conns.discard(websocket)
            if not conns:
                self._user_connections.pop(user_id, None)
        logger.info("User %d disconnected", user_id)

    async def join_room(self, room_id: str, user_id: int, websocket: WebSocket) -> None:
        """Add a user's connection to a chat room."""
        async with self._lock:
            self._room_connections[room_id].add((websocket, user_id))

    async def leave_room(self, room_id: str, user_id: int, websocket: WebSocket) -> None:
        """Remove a user's connection from a chat room."""
        async with self._lock:
            room = self._room_connections.get(room_id, set())
            room.discard((websocket, user_id))
            if not room:
                self._room_connections.pop(room_id, None)

    # ------------------------------------------------------------------
    # Sending messages
    # ------------------------------------------------------------------

    async def send_to_user(self, user_id: int, message: dict[str, Any]) -> int:
        """
        Send a JSON message to all connections for a specific user.

        Args:
            user_id: Target user ID.
            message: JSON-serializable message dict.

        Returns:
            Number of connections that received the message.
        """
        sent_count = 0
        dead: list[WebSocket] = []

        for ws in set(self._user_connections.get(user_id, set())):
            try:
                await ws.send_json(message)
                sent_count += 1
            except Exception:
                dead.append(ws)

        # Clean up stale connections
        for ws in dead:
            await self.disconnect_user(user_id, ws)

        return sent_count

    async def broadcast_to_room(
        self,
        room_id: str,
        message: dict[str, Any],
        exclude_user_id: int | None = None,
    ) -> int:
        """
        Broadcast a message to everyone in a room.

        Args:
            room_id:         Target room.
            message:         JSON-serializable message dict.
            exclude_user_id: Optionally exclude the sender from receiving.

        Returns:
            Number of connections that received the message.
        """
        sent_count = 0
        dead: list[tuple[WebSocket, int]] = []
        message_text = json.dumps(message)

        for ws, uid in set(self._room_connections.get(room_id, set())):
            if uid == exclude_user_id:
                continue
            try:
                await ws.send_text(message_text)
                sent_count += 1
            except Exception:
                dead.append((ws, uid))

        for ws, uid in dead:
            await self.leave_room(room_id, uid, ws)

        return sent_count

    async def broadcast_global(self, message: dict[str, Any]) -> int:
        """Send a message to ALL connected users across ALL rooms."""
        sent_count = 0
        for user_id in list(self._user_connections.keys()):
            sent_count += await self.send_to_user(user_id, message)
        return sent_count

    # ------------------------------------------------------------------
    # Presence helpers
    # ------------------------------------------------------------------

    def is_online(self, user_id: int) -> bool:
        """Check if a user has at least one active WebSocket connection."""
        return bool(self._user_connections.get(user_id))

    def room_members(self, room_id: str) -> list[int]:
        """Return user IDs of all members currently in a room."""
        return list({uid for _, uid in self._room_connections.get(room_id, set())})

    def total_connections(self) -> int:
        """Total number of active WebSocket connections across all users."""
        return sum(len(conns) for conns in self._user_connections.values())


# Singleton manager for single-instance deployments
manager = ConnectionManager()


# ---------------------------------------------------------------------------
# Distributed Room Manager (Redis Pub/Sub)
# ---------------------------------------------------------------------------


class DistributedRoomManager:
    """
    Room manager backed by Redis Pub/Sub for multi-instance deployments.

    When a message is published on any instance, all instances receive it
    via their Redis subscription and forward it to their local WebSocket connections.

    Usage:
        dm = DistributedRoomManager(redis_url="redis://localhost:6379")
        # Connect a user
        await dm.connect(room_id="general", user_id=1, websocket=ws)
        # Publish (broadcasts to ALL instances)
        await dm.publish(room_id="general", message={"text": "Hello"})
    """

    def __init__(self, redis_url: str) -> None:
        self._redis_url = redis_url
        # room_id → {websocket: user_id}
        self._local_connections: dict[str, dict[WebSocket, int]] = defaultdict(dict)

    def _channel(self, room_id: str) -> str:
        return f"ws:room:{room_id}"

    async def connect(self, room_id: str, user_id: int, websocket: WebSocket) -> None:
        """
        Accept a WebSocket, register locally, and start listening to the Redis channel.
        """
        await websocket.accept()
        self._local_connections[room_id][websocket] = user_id
        # Start background task to forward Redis messages to this WebSocket
        asyncio.create_task(
            self._forward_redis_to_ws(room_id, websocket),
            name=f"ws_forward_{room_id}_{user_id}",
        )

    async def disconnect(self, room_id: str, websocket: WebSocket) -> None:
        """Remove a WebSocket from local tracking."""
        self._local_connections[room_id].pop(websocket, None)

    async def publish(self, room_id: str, message: dict[str, Any]) -> None:
        """
        Publish a message to the Redis channel for this room.

        All instances subscribed to this channel will receive it and
        forward it to their local WebSocket connections.
        """
        async with aioredis.from_url(self._redis_url) as client:
            await client.publish(self._channel(room_id), json.dumps(message))

    async def _forward_redis_to_ws(self, room_id: str, websocket: WebSocket) -> None:
        """
        Subscribe to a Redis channel and forward all messages to a local WebSocket.

        Runs as a background task for the lifetime of the WebSocket connection.
        """
        async with aioredis.from_url(self._redis_url) as client:
            async with client.pubsub() as pubsub:
                channel = self._channel(room_id)
                await pubsub.subscribe(channel)
                logger.debug("Subscribed to Redis channel: %s", channel)

                async for message in pubsub.listen():
                    if message["type"] != "message":
                        continue

                    # Check if WebSocket is still connected
                    if websocket not in self._local_connections.get(room_id, {}):
                        break

                    try:
                        await websocket.send_text(message["data"])
                    except Exception:
                        # WebSocket closed — stop forwarding
                        break

                await pubsub.unsubscribe(channel)


# ---------------------------------------------------------------------------
# WebSocket Endpoints
# ---------------------------------------------------------------------------


@router.websocket("/ws/chat/{room_id}")
async def room_chat(
    room_id: str,
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token for authentication"),
) -> None:
    """
    Room-based chat endpoint.

    Connect: ws://host/ws/chat/general?token=<jwt>
    Messages are broadcast to all users in the room.

    Message format (client → server):
        {"type": "message", "text": "Hello room!"}

    Message format (server → client):
        {"type": "message", "from": "Alice", "user_id": 1, "text": "...", "timestamp": "..."}
        {"type": "system", "message": "Alice joined", "online_count": 3}
    """
    # --- Authentication ---
    payload = await verify_ws_token(token)
    if payload is None:
        await websocket.close(code=1008)  # Policy violation
        logger.warning("WebSocket auth rejected for room %s", room_id)
        return

    user_id = int(payload["sub"])
    username = payload.get("name", f"user_{user_id}")

    # --- Connect ---
    await manager.connect_user(user_id, websocket)
    await manager.join_room(room_id, user_id, websocket)

    # Announce arrival
    await manager.broadcast_to_room(
        room_id=room_id,
        message={
            "type": "system",
            "message": f"{username} joined the room",
            "online_count": len(manager.room_members(room_id)),
            "timestamp": datetime.utcnow().isoformat(),
        },
    )

    try:
        while True:
            raw = await websocket.receive_text()

            # Validate message size (prevent abuse)
            if len(raw) > 4096:
                await websocket.send_json({"type": "error", "message": "Message too long (max 4096 chars)"})
                continue

            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = data.get("type", "message")

            if msg_type == "message":
                text = str(data.get("text", "")).strip()
                if not text:
                    continue

                outbound = {
                    "type": "message",
                    "from": username,
                    "user_id": user_id,
                    "text": text,
                    "room": room_id,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                await manager.broadcast_to_room(room_id, outbound)

            elif msg_type == "ping":
                # Heartbeat response
                await websocket.send_json({"type": "pong", "timestamp": datetime.utcnow().isoformat()})

    except WebSocketDisconnect:
        logger.info("User %d disconnected from room %s", user_id, room_id)

    finally:
        await manager.leave_room(room_id, user_id, websocket)
        await manager.disconnect_user(user_id, websocket)

        # Announce departure
        await manager.broadcast_to_room(
            room_id=room_id,
            message={
                "type": "system",
                "message": f"{username} left the room",
                "online_count": len(manager.room_members(room_id)),
                "timestamp": datetime.utcnow().isoformat(),
            },
        )


@router.websocket("/ws/notifications/{user_id}")
async def user_notifications(
    user_id: int,
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token for authentication"),
) -> None:
    """
    Per-user notification channel.

    Connect: ws://host/ws/notifications/123?token=<jwt>
    Server pushes notifications; client sends only heartbeat pings.

    Push format (server → client):
        {"type": "notification", "event": "new_message", "data": {...}, "timestamp": "..."}
        {"type": "notification", "event": "order_shipped", "data": {...}, "timestamp": "..."}

    Trigger from anywhere in the codebase:
        await manager.send_to_user(user_id=123, message={"type": "notification", ...})
    """
    # --- Authentication ---
    payload = await verify_ws_token(token)
    if payload is None:
        await websocket.close(code=1008)
        return

    token_user_id = int(payload["sub"])

    # Users can only connect to their own notification channel
    if token_user_id != user_id:
        await websocket.close(code=1008)
        logger.warning(
            "User %d attempted to connect to notification channel for user %d",
            token_user_id,
            user_id,
        )
        return

    # --- Connect ---
    await manager.connect_user(user_id, websocket)
    logger.info("User %d subscribed to notifications", user_id)

    # Send initial "connected" confirmation
    await websocket.send_json({
        "type": "connected",
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat(),
    })

    try:
        while True:
            # Use timeout to detect dead connections
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=60.0)
                parsed = json.loads(data)

                if parsed.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

            except asyncio.TimeoutError:
                # No message in 60 seconds — send server ping
                try:
                    await websocket.send_json({"type": "server_ping"})
                except Exception:
                    break

    except WebSocketDisconnect:
        logger.info("User %d unsubscribed from notifications", user_id)

    finally:
        await manager.disconnect_user(user_id, websocket)


# ---------------------------------------------------------------------------
# Helper: Push notification from anywhere in the application
# ---------------------------------------------------------------------------


async def push_notification(
    user_id: int,
    event: str,
    data: dict[str, Any],
) -> bool:
    """
    Push a real-time notification to a connected user.

    Call this from any service, background task, or event handler.

    Args:
        user_id: Target user ID.
        event:   Event type (e.g., "new_message", "order_shipped").
        data:    Event payload.

    Returns:
        True if the user was online and received the notification.
    """
    if not manager.is_online(user_id):
        logger.debug("User %d is offline — notification not pushed", user_id)
        return False

    sent = await manager.send_to_user(
        user_id=user_id,
        message={
            "type": "notification",
            "event": event,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )
    return sent > 0


# ---------------------------------------------------------------------------
# Presence endpoint (REST, not WebSocket)
# ---------------------------------------------------------------------------

from fastapi import APIRouter as _APIRouter  # noqa: E402 — already imported above

presence_router = _APIRouter(prefix="/presence", tags=["presence"])


@presence_router.get("/users/{user_id}/online")
async def check_user_online(user_id: int) -> dict[str, Any]:
    """Check if a user currently has an active WebSocket connection."""
    return {
        "user_id": user_id,
        "online": manager.is_online(user_id),
    }


@presence_router.get("/rooms/{room_id}/members")
async def get_room_members(room_id: str) -> dict[str, Any]:
    """List user IDs currently connected to a chat room."""
    members = manager.room_members(room_id)
    return {
        "room_id": room_id,
        "member_count": len(members),
        "members": members,
    }


@presence_router.get("/stats")
async def get_connection_stats() -> dict[str, Any]:
    """Return global WebSocket connection statistics."""
    return {
        "total_connections": manager.total_connections(),
        "online_users": len(manager._user_connections),
        "active_rooms": len(manager._room_connections),
    }
