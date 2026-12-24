import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from threading import Barrier, Event
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "openai-personal"))
import server


class BridgeTests(unittest.TestCase):
    def test_four_parallel_calls_return_their_own_results(self):
        started = Barrier(4, timeout=5)

        def fake_api(path, key, payload):
            self.assertEqual(path, "/responses")
            self.assertFalse(payload["store"])
            started.wait()
            return {"id": "resp-" + payload["input"], "model": payload["model"], "status": "completed",
                    "reasoning": payload["reasoning"],
                    "output": [{"role": "assistant", "type": "message", "content": [
                        {"type": "output_text", "text": payload["input"]}]}]}

        cases = [
            ({}, "gpt-6.3-astra", "max"),
            ({"model": "gpt-6.2-sol", "effort": "high"}, "gpt-6.2-sol", "high"),
            ({"model": "gpt-6.1-terra", "effort": "medium"}, "gpt-6.1-terra", "medium"),
            ({"model": "gpt-6-luna", "effort": "low"}, "gpt-6-luna", "low"),
        ]
        with patch.object(server, "require_key", return_value="synthetic-key"), \
                patch.object(server, "api_request", side_effect=fake_api), ThreadPoolExecutor(max_workers=4) as pool:
            calls = [pool.submit(server.ask, f"window-{i}", **options)
                     for i, (options, _, _) in enumerate(cases)]
            results = [call.result(timeout=6) for call in calls]
        for i, (result, (_, model, effort)) in enumerate(zip(results, cases)):
            with self.subTest(model=model, effort=effort):
                self.assertEqual(result["state"], "completed")
                self.assertEqual(result["answer"], f"window-{i}")
                self.assertEqual(result["response_id"], f"resp-window-{i}")
                self.assertEqual(result["model"], model)
                self.assertEqual(result["requested_effort"], effort)
                self.assertEqual(result["effort"], effort)

    def test_disconnect_drops_waiting_calls(self):
        active = Event()
        release = Event()
        calls = []

        class SingleWorker(ThreadPoolExecutor):
            def __init__(self, max_workers):
                super().__init__(max_workers=1)

            def shutdown(self, wait=True, *, cancel_futures=False):
                super().shutdown(wait=False, cancel_futures=cancel_futures)
                release.set()
                super().shutdown(wait=wait)

        def messages():
            yield json.dumps({"method": "tools/call", "id": 1})
            self.assertTrue(active.wait(5))
            yield json.dumps({"method": "tools/call", "id": 2})

        def reply(message):
            calls.append(message["id"])
            active.set()
            release.wait(5)

        with patch.object(server.sys, "stdin", messages()), patch.object(server, "reply", side_effect=reply), \
                patch.object(server, "ThreadPoolExecutor", SingleWorker):
            server.main()
        self.assertEqual(calls, [1])

    def test_default_request_uses_astra_and_max(self):
        with patch.object(server, "require_key", return_value="synthetic-key"), \
                patch.object(server, "api_request", return_value={"status": "completed"}) as request:
            server.ask("test")
            payload = request.call_args.args[2]
        self.assertEqual(payload["model"], "gpt-6.3-astra")
        self.assertEqual(payload["reasoning"], {"effort": "max"})

    def test_alternate_model_without_effort_uses_its_api_default(self):
        with patch.object(server, "require_key", return_value="synthetic-key"), \
                patch.object(server, "api_request", return_value={
                    "model": "gpt-6.2-sol",
                    "reasoning": {"effort": "medium"},
                    "status": "completed",
                }) as request:
            result = server.ask("test", model="gpt-6.2-sol")

        payload = request.call_args.args[2]
        self.assertEqual(payload["model"], "gpt-6.2-sol")
        self.assertNotIn("reasoning", payload)
        self.assertIsNone(result["requested_effort"])
        self.assertEqual(result["effort"], "medium")

    def test_missing_key_does_not_make_a_request(self):
        with patch.object(server, "project_key", return_value=None), patch.object(server, "api_request") as request:
            with self.assertRaises(server.ApiError) as raised:
                server.ask("test")
            self.assertEqual(raised.exception.code, "NEEDS_KEY")
        request.assert_not_called()

    def test_redirects_are_rejected(self):
        redirect = server.NoRedirect().redirect_request(None, io.BytesIO(), 302, "", {}, "https://example.invalid")
        self.assertIsNone(redirect)


if __name__ == "__main__":
    unittest.main()
