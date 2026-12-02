# Studi Literatur: Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan (Topik C.7)

Dokumen ini merupakan hasil kajian literatur primer (*primary-source literature review*) untuk Tugas Akhir Mata Kuliah **Sistem Terdistribusi** — **Topik C.7: Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan** (*Resource and Load Management*). Seluruh klaim teknis ditelusuri langsung ke buku teks acuan, artikel ilmiah konferensi (*peer-reviewed*), serta dokumentasi teknis resmi, dengan format sitasi **IEEE**.

---

## 1. Kajian Sumber Literatur Primer

### 1.1 Arsitektur Klaster Server, *Request Dispatching*, dan Komunikasi Berbasis Pesan — van Steen & Tanenbaum (2020) [1]

**Ringkasan Temuan Utama:**  
Van Steen dan Tanenbaum [1] (Bab 3.4, hlm. 141–148) menjelaskan bahwa klaster server di jaringan lokal umumnya diorganisasi dengan sebuah *front-end* (*switch* atau *request dispatcher*) yang menyediakan satu titik akses transparan dan mendistribusikan permintaan ke sekumpulan server aplikasi menggunakan kebijakan seperti *round-robin* atau *content-aware distribution*, namun berisiko menjadi *bottleneck* bila seluruh lalu lintas dan *state* koneksi harus diproses di sana. Pada Bab 4.3 (hlm. 199–201), mereka membahas ZeroMQ sebagai *middleware* komunikasi berbasis pesan asinkron (*message-oriented communication*) yang beroperasi di atas TCP dengan unit pesan eksplisit (bukan *bytestream*), mendukung berbagai pola seperti *request-reply* dan *publish-subscribe*, serta membolehkan komponen dinyalakan dalam urutan bebas, tetapi bersifat *transient* (tidak menyimpan pesan secara persisten bila penerima mati).

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Pola *front-end dispatcher* pada `front_door.py` selaras dengan model klaster server ber-titik-akses tunggal [1]: klien cukup menghubungi satu alamat HTTP, sedangkan distribusi batch ke banyak *worker* disembunyikan di balik *dispatcher* ZeroMQ. Namun, karena komunikasi ZeroMQ bersifat *transient* dan tidak menjamin pemulihan otomatis saat *worker* mati di tengah pemrosesan batch, rancangan kelompok harus menyertakan mekanisme *timeout* di sisi *front door* serta eksperimen *fault injection* untuk mengukur dampak kegagalan parsial (*partial failure*).

---

### 1.2 Pola *Replicated Load-Balanced Services* dan *Work Queue Systems* — Burns (2018) [2]

**Ringkasan Temuan Utama:**  
Burns [2] (Bab 5, hlm. 45–50) memformulasikan pola *replicated load-balanced stateless services*, di mana sejumlah replika layanan yang identik dan tidak menyimpan *state* permintaan diletakkan di belakang *load balancer* untuk mencapai skalabilitas horizontal dan ketersediaan tinggi (*high availability*), dengan syarat setiap replika hanya menerima lalu lintas setelah lolos *readiness probe*. Pada Bab 10 (*Work Queue Systems*, hlm. 111–116), Burns menjelaskan bahwa tugas-tugas independen dapat dikumpulkan dalam antrean kerja dan diproses secara paralel oleh *worker pool* yang dapat di-*scale up* atau *scale down* guna memenuhi target waktu penyelesaian, di mana pemisahan antara sumber kerja (*work source*), antrean, dan eksekutor (*worker*) memungkinkan pemulihan bila ada *worker* yang gagal.

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Layanan inferensi model ringan bersifat *stateless* per permintaan, sehingga penambahan *worker* dapat langsung meningkatkan kapasitas pemrosesan secara horizontal tanpa sinkronisasi *state* model antar-*worker*. Lebih jauh, temuan Burns [2] tentang *readiness probe* dan pelacakan item kerja pada *work queue* memberi dasar konseptual bagi kelompok untuk membedakan antara sekadar meniru pola *round-robin* statis dengan sistem antrean yang memeriksa kesiapan *worker* serta menangani kegagalan *worker* saat sebuah batch sedang dikerjakan.

---

