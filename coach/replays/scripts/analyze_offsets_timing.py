"""符号つきの外し方(A170/A012/A019)・早い/遅い(A141)・交差(A021)・左右差(A173)。

使い方: python analyze_offsets_timing.py <feat.pkl> <出力フォルダ>
"""
import os
import sys

import numpy as np
import pandas as pd

HAND = {0: "左手", 1: "右手"}
COL = {0: "左端", 1: "内左", 2: "内右", 3: "右端"}
ROW = {0: "下段", 1: "中段", 2: "上段"}
DIR = {0: "上", 1: "下", 2: "左", 3: "右", 4: "左上", 5: "右上", 6: "左下", 7: "右下", 8: "ドット"}


def main(src, out):
    df = pd.read_pickle(src)
    os.makedirs(out, exist_ok=True)
    g = df[(df.eventType == "good") & df.scoringType.isin([0, 3, 4, 5, 6]) & (df.fitUsed == 1)
           & ((df.off.abs() - df.cutDistanceToCenter).abs() < 0.02) & df.hand.isin([0, 1])].copy()
    g["vert"] = g.cutDirection.isin([0, 1])
    g["horiz"] = g.cutDirection.isin([2, 3])
    print("signed-offset notes:", len(g), "of good", int((df.eventType == "good").sum()))

    # 1) 縦切り(上・下)の左右のずれ:手×列
    v = g[g.vert]
    t1 = v.groupby(["hand", "lineIndex"]).agg(
        n=("offX", "size"), meanOffX_cm=("offX", lambda x: 100 * x.mean()),
        meanOffOut_cm=("offOut", lambda x: 100 * x.mean()), sdOffX_cm=("offX", lambda x: 100 * x.std()),
        meanAbs_cm=("cutDistanceToCenter", lambda x: 100 * x.mean()), acc0=("acc0", "mean"))
    t1 = t1.reset_index()
    t1["hand"] = t1.hand.map(HAND); t1["lineIndex"] = t1.lineIndex.map(COL)
    t1.to_csv(os.path.join(out, "offset_vertical_hand_col.csv"), index=False)
    print("\n縦切り(上・下)の左右のずれ(+ = 右 / offOut + = 外側)\n", t1.round(3).to_string())

    # 同じ記録の中での比較(記録ごとの平均を引く)は、手×列×向き×段で
    t1b = v.groupby(["hand", "lineIndex", "noteLineLayer", "cutDirection"]).agg(
        n=("offX", "size"), meanOffX_cm=("offX", lambda x: 100 * x.mean()),
        sdOffX_cm=("offX", lambda x: 100 * x.std()), acc0=("acc0", "mean")).reset_index()
    t1b = t1b[t1b.n >= 2000]
    t1b["hand"] = t1b.hand.map(HAND); t1b["lineIndex"] = t1b.lineIndex.map(COL)
    t1b["noteLineLayer"] = t1b.noteLineLayer.map(ROW); t1b["cutDirection"] = t1b.cutDirection.map(DIR)
    t1b.to_csv(os.path.join(out, "offset_vertical_cell_dir.csv"), index=False)

    # 2) 横切り(左・右)の上下のずれ:手×段
    h = g[g.horiz]
    t2 = h.groupby(["hand", "noteLineLayer", "cutDirection"]).agg(
        n=("offY", "size"), meanOffY_cm=("offY", lambda x: 100 * x.mean()),
        sdOffY_cm=("offY", lambda x: 100 * x.std()), acc0=("acc0", "mean")).reset_index()
    t2["hand"] = t2.hand.map(HAND); t2["noteLineLayer"] = t2.noteLineLayer.map(ROW); t2["cutDirection"] = t2.cutDirection.map(DIR)
    t2.to_csv(os.path.join(out, "offset_horizontal_hand_row.csv"), index=False)
    print("\n横切り(左・右)の上下のずれ(+ = 上)\n", t2.round(3).to_string())

    # 3) 偏り(平均)とばらつき(標準偏差)の分解: 外側 vs 内側、手ごと(縦切り)
    def decomp(x):
        m = x.offX.mean(); s = x.offX.std()
        return pd.Series({"n": len(x), "bias_cm": 100 * m, "sd_cm": 100 * s,
                          "biasShareOfMSE": m * m / (m * m + s * s), "acc0": x.acc0.mean()})
    t3 = v.groupby(["hand", "outer"]).apply(decomp).reset_index()
    t3["hand"] = t3.hand.map(HAND)
    # 記録内(記録ごとの偏りを除いた)ばらつき
    v2 = v.copy()
    v2["offXc"] = v2.offX - v2.groupby(["scoreId", "hand", "lineIndex"]).offX.transform("mean")
    t3["withinRecordSd_cm"] = v2.groupby(["hand", "outer"]).offXc.std().values * 100
    t3["recordBiasSd_cm"] = v2.groupby(["scoreId", "hand", "outer"]).offX.mean().groupby(["hand", "outer"]).std().values * 100
    t3.to_csv(os.path.join(out, "offset_bias_vs_spread.csv"), index=False)
    print("\n偏り vs ばらつき(縦切り)\n", t3.round(4).to_string())

    # 年ごと(縦切り・外側)
    t3y = v.groupby(["year", "hand", "outer"]).agg(n=("offX", "size"), offOut_cm=("offOut", lambda x: 100 * x.mean()),
                                                   sd_cm=("offX", lambda x: 100 * x.std()), acc0=("acc0", "mean")).reset_index()
    t3y["hand"] = t3y.hand.map(HAND)
    t3y.to_csv(os.path.join(out, "offset_by_year.csv"), index=False)
    print("\n年ごと\n", t3y.round(3).to_string())

    # 4) 早い/遅い(A141): + = 早い(ノーツの時刻より前に切った)
    gg = df[(df.eventType == "good") & df.scoringType.isin([0, 3, 4, 5, 6]) & df.hand.isin([0, 1])].copy()
    gg["early_ms"] = gg.early * 1000
    gg["earlyC_ms"] = gg.early_ms - gg.groupby("scoreId").early_ms.transform("mean")
    t4 = gg.groupby(["hand", "lineIndex"]).agg(n=("early_ms", "size"), early_ms=("early_ms", "mean"),
                                               earlyWithinRec_ms=("earlyC_ms", "mean"), sd_ms=("early_ms", "std"),
                                               acc0=("acc0", "mean")).reset_index()
    t4["hand"] = t4.hand.map(HAND); t4["lineIndex"] = t4.lineIndex.map(COL)
    t4.to_csv(os.path.join(out, "timing_hand_col.csv"), index=False)
    print("\nタイミング(+ = 早い)手×列\n", t4.round(2).to_string())
    t4d = gg.groupby(["hand", "cutDirection"]).agg(n=("early_ms", "size"), early_ms=("early_ms", "mean"),
                                                   earlyWithinRec_ms=("earlyC_ms", "mean"), acc0=("acc0", "mean")).reset_index()
    t4d["hand"] = t4d.hand.map(HAND); t4d["cutDirection"] = t4d.cutDirection.map(DIR)
    t4d.to_csv(os.path.join(out, "timing_hand_dir.csv"), index=False)
    print("\nタイミング 手×向き\n", t4d.round(2).to_string())
    # タイミングの外れと精度点0: 記録内で早い/遅いに外れたノーツほど acc0 が多いか
    gg["tbin"] = pd.cut(gg.earlyC_ms, [-1e9, -40, -20, -10, 0, 10, 20, 40, 1e9],
                        labels=["遅40+", "遅20-40", "遅10-20", "遅0-10", "早0-10", "早10-20", "早20-40", "早40+"])
    t4b = gg.groupby("tbin", observed=True).agg(n=("acc0", "size"), acc0=("acc0", "mean"),
                                               meanAcc=("scoreAcc", "mean"), pre=("scorePre", "mean"),
                                               post=("scorePost", "mean")).reset_index()
    t4b.to_csv(os.path.join(out, "timing_bins_vs_acc.csv"), index=False)
    print("\n記録内のタイミングのずれと精度\n", t4b.round(3).to_string())
    t4y = gg.groupby(["year", "hand"]).early_ms.agg(["size", "mean", "std"]).reset_index()
    t4y.to_csv(os.path.join(out, "timing_by_year.csv"), index=False)
    print(t4y.round(2).to_string())

    # 5) 交差(A021): 交差ノーツの外し方・タイミング・速さ
    t5 = g.groupby(["hand", "cross", "outer"]).agg(
        n=("offX", "size"), absOff_cm=("cutDistanceToCenter", lambda x: 100 * x.mean()),
        offOwn_cm=("offOwn", lambda x: 100 * x.mean()), sd_cm=("offX", lambda x: 100 * x.std()),
        early_ms=("early", lambda x: 1000 * x.mean()), speed=("saberSpeed", "mean"),
        pre=("scorePre", "mean"), post=("scorePost", "mean"), acc=("scoreAcc", "mean")).reset_index()
    t5["hand"] = t5.hand.map(HAND)
    t5.to_csv(os.path.join(out, "crossover.csv"), index=False)
    print("\n交差(offOwn + = 手の側へずれ)\n", t5.round(3).to_string())

    # 6) 左右差(A173): 同じマス・同じ向きで左右を比べる(鏡像のマス同士)
    gg2 = g.copy()
    gg2["mirrorCol"] = np.where(gg2.hand == 0, gg2.lineIndex, 3 - gg2.lineIndex)  # 0 = その手の外側
    mir = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4, 6: 7, 7: 6, 8: 8}
    gg2["mirrorDir"] = np.where(gg2.hand == 0, gg2.cutDirection, gg2.cutDirection.map(mir))
    t6 = gg2.groupby(["mirrorCol", "mirrorDir", "hand"]).agg(n=("scoreAcc", "size"), acc=("scoreAcc", "mean"),
                                                            acc0=("acc0", "mean"), sd_cm=("off", lambda x: 100 * x.std()),
                                                            early_ms=("early", lambda x: 1000 * x.mean())).unstack("hand")
    t6 = t6[(t6[("n", 0)] >= 3000) & (t6[("n", 1)] >= 3000)]
    t6.columns = [f"{a}_{'L' if b == 0 else 'R'}" for a, b in t6.columns]
    t6 = t6.reset_index()
    t6["mirrorCol"] = t6.mirrorCol.map({0: "その手の外端", 1: "その手の内側", 2: "反対の内側(交差)", 3: "反対の外端(交差)"})
    t6["mirrorDir"] = t6.mirrorDir.map({0: "上", 1: "下", 2: "外へ横", 3: "内へ横", 4: "外上", 5: "内上", 6: "外下", 7: "内下", 8: "ドット"})
    t6["accDiff_RminusL"] = t6.acc_R - t6.acc_L
    t6.to_csv(os.path.join(out, "left_right_mirror.csv"), index=False)
    print("\n左右(鏡像のマス・向きで比較。左手基準の名前)\n", t6.round(3).to_string())


if __name__ == "__main__":
    main(*sys.argv[1:3])
