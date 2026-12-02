# Playbook Laptop 4 — Anggota 4: *Benchmark Client*, *Worker `w3` (E3)* & *Integrator Laporan/Grafik*

## Ruang Lingkup & Kepemilikan Berkas

Tulis dan ubah hanya berkas di bawah kepemilikan Anda:
- `results/laptop4_bench/`
- `results/laptop4_w3/`
- `specs/laptop4.md`
- `screenshots/laptop4/`
- `laporan/grafik/`
- Penyatuan laporan akhir (PDF 6–10 halaman)

## Langkah Kerja Terurut

### 1. Persiapan & Cek Koneksi (Langkah 0)
1. Jalankan `git pull --rebase` untuk mengambil [`roles/config_jaringan.md`](config_jaringan.md) terbaru dan catat `IP_LAPTOP_1`.
2. Pasang dependensi: `pip install -r implementasi/requirements.txt`.
3. Catat CPU, RAM, OS, versi Python, dan jenis koneksi ke `specs/laptop4.md`.
4. Pastikan Laptop 1 merespons: `curl http://<IP_LAPTOP_1>:7501/stats`.

### 2. Menjalankan Suite Eksperimen E1–E6 (`--out-dir results/laptop4_bench`)
Seluruh *benchmark* dijalankan dari Laptop 4 agar posisi hop jaringan klien konsisten:

- **E1 (1 worker aktif — `w1`):**
  ```bash
  python implementasi/run_experiments.py --suite e1 --base-url http://<IP_LAPTOP_1>:7501 --out-dir results/laptop4_bench --tag 1w
  ```
- **E2 (1 worker aktif — `w1`):**
  ```bash
  python implementasi/run_experiments.py --suite e2 --base-url http://<IP_LAPTOP_1>:7501 --out-dir results/laptop4_bench --tag 1w
  ```
- **E3 (1, 2, lalu 3 worker; tiap jumlah worker diuji `batch_size=1` dan `batch_size=8`):**
  ```bash
  python implementasi/run_experiments.py --suite e3 --base-url http://<IP_LAPTOP_1>:7501 --out-dir results/laptop4_bench --batch-size <1|8> --batch-timeout-ms 30 --tag <1w|2w|3w>_bs<1|8>
  ```
  **Khusus E3 konfigurasi 3 worker:** buka terminal kedua di Laptop 4 untuk menjalankan `worker.py` (`w3`) sambil **tetap menjalankan `run_experiments.py` di Laptop 4**:
  ```bash
  python implementasi/worker.py --task-port tcp://<IP_LAPTOP_1>:7510 --result-port tcp://<IP_LAPTOP_1>:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w3 --log-csv results/laptop4_w3/e3_3w_<bs1|bs8>.csv
  ```
  Matikan `w3` setelah E3 selesai.
- **E4 (variasi `--fixed-cost-ms` `0, 5, 20, 50` di worker):**
  ```bash
  python implementasi/run_experiments.py --suite e4 --base-url http://<IP_LAPTOP_1>:7501 --out-dir results/laptop4_bench --batch-size 8 --batch-timeout-ms 30 --tag fixed<0|5|20|50>
  ```
- **E5 (model ML nyata — naikkan `--n-requests` ke `500` atau `1000`):**
  ```bash
  python implementasi/run_experiments.py --suite e5 --base-url http://<IP_LAPTOP_1>:7501 --out-dir results/laptop4_bench --batch-size <1|4|16> --batch-timeout-ms 30 --n-requests 500 --item-mode sklearn-digits --tag <digits|mlp>_bs<1|4|16>
  ```
- **E6 (Skenario Kegagalan — Wajib, `n_requests=1500` atau `3000`):**
  ```bash
  python implementasi/run_experiments.py --suite e6 --base-url http://<IP_LAPTOP_1>:7501 --out-dir results/laptop4_bench --n-requests 1500 --tag <kill_w2|kill_all|kill_frontdoor|straggler|kill_w2_retry>
  ```

Simpan screenshot output `run_experiments.py` (terutama E3 & E6) ke `screenshots/laptop4/`, lalu `git add`, `git commit`, dan `git push` seluruh isi `results/laptop4_bench/` agar Anggota 2 & 3 dapat menulis analisisnya.

### 3. Pembuatan Grafik & Penyatuan Laporan PDF (Langkah 4–6)
1. Tarik seluruh hasil (`git pull --rebase`) termasuk `results/laptop2_w1/`, `results/laptop3_w2/`, `specs/`, `screenshots/`, `laporan/bab5_e1_e3.md`, dan `laporan/bab5_e4_e6.md`.
2. Buat grafik gabungan ke `laporan/grafik/`:
   - *Throughput* & latensi (p50/p95/p99) vs. `batch_size` (E1, E5).
   - Latensi vs. `batch_timeout_ms` pada beban rendah vs. tinggi (E2).
   - *Throughput* vs. jumlah worker & grafik pemerataan beban per worker (E3).
   - *Time-series* latensi/status saat kegagalan worker (E6).
3. Gabungkan [`laporan/bab1_pendahuluan_dan_rumusan_masalah.md`](../laporan/bab1_pendahuluan_dan_rumusan_masalah.md), [`laporan/studi_literatur.md`](../laporan/studi_literatur.md), [`laporan/bab4_desain_solusi.md`](../laporan/bab4_desain_solusi.md), `laporan/bab5_e1_e3.md`, `laporan/bab5_e4_e6.md`, dan Kesimpulan & Saran menjadi laporan akhir **PDF 6–10 halaman** (tanpa lampiran kode).
   *(Catatan: berkas `*.pdf` diabaikan oleh `.gitignore`, sehingga file PDF akhir diunggah langsung ke LMS sebelum 8 Des 2026 pukul 00:00 WIB.)*
4. Koordinasikan latihan demo singkat bersama seluruh anggota.

## Kriteria Selesai (*Checklist*)
- [ ] `specs/laptop4.md` terisi spesifikasi mesin lengkap.
- [ ] Seluruh CSV mentah & `summary_<suite>.csv` E1–E6 tersimpan di `results/laptop4_bench/` dan ter-push.
- [ ] Log `w3` untuk E3 tersimpan di `results/laptop4_w3/` dan `w3` dimatikan setelah E3.
- [ ] Grafik gabungan tersimpan di `laporan/grafik/` dan screenshot di `screenshots/laptop4/`.
- [ ] Laporan PDF 6–10 halaman tervalidasi dan siap diunggah ke LMS sebelum tenggat.
