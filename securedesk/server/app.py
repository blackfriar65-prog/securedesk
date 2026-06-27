from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .websocket import WebSocketError, close, handshake_response, make_token, read_json, write_json


WEB_ROOT = Path(__file__).resolve().parents[1] / "web"
ROOM_TTL_SECONDS = 30 * 60
MAX_PEERS_PER_ROOM = 2
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
}


@dataclass
class Peer:
    peer_id: str
    role: str
    writer: asyncio.StreamWriter
    connected_at: float = field(default_factory=time.time)


@dataclass
class Room:
    room_id: str
    created_at: float = field(default_factory=time.time)
    peers: dict[str, Peer] = field(default_factory=dict)

    @property
    def expired(self) -> bool:
        return time.time() - self.created_at > ROOM_TTL_SECONDS


class RoomRegistry:
    def __init__(self) -> None:
        self._rooms: dict[str, Room] = {}
        self._lock = asyncio.Lock()

    async def create(self) -> Room:
        async with self._lock:
            self._prune_expired()
            while True:
                room_id = make_token(7).upper()
                if room_id not in self._rooms:
                    room = Room(room_id=room_id)
                    self._rooms[room_id] = room
                    return room

    async def join(self, room_id: str, role: str, writer: asyncio.StreamWriter) -> Peer:
        async with self._lock:
            self._prune_expired()
            room = self._rooms.get(room_id)
            if room is None or room.expired:
                raise ValueError("room not found or expired")
            if len(room.peers) >= MAX_PEERS_PER_ROOM:
                raise ValueError("room is full")
            peer = Peer(peer_id=make_token(9), role=role, writer=writer)
            room.peers[peer.peer_id] = peer
            return peer

    async def leave(self, room_id: str, peer_id: str) -> None:
        async with self._lock:
            room = self._rooms.get(room_id)
            if room is None:
                return
            room.peers.pop(peer_id, None)
            if not room.peers:
                self._rooms.pop(room_id, None)

    async def peers_for(self, room_id: str, exclude_peer_id: str | None = None) -> list[Peer]:
        async with self._lock:
            room = self._rooms.get(room_id)
            if room is None or room.expired:
                return []
            return [
                peer
                for peer in room.peers.values()
                if exclude_peer_id is None or peer.peer_id != exclude_peer_id
            ]

    async def stats(self) -> dict[str, Any]:
        async with self._lock:
            self._prune_expired()
            return {
                "rooms": len(self._rooms),
                "peers": sum(len(room.peers) for room in self._rooms.values()),
                "ttlSeconds": ROOM_TTL_SECONDS,
            }

    def _prune_expired(self) -> None:
        expired = [room_id for room_id, room in self._rooms.items() if room.expired]
        for room_id in expired:
            self._rooms.pop(room_id, None)


