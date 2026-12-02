# Spesifikasi Laptop 4 — Benchmark Client & Integrator Laporan

Tanggal pencatatan: 2 Desember 2026, 14:49 WIB.
Peran: Laptop 4; klien benchmark E1–E6, worker `w3` khusus E3, serta integrator grafik dan laporan.

## Perangkat dan Sistem Operasi

| Komponen | Hasil pemeriksaan |
|---|---|
| Produsen / model | LENOVO / `20K6000QUS` |
| CPU | Intel Core i5-6300U @ 2,40 GHz |
| Core / logical processor | 2 core / 4 logical processor |
| RAM terdeteksi sistem | 8.421.986.304 byte (7,84 GiB) |
| OS | Microsoft Windows 10 Pro, 64-bit |
| Versi / build OS | `10.0.19045` / `19045` |
| Python yang terverifikasi | CPython `3.13.3`, 64-bit |
| Executable Python | `C:\Program Files\Python313\python.exe` |

Data CPU, RAM, OS, dan adaptor jaringan dibaca menggunakan CIM / cmdlet jaringan Windows.

## Environment dan Dependensi

Variabel environment menyatakan `CONDA_DEFAULT_ENV=sister_final` dengan
`CONDA_PREFIX=C:\ProgramData\miniconda3\envs\sister_final`. Namun, direktori
environment tersebut belum memiliki `python.exe`; riwayat Conda hanya mencatat
`conda create -n sister_final`. Perintah `python` dan `pip` mengarah ke Python
sistem. Seluruh pemeriksaan Python pada persiapan ini menggunakan executable
Python sistem yang tercantum di atas.

| Dependensi | Versi terpasang |
|---|---|
| pip | `25.3` |
| pyzmq | `27.1.0` |
| Flask | `3.1.3` |
| requests | `2.34.2` |
| scikit-learn | `1.9.1` |
| NumPy | `2.5.4` |

Pemeriksaan dependensi selesai dengan kode keluar 0:

```powershell
python -m pip install --no-index --disable-pip-version-check -r implementasi/requirements.txt
python -m pip check
```

Seluruh persyaratan sudah terpasang (`Requirement already satisfied`), sehingga
tidak ada paket yang perlu diunduh. `pip check` menghasilkan
`No broken requirements found.` Impor `zmq`, `flask`, `requests`, `sklearn`, dan
`numpy` berhasil. Bantuan CLI `run_experiments.py --help` dan `worker.py --help`
juga berhasil dijalankan. Pip melaporkan peringatan pembersihan direktori
sementara, tetapi proses selesai dengan kode keluar 0.

Untuk mode `sklearn-digits` dan `sklearn-mlp`, kode proyek memakai
`random_state=42` pada pemisahan data dan model. Belum ada eksperimen yang
dijalankan pada tahap persiapan ini.

## Jaringan

| Parameter | Nilai |
|---|---|
| Jenis jaringan kelompok | Hotspot HP (Wi-Fi), sesuai `roles/config_jaringan.md` |
| SSID aktif Laptop 4 | `F97F`, terverifikasi melalui `netsh wlan show interfaces` |
| Adaptor aktif | MediaTek Wi-Fi 6 MT7921 Wireless LAN Card |
| Nama interface / media | `Wi-Fi 3` / `Native 802.11` |
| Link speed terlapor | 72,2 Mbps (kecepatan link, bukan hasil pengukuran throughput) |
| IPv4 Laptop 4 | `10.19.165.196` |
| Gateway | `10.19.165.85` |
| IPv4 Laptop 1 | `10.19.165.207` |
| Endpoint statistik Laptop 1 | `http://10.19.165.207:7501/stats` |
| Port ZMQ task / result | TCP `7510` / `7511` |

## Hasil Persiapan dan Cek Koneksi

- `AGENTS.md` dan playbook `roles/laptop4_client_report.md` telah dibaca.
- `git pull --rebase` berhasil. Penarikan ulang mengambil konfigurasi jaringan
  terbaru pada commit `282b29a05d8a1680abdfde50d2f6abd9fc51dc86`.
- Git dijalankan dengan pengecualian `safe.directory` khusus repositori ini
  melalui opsi `-c`, karena kepemilikan direktori berbeda. Konfigurasi global
  Git tidak diubah.
- Ping ke Laptop 1 berhasil: 2 paket terkirim, 2 diterima, kehilangan 0%,
  waktu respons 5–6 ms.
- `GET /stats` berhasil setelah pengguna mengonfirmasi `front_door` berjalan:
  **HTTP 200**, respons JSON pada `http://10.19.165.207:7501/stats`.
- Konfigurasi server: `batch_size=8`, `batch_timeout_ms=30.0`,
  `retry_timeout_ms=0.0`, dan `max_retries=0`.
- Pada saat pemeriksaan, semua penghitung request, batch, retry, dan timeout
  bernilai 0; antrean dan batch in-flight juga kosong.
- Pemeriksaan ulang pada 2 Desember 2026 pukul 15:07 WIB mengonfirmasi SSID
  `F97F` dan respons HTTP 200 dari `/stats` dengan `avg_batch_size=0.0` dan
  `batches_sent=0`. `python -m pip check` juga lulus pada Python sistem `3.13.3`.
- Status persiapan: spesifikasi, dependensi, CLI, dan akses HTTP Laptop 1
  terverifikasi. Respons `/stats` belum membuktikan worker sudah terhubung atau
  inferensi end-to-end sudah berhasil.

Respons `/stats` yang diterima:

```json
{
  "avg_batch_size": 0.0,
  "batches_sent": 0,
  "config": {
    "batch_size": 8,
    "batch_timeout_ms": 30.0,
    "max_retries": 0,
    "retry_timeout_ms": 0.0
  },
  "in_flight_batches": 0,
  "items_sent": 0,
  "pending_in_queue": 0,
  "requests_completed": 0,
  "retries_triggered": 0,
  "timeouts": 0
}
```

Perintah untuk mengulang pemeriksaan dari Laptop 4:

```powershell
curl.exe --noproxy '*' --connect-timeout 5 --max-time 10 --fail-with-body --silent --show-error http://10.19.165.207:7501/stats
```
