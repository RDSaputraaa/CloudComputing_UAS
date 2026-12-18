import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

from redis.exceptions import RedisError

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import app as vote_app  # noqa: E402


class VoteAppTestCase(unittest.TestCase):
    def setUp(self):
        vote_app.app.config["TESTING"] = True
        self.client = vote_app.app.test_client()

    def test_get_index_renders_poll_and_sets_voter_cookie(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn(vote_app.VOTE_TITLE, body)
        self.assertIn(vote_app.OPTION_A, body)
        self.assertIn(vote_app.OPTION_B, body)
        self.assertIn("Set-Cookie", resp.headers)
        self.assertIn("voter_id=", resp.headers["Set-Cookie"])

    def test_get_config_returns_poll_metadata(self):
        resp = self.client.get("/api/config")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["title"], vote_app.VOTE_TITLE)
        self.assertEqual(data["option_a"], vote_app.OPTION_A)
        self.assertEqual(data["option_b"], vote_app.OPTION_B)

    def test_health_returns_200_when_redis_is_connected(self):
        mock_redis = MagicMock()
        mock_redis.ping.return_value = True
        with patch.object(vote_app, "get_redis", return_value=mock_redis):
            resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["redis"], "connected")

    def test_health_returns_503_when_redis_fails(self):
        mock_redis = MagicMock()
        mock_redis.ping.side_effect = RedisError("connection refused")
        with patch.object(vote_app, "get_redis", return_value=mock_redis):
            resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 503)
        data = resp.get_json()
        self.assertEqual(data["status"], "unhealthy")
        self.assertEqual(data["redis"], "disconnected")

    def test_post_valid_vote_pushes_payload_to_redis(self):
        mock_redis = MagicMock()
        self.client.set_cookie("voter_id", "voter-123")
        with patch.object(vote_app, "get_redis", return_value=mock_redis):
            resp = self.client.post("/", data={"vote": "A"})

        self.assertEqual(resp.status_code, 200)
        mock_redis.rpush.assert_called_once()
        queue_name, raw_payload = mock_redis.rpush.call_args[0]
        self.assertEqual(queue_name, "votes")
        self.assertEqual(json.loads(raw_payload), {"voter_id": "voter-123", "vote": "a"})
        self.assertIn(vote_app.OPTION_A, resp.get_data(as_text=True))

    def test_post_invalid_vote_returns_400_without_pushing(self):
        mock_redis = MagicMock()
        with patch.object(vote_app, "get_redis", return_value=mock_redis):
            resp = self.client.post("/", data={"vote": "invalid"})

        self.assertEqual(resp.status_code, 400)
        mock_redis.rpush.assert_not_called()
        self.assertIn("Pilihan tidak valid", resp.get_data(as_text=True))

    def test_post_redis_error_returns_503(self):
        mock_redis = MagicMock()
        mock_redis.rpush.side_effect = RedisError("timeout")
        with patch.object(vote_app, "get_redis", return_value=mock_redis):
            resp = self.client.post("/", data={"vote": "b"})

        self.assertEqual(resp.status_code, 503)
        self.assertIn("Layanan antrean suara sedang tidak tersedia", resp.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
