# 記事一覧の更新 / Updating the article list

`articles/data.json` is built from note and Substack. To add new posts:

```bash
cd articles/tools
mkdir -p /tmp/cwm-raw
python3 fetch.py /tmp/cwm-raw     # downloads the full lists (note API + Substack archive)
python3 update.py /tmp/cwm-raw    # classifies and writes ../data.json
```

- Classification is rule-based from titles (`SERIES`, `KEYWORDS`, `GUIDE`, `DOC` in update.py).
- Hand corrections go in `overrides.json` (by note key or Substack slug): `themes`, `level` (1–3), `kind`, `series`.
- English/Japanese pairs: add a line to `PAIRS` in update.py (Substack slug → part of the note title). English posts take the Japanese original's labels.
- "Start here" picks: `START_HERE` in update.py.
