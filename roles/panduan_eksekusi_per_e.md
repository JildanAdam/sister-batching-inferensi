# Panduan Eksekusi Sinkron 4 Laptop (Per Eksperimen E1–E6)

Dokumen ini adalah **skrip koordinasi langkah-demi-langkah** untuk seluruh anggota agar tidak terjadi salah jumlah worker, salah nama file log, atau konfigurasi tidak sinkron.

> **Catatan IP Aktif:** Seluruh perintah di bawah memakai **`10.19.165.207`** (IP Hotspot HP `F97F` saat ini). Jika hotspot berganti atau IP berubah, periksa nilai terbaru di [`roles/config_jaringan.md`](config_jaringan.md) lalu ganti IP tersebut.

---

## Cek Pra-Eksekusi (Wajib di Semua Laptop)

1. Semua laptop terhubung ke **Hotspot HP `F97F`**.
2. Semua laptop menjalankan `git pull --rebase` dan `pip install -r implementasi/requirements.txt`.
3. **Laptop 1** sudah membuka port inbound TCP **`7501, 7510, 7511`** di Windows Firewall.
4. Uji koneksi dari **Laptop 2, 3, dan 4** (saat `front_door.py` menyala di Laptop 1):
   ```bash
   curl http://10.19.165.207:7501/stats
   ```
   Harus mengembalikan JSON status HTTP 200.

---

## E1 — Baseline & Efek Ukuran Batch (1 Worker)

**Tujuan:** Mengukur *throughput* dan p50/p95/p99 pada `batch_size` `1, 2, 4, 8, 16, 32` (`timeout=30 ms`, `n=150`, `concurrency=20`, 1 warm-up + 3 ulangan).

| Laptop | Status | Peran saat E1 |
|---|---|---|
| **Laptop 1** | **NYALA** | `front_door.py` (tidak perlu restart antar-batch-size) |
| **Laptop 2** | **NYALA** | `worker.py` (`w1`) |
| **Laptop 3** | **MATI** | Pastikan `worker.py` **tidak berjalan**! |
| **Laptop 4** | **NYALA** | `run_experiments.py --suite e1` |

**Urutan eksekusi:**
1. **Laptop 1** jalankan:
   ```bash
   python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30 --task-port 7510 --result-port 7511
   ```
2. **Laptop 2** jalankan:
   ```bash
   python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e1_w1.csv
   ```
3. **Laptop 4** jalankan (otomatis menyapu `bs=1,2,4,8,16,32` via `POST /config`):
   ```bash
   python implementasi/run_experiments.py --suite e1 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --tag 1w
   ```
4. Tunggu hingga muncul `[SUMMARY]` untuk `bs32_tau30`. **Laptop 1 boleh tetap menyala** untuk langsung lanjut ke E2.

---

## E2 — Efek Timeout pada Beban Rendah vs. Tinggi (1 Worker)

**Tujuan:** Membandingkan `batch_timeout_ms` `5, 10, 30, 100` ms pada `concurrency=4` (beban rendah) vs `concurrency=20` (beban tinggi) dengan `batch_size=8` tetap.

| Laptop | Status | Peran saat E2 |
|---|---|---|
| **Laptop 1** | **NYALA** | Tetap nyala dari E1 |
| **Laptop 2** | **NYALA** | Restart `w1` dengan file log baru `e2_w1.csv` |
| **Laptop 3** | **MATI** | Tetap **tidak berjalan**! |
| **Laptop 4** | **NYALA** | `run_experiments.py --suite e2` |

**Urutan eksekusi:**
1. **Laptop 2** tekan `Ctrl+C`, lalu jalankan ulang dengan nama CSV baru:
   ```bash
   python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e2_w1.csv
   ```
2. **Laptop 4** jalankan:
   ```bash
   python implementasi/run_experiments.py --suite e2 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --tag 1w
   ```
3. Tunggu hingga selesai (`conc20_bs8_tau100`).

---

## E3 — Skalabilitas 1, 2, 3 Worker & Pemerataan Beban (6 Putaran)

**Tujuan:** Membandingkan `1`, `2`, dan `3` worker dengan (`bs=8`) vs tanpa (`bs=1`) batching, serta membuktikan pemerataan `total_batch` & `total_item` dari log setiap worker.  
**Aturan wajib:** Setiap ganti putaran (`E3.1` s.d. `E3.6`), **restart setiap worker yang aktif** dengan nama `--log-csv` baru agar hitungan batch tiap putaran tidak tercampur! **Laptop 1 tetap menyala terus.**

