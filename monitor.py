import argparse
import hashlib
import heapq
import json
import os
import platform
import shutil
import socket
import sys
import time
from collections import defaultdict
from datetime import datetime

if os.name == "nt":
    os.system("")  # Enable ANSI colors in Windows terminal

    LOG_FILE = "health_log.txt"
    SNAPSHOT_FILE = "last_snapshot.json"
    WIDTH = 72


class Colors:
    ENABLED = sys.stdout.isatty()
    RESET = "\033[0m" if ENABLED else ""
    BOLD = "\033[1m" if ENABLED else ""
    RED = "\033[91m" if ENABLED else ""
    GREEN = "\033[92m" if ENABLED else ""
    YELLOW = "\033[93m" if ENABLED else ""
    CYAN = "\033[96m" if ENABLED else ""
    GRAY = "\033[90m" if ENABLED else ""


def paint(text, *codes):
    """Apply color/style codes to text."""
    return "".join(codes) + str(text) + Colors.RESET


def human_size(num_bytes):
    """Convert bytes into a human-readable unit."""
    sign = "-" if num_bytes < 0 else ""
    value = abs(float(num_bytes))

    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024:
            return f"{sign}{value:.2f} {unit}"
        value /= 1024

        return f"{sign}{value:.2f} PB"


def size_color(size_bytes):
    """Pick a color based on file size."""
    if size_bytes >= 1024**3:
        return Colors.RED
    if size_bytes >= 100 * 1024**2:
        return Colors.YELLOW
    return Colors.GREEN


def usage_color(used_pct):
    """Pick a color based on disk usage percentage."""
    if used_pct < 75:
        return Colors.GREEN
    if used_pct < 90:
        return Colors.YELLOW
    return Colors.RED


def bar(pct, color, width=30):
    """Build a colored progress bar."""
    pct = max(0.0, min(100.0, pct))
    filled = round(pct / 100 * width)
    return paint("█" * filled, color) + paint("░" * (width - filled), Colors.GRAY)


def evaluate_health(free_pct):
    """Determine disk health status from free space percentage."""
    if free_pct >= 25.0:
        return "HEALTHY", Colors.GREEN
    if free_pct >= 10.0:
        return "WARNING (Low Space)", Colors.YELLOW
    return "CRITICAL (Disk Almost Full)", Colors.RED


def get_system_info():
    """Collect basic system information."""
    return {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
    }


