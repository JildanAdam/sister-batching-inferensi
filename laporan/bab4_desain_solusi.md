# Bab 4: Desain Solusi

Bagian ini memaparkan rancangan algoritma, pemilihan protokol komunikasi, arsitektur node terdistribusi, variabel desain yang dieksperimenkan, serta keterbatasan yang disengaja untuk menjawab rumusan masalah pada **Topik C.7: Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan**.

---

## 4.1 Algoritma dan Mekanisme Solusi

Untuk mengatasi masalah *resource and load management* pada layanan inferensi terdistribusi tanpa memori bersama dan tanpa jam global, solusi dirancang dengan tiga mekanisme utama:

### 1. *Dual-Trigger Dynamic Multi-Batching*
Mengadopsi pola penjadwal batch dinamis pada TensorFlow-Serving [4] dan konsep amortisasi biaya tetap pada Clipper [3], komponen `front_door` memisahkan penerimaan permintaan HTTP dari pengiriman tugas ke *worker* melalui antrean *in-memory* yang dilindungi *mutex* (`pending_lock`). Sebuah *thread* latar belakang (`batcher_loop`) membentuk batch menggunakan dua pemicu (*dual-trigger*):
- **Pemicu Ukuran (*Batch-Size Trigger*):** Jika jumlah permintaan di antrean mencapai $\ge B$ (`batch_size`), maksimal $B$ item segera dikeluarkan dan dikirim sebagai satu batch.
- **Pemicu Waktu (*Timeout Trigger*):** Jika jumlah item belum mencapai $B$, tetapi usia item tertua di antrean telah mencapai $\ge \tau$ (`batch_timeout_ms`), seluruh item yang tersedia tetap dikirim sebagai batch parsial agar latensi tunggu klien tetap terikat (*bounded wait latency*).

```text
LOOP setiap 2 ms:
  KUNCI pending_lock
    JIKA pending kosong: LANJUT
    usia_tertua <- waktu_sekarang() - pending[0].arrival_time
    JIKA panjang(pending) >= batch_size ATAU usia_tertua >= batch_timeout_s:
      batch <- ambil maksimal batch_size item dari depan pending
      hapus item tersebut dari pending
    SELAIN ITU: LANJUT
  BUKA pending_lock
  kirim {batch_id, batch} melalui ZMQ PUSH
```

Setiap permintaan diberi pengenal unik (`request_id`, UUIDv4) dan sebuah `Queue(maxsize=1)` pribadi pada tabel `waiters`. Ketika `result_collector_loop` menerima daftar hasil dari *worker*, setiap hasil dicocokkan ke `waiters[request_id]` sehingga *thread* HTTP klien yang bersangkutan langsung bangun dan mengembalikan respons JSON.

### 2. *Worker Pool* dan Distribusi Beban (*Load Balancing*)
Mengikuti pola *replicated load-balanced stateless services* dan *work queue systems* [2], setiap proses `worker` bersifat *stateless* per batch dan memuat salinan model ringan yang identik secara independen. Distribusi batch memanfaatkan mekanisme bawaan ZeroMQ `PUSH`/`PULL` (*Parallel Pipeline*) [7]: `front_door` melakukan `bind()` pada satu soket `PUSH`, sedangkan $N$ *worker* melakukan `connect()` dengan soket `PULL`. ZeroMQ secara otomatis mendistribusikan batch secara *round-robin* ke *worker* yang terhubung tanpa `front_door` perlu mengelola daftar alamat *worker* secara manual.

Untuk mengendalikan efek *pre-fetching* agresif pada `PUSH` yang dapat menyebabkan ketidakseimbangan beban saat ada *worker* lambat atau gagal [7], rancangan menyediakan parameter opsional `--sndhwm` (`ZMQ_SNDHWM`) guna membatasi antrean kirim per-*peer*, serta `--immediate` (`ZMQ_IMMEDIATE=1`) agar pesan tidak langsung diantrekan ke *peer* yang belum siap.

