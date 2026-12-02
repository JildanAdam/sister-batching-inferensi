# Rencana Eksekusi Tugas Akhir — Topik 7 (C.7): Multi-Batching Inferensi ZMQ

**Mata Kuliah:** Sistem Terdistribusi  
**Topik:** C.7 — Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan (*Resource and Load Management*)  
**Tenggat Pengumpulan:** 8 Desember 2026 pukul 00:00 WIB  
**Target Luaran:**
1. Laporan PDF singkat & padat (**6–10 halaman** di luar lampiran kode).
2. Kode sumber (repositori/arsip `.zip`) lengkap dengan `README.md`, `requirements.txt`, dan folder data mentah `results/`.
3. Demo singkat sistem berjalan di beberapa mesin (bila diminta dosen pengampu).

**Bobot Penilaian (Panduan Tugas Akhir):**
- Pendahuluan & Rumusan Masalah: **15%**
- Studi Literatur: **15%**
- Desain Solusi: **25%**
- Eksperimen & Hasil (wajib ada skenario gagal): **30%**
- Kualitas Kode & Reproduksibilitas: **15%**

---

## Langkah 0. Persiapan & Topologi 4 Laptop (2 Des, ~1 jam)

1. **Konfirmasi Topik & Kelompok:** Kelompok terdiri dari 4 anggota; sampaikan ke dosen pengampu bahwa kelompok memilih **Topik 7 (C.7)**.
2. **Topologi Konsisten pada 4 Laptop (Peer-to-Peer / LAN / Wi-Fi):**
   - **Laptop 1:** `front_door.py` (HTTP front-end + ZMQ batcher + result collector).
   - **Laptop 2:** `worker.py` (`--worker-id w1`).
   - **Laptop 3:** `worker.py` (`--worker-id w2`).
   - **Laptop 4:** `bench_client.py` / `run_experiments.py` (klien *benchmark* + pencatat CSV).  
   - **Khusus E3 (konfigurasi 3 *worker*):** Laptop 4 menjalankan `worker.py` (`--worker-id w3`), **namun `bench_client` tetap dijalankan dari Laptop 4** (bukan dipindah ke Laptop 1). Hal ini menjaga agar posisi klien terhadap `front_door` tetap melewati hop jaringan yang sama di seluruh variasi E3 (menghindari *confounding variable* hilangnya RTT jaringan atau kontensi CPU di Laptop 1), dan kompromi beban ringan klien di Laptop 4 dicatat pada bagian Keterbatasan Eksperimen.
3. **Pencatatan Lingkungan & Reproduksibilitas:** Catat spesifikasi **CPU, RAM, OS, versi Python, serta jenis koneksi (LAN/Wi-Fi)** tiap laptop, serta tetapkan *random seed* `random_state=42` untuk mode `scikit-learn`.
4. **Kode Awal & Paket Implementasi:**
   - Kode referensi asli dari repositori praktikum di [`code/ZMQ/batching_inferensi/`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/code/ZMQ/batching_inferensi/README.md) tetap dipertahankan utuh sebagai acuan.
   - Seluruh ekstensi kelompok ditempatkan di folder [`implementasi/`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/implementasi/README.md).
5. **Instalasi & Firewall:** Pasang dependensi di semua laptop dengan `pip install -r implementasi/requirements.txt` (`pyzmq`, `flask`, `requests`, `scikit-learn`, `numpy`). Pastikan firewall di **Laptop 1** mengizinkan koneksi masuk pada port **7501** (HTTP), **7510** (ZMQ PUSH), dan **7511** (ZMQ PULL).

---

## Langkah 1. Validasi Fungsional di Localhost (2 Des, ~1 jam)

Validasi awal dijalankan di satu mesin (`127.0.0.1`) sebelum pindah ke 4 laptop:
1. Jalankan `front_door`:
   `python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30`
2. Jalankan `worker`:
   `python implementasi/worker.py --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/val_w1.csv`
