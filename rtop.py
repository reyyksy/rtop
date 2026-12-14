#!/usr/bin/env python3
"""
rtop - Alat Bantu Cek Sistem & Pemeliharaan Sederhana (Full CLI)
Kompatibel: Linux, Termux (Android), macOS, Windows (CMD / PowerShell / Git Bash)
Tanpa dependensi eksternal (pure Python 3 standard library).
"""

import os
import sys
import time
import shutil
import socket
import platform
import subprocess
from datetime import datetime

# ==============================================================================
# WARNA & STYLING ANSI (Otomatis aktif di Windows 10/11, Linux, macOS, Termux)
# ==============================================================================
if os.name == "nt":
    os.system("")  # Aktifkan dukungan ANSI escape sequence di Windows CMD

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
WHITE = "\033[97m"
BG_BLUE = "\033[44m"
BG_DARK = "\033[100m"


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def format_bytes(num_bytes):
    if num_bytes is None or num_bytes < 0:
        return "0 B"
    for unit in ["B", "KB", "MB", "GB", "TB", "PB"]:
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:.2f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.2f} EB"


def format_duration(seconds):
    if seconds is None or seconds < 0:
        return "Tidak diketahui"
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    parts = []
    if days > 0:
        parts.append(f"{days} hari")
    if hours > 0:
        parts.append(f"{hours} jam")
    parts.append(f"{minutes} menit")
    return ", ".join(parts)


def progress_bar(percent, width=28):
    percent = max(0.0, min(100.0, percent))
    filled = int(round(width * percent / 100.0))
    empty = width - filled
    if percent < 60:
        color = GREEN
    elif percent < 85:
        color = YELLOW
    else:
        color = RED
    bar = f"{color}{'█' * filled}{DIM}{'░' * empty}{RESET}"
    return f"[{bar}] {color}{BOLD}{percent:5.1f}%{RESET}"