### 3. Mekanisme Ketahanan Kegagalan Opsional (*In-Flight Retry*)
Karena komunikasi ZeroMQ `PUSH`/`PULL` bersifat *transient* tanpa *acknowledgment* bawaan [1], [7], kematian satu *worker* di tengah pemrosesan menyebabkan seluruh item dalam batch tersebut menunggu hingga batas waktu HTTP (`10 s`, berakhir 504 *Gateway Timeout*). Sebagai ekstensi eksperimental, `front_door` menyediakan mekanisme *idempotent retry* opsional (`--retry-timeout-ms` dan `--max-retries`):
- Setiap batch yang dikirim dicatat dalam tabel `in_flight[batch_id]` beserta waktu kirim (`sent_at`) dan jumlah percobaan (`attempts`).
- *Thread* `retry_monitor_loop` memeriksa `in_flight` secara berkala; jika sebuah batch belum kembali melebihi `retry_timeout_ms` dan `attempts < max_retries`, batch yang sama dikirim ulang ke soket `PUSH`.
- Karena `waiters[request_id]` memakai `Queue(maxsize=1)` dengan `put_nowait`, jika hasil batch asli dan hasil *retry* sama-sama datang, hasil pertama yang dipakai dan duplikatnya diabaikan secara idempoten.

*(Catatan desain: pada ZeroMQ `PUSH`/`PULL`, pengiriman ulang tetap mengikuti round-robin ke peer yang aktif di level soket sehingga tidak dapat mengecualikan peer tertentu secara eksplisit seperti pola `ROUTER`/`DEALER` [7]. Keterbatasan ini dianalisis langsung pada skenario eksperimen kegagalan E6.)*

---

## 4.2 Protokol Komunikasi dan Justifikasi Pemilihan

Sistem menerapkan **arsitektur dual-protokol** yang memisahkan lapisan akses klien dari lapisan distribusi komputasi internal, selaras dengan pola *front-end switch* pada klaster server [1]:

1. **HTTP/REST + JSON (Klien $\leftrightarrow$ `front_door`, Port `7501`):**
   - **Justifikasi:** Memberikan *access transparency* [1] bagi klien melalui satu titik masuk standar (`POST /predict`), mendukung komunikasi *request–reply* sinkron yang mudah diuji dengan `curl` maupun *multithreaded benchmark client*, serta menyediakan antarmuka kontrol eksperimen (`GET /stats`, `POST /stats/reset`, dan `POST /config`).
2. **ZeroMQ `PUSH`/`PULL` di atas TCP + Serialisasi `pickle` (`front_door` $\leftrightarrow$ `worker`, Port `7510` & `7511`):**
   - **Justifikasi:** Komunikasi antar-node internal membutuhkan *overhead* rendah, antrean pesan asinkron (*message-oriented*) tanpa *broker* terpusat seperti pada MQTT/AMQP, dan kemampuan *worker* bergabung atau keluar secara dinamis tanpa mengubah konfigurasi `front_door` [1], [7].

| Kriteria | Arsitektur Terpilih (HTTP + ZMQ `PUSH`/`PULL`) | REST Murni ke Tiap Worker | MQTT (*Pub/Sub* Broker) |
|---|---|---|---|
| *Load Balancing* Otomatis | Bawaan `PUSH` *round-robin* [7] | Harus dibuat manual di *front-end* | Membutuhkan *shared subscription* (MQTT v5) + broker |
| *Overhead* Pesan Internal | Rendah (TCP + framing pesan biner `pickle`) | Tinggi (header HTTP + parsing JSON per batch) | Sedang (harus melewati proses broker terpisah) |
| Penambahan *Worker* Dinamis | Otomatis via `connect()` | Perlu registrasi alamat baru | Otomatis via *subscribe* |
| Risiko *Trade-off* | `PUSH` *pre-fetching* & tanpa *fault recovery* bawaan | *Health check* dan koneksi harus dikelola sendiri | *Single point of failure* & *hop* tambahan di broker |

