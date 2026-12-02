# Bab 1 & Bab 2: Pendahuluan dan Rumusan Masalah

**Topik Pilihan:** Masalah 7 (C.7) — Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan  
**Masalah Inti Sistem Terdistribusi:** *Resource and Load Management* (Manajemen Sumber Daya dan Keseimbangan Beban)

---

## 1. Pendahuluan

Layanan inferensi *machine learning* (ML) daring—seperti klasifikasi citra digit atau pemrosesan teks ringan—umumnya menerima permintaan prediksi secara individual dari banyak klien secara konkuren. Memproses setiap permintaan satu per satu (*batch size* = 1) menimbulkan inefisiensi tinggi karena sebagian biaya eksekusi model bersifat tetap (*fixed cost*, $C_{\text{fixed}}$) per pemanggilan, antara lain *overhead* serialisasi jaringan, alokasi memori, serta inisialisasi komputasi vektor/matriks [3], [4]. Apabila permintaan yang datang hampir bersamaan dikumpulkan terlebih dahulu menjadi satu *batch* berukuran $B$ sebelum diproses sekaligus oleh model, biaya tetap tersebut dapat diamortisasi ke seluruh item di dalam *batch* sehingga biaya efektif per permintaan menurun dari $C_{\text{fixed}} + C_{\text{item}}$ menjadi $\frac{C_{\text{fixed}}}{B} + C_{\text{item}}$. Namun, pengumpulan *batch* menuntut sistem untuk menunggu kedatangan permintaan lain dalam jendela waktu tertentu ($\tau$), yang secara langsung berpotensi menambah latensi tunggu bagi permintaan yang tiba paling awal [3], [5].

Di balik skenario inferensi model ringan tersebut terdapat masalah klasik sistem terdistribusi berupa **manajemen sumber daya dan keseimbangan beban** (*resource and load management*) yang tidak muncul dengan cara yang sama pada sistem satu mesin (*single machine*):

1. **Tidak adanya memori bersama (*no shared memory*):**  
   Pada satu mesin, *batcher* dan eksekutor model dapat bertukar penunjuk memori (*pointer*) secara langsung tanpa biaya serialisasi maupun jaringan. Dalam sistem terdistribusi, klien, *front-end batcher*, dan node pemroses (*worker*) berjalan pada ruang alamat dan mesin fisik yang terpisah [1]. Setiap masukan permintaan, *batch* tergabung, hingga hasil prediksi harus diserialisasi dan dikirim melalui jaringan, sehingga *batching* tidak hanya mengamortisasi biaya komputasi model, tetapi juga mengurangi *overhead* pengiriman pesan per permintaan di jaringan.
2. **Tidak adanya jam global (*no global clock*):**  
   Penjadwalan *batch* berbasis jendela waktu ($\tau$) serta pengukuran metrik kinerja seperti waktu tunggu antrean, waktu pemrosesan di *worker*, dan latensi *end-to-end* melibatkan beberapa mesin dengan jam fisik yang tidak pernah sinkron sempurna (*clock skew* dan *clock drift*) [1]. Oleh karena itu, penentuan batas *timeout* pembentukan *batch* dan pencatatan waktu tunggu harus bertumpu pada jam lokal yang konsisten di *coordinator/batcher* serta korelasi berbasis identitas permintaan (*request ID*), bukan dengan membandingkan *timestamp* mentah antar-mesin.
3. **Kegagalan parsial dan *blast radius* (*partial failure*):**  
   Pada eksekusi satu proses di satu mesin, kegagalan umumnya bersifat total. Sebaliknya, pada sistem terdistribusi dengan beberapa *worker*, satu *worker* dapat mengalami *crash* atau terputus dari jaringan sementara *front-end* dan *worker* lain tetap berjalan normal [1], [2]. Dalam arsitektur *multi-batching*, kegagalan satu *worker* saat sedang memegang sebuah *batch* memiliki dampak yang lebih luas (*amplified blast radius*): seluruh $B$ klien yang permintaannya tergabung dalam *batch* tersebut akan gagal atau mengalami *timeout* secara bersamaan jika tidak ada mekanisme deteksi kegagalan dan penanganan *retry* [7]. Selain itu, distribusi *batch* ke beberapa *worker* menimbulkan tantangan *load balancing* agar beban tidak menumpuk pada *worker* tertentu ketika laju pemrosesan antar-node tidak seragam [2], [7].

