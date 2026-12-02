# Bab 6: Kesimpulan dan Saran

## 6.1 Kesimpulan

Berdasarkan perancangan dan pengujian eksperimental sistem inferensi terdistribusi berbasis *dynamic multi-batching* (Flask + ZeroMQ `PUSH`/`PULL`) pada empat laptop nyata, diperoleh tiga kesimpulan utama yang menjawab seluruh rumusan masalah:

1. **Efektivitas *Multi-Batching* dan Titik Seimbang (RM 1):**  
   *Dynamic multi-batching* terbukti meningkatkan *throughput* dan menurunkan latensi secara signifikan karena mengamortisasi *fixed cost* per pemanggilan. Pada E1 (1 *worker*), konfigurasi optimal **$B = 8, \tau = 30\text{ ms}$** menaikkan *throughput* **2,25×** (`23,70` $\rightarrow$ `53,25 req/s`) dan memangkas p50 sebesar **56,1%** (`799,21` $\rightarrow$ `351,15 ms`). Pada E2, terbukti bahwa pada beban rendah (`concurrency = 4 < B`), jendela *timeout* yang terlalu besar justru merugikan (`tau = 100 ms` menurunkan *throughput* **39,5%** dibanding `tau = 5 ms`). Pada model ML nyata (E5), *batching* `bs = 4` tetap memberikan *speedup* **1,76–1,80×** (`105,42–107,74 req/s`) meskipun waktu `.predict()` di bawah 1 ms.
2. **Skalabilitas Multi-*Node* dan Pemerataan Beban (RM 2):**  
   Kombinasi *batching* + 2 *worker* (`2w_bs8` pada E3) mencapai **`85,58 req/s`** (**4,04×** *baseline* `1w_bs1`), atau **1,49× lebih tinggi** daripada 3 *worker* tanpa *batching* (`57,60 req/s`). ZeroMQ `PUSH`/`PULL` membagi beban secara merata (~**33,0–33,9%** jumlah *batch* per *worker* pada konfigurasi 3 *worker*), namun pada 3 *worker* *throughput* mulai jenuh (`82,96 req/s`) akibat batas *front_door* tunggal dan kontensi jaringan Wi-Fi.
3. **Ketahanan terhadap Kegagalan Parsial (RM 3):**  
   Tanpa *retry*, mematikan 1 *worker* di tengah beban (E6a) menyebabkan `0,47%` *timeout* akibat *blast radius* satu *batch*, sedangkan *worker* yang lambat (*straggler*, E6d) memicu *head-of-line blocking* (p99 naik ke `665,69 ms`). Dengan mengaktifkan kendali *High-Water Mark* (`sndhwm=2`, `immediate`) dan *in-flight retry* (`1500 ms`, E6e), tingkat kegagalan berhasil ditekan menjadi **0,00% (1500/1500 sukses)**.

---

## 6.2 Saran Pengembangan

1. **Pola `ROUTER`/`DEALER` *Readiness-Aware*:** Mengganti `PUSH`/`PULL` dengan `ROUTER`/`DEALER` berbasis antrean *worker* yang siap (*least-recently-used*) agar *straggler* tidak menerima beban yang sama dengan *worker* cepat.
2. ***Adaptive Batching* (AIMD):** Mengadopsi pengendali adaptif seperti pada Clipper [3] agar $\tau$ dan $B$ otomatis mengecil saat beban rendah dan membesar saat beban tinggi.
3. **Replikasi *Front-Door* / Antrean Persisten:** Menambahkan *failover* pada lapisan `front_door` agar tidak menjadi *single point of failure* seperti yang terlihat pada skenario E6c.
