from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import struct
from dataclasses import dataclass
from typing import Any


GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
MAX_FRAME_SIZE = 1_048_576


class WebSocketError(Exception):
    """Raised when a WebSocket connection cannot continue."""


@dataclass
class Frame:
    opcode: int
    data: bytes


def handshake_response(key: str) -> bytes:
    accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
    return (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept}\r\n"
        "\r\n"
    ).encode()


async def read_frame(reader: asyncio.StreamReader) -> Frame:
    header = await reader.readexactly(2)
    first, second = header
    opcode = first & 0x0F
    masked = second & 0x80
    length = second & 0x7F

    if length == 126:
        length = struct.unpack("!H", await reader.readexactly(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", await reader.readexactly(8))[0]

    if length > MAX_FRAME_SIZE:
        raise WebSocketError("frame too large")
    if not masked:
        raise WebSocketError("client frames must be masked")

    mask = await reader.readexactly(4)
    payload = await reader.readexactly(length)
    data = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    return Frame(opcode=opcode, data=data)


async def write_frame(writer: asyncio.StreamWriter, opcode: int, data: bytes = b"") -> None:
    first = 0x80 | (opcode & 0x0F)
    length = len(data)
    if length < 126:
        header = struct.pack("!BB", first, length)
    elif length <= 0xFFFF:
        header = struct.pack("!BBH", first, 126, length)
    else:
        header = struct.pack("!BBQ", first, 127, length)
    writer.write(header + data)
    await writer.drain()


async def read_json(reader: asyncio.StreamReader) -> dict[str, Any] | None:
    while True:
        frame = await read_frame(reader)
        if frame.opcode == 0x8:
            return None
        if frame.opcode == 0x9:
            return {"type": "__ping__", "payload": frame.data}
        if frame.opcode == 0x1:
            try:
                value = json.loads(frame.data.decode())
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise WebSocketError("invalid json frame") from exc
            if not isinstance(value, dict):
                raise WebSocketError("json frame must be an object")
            return value
        if frame.opcode not in (0xA,):
            raise WebSocketError(f"unsupported opcode {frame.opcode}")


async def write_json(writer: asyncio.StreamWriter, data: dict[str, Any]) -> None:
    await write_frame(writer, 0x1, json.dumps(data, separators=(",", ":")).encode())


async def close(writer: asyncio.StreamWriter, code: int = 1000, reason: str = "") -> None:
    payload = struct.pack("!H", code) + reason.encode()[:120]
    try:
        await write_frame(writer, 0x8, payload)
    finally:
        writer.close()
        await writer.wait_closed()


def make_token(size: int = 16) -> str:
    return base64.urlsafe_b64encode(os.urandom(size)).decode().rstrip("=")
