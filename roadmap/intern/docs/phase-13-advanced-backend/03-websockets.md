# WebSockets & Real-time Features

## Table of Contents
- [HTTP vs WebSocket — The Fundamental Difference](#http-vs-websocket)
- [When to Use WebSockets](#when-to-use-websockets)
- [FastAPI WebSocket Support](#fastapi-websocket-support)
- [WebSocket Lifecycle](#websocket-lifecycle)
- [Broadcasting to Multiple Clients](#broadcasting-to-multiple-clients)
- [Room-Based Chat](#room-based-chat)
- [Real-time Notifications](#real-time-notifications)
- [Scaling with Redis Pub/Sub](#scaling-with-redis-pubsub)
- [WebSocket Security](#websocket-security)
- [Production Considerations](#production-considerations)

---

## HTTP vs WebSocket — The Fundamental Difference

### HTTP: Request/Response

HTTP is a stateless, half-duplex protocol. The client sends a request; the server sends exactly one response. Then the connection closes. For the server to push new data to the client, the client must ask first.

```
Client                    Server
  │                          │
  │── GET /messages ────────►│
  │◄─ 200 OK [data] ─────────│
  │                          │
  │  (connection closed)     │
  │                          │
  │  (5 seconds later)       │
  │── GET /messages ────────►│  ← client must re-ask
  │◄─ 200 OK [data] ─────────│
  │                          │
```

This creates a pattern called **polling**: the client repeatedly asks "is there anything new?" This wastes bandwidth, adds latency, and scales poorly.

### WebSocket: Persistent Bidirectional Connection

WebSocket is a full-duplex protocol. After an initial HTTP handshake, the connection **stays open**. Either side can send messages at any time without the other side asking first.

```
Client                    Server
  │                          │
  │── HTTP Upgrade ─────────►│  ← WebSocket handshake
  │◄─ 101 Switching ─────────│
  │                          │
  │  (connection stays open) │
  │                          │
  │◄─ "New message from Bob" ─│  ← server pushes, client did not ask
  │                          │
  │── "Hello!" ─────────────►│  ← client pushes
  │                          │
  │◄─ "5 users online" ──────│  ← server pushes again
  │                          │
  │  (hours later, user leaves)│
  │── Close ────────────────►│
  │◄─ Close ─────────────────│
```

### Key Differences

| Aspect | HTTP | WebSocket |
|---|---|---|
| Direction | Half-duplex (one at a time) | Full-duplex (simultaneous) |
| Connection | Closed after response | Persistent |
| Server push | Not possible (without SSE) | Native |
| Overhead | Headers sent every request | Headers only on handshake |
| Protocol | Request/Response | Message-based |
| Use case | CRUD operations, data fetching | Real-time data, live updates |

---

## When to Use WebSockets

Use WebSockets when:

1. **Server needs to push data to clients** without client polling
2. **Low latency is critical** — chat, gaming, trading dashboards
3. **High message frequency** — hundreds of updates per second
4. **Bidirectional communication** — client and server both send frequently

**Good WebSocket use cases:**
- Live chat applications
- Real-time notifications (new comment, new order, system alert)
- Collaborative editing (Google Docs-style)
- Live dashboards (stock prices, server metrics)
- Online games
- Live auction bidding
- Live sports scores

**Bad WebSocket use cases (HTTP is better):**
- CRUD APIs — POST /users, GET /products, etc.
- Infrequent updates (every 5+ minutes) — Server-Sent Events (SSE) is simpler
- One-way push with no client-to-server messages — consider SSE instead
- Upload/download of large files

> **Rule of thumb:** If the data flows primarily one direction (server → client) and infrequently, use Server-Sent Events (SSE). If truly bidirectional and high-frequency, use WebSockets.

---

## FastAPI WebSocket Support

FastAPI has built-in WebSocket support via Starlette. No extra library needed.

```python
from fastapi import FastAPI, WebSocket

app = FastAPI()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()   # Accept the connection
    while True:
        data = await websocket.receive_text()   # Wait for message
        await websocket.send_text(f"Echo: {data}")  # Send response
```

Test with a simple HTML client:

```html
<script>
const ws = new WebSocket("ws://localhost:8000/ws");
ws.onmessage = (event) => console.log("Received:", event.data);
ws.send("Hello!");
</script>
```

---

## WebSocket Lifecycle

Every WebSocket connection goes through these phases:

```
1. CONNECTING  — Client sends HTTP Upgrade request
2. OPEN        — Handshake complete, connection established
3. MESSAGING   — Both sides exchange messages freely
4. CLOSING     — Either side initiates close
5. CLOSED      — Connection terminated
```

In FastAPI, handle each phase:

```python
from fastapi import WebSocket, WebSocketDisconnect
import logging

logger = logging.getLogger(__name__)

@app.websocket("/ws/chat")
async def chat_endpoint(websocket: WebSocket):
    # Phase 1→2: Accept connection
    await websocket.accept()
    client_id = id(websocket)
    logger.info(f"Client {client_id} connected")

    try:
        # Phase 3: Message exchange loop
        while True:
            # Receive can be text, bytes, or JSON
            message = await websocket.receive_text()
            logger.info(f"Client {client_id} sent: {message}")
            await websocket.send_text(f"You said: {message}")

    except WebSocketDisconnect as e:
        # Phase 4→5: Clean disconnect
        logger.info(f"Client {client_id} disconnected with code {e.code}")

    except Exception as e:
        # Unexpected error — log and close
        logger.error(f"Error with client {client_id}: {e}")
        await websocket.close(code=1011)  # Internal error
```

**WebSocket close codes:**
- `1000` — Normal closure
- `1001` — Going away (page navigated away)
- `1006` — Abnormal closure (connection lost without close frame)
- `1008` — Policy violation (auth failed)
- `1011` — Internal server error

---

## Broadcasting to Multiple Clients

The core challenge: how do you send a message to all connected clients?

You need a **ConnectionManager** — a class that tracks all active connections and provides broadcast functionality.

```python
# app/core/connection_manager.py
from fastapi import WebSocket
from typing import list
import asyncio
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)
        logger.info(f"Client connected. Total: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
        logger.info(f"Client disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket) -> None:
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")
            await self.disconnect(websocket)

    async def broadcast(self, message: str) -> None:
        """Send a message to ALL connected clients."""
        disconnected = []
        for connection in self.active_connections.copy():
            try:
                await connection.send_text(message)
            except Exception:
                disconnected.append(connection)

        # Clean up dead connections
        for conn in disconnected:
            await self.disconnect(conn)


manager = ConnectionManager()
```

Use it in your WebSocket route:

```python
@app.websocket("/ws/broadcast")
async def broadcast_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            message = await websocket.receive_text()
            await manager.broadcast(f"User says: {message}")
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
```

---

## Room-Based Chat

Real chat apps have rooms (channels). Users join a room and only receive messages in that room.

```python
from collections import defaultdict
from fastapi import WebSocket
import asyncio
import json


class RoomManager:
    def __init__(self):
        # room_id → list of WebSocket connections
        self.rooms: dict[str, list[WebSocket]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def join_room(self, room_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self.rooms[room_id].append(websocket)

    async def leave_room(self, room_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            room = self.rooms.get(room_id, [])
            if websocket in room:
                room.remove(websocket)
            if not room:
                del self.rooms[room_id]

    async def broadcast_to_room(
        self,
        room_id: str,
        message: dict,
        exclude: WebSocket | None = None,
    ) -> None:
        """Send message to everyone in a room, optionally excluding sender."""
        message_text = json.dumps(message)
        dead = []
        for conn in self.rooms.get(room_id, []).copy():
            if conn == exclude:
                continue
            try:
                await conn.send_text(message_text)
            except Exception:
                dead.append(conn)
        for conn in dead:
            await self.leave_room(room_id, conn)

    def room_size(self, room_id: str) -> int:
        return len(self.rooms.get(room_id, []))


room_manager = RoomManager()


@app.websocket("/ws/room/{room_id}")
async def room_endpoint(room_id: str, websocket: WebSocket, username: str = "anonymous"):
    await room_manager.join_room(room_id, websocket)

    # Announce arrival
    await room_manager.broadcast_to_room(room_id, {
        "type": "system",
        "message": f"{username} joined the room",
        "room": room_id,
        "online": room_manager.room_size(room_id),
    })

    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)

            await room_manager.broadcast_to_room(room_id, {
                "type": "message",
                "from": username,
                "text": payload.get("text", ""),
                "room": room_id,
            })

    except WebSocketDisconnect:
        await room_manager.leave_room(room_id, websocket)
        await room_manager.broadcast_to_room(room_id, {
            "type": "system",
            "message": f"{username} left the room",
            "online": room_manager.room_size(room_id),
        })
```

---

## Real-time Notifications

Per-user notifications: when something happens (new message, order shipped, etc.), push to that specific user's WebSocket connection.

```python
# Track connections per user_id
class NotificationManager:
    def __init__(self):
        # user_id → set of WebSocket connections (user may have multiple tabs)
        self.user_connections: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.user_connections[user_id].add(websocket)

    async def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        self.user_connections[user_id].discard(websocket)
        if not self.user_connections[user_id]:
            del self.user_connections[user_id]

    async def send_to_user(self, user_id: int, notification: dict) -> None:
        """Send notification to all of a user's connected devices."""
        dead = []
        for conn in self.user_connections.get(user_id, set()).copy():
            try:
                await conn.send_json(notification)
            except Exception:
                dead.append(conn)
        for conn in dead:
            await self.disconnect(user_id, conn)

    def is_online(self, user_id: int) -> bool:
        return bool(self.user_connections.get(user_id))


notification_manager = NotificationManager()


@app.websocket("/ws/notifications/{user_id}")
async def notifications_endpoint(
    user_id: int,
    websocket: WebSocket,
    token: str = Query(...),   # Pass JWT as query param for WS auth
):
    # Authenticate before accepting
    user = await verify_token(token)
    if not user or user.id != user_id:
        await websocket.close(code=1008)  # Policy violation
        return

    await notification_manager.connect(user_id, websocket)
    try:
        while True:
            # Keep connection alive — client can send pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        await notification_manager.disconnect(user_id, websocket)


# Trigger from anywhere in the application:
async def notify_user(user_id: int, event_type: str, data: dict):
    notification = {
        "type": event_type,
        "data": data,
        "timestamp": datetime.utcnow().isoformat(),
    }
    await notification_manager.send_to_user(user_id, notification)
```

---

## Scaling with Redis Pub/Sub

**Critical problem:** The `ConnectionManager` above stores connections **in memory**. If you have 3 FastAPI instances (containers), a connection on instance 1 cannot receive a message broadcast from instance 2.

```
Instance 1: [Alice, Bob]
Instance 2: [Carol, Dave]
Instance 3: [Eve]

Message sent to Instance 1 → Only Alice and Bob receive it.
Carol, Dave, Eve receive nothing.
```

The solution: **Redis Pub/Sub**. All instances subscribe to Redis channels. When any instance publishes a message, all instances receive it and forward it to their local connections.

```
                    ┌─────────────────┐
                    │   Redis Pub/Sub  │
                    │                 │
                    │  channel:room:1 │
                    └────────┬────────┘
                             │ publish
            ┌────────────────┼────────────────┐
            │                │                │
       subscribes       subscribes       subscribes
            │                │                │
     ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐
     │  Instance 1  │  │  Instance 2  │  │  Instance 3  │
     │ [Alice, Bob] │  │ [Carol,Dave] │  │   [Eve]      │
     └─────────────┘  └─────────────┘  └─────────────┘
       sends to           sends to        sends to
       Alice, Bob         Carol, Dave      Eve
```

Implementation:

```python
import asyncio
import json
import redis.asyncio as aioredis
from fastapi import WebSocket

class DistributedRoomManager:
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.local_connections: dict[str, set[WebSocket]] = defaultdict(set)

    def _channel(self, room_id: str) -> str:
        return f"ws:room:{room_id}"

    async def connect(self, room_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.local_connections[room_id].add(websocket)
        # Start listening to Redis channel for this room
        asyncio.create_task(self._listen_to_channel(room_id, websocket))

    async def publish(self, room_id: str, message: dict) -> None:
        """Publish to Redis — all instances will receive this."""
        async with aioredis.from_url(self.redis_url) as client:
            await client.publish(self._channel(room_id), json.dumps(message))

    async def _listen_to_channel(self, room_id: str, websocket: WebSocket) -> None:
        """Subscribe to Redis channel and forward messages to local WebSocket."""
        async with aioredis.from_url(self.redis_url) as client:
            async with client.pubsub() as pubsub:
                await pubsub.subscribe(self._channel(room_id))
                async for message in pubsub.listen():
                    if message["type"] == "message":
                        try:
                            await websocket.send_text(message["data"])
                        except Exception:
                            break  # WebSocket closed
```

---

## WebSocket Security

WebSockets bypass many normal HTTP security mechanisms. You must explicitly secure them.

### Authentication on Connect

WebSockets cannot use HTTP Authorization headers after the handshake. Pass credentials as:
1. **Query parameter** — `ws://host/ws?token=jwt_here` (visible in logs, use with caution)
2. **First message** — Connect, then send auth message before any other interaction
3. **Cookie** — HttpOnly cookies are sent on WebSocket upgrade (most secure)

```python
@app.websocket("/ws/secure")
async def secure_ws(
    websocket: WebSocket,
    token: str = Query(...),
):
    # Validate token BEFORE accepting connection
    try:
        user = await get_user_from_token(token)
    except (InvalidToken, ExpiredToken):
        # Reject by closing without accepting
        await websocket.close(code=1008)
        return

    await websocket.accept()
    # Now connection is authenticated
    ...
```

### Other WebSocket Security Considerations

**Origin validation** — Only accept connections from your own frontend:
```python
@app.websocket("/ws")
async def ws(websocket: WebSocket):
    origin = websocket.headers.get("origin", "")
    if origin not in settings.ALLOWED_ORIGINS:
        await websocket.close(code=1008)
        return
    await websocket.accept()
```

**Rate limiting** — Limit messages per connection to prevent abuse:
```python
message_count = 0
MAX_MESSAGES_PER_MINUTE = 60

while True:
    message = await websocket.receive_text()
    message_count += 1
    if message_count > MAX_MESSAGES_PER_MINUTE:
        await websocket.close(code=1008)
        return
```

**Message size limits** — Prevent large payload attacks:
```python
data = await websocket.receive_text()
if len(data) > 65536:  # 64KB max
    await websocket.close(code=1009)  # Message too big
    return
```

---

## Production Considerations

### Heartbeats / Ping-Pong

WebSocket connections can silently die (network issues, NAT timeouts). Use ping-pong to detect dead connections:

```python
async def ws_with_heartbeat(websocket: WebSocket):
    await websocket.accept()
    while True:
        try:
            # Wait for message with 30-second timeout
            data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            await websocket.send_text(data)
        except asyncio.TimeoutError:
            # Send ping to check if client is alive
            try:
                await websocket.send_text('{"type": "ping"}')
            except Exception:
                break  # Client dead, exit loop
```

### Load Balancer Sticky Sessions

If using multiple instances WITHOUT Redis Pub/Sub, your load balancer must route all requests from the same client to the same instance (sticky sessions). This is fragile — use Redis Pub/Sub instead.

### Connection Limits

A single server can maintain thousands of WebSocket connections (each uses a file descriptor). Default Linux limits: `ulimit -n` (often 1024). In production:
```bash
# /etc/security/limits.conf
* soft nofile 65536
* hard nofile 65536
```

### Reconnection Logic (Client Side)

Always implement reconnection on the client:
```javascript
function connectWebSocket() {
    const ws = new WebSocket("ws://localhost:8000/ws");
    ws.onclose = () => {
        setTimeout(connectWebSocket, 3000);  // Retry after 3s
    };
    return ws;
}
```

---

## Summary

- WebSockets provide persistent, bidirectional connections for real-time features
- Use `ConnectionManager` to track connections and broadcast messages
- Use room-based managers for channel/room isolation
- **Always authenticate before accepting** — never after
- For multi-instance deployments, **Redis Pub/Sub is required** for broadcasting
- Implement heartbeats, connection limits, and message size limits in production

---

*Next: [File Upload & Object Storage](./04-file-storage.md)*