### 1.3 *Adaptive Batching* dan Amortisasi Biaya Tetap Inferensi — Crankshaw dkk. (Clipper, NSDI 2017) [3]

**Ringkasan Temuan Utama:**  
Crankshaw dkk. [3] merancang **Clipper**, sistem *online prediction serving* berlatensi rendah yang memisahkan aplikasi klien dari kontainer model ML yang berjalan di belakang lapisan RPC. Mereka membuktikan bahwa pengelompokan permintaan (*batching*) dan vektorisasi input secara signifikan meningkatkan *throughput* karena membagi biaya tetap (*fixed cost*)—meliputi *overhead* RPC, serialisasi, dan pemanggilan *kernel*/vektorisasi—ke banyak item sekaligus. Untuk menyeimbangkan *throughput* dan batas latensi (*latency SLA*), Clipper memperkenalkan pengendali *adaptive batching* berbasis **Additive-Increase/Multiplicative-Decrease (AIMD)** yang memperbesar ukuran batch dan jendela tunggu secara aditif saat latensi aman di bawah SLA, serta menurunkannya secara multiplikatif saat latensi antrean mendekati atau melanggar SLA.

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Konsep amortisasi *fixed cost* pada Clipper [3] menjelaskan secara teoritis mengapa pada eksperimen awal kode acuan (`worker.py`), pemrosesan batch berukuran $B = 8$ mampu meningkatkan *throughput* sekaligus **menurunkan** latensi p50 dibanding pemrosesan satu per satu ($B = 1$). Selain itu, mekanisme AIMD pada Clipper menjadi rujukan utama apabila kelompok ingin mengembangkan *batcher* dari parameter statis (`batch_size`, `batch_timeout_ms`) menjadi *adaptive batching* yang menyesuaikan ukuran batch terhadap laju kedatangan permintaan.

---

### 1.4 Pemisahan *Front-End* dan Penjadwalan Batch Dinamis — Olston dkk. (TensorFlow-Serving, 2017) [4]

**Ringkasan Temuan Utama:**  
Olston dkk. [4] memaparkan **TensorFlow-Serving**, arsitektur *serving* ML yang memisahkan antarmuka penerimaan permintaan klien dari eksekusi model (*servables*) melalui antrean penjadwalan *thread-safe* dan *thread* pengumpul batch di latar belakang. Penjadwal batch dinamisnya dikendalikan oleh dua parameter utama: `max_batch_size` (batas atas jumlah permintaan per batch) dan `batch_timeout_micros` (batas waktu tunggu maksimum sejak permintaan pertama masuk sebelum batch parsial dikirim), disertai `num_batch_threads` dan `max_enqueued_batches`. Pemisahan ini menghilangkan kontensi antar-*thread* per permintaan dan memaksimalkan utilisasi komputasi tanpa membiarkan latensi ekor (*tail latency*) tumbuh tak terbatas.

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Desain `front_door.py` pada kode acuan secara langsung mengadopsi mekanisme *dual-trigger* ala TensorFlow-Serving [4]: sebuah batch dikirim segera setelah jumlah item mencapai `--batch-size` **atau** usia item tertua mencapai `--batch-timeout-ms` (mana yang tercapai lebih dulu). Pengetahuan tentang parameter `max_enqueued_batches` [4] juga penting bagi kelompok untuk mengantisipasi pembengkakan antrean (*queue buildup*) apabila laju kedatangan klien melebihi kapasitas gabungan seluruh *worker*.

---

### 1.5 Pemodelan Analitik $(B, T)$ dan *Tail-Latency SLO* — Ali dkk. (BATCH, SC20 2020) [5] & Zhang dkk. (MArk, ATC 2019) [6]

