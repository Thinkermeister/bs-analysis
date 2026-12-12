"""体の動き(A145/A146)・並び(A142/A143/A144/A130)・要因の同時分析。

使い方: python analyze_motion_sequence.py <feat.pkl> <notes_motion.csv.gz> <frames_summary.csv> <出力フォルダ>
"""
import os
import sys

import numpy as np
import pandas as pd

HAND = {0: "左手", 1: "右手"}
COL = {0: "左端", 1: "内左", 2: "内右", 3: "右端"}
DIR = {0: "上", 1: "下", 2: "左", 3: "右", 4: "左上", 5: "右上", 6: "左下", 7: "右下", 8: "ドット"}


def within_lpm(df, y, Xcols, gcol="scoreId"):
    """記録ごとの固定効果つき線形確率モデル(記録内で平均を引いてから最小二乗)。"""
    d = df[[gcol, y] + Xcols].dropna()
    Y = d[y].astype(np.float64).values
    X = d[Xcols].astype(np.float64).values
    gid = d[gcol].astype("category").cat.codes.values
    ng = gid.max() + 1
    cnt = np.bincount(gid, None, ng)
    Y = Y - (np.bincount(gid, Y, ng) / cnt)[gid]
    for j in range(X.shape[1]):
        X[:, j] -= (np.bincount(gid, X[:, j], ng) / cnt)[gid]
    beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
    res = Y - X @ beta
    # 記録でクラスタした頑健標準誤差
    XtX_inv = np.linalg.pinv(X.T @ X)
    S = np.zeros((X.shape[1], X.shape[1]))
    order = np.argsort(gid, kind="stable")
    bounds = np.searchsorted(gid[order], np.arange(ng + 1))
    Xr = X[order] * res[order, None]
    cs = np.add.reduceat(Xr, bounds[:-1], axis=0)
    S = cs.T @ cs
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.diag(V))
    return pd.DataFrame({"term": Xcols, "coef": beta, "se": se}), float(df[y].mean()), len(d)


