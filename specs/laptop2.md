# Spesifikasi Laptop 2 (Anggota 2 — Worker `w1`, Lead E1–E3)

Dicatat pada: 2026-12-02 (sebelum eksperimen dimulai)

## Perangkat Keras

| Item | Nilai |
|---|---|
| Model | LENOVO 83DV |
| CPU | 13th Gen Intel(R) Core(TM) i5-13450HX (10 core / 16 thread, clock dasar 2,4 GHz) |
| RAM | 15,8 GB |

## Perangkat Lunak

| Item | Nilai |
|---|---|
| OS | Microsoft Windows 11 Home Single Language, versi 10.0.26300 (build 26300) |
| Python | 3.10.10 (virtualenv `.venv` di root repo) |
| pyzmq | 27.3.0 (libzmq 4.3.5) |
| Flask | 3.1.3 |
| requests | 2.34.2 |
| scikit-learn | 1.7.2 |
| numpy | 2.2.6 |

Dependensi dipasang dengan `pip install -r implementasi/requirements.txt`.
`random_state=42` dipakai untuk semua mode `scikit-learn`.

## Jaringan

| Item | Nilai |
|---|---|
| Jenis koneksi | Wi-Fi (Intel Wi-Fi 6E AX211 160MHz) ke hotspot HP Laptop 1 (SSID `F97F`), bukan kabel LAN |
| Kecepatan link saat dicek | 72,2 Mbps terima, sinyal 85% (2026-12-02; bisa berubah selama pengujian) |
| IP Laptop 2 / gateway | 10.19.165.10 / 10.19.165.85 |
| IP Laptop 1 (`front_door`) | 10.19.165.207 (satu subnet, ping 12 ms) |
| Profil jaringan Windows | Public |
| Adapter lain aktif | Tailscale (VPN), vEthernet WSL |

## Catatan Pengujian
- Worker `w1` hanya membuat koneksi keluar (`connect`) ke Laptop 1, sehingga tidak perlu membuka port masuk di laptop ini.
- Kondisi jaringan (SSID, jarak ke access point, jumlah perangkat lain) belum dicatat; isi saat eksperimen berlangsung.
- Kecepatan Wi-Fi yang berubah-ubah menjadi salah satu keterbatasan eksperimen dan perlu disebut di laporan.