**Ringkasan Temuan Utama:**  
Ali dkk. [5] mengembangkan **BATCH**, kerangka kerja *adaptive batching* pada platform *serverless* yang dilengkapi model analitik untuk memprediksi persentil *tail latency* ($P_i$) berdasarkan laju kedatangan (*arrival rate* dan *burstiness*), alokasi memori, waktu layanan deterministik, ukuran batch maksimum ($B$), dan jendela *timeout* ($T$). Model ini menunjukkan bahwa ketika laju kedatangan rendah, $T$ mendominasi latensi tunggu tanpa memenuhi $B$, sedangkan pada beban tinggi, $B$ cepat tercapai sehingga *throughput* meningkat dengan tambahan latensi tunggu yang kecil. Sementara itu, Zhang dkk. [6] dalam **MArk** menggabungkan *dynamic batching* dengan *request dispatching* sadar-SLO (*SLO-aware*) dan *overflow* ke fungsi *serverless* saat terjadi lonjakan beban mendadak, berhasil menurunkan biaya hingga 7,8× dibanding SageMaker sambil tetap menjaga kepatuhan *latency SLO*.

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Temuan dari BATCH [5] dan MArk [6] menegaskan bahwa evaluasi eksperimen Topik C.7 tidak cukup hanya mengukur latensi rata-rata; kelompok wajib mengukur persentil **p50, p95, dan p99** pada berbagai kombinasi $(B, T)$ dan variasi tingkat konkurensi klien. Pemodelan hubungan antara laju kedatangan dengan $(B, T)$ dari [5] juga membantu kelompok menjelaskan secara kuantitatif mengapa satu nilai *timeout* tertentu menjadi titik seimbang terbaik.

---

### 1.6 Pola *Parallel Pipeline* ZeroMQ (`PUSH`/`PULL`), HWM, dan Batasan Keandalan — Hintjens (ZeroMQ Guide) [7]

**Ringkasan Temuan Utama:**  
Dokumentasi resmi ZeroMQ oleh Hintjens [7] mendefinisikan pola *Parallel Pipeline* (*ventilator* `ZMQ_PUSH` $\rightarrow$ *worker* `ZMQ_PULL`/`ZMQ_PUSH` $\rightarrow$ *sink* `ZMQ_PULL`), di mana soket `PUSH` mendistribusikan pesan secara *round-robin* ke *peer* yang terhubung dan soket `PULL` melakukan *fair-queuing* saat menerima pesan. Namun, ZeroMQ Guide secara eksplisit memperingatkan dua keterbatasan penting: pertama, `PUSH` melakukan *pre-fetching* pesan secara agresif ke antrean per-*peer* hingga batas *High-Water Mark* (`ZMQ_SNDHWM`/`ZMQ_RCVHWM`, bawaan 1.000 pesan), sehingga *worker* yang bergabung lebih awal atau lebih cepat dapat menimbun pesan (*uneven load*) sementara *worker* baru menganggur; kedua, `PUSH`/`PULL` tidak memiliki mekanisme *acknowledgment* maupun pemulihan otomatis apabila sebuah *worker* mengalami *crash* saat masih menyimpan batch di antrean lokalnya.

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Peringatan dari dokumentasi resmi ZeroMQ [7] sangat krusial untuk menganalisis kondisi gagal (*partial failure*) dan heterogenitas node pada eksperimen kelompok. Apabila kelompok menjalankan beberapa laptop/VM dengan spesifikasi CPU berbeda atau mematikan satu *worker* di tengah beban tinggi, perilaku *pre-fetching* pada `PUSH`/`PULL` dapat menyebabkan batch yang sudah terlanjur dikirim ke *worker* tersebut hilang dan memicu *timeout* 504 pada beberapa klien sekaligus. Untuk mengatasinya (sebagai pengembangan desain di luar kode awal), kelompok dapat membatasi `SNDHWM` atau beralih ke pola `ROUTER`/`DEALER` dengan antrean kesiapan *worker* (*least-recently-used / readiness-aware dispatch*) serta *retry* idempoten.

---

### 1.7 Implementasi Produksi: NVIDIA Triton Dynamic Batcher [8] & Ray Serve `@serve.batch` [9]

**Ringkasan Temuan Utama:**  
Pada sistem inferensi produksi, **NVIDIA Triton Inference Server** [8] menyediakan *Dynamic Batcher* bawaan dengan parameter `preferred_batch_size` (daftar ukuran batch yang optimal untuk perangkat keras) dan `max_queue_delay_microseconds` (batas waktu tunggu maksimum di antrean). Sejalan dengan itu, **Ray Serve** [9] menyediakan dekorator `@serve.batch(max_batch_size, batch_wait_timeout_s)` yang membungkus fungsi asinkron tunggal menjadi eksekutor batch dinamis secara otomatis, lengkap dengan pengaturan `max_concurrent_batches` dan pembaruan parameter saat *runtime*.