3. Uji satu request via `curl` ke `http://127.0.0.1:7501/predict` dengan body `{"item": 5}` — pastikan hasilnya `10`.
4. Uji endpoint kontrol: `GET /stats`, `POST /config`, dan `POST /stats/reset`.
5. Jalankan `bench_client`:
   `python implementasi/bench_client.py --n-requests 150 --concurrency 20 --csv-out results/val_bench.csv --fetch-stats`
   Bandingkan dengan acuan README (~161 req/s untuk `batch=8`, 1 worker; variasi kecil wajar karena perbedaan perangkat keras).
6. Validasi singkat mode ML nyata (`--model sklearn-digits` dan `--model sklearn-mlp` dengan `--item-mode sklearn-digits`).

---

## Langkah 2. Pengembangan Kode Tambahan (3 Des, ~3–4 jam)

Seluruh kode tambahan sudah dirancang dan diimplementasikan terpisah di folder `implementasi/` tanpa mengubah folder referensi asli:
1. **`implementasi/bench_client.py`:** Logging per-request ke CSV (`request_idx, send_ts, recv_ts, latency_ms, status_code, ok, error`) dan opsi `--fetch-stats` untuk membaca ringkasan `/stats`.
2. **`implementasi/worker.py`:** Dukungan `--log-csv` (mencatat `timestamp, worker_id, batch_id, batch_size, elapsed_ms, total_batches, total_items` untuk bukti pemerataan beban), opsi `--rcvhwm`, dan model pembanding `--model sklearn-mlp` (`MLPClassifier` ringan pada `load_digits` dengan `random_state=42`).
3. **`implementasi/front_door.py`:**
   - Penghitung `items_sent`, `avg_batch_size`, `retries_triggered`, dan `timeouts` pada `GET /stats`.
   - Endpoint `POST /stats/reset` dan `POST /config` agar `run_experiments.py` dapat mengubah `batch_size`, `batch_timeout_ms`, serta parameter *retry* secara otomatis antar-skenario tanpa restart proses di Laptop 1.
   - Fitur opsional *idempotent retry* berbasis `in_flight` (`--retry-timeout-ms`, `--max-retries`) dan kontrol *pre-fetching* (`--sndhwm`, `--immediate`).
4. **`implementasi/run_experiments.py`:** Skrip orkestrator otomatis yang menjalankan *warm-up* (dibuang) + 3–5 ulangan terukur per konfigurasi, memanggil `/stats/reset` sebelum tiap ulangan, menyimpan CSV mentah per ulangan, dan menghitung **rata-rata serta simpangan baku** ke `results/summary_<suite>.csv`.
5. **`implementasi/requirements.txt` & `implementasi/README.md`:** Panduan reproduksibilitas dan catatan kejujuran akademik.

---

## Langkah 3. Eksperimen Multi-Mesin Nyata (4–5 Des, ~6–8 jam)

Seluruh eksperimen inti dijalankan pada **jaringan nyata antar-laptop** (bukan `localhost`). Catat topologi di setiap tabel dan **ambil screenshot terminal/proses di tiap laptop** sebagai bukti implementasi (syarat wajib Bagian D.5 Panduan).

- **E1. Baseline & Efek Ukuran Batch (1 Worker — Laptop 1, 2, 4):**
  - `batch_size` $\in \{1, 2, 4, 8, 16, 32\}$, `batch_timeout_ms = 30`, `n_requests = 150`, `concurrency = 20`.
  - Otomatis via `python implementasi/run_experiments.py --suite e1 --base-url http://<IP_L1>:7501`.
- **E2. Efek Jendela Timeout pada Dua Tingkat Beban (1 Worker — Laptop 1, 2, 4):**
  - `batch_size = 8` tetap, `batch_timeout_ms` $\in \{5, 10, 30, 100\}$ pada `concurrency = 4` (beban rendah) dan `concurrency = 20` (beban tinggi).
  - Otomatis via `python implementasi/run_experiments.py --suite e2 --base-url http://<IP_L1>:7501`.
  - Tujuan: membuktikan pada beban rendah, latensi didominasi oleh waktu tunggu `timeout`.
