import unittest

from video_task_reconcile import FakeTransport, poll_video, submit_video


class VideoTaskTests(unittest.TestCase):
    def test_same_idempotency_key_reuses_fixture_task(self):
        transport = FakeTransport()
        first = submit_video("prompt", "MiniMax-H3", transport, "same-key")
        second = submit_video("prompt", "MiniMax-H3", transport, "same-key")
        self.assertEqual(first.task_id, second.task_id)
        self.assertEqual([method for method, _ in transport.calls], ["POST", "POST"])

    def test_polling_returns_terminal_state_without_sleeping(self):
        transport = FakeTransport(["queued", "processing", "completed"])
        task = poll_video("video-fixture-1", transport, sleep=lambda _: None)
        self.assertEqual(task.status, "completed")
        self.assertEqual(sum(method == "GET" for method, _ in transport.calls), 3)

    def test_failed_terminal_state_is_not_reported_as_success(self):
        transport = FakeTransport(["queued", "failed"])
        task = poll_video("video-fixture-1", transport, sleep=lambda _: None)
        self.assertEqual(task.status, "failed")

    def test_timeout_keeps_unknown_final_state_open(self):
        transport = FakeTransport(["queued"])
        with self.assertRaises(TimeoutError):
            poll_video("video-fixture-1", transport, sleep=lambda _: None, max_attempts=2)


if __name__ == "__main__":
    unittest.main()