**Implikasi terhadap Rancangan Solusi Kelompok:**  
Keberadaan Triton [8] dan Ray Serve [9] menunjukkan bahwa *dynamic batching* adalah pola standar industri dalam layanan inferensi ML modern. Meski demikian, untuk keperluan pembelajaran Sistem Terdistribusi pada Topik C.7, membangun *batcher* dan *worker pool* secara eksplisit (misalnya di atas Flask + ZeroMQ seperti kode acuan) jauh lebih tepat karena mekanisme pembentukan batch, kebijakan distribusi beban antar-mesin, dan perilaku saat node gagal dapat diamati, dimodifikasi, dan diukur secara transparan.

---

## 2. Matriks Sintesis Literatur

| Referensi | Fokus Sistem Terdistribusi | Mekanisme Inti | Trade-off / Keterbatasan | Relevansi ke Topik C.7 |
|---|---|---|---|---|
| van Steen & Tanenbaum [1] | Klaster server, *dispatcher*, komunikasi pesan | *Front-end switch* (*round-robin*), ZeroMQ asinkron berbasis pesan | *Dispatcher* berpotensi *bottleneck*; pesan ZeroMQ *transient* | Arsitektur dasar `front_door` + ZeroMQ |
| Burns [2] | *Replicated stateless services*, *work queue* | Replikasi horizontal, *readiness probe*, *worker pool* | Tanpa *readiness check*, tugas bisa dikirim ke node yang belum siap | Pola skalabilitas multi-*worker* & pemisahan tugas |
| Crankshaw dkk. (Clipper) [3] | *Low-latency prediction serving*, RPC | Vektorisasi batch, kontrol adaptif **AIMD** | Membutuhkan penalaan SLA; *cache* tidak membantu input unik | Dasar teori amortisasi *fixed cost* & kontrol batch |
| Olston dkk. (TF-Serving) [4] | Pemisahan *front-end* & eksekusi model | `max_batch_size`, `batch_timeout_micros`, `max_enqueued_batches` | Parameter statis bisa kurang optimal saat beban fluktuatif | Acuan langsung desain *dual-trigger* `front_door.py` |
| Ali dkk. (BATCH) [5] & Zhang dkk. (MArk) [6] | Pemodelan SLO & *autoscaling* | Prediksi persentil latensi $(B, T)$, *SLO-aware dispatching* | Kompleksitas estimasi profil beban kerja | Metodologi evaluasi **p50/p95/p99** & penentuan $(B, T)$ |
| Hintjens (ZeroMQ) [7] | *Parallel Pipeline* (`PUSH`/`PULL`) | *Round-robin* pada `PUSH`, *fair-queuing* pada `PULL`, HWM | *Pre-fetching* tidak seimbang; tidak ada *fault recovery* bawaan | Analisis anomali beban & kegagalan parsial *worker* |
| Triton [8] & Ray Serve [9] | *Dynamic batching* tingkat produksi | `preferred_batch_size`, `@serve.batch`, `max_queue_delay` | Abstraksi menyembunyikan mekanisme distribusi jaringan | Pembanding konsep standar industri terhadap kode kustom |

---

## 3. Transparansi Akademik: Analisis Kode Acuan Repositori

