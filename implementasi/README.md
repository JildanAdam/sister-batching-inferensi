# Implementasi Kelompok — Topik C.7: Multi-Batching Inferensi ZMQ

## Atribusi Akademik & Transparansi Kode

Kode di folder `implementasi/` ini dikembangkan dari kode acuan praktikum pada [`../code/ZMQ/batching_inferensi/`](../code/ZMQ/batching_inferensi/README.md) (`front_door.py`, `worker.py`, `bench_client.py`), yang tetap dipertahankan utuh di lokasi aslinya. Ekstensi yang ditulis sendiri oleh kelompok meliputi:
- **`front_door.py`:** pelacakan `items_sent`, `avg_batch_size`, `retries_triggered`, dan `timeouts` di `GET /stats`; endpoint `POST /stats/reset` dan `POST /config`; opsi pengendali ZeroMQ (`--sndhwm`, `--immediate`); mekanisme *in-flight retry* opsional (`--retry-timeout-ms`, `--max-retries`); serta dukungan `--model sklearn-mlp`.
- **`worker.py`:** pencatatan log batch ke CSV (`--log-csv`) untuk bukti pemerataan beban, opsi `--rcvhwm`, dan model pembanding `--model sklearn-mlp` (`MLPClassifier` dengan `random_state=42`).
- **`bench_client.py`:** pencatatan latensi per-request ke CSV (`--csv-out`) dan integrasi pengambilan `/stats` (`--fetch-stats`).
- **`run_experiments.py`:** orkestrator otomatis untuk *warm-up*, ulangan 3–5x, perhitungan rata-rata & simpangan baku ke `results/summary_<suite>.csv`.

---

## Struktur Folder

```text
implementasi/
├── front_door.py         # HTTP server + ZMQ batcher + result collector + retry opsional
├── worker.py             # Node pemroses (synthetic, sklearn-digits, sklearn-mlp) + CSV log
├── bench_client.py       # Klien benchmark HTTP + per-request CSV logger
├── run_experiments.py    # Orkestrator suite E1–E6 (warm-up + repeats + mean/std)
├── requirements.txt      # Daftar dependensi Python
└── README.md             # Panduan instalasi & eksperimen kelompok
```

---

## Instalasi & Persiapan Jaringan

1. Pasang dependensi di **semua laptop**:
   ```bash
   pip install -r implementasi/requirements.txt
   ```
2. Pastikan firewall di **Laptop 1** (`front_door`) mengizinkan trafik masuk TCP pada port **7501** (HTTP), **7510** (ZMQ PUSH), dan **7511** (ZMQ PULL).

---

## Langkah 1: Validasi Fungsional di Localhost

Jalankan di satu mesin untuk memverifikasi alur dasar:

```bash
# Terminal 1: front_door
python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30

# Terminal 2: worker
python implementasi/worker.py --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/val_w1.csv

# Terminal 3: uji 1 request + stats + benchmark
curl -X POST http://127.0.0.1:7501/predict -H "Content-Type: application/json" -d "{\"item\": 5}"
curl http://127.0.0.1:7501/stats
python implementasi/bench_client.py --n-requests 150 --concurrency 20 --csv-out results/val_bench.csv --fetch-stats
```

---

## Langkah 3: Menjalankan Eksperimen di 4 Laptop Nyata

Misal IP **Laptop 1** adalah `192.168.1.11`:

- **Laptop 1 (`front_door`):**
  ```bash
  python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30 --task-port 7510 --result-port 7511
  ```
- **Laptop 2 (`worker w1`):**
  ```bash
  python implementasi/worker.py --task-port tcp://192.168.1.11:7510 --result-port tcp://192.168.1.11:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/w1_batches.csv
  ```
- **Laptop 3 (`worker w2`):** jalankan perintah yang sama dengan `--worker-id w2 --log-csv results/w2_batches.csv`.
- **Laptop 4 (`run_experiments.py`):**
  ```bash
  # E1 (1 worker aktif di Laptop 2)
  python implementasi/run_experiments.py --suite e1 --base-url http://192.168.1.11:7501 --tag 1w

  # E2 (1 worker aktif di Laptop 2)
  python implementasi/run_experiments.py --suite e2 --base-url http://192.168.1.11:7501 --tag 1w

  # E3 (ulang untuk 1, 2, dan 3 worker; pada 3 worker, Laptop 4 juga menjalankan w3)
  python implementasi/run_experiments.py --suite e3 --base-url http://192.168.1.11:7501 --batch-size 8 --batch-timeout-ms 30 --tag 2w_batch8
  python implementasi/run_experiments.py --suite e3 --base-url http://192.168.1.11:7501 --batch-size 1 --batch-timeout-ms 30 --tag 2w_batch1

  # E5 (model ML nyata; jalankan front_door & worker dengan --model sklearn-digits atau sklearn-mlp)
  python implementasi/run_experiments.py --suite e5 --base-url http://192.168.1.11:7501 --batch-size 4 --batch-timeout-ms 30 --n-requests 500 --item-mode sklearn-digits --tag digits_bs4

  # E6 (skenario gagal: 1500 request, matikan 1 worker di tengah jalan)
  python implementasi/run_experiments.py --suite e6 --base-url http://192.168.1.11:7501 --n-requests 1500 --tag kill_w2_noretry
  ```

---

## Skema Output CSV

- **Per-request (`results/<suite>/<scenario>_rep<k>.csv`):** `request_idx, send_ts, recv_ts, latency_ms, status_code, ok, error`
- **Ringkasan (`results/summary_<suite>.csv`):** rata-rata dan simpangan baku `throughput_mean_rps`, `throughput_std_rps`, `p50_mean_ms`, `p95_mean_ms`, `p99_mean_ms`, `error_rate_mean_pct`, `avg_batch_size_mean`, `retries_total`.
- **Per-worker (`--log-csv`):** `timestamp, worker_id, batch_id, batch_size, elapsed_ms, total_batches, total_items`.