def get_previous_snapshot(json_path=SNAPSHOT_FILE):
    """Load the previous JSON snapshot if it exists."""
    if not os.path.exists(json_path):
        return None

    try:
        with open(json_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return None


def hash_file(filepath, chunk_size=65536):
    """Compute the SHA-256 hash of an entire file."""
    hasher = hashlib.sha256()

    try:
        with open(filepath, "rb") as file:
            for chunk in iter(lambda: file.read(chunk_size), b""):
                hasher.update(chunk)
    except OSError:
        return None

    return hasher.hexdigest()


def find_duplicates(size_groups):
    """Find duplicate files among files that share the same size."""
    duplicate_sets = 0
    wasted_bytes = 0

    for size, paths in size_groups.items():
        if len(paths) < 2:
            continue

        by_hash = defaultdict(list)

        for path in paths:
            digest = hash_file(path)
            if digest:
                by_hash[digest].append(path)

                for group in by_hash.values():
                    if len(group) > 1:
                        duplicate_sets += 1
                        wasted_bytes += size * (len(group) - 1)

                        return duplicate_sets, wasted_bytes


def deep_folder_audit(path, top_n=5, stale_days=180):
    """Scan a folder for size, extensions, duplicates and stale files."""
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

                    top_files = heapq.nlargest(
                        top_n, all_files, key=lambda item: item[0]
                    )

                    top_extensions = sorted(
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
                        "top_extensions": top_extensions,
                        "top_files": top_files,
                    }


def save_reports(timestamp, target_path, free_pct, status, sys_info, audit):
    """Append a log entry and save the JSON snapshot."""
    folder_bytes = audit["total_bytes"]

    log_line = (
        f"{timestamp} | Free Disk: {free_pct:.1f}% | "
        f"Folder ({target_path}) Size: {human_size(folder_bytes)} | "
        f"Status: {status} | Files: {audit['total_files']}\n"
    )

    with open(LOG_FILE, "a", encoding="utf-8") as log_file:
        log_file.write(log_line)

        snapshot = {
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

        with open(SNAPSHOT_FILE, "w", encoding="utf-8") as json_file:
            json.dump(snapshot, json_file, indent=4)


def print_header(sys_info, timestamp, elapsed_ms):
    """Print the dashboard header."""
    line = paint("=" * WIDTH, Colors.CYAN)
    print()
    print(line)
    print(
        paint("  PYSENTINEL v1.3  |  System & Storage Audit", Colors.BOLD, Colors.CYAN)
    )
    print(
        paint(
            f"  Host: {sys_info['hostname']} ({sys_info['os']})  |  "
            f"Python {sys_info['python_version']}",
            Colors.GRAY,
        )
    )
    print(paint(f"  {timestamp}  |  Scan time: {elapsed_ms:.1f} ms", Colors.GRAY))
    print(line)


def section(title):
    """Print a section title with an underline."""
    print()
    print(paint(f"  {title}", Colors.BOLD, Colors.CYAN))
    print(paint("  " + "-" * (WIDTH - 4), Colors.GRAY))


def row(label, value):
    """Print a labeled row inside a section."""
    print(f"    {paint(f'{label:<17}', Colors.GRAY)}: {value}")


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
        print(paint("[ERROR] --top must be at least 1.", Colors.RED))
        return

    if args.stale < 0:
        print(paint("[ERROR] --stale cannot be negative.", Colors.RED))
        return

    if args.path is not None:
        raw_path = args.path
    else:
        raw_path = input("Enter folder path to scan (press Enter for current): ")

        raw_path = raw_path.strip().strip('"').strip("'")
        target_path = os.path.abspath(raw_path or ".")

        if not os.path.isdir(target_path):
            print(paint(f"[ERROR] Folder '{target_path}' not found.", Colors.RED))
            return

        prev_snap = get_previous_snapshot()
        start_time = time.perf_counter()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sys_info = get_system_info()

        try:
            total_disk, used_disk, free_disk = shutil.disk_usage(target_path)
        except OSError as error:
            print(paint(f"[ERROR] Disk info failed: {error}", Colors.RED))
            return

        audit = deep_folder_audit(target_path, top_n=args.top, stale_days=args.stale)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        gb = 1024**3
        total_gb = total_disk / gb
        used_gb = used_disk / gb
        free_gb = free_disk / gb
        free_pct = (free_disk / total_disk) * 100 if total_disk else 0.0
        used_pct = 100.0 - free_pct
        health_status, status_color = evaluate_health(free_pct)
        folder_bytes = audit["total_bytes"]

        # Trend compared with the previous scan of the same folder
        if prev_snap and prev_snap.get("target_path") == target_path:
            size_diff = folder_bytes - prev_snap.get("folder_size_bytes", folder_bytes)
            disk_diff = free_pct - prev_snap.get("free_disk_percent", free_pct)

            size_text = ("+" if size_diff >= 0 else "") + human_size(size_diff)
            size_text = paint(
                size_text, Colors.YELLOW if size_diff > 0 else Colors.GREEN
            )

            disk_text = paint(
                f"{disk_diff:+.2f}%",
                Colors.GREEN if disk_diff >= 0 else Colors.RED,
            )

            trend_text = (
                f"Size {size_text} | Free space {disk_text} "
                f"(vs {prev_snap.get('timestamp', 'previous scan')})"
            )
        else:
            trend_text = paint("First recorded scan for this folder", Colors.GRAY)

            print_header(sys_info, timestamp, elapsed_ms)

            # [1] Disk health
            section("[1] DISK HEALTH")
            row("Status", paint(f"[{health_status}]", Colors.BOLD, status_color))
            usage_col = usage_color(used_pct)
            row(
                "Usage",
                f"{bar(used_pct, usage_col)} {paint(f'{used_pct:.1f}%', usage_col)}",
            )
            free_text = paint(f"{free_gb:.2f} GB", status_color)
            row(
                "Capacity",
                f"Total {total_gb:.2f} GB | Used {used_gb:.2f} GB | "
                f"Free {free_text} ({free_pct:.1f}%)",
            )

            # [2] Directory audit
            section(f"[2] DIRECTORY AUDIT  {target_path}")
            row(
                "Total size",
                paint(human_size(folder_bytes), Colors.BOLD, size_color(folder_bytes)),
            )
            row("Trend", trend_text)
            row(
                "Structure",
                f"{audit['total_files']} files across {audit['total_dirs']} subfolders",
            )

            dup_color = Colors.YELLOW if audit["duplicate_sets"] else Colors.GREEN
            row(
                "Duplicates",
                paint(f"{audit['duplicate_sets']} group(s)", dup_color)
                + f" | {paint(human_size(audit['wasted_bytes']), dup_color)} reclaimable",
            )

            empty_color = Colors.YELLOW if audit["empty_files"] else Colors.GREEN
            stale_color = Colors.YELLOW if audit["stale_files"] else Colors.GREEN
            empty_text = paint(f"{audit['empty_files']} empty file(s)", empty_color)
            stale_text = paint(
                f"{audit['stale_files']} stale file(s) (>{args.stale} days)",
                stale_color,
            )
            row("Cleanup hints", f"{empty_text} | {stale_text}")

            if audit["skipped_files"] > 0:
                row(
                    "Access note",
                    paint(
                        f"{audit['skipped_files']} inaccessible file(s) skipped",
                        Colors.YELLOW,
                    ),
                )

                # [3] Storage by extension
                section("[3] STORAGE BY FILE EXTENSION (Top 5)")

                if not audit["top_extensions"]:
                    print("    No files found.")
                else:
                    for extension, info in audit["top_extensions"]:
                        pct = (
                            (info["bytes"] / folder_bytes) * 100
                            if folder_bytes
                            else 0.0
                        )
                        size_text = human_size(info["bytes"])
                        colored_size = paint(
                            f"{size_text:>12}", size_color(info["bytes"])
                        )
                        print(
                            f"    {extension:<12} {bar(pct, Colors.CYAN, 20)} "
                            f"{pct:5.1f}%  {info['count']:>5} file(s)  {colored_size}"
                        )

                        # [4] Largest files
                        section(f"[4] TOP {args.top} LARGEST FILES")

                        if not audit["top_files"]:
                            print("    No files found.")
                        else:
                            for index, (size, filepath) in enumerate(
                                audit["top_files"], start=1
                            ):
                                rel = os.path.relpath(filepath, target_path)
                                size_text = paint(
                                    f"{human_size(size):>12}",
                                    Colors.BOLD,
                                    size_color(size),
                                )
                                print(
                                    f"    {paint(f'{index}.', Colors.GRAY)} {size_text}  {rel}"
                                )

                                print()
                                print(paint("=" * WIDTH, Colors.CYAN))

                                # Save reports
                                try:
                                    save_reports(
                                        timestamp,
                                        target_path,
                                        free_pct,
                                        health_status,
                                        sys_info,
                                        audit,
                                    )
                                    print(
                                        paint(
                                            f"  [OK] Appended summary to '{LOG_FILE}'",
                                            Colors.GREEN,
                                        )
                                    )
                                    print(
                                        paint(
                                            f"  [OK] Exported audit to '{SNAPSHOT_FILE}'",
                                            Colors.GREEN,
                                        )
                                    )
                                except OSError as error:
                                    print(
                                        paint(
                                            f"  [ERROR] Could not save reports: {error}",
                                            Colors.RED,
                                        )
                                    )

                                    print(paint("=" * WIDTH, Colors.CYAN))


if __name__ == "__main__":
    main()