def detect_os_friendly():
    sys_name = platform.system()
    if "TERMUX_VERSION" in os.environ or os.path.exists("/data/data/com.termux"):
        return f"Android (Termux {os.environ.get('TERMUX_VERSION', '')})".strip()
    if sys_name == "Linux":
        try:
            with open("/etc/os-release", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
        except Exception:
            pass
        return f"Linux ({platform.release()})"
    if sys_name == "Darwin":
        mac_ver = platform.mac_ver()[0]
        return f"macOS {mac_ver}".strip()
    if sys_name == "Windows":
        return f"Windows {platform.release()} ({platform.version()})"
    return f"{sys_name} {platform.release()}"


# ==============================================================================
# INPUT KEYBOARD LINTAS OS (ARROW KEYS + ANGKA + ESC/Q)
# ==============================================================================
def read_key():
    """Membaca 1 tombol keyboard (UP, DOWN, ENTER, angka, q, dll) tanpa perlu Enter."""
    if os.name == "nt":
        import msvcrt
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            ch2 = msvcrt.getwch()
            if ch2 == "H":
                return "UP"
            if ch2 == "P":
                return "DOWN"
            if ch2 == "K":
                return "LEFT"
            if ch2 == "M":
                return "RIGHT"
            return ""
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\x1b":
            return "ESC"
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch
    else:
        import tty
        import termios
        import select

        fd = sys.stdin.fileno()
        if not os.isatty(fd):
            line = sys.stdin.readline()
            return line.strip() if line else "q"

        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch in ("\r", "\n"):
                return "ENTER"
            if ch == "\x1b":
                rlist, _, _ = select.select([sys.stdin], [], [], 0.05)
                if rlist:
                    seq1 = sys.stdin.read(1)
                    if seq1 in ("[", "O"):
                        rlist2, _, _ = select.select([sys.stdin], [], [], 0.05)
                        if rlist2:
                            seq2 = sys.stdin.read(1)
                            if seq2 == "A":
                                return "UP"
                            if seq2 == "B":
                                return "DOWN"
                            if seq2 == "C":
                                return "RIGHT"
                            if seq2 == "D":
                                return "LEFT"
                return "ESC"
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def pause(msg="Tekan tombol apa saja untuk kembali ke menu..."):
    print(f"\n{DIM}{msg}{RESET}")
    try:
        read_key()
    except Exception:
        input()


# ==============================================================================
# PENGUMPUL DATA SISTEM LINTAS PLATFORM
# ==============================================================================
def get_storage_partitions():
    """Mengambil daftar partisi/drive penyimpanan lintas OS."""
    partitions = []
    seen_targets = set()

    if os.name == "nt":
        import string
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.exists(drive):
                try:
                    usage = shutil.disk_usage(drive)
                    partitions.append({
                        "mount": drive,
                        "device": f"Drive {letter}:",
                        "total": usage.total,
                        "used": usage.used,
                        "free": usage.free,
                    })
                except Exception:
                    pass
    else:
        # Cek /proc/mounts di Linux/Termux atau df -kP di macOS/BSD
        candidates = []
        if os.path.exists("/proc/mounts"):
            ignore_fs = {
                "proc", "sysfs", "devtmpfs", "devpts", "tmpfs", "cgroup",
                "cgroup2", "pstore", "bpf", "tracefs", "debugfs", "mqueue",
                "hugetlbfs", "fusectl", "configfs", "securityfs", "autofs",
                "overlay", "squashfs", "nsfs", "ramfs", "rpc_pipefs"
            }
            try:
                with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        parts = line.split()
                        if len(parts) >= 3:
                            dev, mnt, fstype = parts[0], parts[1], parts[2]
                            mnt = mnt.replace("\\040", " ")
                            if fstype in ignore_fs:
                                continue
                            if mnt.startswith(("/proc", "/sys", "/dev", "/run", "/snap")):
                                continue
                            candidates.append((dev, mnt))
            except Exception:
                pass
        else:
            try:
                out = subprocess.check_output(["df", "-kP"], text=True, stderr=subprocess.DEVNULL)
                for line in out.splitlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 6:
                        dev = parts[0]
                        mnt = " ".join(parts[5:])
                        if dev.startswith("/dev/") or mnt == "/":
                            candidates.append((dev, mnt))
            except Exception:
                pass

        # Pastikan path penting tetap masuk (terutama Termux /data/data/com.termux/files)
        important_paths = ["/", os.path.expanduser("~")]
        if os.path.exists("/storage/emulated/0"):
            important_paths.append("/storage/emulated/0")
        for p in important_paths:
            candidates.append(("Path Utama", p))

        for dev, mnt in candidates:
            if not os.path.exists(mnt):
                continue
            try:
                st = os.stat(mnt)
                key = (st.st_dev, shutil.disk_usage(mnt).total)
                if key in seen_targets:
                    continue
                seen_targets.add(key)
                usage = shutil.disk_usage(mnt)
                if usage.total <= 0:
                    continue
                partitions.append({
                    "mount": mnt,
                    "device": dev,
                    "total": usage.total,
                    "used": usage.used,
                    "free": usage.free,
                })
            except Exception:
                pass

    return partitions


def get_ram_info():
    """Mengambil info RAM total, terpakai, dan tersedia (lintas OS)."""
    sys_name = platform.system()

    # 1. Linux & Termux (/proc/meminfo)
    if os.path.exists("/proc/meminfo"):
        mem = {}
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    if ":" in line:
                        k, v = line.split(":", 1)
                        val = v.strip().split()[0]
                        mem[k.strip()] = int(val) * 1024
            total = mem.get("MemTotal", 0)
            avail = mem.get("MemAvailable", mem.get("MemFree", 0))
            used = max(0, total - avail)
            swap_total = mem.get("SwapTotal", 0)
            swap_free = mem.get("SwapFree", 0)
            swap_used = max(0, swap_total - swap_free)
            return {
                "total": total,
                "used": used,
                "free": avail,
                "swap_total": swap_total,
                "swap_used": swap_used,
            }
        except Exception:
            pass

    # 2. Windows (ctypes GlobalMemoryStatusEx)
    if sys_name == "Windows":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            total = stat.ullTotalPhys
            avail = stat.ullAvailPhys
            used = max(0, total - avail)
            swap_total = max(0, stat.ullTotalPageFile - total)
            swap_free = max(0, stat.ullAvailPageFile - avail)
            return {
                "total": total,
                "used": used,
                "free": avail,
                "swap_total": swap_total,
                "swap_used": max(0, swap_total - swap_free),
            }
        except Exception:
            pass

    # 3. macOS (sysctl + vm_stat)
    if sys_name == "Darwin":
        try:
            total = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
            vm = subprocess.check_output(["vm_stat"], text=True)
            page_size = 4096
            stats = {}
            for line in vm.splitlines():
                if "page size of" in line:
                    page_size = int(line.split("page size of")[1].split("bytes")[0].strip())
                elif ":" in line:
                    k, v = line.split(":", 1)
                    v = v.strip().rstrip(".")
                    if v.isdigit():
                        stats[k.strip()] = int(v) * page_size
            free_mem = stats.get("Pages free", 0) + stats.get("Pages speculative", 0)
            inactive = stats.get("Pages inactive", 0)
            avail = free_mem + inactive
            used = max(0, total - avail)
            return {
                "total": total,
                "used": used,
                "free": avail,
                "swap_total": 0,
                "swap_used": 0,
            }
        except Exception:
            pass

    return None


def get_cpu_and_uptime():
    """Mengambil info beban CPU, jumlah core, dan lama menyala (uptime)."""
    cores = os.cpu_count() or 1
    load_str = "Tidak tersedia"
    load_pct = None

    if hasattr(os, "getloadavg"):
        try:
            l1, l5, l15 = os.getloadavg()
            load_pct = min(100.0, (l1 / cores) * 100.0)
            load_str = f"{l1:.2f} (1m), {l5:.2f} (5m), {l15:.2f} (15m)"
        except Exception:
            pass
    elif os.name == "nt":
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average"],
                text=True, stderr=subprocess.DEVNULL
            ).strip()
            if out:
                load_pct = float(out)
                load_str = f"{load_pct:.1f}% rata-rata"
        except Exception:
            pass

    # Uptime
    uptime_sec = None
    if os.path.exists("/proc/uptime"):
        try:
            with open("/proc/uptime", "r", encoding="utf-8") as f:
                uptime_sec = float(f.read().split()[0])
        except Exception:
            pass
    elif os.name == "nt":
        try:
            import ctypes
            uptime_sec = ctypes.windll.kernel32.GetTickCount64() / 1000.0
        except Exception:
            pass
    elif platform.system() == "Darwin":
        try:
            out = subprocess.check_output(["sysctl", "-n", "kern.boottime"], text=True)
            # format: { sec = 1700000000, usec = 0 } ...
            sec_part = out.split("sec =")[1].split(",")[0].strip()
            uptime_sec = time.time() - float(sec_part)
        except Exception:
            pass

    return {
        "cores": cores,
        "arch": platform.machine(),
        "load_str": load_str,
        "load_pct": load_pct,
        "uptime": format_duration(uptime_sec),
    }