Oleh karena itu, tugas akhir ini bertujuan untuk **merancang, mengimplementasikan, dan mengevaluasi secara eksperimental sebuah layanan inferensi ML ringan terdistribusi berbasis *dynamic multi-batching* dan *worker pool* pada beberapa mesin nyata**, guna mengukur *trade-off* antara peningkatan *throughput*, latensi ekor (*tail latency*), pemerataan beban antar-node, serta ketahanan sistem saat terjadi kegagalan *worker*.

---

## 2. Rumusan Masalah

Berdasarkan konteks studi kasus dan permasalahan sistem terdistribusi di atas, penelitian eksperimental pada tugas akhir ini dirumuskan ke dalam tiga pertanyaan riset berikut:

1. **Efektivitas *Multi-Batching* dan *Trade-Off* *Throughput*–Latensi:**  
   Seberapa besar peningkatan *throughput* (permintaan/detik) yang diperoleh melalui mekanisme *dynamic batching* dibandingkan pemrosesan satu per satu (*batch size* = 1) pada beban kerja inferensi model ringan, dan kombinasi ukuran *batch* ($B$) serta jendela waktu tunggu ($\tau$) manakah yang menghasilkan keseimbangan terbaik antara *throughput* dan latensi *end-to-end* (p50, p95, dan p99)?
2. **Skalabilitas Horizontal dan Pemerataan Beban Multi-Node:**  
   Seberapa besar peningkatan *throughput* gabungan ketika *dynamic batching* dikombinasikan dengan beberapa node pemroses (1, 2, dan 3 *worker* pada mesin terpisah) dibandingkan penambahan node pemroses tanpa *batching*, serta sejauh mana mekanisme distribusi tugas (*worker pool* berbasis ZeroMQ `PUSH`/`PULL` atau variannya) mampu membagi beban *batch* secara merata antar-node?
3. **Ketahanan terhadap Kegagalan Parsial (*Partial Failure*):**  
   Bagaimana dampak kegagalan mendadak salah satu node *worker* (proses dimatikan atau koneksi jaringan terputus) di tengah pengiriman beban kerja terhadap tingkat kegagalan permintaan (*error/timeout rate*), lonjakan latensi ekor (p95/p99), dan kemampuan sistem mendistribusikan ulang beban ke node *worker* yang masih aktif?

### Pemetaan Pertanyaan Riset ke Variabel Eksperimen

| Pertanyaan Riset | Variabel Bebas (Konfigurasi) | Variabel Terikat (Metrik Terukur) |
|---|---|---|
| **RM 1** (*Throughput* vs. Latensi) | Ukuran *batch* ($B \in \{1, 4, 8, 16\}$), jendela waktu tunggu ($\tau \in \{10, 30, 50, 100\}$ ms), tingkat konkurensi klien | *Throughput* (req/s), latensi *end-to-end* **p50, p95, p99** (ms), rata-rata ukuran *batch* aktual |
| **RM 2** (Skalabilitas & *Load Balancing*) | Jumlah *worker* ($N \in \{1, 2, 3\}$) dengan dan tanpa *batching* pada mesin terpisah | *Throughput* gabungan (req/s), *speedup* relatif terhadap *baseline*, jumlah *batch* & item per *worker* (deviasi beban antar-node) |
| **RM 3** (Kegagalan Parsial) | Skenario *fault injection* (mematikan 1 *worker* / memutus adapter jaringan di tengah uji beban) | Persentase permintaan gagal/timeout (HTTP 504), perubahan p95/p99 sebelum–saat–sesudah kegagalan, distribusi beban ke *worker* tersisa |
