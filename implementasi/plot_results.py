#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plot_results.py -- Menghasilkan 6 grafik publikasi (300 DPI) untuk E1-E6
ke folder laporan/grafik/ langsung dari data CSV di results/.
"""

import csv
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = os.path.join("laporan", "grafik")
BENCH_DIR = os.path.join("results", "laptop4_bench")

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "legend.fontsize": 8.5,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

C_BLUE = "#1f77b4"
C_ORANGE = "#ff7f0e"
C_GREEN = "#2ca02c"
C_RED = "#d62728"
C_PURPLE = "#9467bd"
C_GRAY = "#7f7f7f"


def read_csv(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def save_fig(fig, filename):
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, filename)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"OK: {out_path} ({os.path.getsize(out_path)} bytes)")


def plot_e1():
    rows = read_csv(os.path.join(BENCH_DIR, "summary_e1.csv"))
    bs = [r["batch_size"] for r in rows]
    x = np.arange(len(bs))
    tp = [float(r["throughput_mean_rps"]) for r in rows]
    tp_s = [float(r["throughput_std_rps"]) for r in rows]
    p50 = [float(r["p50_mean_ms"]) for r in rows]
    p95 = [float(r["p95_mean_ms"]) for r in rows]
    p99 = [float(r["p99_mean_ms"]) for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    bars = ax1.bar(x, tp, yerr=tp_s, capsize=4, color=C_BLUE, alpha=0.88, edgecolor="black", linewidth=0.6)
    bars[3].set_color(C_GREEN)
    for idx, val in enumerate(tp):
        ax1.text(idx, val + tp_s[idx] + 1.2, f"{val:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(bs)
    ax1.set_xlabel("Ukuran Batch Maksimum (B)")
    ax1.set_ylabel("Throughput (req/s)")
    ax1.set_title("E1: Throughput vs. Ukuran Batch (tau = 30 ms)")
    ax1.set_ylim(0, max(tp) * 1.18)

    ax2.plot(x, p50, marker="o", linewidth=2, color=C_BLUE, label="p50 (Median)")
    ax2.plot(x, p95, marker="s", linewidth=2, color=C_ORANGE, label="p95")
    ax2.plot(x, p99, marker="^", linewidth=2, color=C_RED, label="p99")
    ax2.set_xticks(x)
    ax2.set_xticklabels(bs)
    ax2.set_xlabel("Ukuran Batch Maksimum (B)")
    ax2.set_ylabel("Latensi End-to-End (ms)")
    ax2.set_title("E1: Latensi p50 / p95 / p99 vs. Ukuran Batch")
    ax2.legend()

    fig.tight_layout()
    save_fig(fig, "fig1_e1_batch_size.png")


def plot_e2():
    rows = read_csv(os.path.join(BENCH_DIR, "summary_e2.csv"))
    c4 = [r for r in rows if int(r["concurrency"]) == 4]
    c20 = [r for r in rows if int(r["concurrency"]) == 20]
    taus = [str(int(float(r["batch_timeout_ms"]))) for r in c4]
    x = np.arange(len(taus))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    ax1.errorbar(x, [float(r["throughput_mean_rps"]) for r in c4],
                 yerr=[float(r["throughput_std_rps"]) for r in c4],
                 marker="o", capsize=4, linewidth=2, color=C_BLUE, label="Beban Rendah (conc=4)")
    ax1.errorbar(x, [float(r["throughput_mean_rps"]) for r in c20],
                 yerr=[float(r["throughput_std_rps"]) for r in c20],
                 marker="s", capsize=4, linewidth=2, color=C_GREEN, label="Beban Tinggi (conc=20)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(taus)
    ax1.set_xlabel("Jendela Timeout (ms)")
    ax1.set_ylabel("Throughput (req/s)")
    ax1.set_title("E2: Throughput vs. Timeout (B = 8)")
    ax1.legend()

    ax2.plot(x, [float(r["p50_mean_ms"]) for r in c4], marker="o", linestyle="--", color=C_BLUE, label="p50 (conc=4)")
    ax2.plot(x, [float(r["p99_mean_ms"]) for r in c4], marker="^", linestyle="--", color=C_ORANGE, label="p99 (conc=4)")
    ax2.plot(x, [float(r["p50_mean_ms"]) for r in c20], marker="o", linewidth=2, color=C_GREEN, label="p50 (conc=20)")
    ax2.plot(x, [float(r["p99_mean_ms"]) for r in c20], marker="^", linewidth=2, color=C_RED, label="p99 (conc=20)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(taus)
    ax2.set_xlabel("Jendela Timeout (ms)")
    ax2.set_ylabel("Latensi End-to-End (ms)")
    ax2.set_title("E2: Latensi p50 & p99 vs. Timeout")
    ax2.legend(ncol=2)

    fig.tight_layout()
    save_fig(fig, "fig2_e2_timeout_beban.png")


def plot_e3():
    rows = read_csv(os.path.join(BENCH_DIR, "summary_e3.csv"))
    # Ambil lari stabil sesuai Bab 5.4
    by_tag = {}
    for r in rows:
        if r["tag"] in ("1w_bs1", "1w_bs8", "2w_bs1"):
            by_tag[r["tag"]] = r
        elif r["tag"] == "2w_bs8" and "16:05:45" in r["timestamp"]:
            by_tag["2w_bs8"] = r
        elif r["tag"] == "3w_bs1":
            by_tag["3w_bs1"] = r
        elif r["tag"] == "3w_bs8" and "16:14:31" in r["timestamp"]:
            by_tag["3w_bs8"] = r

    workers_lbl = ["1 Worker", "2 Worker", "3 Worker"]
    x = np.arange(3)
    w = 0.35

    tp_bs1 = [float(by_tag[t]["throughput_mean_rps"]) for t in ("1w_bs1", "2w_bs1", "3w_bs1")]
    sd_bs1 = [float(by_tag[t]["throughput_std_rps"]) for t in ("1w_bs1", "2w_bs1", "3w_bs1")]
    tp_bs8 = [float(by_tag[t]["throughput_mean_rps"]) for t in ("1w_bs8", "2w_bs8", "3w_bs8")]
    sd_bs8 = [float(by_tag[t]["throughput_std_rps"]) for t in ("1w_bs8", "2w_bs8", "3w_bs8")]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3))

    b1 = ax1.bar(x - w / 2, tp_bs1, w, yerr=sd_bs1, capsize=4, label="Tanpa Batching (B=1)", color=C_GRAY, edgecolor="black", linewidth=0.6)
    b2 = ax1.bar(x + w / 2, tp_bs8, w, yerr=sd_bs8, capsize=4, label="Dengan Batching (B=8, tau=30ms)", color=C_BLUE, edgecolor="black", linewidth=0.6)
    for bar, sd in zip(b1, sd_bs1):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + sd + 1.5, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8.5)
    for bar, sd in zip(b2, sd_bs8):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + sd + 1.5, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(workers_lbl)
    ax1.set_ylabel("Throughput (req/s)")
    ax1.set_title("E3: Skalabilitas Multi-Worker (B=1 vs. B=8)")
    ax1.set_ylim(0, max(tp_bs8) * 1.18)
    ax1.legend()

    # Pemerataan beban 3 worker dari log CSV
    w_files_bs1 = [
        ("w1", os.path.join("results", "laptop2_w1", "e3_3w_bs1.csv")),
        ("w2", os.path.join("results", "laptop3_w2", "e3_3w_bs1.csv")),
        ("w3", os.path.join("results", "laptop4_w3", "e3_3w_bs1.csv")),
    ]
    w_files_bs8 = [
        ("w1", os.path.join("results", "laptop2_w1", "e3_3w_bs8.csv")),
        ("w2", os.path.join("results", "laptop3_w2", "e3_3w_bs8.csv")),
        ("w3", os.path.join("results", "laptop4_w3", "e3_3w_bs8.csv")),
    ]
    c_bs1 = [len(read_csv(p)) for _, p in w_files_bs1]
    c_bs8 = [len(read_csv(p)) for _, p in w_files_bs8]
    pct_bs1 = [v / sum(c_bs1) * 100 for v in c_bs1]
    pct_bs8 = [v / sum(c_bs8) * 100 for v in c_bs8]

    xw = np.arange(3)
    b3 = ax2.bar(xw - w / 2, pct_bs1, w, label="3w_bs1 (total 448 batch)", color=C_ORANGE, edgecolor="black", linewidth=0.6)
    b4 = ax2.bar(xw + w / 2, pct_bs8, w, label="3w_bs8 (total 112 batch)", color=C_GREEN, edgecolor="black", linewidth=0.6)
    ax2.axhline(33.33, color=C_RED, linestyle="--", linewidth=1.3, label="Ideal (33,3%)")
    for bar in list(b3) + list(b4):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=8.5)
    ax2.set_xticks(xw)
    ax2.set_xticklabels(["w1 (Laptop 2)", "w2 (Laptop 3)", "w3 (Laptop 4)"])
    ax2.set_ylabel("Porsi Jumlah Batch (%)")
    ax2.set_title("E3: Pemerataan Beban ZMQ PUSH/PULL (3 Worker)")
    ax2.set_ylim(0, 45)
    ax2.legend(loc="upper right")

    fig.tight_layout()
    save_fig(fig, "fig3_e3_skalabilitas_load_balancing.png")


def plot_e4():
    rows = read_csv(os.path.join(BENCH_DIR, "summary_e4.csv"))
    fcs = [0, 5, 20, 50]
    x = np.arange(len(fcs))
    tp = [float(r["throughput_mean_rps"]) for r in rows]
    tp_s = [float(r["throughput_std_rps"]) for r in rows]
    p50 = [float(r["p50_mean_ms"]) for r in rows]
    p99 = [float(r["p99_mean_ms"]) for r in rows]

    w_elapsed = []
    for fc in fcs:
        wrows = read_csv(os.path.join("results", "laptop2_w1", f"e4_fixed{fc}_w1.csv"))
        w_elapsed.append(statistics.mean(float(r["elapsed_ms"]) for r in wrows))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    bars = ax1.bar(x, tp, yerr=tp_s, capsize=4, color=C_PURPLE, alpha=0.88, edgecolor="black", linewidth=0.6)
    for idx, val in enumerate(tp):
        ax1.text(idx, val + tp_s[idx] + 1.5, f"{val:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{fc} ms" for fc in fcs])
    ax1.set_xlabel("Fixed Cost per Batch (ms)")
    ax1.set_ylabel("Throughput (req/s)")
    ax1.set_title("E4: Throughput vs. Fixed Cost (B=8, tau=30ms)")
    ax1.set_ylim(0, max(tp) * 1.18)

    ax2.plot(x, p50, marker="o", linewidth=2, color=C_BLUE, label="p50 Klien (ms)")
    ax2.plot(x, p99, marker="^", linewidth=2, color=C_RED, label="p99 Klien (ms)")
    ax2.plot(x, w_elapsed, marker="s", linestyle="--", linewidth=2, color=C_GREEN, label="Mean Elapsed Worker w1 (ms)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{fc} ms" for fc in fcs])
    ax2.set_xlabel("Fixed Cost per Batch (ms)")
    ax2.set_ylabel("Waktu (ms)")
    ax2.set_title("E4: Latensi Klien vs. Waktu Eksekusi Worker")
    ax2.legend()

    fig.tight_layout()
    save_fig(fig, "fig4_e4_fixed_cost.png")


def plot_e5():
    rows = read_csv(os.path.join(BENCH_DIR, "summary_e5.csv"))
    digits = [r for r in rows if r["tag"].startswith("digits_")]
    mlp = [r for r in rows if r["tag"].startswith("mlp_")]
    bs_lbl = ["B = 1", "B = 4", "B = 16"]
    x = np.arange(3)
    w = 0.35

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    tp_d = [float(r["throughput_mean_rps"]) for r in digits]
    sd_d = [float(r["throughput_std_rps"]) for r in digits]
    tp_m = [float(r["throughput_mean_rps"]) for r in mlp]
    sd_m = [float(r["throughput_std_rps"]) for r in mlp]

    b1 = ax1.bar(x - w / 2, tp_d, w, yerr=sd_d, capsize=4, label="sklearn-digits (LogReg)", color=C_BLUE, edgecolor="black", linewidth=0.6)
    b2 = ax1.bar(x + w / 2, tp_m, w, yerr=sd_m, capsize=4, label="sklearn-mlp (MLPClassifier)", color=C_ORANGE, edgecolor="black", linewidth=0.6)
    for bar, sd in zip(b1, sd_d):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + sd + 2.0, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8.5)
    for bar, sd in zip(b2, sd_m):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + sd + 2.0, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(bs_lbl)
    ax1.set_ylabel("Throughput (req/s)")
    ax1.set_title("E5: Throughput Model ML Ringan (n=500, 1 Worker)")
    ax1.set_ylim(0, max(tp_d) * 1.22)
    ax1.legend()

    ax2.plot(x, [float(r["p50_mean_ms"]) for r in digits], marker="o", linewidth=2, color=C_BLUE, label="p50 digits")
    ax2.plot(x, [float(r["p99_mean_ms"]) for r in digits], marker="^", linestyle="--", color=C_BLUE, label="p99 digits")
    ax2.plot(x, [float(r["p50_mean_ms"]) for r in mlp], marker="o", linewidth=2, color=C_ORANGE, label="p50 mlp")
    ax2.plot(x, [float(r["p99_mean_ms"]) for r in mlp], marker="^", linestyle="--", color=C_ORANGE, label="p99 mlp")
    ax2.set_xticks(x)
    ax2.set_xticklabels(bs_lbl)
    ax2.set_ylabel("Latensi End-to-End (ms)")
    ax2.set_title("E5: Latensi p50 & p99 Model ML Ringan")
    ax2.legend(ncol=2)

    fig.tight_layout()
    save_fig(fig, "fig5_e5_model_ml.png")


def plot_e6():
    rows = read_csv(os.path.join(BENCH_DIR, "summary_e6.csv"))
    labels = ["E6a\nKill w2\n(No Retry)", "E6b\nKill All\nWorkers", "E6c\nKill\nfront_door", "E6d\nStraggler\nw2 (200ms)", "E6e\nKill w2\n(+Retry)"]
    x = np.arange(len(rows))
    tp = [float(r["throughput_mean_rps"]) for r in rows]
    err = [float(r["error_rate_mean_pct"]) for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.4))

    w = 0.38
    b1 = ax1.bar(x - w / 2, tp, w, color=C_BLUE, label="Throughput (req/s)", edgecolor="black", linewidth=0.6)
    ax1_r = ax1.twinx()
    b2 = ax1_r.bar(x + w / 2, err, w, color=C_RED, alpha=0.85, label="Error Rate (%)", edgecolor="black", linewidth=0.6)
    ax1_r.grid(False)

    for bar in b1:
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8)
    for bar in b2:
        ax1_r.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8, f"{bar.get_height():.2f}%", ha="center", va="bottom", fontsize=8, color=C_RED, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set_ylabel("Throughput (req/s)", color=C_BLUE)
    ax1_r.set_ylabel("Error Rate (%)", color=C_RED)
    ax1.set_ylim(0, max(tp) * 1.18)
    ax1_r.set_ylim(0, max(err) * 1.22)
    ax1.set_title("E6: Perbandingan Throughput & Error Rate (n=1500)")

    # Time-series E6a vs E6e
    r_no = read_csv(os.path.join(BENCH_DIR, "e6", "e6_kill_w2_noretry_rep1.csv"))
    r_re = read_csv(os.path.join(BENCH_DIR, "e6", "e6_kill_w2_retry_rep1.csv"))

    t0_no = min(float(r["send_ts"]) for r in r_no)
    t_no = [float(r["send_ts"]) - t0_no for r in r_no]
    l_no = [float(r["latency_ms"]) for r in r_no]
    ok_no = [int(r["ok"]) == 1 for r in r_no]

    t0_re = min(float(r["send_ts"]) for r in r_re)
    t_re = [float(r["send_ts"]) - t0_re for r in r_re]
    l_re = [float(r["latency_ms"]) for r in r_re]

    ax2.scatter([t for t, ok in zip(t_no, ok_no) if ok], [l for l, ok in zip(l_no, ok_no) if ok],
                s=8, alpha=0.35, color=C_GRAY, label="E6a Sukses (No Retry)")
    ax2.scatter([t for t, ok in zip(t_no, ok_no) if not ok], [l for l, ok in zip(l_no, ok_no) if not ok],
                s=36, marker="x", color=C_RED, label="E6a HTTP 504 Timeout (7 req)")
    ax2.scatter(t_re, l_re, s=8, alpha=0.45, color=C_GREEN, label="E6e +Retry (0% Error, max 1900ms)")
    ax2.set_xlabel("Waktu Sejak Awal Benchmark (detik)")
    ax2.set_ylabel("Latensi per Request (ms)")
    ax2.set_title("E6a vs. E6e: Time-Series Latensi saat Worker w2 Dimatikan")
    ax2.legend(loc="upper right", fontsize=8)

    fig.tight_layout()
    save_fig(fig, "fig6_e6_fault_injection.png")


if __name__ == "__main__":
    plot_e1()
    plot_e2()
    plot_e3()
    plot_e4()
    plot_e5()
    plot_e6()