---

## 4.3 Arsitektur Sistem, Peran Node, dan Alur Pesan

### Diagram Arsitektur 4 Mesin

```mermaid
flowchart LR
    C["Laptop 4: bench_client.py / run_experiments.py<br/>(Klien Konkuren & Pencatat CSV)"]
    subgraph L1["Laptop 1: front_door.py"]
        HTTP["Flask HTTP Server<br/>:7501 (/predict, /stats, /config)"]
        Q["Antrean In-Memory<br/>(pending + waiters)"]
        BAT["Thread batcher_loop<br/>(B atau timeout)"]
        RET["Thread retry_monitor_loop<br/>(Opsional in_flight)"]
        COL["Thread result_collector_loop"]
        ZPUSH["ZMQ PUSH (bind :7510)"]
        ZPULL["ZMQ PULL (bind :7511)"]
        HTTP --> Q --> BAT --> ZPUSH
        BAT -.-> RET -.-> ZPUSH
        ZPULL --> COL --> Q
    end
    W1["Laptop 2: worker.py (w1)<br/>ZMQ PULL -> Model -> ZMQ PUSH"]
    W2["Laptop 3: worker.py (w2)<br/>ZMQ PULL -> Model -> ZMQ PUSH"]
    W3["Laptop 4 (saat E3): worker.py (w3)<br/>ZMQ PULL -> Model -> ZMQ PUSH"]

    C -- "HTTP POST /predict (JSON)" --> HTTP
    HTTP -- "HTTP 200 / 504 (JSON)" --> C
    ZPUSH -- "Batch (pickle via TCP)" --> W1
    ZPUSH -- "Batch (pickle via TCP)" --> W2
    ZPUSH -- "Batch (pickle via TCP)" --> W3
    W1 -- "Hasil Batch (pickle)" --> ZPULL
    W2 -- "Hasil Batch (pickle)" --> ZPULL
    W3 -- "Hasil Batch (pickle)" --> ZPULL
```

### Diagram Alur Satu Permintaan (*Sequence Diagram*)

```mermaid
sequenceDiagram
    participant K as Klien (Laptop 4)
    participant H as Flask Handler (L1)
    participant B as Batcher Thread (L1)
    participant W as Worker Node (L2/L3)
    participant R as Result Collector (L1)

    K->>H: POST /predict {"item": x}
    H->>H: Buat request_id & Queue(1), simpan ke pending
    Note over H: Blocking tunggu Queue (maks 10s)
    Note over B: Tunggu len(pending) >= B ATAU usia >= tau
    B->>W: ZMQ PUSH {batch_id, items[1..k]}
    W->>W: Eksekusi model 1x untuk k item (fixed + k*item cost)
    W->>R: ZMQ PUSH {batch_id, worker_id, results[1..k]}
    R->>H: put_nowait(result) ke waiters[request_id]
    H-->>K: HTTP 200 {"request_id": ..., "result": y}
    Note over K,W: Jika worker mati & tidak ada retry -> HTTP 504 setelah 10s
```

### Peran Setiap Node dalam Topologi Nyata

| Mesin | Peran Utama | Port / Koneksi | Catatan Konfigurasi |
|---|---|---|---|
| **Laptop 1** | *Coordinator / Front Door* (`front_door.py`) | `bind` TCP `:7501` (HTTP), `:7510` (task), `:7511` (result) | Mengelola antrean batch, timer $\tau$, `/stats`, dan `/config`. |
| **Laptop 2** | *Worker Node 1* (`worker.py --worker-id w1`) | `connect` ke `tcp://<IP_L1>:7510` & `:7511` | Eksekusi model (`synthetic`, `sklearn-digits`, `sklearn-mlp`) + log CSV. |
| **Laptop 3** | *Worker Node 2* (`worker.py --worker-id w2`) | `connect` ke `tcp://<IP_L1>:7510` & `:7511` | Eksekusi model paralel; target uji *kill* / *straggler* pada E6. |
| **Laptop 4** | *Benchmark Client* (`run_experiments.py`) & *Worker 3* (khusus E3) | Kirim HTTP ke `http://<IP_L1>:7501` | Tetap menjadi pengirim beban di seluruh skenario agar RTT klien konsisten. |

