# Konfigurasi Jaringan & Daftar Peran Kelompok (Langkah 0)

File ini diisi dan di-*push* oleh **Laptop 1** pada Langkah 0 sebelum eksperimen multi-mesin dimulai. Laptop 2, 3, dan 4 wajib menarik (`git pull --rebase`) file ini untuk membaca `IP_LAPTOP_1`.

## Parameter Jaringan Aktif

| Parameter | Nilai | Keterangan |
|---|---|---|
| `IP_LAPTOP_1` | `<ISI_IP_LAPTOP_1>` | Alamat IP lokal Laptop 1 (contoh: `192.168.1.11`) |
| Port HTTP (`front_door`) | `7501` | Endpoint `/predict`, `/stats`, `/stats/reset`, `/config` |
| Port ZMQ Task (`PUSH bind`) | `7510` | `front_door` mengirim batch ke semua worker |
| Port ZMQ Result (`PULL bind`) | `7511` | Semua worker mengirim hasil kembali ke `front_door` |
| Jenis Jaringan | `<LAN / Wi-Fi / Hotspot>` | Catat stabilitas koneksi saat pengujian |
| Tanggal Uji | `<YYYY-MM-DD>` | Tanggal pelaksanaan eksperimen E1–E6 |

## Pemetaan Peran Anggota

| Peran | Nama / NIM | Tugas Utama | Direktori Kepemilikan |
|---|---|---|---|
| **Laptop 1** | `<Anggota 1 / NIM>` | `front_door.py`, kode, Bab 4 | `implementasi/`, `roles/config_jaringan.md`, `specs/laptop1.md`, `screenshots/laptop1/`, `laporan/bab4_desain_solusi.md` |
| **Laptop 2** | `<Anggota 2 / NIM>` | `worker.py` (`w1`), Lead E1–E3 | `results/laptop2_w1/`, `specs/laptop2.md`, `screenshots/laptop2/`, `laporan/bab5_e1_e3.md` |
| **Laptop 3** | `<Anggota 3 / NIM>` | `worker.py` (`w2`), Lead E4–E6 (*Fault Injection*) | `results/laptop3_w2/`, `specs/laptop3.md`, `screenshots/laptop3/`, `laporan/bab5_e4_e6.md` |
| **Laptop 4** | `<Anggota 4 / NIM>` | `run_experiments.py`, `w3` (E3), Grafik & PDF | `results/laptop4_bench/`, `results/laptop4_w3/`, `specs/laptop4.md`, `screenshots/laptop4/`, `laporan/grafik/` |
