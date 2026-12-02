#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_experiments.py -- Orkestrator eksperimen otomatis untuk Topik C.7.

Menjalankan warm-up (dibuang) + ulangan terukur (default 3x), memanggil
POST /stats/reset sebelum tiap lari, memperbarui konfigurasi front_door via
POST /config (untuk suite E1/E2 atau bila parameter diberikan), menyimpan raw CSV
per ulangan, dan menulis ringkasan rata-rata +/- simpangan baku ke summary CSV.
"""

import argparse
import csv
import math
import os
import statistics
import time

import requests

from bench_client import run_benchmark, print_summary


def post_json(url, payload=None):
    resp = requests.post(url, json=payload or {}, timeout=5.0)
    resp.raise_for_status()
    return resp.json()


def mean_std(values):
    clean = [v for v in values if v is not None and not math.isnan(v)]
    if not clean:
        return float("nan"), float("nan")
    m = statistics.mean(clean)
    s = statistics.stdev(clean) if len(clean) > 1 else 0.0
    return m, s


def append_summary_row(summary_csv, row):
    parent = os.path.dirname(os.path.abspath(summary_csv))
    if parent:
        os.makedirs(parent, exist_ok=True)
    file_exists = os.path.exists(summary_csv)
    headers = [
        "timestamp",
        "suite",
        "scenario_id",
        "tag",
        "batch_size",
        "batch_timeout_ms",
        "n_requests",
        "concurrency",
        "repeats",
        "throughput_mean_rps",
        "throughput_std_rps",
        "p50_mean_ms",
        "p50_std_ms",
        "p95_mean_ms",
        "p95_std_ms",
        "p99_mean_ms",
        "p99_std_ms",
        "error_rate_mean_pct",
        "avg_batch_size_mean",
        "retries_total",
    ]
    with open(summary_csv, "a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if not file_exists:
            writer.writerow(headers)
        writer.writerow([row[h] for h in headers])


def run_scenario(
    base_url,
    suite,
    scenario_id,
    tag,
    batch_size,
    batch_timeout_ms,
    n_requests,
    concurrency,
    item_mode,
    timeout,
    warmup,
    repeats,
    out_dir,
    retry_timeout_ms=None,
    max_retries=None,
):
    predict_url = f"{base_url}/predict"
    stats_url = f"{base_url}/stats"
    reset_url = f"{base_url}/stats/reset"
    config_url = f"{base_url}/config"

    cfg_payload = {}
    if batch_size is not None:
        cfg_payload["batch_size"] = batch_size
    if batch_timeout_ms is not None:
        cfg_payload["batch_timeout_ms"] = batch_timeout_ms
    if retry_timeout_ms is not None:
        cfg_payload["retry_timeout_ms"] = retry_timeout_ms
    if max_retries is not None:
        cfg_payload["max_retries"] = max_retries
    if cfg_payload:
        applied = post_json(config_url, cfg_payload)
        batch_size = applied["batch_size"]
        batch_timeout_ms = applied["batch_timeout_ms"]
    else:
        applied = requests.get(config_url, timeout=5.0).json()
        batch_size = applied["batch_size"]
        batch_timeout_ms = applied["batch_timeout_ms"]

    print(
        f"\n=== [{suite.upper()}] {scenario_id} (tag={tag}) | "
        f"B={batch_size} tau={batch_timeout_ms}ms n={n_requests} conc={concurrency} ===",
        flush=True,
    )

    for w in range(warmup):
        post_json(reset_url)
        print(f"  [warm-up {w + 1}/{warmup}] ...", flush=True)
        run_benchmark(
            url=predict_url,
            n_requests=n_requests,
            concurrency=concurrency,
            timeout=timeout,
            item_mode=item_mode,
            csv_out=None,
            stats_url=stats_url,
        )

    rep_summaries = []
    for r in range(1, repeats + 1):
        post_json(reset_url)
        raw_csv = os.path.join(out_dir, suite, f"{scenario_id}_rep{r}.csv")
        print(f"  [rep {r}/{repeats}] -> {raw_csv}", flush=True)
        s = run_benchmark(
            url=predict_url,
            n_requests=n_requests,
            concurrency=concurrency,
            timeout=timeout,
            item_mode=item_mode,
            csv_out=raw_csv,
            stats_url=stats_url,
        )
        print_summary(s)
        rep_summaries.append(s)

    tp_m, tp_s = mean_std([x["throughput_rps"] for x in rep_summaries])
    p50_m, p50_s = mean_std([x["p50_ms"] for x in rep_summaries])
    p95_m, p95_s = mean_std([x["p95_ms"] for x in rep_summaries])
    p99_m, p99_s = mean_std([x["p99_ms"] for x in rep_summaries])
    err_m, _ = mean_std([x["error_rate_pct"] for x in rep_summaries])
    abs_m, _ = mean_std([x["avg_batch_size"] for x in rep_summaries])
    retries_tot = sum((x["retries_triggered"] or 0) for x in rep_summaries)

    summary_csv = os.path.join(out_dir, f"summary_{suite}.csv")
    row = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "suite": suite,
        "scenario_id": scenario_id,
        "tag": tag,
        "batch_size": batch_size,
        "batch_timeout_ms": batch_timeout_ms,
        "n_requests": n_requests,
        "concurrency": concurrency,
        "repeats": repeats,
        "throughput_mean_rps": f"{tp_m:.3f}",
        "throughput_std_rps": f"{tp_s:.3f}",
        "p50_mean_ms": f"{p50_m:.2f}",
        "p50_std_ms": f"{p50_s:.2f}",
        "p95_mean_ms": f"{p95_m:.2f}",
        "p95_std_ms": f"{p95_s:.2f}",
        "p99_mean_ms": f"{p99_m:.2f}",
        "p99_std_ms": f"{p99_s:.2f}",
        "error_rate_mean_pct": f"{err_m:.2f}",
        "avg_batch_size_mean": f"{abs_m:.3f}",
        "retries_total": retries_tot,
    }
    append_summary_row(summary_csv, row)
    print(
        f"  [SUMMARY] throughput={tp_m:.2f}+/-{tp_s:.2f} req/s | "
        f"p50={p50_m:.1f}ms p95={p95_m:.1f}ms p99={p99_m:.1f}ms -> {summary_csv}",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description="Orkestrator eksperimen Topik C.7")
    parser.add_argument(
        "--suite",
        choices=["e1", "e2", "e3", "e4", "e5", "e6", "custom"],
        required=True,
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:7501")
    parser.add_argument("--repeats", type=int, default=None)
    parser.add_argument("--warmup", type=int, default=None)
    parser.add_argument("--out-dir", default="results")
    parser.add_argument("--tag", default="default")
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--batch-timeout-ms", type=float, default=None)
    parser.add_argument("--n-requests", type=int, default=None)
    parser.add_argument("--concurrency", type=int, default=None)
    parser.add_argument("--item-mode", choices=["counter", "sklearn-digits"], default="counter")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--retry-timeout-ms", type=float, default=None)
    parser.add_argument("--max-retries", type=int, default=None)
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")

    if args.suite == "e1":
        repeats = args.repeats if args.repeats is not None else 3
        warmup = args.warmup if args.warmup is not None else 1
        n_req = args.n_requests or 150
        conc = args.concurrency or 20
        for bs in [1, 2, 4, 8, 16, 32]:
            run_scenario(
                base_url, "e1", f"bs{bs}_tau30", args.tag,
                bs, 30.0, n_req, conc, args.item_mode, args.timeout,
                warmup, repeats, args.out_dir,
            )
    elif args.suite == "e2":
        repeats = args.repeats if args.repeats is not None else 3
        warmup = args.warmup if args.warmup is not None else 1
        n_req = args.n_requests or 150
        for conc in [4, 20]:
            for tau in [5.0, 10.0, 30.0, 100.0]:
                run_scenario(
                    base_url, "e2", f"conc{conc}_bs8_tau{int(tau)}", args.tag,
                    8, tau, n_req, conc, args.item_mode, args.timeout,
                    warmup, repeats, args.out_dir,
                )
    elif args.suite == "e6":
        repeats = args.repeats if args.repeats is not None else 1
        warmup = args.warmup if args.warmup is not None else 0
        n_req = args.n_requests or 1500
        conc = args.concurrency or 20
        bs = args.batch_size if args.batch_size is not None else 8
        tau = args.batch_timeout_ms if args.batch_timeout_ms is not None else 30.0
        print("[E6] Siapkan fault injection (mis. kill/putus worker pada detik ke-3)!", flush=True)
        for sec in [3, 2, 1]:
            print(f"  Mulai dalam {sec}...", flush=True)
            time.sleep(1)
        run_scenario(
            base_url, "e6", f"e6_{args.tag}", args.tag,
            bs, tau, n_req, conc, args.item_mode, args.timeout,
            warmup, repeats, args.out_dir,
            args.retry_timeout_ms, args.max_retries,
        )
    else:
        repeats = args.repeats if args.repeats is not None else 3
        warmup = args.warmup if args.warmup is not None else 1
        n_req = args.n_requests or (500 if args.suite == "e5" else 150)
        conc = args.concurrency or 20
        bs = args.batch_size
        tau = args.batch_timeout_ms
        sid = f"{args.suite}_{args.tag}_bs{bs or 'cur'}_tau{int(tau) if tau is not None else 'cur'}"
        run_scenario(
            base_url, args.suite, sid, args.tag,
            bs, tau, n_req, conc, args.item_mode, args.timeout,
            warmup, repeats, args.out_dir,
            args.retry_timeout_ms, args.max_retries,
        )


if __name__ == "__main__":
    main()