def get_top_processes(limit=10):
    """Mengambil daftar proses paling berat di RAM / CPU secara sederhana."""
    procs = []
    sys_name = platform.system()

    if sys_name in ("Linux", "Darwin"):
        try:
            # ps bekerja di Linux, macOS, dan sebagian besar Termux
            cmd = ["ps", "-eo", "pid,rss,pcpu,comm"]
            out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
            for line in out.splitlines()[1:]:
                parts = line.split(None, 3)
                if len(parts) == 4:
                    pid, rss_kb, cpu_p, comm = parts
                    if pid.isdigit():
                        procs.append({
                            "pid": int(pid),
                            "ram_bytes": int(rss_kb) * 1024,
                            "cpu": float(cpu_p.replace(",", ".")),
                            "name": os.path.basename(comm),
                        })
            procs.sort(key=lambda x: x["ram_bytes"], reverse=True)
            return procs[:limit]
        except Exception:
            pass

        # Fallback baca langsung dari /proc (sangat berguna di Termux yang ps-nya terbatas)
        if os.path.exists("/proc"):
            for entry in os.listdir("/proc"):
                if entry.isdigit():
                    try:
                        status_path = f"/proc/{entry}/status"
                        name = entry
                        rss_kb = 0
                        with open(status_path, "r", encoding="utf-8", errors="ignore") as f:
                            for line in f:
                                if line.startswith("Name:"):
                                    name = line.split(":", 1)[1].strip()
                                elif line.startswith("VmRSS:"):
                                    rss_kb = int(line.split(":", 1)[1].strip().split()[0])
                        if rss_kb > 0:
                            procs.append({
                                "pid": int(entry),
                                "ram_bytes": rss_kb * 1024,
                                "cpu": 0.0,
                                "name": name,
                            })
                    except Exception:
                        pass
            procs.sort(key=lambda x: x["ram_bytes"], reverse=True)
            return procs[:limit]

    elif sys_name == "Windows":
        try:
            ps_cmd = (
                "Get-Process | Sort-Object WorkingSet64 -Descending | "
                f"Select-Object -First {limit} Id,ProcessName,WorkingSet64 | "
                "ForEach-Object { \"$($_.Id)|$($_.ProcessName)|$($_.WorkingSet64)\" }"
            )
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                text=True, stderr=subprocess.DEVNULL
            )
            for line in out.splitlines():
                parts = line.strip().split("|")
                if len(parts) == 3 and parts[0].isdigit():
                    procs.append({
                        "pid": int(parts[0]),
                        "name": parts[1],
                        "ram_bytes": int(parts[2]),
                        "cpu": 0.0,
                    })
            return procs
        except Exception:
            pass

    return procs