| Putaran | Konfigurasi | Laptop 2 (`w1`) | Laptop 3 (`w2`) | Laptop 4 (`w3` + `bench`) |
|---|---|---|---|---|
| **E3.1** | `1w`, `bs=1` | **NYALA** (`e3_1w_bs1.csv`) | **MATI** | `bench` saja (`--batch-size 1 --tag 1w_bs1`) |
| **E3.2** | `1w`, `bs=8` | **NYALA** (`e3_1w_bs8.csv`) | **MATI** | `bench` saja (`--batch-size 8 --tag 1w_bs8`) |
| **E3.3** | `2w`, `bs=1` | **NYALA** (`e3_2w_bs1.csv`) | **NYALA** (`e3_2w_bs1.csv`) | `bench` saja (`--batch-size 1 --tag 2w_bs1`) |
| **E3.4** | `2w`, `bs=8` | **NYALA** (`e3_2w_bs8.csv`) | **NYALA** (`e3_2w_bs8.csv`) | `bench` saja (`--batch-size 8 --tag 2w_bs8`) |
| **E3.5** | `3w`, `bs=1` | **NYALA** (`e3_3w_bs1.csv`) | **NYALA** (`e3_3w_bs1.csv`) | **2 Terminal:** `w3` (`e3_3w_bs1.csv`) + `bench` (`--batch-size 1 --tag 3w_bs1`) |
| **E3.6** | `3w`, `bs=8` | **NYALA** (`e3_3w_bs8.csv`) | **NYALA** (`e3_3w_bs8.csv`) | **2 Terminal:** `w3` (`e3_3w_bs8.csv`) + `bench` (`--batch-size 8 --tag 3w_bs8`) |

**Template perintah per putaran:**
* **Laptop 2 (`w1`):**
  ```bash
  python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e3_<1w|2w|3w>_<bs1|bs8>.csv
  ```
* **Laptop 3 (`w2`, mulai E3.3):**
  ```bash
  python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w2 --log-csv results/laptop3_w2/e3_<2w|3w>_<bs1|bs8>.csv
  ```
* **Laptop 4 Terminal 1 (`w3`, khusus E3.5 & E3.6):**
  ```bash
  python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w3 --log-csv results/laptop4_w3/e3_3w_<bs1|bs8>.csv
  ```
  *(Ambil screenshot ringkasan `total_batch` & `total_item` pada E3.6, lalu **matikan `w3`** di Laptop 4 setelah E3.6 selesai!)*
* **Laptop 4 Terminal 2 (`bench`):**
  ```bash
  python implementasi/run_experiments.py --suite e3 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --batch-size <1|8> --batch-timeout-ms 30 --tag <1w|2w|3w>_bs<1|8>
  ```

---

## E4 — Efek Rasio *Fixed Cost* terhadap *Per-Item Cost* (1 Worker, 4 Putaran)

**Tujuan:** Menguji `fixed-cost-ms` `0, 5, 20, 50` ms (`per-item-cost-ms=2`, `bs=8`, `tau=30`). Dijalankan **1 worker (`w1`)** agar *apples-to-apples* dengan E1.

| Laptop | Status | Peran saat E4 |
|---|---|---|
| **Laptop 1** | **NYALA** | Tetap nyala |
| **Laptop 2** | **NYALA** | Ubah `--fixed-cost-ms` berturut-turut: `0`, `5`, `20`, `50` |
| **Laptop 3** | **MATI** | Matikan `w2` selama E4 |
| **Laptop 4** | **NYALA** | Jalankan `--suite e4` untuk tiap nilai `fixed` |

**Untuk setiap nilai `<VAL>` $\in \{0, 5, 20, 50\}$:**
1. **Laptop 2:**
   ```bash
   python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms <VAL> --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e4_fixed<VAL>_w1.csv
   ```
2. **Laptop 4:**
   ```bash
   python implementasi/run_experiments.py --suite e4 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --batch-size 8 --batch-timeout-ms 30 --tag fixed<VAL>
   ```

---

## E5 — Model ML Sungguhan (`sklearn-digits` & `sklearn-mlp`, 1 Worker)

**Tujuan:** Menguji workload ML nyata (`random_state=42`) dengan `batch_size` `1, 4, 16` (`n=500`). Jalankan 2 sesi: **Sesi A (`sklearn-digits`)** lalu **Sesi B (`sklearn-mlp`)**. **Laptop 3 MATI** agar konsisten dengan E1/E4.

**Per sesi (`<MODEL>` = `sklearn-digits`, lalu ulangi untuk `sklearn-mlp`):**
1. **Laptop 1** (`Ctrl+C` versi `synthetic`, lalu jalankan dengan `--model <MODEL>`):
   ```bash
   python implementasi/front_door.py --model <MODEL> --batch-size 4 --batch-timeout-ms 30 --task-port 7510 --result-port 7511
   ```
2. **Laptop 2** (`Ctrl+C` versi `synthetic`, lalu jalankan dengan `--model <MODEL>` yang sama):
   ```bash
   python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --model <MODEL> --worker-id w1 --log-csv results/laptop2_w1/e5_<MODEL>_w1.csv
   ```
3. **Laptop 4** (jalankan 3 perintah berurutan untuk `bs=1`, `bs=4`, `bs=16`):
   ```bash
   python implementasi/run_experiments.py --suite e5 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --batch-size <1|4|16> --batch-timeout-ms 30 --n-requests 500 --item-mode sklearn-digits --tag <MODEL>_bs<1|4|16>
   ```

