"""notes.csv.gz にノーツ単位の派生列を足して pickle にする(分析の共通の土台)。

使い方: python build_features.py <notes.csv.gz または notes.pkl> <scores_index.csv> <出力 .pkl>

足す列:
  noteIdx        記録内の順番(notes.csv.gz の並び。notes_motion とつなぐキー)
  hand           0=左手 1=右手(ノーツの色)
  cross          手と反対側の 2 列に来たノーツ(交差)
  outer          外側の列(0・3)
  cx, cy         その記録・そのマスのブロック中心の推定位置(切断面と距離から最小二乗で逆算)
  off            切断面から見た中心のずれ(符号つき、m)。|off| は cutDistanceToCenter とほぼ一致する
  offX, offY     切った位置がブロック中心から右(+)/上(+)にどれだけずれたか
  offOut         外向きのずれ: 切った位置がブロック中心より「体の中心から遠い側」にあれば +
  offOwn         手の側へのずれ: 左手なら左、右手なら右にずれていれば +
  early          timeDeviation(+ = ノーツの時刻より前に切った = 早い)
  gap, colDiff, rowDiff, turn, prevEv  同じ手の直前のノーツとの関係
  nps2           前後 1 秒(計 2 秒)のノーツ数 / 2
  pos            曲の中の位置(0〜1)
  year, stars    記録の年・★
"""
import sys

import numpy as np
import pandas as pd

DIRV = {0: (0, 1), 1: (0, -1), 2: (-1, 0), 3: (1, 0), 4: (-1, 1), 5: (1, 1), 6: (-1, -1), 7: (1, -1)}


def fit_centers(g):
    """記録×マスごとにブロック中心 (cx, cy) を推定する。
    |n·(c − p)| = d を満たす c を、符号を交互に決め直す最小二乗で解く。"""
    ok = (g.eventType == "good") & g.scoringType.isin([0, 3, 4, 5, 6]) & g.cutNormalX.notna()
    s = g.loc[ok, ["scoreId", "lineIndex", "noteLineLayer", "cutPointX", "cutPointY",
                   "cutNormalX", "cutNormalY", "cutDistanceToCenter"]].copy()
    nn = np.hypot(s.cutNormalX, s.cutNormalY)
    s["nx"], s["ny"] = s.cutNormalX / nn, s.cutNormalY / nn
    s["d"] = s.cutDistanceToCenter * 1.0 / np.maximum(nn, 1e-6) * nn  # 2D 平面上の距離として扱う
    key = ["scoreId", "lineIndex", "noteLineLayer"]
    med = s.groupby(key)[["cutPointX", "cutPointY"]].transform("median")
    cx, cy = med.cutPointX.values.copy(), med.cutPointY.values.copy()
    gid = s.groupby(key).ngroup().values
    ng = gid.max() + 1
    nx, ny, px, py, d = (s[c].values for c in ["nx", "ny", "cutPointX", "cutPointY", "d"])
    Cx = np.bincount(gid, cx, ng) / np.bincount(gid, None, ng)
    Cy = np.bincount(gid, cy, ng) / np.bincount(gid, None, ng)
    for _ in range(25):
        sg = np.sign(nx * (Cx[gid] - px) + ny * (Cy[gid] - py))
        sg[sg == 0] = 1
        b = nx * px + ny * py + sg * d
        a11 = np.bincount(gid, nx * nx, ng); a12 = np.bincount(gid, nx * ny, ng); a22 = np.bincount(gid, ny * ny, ng)
        b1 = np.bincount(gid, nx * b, ng); b2 = np.bincount(gid, ny * b, ng)
        det = a11 * a22 - a12 * a12
        good = np.abs(det) > 1e-3
        Cx = np.where(good, (a22 * b1 - a12 * b2) / np.where(good, det, 1), Cx)
        Cy = np.where(good, (a11 * b2 - a12 * b1) / np.where(good, det, 1), Cy)
    cnt = np.bincount(gid, None, ng)
    res = np.abs(nx * (Cx[gid] - px) + ny * (Cy[gid] - py)) - d
    rmse = np.sqrt(np.bincount(gid, res * res, ng) / cnt)
    first = pd.DataFrame({"gid": gid}).drop_duplicates().index
    tab = s.iloc[first][key].copy()
    tab["gid"] = gid[first]
    tab = tab.sort_values("gid")
    tab["cx"], tab["cy"], tab["fitN"], tab["fitRmse"], tab["fitDet"] = Cx, Cy, cnt, rmse, np.where(good, 1, 0)
    return tab.drop(columns="gid")


