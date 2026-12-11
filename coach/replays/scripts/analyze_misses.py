"""ミス・バッドカット・中心点ゼロ(acc=0)が、レーン・方向・並びで偏るかを集計する。

使い方: python analyze_misses.py notes.csv.gz scores_index.csv <出力 CSV>

対象ノーツ: 爆弾・チェーンの子(scoringType 7)・Ignore/NoScore(1, 2)を除く。
指標:
  miss  = eventType が miss の割合
  bad   = eventType が bad の割合
  acc0  = good のうち scoreAcc が 0 の割合(切れたが中心点が 0 点)
各区分について「実測 ÷ 期待」(O/E)も出す。期待は、そのノーツが入っている記録全体の
率をノーツごとに足したもの。譜面の難しさやその日の調子の差を打ち消すための比で、
1.0 より大きいほど「同じ記録の中でも、その区分で起きやすい」。
"""
import collections
import csv
import gzip
import math
import sys
import time

DIRS = {0: "上", 1: "下", 2: "左", 3: "右", 4: "左上", 5: "右上", 6: "左下", 7: "右下", 8: "ドット"}
VEC = {0: (0, 1), 1: (0, -1), 2: (-1, 0), 3: (1, 0), 4: (-1, 1), 5: (1, 1), 6: (-1, -1), 7: (1, -1)}
LAYER = {0: "下段", 1: "中段", 2: "上段"}
COL = {0: "左端", 1: "内左", 2: "内右", 3: "右端"}
HAND = {0: "左手(赤)", 1: "右手(青)"}


def angle(a, b):
    if a not in VEC or b not in VEC:
        return "ドット含む"
    (x1, y1), (x2, y2) = VEC[a], VEC[b]
    c = (x1 * x2 + y1 * y2) / (math.hypot(x1, y1) * math.hypot(x2, y2))
    return f"{int(round(math.degrees(math.acos(max(-1, min(1, c))))))}°"


def gap_bin(g):
    if g is None:
        return "(最初の1つ)"
    for lim, lab in [(0.12, "<0.12秒"), (0.2, "0.12-0.2秒"), (0.3, "0.2-0.3秒"),
                     (0.5, "0.3-0.5秒"), (1.0, "0.5-1秒")]:
        if g < lim:
            return lab
    return "1秒以上"


def star_bin(s):
    try:
        s = float(s)
    except (TypeError, ValueError):
        return "★なし"
    return "★" + str(min(int(s), 12)) + ("+" if s >= 12 else "")


def features(rows, stars, year):
    """1 記録ぶんのノーツ(対象のみ)に特徴を付ける。"""
    rows.sort(key=lambda r: (r["t"], r["color"]))
    end = rows[-1]["t"] if rows else 1
    last = {}
    times_by_color = collections.defaultdict(set)
    same_hand_count = collections.Counter()
    for r in rows:
        times_by_color[r["color"]].add(round(r["t"], 3))
        same_hand_count[(r["color"], round(r["t"], 3))] += 1
    for r in rows:
        c = r["color"]
        # 「前」は同じ手で、時刻が違う直前のノーツ(スタック・スライダーの仲間は前とみなさない)
        p = last.get(c)
        if p is not None and abs(p["t"] - r["t"]) < 0.001:
            p = p.get("prev")
        r["prev"] = p
        f = {
            "手": HAND.get(c, "?"),
            "段": LAYER.get(r["layer"], "?"),
            "列": COL.get(r["col"], "範囲外"),
            "マス": LAYER.get(r["layer"], "?") + "・" + COL.get(r["col"], "範囲外"),
            "方向": DIRS.get(r["dir"], "?"),
            "手×列": HAND.get(c, "?") + "・" + COL.get(r["col"], "範囲外"),
            "手×方向": HAND.get(c, "?") + "・" + DIRS.get(r["dir"], "?"),
            "交差(反対側のレーン)": "交差" if (c == 0 and r["col"] >= 2) or (c == 1 and r["col"] <= 1) else "自分側",
            "同じ手の前との間隔": gap_bin(None if p is None else r["t"] - p["t"]),
            "同じ手の前との向きの差": "(最初の1つ)" if p is None else angle(p["dir"], r["dir"]),
            "同じ手の前との列の差": "(最初の1つ)" if p is None else f"{abs(r['col'] - p['col'])}列",
            "同じ手の前の結果": "(最初の1つ)" if p is None else p["ev"],
            "同時に反対の手のノーツ": "あり" if round(r["t"], 3) in times_by_color[1 - c] else "なし",
            "同じ手で同時(スタック等)": "あり" if same_hand_count[(c, round(r["t"], 3))] >= 2 else "なし",
            "曲の中の位置": f"{min(int(10 * r['t'] / end), 9) * 10}-{min(int(10 * r['t'] / end), 9) * 10 + 10}%" if end > 0 else "?",
            "★": stars,
            "年": year,
        }
        if p is not None and r["t"] - p["t"] < 0.3 and angle(p["dir"], r["dir"]) in ("135°", "180°"):
            f["速い切り返し(0.3秒未満で135°以上)"] = "該当"
        else:
            f["速い切り返し(0.3秒未満で135°以上)"] = "非該当"
        r["f"] = f
        last[c] = r
    for r in rows:
        r.pop("prev", None)
    return rows