# ==============================================================================
# FITUR-FITUR MENU UTAMA
# ==============================================================================
def print_header(subtitle):
    clear_screen()
    now = datetime.now().strftime("%d %b %Y • %H:%M:%S")
    print(f"{CYAN}{BOLD}╔════════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{CYAN}{BOLD}║  rtop — Pemantau Sistem & Pemeliharaan Sederhana (Full CLI)        ║{RESET}")
    print(f"{CYAN}{BOLD}╚════════════════════════════════════════════════════════════════════╝{RESET}")
    print(f" {DIM}Perangkat:{RESET} {WHITE}{socket.gethostname()}{RESET}  |  {DIM}OS:{RESET} {WHITE}{detect_os_friendly()}{RESET}")
    print(f" {DIM}Waktu    :{RESET} {WHITE}{now}{RESET}")
    print(f"{BLUE}{'─' * 70}{RESET}")
    print(f" {YELLOW}{BOLD}▶ {subtitle}{RESET}\n")


def feature_ringkasan():
    print_header("1. RINGKASAN KESEHATAN SISTEM (STORAGE, RAM & CPU)")

    # Storage utama
    home_dir = os.path.expanduser("~")
    usage = shutil.disk_usage(home_dir)
    pct_disk = (usage.used / usage.total * 100.0) if usage.total else 0.0
    print(f"{BOLD}📦 PENYIMPANAN UTAMA ({home_dir}){RESET}")
    print(f"   Status   : {progress_bar(pct_disk)}")
    print(f"   Terpakai : {YELLOW}{format_bytes(usage.used)}{RESET} dari {WHITE}{format_bytes(usage.total)}{RESET}")
    print(f"   Sisa     : {GREEN}{BOLD}{format_bytes(usage.free)}{RESET} kosong\n")

    # RAM
    ram = get_ram_info()
    print(f"{BOLD}🧠 MEMORI (RAM){RESET}")
    if ram and ram["total"] > 0:
        pct_ram = ram["used"] / ram["total"] * 100.0
        print(f"   Status   : {progress_bar(pct_ram)}")
        print(f"   Terpakai : {YELLOW}{format_bytes(ram['used'])}{RESET} dari {WHITE}{format_bytes(ram['total'])}{RESET}")
        print(f"   Tersedia : {GREEN}{BOLD}{format_bytes(ram['free'])}{RESET} siap dipakai")
        if ram["swap_total"] > 0:
            pct_swap = ram["swap_used"] / ram["swap_total"] * 100.0
            print(f"   Swap/Page: {format_bytes(ram['swap_used'])} / {format_bytes(ram['swap_total'])} ({pct_swap:.1f}%)")
    else:
        print(f"   {DIM}Informasi RAM tidak dapat dibaca di lingkungan ini.{RESET}")
    print()

    # CPU & Uptime
    cpu = get_cpu_and_uptime()
    print(f"{BOLD}⚙️  PROSESOR (CPU) & WAKTU NYALA{RESET}")
    print(f"   Core CPU : {WHITE}{cpu['cores']} Core{RESET} ({cpu['arch']})")
    if cpu["load_pct"] is not None:
        print(f"   Beban    : {progress_bar(cpu['load_pct'])}")
    print(f"   Load Avg : {WHITE}{cpu['load_str']}{RESET}")
    print(f"   Uptime   : {CYAN}{cpu['uptime']}{RESET}")

    pause()


