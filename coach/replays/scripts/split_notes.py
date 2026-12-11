"""notes.csv.gz を記録の年ごとに分ける(GitHub の 1 ファイル 100MB 制限のため)。
95MB を超える年は月ごとに分ける。

使い方: python split_notes.py notes.csv.gz scores_index.csv <出力フォルダ>
出力: notes_<年>.csv.gz または notes_<年>-<月>.csv.gz
"""
import csv
import gzip
import os
import sys
import time

LIMIT = 95 * 1024 * 1024


def split(src, index, out_dir, keyfn, prefix):
    keys = {}
    with open(index, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            keys[row["id"]] = keyfn(time.gmtime(int(row["timeset"])))
    writers, files = {}, {}
    with gzip.open(src, "rt", encoding="utf-8", newline="") as f:
        rd = csv.reader(f)
        header = next(rd)
        for row in rd:
            k = keys.get(row[0], "unknown")
            if k not in writers:
                path = os.path.join(out_dir, f"{prefix}{k}.csv.gz")
                files[k] = gzip.open(path, "wt", encoding="utf-8", newline="")
                writers[k] = csv.writer(files[k])
                writers[k].writerow(header)
            writers[k].writerow(row)
    for fh in files.values():
        fh.close()
    return {k: os.path.join(out_dir, f"{prefix}{k}.csv.gz") for k in files}


def main(src, index, out_dir):
    paths = split(src, index, out_dir, lambda t: str(t.tm_year), "notes_")
    big = [k for k, p in paths.items() if os.path.getsize(p) > LIMIT]
    if big:
        tmp = split(src, index, out_dir,
                    lambda t: f"{t.tm_year}-{t.tm_mon:02d}"
                    if str(t.tm_year) in big else "skip", "notes_")
        os.remove(os.path.join(out_dir, "notes_skip.csv.gz"))
        for k in big:
            os.remove(paths[k])
    for fn in sorted(os.listdir(out_dir)):
        if fn.startswith("notes_"):
            print(fn, round(os.path.getsize(os.path.join(out_dir, fn)) / 1e6, 1), "MB")


if __name__ == "__main__":
    main(*sys.argv[1:4])