def main(src, index_csv, out):
    df = pd.read_pickle(src) if src.endswith(".pkl") else pd.read_csv(src)
    df["noteIdx"] = df.groupby("scoreId").cumcount()
    idx = pd.read_csv(index_csv)
    idx["year"] = pd.to_datetime(idx.timeset, unit="s", utc=True).dt.tz_convert("Asia/Tokyo").dt.year
    df = df.merge(idx[["id", "year", "stars", "accuracy"]].rename(columns={"id": "scoreId", "accuracy": "recAcc"}),
                  on="scoreId", how="left")
    df["hand"] = df.colorType
    df["outer"] = df.lineIndex.isin([0, 3]).astype(np.int8)
    df["cross"] = (((df.hand == 0) & (df.lineIndex >= 2)) | ((df.hand == 1) & (df.lineIndex <= 1))).astype(np.int8)

    cen = fit_centers(df)
    # 当てはまりの悪いマス(ノーツが少ない・解けない)は、列の公称位置と記録の段の平均で置き換える
    nominal_x = {0: -0.9, 1: -0.3, 2: 0.3, 3: 0.9}
    lay = cen[cen.fitN >= 15].groupby(["scoreId", "noteLineLayer"]).cy.median().rename("cyLayer").reset_index()
    cen = cen.merge(lay, on=["scoreId", "noteLineLayer"], how="left")
    bad = (cen.fitN < 15) | (cen.fitDet == 0) | (cen.fitRmse > 0.05)
    cen.loc[bad, "cx"] = cen.loc[bad, "lineIndex"].map(nominal_x)
    cen.loc[bad, "cy"] = cen.loc[bad, "cyLayer"]
    cen["fitUsed"] = (~bad).astype(np.int8)
    df = df.merge(cen[["scoreId", "lineIndex", "noteLineLayer", "cx", "cy", "fitN", "fitRmse", "fitUsed"]],
                  on=["scoreId", "lineIndex", "noteLineLayer"], how="left")
    nn = np.hypot(df.cutNormalX, df.cutNormalY)
    nx, ny = df.cutNormalX / nn, df.cutNormalY / nn
    df["off"] = nx * (df.cutPointX - df.cx) + ny * (df.cutPointY - df.cy)
    df["offX"], df["offY"] = df.off * nx, df.off * ny
    side = np.where(df.lineIndex <= 1, -1.0, 1.0)
    df["offOut"] = df.offX * side
    df["offOwn"] = df.offX * np.where(df.hand == 0, -1.0, 1.0)
    df["early"] = df.timeDeviation

    df = df.sort_values(["scoreId", "noteIdx"]).reset_index(drop=True)
    # 同じ手の直前のノーツ(採点しないもの・チェーンの子・爆弾を除く、同時刻のものは直前に数えない)
    base = df.scoringType.isin([0, 3, 4, 5, 6]) & (df.eventType != "bomb")
    sub = df.loc[base, ["scoreId", "hand", "spawnTime", "lineIndex", "noteLineLayer", "cutDirection", "eventType"]].copy()
    sub = sub.sort_values(["scoreId", "hand", "spawnTime"], kind="stable")
    grp = sub.groupby(["scoreId", "hand"])
    # 同時刻の塊の先頭を基準に、直前の「違う時刻」のノーツを取る
    sub["tkey"] = sub.spawnTime.round(3)
    first = ~sub.duplicated(["scoreId", "hand", "tkey"])
    blk = sub[first].copy()
    g2 = blk.groupby(["scoreId", "hand"])
    for c in ["spawnTime", "lineIndex", "noteLineLayer", "cutDirection", "eventType"]:
        blk["p_" + c] = g2[c].shift(1)
    blk = blk[["scoreId", "hand", "tkey"] + ["p_" + c for c in ["spawnTime", "lineIndex", "noteLineLayer", "cutDirection", "eventType"]]]
    sub = sub.reset_index().merge(blk, on=["scoreId", "hand", "tkey"], how="left").set_index("index")
    sub["stackN"] = sub.groupby(["scoreId", "hand", "tkey"]).spawnTime.transform("size")
    df.loc[sub.index, "gap"] = sub.spawnTime - sub.p_spawnTime
    df.loc[sub.index, "colDiff"] = (sub.lineIndex - sub.p_lineIndex).abs()
    df.loc[sub.index, "rowDiff"] = (sub.noteLineLayer - sub.p_noteLineLayer).abs()
    df.loc[sub.index, "prevDir"] = sub.p_cutDirection
    df.loc[sub.index, "prevEv"] = sub.p_eventType
    df.loc[sub.index, "stackN"] = sub.stackN
    v = np.array([DIRV.get(i, (np.nan, np.nan)) for i in range(9)], dtype=float)
    cd = df.cutDirection.fillna(8).astype(int).clip(0, 8).values
    pd_ = df.prevDir.fillna(8).astype(int).clip(0, 8).values
    a, b = v[cd], v[pd_]
    cos = (a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1))
    df["turn"] = np.round(np.degrees(np.arccos(np.clip(cos, -1, 1))) / 45) * 45

    # 局所密度と曲中位置
    t = df.spawnTime.values
    sid = df.scoreId.values
    nps2 = np.zeros(len(df))
    for s_, ix in df.groupby("scoreId").indices.items():
        tt = t[ix]
        mask = base.values[ix]
        ts = np.sort(tt[mask])
        lo = np.searchsorted(ts, tt - 1.0)
        hi = np.searchsorted(ts, tt + 1.0)
        nps2[ix] = (hi - lo) / 2.0
    df["nps2"] = nps2
    mn = df.groupby("scoreId").spawnTime.transform("min")
    mx = df.groupby("scoreId").spawnTime.transform("max")
    df["pos"] = (df.spawnTime - mn) / (mx - mn).replace(0, np.nan)
    df["acc0"] = np.where(df.eventType == "good", (df.scoreAcc == 0).astype(float), np.nan)
    df.to_pickle(out)
    used = cen.fitUsed.mean()
    print(f"rows={len(df)} center-fit used for {used:.1%} of cells; offset check:",
          (df.off.abs() - df.cutDistanceToCenter).abs().describe().round(4).to_dict())


if __name__ == "__main__":
    main(*sys.argv[1:4])