Sesuai ketentuan kejujuran akademik pada Panduan Tugas Akhir, kelompok mencantumkan secara eksplisit penggunaan kode acuan di folder [`code/ZMQ/batching_inferensi/`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/code/ZMQ/batching_inferensi/README.md) (`front_door.py`, `worker.py`, `bench_client.py`) sebagai titik awal (*starter code*) yang dikembangkan dari pola [`ZMQ/pushzmq.py`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/code/ZMQ/pushzmq.py) dan [`ZMQ/pullzmq.py`](file:///c:/Users/VICTUS/OneDrive/Dokumen/Tugas/SisTer/Project%20Akhir/code/ZMQ/pullzmq.py).

**Apa yang sudah dibuktikan kode acuan:**
- Implementasi *dual-trigger dynamic batching* (`--batch-size` dan `--batch-timeout-ms`) pada `front_door.py` dan distribusi batch otomatis ke banyak `worker.py` via ZeroMQ `PUSH`/`PULL`.
- Dukungan beban kerja deterministik (`--model synthetic` dengan `--fixed-cost-ms` dan `--per-item-cost-ms`) serta beban kerja ML ringan nyata (`--model sklearn-digits` dengan `LogisticRegression`).
- Hasil pengujian awal (*baseline* 1 mesin): *throughput* meningkat dari **38,08 req/s** (`batch-size=1`, 1 worker) menjadi **161,18 req/s** (`batch-size=8`, 1 worker) dan **291,91 req/s** (`batch-size=8`, 2 worker), dengan pembagian beban hampir merata (49% vs 51%).

**Keterbatasan kode acuan yang menjadi ruang kontribusi kelompok:**
1. **Topologi masih 1 mesin (`localhost`)** pada uji acuan; perlu di-deploy dan diuji di **3–4 mesin/VM terpisah** melalui jaringan LAN/Wi-Fi nyata.
2. **Belum ada penanganan atau skenario uji kegagalan parsial (*partial failure*)**: jika satu *worker* di-*kill* atau jaringan terputus saat memegang batch, permintaan dalam batch tersebut hanya berakhir sebagai HTTP 504 *timeout* setelah 10 detik tanpa *retry* atau *re-queue*.
3. **Antrean *in-memory* dan *polling* 2 ms** di `front_door.py` belum memakai mekanisme *event-driven* (`threading.Condition`) dan berisiko kehilangan pesan bila `front_door` mati.
4. **Potensi ketidakseimbangan *pre-fetching* `PUSH`/`PULL`** [7] apabila dijalankan pada laptop/VM dengan spesifikasi komputasi yang heterogen.

---

## Daftar Pustaka

[1] M. van Steen and A. S. Tanenbaum, *Distributed Systems*, 3rd ed., Version 3.03. Maarten van Steen, Dec. 2020, ISBN 978-90-815406-2-9.

[2] B. Burns, *Designing Distributed Systems: Patterns and Paradigms for Scalable, Reliable Services*. Sebastopol, CA, USA: O'Reilly Media, 2018, ISBN 978-1-492-03177-2.

[3] D. Crankshaw, X. Wang, G. Zhou, M. J. Franklin, J. E. Gonzalez, and I. Stoica, "Clipper: A Low-Latency Online Prediction Serving System," in *Proc. 14th USENIX Symp. Networked Systems Design and Implementation (NSDI '17)*, Boston, MA, USA, 2017, pp. 613–627. [Online]. Available: https://www.usenix.org/conference/nsdi17/technical-sessions/presentation/crankshaw

[4] C. Olston, N. Fiedel, K. Gorovoy, J. Harmsen, L. Lao, F. Li, V. Rajashekhar, S. Ramesh, and J. Soyke, "TensorFlow-Serving: Flexible, High-Performance ML Serving," in *NIPS 2017 Workshop on Machine Learning Systems*, 2017, arXiv:1712.06139. [Online]. Available: https://arxiv.org/abs/1712.06139

[5] A. Ali, R. Pinciroli, F. Yan, and E. Smirni, "BATCH: Machine Learning Inference Serving on Serverless Platforms with Adaptive Batching," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC20)*, 2020, doi: 10.1109/SC41405.2020.00073.

[6] C. Zhang, M. Yu, W. Wang, and F. Yan, "MArk: Exploiting Cloud Services for Cost-Effective, SLO-Aware Machine Learning Inference Serving," in *Proc. 2019 USENIX Annu. Tech. Conf. (USENIX ATC '19)*, Renton, WA, USA, 2019, pp. 1049–1062. [Online]. Available: https://www.usenix.org/conference/atc19/presentation/zhang-chengliang

[7] P. Hintjens, *ØMQ - The Guide (ZeroMQ: Messaging for Many Applications)*, iMatix Corp. [Online]. Available: https://zguide.zeromq.org/

[8] NVIDIA Corporation, *Triton Inference Server User Guide: Dynamic Batcher*. [Online]. Available: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html

[9] Ray Team, *Ray Serve Documentation: Dynamic Request Batching (`@serve.batch`)*. [Online]. Available: https://docs.ray.io/en/latest/serve/advanced-guides/dyn-req-batch.html
