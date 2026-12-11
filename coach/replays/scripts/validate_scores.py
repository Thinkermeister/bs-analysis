"""notes.csv.gz の計算点数(scoreTotal)にコンボ倍率をかけて合計し、
リプレイ info の score と一致するかを確かめる。

使い方: python validate_scores.py notes.csv.gz replays_info.csv
倍率はゲームと同じく「ヒットで進捗を加算 → 倍率を上げる → その倍率で加点」の順。
bad/miss/bomb で倍率を半分にして進捗を 0 に戻す。
壁への接触(倍率が下がる)は notes に入っていないため、壁に当たった記録と
修飾子(modifiers)付きの記録は一致しないことがある。
"""
import collections
import csv
import gzip
import sys


def main(notes_path, info_path):
    info = {r["scoreId"]: r for r in csv.DictReader(open(info_path, encoding="utf-8"))}
    by = collections.defaultdict(list)
    with gzip.open(notes_path, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by[r["scoreId"]].append(r)
    res = collections.Counter()
    for sid, rows in by.items():
        m, prog, s = 1, 0, 0
        for r in rows:
            if r["eventType"] == "good":
                if m < 8:
                    prog += 1
                    if prog >= m * 2:
                        m, prog = m * 2, 0
                s += int(r["scoreTotal"]) * m
            else:
                m, prog = max(1, m // 2), 0
        i = info[sid]
        clean = i["modifiers"] == "" and i["wallHits"] == "0"
        key = ("clean_" if clean else "walls_or_mods_") + ("match" if s == int(i["score"]) else "diff")
        res[key] += 1
    for k in sorted(res):
        print(k, res[k])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
