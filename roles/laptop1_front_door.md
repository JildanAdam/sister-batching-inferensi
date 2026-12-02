# Playbook Laptop 1 — Anggota 1: *Front-Door Coordinator* & *Code Lead*

## Ruang Lingkup & Kepemilikan Berkas

Tulis dan ubah hanya berkas di bawah kepemilikan Anda:
- `implementasi/`
- [`roles/config_jaringan.md`](config_jaringan.md)
- `specs/laptop1.md`
- `screenshots/laptop1/`
- [`laporan/bab4_desain_solusi.md`](../laporan/bab4_desain_solusi.md)

## Langkah Kerja Terurut

### 1. Persiapan Lingkungan & Jaringan (Langkah 0)
1. Pasang dependensi: `pip install -r implementasi/requirements.txt`.
2. Catat CPU, RAM, OS, versi Python (`python --version`), dan jenis koneksi ke `specs/laptop1.md`.
3. Buka firewall Windows/OS untuk koneksi TCP masuk pada port **`7501`**, **`7510`**, dan **`7511`**.
4. Cek IP lokal Laptop 1 (`ipconfig` di Windows atau `ip a` di Linux/macOS), isi kolom `IP_LAPTOP_1` dan nama anggota pada [`roles/config_jaringan.md`](config_jaringan.md), lalu `git add`, `git commit`, dan `git push`.

### 2. Validasi Fungsional di Localhost (Langkah 1)
1. Jalankan `front_door` dan 1 `worker` di `127.0.0.1`:
   - `python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30`
   - `python implementasi/worker.py --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1`
2. Verifikasi `POST /predict` dengan `{"item": 5}` menghasilkan `10`, cek `GET /stats`, `POST /config`, `POST /stats/reset`, dan jalankan `python implementasi/bench_client.py --n-requests 150 --concurrency 20 --fetch-stats`.

### 3. Mengoperasikan `front_door.py` Selama Eksperimen Lintas Laptop (Langkah 3)
*(Catatan penting: untuk **E1 dan E2**, Anda **tidak perlu** me-restart `front_door.py` antar-skenario karena `run_experiments.py` di Laptop 4 otomatis mengubah `batch_size` dan `batch_timeout_ms` melalui `POST /config`.)*

- **E1, E2, E3, E4, serta E6a, E6b, E6d (mode standar tanpa retry):**
  ```bash
  python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30 --task-port 7510 --result-port 7511
  ```
- **E5 (model ML nyata — harus sinkron dengan semua worker):**
  - Sesi `sklearn-digits`:
    ```bash
    python implementasi/front_door.py --model sklearn-digits --batch-size 4 --batch-timeout-ms 30 --task-port 7510 --result-port 7511
    ```
  - Sesi `sklearn-mlp`:
    ```bash
    python implementasi/front_door.py --model sklearn-mlp --batch-size 4 --batch-timeout-ms 30 --task-port 7510 --result-port 7511
    ```
- **E6c (matikan `front_door` di tengah beban):** saat Laptop 4 memulai `e6 --tag kill_frontdoor`, tunggu ~3 detik setelah hitungan mundur selesai lalu tekan `Ctrl+C`.
- **E6e (uji *in-flight retry* + kendali HWM):**
  ```bash
  python implementasi/front_door.py --batch-size 8 --batch-timeout-ms 30 --task-port 7510 --result-port 7511 --sndhwm 2 --immediate --retry-timeout-ms 1500 --max-retries 1
  ```

### 4. Bukti & Finalisasi Desain (Langkah 4–6)
1. Simpan tangkapan layar terminal `front_door.py` saat melayani multi-worker dan saat E6 ke `screenshots/laptop1/`.
2. Tinjau dan sempurnakan [`laporan/bab4_desain_solusi.md`](../laporan/bab4_desain_solusi.md) serta [`implementasi/README.md`](../implementasi/README.md) bila ada penyesuaian parameter.
3. Push semua berkas milik Laptop 1 ke GitHub.

## Kriteria Selesai (*Checklist*)
- [ ] `roles/config_jaringan.md` terisi `IP_LAPTOP_1` valid dan sudah di-push.
- [ ] `specs/laptop1.md` mencatat spesifikasi mesin lengkap.
- [ ] Firewall port `7501`, `7510`, `7511` terbuka dan teruji dari laptop lain.
- [ ] Seluruh sesi `front_door.py` untuk E1–E6 berhasil dijalankan.
- [ ] Screenshot terminal tersimpan di `screenshots/laptop1/` dan seluruh perubahan ter-push ke GitHub.