---

## 4.4 Variabel Desain yang Diuji

| Variabel Desain | Rentang Nilai Uji | Skenario Terkait | Tujuan Pengukuran |
|---|---|---|---|
| **Ukuran Batch Maksimum ($B$)** | `1, 2, 4, 8, 16, 32` | E1, E3, E5 | Mengukur kurva *speedup* *throughput* dan titik jenuh amortisasi *fixed cost*. |
| **Jendela Timeout ($\tau$)** | `5, 10, 30, 100` ms | E2 | Mengukur dominasi waktu tunggu di beban rendah (`concurrency=4`) vs. beban tinggi (`20`). |
| **Jumlah Worker ($N$)** | `1, 2, 3` node fisik | E3 | Membandingkan skalabilitas horizontal tanpa batching vs. kombinasi batching + multi-node. |
| **Rasio $C_{\text{fixed}} / C_{\text{item}}$** | `fixed-cost-ms` `0, 5, 20, 50` ms (`per-item=2` ms) | E4 | Membuktikan sensitivitas manfaat batching terhadap komponen biaya tetap. |
| **Jenis Model Inferensi** | `synthetic`, `sklearn-digits` (`LogisticRegression`), `sklearn-mlp` (`MLPClassifier`) | E1–E5 | Memvalidasi efek batching pada beban deterministik dan beban komputasi ML nyata. |
| **Parameter HWM & *Retry*** | Default (`sndhwm=1000`, tanpa retry) vs. `sndhwm=2, immediate, retry=1500ms` | E6 | Mengamati *blast radius* kegagalan *worker*, efek *straggler*, dan efektivitas *retry*. |

---

## 4.5 Keterbatasan Desain yang Disengaja dan Transparansi Kode

1. **Antrean *In-Memory* Tanpa Persistensi:** `pending` dan `waiters` disimpan di RAM `front_door`. Jika proses `front_door` dimatikan, permintaan yang sedang menunggu gagal seketika (*single point of failure*). Ini sengaja dipertahankan karena fokus Topik C.7 adalah *resource and load management*, bukan keandalan *message broker* persisten.
2. **Polling 2 ms pada `batcher_loop`:** Pengambilan batch memakai `time.sleep(0.002)` alih-alih *event-driven* (`threading.Condition`), yang cukup presisi untuk jendela $\tau$ puluhan milidetik namun menambah *jitter* $\le 2\text{ ms}$.
3. **Pelatihan Ulang Model Independen:** Pada mode `sklearn-digits` dan `sklearn-mlp`, tiap proses melatih model secara lokal dengan `random_state=42` agar tidak perlu mengirim bobot model lewat jaringan saat *startup*.
4. **Keterbatasan `PUSH`/`PULL` saat Kegagalan:** Sesuai ZeroMQ Guide [7], soket `PUSH` tidak mendeteksi *worker* yang *hang* secara seketika dan tidak mendukung pengecualian *peer* tertentu saat *retry*.

**Transparansi Sumber Kode:**  
Basis arsitektur (`front_door.py`, `worker.py`, `bench_client.py`) diadaptasi secara terbuka dari kode acuan praktikum pada [`code/ZMQ/batching_inferensi/`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/code/ZMQ/batching_inferensi/README.md). Kode acuan tersebut dipertahankan utuh, sementara kelompok mengembangkan ekstensi mandiri pada folder [`implementasi/`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/implementasi/README.md) berupa pencatatan CSV per-request dan per-worker, endpoint kontrol `/stats/reset` dan `/config`, orkestrator pengulangan otomatis `run_experiments.py`, model pembanding `sklearn-mlp`, serta opsi kendali HWM dan *in-flight retry*.