def feature_detail_storage():
    print_header("2. CEK DETAIL PENYIMPANAN (SISA & TERPAKAI SEMUA DRIVE)")
    parts = get_storage_partitions()
    if not parts:
        print(f"{RED}Tidak ada partisi penyimpanan yang berhasil dibaca.{RESET}")
        pause()
        return

    for idx, p in enumerate(parts, 1):
        pct = (p["used"] / p["total"] * 100.0) if p["total"] else 0.0
        print(f"{BOLD}{idx}. {CYAN}{p['mount']}{RESET} {DIM}({p['device']}){RESET}")
        print(f"   Grafik   : {progress_bar(pct, width=32)}")
        print(
            f"   Total: {WHITE}{format_bytes(p['total'])}{RESET}  |  "
            f"Terpakai: {YELLOW}{format_bytes(p['used'])}{RESET}  |  "
            f"Sisa: {GREEN}{BOLD}{format_bytes(p['free'])}{RESET}\n"
        )

    pause()


def feature_file_terbesar():
    print_header("3. PENCARI FILE TERBESAR (PEMAKAN STORAGE)")
    default_path = os.path.expanduser("~")
    print(f"Masukkan folder yang ingin dipindai.")
    print(f"{DIM}Tekan ENTER langsung untuk memindai folder utama: {default_path}{RESET}")
    target = input(f"\n{CYAN}Path Folder > {RESET}").strip()
    if not target:
        target = default_path
    target = os.path.expanduser(target)

    if not os.path.exists(target) or not os.path.isdir(target):
        print(f"\n{RED}Folder tidak ditemukan: {target}{RESET}")
        pause()
        return

    print(f"\n{YELLOW}⏳ Sedang memindai file di {target} ... Mohon tunggu...{RESET}")
    top_files = []
    scanned_files = 0
    total_scanned_size = 0
    errors = 0

    # Folder sistem virtual Linux/macOS yang wajib dilewati agar tidak hang
    skip_dirs = {"/proc", "/sys", "/dev", "/run"}

    for root, dirs, files in os.walk(target, topdown=True):
        # Filter direktori virtual OS
        dirs[:] = [
            d for d in dirs
            if os.path.join(root, d) not in skip_dirs and not os.path.islink(os.path.join(root, d))
        ]
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                if os.path.islink(fpath):
                    continue
                size = os.path.getsize(fpath)
                scanned_files += 1
                total_scanned_size += size
                if len(top_files) < 15:
                    top_files.append((size, fpath))
                    top_files.sort(key=lambda x: x[0], reverse=True)
                elif size > top_files[-1][0]:
                    top_files[-1] = (size, fpath)
                    top_files.sort(key=lambda x: x[0], reverse=True)
            except Exception:
                errors += 1

    print_header("3. HASIL PEMINDAIAN 15 FILE TERBESAR")
    print(f" Folder dipindai : {WHITE}{target}{RESET}")
    print(f" Total file      : {WHITE}{scanned_files:,} file{RESET} (Total ukuran: {CYAN}{format_bytes(total_scanned_size)}{RESET})")
    if errors > 0:
        print(f" {DIM}({errors} file sistem dilewati karena izin akses){RESET}")
    print()

    if not top_files:
        print(f"{YELLOW}Tidak ditemukan file di folder ini.{RESET}")
    else:
        print(f" {BOLD}{'NO':<4} {'UKURAN':<12} LOKASI FILE{RESET}")
        print(f" {'─' * 66}")
        for idx, (size, fpath) in enumerate(top_files, 1):
            size_color = RED if size >= 1024**3 else (YELLOW if size >= 100 * 1024**2 else GREEN)
            print(f" {idx:<4} {size_color}{BOLD}{format_bytes(size):<12}{RESET} {fpath}")

    pause()