- **E3. Efek Jumlah Worker & Pemerataan Beban (1, 2, dan 3 Worker — Laptop 1–4):**
  - Uji `1`, `2`, dan `3` worker di laptop terpisah dengan **tanpa batching (`batch_size=1`)** vs **dengan batching (`batch_size=8, timeout=30`)**.
  - Jalankan tiap `worker.py` dengan `--log-csv` untuk membuktikan pemerataan jumlah batch & item antar-node.
- **E4. Efek Rasio *Fixed Cost* terhadap *Per-Item Cost* (1–2 Worker):**
  - `batch_size = 8`, `timeout = 30`, variasi `--fixed-cost-ms` $\in \{0, 5, 20, 50\}$ (`--per-item-cost-ms 2`).
  - Tujuan: membuktikan manfaat batching bergantung pada proporsi *fixed cost*.
- **E5. Model ML Sungguhan (`sklearn-digits` & `sklearn-mlp`, `random_state=42`):**
  - Variasi `batch_size` $\in \{1, 4, 16\}$, naikkan `--n-requests` ke **500–1.000** agar efek komputasi model tidak tenggelam oleh *noise* RTT jaringan. Bandingkan pola dengan mode `synthetic`.
- **E6. Skenario Kegagalan Parsial — WAJIB (2 Worker — Laptop 1–4):**
  - **Penting:** Gunakan `--n-requests 1500` hingga `3000` (`concurrency = 20`) agar durasi uji ~6–12 detik dan fase sebelum–saat–sesudah kegagalan terekam jelas di CSV:
    1. **Kill / Putus Wi-Fi 1 Worker di tengah beban** (sekitar detik ke-3): catat jumlah HTTP 504 *timeout*, lonjakan p95/p99, dan redistribusi beban ke worker tersisa.
    2. **Matikan semua worker lalu nyalakan kembali:** amati apakah `front_door` pulih atau antrean tersumbat dan berapa request gagal.
    3. **Matikan `front_door` di tengah beban:** catat dampak langsung pada klien (*connection error*).
    4. **Worker lambat (*straggler*):** jalankan 1 worker dengan `--fixed-cost-ms 200` (10× lebih lambat dari worker lain) untuk mengamati *head-of-line blocking* / dampak *pre-fetching* ZeroMQ `PUSH` terhadap latensi p99.
    5. **Pembanding *retry* (nilai plus):** ulangi sub-skenario (a) dengan `--retry-timeout-ms 1500 --max-retries 1 --sndhwm 2 --immediate` pada `front_door.py`, lalu bandingkan tingkat error dan p99 terhadap mode tanpa *retry*.

**Aturan Pelaksanaan Eksperimen:**
- Jalankan **3–5 ulangan + buang 1 kali *warm-up*** untuk E1–E5 (E6 cukup 1–3 kali lari panjang).
- Simpan seluruh raw CSV dan log di `results/` serta sertakan di repositori.

---

## Langkah 4. Analisis Data & Visualisasi (5 Des malam, ~2 jam)

1. Buat minimal 4 grafik utama dari `results/summary_*.csv` dan raw CSV:
   - *Throughput* (req/s) vs. `batch_size` (E1 & E5).
   - Latensi **p50, p95, p99** vs. `batch_size` (E1).
   - *Throughput* vs. jumlah worker (dengan vs. tanpa batching) + grafik batang pemerataan beban per worker (E3).
   - Latensi p50/p95 vs. `batch_timeout_ms` pada beban rendah vs. beban tinggi (E2), serta *time-series* latensi sebelum–saat–sesudah worker dimatikan (E6).
2. Susun tabel ringkas rata-rata $\pm$ simpangan baku untuk E1–E6.
3. Rumuskan temuan utama: titik seimbang $(B, \tau)$, kapan batching justru merugikan, dan perilaku sistem saat kegagalan parsial.

---

## Langkah 5. Penulisan Laporan PDF 6–10 Halaman (6–7 Des, ~6–8 jam)

