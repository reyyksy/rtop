# rtop

Alat bantu pemantau sistem dan pemeliharaan perangkat berbasis **Full CLI** (tanpa tampilan grafis/GUI) yang ringan, menggunakan bahasa Indonesia penuh, dan dirancang agar mudah dipahami oleh pemula—sebagai alternatif sederhana dari `htop` yang sering kali terlalu padat informasi.

Tanpa dependensi eksternal (hanya menggunakan pustaka bawaan Python 3), sehingga langsung siap pakai di berbagai sistem operasi.

## Fitur Utama

1. **Ringkasan Kesehatan Sistem** — Tampilan cepat status Storage utama, RAM, Swap, jumlah core CPU, beban prosesor (*load average*), dan lama sistem menyala (*uptime*) lengkap dengan grafik batang visual.
2. **Cek Detail Penyimpanan** — Menampilkan kapasitas total, ruang terpakai, dan sisa ruang kosong pada seluruh partisi atau drive yang terpasang.
3. **Pencari File Terbesar** — Memindai folder pilihan dan mengurutkan 15 file terbesar yang paling memakan kapasitas penyimpanan.
4. **Analisis Ukuran Folder** — Menghitung total ukuran setiap sub-folder dan file beserta persentasenya untuk melacak direktori yang membengkak.
5. **Cek RAM & Aplikasi Paling Berat** — Menampilkan penggunaan memori saat ini beserta daftar 10 proses/aplikasi dengan konsumsi RAM terbesar (lengkap dengan PID).
6. **Pemeliharaan & Pembersih Cache Aman** — Memindai file sampah/cache sementara (`pip`, `npm`, thumbnail, Trash, dan folder sementara sistem) tanpa menyentuh file pribadi, disertai konfirmasi sebelum menghapus.
7. **Info Perangkat & Jaringan Dasar** — Menampilkan hostname, detail sistem operasi, versi kernel, arsitektur CPU, versi Python, dan alamat IP lokal.

## Dukungan Sistem Operasi

| Sistem Operasi | File Launcher | Keterangan |
| :--- | :--- | :--- |
| **Linux** (Debian, Ubuntu, Arch, dll.) | `./run.sh` | Dijalankan langsung dari terminal |
| **Android (Termux)** | `./run.sh` | Membaca penyimpanan internal & `/proc` |
| **macOS** | `./run.sh` atau `run.command` | Bisa lewat Terminal atau klik 2x di Finder |
| **Windows** (10 / 11) | `run.bat` | Klik 2x atau jalankan via CMD / PowerShell |

## Prasyarat

* **Python 3** (biasanya sudah terpasang secara bawaan di Linux dan macOS).
  * **Debian / Ubuntu:** `sudo apt update && sudo apt install -y python3`
  * **Termux:** `pkg install python`
  * **Windows:** Unduh dari [python.org](https://www.python.org/downloads/) (centang *Add Python to PATH*).

## Cara Menjalankan

### Linux, Debian, Termux, & macOS
```bash
cd /data/home/gemini/workspace/app/rtop
chmod +x run.sh
./run.sh
```

### Windows
Buka folder `rtop` lalu klik dua kali **`run.bat`**, atau jalankan melalui CMD / PowerShell:
```cmd
cd path\ke\rtop
run.bat
```

## Kontrol Navigasi

* **Panah Atas / Bawah (`↑` / `↓`)** lalu tekan **`ENTER`** untuk memilih menu.
* **Tombol Angka (`0` – `7`)** untuk langsung membuka menu tanpa perlu menekan `ENTER`.
* **`q`**, **`ESC`**, atau **`0`** untuk keluar dari aplikasi.
