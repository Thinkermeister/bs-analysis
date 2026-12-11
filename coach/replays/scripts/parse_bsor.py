"""BeatLeader リプレイ(.bsor)をノーツ単位・記録単位の表にする。

使い方: python parse_bsor.py <raw フォルダ> <scores_index.csv> <出力フォルダ>
出力: notes.csv.gz(ノーツ 1 行)、replays_info.csv(記録 1 行)、parse_errors.txt

形式は BS-Open-Replay (https://github.com/BeatLeader/BS-Open-Replay) の仕様に従う。
frames・heights は中身を読まずに読み飛ばす。

noteID の分解: scoringType*10000 + lineIndex*1000 + noteLineLayer*100 + colorType*10 + cutDirection
  scoringType は BeatLeader の符号化(ゲーム内の値 + 2)。0 は scoringType 導入前の古い記録(=通常ノーツ扱い)。
  0/3=Normal, 1=Ignore, 2=NoScore, 4=SliderHead, 5=SliderTail, 6=BurstSliderHead, 7=BurstSliderElement

点数の計算(good のみ。bad/miss/bomb は 0):
  pre  = round(70 * clamp01(beforeCutRating))   SliderTail は 70 固定、BurstSliderElement は 0
  post = round(30 * clamp01(afterCutRating))    SliderHead は 30 固定、BurstSliderHead/Element は 0
  acc  = round(15 * (1 - clamp01(cutDistanceToCenter / 0.3)))  BurstSliderElement は 0
  BurstSliderElement は合計 20 固定。Ignore/NoScore は 0。
"""
import csv
import gzip
import os
import struct
import sys

MAGIC = 0x442D3D69
EVENT = {0: "good", 1: "bad", 2: "miss", 3: "bomb"}


class R:
    def __init__(self, b):
        self.b, self.p = b, 0

    def take(self, n):
        if self.p + n > len(self.b):
            raise EOFError(f"truncated at {self.p}+{n}/{len(self.b)}")
        v = self.b[self.p:self.p + n]
        self.p += n
        return v

    def i32(self):
        return struct.unpack("<i", self.take(4))[0]

    def i64(self):
        return struct.unpack("<q", self.take(8))[0]

    def f32(self):
        return struct.unpack("<f", self.take(4))[0]

    def u8(self):
        return self.take(1)[0]

    def boolean(self):
        return self.take(1)[0] != 0

    def peek_i32(self, at):
        if at + 4 > len(self.b):
            return None
        return struct.unpack_from("<i", self.b, at)[0]

    def string(self):
        n = self.i32()
        if n < 0 or n > 10000:
            raise ValueError(f"bad string length {n} at {self.p - 4}")
        return self.take(n).decode("utf-8", errors="replace")

    def name_string(self):
        """playerName は古い版で長さが文字数で書かれていることがあるため、
        次の文字列(platform: 長さ 5/6/8 程度)の長さが妥当になる位置を探す。"""
        start = self.p
        n = self.i32()
        if 0 <= n <= 10000:
            nxt = self.peek_i32(self.p + n)
            if nxt is not None and 0 <= nxt <= 64:
                return self.take(n).decode("utf-8", errors="replace")
        for extra in range(0, 256):
            nxt = self.peek_i32(start + 4 + max(n, 0) + extra)
            if nxt is not None and nxt in (5, 6, 7, 8) and max(n, 0) + extra >= 0:
                self.p = start + 4
                return self.take(max(n, 0) + extra).decode("utf-8", errors="replace")
        raise ValueError("cannot resolve playerName length")

    def text_string(self):
        """songName・mapper 用。古い版(0.4 系など)は長さを「文字数」で書いているため、
        バイト数で読んだ直後の値が文字列長として不自然なら、文字数として読み直す。"""
        start = self.p
        n = self.i32()
        if n < 0 or n > 10000:
            raise ValueError(f"bad string length {n} at {start}")
        nxt = self.peek_i32(self.p + n)
        if nxt is not None and 0 <= nxt <= 1000:
            return self.take(n).decode("utf-8", errors="replace")
        q, chars = self.p, 0  # UTF-8 で n 文字ぶん進める
        while chars < n and q < len(self.b):
            lead = self.b[q]
            q += 1 if lead < 0x80 else 2 if lead < 0xE0 else 3 if lead < 0xF0 else 4
            chars += 1
        nxt = self.peek_i32(q)
        if nxt is not None and 0 <= nxt <= 1000:
            return self.take(q - self.p).decode("utf-8", errors="replace")
        raise ValueError(f"cannot resolve text length at {start}")


