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

## Internship

This project was built during the remote [Python internship](https://www.skill-me-intern.in/internships/python?utm_source=github&utm_medium=readme&utm_campaign=project_readme) at [SkillMe](https://www.skill-me-intern.in/?utm_source=github&utm_medium=readme). Each weekly milestone was reviewed and approved by the SkillMe team.

[![SkillMe Python internship](https://img.shields.io/static/v1?label=SkillMe&message=Python%20internship&color=4f46e5)](https://www.skill-me-intern.in/portfolio.html?student_id=4030)

Verified Proof of Work: https://www.skill-me-intern.in/portfolio.html?student_id=4030
