#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
front_door.py -- HTTP front door + ZMQ batcher untuk Topik C.7.

Atribusi Akademik:
Diadaptasi dari kode acuan praktikum `code/ZMQ/batching_inferensi/front_door.py`.
Ekstensi yang ditambahkan kelompok:
1. Pelacakan metrik `items_sent`, `avg_batch_size`, `retries_triggered`, `timeouts`,
   dan `requests_completed` pada `GET /stats`.
2. Endpoint kontrol `POST /stats/reset` dan `POST /config` untuk mengubah
   `batch_size`, `batch_timeout_ms`, serta parameter retry tanpa restart proses.
3. Opsi kendali ZeroMQ (`--sndhwm`, `--immediate`) dan *in-flight retry*
   (`--retry-timeout-ms`, `--max-retries`).
4. Mode model tambahan `--model sklearn-mlp` (memakai dataset `load_digits()`).
"""

import argparse
import logging
import pickle
import threading
import time
import uuid
from queue import Queue, Empty, Full

import zmq
from flask import Flask, request, jsonify

app = Flask(__name__)

# --- State global yang diakses multi-thread ---
pending = []  # list of dict: {request_id, item, arrival_time}
pending_lock = threading.Lock()

waiters = {}  # request_id -> Queue(maxsize=1)
waiters_lock = threading.Lock()

in_flight = {}  # batch_id -> {items, sent_at, attempts}
in_flight_lock = threading.Lock()

stats_lock = threading.Lock()
stats_state = {
    "batches_sent": 0,
    "items_sent": 0,
    "retries_triggered": 0,
    "timeouts": 0,
    "requests_completed": 0,
}

config_lock = threading.Lock()
live_config = {
    "batch_size": 8,
    "batch_timeout_ms": 50.0,
    "retry_timeout_ms": 0.0,
    "max_retries": 0,
}

push_lock = threading.Lock()
ARGS = None
SKLEARN_TEST_SAMPLES = None


def load_sklearn_test_samples():
    """Muat dataset digits dan siapkan 10 sample TEST nyata (random_state=42)."""
    try:
        from sklearn.datasets import load_digits
        from sklearn.model_selection import train_test_split
    except ImportError as exc:
        raise RuntimeError(
            "--model sklearn-digits / sklearn-mlp membutuhkan paket 'scikit-learn'. "
            "Pasang dengan: pip install scikit-learn"
        ) from exc

    digits = load_digits()
    _, x_test, _, y_test = train_test_split(
        digits.data, digits.target, test_size=0.2, random_state=42
    )
    n = min(10, len(x_test))
    samples = [x_test[i].tolist() for i in range(n)]
    labels = [int(y_test[i]) for i in range(n)]
    print(
        f"[front_door] mode {ARGS.model}: {n} sample test dimuat, label asli = {labels}",
        flush=True,
    )
    return samples


def get_config_snapshot():
    with config_lock:
        return dict(live_config)


def send_batch(push_socket, batch_id, to_send):
    envelope = {"batch_id": batch_id, "items": to_send}
    payload = pickle.dumps(envelope)
    with push_lock:
        push_socket.send(payload)


def batcher_loop(push_socket):
    """Thread latar belakang: kumpulkan item hingga batch_size atau batch_timeout_ms."""
    while True:
        time.sleep(0.002)
        cfg = get_config_snapshot()
        batch_size = cfg["batch_size"]
        batch_timeout_s = cfg["batch_timeout_ms"] / 1000.0
        retry_enabled = cfg["retry_timeout_ms"] > 0 and cfg["max_retries"] > 0

        with pending_lock:
            if not pending:
                continue
            oldest_age = time.time() - pending[0]["arrival_time"]
            if len(pending) >= batch_size or oldest_age >= batch_timeout_s:
                batch = pending[:batch_size]
                del pending[:batch_size]
            else:
                continue

        batch_id = str(uuid.uuid4())
        to_send = [{"request_id": it["request_id"], "item": it["item"]} for it in batch]

        if retry_enabled:
            with in_flight_lock:
                in_flight[batch_id] = {
                    "items": to_send,
                    "sent_at": time.time(),
                    "attempts": 0,
                }

        send_batch(push_socket, batch_id, to_send)

        with stats_lock:
            stats_state["batches_sent"] += 1
            stats_state["items_sent"] += len(batch)
            n = stats_state["batches_sent"]

        wait_ms = [(time.time() - it["arrival_time"]) * 1000 for it in batch]
        print(
            f"[front_door] batch #{n} ({batch_id[:8]}) terkirim: {len(batch)} item, "
            f"wait_ms min={min(wait_ms):.1f} max={max(wait_ms):.1f}",
            flush=True,
        )


def retry_monitor_loop(push_socket):
    """Thread latar belakang opsional: kirim ulang batch yang belum kembali."""
    while True:
        time.sleep(0.020)
        cfg = get_config_snapshot()
        retry_timeout_s = cfg["retry_timeout_ms"] / 1000.0
        max_retries = cfg["max_retries"]
        if retry_timeout_s <= 0 or max_retries <= 0:
            continue

        now = time.time()
        to_retry = []
        expired_ids = []

        with in_flight_lock:
            for bid, entry in in_flight.items():
                if now - entry["sent_at"] >= retry_timeout_s:
                    if entry["attempts"] < max_retries:
                        entry["attempts"] += 1
                        entry["sent_at"] = now
                        to_retry.append((bid, entry["items"], entry["attempts"]))
                    else:
                        expired_ids.append(bid)
            for bid in expired_ids:
                in_flight.pop(bid, None)

        for bid, items, attempt in to_retry:
            send_batch(push_socket, bid, items)
            with stats_lock:
                stats_state["retries_triggered"] += 1
            print(
                f"[front_door] RETRY batch {bid[:8]} percobaan #{attempt} ({len(items)} item)",
                flush=True,
            )


def result_collector_loop(pull_socket):
    """Thread latar belakang: terima hasil dari worker dan teruskan ke waiters."""
    while True:
        msg = pull_socket.recv()
        data = pickle.loads(msg)

        if isinstance(data, dict):
            batch_id = data.get("batch_id")
            results = data.get("results", [])
            if batch_id is not None:
                with in_flight_lock:
                    in_flight.pop(batch_id, None)
        else:
            results = data

        for r in results:
            rid = r["request_id"]
            with waiters_lock:
                q = waiters.get(rid)
            if q is not None:
                try:
                    q.put_nowait(r["result"])
                except Full:
                    pass


@app.route("/predict", methods=["POST"])
def predict():
    body = request.get_json(force=True, silent=True) or {}
    if "item" not in body:
        return jsonify({"error": "field 'item' wajib ada di body JSON"}), 400

    raw_item = body["item"]
    if ARGS.model in ("sklearn-digits", "sklearn-mlp"):
        try:
            idx = int(raw_item)
        except (TypeError, ValueError):
            return jsonify({"error": "untuk model sklearn, 'item' harus index integer"}), 400
        if not (0 <= idx < len(SKLEARN_TEST_SAMPLES)):
            return jsonify({"error": f"'item' harus 0..{len(SKLEARN_TEST_SAMPLES) - 1}"}), 400
        item_to_send = SKLEARN_TEST_SAMPLES[idx]
    else:
        item_to_send = raw_item

    request_id = str(uuid.uuid4())
    result_q = Queue(maxsize=1)
    with waiters_lock:
        waiters[request_id] = result_q
    with pending_lock:
        pending.append({
            "request_id": request_id,
            "item": item_to_send,
            "arrival_time": time.time(),
        })

    try:
        result = result_q.get(timeout=ARGS.request_timeout_s)
    except Empty:
        with waiters_lock:
            waiters.pop(request_id, None)
        with stats_lock:
            stats_state["timeouts"] += 1
        return jsonify({
            "error": f"timeout {ARGS.request_timeout_s}s menunggu hasil dari worker"
        }), 504

    with waiters_lock:
        waiters.pop(request_id, None)
    with stats_lock:
        stats_state["requests_completed"] += 1
    return jsonify({"request_id": request_id, "result": result})


@app.route("/stats", methods=["GET"])
def stats():
    with stats_lock:
        st = dict(stats_state)
    with pending_lock:
        pend = len(pending)
    with in_flight_lock:
        inflight = len(in_flight)

    avg_bs = (st["items_sent"] / st["batches_sent"]) if st["batches_sent"] > 0 else 0.0
    st["avg_batch_size"] = round(avg_bs, 3)
    st["pending_in_queue"] = pend
    st["in_flight_batches"] = inflight
    st["config"] = get_config_snapshot()
    return jsonify(st)


@app.route("/stats/reset", methods=["POST"])
def stats_reset():
    with stats_lock:
        for k in stats_state:
            stats_state[k] = 0
    with in_flight_lock:
        in_flight.clear()
    return jsonify({"status": "ok"})


@app.route("/config", methods=["GET", "POST"])
def config_endpoint():
    if request.method == "GET":
        return jsonify(get_config_snapshot())

    body = request.get_json(force=True, silent=True) or {}
    with config_lock:
        if "batch_size" in body:
            bs = int(body["batch_size"])
            if bs < 1:
                return jsonify({"error": "batch_size harus >= 1"}), 400
            live_config["batch_size"] = bs
        if "batch_timeout_ms" in body:
            bt = float(body["batch_timeout_ms"])
            if bt < 0:
                return jsonify({"error": "batch_timeout_ms harus >= 0"}), 400
            live_config["batch_timeout_ms"] = bt
        if "retry_timeout_ms" in body:
            rt = float(body["retry_timeout_ms"])
            if rt < 0:
                return jsonify({"error": "retry_timeout_ms harus >= 0"}), 400
            live_config["retry_timeout_ms"] = rt
        if "max_retries" in body:
            mr = int(body["max_retries"])
            if mr < 0:
                return jsonify({"error": "max_retries harus >= 0"}), 400
            live_config["max_retries"] = mr
        updated = dict(live_config)

    print(f"[front_door] config diperbarui: {updated}", flush=True)
    return jsonify(updated)


def main():
    global ARGS, SKLEARN_TEST_SAMPLES
    parser = argparse.ArgumentParser(
        description="Front door: HTTP (Flask) + batcher ZMQ untuk Topik C.7"
    )
    parser.add_argument("--http-port", type=int, default=7501)
    parser.add_argument("--task-port", type=int, default=7510)
    parser.add_argument("--result-port", type=int, default=7511)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--batch-timeout-ms", type=float, default=50.0)
    parser.add_argument("--request-timeout-s", type=float, default=10.0)
    parser.add_argument(
        "--model",
        choices=["synthetic", "sklearn-digits", "sklearn-mlp"],
        default="synthetic",
    )
    parser.add_argument("--bind-host", default="*")
    parser.add_argument("--sndhwm", type=int, default=0, help="ZMQ_SNDHWM (>0 untuk batasi pre-fetching)")
    parser.add_argument("--immediate", action="store_true", help="Aktifkan ZMQ_IMMEDIATE=1")
    parser.add_argument("--retry-timeout-ms", type=float, default=0.0, help=">0 untuk aktifkan retry batch")
    parser.add_argument("--max-retries", type=int, default=0)
    parser.add_argument("--verbose-http", action="store_true", help="Tampilkan log akses HTTP Werkzeug")
    ARGS = parser.parse_args()

    with config_lock:
        live_config["batch_size"] = ARGS.batch_size
        live_config["batch_timeout_ms"] = ARGS.batch_timeout_ms
        live_config["retry_timeout_ms"] = ARGS.retry_timeout_ms
        live_config["max_retries"] = ARGS.max_retries

    if ARGS.model in ("sklearn-digits", "sklearn-mlp"):
        SKLEARN_TEST_SAMPLES = load_sklearn_test_samples()

    if not ARGS.verbose_http:
        logging.getLogger("werkzeug").setLevel(logging.WARNING)

    context = zmq.Context()
    push_socket = context.socket(zmq.PUSH)
    if ARGS.sndhwm > 0:
        push_socket.setsockopt(zmq.SNDHWM, ARGS.sndhwm)
    if ARGS.immediate:
        push_socket.setsockopt(zmq.IMMEDIATE, 1)
    push_socket.bind(f"tcp://{ARGS.bind_host}:{ARGS.task_port}")

    pull_socket = context.socket(zmq.PULL)
    pull_socket.bind(f"tcp://{ARGS.bind_host}:{ARGS.result_port}")

    threading.Thread(target=batcher_loop, args=(push_socket,), daemon=True).start()
    threading.Thread(target=result_collector_loop, args=(pull_socket,), daemon=True).start()
    threading.Thread(target=retry_monitor_loop, args=(push_socket,), daemon=True).start()

    print(
        f"[front_door] HTTP :{ARGS.http_port} | ZMQ PUSH={ARGS.task_port} PULL={ARGS.result_port} "
        f"| batch_size={ARGS.batch_size} timeout_ms={ARGS.batch_timeout_ms} model={ARGS.model} "
        f"sndhwm={ARGS.sndhwm or 'default'} immediate={ARGS.immediate} "
        f"retry_ms={ARGS.retry_timeout_ms} max_retries={ARGS.max_retries}",
        flush=True,
    )
    app.run(host="0.0.0.0", port=ARGS.http_port, threaded=True)


if __name__ == "__main__":
    main()