INFO_FIELDS = ["version", "gameVersion", "timestamp", "playerID", "playerName", "platform",
               "trackingSystem", "hmd", "controller", "hash", "songName", "mapper", "difficulty",
               "score", "mode", "environment", "modifiers", "jumpDistance", "leftHanded",
               "height", "startTime", "failTime", "speed"]


def read_info(r):
    d = {}
    for k in ["version", "gameVersion", "timestamp", "playerID"]:
        d[k] = r.string()
    d["playerName"] = r.name_string()
    for k in ["platform", "trackingSystem", "hmd", "controller", "hash", "songName",
              "mapper", "difficulty"]:
        d[k] = r.text_string() if k in ("songName", "mapper") else r.string()
    d["score"] = r.i32()
    for k in ["mode", "environment", "modifiers"]:
        d[k] = r.string()
    d["jumpDistance"] = r.f32()
    d["leftHanded"] = r.boolean()
    d["height"] = r.f32()
    d["startTime"] = r.f32()
    d["failTime"] = r.f32()
    d["speed"] = r.f32()
    return d


def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def score_parts(st, ev, before, after, dist):
    if ev != 0:
        return 0, 0, 0
    if st in (1, 2):
        return 0, 0, 0
    if st == 7:
        return 0, 0, 0  # 合計 20 は total 側で加える
    pre = 70 if st == 5 else int(round(70 * clamp01(before)))
    post = 30 if st == 4 else 0 if st == 6 else int(round(30 * clamp01(after)))
    acc = int(round(15 * (1 - clamp01(dist / 0.3))))
    return pre, post, acc


NOTE_COLS = ["scoreId", "leaderboardId", "leftHanded", "jumpDistance", "height", "songTime",
             "spawnTime", "noteID", "scoringType", "lineIndex", "noteLineLayer", "colorType",
             "cutDirection", "eventType", "speedOK", "directionOK", "saberTypeOK", "wasCutTooSoon",
             "saberSpeed", "saberDirX", "saberDirY", "saberDirZ", "saberType", "cutPointX",
             "cutPointY", "cutPointZ", "cutNormalX", "cutNormalY", "cutNormalZ",
             "cutDistanceToCenter", "cutAngle", "beforeCutRating", "afterCutRating",
             "timeDeviation", "cutDirDeviation", "scorePre", "scorePost", "scoreAcc", "scoreTotal"]


