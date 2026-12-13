"""JBSL JP Monthly Div.4 の過去回(A154)から、3 位以内に入るのに何が要るかを見る(A122 の代わり)。

使い方: python analyze_jbsl.py <jbsl フォルダ> <出力フォルダ> [選手名]
"""
import os
import re
import sys

import numpy as np
import pandas as pd


def num(s):
    try:
        return float(str(s).replace("%", "").replace("#", "").strip())
    except ValueError:
        return np.nan


def main(src, out, me="Recursion"):
    os.makedirs(out, exist_ok=True)
    s = pd.read_csv(os.path.join(src, "jbsl_standings.csv"))
    m = pd.read_csv(os.path.join(src, "jbsl_maps.csv"))
    s["rankN"] = s["rank"].map(num); s["accN"] = s.validAcc.map(num)
    s["month"] = s.title.str.extract(r"(\d{4}-\d+)")
    m["rankN"] = m["rank"].map(num); m["accN"] = m.accuracy.map(num)
    m["map"] = m["map"].str.replace("すべて表示", "").str.replace("譜面別リーグ内順位", "").str.strip()
    m["month"] = m.title.str.extract(r"(\d{4}-\d+)")
    monthly = s[s.title.str.contains("JP Monthly")]
    top = monthly.pivot_table(index=["leagueId", "month"], columns="rankN", values="points", aggfunc="first")[[1.0, 2.0, 3.0, 4.0]]
    top.columns = ["p1", "p2", "p3", "p4"]
    mine = monthly[monthly.player == me].set_index(["leagueId", "month"])[["rankN", "points", "accN", "validMaps", "totalMaps"]]
    t = top.join(mine, how="left").reset_index()
    t["gapTo3"] = t.p3 - t.points
    t["ym"] = pd.to_datetime(t.month + "-1")
    t = t.sort_values("ym")
    t.drop(columns="ym").to_csv(os.path.join(out, "jbsl_div4_results.csv"), index=False)
    print(t.drop(columns="ym").to_string())
    part = t[t.rankN.notna()]
    print("参加", len(part), "3位以内", int((part.rankN <= 3).sum()), "4位以下で3位との差の中央値",
          part[part.rankN > 3].gapTo3.median())

    # 譜面ごと: 自分より上の人を抜くのに要る精度
    rows = []
    for (lid, mp), g in m[m.title.str.contains("JP Monthly")].groupby(["leagueId", "map"]):
        g = g.sort_values("rankN")
        if me not in set(g.player):
            continue
        my = g[g.player == me].iloc[0]
        above = g[g.rankN < my.rankN]
        for _, a in above.iterrows():
            rows.append({"leagueId": lid, "month": my.month, "map": mp, "myRank": my.rankN, "myAcc": my.accN,
                         "theirRank": a.rankN, "theirAcc": a.accN, "player": a.player,
                         "need": a.accN - my.accN, "myMiss": my.miss, "theirMiss": a.miss})
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(out, "jbsl_div4_overtake.csv"), index=False)
    if len(d):
        nxt = d.sort_values("theirRank").groupby(["leagueId", "map"]).tail(1)  # すぐ上の人
        print("\nすぐ上の人を抜くのに要る精度の差", nxt.need.describe().round(3).to_dict())
        print("差が 0.5% 以内の譜面の割合", round((nxt.need <= 0.5).mean(), 3), "1% 以内", round((nxt.need <= 1.0).mean(), 3))
        print("すぐ上の人がフルコン/自分がミスあり", (nxt.theirMiss == "FC").mean().round(3), (nxt.myMiss != "FC").mean().round(3))
        # 自分の各譜面の順位と FC
        myall = m[(m.player == me) & m.title.str.contains("JP Monthly")]
        print("自分の譜面順位の分布", myall.rankN.value_counts().sort_index().head(8).to_dict(), "FC率", (myall.miss == "FC").mean().round(3))
        # 4位以下の月: 譜面ごとに「すぐ上を抜く」だけで足りたか(+1 点ずつ、3 位の人を抜けば相手も −1)
        sim = []
        for lid, g in nxt.groupby("leagueId"):
            row = t[t.leagueId == lid].iloc[0]
            if not (row.rankN > 3):
                continue
            third = monthly[(monthly.leagueId == lid) & (monthly.rankN == 3)].player.iloc[0]
            gap = row.gapTo3
            gain, used = 0, []
            for _, r in g.sort_values("need").iterrows():
                if gain > gap:
                    break
                gain += 2 if r.player == third else 1
                used.append(r.need)
            sim.append({"leagueId": lid, "month": row.month, "gapTo3": gap, "mapsNeeded": len(used) if gain > gap else np.nan,
                        "maxAccNeeded": max(used) if used and gain > gap else np.nan})
        sim = pd.DataFrame(sim)
        sim.to_csv(os.path.join(out, "jbsl_div4_sim.csv"), index=False)
        print("\n4位以下だった月: すぐ上の人を何譜面で抜けば3位に届いたか\n", sim.to_string())


if __name__ == "__main__":
    main(*sys.argv[1:4])