def feature_analisis_folder():
    print_header("4. ANALISIS UKURAN FOLDER (SUB-FOLDER TERBESAR)")
    default_path = os.path.expanduser("~")
    print(f"Lihat folder mana saja yang paling banyak memakan ruang.")
    print(f"{DIM}Tekan ENTER langsung untuk menganalisis: {default_path}{RESET}")
    target = input(f"\n{CYAN}Path Folder > {RESET}").strip()
    if not target:
        target = default_path
    target = os.path.expanduser(target)

    if not os.path.exists(target) or not os.path.isdir(target):
        print(f"\n{RED}Folder tidak ditemukan: {target}{RESET}")
        pause()
        return

    print(f"\n{YELLOW}⏳ Menghitung ukuran masing-masing sub-folder di {target} ...{RESET}")
    folder_sizes = []
    skip_dirs = {"/proc", "/sys", "/dev", "/run"}

    try:
        entries = os.listdir(target)
    except Exception as e:
        print(f"\n{RED}Gagal membaca folder: {e}{RESET}")
        pause()
        return

    for entry in entries:
        full_path = os.path.join(target, entry)
        if full_path in skip_dirs or os.path.islink(full_path):
            continue
        if os.path.isdir(full_path):
            total = 0
            for r, d, files in os.walk(full_path, topdown=True):
                d[:] = [x for x in d if os.path.join(r, x) not in skip_dirs and not os.path.islink(os.path.join(r, x))]
                for f in files:
                    fp = os.path.join(r, f)
                    try:
                        if not os.path.islink(fp):
                            total += os.path.getsize(fp)
                    except Exception:
                        pass
            folder_sizes.append((total, entry, "Folder"))
        elif os.path.isfile(full_path):
            try:
                folder_sizes.append((os.path.getsize(full_path), entry, "File"))
            except Exception:
                pass

    folder_sizes.sort(key=lambda x: x[0], reverse=True)
    grand_total = sum(x[0] for x in folder_sizes) or 1

    print_header("4. HASIL ANALISIS ISI FOLDER")
    print(f" Target : {WHITE}{target}{RESET} (Total: {CYAN}{format_bytes(grand_total)}{RESET})\n")
    print(f" {BOLD}{'NO':<4} {'TIPE':<8} {'UKURAN':<12} {'PORSI':<8} NAMA{RESET}")
    print(f" {'─' * 66}")

    for idx, (sz, name, kind) in enumerate(folder_sizes[:20], 1):
        pct = (sz / grand_total) * 100.0
        color = CYAN if kind == "Folder" else WHITE
        print(f" {idx:<4} {DIM}{kind:<8}{RESET} {YELLOW}{format_bytes(sz):<12}{RESET} {pct:5.1f}%   {color}{name}{RESET}")

    pause()


def feature_ram_dan_proses():
    print_header("5. CEK RAM & APLIKASI PALING BERAT")
    ram = get_ram_info()
    if ram and ram["total"] > 0:
        pct = ram["used"] / ram["total"] * 100.0
        print(f" {BOLD}Status RAM Saat Ini:{RESET} {progress_bar(pct)}")
        print(
            f" Total: {WHITE}{format_bytes(ram['total'])}{RESET}  |  "
            f"Terpakai: {YELLOW}{format_bytes(ram['used'])}{RESET}  |  "
            f"Tersedia: {GREEN}{BOLD}{format_bytes(ram['free'])}{RESET}\n"
        )

    print(f" {BOLD}10 Proses / Aplikasi Pemakan RAM Terbesar:{RESET}")
    procs = get_top_processes(limit=10)
    if not procs:
        print(f" {DIM}Daftar proses tidak tersedia di sistem ini.{RESET}")
    else:
        print(f" {BOLD}{'NO':<4} {'PID':<8} {'PEMAKAIAN RAM':<16} NAMA PROGRAM{RESET}")
        print(f" {'─' * 66}")
        for idx, p in enumerate(procs, 1):
            print(f" {idx:<4} {DIM}{p['pid']:<8}{RESET} {YELLOW}{BOLD}{format_bytes(p['ram_bytes']):<16}{RESET} {WHITE}{p['name']}{RESET}")

    print(f"\n {DIM}Tips Pemula: Jika RAM penuh (>85%), tutup aplikasi di daftar atas yang tidak dipakai.{RESET}")
    pause()


