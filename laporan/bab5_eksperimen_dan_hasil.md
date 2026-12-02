# Bab 5: Eksperimen dan Hasil

Bagian ini menyajikan topologi pengujian nyata, metodologi pengukuran, serta hasil eksperimen beserta analisisnya untuk menjawab Rumusan Masalah 1–3 pada **Topik C.7: Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan**.

---

## 5.1 Topologi Pengujian, Spesifikasi Lingkungan, dan Metodologi

Seluruh eksperimen dijalankan secara nyata pada jaringan nirkabel *peer-to-peer* melalui **Hotspot HP (SSID `F97F`, Gateway `10.19.165.85`)** dengan alamat koordinator `front_door` di Laptop 1 (`10.19.165.207`, port HTTP `7501`, ZMQ PUSH `7510`, ZMQ PULL `7511`).

| Node | Peran | CPU & RAM | OS & Python | Koneksi |
|---|---|---|---|---|
| **Laptop 1** | *Front-Door Coordinator* (`front_door.py`) | Intel Core i5-12500H (12C/16T), RAM 15,68 GB | Windows 11 (`10.0.26300`), Python `3.10.11` | Wi-Fi (`10.19.165.207`) |
| **Laptop 2** | *Worker 1* (`worker.py --worker-id w1`) | Intel Core i5-13450HX (10C/16T), RAM 15,8 GB | Windows 11 (`10.0.26300`), Python `3.10.10` | Wi-Fi 6E AX211 (`10.19.165.10`) |
| **Laptop 3** | *Worker 2* (`worker.py --worker-id w2`) | Intel Core i5-11400H @ 2,70 GHz (6C/12T), RAM 15,7 GB | Windows 11 (`10.0.26200`), Python `3.13.3` | Wi-Fi 6 MT7921 (`72,2 Mbps`) |
| **Laptop 4** | *Benchmark Client* & *Worker 3* (E3) | Intel Core i5-6300U @ 2,40 GHz (2C/4T), RAM 7,84 GiB | Windows 10 Pro (`19045`), Python `3.13.3` | Wi-Fi 6 MT7921 (`10.19.165.196`) |

**Metodologi Pengukuran:**
- Setiap skenario pada **E1** dan **E2** dijalankan dengan **1 kali *warm-up* (dibuang)** diikuti **3 kali ulangan terukur** (`n_requests = 150` per ulangan), lalu dilaporkan nilai **rata-rata $\pm$ simpangan baku**.
- Latensi diukur secara *end-to-end* dari sisi klien (`bench_client.py`), sehingga mencakup waktu tunggu pembentukan *batch* di `front_door`, pengiriman jaringan Wi-Fi, pemrosesan di `worker` (`fixed_cost_ms = 20`, `per_item_cost_ms = 2`), serta pengembalian respons HTTP.

---

## 5.2 Eksperimen E1: *Baseline* dan Efek Ukuran *Batch* (1 *Worker*)

Eksperimen E1 menguji variasi batas ukuran *batch* ($B \in \{1, 2, 4, 8, 16, 32\}$) dengan jendela waktu tunggu tetap ($\tau = 30\text{ ms}$), `concurrency = 20`, dan 1 *worker* (`w1` di Laptop 2; Laptop 3 mati).

