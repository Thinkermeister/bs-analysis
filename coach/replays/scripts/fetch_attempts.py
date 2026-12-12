"""BeatLeader の全試行の記録(/player/{id}/scoresstats)を取る(A155)。

使い方: python fetch_attempts.py <出力フォルダ>
本人が BeatLeader の設定で「Public history」をオンにしているときだけ読める(2026-12-12 オン)。
出力: attempts_raw.json(生)、attempts.csv(1 試行 1 行)
"""
import csv
import json
import os
import sys
import time
import urllib.request

PLAYER = "76561199083982597"
URL = "https://api.beatleader.xyz/player/{p}/scoresstats?count=100&page={n}&sortBy=date&order=asc"
UA = {"User-Agent": "bs-replay-archiver/1.0 (personal backup)"}


def get(url):
    for i in range(3):
        try:
            time.sleep(0.5)
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            if i == 2:
                raise
            time.sleep(3)


def main(out):
    os.makedirs(out, exist_ok=True)
    first = get(URL.format(p=PLAYER, n=1))
    total = first["metadata"]["total"]
    data = list(first["data"])
    for n in range(2, (total + 99) // 100 + 1):
        data += get(URL.format(p=PLAYER, n=n))["data"]
        if n % 10 == 0:
            print(n, len(data), flush=True)
    json.dump(data, open(os.path.join(out, "attempts_raw.json"), "w", encoding="utf-8"), ensure_ascii=False)
    cols = ["id", "leaderboardId", "songHash", "songName", "difficulty", "mode", "stars", "predictedAcc", "notes",
            "duration", "nps", "endType", "attemptsCount", "time", "startTime", "timepost", "accuracy", "fcAccuracy",
            "baseScore", "modifiers", "badCuts", "missedNotes", "bombCuts", "wallsHit", "pauses", "fullCombo",
            "maxCombo", "accLeft", "accRight", "pp", "rank", "platform", "hmd", "hasReplay"]
    with open(os.path.join(out, "attempts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for a in data:
            lb = a.get("leaderboard") or {}
            d = lb.get("difficulty") or {}
            s = lb.get("song") or {}
            w.writerow([a.get("id"), a.get("leaderboardId"), s.get("hash"), s.get("name"), d.get("difficultyName"),
                        d.get("modeName"), d.get("stars"), d.get("predictedAcc"), d.get("notes"), d.get("duration"),
                        d.get("nps"), a.get("endType"), a.get("attemptsCount"), a.get("time"), a.get("startTime"),
                        a.get("timepost"), a.get("accuracy"), a.get("fcAccuracy"), a.get("baseScore"), a.get("modifiers"),
                        a.get("badCuts"), a.get("missedNotes"), a.get("bombCuts"), a.get("wallsHit"), a.get("pauses"),
                        a.get("fullCombo"), a.get("maxCombo"), a.get("accLeft"), a.get("accRight"), a.get("pp"),
                        a.get("rank"), a.get("platform"), a.get("hmd"), int(bool(a.get("replay")))])
    print("total", total, "got", len(data))


if __name__ == "__main__":
    main(sys.argv[1])