class SecureDeskServer:
    def __init__(self) -> None:
        self.rooms = RoomRegistry()

    async def handle_client(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            method, target, headers = await self._read_http_request(reader)
            if headers.get("upgrade", "").lower() == "websocket":
                await self._handle_websocket(method, target, headers, reader, writer)
            else:
                await self._handle_http(method, target, writer)
        except (asyncio.IncompleteReadError, ConnectionError, WebSocketError):
            writer.close()
            await writer.wait_closed()
        except Exception as exc:
            await self._send_json(writer, 500, {"error": str(exc)})

    async def _read_http_request(
        self, reader: asyncio.StreamReader
    ) -> tuple[str, str, dict[str, str]]:
        raw = await reader.readuntil(b"\r\n\r\n")
        head = raw.decode("iso-8859-1")
        lines = head.split("\r\n")
        method, target, _version = lines[0].split(" ", 2)
        headers: dict[str, str] = {}
        for line in lines[1:]:
            if not line or ":" not in line:
                continue
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()
        return method, target, headers

    async def _handle_http(
        self, method: str, target: str, writer: asyncio.StreamWriter
    ) -> None:
        parsed = urlparse(target)
        if method == "OPTIONS":
            await self._send_response(writer, 204, CORS_HEADERS, b"")
            return
        if method == "POST" and parsed.path == "/api/rooms":
            room = await self.rooms.create()
            await self._send_json(writer, 201, {"roomId": room.room_id, "ttlSeconds": ROOM_TTL_SECONDS})
            return
        if method == "GET" and parsed.path == "/api/health":
            await self._send_json(writer, 200, {"ok": True, **await self.rooms.stats()})
            return
        if method != "GET":
            await self._send_json(writer, 405, {"error": "method not allowed"})
            return
        await self._serve_static(parsed.path, writer)

    async def _handle_websocket(
        self,
        method: str,
        target: str,
        headers: dict[str, str],
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        parsed = urlparse(target)
        if method != "GET" or parsed.path != "/ws":
            await self._send_json(writer, 404, {"error": "not found"})
            return
        key = headers.get("sec-websocket-key")
        if not key:
            await self._send_json(writer, 400, {"error": "missing websocket key"})
            return

        writer.write(handshake_response(key))
        await writer.drain()

        query = parse_qs(parsed.query)
        room_id = query.get("room", [""])[0].upper()
        role = query.get("role", ["support"])[0]
        if role not in {"host", "support"}:
            await close(writer, 1008, "invalid role")
            return

        try:
            peer = await self.rooms.join(room_id, role, writer)
        except ValueError as exc:
            await write_json(writer, {"type": "error", "message": str(exc)})
            await close(writer, 1008, str(exc))
            return

        await write_json(writer, {"type": "joined", "peerId": peer.peer_id, "role": role})
        await self._broadcast(room_id, peer.peer_id, {"type": "peer-joined", "role": role})

        try:
            while True:
                message = await read_json(reader)
                if message is None:
                    break
                if message.get("type") == "__ping__":
                    continue
                await self._relay(room_id, peer, message)
        finally:
            await self.rooms.leave(room_id, peer.peer_id)
            await self._broadcast(room_id, peer.peer_id, {"type": "peer-left", "role": role})

    async def _relay(self, room_id: str, sender: Peer, message: dict[str, Any]) -> None:
        allowed_types = {"signal", "presence"}
        if message.get("type") not in allowed_types:
            await write_json(sender.writer, {"type": "error", "message": "unsupported message type"})
            return
        envelope = {
            "type": message["type"],
            "from": sender.peer_id,
            "role": sender.role,
            "body": message.get("body"),
            "sentAt": int(time.time() * 1000),
        }
        await self._broadcast(room_id, sender.peer_id, envelope)

    async def _broadcast(
        self, room_id: str, exclude_peer_id: str, message: dict[str, Any]
    ) -> None:
        peers = await self.rooms.peers_for(room_id, exclude_peer_id)
        for peer in peers:
            try:
                await write_json(peer.writer, message)
            except (ConnectionError, WebSocketError, RuntimeError):
                pass

    async def _serve_static(self, path: str, writer: asyncio.StreamWriter) -> None:
        if path == "/":
            path = "/index.html"
        requested = (WEB_ROOT / path.lstrip("/")).resolve()
        if not str(requested).startswith(str(WEB_ROOT.resolve())) or not requested.is_file():
            await self._send_json(writer, 404, {"error": "not found"})
            return
        content = requested.read_bytes()
        content_type = mimetypes.guess_type(requested.name)[0] or "application/octet-stream"
        headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(content)),
            "Cache-Control": "no-store" if requested.name == "index.html" else "public, max-age=3600",
        }
        await self._send_response(writer, 200, headers, content)

    async def _send_json(
        self, writer: asyncio.StreamWriter, status: int, payload: dict[str, Any]
    ) -> None:
        body = json.dumps(payload, indent=2).encode()
        await self._send_response(
            writer,
            status,
            {
                "Content-Type": "application/json",
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
            },
            body,
        )

    async def _send_response(
        self,
        writer: asyncio.StreamWriter,
        status: int,
        headers: dict[str, str],
        body: bytes,
    ) -> None:
        reason = {
            200: "OK",
            201: "Created",
            400: "Bad Request",
            404: "Not Found",
            405: "Method Not Allowed",
            500: "Internal Server Error",
            204: "No Content",
        }.get(status, "OK")
        lines = [f"HTTP/1.1 {status} {reason}", "Connection: close"]
        headers = {**CORS_HEADERS, **headers}
        lines.extend(f"{name}: {value}" for name, value in headers.items())
        writer.write(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
        await writer.drain()
        writer.close()
        await writer.wait_closed()


async def run(host: str, port: int) -> None:
    app = SecureDeskServer()
    server = await asyncio.start_server(app.handle_client, host, port)
    addresses = ", ".join(str(sock.getsockname()) for sock in server.sockets or [])
    print(f"SecureDesk listening on {addresses}")
    async with server:
        await server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="SecureDesk signaling server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8765, type=int)
    args = parser.parse_args()
    try:
        asyncio.run(run(args.host, args.port))
    except KeyboardInterrupt:
        print("\nSecureDesk stopped")