---

## E6 — Skenario Kegagalan Parsial (WAJIB — 2 Worker `w1` & `w2`, 5 Sub-Skenario)

**Tujuan:** Mengamati *error/timeout rate*, lonjakan p95/p99, dan pemulihan beban saat terjadi kegagalan nyata (`n=1500`, durasi ~6–12 detik).  
**Aturan aba-aba:** `run_experiments.py --suite e6` di Laptop 4 otomatis mencetak hitung mundur **`3... 2... 1...`** sebelum mengirim beban. Lakukan aksi gangguan tepat **3 detik setelah hitung mundur selesai** (saat beban sedang penuh).

### Persiapan Awal E6 (Kembali ke Mode `synthetic`)
* **Laptop 1:** `python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30 --task-port 7510 --result-port 7511`
* **Laptop 2 (`w1`):** `python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e6_w1.csv`
* **Laptop 3 (`w2`):** `python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w2 --log-csv results/laptop3_w2/e6_w2.csv`

### 5 Sub-Skenario E6 Berurutan

1. **E6a — Matikan 1 Worker (`w2`) di Tengah Beban:**
   - **Laptop 4:** `python implementasi/run_experiments.py --suite e6 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --n-requests 1500 --tag kill_w2_noretry`
   - **Laptop 3:** Detik ke-3, tekan `Ctrl+C` (atau matikan Wi-Fi Laptop 3 — catat metode yang dipakai!).
   - **Laptop 1 & 2:** Tetap nyala. Setelah selesai, **Laptop 3 nyalakan `w2` kembali**.

2. **E6b — Matikan Semua Worker Lalu Hidupkan Lagi:**
   - **Laptop 4:** `python implementasi/run_experiments.py --suite e6 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --n-requests 1500 --tag kill_all_workers`
   - **Laptop 2 & Laptop 3:** Detik ke-3, keduanya tekan `Ctrl+C`, tunggu **4 detik**, lalu jalankan kembali `w1` dan `w2`.

3. **E6c — Matikan `front_door` di Tengah Beban:**
   - **Laptop 4:** `python implementasi/run_experiments.py --suite e6 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --n-requests 1500 --tag kill_frontdoor`
   - **Laptop 1:** Detik ke-3, tekan `Ctrl+C` pada `front_door.py`. Setelah Laptop 4 selesai mencatat *connection error*, nyalakan kembali `front_door.py`.

4. **E6d — Worker Lambat (*Straggler*):**
   - **Laptop 3:** Restart `w2` dengan `--fixed-cost-ms 200` (10× lebih lambat dari `w1` yang tetap `20 ms`):
     ```bash
     python implementasi/worker.py --task-port tcp://10.19.165.207:7510 --result-port tcp://10.19.165.207:7511 --fixed-cost-ms 200 --per-item-cost-ms 2 --worker-id w2 --log-csv results/laptop3_w2/e6d_straggler_w2.csv
     ```
   - **Laptop 4:** `python implementasi/run_experiments.py --suite e6 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --n-requests 1500 --tag straggler`

5. **E6e — Pembanding dengan *In-Flight Retry* + Kendali HWM (Nilai Plus):**
   - **Laptop 1** (restart dengan opsi *retry* + HWM):
     ```bash
     python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30 --task-port 7510 --result-port 7511 --sndhwm 2 --immediate --retry-timeout-ms 1500 --max-retries 1
     ```
   - **Laptop 2 (`w1`) & Laptop 3 (`w2`):** jalankan normal (`--fixed-cost-ms 20`) dengan tambahan `--rcvhwm 2`.
   - **Laptop 4:** `python implementasi/run_experiments.py --suite e6 --base-url http://10.19.165.207:7501 --out-dir results/laptop4_bench --n-requests 1500 --tag kill_w2_retry`
   - **Laptop 3:** Detik ke-3, ulangi manuver E6a dengan metode yang sama.

---

## Penutup Eksperimen: Screenshot & Git Push

Setiap laptop menyimpan screenshot terminal ke `screenshots/laptop<N>/`, lalu push folder miliknya saja agar bebas konflik:
* **Laptop 1:** `git add specs/laptop1.md screenshots/laptop1/ roles/ && git commit -m "Laptop 1 specs and screenshots" && git push`
* **Laptop 2:** `git add specs/laptop2.md results/laptop2_w1/ screenshots/laptop2/ && git commit -m "Laptop 2 w1 logs and E1-E6 data" && git push`
* **Laptop 3:** `git add specs/laptop3.md results/laptop3_w2/ screenshots/laptop3/ && git commit -m "Laptop 3 w2 logs and E6 fault data" && git push`
* **Laptop 4:** `git add specs/laptop4.md results/laptop4_bench/ results/laptop4_w3/ screenshots/laptop4/ && git commit -m "Laptop 4 benchmark CSVs E1-E6" && git push`