Susun laporan mengikuti struktur Bab pada Panduan Bagian D (gabungkan draf yang sudah disiapkan di folder `laporan/`):
1. **Pendahuluan & Rumusan Masalah (~1 halaman):** Gunakan [`laporan/bab1_pendahuluan_dan_rumusan_masalah.md`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/laporan/bab1_pendahuluan_dan_rumusan_masalah.md) (mencakup alasan mengapa masalah ini khas sistem terdistribusi: *no shared memory*, *no global clock*, *partial failure*).
2. **Studi Literatur (~1,5 halaman):** Gunakan [`laporan/studi_literatur.md`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/laporan/studi_literatur.md) (9 sumber primer IEEE: van Steen & Tanenbaum, Burns, Clipper, TF-Serving, BATCH, MArk, ZeroMQ Guide, Triton, Ray Serve + transparansi kode acuan).
3. **Desain Solusi (~2 halaman):** Gunakan [`laporan/bab4_desain_solusi.md`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/laporan/bab4_desain_solusi.md) (algoritma, justifikasi protokol HTTP + ZeroMQ, diagram arsitektur & alur pesan, variabel desain, dan keterbatasan).
4. **Eksperimen & Hasil (~3 halaman):** Topologi nyata 4 laptop (lengkap spesifikasi & screenshot), metodologi ulangan/warm-up, tabel/grafik E1–E6, pembahasan jawaban RM 1–3, dan 2–3 kalimat keterbatasan eksperimen.
5. **Kesimpulan & Saran (~0,5 halaman)** + **Daftar Pustaka IEEE**.

---

## Langkah 6. Finalisasi & Pengumpulan (7 Des, ~3 jam)

1. Uji ulang instalasi bersih di satu mesin dari `implementasi/requirements.txt` dan pastikan perintah di `implementasi/README.md` berjalan tanpa error.
2. Ekspor laporan ke **PDF** dan verifikasi panjangnya **6–10 halaman** (tanpa lampiran kode).
3. Latihan demo singkat: jalankan `front_door` + 2 worker, jalankan `bench_client` dengan `n_requests=1500`, lalu matikan 1 worker di tengah jalan dan tunjukkan log + hasil CSV.
4. Unggah PDF laporan dan arsip `.zip`/tautan repositori ke LMS **sebelum 8 Desember 2026 pukul 00:00 WIB** (beri margin waktu beberapa jam).

---

## Pembagian Kerja Kelompok (4 Anggota — Seimbang)

| Anggota | Tanggung Jawab Teknis & Eksperimen | Tanggung Jawab Penulisan Laporan |
|---|---|---|
| **Anggota 1** | Mengelola kode di `implementasi/`, validasi `localhost`, penyiapan `requirements.txt` & `README.md`. | Menulis **Bab 4 (Desain Solusi)** dan bagian transparansi kode. |
| **Anggota 2** | Operator eksperimen **E1, E2, E3** di jaringan 4 laptop nyata + pengumpulan log worker E3. | Menulis draf **Hasil & Pembahasan E1–E3**. |
| **Anggota 3** | Operator eksperimen **E4, E5, E6** (*fault injection*) + pengambilan **screenshot bukti** lintas laptop. | Menulis draf **Hasil & Pembahasan E4–E6** + keterbatasan eksperimen. |
| **Anggota 4** | Pembuatan grafik gabungan dari `results/` dan koordinator uji coba/latihan demo. | Menyelaraskan **Bab 1–3**, menggabungkan & menyunting PDF akhir (6–10 halaman) agar konsisten. |

---

## Mitigasi Risiko

- **Waktu sempit:** Prioritaskan **E1, E2, E3, dan E6** lebih dulu karena bobotnya paling menentukan di rubrik (30%). E4 dan E5 dijalankan setelah inti beres.
- **Variabilitas Wi-Fi:** Gunakan kabel LAN / hotspot khusus jika memungkinkan; lakukan 3–5 ulangan dan laporkan rata-rata serta simpangan baku secara jujur.
- **Pembeda kualitas:** Kombinasi analisis beban rendah (E2), rasio *fixed cost* (E4), *straggler* + *kill* worker pada beban panjang (E6), serta pembandingan dengan/tanpa *retry* + *HWM* memberikan kedalaman analisis level Magister.
