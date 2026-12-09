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
- Reading order within a series: by day, then the part number in the title (Top/guide first; (1), (4-2), 前編/中編/後編/番外編, Part 2), then publish time. If a series still comes out wrong, set `part` in `overrides.json` (e.g. `3.5` to place a post between (3) and (4)).
- A series can follow its Top article's order instead: add it to `"_series_top"` in `overrides.json` (series name → note key of the Top article). `fetch.py` then reads the order of links in that Top article, and the series is shown Top first, then in that order.
- English/Japanese pairs: add a line to `PAIRS` in update.py (Substack slug → part of the note title). English posts take the Japanese original's labels.
- "Start here" picks: `START_HERE` in update.py.
