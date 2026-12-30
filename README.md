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
```text
Enter folder path to scan (press Enter for current): C:\Users\Sahil\Downloads

========================================================================
  PYSENTINEL v1.3  |  System & Storage Audit
  Host: LAPTOP-DEV01 (Windows 11)  |  Python 3.12.0
  2026-12-29 19:39:36  |  Scan time: 145.2 ms
========================================================================

  [1] DISK HEALTH
  --------------------------------------------------------------------
    Status           : [HEALTHY]
    Usage            : [███████████████████░░░░░░░░░░░] 62.6% Used
    Capacity         : Total 240.49 GB | Used 150.65 GB | Free 89.84 GB (37.4%)

  [2] DIRECTORY AUDIT  C:\Users\Sahil\Downloads
  --------------------------------------------------------------------
    Total size       : 5.75 GB
    Trend            : First recorded scan for this folder
    Structure        : 2012 files across 331 subfolders
    Duplicates       : 736 group(s) | 15.40 MB reclaimable
    Cleanup hints    : 74 empty file(s) | 131 stale file(s) (>180 days)

  [3] STORAGE BY FILE EXTENSION (Top 5)
  --------------------------------------------------------------------
    .iso         [████████████████░░░░]  77.8%      1 file(s)       4.47 GB
    .exe         [███░░░░░░░░░░░░░░░░░]  15.1%      3 file(s)     888.65 MB
    .txt         [░░░░░░░░░░░░░░░░░░░░]   2.3%      5 file(s)     133.45 MB
    .pdf         [░░░░░░░░░░░░░░░░░░░░]   0.9%     78 file(s)      55.90 MB
    [no ext]     [░░░░░░░░░░░░░░░░░░░░]   0.8%    266 file(s)      49.95 MB

  [4] TOP 5 LARGEST FILES
  --------------------------------------------------------------------
    1.      4.47 GB  ubuntu-24.04-desktop-amd64.iso
    2.    513.91 MB  NetBeans-Installer.exe
    3.    367.83 MB  Python-Setup-3.12.exe
    4.    133.44 MB  dataset_archive.txt
    5.     37.89 MB  Python_Handwritten_Notes.pdf

========================================================================
  [OK] Appended summary to 'health_log.txt'
  [OK] Exported audit to 'last_snapshot.json'
========================================================================
```

## Internship

This project was built during the remote [Python internship](https://skill-me-intern.in) at [SkillMe](https://skill-me-intern.in). Each weekly milestone was reviewed and approved by the SkillMe team.

[![SkillMe Python internship](https://shields.io)](https://skill-me-intern.in)

Verified Proof of Work: https://skill-me-intern.in
