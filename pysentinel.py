import argparse
import hashlib
import heapq
import json
import os
import platform
import shutil
import socket
import time
from collections import defaultdict
from datetime import datetime

os.system("")  # Windows terminal मध्ये ANSI colors सक्षम करण्यासाठी


class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def human_size(num_bytes):
    """Convert bytes into human-readable units."""
    sign = "-" if num_bytes < 0 else ""
    value = abs(float(num_bytes))

    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024:
            return f"{sign}{value:.2f} {unit}"
        value /= 1024

    return f"{sign}{value:.2f} PB"


def get_system_info():
    """Retrieve basic system information."""
    return {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
    }


def hash_file_fast(filepath, chunk_size=65536):
    """Calculate the SHA-256 hash of a complete file."""
    hasher = hashlib.sha256()

    try:
        with open(filepath, "rb") as file:
            for chunk in iter(lambda: file.read(chunk_size), b""):
                hasher.update(chunk)
    except OSError:
        return None

    return hasher.hexdigest()


def find_duplicates(size_groups):
    """Find duplicate files using file size and SHA-256 hash."""
    duplicate_sets = 0
    wasted_bytes = 0

    for size, paths in size_groups.items():
        if size == 0 or len(paths) < 2:
            continue

        hashes = defaultdict(list)

        for path in paths:
            digest = hash_file_fast(path)
            if digest is not None:
                hashes[digest].append(path)

        for duplicate_paths in hashes.values():
            if len(duplicate_paths) > 1:
                duplicate_sets += 1
                wasted_bytes += size * (len(duplicate_paths) - 1)

    return duplicate_sets, wasted_bytes


def deep_folder_audit(path, top_n=5, stale_days=180):
    """Audit folder size, extensions, duplicates, and stale files."""
    total_bytes = 0
    total_files = 0
    total_dirs = 0
    empty_files = 0
    stale_files = 0
    skipped_files = 0

    ext_stats = defaultdict(lambda: {"count": 0, "bytes": 0})
    size_groups = defaultdict(list)
    all_files = []

    stale_cutoff = time.time() - (stale_days * 86400)

    for root, dirs, files in os.walk(path):
        total_dirs += len(dirs)

        for name in files:
            filepath = os.path.join(root, name)

            try:
                stat_info = os.stat(filepath)
            except OSError:
                skipped_files += 1
                continue

            size = stat_info.st_size

            total_bytes += size
            total_files += 1
            all_files.append((size, filepath))

            if size == 0:
                empty_files += 1
            else:
                size_groups[size].append(filepath)

            if stat_info.st_mtime < stale_cutoff:
                stale_files += 1

            _, extension = os.path.splitext(name)
            ext_label = extension.lower() if extension else "[no ext]"
            ext_stats[ext_label]["count"] += 1
            ext_stats[ext_label]["bytes"] += size

    top_files = heapq.nlargest(top_n, all_files, key=lambda item: item[0])

    top_ext_by_size = sorted(
        ext_stats.items(),
        key=lambda item: item[1]["bytes"],
        reverse=True,
    )[:5]

    duplicate_sets, wasted_bytes = find_duplicates(size_groups)

    return {
        "total_bytes": total_bytes,
        "total_files": total_files,
        "total_dirs": total_dirs,
        "empty_files": empty_files,
        "stale_files": stale_files,
        "skipped_files": skipped_files,
        "duplicate_sets": duplicate_sets,
        "wasted_bytes": wasted_bytes,
        "top_extensions": top_ext_by_size,
        "top_files": top_files,
    }


