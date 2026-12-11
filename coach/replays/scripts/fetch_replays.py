"""BeatLeader のスコア一覧と公開リプレイ(.bsor)を取得する。

使い方: python fetch_replays.py <作業フォルダ>
  - <作業フォルダ>/scores_raw.json   API の生レスポンス(全ページ)
  - <作業フォルダ>/scores_index.csv  スコア一覧
  - <作業フォルダ>/raw/<scoreId>.bsor リプレイ本体
  - <作業フォルダ>/failed.txt        取得できなかったもの
  - <作業フォルダ>/download_log.json 件数・合計サイズ
1 秒に 2 件以下、失敗は 3 回まで再試行。既にあるファイルは取り直さない。
"""
import csv
import json
import os
import sys
import time
import urllib.request

PLAYER = "76561199083982597"
API = "https://api.beatleader.xyz/player/{p}/scores?count=100&page={n}"
UA = {"User-Agent": "bs-replay-archiver/1.0 (personal backup)"}
MIN_INTERVAL = 0.5  # 秒(=1 秒に 2 件以下)

_last = [0.0]


def get(url, timeout=60):
    wait = MIN_INTERVAL - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.monotonic()
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def get_retry(url, tries=3):
    err = None
    for i in range(tries):
        try:
            return get(url)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 * (i + 1))
    raise err


def main(root):
    raw_dir = os.path.join(root, "raw")
    os.makedirs(raw_dir, exist_ok=True)

    # 1) 一覧
    scores, page = [], 1
    while True:
        js = json.loads(get_retry(API.format(p=PLAYER, n=page)))
        data = js.get("data") or []
        scores.extend(data)
        total = js["metadata"]["total"]
        print(f"page {page}: {len(data)} (累計 {len(scores)}/{total})", flush=True)
        if not data or len(scores) >= total:
            break
        page += 1
    with open(os.path.join(root, "scores_raw.json"), "w", encoding="utf-8") as f:
        json.dump(scores, f, ensure_ascii=False)

    cols = ["id", "leaderboardId", "songHash", "songName", "difficulty", "modeName",
            "stars", "accuracy", "timeset", "replay"]
    with open(os.path.join(root, "scores_index.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for s in scores:
            lb = s.get("leaderboard") or {}
            song = lb.get("song") or {}
            diff = lb.get("difficulty") or {}
            w.writerow([s.get("id"), s.get("leaderboardId"), song.get("hash"), song.get("name"),
                        diff.get("difficultyName"), diff.get("modeName"), diff.get("stars"),
                        s.get("accuracy"), s.get("timeset"), s.get("replay")])

    # 2) リプレイ
    failed, ok, size, skipped, seen = [], 0, 0, 0, {}
    targets = [s for s in scores if s.get("replay")]
    for i, s in enumerate(targets, 1):
        sid, url = s["id"], s["replay"]
        if url in seen:
            failed.append(f"{sid}\t{url}\tduplicate URL of score {seen[url]}")
            continue
        seen[url] = sid
        path = os.path.join(raw_dir, f"{sid}.bsor")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            skipped += 1
            ok += 1
            size += os.path.getsize(path)
            continue
        try:
            b = get_retry(url)
            with open(path + ".part", "wb") as f:
                f.write(b)
            os.replace(path + ".part", path)
            ok += 1
            size += len(b)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{sid}\t{url}\t{type(e).__name__}: {e}")
        if i % 100 == 0:
            print(f"replay {i}/{len(targets)} ok={ok} failed={len(failed)} {size/1e6:.1f}MB", flush=True)

    with open(os.path.join(root, "failed.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(failed) + ("\n" if failed else ""))
    log = {"fetched_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "scores": len(scores), "with_replay_url": len(targets), "saved": ok,
           "already_present": skipped, "failed": len(failed), "total_bytes": size}
    with open(os.path.join(root, "download_log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
    print(json.dumps(log, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
