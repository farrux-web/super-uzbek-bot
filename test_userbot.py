import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import userbot


class FakeClient:
    def __init__(self, destination_messages=None):
        self.calls = []
        self.next_id = 1000
        self.destination_messages = destination_messages or []

    async def iter_messages(self, entity, **kwargs):
        for message in self.destination_messages:
            yield message

    async def send_file(self, entity, file, **kwargs):
        self.calls.append(("file", entity, file, kwargs))
        self.next_id += 1
        return SimpleNamespace(id=self.next_id)

    async def send_message(self, entity, message, **kwargs):
        self.calls.append(("message", entity, message, kwargs))
        self.next_id += 1
        return SimpleNamespace(id=self.next_id)


class ReplyForwardingTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        userbot.DEST_CHANNEL = "@test_destination"
        userbot.SOURCE_CHAT_ID = 123
        userbot.SENT_POSTS.clear()
        userbot.POST_MAP.clear()
        userbot.REPLY_SCAN_CACHE.clear()
        userbot.REPLY_SCAN_COMPLETED = False
        userbot.LAST_SOURCE_ID = 0
        userbot.PROCESS_LOCK = asyncio.Lock()

    async def test_reply_posts_and_albums_are_forwarded(self):
        client = FakeClient()
        userbot.POST_MAP[userbot.build_unique_id(123, 10)] = 900

        voice_reply = SimpleNamespace(
            id=11,
            media=object(),
            message="Nexia 2 sotildi. Tabriklaymiz.",
            reply_to=SimpleNamespace(reply_to_msg_id=10),
        )
        standalone_reply = SimpleNamespace(
            id=12,
            media=None,
            message="Kobalt sotildi.",
            reply_to=SimpleNamespace(reply_to_msg_id=999),
        )
        album_reply = [
            SimpleNamespace(
                id=13,
                media=object(),
                message="Album reply",
                reply_to=SimpleNamespace(reply_to_msg_id=10),
            ),
            SimpleNamespace(
                id=14,
                media=object(),
                message="",
                reply_to=SimpleNamespace(reply_to_msg_id=10),
            ),
        ]

        with patch.object(userbot, "save_state"), patch.object(
            userbot, "save_many_to_history"
        ):
            self.assertTrue(
                await userbot.process_single_message(client, 123, voice_reply)
            )
            self.assertEqual(client.calls[-1][0], "file")
            self.assertEqual(client.calls[-1][3]["reply_to"], 900)
            self.assertTrue(
                client.calls[-1][3]["caption"].startswith("Nexia 2 sotildi")
            )

            self.assertTrue(
                await userbot.process_single_message(client, 123, standalone_reply)
            )
            self.assertEqual(client.calls[-1][0], "message")
            self.assertIsNone(client.calls[-1][3]["reply_to"])

            self.assertTrue(
                await userbot.process_album_messages(client, 123, album_reply)
            )
            self.assertEqual(client.calls[-1][0], "file")
            self.assertEqual(client.calls[-1][3]["reply_to"], 900)

    async def test_missing_mapping_is_recovered_from_destination_marker(self):
        original_id = userbot.build_unique_id(123, 20)
        marker = userbot.encode_marker(123, [20])
        destination_original = SimpleNamespace(
            id=901,
            message=userbot.attach_marker("Original post", marker, userbot.MAX_TEXT_LENGTH),
        )
        client = FakeClient([destination_original])
        reply = SimpleNamespace(
            id=21,
            media=None,
            message="Reply post",
            reply_to=SimpleNamespace(reply_to_msg_id=20),
        )

        with patch.object(userbot, "save_state"), patch.object(
            userbot, "save_many_to_history"
        ):
            self.assertTrue(await userbot.process_single_message(client, 123, reply))

        self.assertEqual(userbot.POST_MAP[original_id], 901)
        self.assertEqual(client.calls[-1][3]["reply_to"], 901)

    async def test_missing_mapping_scan_runs_only_once(self):
        client = FakeClient([])
        first_reply = SimpleNamespace(
            id=30,
            media=None,
            message="First reply",
            reply_to=SimpleNamespace(reply_to_msg_id=300),
        )
        second_reply = SimpleNamespace(
            id=31,
            media=None,
            message="Second reply",
            reply_to=SimpleNamespace(reply_to_msg_id=301),
        )

        with patch.object(userbot, "save_state"), patch.object(
            userbot, "save_many_to_history"
        ), patch.object(client, "iter_messages", wraps=client.iter_messages) as scan:
            await userbot.process_single_message(client, 123, first_reply)
            await userbot.process_single_message(client, 123, second_reply)

        self.assertEqual(scan.call_count, 1)


class StartupBacklogTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_post_during_startup_does_not_skip_backlog(self):
        def post(post_id):
            return SimpleNamespace(
                id=post_id, media=None, message=f"post {post_id}", reply_to=None, grouped_id=None
            )

        source = [post(11), post(12), post(13)]

        class FakeTelegram(FakeClient):
            def __init__(self):
                super().__init__()
                self.handlers = []
                self.failed = False

            def on(self, event):
                return lambda handler: self.handlers.append(handler) or handler

            async def get_entity(self, ref):
                return ref

            async def iter_messages(self, entity, min_id=0, reverse=False, limit=None):
                if entity == userbot.DEST_CHANNEL:
                    return
                found = [m for m in source if m.id > min_id]
                for message in found if reverse else found[::-1]:
                    yield message

            async def send_message(self, entity, message, **kwargs):
                if not self.calls and len(source) == 3:
                    source.append(post(14))
                    event = SimpleNamespace(client=self, chat_id=123, message=source[-1])
                    self.live = asyncio.create_task(self.handlers[1](event))
                    await asyncio.sleep(0)
                elif len(self.calls) == 1 and not self.failed:
                    self.failed = True
                    raise asyncio.CancelledError
                return await super().send_message(entity, message, **kwargs)

            async def run_until_disconnected(self):
                return

            async def disconnect(self):
                return

        client = FakeTelegram()
        userbot.SENT_POSTS.clear()
        userbot.POST_MAP.clear()
        userbot.LAST_SOURCE_ID = 10
        userbot.PROCESS_LOCK = asyncio.Lock()
        userbot.SYNC_LOCK = asyncio.Lock()

        async def connected(_client):
            return

        with (
            patch.object(userbot, "TelegramClient", lambda *args: client),
            patch.object(userbot, "TELETHON_SESSION", None),
            patch.object(userbot, "require_env", lambda: (1, "x", "@source", "@dest")),
            patch.object(userbot, "start_telegram_client", connected),
            patch.object(userbot, "get_peer_id", lambda entity: 123),
            patch.object(userbot, "START_FROM_SOURCE_ID", 0),
            patch.object(userbot, "save_state"),
            patch.object(userbot, "save_many_to_history"),
            patch.object(userbot, "save_to_history"),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await userbot.run_userbot_once(None)
            await client.live
            with self.assertRaises(RuntimeError):
                await userbot.run_userbot_once(None)

        sent = [userbot.strip_markers(call[2]) for call in client.calls]
        self.assertEqual(sent, ["post 11", "post 12", "post 13", "post 14"])


if __name__ == "__main__":
    unittest.main()
