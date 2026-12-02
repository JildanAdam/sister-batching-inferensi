# Playbook Laptop 3 — Anggota 3: *Worker `w2`* & *Lead Eksperimen E4–E6 (Fault Injection)*

## Ruang Lingkup & Kepemilikan Berkas

Tulis dan ubah hanya berkas di bawah kepemilikan Anda:
- `results/laptop3_w2/`
- `specs/laptop3.md`
- `screenshots/laptop3/`
- `laporan/bab5_e4_e6.md`

## Langkah Kerja Terurut

### 1. Persiapan & Cek Koneksi (Langkah 0)
1. Jalankan `git pull --rebase` untuk mengambil [`roles/config_jaringan.md`](config_jaringan.md) terbaru dan catat `IP_LAPTOP_1`.
2. Pasang dependensi: `pip install -r implementasi/requirements.txt`.
3. Catat CPU, RAM, OS, versi Python, dan jenis koneksi ke `specs/laptop3.md`.

### 2. Peran pada E1–E5
- **Selama E1 dan E2:** pastikan `worker.py` di Laptop 3 **mati** agar pengujian benar-benar memakai 1 worker (`w1`).
- **E3 (konfigurasi 2 & 3 worker):** jalankan `w2` dengan `--log-csv` terpisah per konfigurasi:
  ```bash
  python implementasi/worker.py --task-port tcp://<IP_LAPTOP_1>:7510 --result-port tcp://<IP_LAPTOP_1>:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w2 --log-csv results/laptop3_w2/e3_<2w|3w>_<bs1|bs8>.csv
  ```
- **E4 & E5:** jalankan `w2` hanya jika E4/E5 disepakati memakai 2 worker (samakan `--fixed-cost-ms` dan `--model` dengan `w1`), atau matikan jika dijalankan pada 1 worker.

### 3. Eksekusi Skenario Kegagalan E6 (*Fault Injection* — Wajib)
Pimpin eksekusi seluruh sub-skenario E6 (`--n-requests 1500` atau `3000` di Laptop 4 agar durasi ~6–12 detik):
1. **E6a — Kill / Putus Wi-Fi 1 Worker di Tengah Beban:**
   - Jalankan `w2` normal (`--fixed-cost-ms 20 --per-item-cost-ms 2 --log-csv results/laptop3_w2/e6a_w2.csv`).
   - Saat Laptop 4 memulai `e6`, tunggu ~3 detik setelah hitungan mundur selesai, lalu matikan `w2` (`Ctrl+C` atau matikan adapter Wi-Fi Laptop 3 — catat metode yang dipakai dan waktu tepatnya).
2. **E6b — Matikan Semua Worker Lalu Hidupkan Lagi:**
   - Hentikan `w2` bersama `w1` selama 3–5 detik di tengah beban, lalu jalankan kembali kedua worker untuk mengamati pemulihan antrean.
3. **E6d — Worker Lambat (*Straggler*):**
   - Jalankan `w2` dengan `--fixed-cost-ms 200 --per-item-cost-ms 2 --log-csv results/laptop3_w2/e6d_straggler_w2.csv` (10× lebih lambat dari `w1` yang tetap `20 ms`) untuk mengamati lonjakan p99 akibat *pre-fetching* ZeroMQ `PUSH`.
4. **E6e — Pembanding *In-Flight Retry* + HWM:**
   - Jalankan `w2` dengan `--rcvhwm 2 --log-csv results/laptop3_w2/e6e_retry_w2.csv` saat Laptop 1 mengaktifkan `--sndhwm 2 --immediate --retry-timeout-ms 1500 --max-retries 1`, lalu ulangi manuver E6a pada detik ke-3.

### 4. Bukti Screenshot & Penulisan Analisis E4–E6
1. Simpan screenshot terminal `w2` dan bukti manuver *fault injection* ke `screenshots/laptop3/`.
2. Setelah data `results/laptop4_bench/` tersedia, tulis draf **Hasil & Pembahasan E4–E6** beserta **2–3 kalimat keterbatasan eksperimen** (perbedaan spesifikasi laptop, variabilitas Wi-Fi, jumlah ulangan) ke `laporan/bab5_e4_e6.md`.
3. Push `results/laptop3_w2/`, `specs/laptop3.md`, `screenshots/laptop3/`, dan `laporan/bab5_e4_e6.md` ke GitHub.

## Kriteria Selesai (*Checklist*)
- [ ] `specs/laptop3.md` terisi spesifikasi mesin lengkap.
- [ ] `w2` tidak aktif selama E1–E2, dan log CSV E3–E6 tersimpan di `results/laptop3_w2/`.
- [ ] Seluruh sub-skenario E6 (E6a, E6b, E6d, E6e) dieksekusi dan dicatat waktu/metode kegagalannya.
- [ ] Screenshot bukti tersimpan di `screenshots/laptop3/`.
- [ ] Draf analisis `laporan/bab5_e4_e6.md` selesai dan seluruh berkas ter-push ke GitHub.
