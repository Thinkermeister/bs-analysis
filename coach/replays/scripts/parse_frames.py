"""BSOR の frames(頭・左手・右手の位置と向き)を読み、記録ごと・ノーツごとの体の動きの表を作る。

使い方: python parse_frames.py <raw フォルダ> <出力フォルダ> [並列数]
出力:
  frames_summary.csv   記録 1 行(頭の位置・動き、左右の手の速さ・動く範囲など)
  notes_motion.csv.gz  ノーツ 1 行(notes.csv.gz と scoreId・記録内の順番 noteIdx でつながる)
    cut 時の手(コントローラー)と頭の位置、セイバーの向き、刃のどこで切ったか(bladeDist)、
    直前の同じ手のノーツからの手の移動距離(swingPath)、直前 0.4 秒の手の最高速度。
frames の形式(BS-Open-Replay): time f32, fps i32, head/left/right 各 (pos3 + rot4) f32 = 92 バイト。
"""
import csv
import gzip
import os
import struct
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from parse_bsor import R, read_info, MAGIC  # noqa: E402

FRAME_DT = np.dtype([("t", "<f4"), ("fps", "<i4"), ("v", "<f4", (21,))])


def fwd(q):
    x, y, z, w = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    return np.stack([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)], 1)


def read(path):
    r = R(open(path, "rb").read())
    if r.i32() != MAGIC:
        raise ValueError("bad magic")
    r.u8()
    info, frames, notes = None, None, []
    while r.p < len(r.b):
        sec = r.u8()
        if sec == 0:
            info = read_info(r)
        elif sec == 1:
            n = r.i32()
            frames = np.frombuffer(r.take(n * 92), dtype=FRAME_DT).copy()
        elif sec == 2:
            for _ in range(r.i32()):
                nid, t, spawn, ev = r.i32(), r.f32(), r.f32(), r.i32()
                cp = None
                if ev in (0, 1):
                    # 4 bool + saberSpeed + dir3 + saberType(i) + tdev + cdev + point3 + normal3 + dist + angle + before + after
                    vals = struct.unpack("<????" + "f" * 4 + "i" + "f" * 12, r.take(72))
                    cp = (vals[11], vals[12], vals[13])
                    stype = vals[8]
                else:
                    stype = -1
                notes.append((nid, t, ev, stype, cp))
        elif sec == 3:
            r.take(r.i32() * 16)
        elif sec == 4:
            r.take(r.i32() * 8)
        elif sec == 5:
            n = r.i32()
            r.take(n * 12)
        elif sec == 6:
            r.take(56)
        elif sec == 7:
            for _ in range(r.i32()):
                r.string()
                r.take(r.i32())
        else:
            break
    return info, frames, notes