def get_previous_snapshot(json_path="last_snapshot.json"):
    """Load the previous JSON snapshot if it exists."""
    if not os.path.exists(json_path):
        return None

    try:
        with open(json_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return None


def evaluate_health(free_pct):
    """Evaluate disk health based on free disk percentage."""
    if free_pct >= 25.0:
        return "HEALTHY", Colors.GREEN

    if free_pct >= 10.0:
        return "WARNING (Low Space)", Colors.YELLOW

    return "CRITICAL (Disk Almost Full)", Colors.RED


def make_progress_bar(used_pct, color, width=28):
    """Create a terminal progress bar."""
    safe_pct = max(0.0, min(100.0, used_pct))
    filled = int(safe_pct / 100 * width)
    bar = "#" * filled + "-" * (width - filled)

    return f"{color}[{bar}]{Colors.RESET} {used_pct:.1f}% Used"


def save_reports(timestamp, target_path, free_pct, status, sys_info, audit):
    """Append a log entry and save a JSON snapshot."""
    folder_bytes = audit["total_bytes"]

    log_line = (
        f"{timestamp} | Free Disk: {free_pct:.1f}% | "
        f"Folder ({target_path}) Size: {human_size(folder_bytes)} | "
        f"Status: {status} | Files: {audit['total_files']}\n"
    )

    with open("health_log.txt", "a", encoding="utf-8") as log_file:
        log_file.write(log_line)

    snapshot_data = {
        "timestamp": timestamp,
        "system": sys_info,
        "target_path": target_path,
        "health_status": status,
        "free_disk_percent": round(free_pct, 2),
        "folder_size_bytes": folder_bytes,
        "folder_size_human": human_size(folder_bytes),
        "total_files": audit["total_files"],
        "total_dirs": audit["total_dirs"],
        "duplicate_sets": audit["duplicate_sets"],
        "wasted_bytes": audit["wasted_bytes"],
        "largest_files": [
            {"size": human_size(size), "path": filepath}
            for size, filepath in audit["top_files"]
        ],
    }

    with open("last_snapshot.json", "w", encoding="utf-8") as json_file:
        json.dump(snapshot_data, json_file, indent=4)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="PySentinel - System Health & Storage Audit CLI"
    )
    parser.add_argument(
        "--path",
        type=str,
        default=None,
        help="Target directory path to scan",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of largest files to display (default: 5)",
    )
    parser.add_argument(
        "--stale",
        type=int,
        default=180,
        help="Days threshold for stale files (default: 180)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if args.top < 1:
        print(f"{Colors.RED}[ERROR] --top must be at least 1.{Colors.RESET}")
        return

    if args.stale < 0:
        print(f"{Colors.RED}[ERROR] --stale cannot be negative.{Colors.RESET}")
        return

    if args.path is not None:
        user_input = args.path
    else:
        user_input = input("Enter folder path to scan (press Enter for current): ")

    # Windows मध्ये path quotes सह paste झाला तर ते काढतो
    user_input = user_input.strip().strip('"').strip("'")
    target_path = user_input if user_input else "."

    if not os.path.isdir(target_path):
        print(
            f"\n{Colors.RED}[ERROR] Folder '{target_path}' not found. "
            f"Please enter a valid directory path.{Colors.RESET}"
        )
        return

    target_path = os.path.abspath(target_path)

    prev_snap = get_previous_snapshot()
    start_time = time.perf_counter()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sys_info = get_system_info()

    try:
        total_disk, used_disk, free_disk = shutil.disk_usage(target_path)
    except OSError as error:
        print(f"{Colors.RED}[ERROR] Disk info failed: {error}{Colors.RESET}")
        return

    audit = deep_folder_audit(
        target_path,
        top_n=args.top,
        stale_days=args.stale,
    )

    gb = 1024**3
    total_gb = total_disk / gb
    used_gb = used_disk / gb
    free_gb = free_disk / gb

    free_pct = (free_disk / total_disk) * 100 if total_disk else 0.0
    used_pct = 100.0 - free_pct
    health_status, status_color = evaluate_health(free_pct)

    elapsed_ms = (time.perf_counter() - start_time) * 1000
    folder_bytes = audit["total_bytes"]

    if prev_snap and prev_snap.get("target_path") == target_path:
        size_diff = folder_bytes - prev_snap.get("folder_size_bytes", folder_bytes)
        disk_diff = free_pct - prev_snap.get("free_disk_percent", free_pct)
        trend_text = (
            f"Size Delta: {human_size(size_diff)} | "
            f"Free Disk Delta: {disk_diff:+.2f}% "
            f"(vs {prev_snap.get('timestamp', 'previous scan')})"
        )
    else:
        trend_text = "First recorded scan"

    # Dashboard header
    print("\n" + "=" * 70)
    print(
        f"{Colors.BOLD}{Colors.CYAN}"
        "   PYSENTINEL v1.2 - ENTERPRISE SYSTEM & STORAGE AUDIT"
        f"{Colors.RESET}"
    )
    print(
        f"   Host: {sys_info['hostname']} ({sys_info['os']}) | "
        f"Python {sys_info['python_version']}"
    )
    print(f"   Timestamp: {timestamp} | Scan Speed: {elapsed_ms:.1f} ms")
    print("=" * 70)

    # [1] Disk health
    print(
        f"\n[1] DISK HEALTH STATUS : "
        f"{status_color}{Colors.BOLD}[{health_status}]{Colors.RESET}"
    )
    print(f"    Usage : {make_progress_bar(used_pct, status_color)}")
    print(
        f"    Total : {total_gb:.2f} GB | "
        f"Used: {used_gb:.2f} GB | "
        f"Free: {free_gb:.2f} GB ({free_pct:.1f}%)"
    )

    # [2] Directory audit
    print(f"\n[2] DIRECTORY AUDIT ({target_path})")
    print(f"    Total Size      : {Colors.BOLD}{human_size(folder_bytes)}{Colors.RESET}")
    print(f"    Trend Check     : {trend_text}")
    print(
        f"    Structure       : {audit['total_files']} files "
        f"across {audit['total_dirs']} subfolders"
    )
    print(
        f"    Duplicate Audit : {audit['duplicate_sets']} duplicate group(s) "
        f"({human_size(audit['wasted_bytes'])} reclaimable)"
    )
    print(
        f"    Cleanup Hints   : {audit['empty_files']} empty files (0 B) | "
        f"{audit['stale_files']} stale files (>{args.stale} days)"
    )

    if audit["skipped_files"] > 0:
        print(
            f"    Access Note     : {audit['skipped_files']} "
            "protected or inaccessible files safely skipped"
        )

    # [3] Storage by extension
    print("\n[3] STORAGE BY FILE EXTENSION (Top 5 by Size)")

    if not audit["top_extensions"]:
        print("    No files found.")
    else:
        for extension, info in audit["top_extensions"]:
            percentage = (info["bytes"] / folder_bytes) * 100 if folder_bytes else 0.0
            print(
                f"    {extension:<14} : "
                f"{info['count']:<5} file(s) | "
                f"{human_size(info['bytes']):<10} "
                f"({percentage:.1f}%)"
            )

    # [4] Largest files
    print(f"\n[4] TOP {args.top} LARGEST FILES")

    if not audit["top_files"]:
        print("    No files found.")
    else:
        for index, (size, filepath) in enumerate(audit["top_files"], start=1):
            relative_path = os.path.relpath(filepath, target_path)
            print(f"    {index}. {human_size(size):<10} -> {relative_path}")

    print("=" * 70)

    # Save reports once per scan
    try:
        save_reports(timestamp, target_path, free_pct, health_status, sys_info, audit)
        print(f"\n{Colors.GREEN}[OK] Appended summary to 'health_log.txt'{Colors.RESET}")
        print(f"{Colors.GREEN}[OK] Exported audit to 'last_snapshot.json'{Colors.RESET}")
    except OSError as error:
        print(f"{Colors.RED}[ERROR] Could not save reports: {error}{Colors.RESET}")


if __name__ == "__main__":
    main()