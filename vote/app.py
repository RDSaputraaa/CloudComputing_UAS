import json
import logging
import os
import secrets
import socket

from flask import Flask, g, jsonify, make_response, render_template, request
from redis import Redis
from redis.exceptions import RedisError

VOTE_TITLE = os.getenv("VOTE_TITLE", "Cloud Computing Poll")
OPTION_A = os.getenv("OPTION_A", "Kubernetes")
OPTION_B = os.getenv("OPTION_B", "Docker Swarm")
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

app = Flask(__name__)

gunicorn_error_logger = logging.getLogger("gunicorn.error")
app.logger.handlers.extend(gunicorn_error_logger.handlers)
app.logger.setLevel(logging.INFO)


def get_redis():
    """Return a request-scoped Redis client."""
    if not hasattr(g, "redis"):
        g.redis = Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            socket_timeout=5,
            socket_connect_timeout=5,
        )
    return g.redis


@app.route("/health", methods=["GET"])
def health():
    """Healthcheck endpoint verifying Redis queue connectivity."""
    hostname = socket.gethostname()
    try:
        get_redis().ping()
        return jsonify(
            {
                "status": "healthy",
                "service": "vote",
                "redis": "connected",
                "hostname": hostname,
            }
        ), 200
    except RedisError as exc:
        app.logger.error("Healthcheck failed: %s", exc)
        return jsonify(
            {
                "status": "unhealthy",
                "service": "vote",
                "redis": "disconnected",
                "hostname": hostname,
            }
        ), 503


@app.route("/api/config", methods=["GET"])
def get_config():
    """Expose active poll configuration for downstream services."""
    return jsonify(
        {
            "title": VOTE_TITLE,
            "option_a": OPTION_A,
            "option_b": OPTION_B,
        }
    ), 200


@app.route("/", methods=["POST", "GET"])
def index():
    """Render voting page and enqueue valid votes to Redis."""
    hostname = socket.gethostname()
    voter_id = request.cookies.get("voter_id")
    if not voter_id:
        voter_id = secrets.token_hex(8)

    vote = None
    error_message = None
    status_code = 200

    if request.method == "POST":
        raw_vote = (request.form.get("vote") or "").strip().lower()
        if raw_vote not in ("a", "b"):
            error_message = "Pilihan tidak valid. Silakan pilih salah satu opsi."
            status_code = 400
        else:
            try:
                redis_client = get_redis()
                vote = raw_vote
                app.logger.info("Received vote for %s from %s", vote, voter_id)
                payload = json.dumps({"voter_id": voter_id, "vote": vote})
                redis_client.rpush("votes", payload)
            except RedisError as exc:
                app.logger.error("Failed to push vote to Redis: %s", exc)
                vote = None
                error_message = "Layanan antrean suara sedang tidak tersedia. Coba lagi."
                status_code = 503

    resp = make_response(
        render_template(
            "index.html",
            vote_title=VOTE_TITLE,
            option_a=OPTION_A,
            option_b=OPTION_B,
            hostname=hostname,
            vote=vote,
            error_message=error_message,
        ),
        status_code,
    )
    resp.set_cookie("voter_id", voter_id, httponly=True, samesite="Lax")
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80, debug=True, threaded=True)
