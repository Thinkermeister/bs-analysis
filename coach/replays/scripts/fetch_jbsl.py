"""JBSL-Web の公開ページから JP Monthly Div.4 と JBSL J4 予選の順位表を取る(A154)。

使い方: python fetch_jbsl.py <出力フォルダ>
出力: jbsl_leagues.csv(リーグ一覧)、jbsl_standings.csv(リーグ×選手の総合順位)、
      jbsl_maps.csv(リーグ×譜面×選手の順位点・精度・ミス)、html/(取得した生ページ)
2 秒に 1 件。ログインは使わない。
"""
import csv
import html as H
import os
import re
import sys
import time
import urllib.request

BASE = "https://jbsl-web.herokuapp.com"
UA = {"User-Agent": "Mozilla/5.0 (personal analysis; 2 s interval)"}


def get(url):
    time.sleep(2)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def text(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def main(out):
    os.makedirs(os.path.join(out, "html"), exist_ok=True)
    lp = get(BASE + "/leagues/")
    open(os.path.join(out, "html", "leagues.html"), "w", encoding="utf-8").write(lp)
    leagues = []
    for m in re.finditer(r'<a href=\s*/leaderboard/(\d+)[^>]*>\s*([^<]+?)\s*</a>', lp):
        lid, title = m.group(1), H.unescape(m.group(2)).strip()
        if re.search(r"JP Monthly \d{4}-\d+ Div\.4", title) or re.search(r"JBSL\d+ J4 予選", title):
            leagues.append((lid, title))
    leagues = list(dict.fromkeys(leagues))
    with open(os.path.join(out, "jbsl_leagues.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("leagueId", "title")] + leagues)
    st_rows, map_rows = [], []
    for lid, title in leagues:
        p = os.path.join(out, "html", f"lb_{lid}.html")
        if os.path.exists(p):
            c = open(p, encoding="utf-8").read()
        else:
            c = get(f"{BASE}/leaderboard/{lid}")
            open(p, "w", encoding="utf-8").write(c)
        tables = re.findall(r"<table[\s\S]*?</table>", c)
        border = re.search(r"有効 PP 上限 : ([\d.]+)", c)
        nvalid = re.search(r"有効譜面数\s*(\d+)\s*/\s*(\d+)", text(c))
        for ti, tb in enumerate(tables):
            rows = re.findall(r"<tr[\s\S]*?</tr>", tb)
            head = text(rows[0]) if rows else ""
            cap_m = None
            # 譜面ごとの表の直前にある見出し(曲名)を探す
            start = c.find(tb)
            pre = text(c[max(0, start - 1500):start])
            mm = re.findall(r"([^#]{3,200}?\((?:Easy|Normal|Hard|Expert|ExpertPlus|Expert\+)\) by [^ ]+)", pre)
            cap_m = mm[-1].strip() if mm else ""
            for r in rows[1:]:
                cells = [text(x) for x in re.findall(r"<td[\s\S]*?</td>", r)]
                if not cells:
                    continue
                if "順位点 比率" in head or "有効 精度" in head:
                    st_rows.append([lid, title, border.group(1) if border else "",
                                    nvalid.group(1) if nvalid else "", nvalid.group(2) if nvalid else ""] + cells[:6])
                elif "Accuracy" in head:
                    map_rows.append([lid, title, ti, cap_m] + cells[:6])
        print(lid, title, len(tables), flush=True)
    with open(os.path.join(out, "jbsl_standings.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["leagueId", "title", "border", "validMaps", "totalMaps", "rank", "player", "points", "ratio", "nValid", "validAcc"])
        w.writerows(st_rows)
    with open(os.path.join(out, "jbsl_maps.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["leagueId", "title", "tableIdx", "map", "rank", "player", "points", "valid", "accuracy", "miss"])
        w.writerows(map_rows)


if __name__ == "__main__":
    main(sys.argv[1])
