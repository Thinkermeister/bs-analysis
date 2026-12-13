"""BeatLeader の全試行の記録で「2 回目のほうが成功しやすいか」(本人の実感)・A052・A084・A101 を見る。

使い方: python analyze_attempts.py <attempts.csv> <出力フォルダ>
endType: 1=クリア 2=失敗(体力切れ) 3=やり直し(リスタート) 4=途中でやめた 5=練習モード
  (値の意味は件数・曲の中で終わった位置・フルコン率から判断:3 は曲の 9% 地点、2 は 25%、4 は 33%、1 は 100%)
attemptsCount: その譜面での何回目の試行か(BeatLeader のサーバーが記録時に数える)。
"""
import os
import sys

import numpy as np
import pandas as pd

END = {1: "クリア", 2: "失敗", 3: "やり直し", 4: "途中でやめた", 5: "練習"}


def main(src, out):
    os.makedirs(out, exist_ok=True)
    a = pd.read_csv(src)
    a = a[a.endType != 5].copy()
    a["mods"] = a.modifiers.fillna("")
    a["date"] = pd.to_datetime(a.timepost.where(a.timepost > 0), unit="s", utc=True).dt.tz_convert("Asia/Tokyo")
    a = a.sort_values(["leaderboardId", "attemptsCount", "timepost"]).reset_index(drop=True)
    a["k"] = a.groupby("leaderboardId").cumcount() + 1  # 譜面ごとの順番(記録された試行の中で)
    a["clear"] = (a.endType == 1).astype(int)
    a["fc"] = ((a.endType == 1) & (a.fullCombo.astype(str) == "True")).astype(int)
    a["prevEnd"] = a.groupby("leaderboardId").endType.shift(1)
    a["prevTime"] = a.groupby("leaderboardId").timepost.shift(1)
    a["gapMin"] = (a.timepost - a.prevTime) / 60
    a["sameSitting"] = a.gapMin.between(0, 30)
    # 記録の範囲:失敗・やり直しが記録されるようになった時期
    non = a[a.endType != 1]
    print("失敗・やり直しの最初:", non.date.min(), " 件数", a.endType.map(END).value_counts().to_dict())
    start = non.date.min()
    b = a[(a.date >= start) | a.date.isna()].copy()
    # 記録期間に初めて遊んだ譜面だけ(1 回目が本当に 1 回目)
    firsts = b[b.attemptsCount == 1].leaderboardId.unique()
    b = b[b.leaderboardId.isin(firsts) & (b.date >= start)].copy()
    b["k"] = b.groupby("leaderboardId").cumcount() + 1
    print("対象: 記録期間に初めて遊んだ譜面", b.leaderboardId.nunique(), "試行", len(b))

    # 1) 何回目の試行か × 結果
    b["kb"] = b.k.clip(upper=6)
    t1 = b.groupby("kb").agg(n=("clear", "size"), clear=("clear", "mean"), fc=("fc", "mean"),
                             fail=("endType", lambda s: (s == 2).mean()), restart=("endType", lambda s: (s == 3).mean()),
                             quit=("endType", lambda s: (s == 4).mean())).reset_index()
    t1.to_csv(os.path.join(out, "attempt_k_outcome.csv"), index=False)
    print("\n何回目 × 結果(全試行)\n", t1.round(3).to_string())

    # 2) 対応のある比較:2 回以上遊んだ譜面で、1 回目と 2 回目
    two = b[b.k <= 2].pivot_table(index="leaderboardId", columns="k", values=["clear", "fc", "endType", "accuracy", "stars", "sameSitting"], aggfunc="first")
    two = two.dropna(subset=[("clear", 2)])
    n2 = len(two)
    c1, c2 = two[("clear", 1)], two[("clear", 2)]
    print(f"\n2 回以上遊んだ譜面 {n2}: 1 回目クリア {c1.mean():.3f} / 2 回目クリア {c2.mean():.3f}")
    print(" 1回目失敗→2回目クリア", int(((c1 == 0) & (c2 == 1)).sum()), " 1回目クリア→2回目失敗", int(((c1 == 1) & (c2 == 0)).sum()))
    # 1 回目の終わり方ごとに
    two["e1"] = two[("endType", 1)].map(END)
    t2 = two.groupby("e1").agg(n=(("clear", 2), "size"), clear2=(("clear", 2), "mean"), fc2=(("fc", 2), "mean"),
                               same=(("sameSitting", 2), "mean")).reset_index()
    t2.columns = ["1回目", "譜面", "2回目クリア", "2回目FC", "続けて(30分以内)"]
    t2.to_csv(os.path.join(out, "attempt_first_vs_second.csv"), index=False)
    print(t2.round(3).to_string())
    # 両方クリアした譜面の精度
    both = two[(two[("clear", 1)] == 1) & (two[("clear", 2)] == 1)]
    d = (both[("accuracy", 2)] - both[("accuracy", 1)]) * 100
    print(f"両方クリア {len(both)} 譜面: 2回目 − 1回目の精度 平均 {d.mean():+.2f}% 中央値 {d.median():+.2f}% 上がった割合 {(d > 0).mean():.2f}")

    # 3) やり直し・失敗の直後の試行(同じ座り)
    s = b[b.k >= 2].copy()
    s["prevE"] = s.prevEnd.map(END)
    t3 = s.groupby(["prevE", "sameSitting"]).agg(n=("clear", "size"), clear=("clear", "mean"), fc=("fc", "mean"),
                                                acc=("accuracy", lambda x: x[s.loc[x.index, "endType"] == 1].mean())).reset_index()
    t3.to_csv(os.path.join(out, "attempt_after_prev.csv"), index=False)
    print("\n直前の試行の終わり方 × 次の試行\n", t3.round(3).to_string())

    # 4) 同じ譜面のクリアの精度:何回目のクリアか(A084 習熟曲線)と ばらつき(A052)
    cl = a[(a.endType == 1) & (a.mods == "") & a.accuracy.gt(0)].copy()
    cl["ck"] = cl.groupby("leaderboardId").cumcount() + 1
    cl["nclear"] = cl.groupby("leaderboardId").clear.transform("size")
    multi = cl[cl.nclear >= 2].copy()
    multi["accC"] = (multi.accuracy - multi.groupby("leaderboardId").accuracy.transform("mean")) * 100
    t4 = multi.groupby(multi.ck.clip(upper=6)).agg(n=("accC", "size"), accVsMapMean=("accC", "mean"),
                                                  fcRate=("fc", "mean")).reset_index()
    t4.to_csv(os.path.join(out, "clear_k_accuracy.csv"), index=False)
    print("\n同じ譜面を 2 回以上クリア:何回目のクリアか × 精度(譜面平均との差 %)\n", t4.round(3).to_string())
    sd = multi.groupby("leaderboardId").agg(n=("accuracy", "size"), sd=("accuracy", lambda x: 100 * x.std()),
                                             stars=("stars", "first"), mean=("accuracy", "mean"))
    sd["starBin"] = pd.cut(sd.stars.fillna(0), [-0.1, 0.01, 3, 4, 5, 6, 20], labels=["★なし", "★0-3", "★3-4", "★4-5", "★5-6", "★6+"])
    t5 = sd.groupby("starBin", observed=True).agg(maps=("sd", "size"), clearsPerMap=("n", "mean"), sdMedian=("sd", "median"),
                                                  sdMean=("sd", "mean")).reset_index()
    t5.to_csv(os.path.join(out, "retry_spread.csv"), index=False)
    print("\n同じ譜面のクリアのばらつき(精度の標準偏差 %、A052)\n", t5.round(3).to_string())
    # 2 回目のクリアでの自己ベスト更新率(続けて遊んだか)
    multi["prevClearTime"] = multi.groupby("leaderboardId").timepost.shift(1)
    multi["gapC"] = (multi.timepost - multi.prevClearTime) / 3600
    multi["best_so_far"] = multi.groupby("leaderboardId").accuracy.cummax().shift(1)
    multi.loc[multi.ck == 1, "best_so_far"] = np.nan
    m2 = multi[multi.ck >= 2].copy()
    m2["pb"] = (m2.accuracy > m2.best_so_far).astype(int)
    m2["gapBin"] = pd.cut(m2.gapC, [-1, 0.5, 6, 48, 24 * 14, 1e9], labels=["30分以内", "30分〜6時間", "6〜48時間", "2日〜2週間", "2週間以上"])
    t6 = m2.groupby("gapBin", observed=True).agg(n=("pb", "size"), pbRate=("pb", "mean"),
                                                 accVsPrevBest=("accuracy", lambda x: 100 * (x - m2.loc[x.index, "best_so_far"]).mean())).reset_index()
    t6.to_csv(os.path.join(out, "retry_gap_pb.csv"), index=False)
    print("\n前のクリアからの間隔 × 自己ベスト更新\n", t6.round(3).to_string())

    # 5) 生存バイアス(A101):自己ベストだけで見ると、遊んだ全試行よりどれだけ高く見えるか
    clears = a[(a.endType == 1) & a.accuracy.gt(0)]
    pbacc = clears.groupby("leaderboardId").accuracy.max()
    allacc = clears.groupby("leaderboardId").accuracy.mean()
    multi_ids = clears.groupby("leaderboardId").size()
    ids = multi_ids[multi_ids >= 2].index
    print(f"\nA101: 2 回以上クリアした譜面 {len(ids)}: 自己ベスト − 全クリアの平均 = {100 * (pbacc[ids] - allacc[ids]).mean():.2f}%"
          f"(全譜面で平均すると {100 * (pbacc - allacc).mean():.2f}%)。クリアできなかった試行は {(a.endType.isin([2, 3, 4])).mean():.1%}")
    summary = {"maps_two_plus": n2, "clear1": c1.mean(), "clear2": c2.mean()}
    pd.Series(summary).to_csv(os.path.join(out, "attempt_summary.csv"))


if __name__ == "__main__":
    main(*sys.argv[1:3])
