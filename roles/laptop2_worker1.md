# Playbook Laptop 2 — Anggota 2: *Worker `w1`* & *Lead Eksperimen E1–E3*

## Ruang Lingkup & Kepemilikan Berkas

Tulis dan ubah hanya berkas di bawah kepemilikan Anda:
- `results/laptop2_w1/`
- `specs/laptop2.md`
- `screenshots/laptop2/`
- `laporan/bab5_e1_e3.md`

## Langkah Kerja Terurut

### 1. Persiapan & Cek Koneksi (Langkah 0)
1. Jalankan `git pull --rebase` untuk mengambil [`roles/config_jaringan.md`](config_jaringan.md) terbaru dan catat nilai `IP_LAPTOP_1`.
2. Pasang dependensi: `pip install -r implementasi/requirements.txt`.
3. Catat CPU, RAM, OS, versi Python, dan jenis koneksi ke `specs/laptop2.md`.
4. Uji koneksi ke Laptop 1 (`curl http://<IP_LAPTOP_1>:7501/stats`) sebelum menyalakan worker.

### 2. Mengoperasikan `worker.py` (`--worker-id w1`) pada E1–E6
Ganti `<IP_LAPTOP_1>` dengan IP pada `roles/config_jaringan.md`. Selalu aktifkan `--log-csv` agar jumlah batch dan item tercatat bersih.

- **E1 & E2 (hanya `w1` aktif; pastikan Laptop 3 tidak menjalankan worker):**
  ```bash
  python implementasi/worker.py --task-port tcp://<IP_LAPTOP_1>:7510 --result-port tcp://<IP_LAPTOP_1>:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e1_e2_w1.csv
  ```
- **E3 (1, 2, dan 3 worker — pisahkan file `--log-csv` tiap konfigurasi agar bukti pemerataan beban akurat):**
  ```bash
  python implementasi/worker.py --task-port tcp://<IP_LAPTOP_1>:7510 --result-port tcp://<IP_LAPTOP_1>:7511 --fixed-cost-ms 20 --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e3_<1w|2w|3w>_<bs1|bs8>.csv
  ```
  *(Restart `worker.py` dengan nama file `--log-csv` baru setiap berganti konfigurasi E3.)*
- **E4 (variasi `--fixed-cost-ms` `0, 5, 20, 50` dengan `--per-item-cost-ms 2`):**
  ```bash
  python implementasi/worker.py --task-port tcp://<IP_LAPTOP_1>:7510 --result-port tcp://<IP_LAPTOP_1>:7511 --fixed-cost-ms <0|5|20|50> --per-item-cost-ms 2 --worker-id w1 --log-csv results/laptop2_w1/e4_fixed<VAL>_w1.csv
  ```
- **E5 (model ML nyata — sinkronkan `--model` dengan `front_door`):**
  ```bash
  python implementasi/worker.py --task-port tcp://<IP_LAPTOP_1>:7510 --result-port tcp://<IP_LAPTOP_1>:7511 --model <sklearn-digits|sklearn-mlp> --worker-id w1 --log-csv results/laptop2_w1/e5_<digits|mlp>_w1.csv
  ```
- **E6 (*Fault Injection*):**
  - Pada **E6a** (Laptop 3 dimatikan) dan **E6d** (Laptop 3 jadi *straggler*), `w1` **tetap menyala normal** (`--fixed-cost-ms 20 --per-item-cost-ms 2`) untuk menyerap redistribusi beban.
  - Pada **E6b**, matikan `w1` bersama `w2` selama 3–5 detik lalu nyalakan kembali.
  - Pada **E6e** (uji *retry* + HWM), jalankan `w1` dengan tambahan `--rcvhwm 2`.

### 3. Koordinasi E1–E3 & Penulisan Analisis
1. Koordinasikan urutan E1–E3 dengan Laptop 1 & Laptop 4 (pastikan 1 *warm-up* + 3–5 ulangan tuntas tiap variasi).
2. Simpan screenshot terminal `w1` (terutama ringkasan `total_batch` dan `total_item` pada E3) ke `screenshots/laptop2/`.
3. Setelah Laptop 4 mem-push `results/laptop4_bench/summary_e1.csv` s.d. `summary_e3.csv` dan Laptop 3/4 mem-push log worker E3, tulis draf **Hasil & Pembahasan E1–E3** ke `laporan/bab5_e1_e3.md`.
4. Push `results/laptop2_w1/`, `specs/laptop2.md`, `screenshots/laptop2/`, dan `laporan/bab5_e1_e3.md` ke GitHub.

## Kriteria Selesai (*Checklist*)
- [ ] `specs/laptop2.md` terisi spesifikasi mesin lengkap.
- [ ] Log CSV `w1` tersimpan rapi di `results/laptop2_w1/` untuk E1–E6 (terutama 6 skenario E3 terpisah).
- [ ] Screenshot terminal `w1` tersimpan di `screenshots/laptop2/`.
- [ ] Draf analisis `laporan/bab5_e1_e3.md` selesai dan seluruh berkas ter-push ke GitHub.
