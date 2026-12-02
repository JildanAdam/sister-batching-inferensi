#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bench_client.py -- klien benchmark HTTP dengan pencatatan CSV untuk Topik C.7.

Atribusi Akademik:
Diadaptasi dari kode acuan praktikum `code/ZMQ/batching_inferensi/bench_client.py`.
Ekstensi yang ditambahkan kelompok:
1. Pencatatan metrik per-request ke file CSV (`--csv-out`) berisi
   `request_idx, send_ts, recv_ts, latency_ms, status_code, ok, error`.
2. Fungsi modular `run_benchmark(...)` agar dapat diimpor oleh `run_experiments.py`.
3. Opsi `--fetch-stats` / `--stats-url` untuk mengambil statistik server (`avg_batch_size`,
   `retries_triggered`, `timeouts`) dari endpoint `GET /stats`.
"""

import argparse
import csv
import os
import threading
import time

import requests


def send_one(url, item, results, idx, timeout):
    send_ts = time.time()
    ok = False
    status_code = 0
    err = ""
    try:
        resp = requests.post(url, json={"item": item}, timeout=timeout)
        status_code = resp.status_code
        ok = status_code == 200
        if not ok:
            err = f"HTTP_{status_code}"
    except requests.RequestException as exc:
        err = type(exc).__name__
    recv_ts = time.time()
    results[idx] = {
        "request_idx": idx,
        "send_ts": send_ts,
        "recv_ts": recv_ts,
        "latency_ms": (recv_ts - send_ts) * 1000.0,
        "status_code": status_code,
        "ok": ok,
        "error": err,
    }


def percentile(sorted_values, p):
    if not sorted_values:
        return float("nan")
    k = max(0, min(len(sorted_values) - 1, int(round(p / 100 * (len(sorted_values) - 1)))))
    return sorted_values[k]


def write_per_request_csv(csv_path, results):
    parent = os.path.dirname(os.path.abspath(csv_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "request_idx",
            "send_ts",
            "recv_ts",
            "latency_ms",
            "status_code",
            "ok",
            "error",
        ])
        for r in results:
            if r is None:
                continue
            writer.writerow([
                r["request_idx"],
                f"{r['send_ts']:.6f}",
                f"{r['recv_ts']:.6f}",
                f"{r['latency_ms']:.3f}",
                r["status_code"],
                int(r["ok"]),
                r["error"],
            ])


def run_benchmark(
    url,
    n_requests=200,
    concurrency=20,
    timeout=30.0,
    item_mode="counter",
    csv_out=None,
    stats_url=None,
):
    results = [None] * n_requests
    threads = []
    sem = threading.Semaphore(concurrency)

    def run(idx):
        with sem:
            item = (idx % 10) if item_mode == "sklearn-digits" else idx
            send_one(url, item, results, idx, timeout)

    start = time.time()
    for i in range(n_requests):
        th = threading.Thread(target=run, args=(i,))
        threads.append(th)
        th.start()
    for th in threads:
        th.join()
    total_elapsed = time.time() - start

    if csv_out:
        write_per_request_csv(csv_out, results)

    oks = [r for r in results if r and r["ok"]]
    fails = len(results) - len(oks)
    latencies_ms = sorted(r["latency_ms"] for r in oks)
    throughput = len(oks) / total_elapsed if total_elapsed > 0 else float("nan")
    error_rate_pct = (fails / n_requests) * 100.0 if n_requests > 0 else 0.0

    summary = {
        "url": url,
        "n_requests": n_requests,
        "concurrency": concurrency,
        "ok_count": len(oks),
        "fail_count": fails,
        "error_rate_pct": error_rate_pct,
        "duration_s": total_elapsed,
        "throughput_rps": throughput,
        "p50_ms": percentile(latencies_ms, 50),
        "p95_ms": percentile(latencies_ms, 95),
        "p99_ms": percentile(latencies_ms, 99),
        "min_ms": min(latencies_ms) if latencies_ms else float("nan"),
        "max_ms": max(latencies_ms) if latencies_ms else float("nan"),
        "batches_sent": None,
        "items_sent": None,
        "avg_batch_size": None,
        "retries_triggered": None,
        "timeouts": None,
    }

    if stats_url:
        try:
            resp = requests.get(stats_url, timeout=5.0)
            if resp.status_code == 200:
                st = resp.json()
                summary["batches_sent"] = st.get("batches_sent")
                summary["items_sent"] = st.get("items_sent")
                summary["avg_batch_size"] = st.get("avg_batch_size")
                summary["retries_triggered"] = st.get("retries_triggered")
                summary["timeouts"] = st.get("timeouts")
        except requests.RequestException:
            pass

    return summary


def print_summary(s):
    print(f"url               : {s['url']}")
    print(f"n_requests        : {s['n_requests']}  concurrency={s['concurrency']}")
    print(f"sukses / gagal    : {s['ok_count']} / {s['fail_count']} ({s['error_rate_pct']:.2f}%)")
    print(f"durasi total      : {s['duration_s']:.3f} s")
    print(f"throughput        : {s['throughput_rps']:.2f} req/s")
    if s["ok_count"] > 0:
        print(f"latensi p50       : {s['p50_ms']:.1f} ms")
        print(f"latensi p95       : {s['p95_ms']:.1f} ms")
        print(f"latensi p99       : {s['p99_ms']:.1f} ms")
        print(f"latensi min/max   : {s['min_ms']:.1f} / {s['max_ms']:.1f} ms")
    if s["avg_batch_size"] is not None:
        print(
            f"server stats      : batches={s['batches_sent']} items={s['items_sent']} "
            f"avg_batch={s['avg_batch_size']} retries={s['retries_triggered']} timeouts={s['timeouts']}"
        )


def main():
    parser = argparse.ArgumentParser(description="Benchmark client + CSV logger untuk Topik C.7")
    parser.add_argument("--url", default="http://127.0.0.1:7501/predict")
    parser.add_argument("--n-requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--item-mode",
        choices=["counter", "sklearn-digits"],
        default="counter",
    )
    parser.add_argument("--csv-out", default=None, help="Simpan hasil per-request ke file CSV")
    parser.add_argument("--fetch-stats", action="store_true", help="Ambil /stats dari server front_door")
    parser.add_argument("--stats-url", default=None, help="URL /stats eksplisit (opsional)")
    args = parser.parse_args()

    stats_url = args.stats_url
    if args.fetch_stats and not stats_url:
        base = args.url.rsplit("/", 1)[0]
        stats_url = f"{base}/stats"

    summary = run_benchmark(
        url=args.url,
        n_requests=args.n_requests,
        concurrency=args.concurrency,
        timeout=args.timeout,
        item_mode=args.item_mode,
        csv_out=args.csv_out,
        stats_url=stats_url,
    )
    print_summary(summary)


if __name__ == "__main__":
    main()