def feature_maintenance_bersih():
    print_header("6. PEMELIHARAAN & PEMBERSIH FILE SEMENTARA (AMAN)")
    print(" Fitur ini akan memindai file sampah/cache sementara yang aman dibersihkan.")
    print(" Tidak ada file pribadi (Dokumen, Foto, Video, Kode) yang akan disentuh.\n")

    candidates = []
    home = os.path.expanduser("~")

    # Kumpulkan folder cache/temp umum lintas OS
    potential_paths = [
        (os.path.join(home, ".cache", "pip"), "Cache pip (Python)"),
        (os.path.join(home, ".npm", "_cacache"), "Cache npm (Node.js)"),
        (os.path.join(home, ".cache", "thumbnails"), "Cache Thumbnail Gambar"),
        (os.path.join(home, ".local", "share", "Trash", "files"), "Tempat Sampah (Trash Linux)"),
    ]

    if os.name == "nt":
        win_temp = os.environ.get("TEMP")
        if win_temp:
            potential_paths.append((win_temp, "Folder Temporary Windows (%TEMP%)"))
    else:
        # Di Linux/Termux cek temp khusus milik user saat ini saja agar aman
        user_tmp = os.environ.get("TMPDIR", "/tmp")
        if os.path.exists(user_tmp) and user_tmp != "/tmp":
            potential_paths.append((user_tmp, f"Folder Sementara ({user_tmp})"))

    for path, desc in potential_paths:
        if os.path.exists(path) and os.path.isdir(path):
            sz = 0
            count = 0
            for r, _, files in os.walk(path):
                for f in files:
                    fp = os.path.join(r, f)
                    try:
                        if not os.path.islink(fp):
                            sz += os.path.getsize(fp)
                            count += 1
                    except Exception:
                        pass
            if sz > 0:
                candidates.append((path, desc, sz, count))

    if not candidates:
        print(f" {GREEN}✓ Mantap! Sistem Anda sudah bersih, tidak ada cache besar yang ditemukan.{RESET}")
        pause()
        return

    total_cleanable = sum(c[2] for c in candidates)
    print(f" {BOLD}Ditemukan {len(candidates)} lokasi cache/sampah:{RESET}\n")
    for idx, (path, desc, sz, count) in enumerate(candidates, 1):
        print(f" {idx}. {WHITE}{BOLD}{desc}{RESET}")
        print(f"    Lokasi : {DIM}{path}{RESET}")
        print(f"    Ukuran : {YELLOW}{format_bytes(sz)}{RESET} ({count} file)\n")

    print(f" Total ruang yang bisa dihemat: {GREEN}{BOLD}{format_bytes(total_cleanable)}{RESET}")
    confirm = input(f"\n Apakah Anda ingin membersihkan semua cache di atas sekarang? (y/N) > ").strip().lower()

    if confirm == "y":
        freed = 0
        for path, desc, _, _ in candidates:
            print(f" {YELLOW}Membersihkan {desc}...{RESET}")
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                try:
                    if os.path.isfile(item_path) or os.path.islink(item_path):
                        sz = os.path.getsize(item_path)
                        os.unlink(item_path)
                        freed += sz
                    elif os.path.isdir(item_path):
                        # hitung dulu
                        sub_sz = sum(
                            os.path.getsize(os.path.join(r, f))
                            for r, _, fs in os.walk(item_path)
                            for f in fs
                            if not os.path.islink(os.path.join(r, f))
                        )
                        shutil.rmtree(item_path, ignore_errors=True)
                        freed += sub_sz
                except Exception:
                    pass
        print(f"\n {GREEN}{BOLD}✓ Selesai! Berhasil membebaskan sekitar {format_bytes(freed)} ruang penyimpanan.{RESET}")
    else:
        print(f"\n {DIM}Pembersihan dibatalkan. Tidak ada file yang dihapus.{RESET}")

    pause()


def feature_info_jaringan():
    print_header("7. INFO PERANGKAT & JARINGAN DASAR")
    print(f" {BOLD}Nama Perangkat (Hostname) :{RESET} {WHITE}{socket.gethostname()}{RESET}")
    print(f" {BOLD}Sistem Operasi            :{RESET} {WHITE}{detect_os_friendly()}{RESET}")
    print(f" {BOLD}Kernel / Versi OS         :{RESET} {WHITE}{platform.version()}{RESET}")
    print(f" {BOLD}Arsitektur CPU            :{RESET} {WHITE}{platform.machine()}{RESET}")
    print(f" {BOLD}Versi Python              :{RESET} {WHITE}{platform.python_version()}{RESET}")
    print(f" {BOLD}Direktori Aktif           :{RESET} {WHITE}{os.getcwd()}{RESET}")

    # Cek IP Lokal
    local_ip = "Tidak terhubung"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        try:
            local_ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            pass

    print(f" {BOLD}Alamat IP Lokal           :{RESET} {CYAN}{local_ip}{RESET}")
    pause()