def main(feat, motion, fsum, out):
    os.makedirs(out, exist_ok=True)
    df = pd.read_pickle(feat)
    df = df[df.hand.isin([0, 1]) & df.lineIndex.between(0, 3) & df.cutDirection.between(0, 8)]
    base = df[df.scoringType.isin([0, 3, 4, 5, 6]) & (df.eventType != "bomb")].copy()
    base["miss"] = (base.eventType == "miss").astype(float)
    base["bad"] = (base.eventType == "bad").astype(float)

    # ---------- A143 遷移行列(同じ手の直前の向き → 今の向き)
    gd = base[(base.eventType == "good") & base.prevDir.notna()]
    tm = base[base.prevDir.notna()].groupby(["hand", "prevDir", "cutDirection"]).agg(
        n=("miss", "size"), miss=("miss", "mean"), bad=("bad", "mean"), acc0=("acc0", "mean"),
        score=("scoreTotal", lambda s: s[base.loc[s.index, "eventType"] == "good"].mean())).reset_index()
    tm = tm[tm.n >= 1000]
    tm["hand"] = tm.hand.map(HAND); tm["prevDir"] = tm.prevDir.astype(int).map(DIR); tm["cutDirection"] = tm.cutDirection.map(DIR)
    tm.sort_values(["hand", "n"], ascending=[True, False]).to_csv(os.path.join(out, "transition_matrix.csv"), index=False)
    print("遷移(多い順、手ごと上位12)\n", tm.sort_values("n", ascending=False).groupby("hand").head(12).round(3).to_string())
    print("遷移(acc0 が高い順、1万以上)\n", tm[tm.n >= 10000].sort_values("acc0", ascending=False).head(12).round(3).to_string())

    # ---------- A144 局所密度
    base["npsBin"] = pd.cut(base.nps2, [0, 2, 3, 4, 5, 6, 8, 10, 100], right=False)
    rec_miss = base.groupby("scoreId").miss.transform("mean")
    rec_bad = base.groupby("scoreId").bad.transform("mean")
    gmask = base.eventType == "good"
    rec_acc0 = base[gmask].groupby("scoreId").acc0.transform("mean")
    base.loc[gmask, "e_acc0"] = rec_acc0
    t_nps = base.groupby("npsBin", observed=True).agg(n=("miss", "size"), missRate=("miss", "mean"),
                                                     missOE=("miss", "sum"), badOE=("bad", "sum"),
                                                     acc0=("acc0", "mean")).reset_index()
    eM = base.assign(e=rec_miss).groupby("npsBin", observed=True).e.sum().values
    eB = base.assign(e=rec_bad).groupby("npsBin", observed=True).e.sum().values
    eA = base.groupby("npsBin", observed=True).e_acc0.sum().values
    oA = base.groupby("npsBin", observed=True).acc0.sum().values
    t_nps["missOE"] = t_nps.missOE / eM; t_nps["badOE"] = t_nps.badOE / eB; t_nps["acc0OE"] = oA / eA
    t_nps.to_csv(os.path.join(out, "local_nps.csv"), index=False)
    print("\n局所密度(前後1秒のノーツ/秒)\n", t_nps.round(3).to_string())

    # ---------- A130 反復パターン: 同じ手の 3 連(向き・列)
    s = base.sort_values(["scoreId", "hand", "spawnTime"]).copy()
    s["tok"] = s.cutDirection.astype(str) + "@" + s.lineIndex.astype(str)
    g = s.groupby(["scoreId", "hand"]).tok
    s["pat"] = g.shift(2) + ">" + g.shift(1) + ">" + s.tok
    s["e_miss"] = s.groupby("scoreId").miss.transform("mean")
    pt = s[s.pat.notna()].groupby(["hand", "pat"]).agg(n=("miss", "size"), miss=("miss", "sum"), e_miss=("e_miss", "sum"),
                                                      acc0=("acc0", "mean"), score=("scoreTotal", "mean")).reset_index()
    pt["missOE"] = pt.miss / pt.e_miss
    tot = pt.groupby("hand").n.transform("sum")
    pt["share"] = pt.n / tot
    def nice(p):
        out_ = []
        for t in p.split(">"):
            d, c = t.split("@")
            out_.append(f"{DIR[int(float(d))]}({COL[int(float(c))]})")
        return "→".join(out_)
    pt = pt[pt.n >= 3000].copy()
    pt["pattern"] = pt.pat.map(nice)
    pt["hand"] = pt.hand.map(HAND)
    pt = pt.sort_values("n", ascending=False)
    pt[["hand", "pattern", "n", "share", "missOE", "acc0", "score"]].to_csv(os.path.join(out, "patterns_3notes.csv"), index=False)
    print("\n3連パターン(多い順)\n", pt[["hand", "pattern", "n", "share", "missOE", "acc0"]].head(20).round(3).to_string())
    print("\n3連パターン(acc0 が高い順、5千以上)\n", pt[pt.n >= 5000].sort_values("acc0", ascending=False)[["hand", "pattern", "n", "missOE", "acc0"]].head(15).round(3).to_string())
    top = pt.groupby("hand").apply(lambda x: x.share.head(10).sum())
    print("上位10パターンの占める割合", top.to_dict())

    # ---------- 要因の同時分析(記録の固定効果つき)
    b = base.copy()
    X = []
    for h in (0, 1):
        for c in range(4):
            if (h, c) == (0, 1) or (h, c) == (1, 2):
                continue  # 基準: 左手・内左 / 右手・内右
            n = f"h{h}_c{c}"; b[n] = ((b.hand == h) & (b.lineIndex == c)).astype(np.int8); X.append(n)
    b["right"] = (b.hand == 1).astype(np.int8); X.append("right")
    for h in (0, 1):
        for d in range(9):
            if d == 1:
                continue  # 基準: 下
            n = f"h{h}_d{d}"; b[n] = ((b.hand == h) & (b.cutDirection == d)).astype(np.int8); X.append(n)
    for L in (0, 2):
        n = f"layer{L}"; b[n] = (b.noteLineLayer == L).astype(np.int8); X.append(n)
    gapb = pd.cut(b.gap, [0, 0.12, 0.2, 0.3, 0.5, 1, 1e9], right=False, labels=["g<0.12", "g0.12-0.2", "g0.2-0.3", "g0.3-0.5", "g0.5-1", "g1+"])
    for lab in ["g<0.12", "g0.12-0.2", "g0.2-0.3", "g0.5-1", "g1+"]:
        b[lab] = (gapb == lab).astype(np.int8); X.append(lab)
    for k in (2, 3):
        n = f"colDiff{k}"; b[n] = (b.colDiff == k).astype(np.int8); X.append(n)
    for k in (0, 45, 90):
        n = f"turn{k}"; b[n] = (b.turn == k).astype(np.int8); X.append(n)
    b["prevMiss"] = b.prevEv.isin(["miss"]).astype(np.int8); X.append("prevMiss")
    b["prevBad"] = b.prevEv.isin(["bad"]).astype(np.int8); X.append("prevBad")
    b["stack"] = (b.stackN > 1).astype(np.int8); X.append("stack")
    b["nps"] = b.nps2.clip(0, 12); X.append("nps")
    b["end20"] = (b.pos >= 0.8).astype(np.int8); X.append("end20")
    b["start10"] = (b.pos < 0.1).astype(np.int8); X.append("start10")
    res = []
    for y, sub in [("acc0", b[b.eventType == "good"]), ("miss", b), ("bad", b)]:
        r, ybar, n = within_lpm(sub, y, X)
        r["outcome"] = y; r["mean"] = ybar; r["n"] = n
        r["relative"] = r.coef / ybar
        res.append(r)
        print(f"\n同時分析 {y}(平均 {ybar:.4f}, n={n})\n", r.sort_values("coef", ascending=False).head(14).round(4).to_string())
    pd.concat(res).to_csv(os.path.join(out, "multivariate_within_record.csv"), index=False)

    # ---------- A145 体の動き(ノーツ単位)
    m = pd.read_csv(motion)
    mm = df[["scoreId", "noteIdx", "hand", "lineIndex", "noteLineLayer", "cutDirection", "eventType", "acc0",
             "scoreAcc", "scorePre", "scorePost", "off", "offX", "offOut", "fitUsed", "cutDistanceToCenter", "year", "cross", "outer"]].merge(
        m.drop(columns=["hand"]), on=["scoreId", "noteIdx"], how="inner")
    mm = mm[mm.eventType == "good"]
    print("\nmotion rows", len(mm))
    ok = mm.bladeAlong.between(0, 1.6)
    print("bladeAlong 分布", mm.loc[ok, "bladeAlong"].describe().round(3).to_dict())
    mm["bladeBin"] = pd.cut(mm.bladeAlong, [0, 0.6, 0.8, 0.9, 1.0, 1.1, 1.3, 1.6])
    # 記録内の中心化
    mm["bladeC"] = mm.bladeAlong - mm.groupby("scoreId").bladeAlong.transform("median")
    mm["bladeCBin"] = pd.cut(mm.bladeC, [-1, -0.2, -0.1, -0.05, 0.05, 0.1, 0.2, 1])
    t_bl = mm[ok & (mm.fitUsed == 1)].groupby(["outer", "bladeCBin"], observed=True).agg(
        n=("acc0", "size"), acc0=("acc0", "mean"), acc=("scoreAcc", "mean"),
        sd_cm=("off", lambda x: 100 * x.std())).reset_index()
    t_bl.to_csv(os.path.join(out, "blade_position.csv"), index=False)
    print("\n刃のどこで切ったか(記録の中央値からの差、m)× 外側\n", t_bl.round(3).to_string())
    t_bl2 = mm[ok].groupby(["hand", "lineIndex"]).bladeAlong.median().unstack()
    print("刃の位置の中央値 手×列\n", t_bl2.round(3).to_string())
    # 腕の伸び: 手の横位置(頭基準)
    mm["latReach"] = (mm.handX - mm.headX) * np.where(mm.hand == 0, -1, 1)  # + = その手の側へ伸びている
    mm["reachC"] = mm.latReach - mm.groupby(["scoreId", "hand", "lineIndex"]).latReach.transform("mean")
    mm["reachBin"] = pd.cut(mm.reachC, [-1, -0.1, -0.05, 0, 0.05, 0.1, 1])
    t_r = mm[mm.outer == 1].groupby(["hand", "reachBin"], observed=True).agg(
        n=("acc0", "size"), acc0=("acc0", "mean"), offOut_cm=("offOut", lambda x: 100 * x.mean())).reset_index()
    t_r["hand"] = t_r.hand.map(HAND)
    t_r.to_csv(os.path.join(out, "reach_outer.csv"), index=False)
    print("\n外側レーン: 同じマスの中で手がいつもより外に出ていたか(m)\n", t_r.round(3).to_string())
    # 振りの大きさ
    mm["pathBin"] = pd.cut(mm.swingPath, [0, 0.6, 0.9, 1.1, 1.3, 1.6, 2.5, 10])
    t_p = mm.groupby(["hand", "pathBin"], observed=True).agg(n=("acc0", "size"), pre=("scorePre", "mean"),
                                                            post=("scorePost", "mean"), acc0=("acc0", "mean")).reset_index()
    t_p["hand"] = t_p.hand.map(HAND)
    t_p.to_csv(os.path.join(out, "swing_path.csv"), index=False)
    print("\n直前のノーツからの手の移動距離(m)\n", t_p.round(3).to_string())
    t_hy = mm.groupby(["year", "hand"]).agg(swingPath=("swingPath", "median"), peak=("peakSpeed04", "median"),
                                           blade=("bladeAlong", "median")).reset_index()
    print(t_hy.round(3).to_string())
    t_hy.to_csv(os.path.join(out, "motion_by_year.csv"), index=False)

    # ---------- A146 記録ごとの動き
    fs = pd.read_csv(fsum)
    idx = df.drop_duplicates("scoreId")[["scoreId", "year", "stars", "recAcc"]]
    fs = fs.merge(idx, on="scoreId", how="left")
    cols = ["headXsd", "headZsd", "headPathPerSec", "leftSpeedMean", "rightSpeedMean", "leftPathPerSec",
            "rightPathPerSec", "leftXrange", "rightXrange", "leftYmean", "rightYmean", "leftReachMean", "rightReachMean"]
    ty = fs.groupby("year")[cols].median()
    ty.to_csv(os.path.join(out, "frames_by_year.csv"))
    print("\n記録ごとの体の動き(年の中央値)\n", ty.round(3).T.to_string())
    # ★の割の精度(★つきの記録)との関係: 同じ★帯の中で
    r = fs[fs.stars > 0].copy()
    r["sb"] = r.stars.round()
    r["accRes"] = r.recAcc - r.groupby(["sb", "year"]).recAcc.transform("mean")
    corr = {c: r[[c, "accRes"]].corr().iloc[0, 1] for c in cols}
    print("★・年を揃えた精度と体の動きの相関", {k: round(v, 3) for k, v in corr.items()})
    pd.Series(corr).to_csv(os.path.join(out, "frames_corr_accres.csv"))


if __name__ == "__main__":
    main(*sys.argv[1:5])
