#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
worker.py -- proses node pemroses inferensi untuk Topik C.7.

Atribusi Akademik:
Diadaptasi dari kode acuan praktikum `code/ZMQ/batching_inferensi/worker.py`.
Ekstensi yang ditambahkan kelompok:
1. Dukungan `--log-csv <path>` untuk mencatat metrik per-batch ke CSV guna
   membuktikan pemerataan beban antar-worker secara kuantitatif.
2. Opsi `--rcvhwm` untuk membatasi antrean penerima ZeroMQ PULL.
3. Mode model tambahan `--model sklearn-mlp` (MLPClassifier pada `load_digits()`
   dengan `random_state=42`) sebagai beban kerja ML yang lebih komputasional.
4. Kompatibilitas envelope `{batch_id, items}` untuk mendukung pelacakan retry.
"""

import argparse
import csv
import os
import pickle
import time

import zmq


def load_sklearn_model(model_name):
    """Latih model scikit-learn pada train split load_digits() (random_state=42)."""
    try:
        from sklearn.datasets import load_digits
        from sklearn.model_selection import train_test_split
        from sklearn.linear_model import LogisticRegression
        from sklearn.neural_network import MLPClassifier
    except ImportError as exc:
        raise RuntimeError(
            "--model sklearn-digits / sklearn-mlp membutuhkan paket 'scikit-learn'. "
            "Pasang dengan: pip install scikit-learn"
        ) from exc

    digits = load_digits()
    x_train, _, y_train, _ = train_test_split(
        digits.data, digits.target, test_size=0.2, random_state=42
    )
    if model_name == "sklearn-mlp":
        model = MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=300, random_state=42)
    else:
        model = LogisticRegression(max_iter=2000, random_state=42)
    model.fit(x_train, y_train)
    print(f"[worker] model {model_name} selesai dilatih (random_state=42)", flush=True)
    return model


def process_batch_synthetic(items, fixed_cost_ms, per_item_cost_ms):
    """Workload sintetik deterministik: 1x fixed cost per batch + per-item cost."""
    if fixed_cost_ms > 0:
        time.sleep(fixed_cost_ms / 1000.0)
    results = []
    for it in items:
        if per_item_cost_ms > 0:
            time.sleep(per_item_cost_ms / 1000.0)
        value = it["item"]
        try:
            res = value * 2
        except TypeError:
            res = value
        results.append({"request_id": it["request_id"], "result": res})
    return results


def process_batch_sklearn(items, model):
    """Workload ML nyata: satu panggilan model.predict() untuk seluruh batch."""
    import numpy as np

    x = np.array([it["item"] for it in items])
    preds = model.predict(x)
    return [
        {"request_id": it["request_id"], "result": int(pred)}
        for it, pred in zip(items, preds)
    ]


def open_csv_logger(csv_path):
    parent = os.path.dirname(os.path.abspath(csv_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    fh = open(csv_path, "w", newline="", encoding="utf-8")
    writer = csv.writer(fh)
    writer.writerow([
        "timestamp",
        "worker_id",
        "batch_id",
        "batch_size",
        "elapsed_ms",
        "total_batches",
        "total_items",
    ])
    fh.flush()
    return fh, writer


def main():
    parser = argparse.ArgumentParser(description="Worker inferensi (node pemroses) -- Topik C.7")
    parser.add_argument("--task-port", default="tcp://127.0.0.1:7510")
    parser.add_argument("--result-port", default="tcp://127.0.0.1:7511")
    parser.add_argument("--fixed-cost-ms", type=float, default=20.0)
    parser.add_argument("--per-item-cost-ms", type=float, default=2.0)
    parser.add_argument(
        "--model",
        choices=["synthetic", "sklearn-digits", "sklearn-mlp"],
        default="synthetic",
    )
    parser.add_argument("--worker-id", default=None)
    parser.add_argument("--rcvhwm", type=int, default=0, help="ZMQ_RCVHWM (>0 untuk batasi antrean masuk)")
    parser.add_argument("--log-csv", default=None, help="Path file CSV untuk mencatat batch per worker")
    args = parser.parse_args()

    worker_id = args.worker_id or f"pid{os.getpid()}"

    model = None
    if args.model in ("sklearn-digits", "sklearn-mlp"):
        model = load_sklearn_model(args.model)

    csv_fh, csv_writer = (None, None)
    if args.log_csv:
        csv_fh, csv_writer = open_csv_logger(args.log_csv)

    context = zmq.Context()
    pull_socket = context.socket(zmq.PULL)
    if args.rcvhwm > 0:
        pull_socket.setsockopt(zmq.RCVHWM, args.rcvhwm)
    pull_socket.connect(args.task_port)

    push_socket = context.socket(zmq.PUSH)
    push_socket.connect(args.result_port)

    print(
        f"[worker {worker_id}] siap. task={args.task_port} result={args.result_port} "
        f"model={args.model} rcvhwm={args.rcvhwm or 'default'} log_csv={args.log_csv}",
        flush=True,
    )

    batches_done = 0
    items_done = 0
    try:
        while True:
            msg = pull_socket.recv()
            payload = pickle.loads(msg)
            if isinstance(payload, dict):
                batch_id = payload.get("batch_id", "")
                batch = payload["items"]
            else:
                batch_id = ""
                batch = payload

            t0 = time.time()
            if args.model in ("sklearn-digits", "sklearn-mlp"):
                results = process_batch_sklearn(batch, model)
            else:
                results = process_batch_synthetic(batch, args.fixed_cost_ms, args.per_item_cost_ms)
            elapsed_ms = (time.time() - t0) * 1000

            batches_done += 1
            items_done += len(batch)
            print(
                f"[worker {worker_id}] batch #{batches_done} ({len(batch)} item) "
                f"selesai dalam {elapsed_ms:.1f}ms | total_batch={batches_done} total_item={items_done}",
                flush=True,
            )

            if csv_writer is not None:
                csv_writer.writerow([
                    f"{time.time():.6f}",
                    worker_id,
                    batch_id,
                    len(batch),
                    f"{elapsed_ms:.3f}",
                    batches_done,
                    items_done,
                ])
                csv_fh.flush()

            if isinstance(payload, dict):
                reply = {"batch_id": batch_id, "worker_id": worker_id, "results": results}
            else:
                reply = results
            push_socket.send(pickle.dumps(reply))
    finally:
        if csv_fh is not None:
            csv_fh.close()


if __name__ == "__main__":
    main()