# ==============================================================================
# MENU NAVIGASI INTERAKTIF (ARROW KEY + ANGKA)
# ==============================================================================
MENU_ITEMS = [
    ("1", "Ringkasan Sistem (Cek Cepat Storage, RAM & CPU)", feature_ringkasan),
    ("2", "Cek Detail Penyimpanan (Sisa & Terpakai Semua Drive)", feature_detail_storage),
    ("3", "Cari File Terbesar (Temukan File Pemakan Ruang)", feature_file_terbesar),
    ("4", "Analisis Ukuran Folder (Cek Sub-Folder Terbesar)", feature_analisis_folder),
    ("5", "Cek RAM & Aplikasi Paling Berat", feature_ram_dan_proses),
    ("6", "Pemeliharaan & Bersihkan Cache / Sampah Aman", feature_maintenance_bersih),
    ("7", "Info Perangkat & Jaringan Dasar", feature_info_jaringan),
    ("0", "Keluar dari rtop", None),
]


def draw_menu(selected_idx):
    clear_screen()
    print(f"{CYAN}{BOLD}╔════════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"{CYAN}{BOLD}║  rtop — Pemantau Sistem & Pemeliharaan Mudah untuk Pemula          ║{RESET}")
    print(f"{CYAN}{BOLD}╚════════════════════════════════════════════════════════════════════╝{RESET}")
    print(f" {DIM}OS:{RESET} {WHITE}{detect_os_friendly()}{RESET}  |  {DIM}Host:{RESET} {WHITE}{socket.gethostname()}{RESET}")
    print(f"{BLUE}{'─' * 70}{RESET}")
    print(f" {BOLD}Pilih menu di bawah ini:{RESET}\n")

    for idx, (num, label, _) in enumerate(MENU_ITEMS):
        if idx == selected_idx:
            print(f"  {BG_BLUE}{WHITE}{BOLD} ▶ [{num}] {label:<57} {RESET}")
        else:
            num_color = RED if num == "0" else CYAN
            print(f"    {num_color}{BOLD}[{num}]{RESET} {label}")

    print(f"\n{BLUE}{'─' * 70}{RESET}")
    print(f" {DIM}Navigasi:{RESET} Gunakan tombol {YELLOW}Panah Atas/Bawah (↑/↓){RESET} + {GREEN}ENTER{RESET},")
    print(f"           atau langsung tekan tombol angka {CYAN}0 - 7{RESET} pada keyboard.")


def main():
    selected_idx = 0
    while True:
        draw_menu(selected_idx)
        key = read_key()

        if key == "UP":
            selected_idx = (selected_idx - 1) % len(MENU_ITEMS)
        elif key == "DOWN":
            selected_idx = (selected_idx + 1) % len(MENU_ITEMS)
        elif key == "ENTER":
            _, _, action = MENU_ITEMS[selected_idx]
            if action is None:
                clear_screen()
                print(f"{GREEN}Terima kasih telah menggunakan rtop! Sampai jumpa.{RESET}")
                break
            action()
        elif key in ("q", "Q", "ESC"):
            clear_screen()
            print(f"{GREEN}Terima kasih telah menggunakan rtop! Sampai jumpa.{RESET}")
            break
        else:
            # Cek apakah user menekan angka menu secara langsung
            for idx, (num, _, action) in enumerate(MENU_ITEMS):
                if key == num:
                    selected_idx = idx
                    if action is None:
                        clear_screen()
                        print(f"{GREEN}Terima kasih telah menggunakan rtop! Sampai jumpa.{RESET}")
                        return
                    action()
                    break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        clear_screen()
        print(f"\n{YELLOW}Program dihentikan oleh pengguna. Sampai jumpa!{RESET}")
        sys.exit(0)
