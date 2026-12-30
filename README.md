# PySentinel — Automated Web Intelligence & System Monitor

A zero-dependency Python command-line utility built strictly using the Python Standard Library (`os`, `shutil`, `hashlib`, `heapq`, `argparse`, `platform`, `socket`, `json`, `datetime`) to monitor system disk health, audit directory storage, detect SHA-256 duplicate files, and log historical snapshots.

## Features (Week 1)
- **Disk Health Monitoring:** Displays total, used, and free space in GB with a color-coded progress bar and status alerts (`HEALTHY`, `WARNING`, `CRITICAL`).
- **Deep Directory Audit:** Recursively scans target folders to count files, subfolders, empty files (`0 B`), and stale files (`>180 days`).
- **SHA-256 Duplicate Detector:** Identifies duplicate file groups by size and SHA-256 hash to calculate reclaimable disk space.
- **Storage Breakdown by Extension:** Ranks the top 5 file types by storage consumed.
- **Top Largest Files:** Uses `heapq.nlargest` to efficiently list the largest files.
- **Automated Logging & Trend Tracking:** Appends timestamped summaries to `health_log.txt` and exports structured metrics to `last_snapshot.json`.

## How to Run
1. Clone this repository:
   ```bash
   git clone https://github.com
   cd PySentinel
   ```
2. Run interactively:
   ```bash
   python pysentinel.py
   ```
3. Or run with optional CLI flags:
   ```bash
   python pysentinel.py --path "C:\Users\YourName\Downloads" --top 5 --stale 180
   ```

## Sample Output
PS D:\PySentinel> py pysentinel.py --path "D:\PySentinel"                                                                                            

======================================================================
   PYSENTINEL v1.2 - ENTERPRISE SYSTEM & STORAGE AUDIT
   Host: LAPTOP-U80ESFPP (Windows 11) | Python 3.12.0
   Timestamp: 2026-12-30 22:35:21 | Scan Speed: 168.8 ms
======================================================================

[1] DISK HEALTH STATUS : [HEALTHY]
    Usage : [#######---------------------] 28.0% Used
    Total : 234.37 GB | Used: 65.59 GB | Free: 168.79 GB (72.0%)

[2] DIRECTORY AUDIT (D:\PySentinel)
    Total Size      : 133.60 KB
    Trend Check     : Size Delta: 5.64 KB | Free Disk Delta: -0.00% (vs 2026-12-28 23:48:35)
    Structure       : 75 files across 50 subfolders
    Duplicate Audit : 1 duplicate group(s) (41.00 B reclaimable)
    Cleanup Hints   : 0 empty files (0 B) | 0 stale files (>180 days)

[3] STORAGE BY FILE EXTENSION (Top 5 by Size)
    [no ext]       : 46    file(s) | 39.37 KB   (29.5%)
    .sample        : 14    file(s) | 25.22 KB   (18.9%)
    .pyc           : 1     file(s) | 18.85 KB   (14.1%)
    .json          : 5     file(s) | 15.97 KB   (12.0%)
    .mjs           : 1     file(s) | 14.85 KB   (11.1%)

[4] TOP 5 LARGEST FILES
    1. 18.85 KB   -> __pycache__\monitor.cpython-312.pyc
    2. 14.85 KB   -> .github\modernize\.runtime\agent-hooks\guardModernizeDelegation.mjs
    3. 12.00 KB   -> pysentinel.py
    4. 10.39 KB   -> .git\objects\f6\0efa5dd2a983d505c8fb8f298013e9a8e31d16
    5. 5.36 KB    -> .git\objects\b0\76f077412c13fd15af8abac40950e45a5cc06e
======================================================================

[OK] Appended summary to 'health_log.txt'
[OK] Exported audit to 'last_snapshot.json'

## Internship

This project was built during the remote [Python internship](https://skill-me-intern.in) at [SkillMe](https://skill-me-intern.in). Each weekly milestone was reviewed and approved by the SkillMe team.

[![SkillMe Python internship](https://shields.io)](https://skill-me-intern.in)

Verified Proof of Work: https://skill-me-intern.in