def work(args):
    path, sid = args
    try:
        info, fr, notes = read(path)
    except Exception as e:  # noqa: BLE001
        return sid, None, None, f"{type(e).__name__}: {e}"
    if fr is None or len(fr) < 10:
        return sid, None, None, "no frames"
    t = fr["t"].astype(np.float64)
    order = np.argsort(t, kind="stable")
    t, v = t[order], fr["v"][order].astype(np.float64)
    keep = np.concatenate([[True], np.diff(t) > 1e-6])
    t, v = t[keep], v[keep]
    head, lp, rp = v[:, 0:3], v[:, 7:10], v[:, 14:17]
    lq, rq = v[:, 10:14], v[:, 17:21]
    dt = np.diff(t)
    lsp = np.linalg.norm(np.diff(lp, axis=0), axis=1) / dt
    rsp = np.linalg.norm(np.diff(rp, axis=0), axis=1) / dt
    hsp = np.linalg.norm(np.diff(head, axis=0), axis=1) / dt
    ok = (dt > 0.003) & (dt < 0.1)
    # 演奏中(最初と最後のノーツの間)だけで集計
    nt = [n[1] for n in notes]
    t0, t1 = (min(nt), max(nt)) if nt else (t[0], t[-1])
    play = (t[1:] >= t0) & (t[1:] <= t1) & ok
    pm = (t >= t0) & (t <= t1)
    def q(a, p):
        return float(np.percentile(a, p)) if len(a) else float("nan")
    summ = {
        "scoreId": sid, "frames": len(t), "fpsMedian": float(np.median(1 / dt[ok])) if ok.any() else float("nan"),
        "playSeconds": float(t1 - t0),
        "headX": float(head[pm, 0].mean()), "headY": float(head[pm, 1].mean()), "headZ": float(head[pm, 2].mean()),
        "headXsd": float(head[pm, 0].std()), "headYsd": float(head[pm, 1].std()), "headZsd": float(head[pm, 2].std()),
        "headPathPerSec": float((hsp[play] * dt[play]).sum() / max(t1 - t0, 1e-6)),
        "leftSpeedMean": float(lsp[play].mean()) if play.any() else float("nan"),
        "rightSpeedMean": float(rsp[play].mean()) if play.any() else float("nan"),
        "leftSpeedP95": q(lsp[play], 95), "rightSpeedP95": q(rsp[play], 95),
        "leftPathPerSec": float((lsp[play] * dt[play]).sum() / max(t1 - t0, 1e-6)),
        "rightPathPerSec": float((rsp[play] * dt[play]).sum() / max(t1 - t0, 1e-6)),
        "leftXrange": q(lp[pm, 0] - head[pm, 0], 95) - q(lp[pm, 0] - head[pm, 0], 5),
        "rightXrange": q(rp[pm, 0] - head[pm, 0], 95) - q(rp[pm, 0] - head[pm, 0], 5),
        "leftYrange": q(lp[pm, 1], 95) - q(lp[pm, 1], 5),
        "rightYrange": q(rp[pm, 1], 95) - q(rp[pm, 1], 5),
        "leftYmean": float(lp[pm, 1].mean()), "rightYmean": float(rp[pm, 1].mean()),
        "leftReachMean": float(np.hypot(lp[pm, 0] - head[pm, 0], lp[pm, 2] - head[pm, 2]).mean()),
        "rightReachMean": float(np.hypot(rp[pm, 0] - head[pm, 0], rp[pm, 2] - head[pm, 2]).mean()),
    }
    # 手ごとの累積移動距離(swingPath 用)
    cum = {0: np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lp, axis=0), axis=1))]),
           1: np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rp, axis=0), axis=1))])}
    spd = {0: np.concatenate([[0], lsp]), 1: np.concatenate([[0], rsp])}
    pos = {0: lp, 1: rp}
    rot = {0: lq, 1: rq}
    rows, last = [], {0: None, 1: None}
    for idx, (nid, tc, ev, stype, cp) in enumerate(notes):
        color = (nid % 100) // 10
        st = nid // 10000
        if ev == 3 or st in (1, 2, 7):
            continue
        hand = stype if stype in (0, 1) else color
        if hand not in (0, 1):
            continue
        i = int(np.clip(np.searchsorted(t, tc), 1, len(t) - 1))
        a = (tc - t[i - 1]) / max(t[i] - t[i - 1], 1e-9)
        a = min(max(a, 0.0), 1.0)
        hp = pos[hand][i - 1] * (1 - a) + pos[hand][i] * a
        hd = head[i - 1] * (1 - a) + head[i] * a
        f = fwd(rot[hand][i:i + 1])[0]
        c = cum[hand][i - 1] * (1 - a) + cum[hand][i] * a
        path = c - last[hand][1] if last[hand] is not None else float("nan")
        gap = tc - last[hand][0] if last[hand] is not None else float("nan")
        j0 = int(np.searchsorted(t, tc - 0.4))
        peak = float(spd[hand][j0:i + 1].max()) if i + 1 > j0 else float("nan")
        blade = float(np.linalg.norm(np.array(cp) - hp)) if cp is not None else float("nan")
        # 刃に沿った距離(手から切った点への向き × セイバーの向き)
        along = float(np.dot(np.array(cp) - hp, f)) if cp is not None else float("nan")
        rows.append((sid, idx, hand, round(hp[0], 4), round(hp[1], 4), round(hp[2], 4),
                     round(hd[0], 4), round(hd[1], 4), round(hd[2], 4),
                     round(f[0], 4), round(f[1], 4), round(f[2], 4),
                     round(blade, 4), round(along, 4), round(path, 4), round(gap, 4),
                     round(peak, 3), round(float(spd[hand][i]), 3)))
        if ev in (0, 1):
            last[hand] = (tc, c)
    return sid, summ, rows, None


MOT_COLS = ["scoreId", "noteIdx", "hand", "handX", "handY", "handZ", "headX", "headY", "headZ",
            "saberFwdX", "saberFwdY", "saberFwdZ", "bladeDist", "bladeAlong", "swingPath",
            "handGap", "peakSpeed04", "handSpeedAtCut"]


def main(raw, out, nproc=12):
    files = sorted(f for f in os.listdir(raw) if f.endswith(".bsor"))
    jobs = [(os.path.join(raw, f), f[:-5]) for f in files]
    summ, errs = [], []
    with gzip.open(os.path.join(out, "notes_motion.csv.gz"), "wt", newline="", encoding="utf-8") as gz:
        w = csv.writer(gz)
        w.writerow(MOT_COLS)
        with Pool(int(nproc)) as p:
            for k, (sid, s, rows, err) in enumerate(p.imap_unordered(work, jobs, chunksize=4), 1):
                if err:
                    errs.append(f"{sid}\t{err}")
                else:
                    summ.append(s)
                    w.writerows(rows)
                if k % 250 == 0:
                    print(f"{k}/{len(jobs)} errors={len(errs)}", flush=True)
    with open(os.path.join(out, "frames_summary.csv"), "w", newline="", encoding="utf-8") as f:
        dw = csv.DictWriter(f, fieldnames=list(summ[0].keys()))
        dw.writeheader()
        dw.writerows(sorted(summ, key=lambda d: d["scoreId"]))
    with open(os.path.join(out, "frames_errors.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(errs) + ("\n" if errs else ""))
    print(f"done records={len(summ)} errors={len(errs)}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