def main(notes_path, index_path, out_csv):
    stars = {}
    with open(index_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            stars[row["id"]] = (star_bin(row["stars"]), time.strftime("%Y", time.gmtime(int(row["timeset"]))) + "年")

    # 集計: key=(特徴名, 値) -> [n, miss, bad, good, acc0, E_miss, E_bad, E_acc0(good の中)]
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0.0, 0.0, 0.0])
    total = [0, 0, 0, 0, 0]

    def flush(sid, rows):
        if not rows:
            return
        rows = features(rows, *stars.get(sid, ("★なし", "?")))
        n = len(rows)
        m = sum(r["ev"] == "miss" for r in rows)
        b = sum(r["ev"] == "bad" for r in rows)
        g = sum(r["ev"] == "good" for r in rows)
        a0 = sum(r["ev"] == "good" and r["acc"] == 0 for r in rows)
        pm, pb = m / n, b / n
        pa = a0 / g if g else 0.0
        total[0] += n; total[1] += m; total[2] += b; total[3] += g; total[4] += a0
        for r in rows:
            isg = r["ev"] == "good"
            for k, v in r["f"].items():
                a = agg[(k, v)]
                a[0] += 1
                a[1] += r["ev"] == "miss"
                a[2] += r["ev"] == "bad"
                a[3] += isg
                a[4] += isg and r["acc"] == 0
                a[5] += pm
                a[6] += pb
                a[7] += pa if isg else 0.0

    cur, rows = None, []
    with gzip.open(notes_path, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            st = int(r["scoringType"])
            if r["eventType"] == "bomb" or st in (1, 2, 7):
                continue
            if r["scoreId"] != cur:
                flush(cur, rows)
                cur, rows = r["scoreId"], []
            rows.append({"t": float(r["spawnTime"]), "color": int(r["colorType"]),
                         "col": int(r["lineIndex"]), "layer": int(r["noteLineLayer"]),
                         "dir": int(r["cutDirection"]), "ev": r["eventType"],
                         "acc": int(r["scoreAcc"]) if r["scoreAcc"] != "" else 0})
    flush(cur, rows)

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["特徴", "値", "ノーツ", "miss", "bad", "good", "acc0",
                    "miss率%", "bad率%", "acc0率%(goodの中)", "miss_O/E", "bad_O/E", "acc0_O/E"])
        for (k, v), a in sorted(agg.items()):
            n, m, b, g, a0, em, eb, ea = a
            w.writerow([k, v, n, m, b, g, a0,
                        round(100 * m / n, 3), round(100 * b / n, 3),
                        round(100 * a0 / g, 3) if g else "",
                        round(m / em, 2) if em else "", round(b / eb, 2) if eb else "",
                        round(a0 / ea, 2) if ea else ""])
    print("notes", total[0], "miss", total[1], "bad", total[2], "good", total[3], "acc0", total[4])


if __name__ == "__main__":
    main(*sys.argv[1:4])
