import asyncio
import base64
import hashlib
import unittest

from securedesk.server.app import CORS_HEADERS, ROOM_TTL_SECONDS, RoomRegistry
from securedesk.server.websocket import GUID, handshake_response


class DummyWriter:
    pass


class WebSocketTests(unittest.TestCase):
    def test_handshake_response_uses_rfc_accept_hash(self):
        key = "dGhlIHNhbXBsZSBub25jZQ=="
        expected = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()

        response = handshake_response(key).decode()

        self.assertIn("HTTP/1.1 101 Switching Protocols", response)
        self.assertIn(f"Sec-WebSocket-Accept: {expected}", response)


class RoomRegistryTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_room_has_ttl_and_uppercase_id(self):
        registry = RoomRegistry()

        room = await registry.create()
        stats = await registry.stats()

        self.assertEqual(stats["rooms"], 1)
        self.assertEqual(stats["ttlSeconds"], ROOM_TTL_SECONDS)
        self.assertEqual(room.room_id, room.room_id.upper())

    async def test_room_accepts_only_two_peers(self):
        registry = RoomRegistry()
        room = await registry.create()

        peer_a = await registry.join(room.room_id, "host", DummyWriter())
        peer_b = await registry.join(room.room_id, "support", DummyWriter())

        self.assertNotEqual(peer_a.peer_id, peer_b.peer_id)
        with self.assertRaises(ValueError):
            await registry.join(room.room_id, "support", DummyWriter())

    async def test_empty_room_is_removed_after_last_peer_leaves(self):
        registry = RoomRegistry()
        room = await registry.create()
        peer = await registry.join(room.room_id, "host", DummyWriter())

        await registry.leave(room.room_id, peer.peer_id)
        stats = await registry.stats()

        self.assertEqual(stats["rooms"], 0)


class CorsTests(unittest.TestCase):
    def test_cors_allows_mobile_wrapper_api_calls(self):
        self.assertEqual(CORS_HEADERS["Access-Control-Allow-Origin"], "*")
        self.assertIn("POST", CORS_HEADERS["Access-Control-Allow-Methods"])
        self.assertIn("OPTIONS", CORS_HEADERS["Access-Control-Allow-Methods"])


if __name__ == "__main__":
    unittest.main()
