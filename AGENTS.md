# Panduan Agen — Tugas Akhir Sistem Terdistribusi (Topik C.7)

Proyek kelompok 4 mahasiswa (4 laptop *peer-to-peer*, tenggat **8 Desember 2026 pukul 00:00 WIB**) untuk topik **C.7: Multi-Batching Inferensi untuk Meningkatkan Throughput Model Ringan** (*Resource and Load Management*).

## Sumber Kebenaran Utama

- Spesifikasi CLI, dependensi, & skema CSV: [`implementasi/README.md`](implementasi/README.md)
- Jadwal, protokol eksperimen E1–E6, & rubrik laporan: [`laporan/rencana_eksekusi.md`](laporan/rencana_eksekusi.md)
- Urutan eksekusi sinkron 4 laptop per E1–E6: [`roles/panduan_eksekusi_per_e.md`](roles/panduan_eksekusi_per_e.md)
- Alamat IP Laptop 1 & daftar anggota aktif: [`roles/config_jaringan.md`](roles/config_jaringan.md)

## Gerbang Pemilihan Peran (*Role Gate*)

1. Jika pengguna belum menyebutkan perannya, tanyakan peran laptop mereka (**Laptop 1**, **Laptop 2**, **Laptop 3**, atau **Laptop 4**) lalu tunggu jawaban sebelum menjalankan perintah atau mengedit file.
2. Setelah pengguna menyatakan perannya, **baca HANYA file playbook peran yang sesuai** di bawah ini:
   - **Laptop 1** (Anggota 1 — *Front-Door Coordinator & Code Lead*): [`roles/laptop1_front_door.md`](roles/laptop1_front_door.md)
   - **Laptop 2** (Anggota 2 — *Worker `w1` & Lead Eksperimen E1–E3*): [`roles/laptop2_worker1.md`](roles/laptop2_worker1.md)
   - **Laptop 3** (Anggota 3 — *Worker `w2` & Lead Eksperimen E4–E6 / Fault Injection*): [`roles/laptop3_worker2.md`](roles/laptop3_worker2.md)
   - **Laptop 4** (Anggota 4 — *Benchmark Client, Worker `w3` pada E3 & Integrator Laporan/Grafik*): [`roles/laptop4_client_report.md`](roles/laptop4_client_report.md)

## Aturan Kolaborasi Git & Reproduksibilitas

- Jalankan `git pull --rebase` sebelum memulai sesi kerja, dan lakukan `git push` setiap selesai satu suite eksperimen atau draf bagian laporan.
- Tulis berkas keluaran hanya ke direktori kepemilikan peran masing-masing (`specs/laptop<N>.md`, `screenshots/laptop<N>/`, `results/laptop<N>_*/`, dan draf laporan bagiannya) agar bebas konflik *merge*.
- Gunakan `random_state=42` untuk seluruh mode `scikit-learn` (`sklearn-digits` dan `sklearn-mlp`).
- Catat spesifikasi mesin (CPU, RAM, OS, versi Python, jenis jaringan) di `specs/laptop<N>.md` sebelum memulai eksperimen.