| Skenario | $B$ | *Throughput* (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Rata-rata *Batch* Aktual | *Error* (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `bs1_tau30` | 1 | 23,70 $\pm$ 1,10 | 799,21 $\pm$ 11,38 | 1037,71 $\pm$ 218,51 | 1167,29 $\pm$ 167,30 | 1,000 | 0,00 |
| `bs2_tau30` | 2 | 36,16 $\pm$ 0,75 | 533,01 $\pm$ 3,33 | 611,99 $\pm$ 15,55 | 645,81 $\pm$ 15,37 | 1,925 | 0,00 |
| `bs4_tau30` | 4 | 43,71 $\pm$ 0,65 | 435,38 $\pm$ 12,29 | 540,56 $\pm$ 32,18 | 611,37 $\pm$ 79,67 | 3,148 | 0,00 |
| **`bs8_tau30`** | **8** | **53,25 $\pm$ 1,63** | **351,15 $\pm$ 14,45** | **434,04 $\pm$ 20,41** | **439,18 $\pm$ 21,73** | **5,898** | **0,00** |
| `bs16_tau30` | 16 | 50,89 $\pm$ 0,85 | 368,13 $\pm$ 10,02 | 482,53 $\pm$ 51,10 | 491,62 $\pm$ 55,67 | 7,846 | 0,00 |
| `bs32_tau30` | 32 | 50,07 $\pm$ 2,11 | 369,77 $\pm$ 11,07 | 468,99 $\pm$ 52,62 | 484,65 $\pm$ 51,93 | 8,077 | 0,00 |

**Analisis Hasil E1:**
1. **Amortisasi Biaya Tetap (*Fixed Cost*):** Mengaktifkan *batching* dari $B=1$ (*baseline* tanpa *batching*) ke $B=8$ meningkatkan *throughput* sebesar **2,25×** (`23,70` $\rightarrow$ `53,25 req/s`) sekaligus **menurunkan** latensi p50 sebesar **56,1%** (`799,21` $\rightarrow$ `351,15 ms`) dan p99 sebesar **62,4%** (`1167,29` $\rightarrow$ `439,18 ms`). Hal ini mengonfirmasi prinsip amortisasi biaya tetap pada Clipper [3] dan TensorFlow-Serving [4]: penghematan biaya tetap `20 ms` per pemanggilan *worker* jauh lebih besar daripada tambahan waktu tunggu pembentukan *batch* ($\le 30\text{ ms}$), sehingga antrean di *worker* tidak menumpuk.
2. **Titik Jenuh di Atas $B=8$:** Menaikkan batas $B$ ke 16 dan 32 tidak lagi meningkatkan *throughput* (`50,89` dan `50,07 req/s`), dan ukuran *batch* aktual mentok di **`7,85–8,08` item**. Pada `concurrency = 20` di jaringan hotspot Wi-Fi, jendela `tau = 30 ms` hampir selalu habis lebih dulu sebelum 16 atau 32 permintaan terkumpul di antrean `front_door`, sehingga $B=8, \tau=30\text{ ms}$ menjadi titik keseimbangan terbaik pada E1.

*(Bukti tangkapan layar Laptop 4: `screenshots/laptop4/e1_hasil_20261202_151822.png`; konfirmasi sisi worker pada `results/laptop2_w1/e1_w1.csv`: total `1.352` batch / `3.601` item terproses dengan rata-rata waktu eksekusi worker `63,11 ms` per batch.)*

![Grafik E1: Throughput dan Latensi vs. Ukuran Batch](grafik/fig1_e1_batch_size.png)

---

## 5.3 Eksperimen E2: Efek Jendela *Timeout* pada Beban Rendah vs. Tinggi (1 *Worker*)

Eksperimen E2 mempertahankan $B=8$ dan memvariasikan jendela *timeout* ($\tau \in \{5, 10, 30, 100\}\text{ ms}$) pada dua tingkat konkurensi: **beban rendah (`concurrency = 4`)** dan **beban tinggi (`concurrency = 20`)**.

| Skenario | Konkurensi | $\tau$ (ms) | *Throughput* (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Rata-rata *Batch* | *Error* (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `conc4_bs8_tau5` | 4 | 5 | 25,45 $\pm$ 1,98 | 151,35 $\pm$ 5,43 | 229,88 $\pm$ 24,95 | 256,91 $\pm$ 49,20 | 2,218 | 0,00 |
| `conc4_bs8_tau10` | 4 | 10 | 24,69 $\pm$ 0,26 | 149,54 $\pm$ 1,38 | 221,87 $\pm$ 8,53 | 314,45 $\pm$ 52,30 | 2,595 | 0,00 |
| `conc4_bs8_tau30` | 4 | 30 | 20,48 $\pm$ 0,59 | 189,39 $\pm$ 5,67 | 268,38 $\pm$ 10,34 | 333,86 $\pm$ 41,68 | 3,734 | 0,00 |
| `conc4_bs8_tau100` | 4 | 100 | 15,39 $\pm$ 0,48 | 248,53 $\pm$ 1,67 | 325,66 $\pm$ 38,13 | 373,77 $\pm$ 33,82 | 3,947 | 0,00 |
| `conc20_bs8_tau5` | 20 | 5 | 44,37 $\pm$ 2,61 | 416,30 $\pm$ 22,58 | 571,00 $\pm$ 12,72 | 599,16 $\pm$ 30,45 | 3,985 | 0,00 |
| `conc20_bs8_tau10` | 20 | 10 | 45,58 $\pm$ 2,89 | 405,18 $\pm$ 23,93 | 513,54 $\pm$ 38,90 | 544,67 $\pm$ 34,57 | 4,623 | 0,00 |
| **`conc20_bs8_tau30`** | **20** | **30** | **47,37 $\pm$ 1,71** | **396,02 $\pm$ 16,54** | **501,26 $\pm$ 41,40** | **517,46 $\pm$ 30,40** | **5,858** | **0,00** |
| `conc20_bs8_tau100` | 20 | 100 | 49,00 $\pm$ 2,66 | 384,02 $\pm$ 8,60 | 543,89 $\pm$ 73,89 | 608,64 $\pm$ 111,65 | 6,719 | 0,00 |

**Analisis Hasil E2 (Menjawab RM 1):**
1. **Beban Rendah (`concurrency = 4 < B = 8`) Didominasi *Timeout*:** Karena jumlah klien konkuren lebih kecil daripada $B=8$, pemicu ukuran *batch* hampir tidak pernah tercapai sehingga setiap *batch* terpaksa menunggu hingga $\tau$ habis (sesuai model analitik BATCH [5]). Akibatnya, memperbesar $\tau$ dari `5 ms` ke `100 ms` justru **menurunkan *throughput* sebesar 39,5%** (`25,45` $\rightarrow$ `15,39 req/s`) dan **menaikkan p50 sebesar +97,18 ms** (`151,35` $\rightarrow$ `248,53 ms`).
2. **Beban Tinggi (`concurrency = 20`) Membentuk *Trade-Off* Klasik:** Memperbesar $\tau$ dari `5 ms` ke `30 ms` menaikkan ukuran *batch* aktual (`3,99` $\rightarrow$ `5,86`) sehingga *throughput* naik (`44,37` $\rightarrow$ `47,37 req/s`) dan **p99 turun** (`599,16` $\rightarrow$ `517,46 ms`). Namun pada $\tau = 100\text{ ms}$, tambahan *throughput* sangat tipis (`49,00 req/s`), sementara **p99 melonjak kembali ke `608,64 ms`** (dengan simpangan baku tinggi `111,65 ms`).
3. **Kesimpulan Titik Seimbang:** Untuk beban tinggi, **`B = 8, tau = 30 ms`** memberikan kombinasi *throughput* tinggi dan *tail latency* p99 terendah (`517,46 ms`). Sebaliknya, pada beban rendah, *timeout* statis yang besar merugikan, sehingga jendela ketat (`5–10 ms`) atau pengendali adaptif seperti AIMD pada Clipper [3] lebih ideal.

*(Bukti tangkapan layar Laptop 4: `screenshots/laptop4/e2_1w-hasil_20261202_152425.png`; konfirmasi sisi worker pada `results/laptop2_w1/e2_w1.csv`: total `1.297` batch / `4.800` item terproses dengan rata-rata waktu eksekusi worker `81,52 ms` per batch.)*

![Grafik E2: Throughput dan Latensi vs. Timeout pada Beban Rendah dan Tinggi](grafik/fig2_e2_timeout_beban.png)

---

## 5.4 Eksperimen E3: Skalabilitas Multi-*Worker* dan Pemerataan Beban

Eksperimen E3 menguji skalabilitas horizontal pada **1, 2, dan 3 *worker*** di mesin fisik terpisah (Laptop 2 `w1`, Laptop 3 `w2`, dan Laptop 4 `w3`) dengan membandingkan mode **tanpa *batching* (`bs=1`)** dan **dengan *batching* (`bs=8`, $\tau=30\text{ ms}$)** pada beban `n_requests = 150`, `concurrency = 20`. *(Catatan: pada konfigurasi yang diulang karena fluktuasi awal Wi-Fi, tabel di bawah mengambil lari stabil terakhir pada `summary_e3.csv`.)*

| Konfigurasi | *Worker* ($N$) | $B$ | *Throughput* (req/s) | *Speedup* vs `1w_bs1` | p50 (ms) | p95 (ms) | p99 (ms) | Rata-rata *Batch* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `1w_bs1` | 1 | 1 | 21,18 $\pm$ 0,02 | 1,00× | 927,64 | 986,42 | 1007,68 | 1,000 |
| `1w_bs8` | 1 | 8 | 46,86 $\pm$ 0,97 | 2,21× | 408,26 | 476,12 | 491,17 | 5,787 |
| `2w_bs1` | 2 | 1 | 40,88 $\pm$ 0,43 | 1,93× | 381,54 | 688,41 | 767,13 | 1,000 |
| **`2w_bs8`** | **2** | **8** | **85,58 $\pm$ 3,83** | **4,04×** | **214,54** | **371,10** | **396,64** | **6,431** |
| `3w_bs1` | 3 | 1 | 57,60 $\pm$ 0,58 | 2,72× | 317,54 | 485,59 | 535,60 | 1,000 |
| `3w_bs8` | 3 | 8 | 82,96 $\pm$ 4,96 | 3,92× | 189,03 | 357,70 | 368,90 | 5,949 |

### Bukti Pemerataan Beban Antar-*Worker* (Konfigurasi 3 *Worker*)

Berdasarkan log CSV masing-masing *worker* (`results/laptop2_w1/`, `results/laptop3_w2/`, `results/laptop4_w3/`), distribusi beban oleh mekanisme *round-robin* ZeroMQ `PUSH`/`PULL` pada konfigurasi 3 *worker* terbagi hampir merata sempurna:

| Skenario | *Worker* `w1` (Laptop 2) | *Worker* `w2` (Laptop 3) | *Worker* `w3` (Laptop 4) | Total |
|---|---|---|---|---|
| `3w_bs1` | 149 batch (**33,3%**) / 149 item | 149 batch (**33,3%**) / 149 item | 150 batch (**33,5%**) / 150 item | 448 batch / 448 item |
| `3w_bs8` | 37 batch (**33,0%**) / 218 item (36,6%) | 37 batch (**33,0%**) / 205 item (34,4%) | 38 batch (**33,9%**) / 173 item (29,0%) | 112 batch / 596 item |

**Analisis Hasil E3 (Menjawab RM 2):**
1. **Sinergi *Batching* + Multi-*Node*:** Tanpa *batching* (`bs=1`), menambah *worker* dari 1 $\rightarrow$ 2 $\rightarrow$ 3 menghasilkan peningkatan *throughput* hampir linear (`1,00×` $\rightarrow$ `1,93×` $\rightarrow$ `2,72×`). Namun, kombinasi *batching* + 2 *worker* (`2w_bs8`) mencapai **`85,58 req/s`** (**4,04×** *baseline*), atau **1,49× lebih tinggi daripada 3 *worker* tanpa *batching*** (`57,60 req/s`). Ini membuktikan *batching* dan penambahan *node* saling melengkapi.
2. **Pemerataan Beban:** Pada `3w_bs1` maupun `3w_bs8`, jumlah *batch* yang diterima `w1`, `w2`, dan `w3` hampir identik (~33% per *node*), memverifikasi bahwa ZeroMQ `PUSH`/`PULL` membagi beban secara adil tanpa *front_door* perlu memilih *worker* secara manual [7].
3. **Titik Jenuh pada `3w_bs8`:** Pada `3w_bs8`, *throughput* (`82,96 req/s`) tidak melampaui `2w_bs8` (`85,58 req/s`), meski latensi p50 dan p99 tetap membaik (`189,03 ms` dan `368,90 ms`). Penyebabnya adalah *bottleneck* berpindah dari kapasitas komputasi *worker* ke titik tunggal `front_door` dan kontensi jaringan nirkabel Hotspot HP (ditambah ko-lokasi `w3` dan `bench_client` di Laptop 4 yang hanya memiliki 2 *core* CPU).

![Grafik E3: Skalabilitas Multi-Worker dan Pemerataan Beban](grafik/fig3_e3_skalabilitas_load_balancing.png)

## 5.5 Eksperimen E4: Efek Rasio *Fixed Cost* terhadap *Per-Item Cost*

Eksperimen E4 menguji pengaruh besarnya biaya tetap per *batch* (`fixed_cost_ms` $\in \{0, 5, 20, 50\}\text{ ms}$) dengan `per_item_cost_ms = 2 ms`, $B = 8$, $\tau = 30\text{ ms}$, `n_requests = 150`, dan `concurrency = 20` pada **1 *worker* (`w1`)**.

| Skenario | *Fixed Cost* (ms) | *Throughput* (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Rata-rata *Batch* | *Mean Elapsed* `w1` (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `e4_fixed0_bs8_tau30` | 0 | 73,85 $\pm$ 1,35 | 256,81 | 321,62 | 349,02 | 6,167 | 73,41 |
| `e4_fixed5_bs8_tau30` | 5 | 49,93 $\pm$ 5,54 | 364,31 | 441,13 | 693,80 | 5,869 | 100,81 |
| `e4_fixed20_bs8_tau30` | 20 | 48,30 $\pm$ 2,84 | 395,45 | 490,64 | 506,53 | 5,698 | 112,18 |
| `e4_fixed50_bs8_tau30` | 50 | 35,66 $\pm$ 1,67 | 544,30 | 595,92 | 641,82 | 5,280 | 145,00 |

**Analisis Hasil E4:**
1. **Sensitivitas terhadap *Fixed Cost*:** Kenaikan *fixed cost* dari `0 ms` ke `50 ms` menurunkan *throughput* dari `73,85` menjadi `35,66 req/s` dan menggandakan waktu eksekusi rata-rata di `w1` (`73,41` $\rightarrow$ `145,00 ms`). Namun, pada `fixed = 50 ms`, *batching* ($B=8$, rata-rata aktual `5,28`) tetap menjaga *throughput* di `35,66 req/s`—jauh lebih tinggi dibandingkan jika tanpa *batching* (di mana tiap item harus membayar penuh `50 + 2 = 52 ms`, membatasi *throughput* teoretis maksimal di bawah `~19 req/s`).
2. **Efek Granularitas Timer OS pada `fixed = 5 ms` vs `20 ms`:** Nilai *throughput* dan *mean elapsed* pada `fixed = 5 ms` (`49,93 req/s`, `100,81 ms`) sangat berdekatan dengan `fixed = 20 ms` (`48,30 req/s`, `112,18 ms`). Hal ini disebabkan resolusi *timer* bawaan Windows (`time.sleep`) yang berada di kisaran `~15,6 ms`, sehingga tidur `5 ms` di *worker* secara efektif tertahan sekitar `~15 ms` sebelum *thread* kembali dijadwalkan.

![Grafik E4: Pengaruh Fixed Cost terhadap Throughput dan Latensi](grafik/fig4_e4_fixed_cost.png)

## 5.6 Eksperimen E5: Beban Kerja Model ML Sungguhan (`sklearn-digits` & `sklearn-mlp`)

Eksperimen E5 memvalidasi efek *batching* pada beban kerja inferensi model *machine learning* ringan nyata (`load_digits()`, `random_state=42`) dengan `n_requests = 500`, `concurrency = 20`, $\tau = 30\text{ ms}$, dan $B \in \{1, 4, 16\}$ pada **1 *worker* (`w1`)**:

| Model | $B$ | *Throughput* (req/s) | *Speedup* vs `bs=1` | p50 (ms) | p95 (ms) | p99 (ms) | Rata-rata *Batch* |
|---|---:|---:|---:|---:|---:|---:|---:|
| `sklearn-digits` (`LogisticRegression`) | 1 | 59,88 $\pm$ 0,14 | 1,00× | 330,59 | 386,54 | 423,03 | 1,000 |
| **`sklearn-digits`** | **4** | **107,74 $\pm$ 12,71** | **1,80×** | **163,49** | **300,14** | **393,15** | **3,600** |
| `sklearn-digits` | 16 | 96,57 $\pm$ 12,66 | 1,61× | 175,36 | 350,41 | 495,54 | 7,207 |
| `sklearn-mlp` (`MLPClassifier`) | 1 | 59,91 $\pm$ 1,39 | 1,00× | 325,48 | 409,20 | 470,57 | 1,000 |
| **`sklearn-mlp`** | **4** | **105,42 $\pm$ 4,30** | **1,76×** | **158,25** | **273,45** | **341,86** | **3,571** |
| `sklearn-mlp` | 16 | 98,93 $\pm$ 4,69 | 1,65× | 181,22 | 305,57 | 382,06 | 7,265 |

**Analisis Hasil E5:**
1. **Amortisasi *Overhead* Nyata (bukan Sekadar `sleep`):** Dari log `w1`, rata-rata waktu eksekusi `.predict()` sangat singkat: **`0,535 ms`** per *batch* pada `sklearn-digits` dan **`0,794 ms`** per *batch* pada `sklearn-mlp`. Meskipun komputasi model di bawah 1 ms, *batching* dari $B=1$ ke $B=4$ tetap menaikkan *throughput* **1,80×** (`107,74 req/s`) dan memangkas p50 sebesar **50,5–51,4%**. Ini membuktikan bahwa pada model ML ringan terdistribusi, *batching* terutama mengamortisasi *fixed cost* serialisasi `pickle`, pemanggilan `ZMQ`, serta *overhead* pemanggilan *array* NumPy/BLAS [3], [4].
2. **Mengapa `bs=4` Lebih Baik daripada `bs=16`:** Karena waktu komputasi *worker* sangat cepat (`< 1 ms`), memperbesar $B$ ke 16 justru memaksa `front_door` menunggu lebih lama (mendekati batas $\tau=30\text{ ms}$, dengan ukuran *batch* aktual `~7,2`), sehingga *throughput* turun ke `96,57–98,93 req/s` dan latensi ekor p99 memburuk. Oleh karena itu, model ringan berkecepatan tinggi paling optimal memakai ukuran *batch* kecil–menengah ($B=4$).

![Grafik E5: Perbandingan Model ML Ringan sklearn-digits dan sklearn-mlp](grafik/fig5_e5_model_ml.png)

## 5.7 Eksperimen E6: Skenario Kegagalan Parsial (*Fault Injection*)

Eksperimen E6 menguji ketahanan sistem pada beban panjang (`n_requests = 1500`, `concurrency = 20`, $B=8$, $\tau=30\text{ ms}$) dengan 2 *worker* (`w1` dan `w2`) melalui lima sub-skenario gangguan yang dipicu pada **detik ke-3** menggunakan **`Ctrl+C`**:

| Sub-Skenario | Deskripsi Gangguan | *Throughput* (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | *Error* (%) | *Timeouts* / *Retries* |
|---|---|---:|---:|---:|---:|---:|---:|
| **E6a** (`kill_w2_noretry`) | Matikan `w2` di detik ke-3 (tanpa *retry*) | 73,86 | 238,55 | 331,57 | 383,79 | 0,47 | 7 / 0 |
| **E6b** (`kill_all_workers`) | Matikan `w1` + `w2` 4 detik, lalu nyalakan lagi | 67,88 | 214,43 | 349,57 | 385,49 | 0,80 | 12 / 0 |
| **E6c** (`kill_frontdoor`) | Matikan `front_door` di detik ke-3 | 14,84 | 206,12 | 345,98 | 2391,67 | 34,53 | 0 / 0 *(518 conn err)* |
| **E6d** (`straggler`) | `w2` lambat (`fixed=200 ms`, 10× `w1`) | 49,97 | 309,89 | 627,51 | 665,69 | 0,53 | 8 / 0 |
| **E6e** (`kill_w2_retry`) | Ulangi E6a dengan `sndhwm=2`, `immediate`, `retry=1500 ms` | 70,83 | 281,73 | 468,73 | 524,74 | **0,00** | **0 / 1** |

**Analisis Hasil E6 (Menjawab RM 3):**
1. **Dampak *Blast Radius* pada E6a:** Ketika `w2` dimatikan mendadak (`Ctrl+C`), terdapat **7 permintaan (0,47%)** yang mengalami HTTP 504 *timeout* karena berada dalam satu *batch* yang sedang dipegang `w2` (membuktikan *amplified blast radius* pada sistem *batching* tanpa *retry* [7]). Sementara itu, `w1` langsung menyerap sisa beban (`150` *batch* / `902` item).
2. **Pemulihan Otomatis Antrean pada E6b:** Mematikan seluruh *worker* selama ~4 detik hanya menyebabkan **12 *timeout* (0,80%)**. Begitu `w1` dan `w2` dinyalakan kembali, soket ZeroMQ `PULL` otomatis tersambung ulang ke `front_door` dan antrean kembali mengalir tanpa *deadlock*.
3. ***Single Point of Failure* pada E6c:** Mematikan `front_door` menyebabkan **518 permintaan gagal (34,53%)** dengan lonjakan p99 hingga **`2391,67 ms`**, membuktikan bahwa *front-end* tunggal dengan antrean *in-memory* merupakan titik kegagalan tunggal (*single point of failure*).
4. ***Head-of-Line Blocking* pada *Straggler* (E6d):** Karena ZeroMQ `PUSH` mendistribusikan *batch* secara *round-robin* tanpa memeriksa beban *worker* [7], `w1` dan `w2` tetap menerima jumlah *batch* yang persis sama (**128 *batch* masing-masing**), meskipun `w2` rata-rata memakan `214,84 ms/batch` dibanding `w1` `115,86 ms/batch`. Akibatnya, *throughput* turun dari `~85,6 req/s` (E3 `2w_bs8`) menjadi **`49,97 req/s`** dan p99 melonjak ke **`665,69 ms`**.
5. **Efektivitas *In-Flight Retry* + HWM pada E6e:** Mengaktifkan `--sndhwm 2 --immediate --retry-timeout-ms 1500 --max-retries 1` berhasil menekan tingkat kegagalan menjadi **0,00% (1500/1500 sukses, 0 *timeout*, 1 *retry*)**. *Batch* yang terputus di `w2` dikirim ulang ke `w1` setelah 1,5 detik, dengan konsekuensi latensi maksimum *batch* tersebut mencapai `1900,1 ms`.

![Grafik E6: Perbandingan Skenario Kegagalan dan Time-Series E6a vs E6e](grafik/fig6_e6_fault_injection.png)

---

## 5.8 Keterbatasan Eksperimen

1. **Variabilitas Jaringan Nirkabel & Heterogenitas Perangkat:** Pengujian dilakukan melalui Hotspot HP (`F97F`) dengan empat laptop berspesifikasi CPU yang berbeda-beda (mulai dari 2 *core* pada Laptop 4 hingga 12 *core* pada Laptop 1), sehingga memengaruhi variasi *throughput* dan latensi ekor antar-ulangan.
2. **Granularitas Timer OS & Metode Terminasi:** Pada Windows, resolusi `time.sleep()` (~`15,6 ms`) memengaruhi skenario *fixed cost* kecil (`5 ms` pada E4), sedangkan terminasi proses pada E6 dilakukan dengan `Ctrl+C` (penutupan soket TCP yang rapi oleh OS) sehingga belum menguji putus jaringan fisik (*hard Wi-Fi disconnect*) di mana deteksi TCP lebih lambat.
3. **Jumlah Ulangan Terbatas:** Sesuai jadwal pengerjaan satu minggu, setiap skenario E1–E5 diulang 3 kali (+ 1 *warm-up*) dan E6 dijalankan 1 kali lari panjang (`1500` permintaan) per sub-skenario.
