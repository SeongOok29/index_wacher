# Self Updating Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the dashboard deployable as a GitHub Pages site that refreshes public market data on a schedule without blank-screen failures.

**Architecture:** Keep the static `index.html` dashboard and make data generation deterministic. Python collectors write `data/hourly.json` and `data/daily.json`; a shared contract module fills previous/default values when a source fails. GitHub Actions builds those JSON files and deploys the site artifact to Pages.

**Tech Stack:** Static HTML, ECharts CDN, Python 3.12, requests, yfinance, pykrx, GitHub Actions Pages.

---

### Task 1: Data Contract

**Files:**
- Create: `scripts/data_contract.py`
- Create: `tests/test_data_contract.py`
- Create: `scripts/validate_data.py`

- [ ] Write failing unittest cases for `merge_hourly_contract`, `merge_daily_contract`, and JSON validation.
- [ ] Run `python3 -m unittest tests/test_data_contract.py` and verify import/behavior failures.
- [ ] Implement contract defaults, deep merge, and validation helpers.
- [ ] Run unittest again and verify pass.

### Task 2: Collector Hardening

**Files:**
- Modify: `scripts/collect_hourly.py`
- Modify: `scripts/collect_daily.py`
- Create: `requirements.txt`

- [ ] Add tests or validation command showing malformed daily output fails.
- [ ] Make collectors write contract-valid JSON even when individual sources fail.
- [ ] Fix `^TNX` yield formatting and stop using the broken BDI/CCFI year scrape as live data.
- [ ] Run collectors and `scripts/validate_data.py`.

### Task 3: Frontend Runtime Guard

**Files:**
- Modify: `index.html`

- [ ] Add a Playwright smoke check reproducing the previous `daily.flow = null` blank-screen failure.
- [ ] Merge loaded JSON with browser-side defaults before rendering.
- [ ] Re-run desktop and mobile smoke checks and confirm no page errors or horizontal overflow.

### Task 4: GitHub Pages Automation

**Files:**
- Create: `.github/workflows/deploy-pages.yml`
- Modify: `README.md`

- [ ] Add Pages workflow with hourly schedule, manual dispatch, Python setup, data validation, artifact upload, and deploy.
- [ ] Document the Pages URL and optional secrets.
- [ ] Run local verification, commit, push to `origin/main`.