def parse_file(path, sid, lbid, notes_writer):
    r = R(open(path, "rb").read())
    if r.i32() != MAGIC:
        raise ValueError("bad magic")
    fmt_version = r.u8()
    info, counts = None, {"notes": 0, "good": 0, "bad": 0, "miss": 0, "bomb": 0,
                          "wallHits": 0, "pauses": 0, "pauseDurationSum": 0.0}
    rows = []
    while r.p < len(r.b):
        sec = r.u8()
        if sec == 0:
            info = read_info(r)
        elif sec == 1:  # frames: time f, fps i, 3 x (pos3 + rot4) = 92 bytes
            r.take(r.i32() * 92)
        elif sec == 2:
            for _ in range(r.i32()):
                nid, t, spawn, ev = r.i32(), r.f32(), r.f32(), r.i32()
                cut = None
                if ev in (0, 1):
                    cut = (r.boolean(), r.boolean(), r.boolean(), r.boolean(), r.f32(),
                           r.f32(), r.f32(), r.f32(), r.i32(), r.f32(), r.f32(),
                           r.f32(), r.f32(), r.f32(), r.f32(), r.f32(), r.f32(),
                           r.f32(), r.f32(), r.f32(), r.f32())
                st, rem = divmod(nid, 10000)
                li, rem = divmod(rem, 1000)
                layer, rem = divmod(rem, 100)
                color, cdir = divmod(rem, 10)
                counts["notes"] += 1
                counts[EVENT.get(ev, "bomb")] += 1
                if cut:
                    (sok, dok, tok, soon, spd, dx, dy, dz, stype, tdev, cdev,
                     px, py, pz, nx, ny, nz, dist, ang, bcr, acr) = cut
                    pre, post, acc = score_parts(st, ev, bcr, acr, dist)
                    total = 20 if (st == 7 and ev == 0) else pre + post + acc
                    cutcols = [int(sok), int(dok), int(tok), int(soon), spd, dx, dy, dz, stype,
                               px, py, pz, nx, ny, nz, dist, ang, bcr, acr, tdev, cdev,
                               pre, post, acc, total]
                else:
                    cutcols = [""] * 21 + [0, 0, 0, 0]
                rows.append([sid, lbid, None, None, None, t, spawn, nid, st, li, layer, color,
                             cdir, EVENT.get(ev, str(ev))] + cutcols)
        elif sec == 3:
            n = r.i32()
            r.take(n * 16)
            counts["wallHits"] = n
        elif sec == 4:  # heights: height f, time f
            r.take(r.i32() * 8)
        elif sec == 5:
            n = r.i32()
            for _ in range(n):
                counts["pauseDurationSum"] += r.i64()
                r.f32()
            counts["pauses"] = n
        elif sec == 6:  # controller offsets: 2 x (pos3 + rot4)
            r.take(56)
        elif sec == 7:  # user data: key string + byte array
            for _ in range(r.i32()):
                r.string()
                r.take(r.i32())
        else:
            break  # 未知のセクション以降は読まない
    if info is None:
        raise ValueError("no info section")
    for row in rows:
        row[2], row[3], row[4] = int(info["leftHanded"]), info["jumpDistance"], info["height"]
        notes_writer.writerow(row)
    return fmt_version, info, counts


def main(raw_dir, index_csv, out_dir):
    lb = {}
    with open(index_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lb[row["id"]] = row["leaderboardId"]
    files = sorted(fn for fn in os.listdir(raw_dir) if fn.endswith(".bsor"))
    errors, infos = [], []
    with gzip.open(os.path.join(out_dir, "notes.csv.gz"), "wt", newline="", encoding="utf-8") as gz:
        w = csv.writer(gz)
        w.writerow(NOTE_COLS)
        for i, fn in enumerate(files, 1):
            sid = fn[:-5]
            try:
                fv, info, c = parse_file(os.path.join(raw_dir, fn), sid, lb.get(sid, ""), w)
                infos.append({"scoreId": sid, "leaderboardId": lb.get(sid, ""),
                              "formatVersion": fv, **info, **c})
            except Exception as e:  # noqa: BLE001
                errors.append(f"{fn}\t{type(e).__name__}: {e}")
            if i % 500 == 0:
                print(f"{i}/{len(files)} errors={len(errors)}", flush=True)
    cols = ["scoreId", "leaderboardId", "formatVersion"] + INFO_FIELDS + \
           ["notes", "good", "bad", "miss", "bomb", "wallHits", "pauses", "pauseDurationSum"]
    with open(os.path.join(out_dir, "replays_info.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(infos)
    with open(os.path.join(out_dir, "parse_errors.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(errors) + ("\n" if errors else ""))
    print(f"parsed={len(infos)} errors={len(errors)} files={len(files)}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
