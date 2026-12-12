# coach/replays/ — BeatLeader リプレイ(BSOR)をノーツ単位にした表

## 取得の記録

| 項目 | 値 |
|---|---|
| 取得日時 | 2026-12-07 12:41〜13:55(日本時間)。一覧は 12:41、リプレイは 13:55 に完了 |
| 対象 | BeatLeader プレイヤー 76561199083982597 の全スコア(API `/player/{id}/scores?count=100&page=N`、35ページ) |
| スコア数 | 3,482(すべてリプレイ URL あり) |
| 保存できたリプレイ | 3,482 件(失敗 0、`failed.txt` は空) |
| 合計サイズ | 4,457,505,307 バイト(約 4.46GB) |
| パース | 3,482 件すべて成功(`parse_errors.txt` は空)。2026-12-11 に実施 |
| 生ファイルの置き場所 | 本人の PC の `C:\Users\ponty\bs-replays-20261207\raw\<scoreId>.bsor`(GitHub には上げていない。PC 上のこのフォルダがバックアップ) |
| 取得の間隔 | 1 秒に 2 件以下、失敗時は 3 回まで再試行 |

## ファイル

| ファイル | 中身 |
|---|---|
| `scores_index.csv` | スコア一覧。id・leaderboardId・songHash・songName・difficulty・modeName・stars・accuracy・timeset(UNIX 秒)・replay(URL) |
| `notes_<年>.csv.gz` / `notes_2024-<月>.csv.gz` | ノーツ 1 行の表(全 1,984,182 行)。100MB 制限のため記録の年で分割し、2024 年だけはさらに月で分けた。つなげると元の 1 本と同じ行数になることを確認済み |
| `replays_info.csv` | 記録 1 行。リプレイの info の全項目 + ノーツ数・good・bad・miss・bomb・壁に当たった回数(wallHits)・ポーズ回数・ポーズ時間の合計 |
| `miss_breakdown.csv` | ミス・バッド・精度点 0 の区分別集計(下の「分析」) |
| `download_log.json` / `failed.txt` / `parse_errors.txt` | 取得とパースの記録 |
| `scripts/` | 取得・パース・検算・分割・集計のスクリプト(取得〜集計の 5 本は Python 標準ライブラリだけ。2026-12-12 の分析は numpy・pandas を使う) |
| `frames_summary.csv` | 記録 1 行。frames(頭・左手・右手、約 80 回/秒)から:頭の位置と揺れ、手の速さ・動く幅・頭からの距離(2026-12-12、3,482 件・失敗 0) |
| `notes_motion.csv.gz` | ノーツ 1 行(採点ノーツの good・bad・miss)。scoreId と noteIdx(記録内の順番=notes 表の並び)でノーツ表とつながる。切った時の手と頭の位置、セイバーの向き、刃のどこで切ったか(bladeAlong)、直前の同じ手のノーツからの手の移動(swingPath)、直前 0.4 秒の手の最高速度 |
| `results_20261212/` | 2026-12-12 の分析の表(外した向き・タイミング・交差・左右・遷移・密度・3 連パターン・同時分析・体の動き) |

## ノーツ表の列

| 列 | 意味 |
|---|---|
| scoreId, leaderboardId | どの記録か(`scores_index.csv` とつながる) |
| leftHanded, jumpDistance, height | その記録の info の値(左手モード・JD・身長設定) |
| songTime | 切った(またはミスした)時刻(秒) |
| spawnTime | ノーツの時刻(秒) |
| noteID | BeatLeader のノーツ ID。`scoringType*10000 + lineIndex*1000 + noteLineLayer*100 + colorType*10 + cutDirection` を分解して次の 5 列にした |
| scoringType | 0=古い記録(通常扱い), 1=Ignore, 2=NoScore, 3=通常, 4=スライダー頭, 5=スライダー尻, 6=チェーン頭, 7=チェーンの子 |
| lineIndex | 列。0=左端, 1=内左, 2=内右, 3=右端 |
| noteLineLayer | 段。**0=下段**, 1=中段, 2=上段(`findings/2026-11-26_grid_cells.md` の row とは上下が逆なので注意) |
| colorType | 0=赤(左手), 1=青(右手) |
| cutDirection | 0=上, 1=下, 2=左, 3=右, 4=左上, 5=右上, 6=左下, 7=右下, 8=ドット |
| eventType | good / bad / miss / bomb |
| speedOK, directionOK, saberTypeOK, wasCutTooSoon | 切り方の判定(good・bad のときだけ) |
| saberSpeed, saberDirX/Y/Z, saberType | 切ったときのセイバーの速さ・向き・どちらのセイバーか |
| cutPointX/Y/Z, cutNormalX/Y/Z | 切った位置と切断面の向き |
| cutDistanceToCenter, cutAngle | 切断面とブロック中心の距離、切った角度 |
| beforeCutRating, afterCutRating | 振り上げ・振り抜きの度合い(1 を超えることがある) |
| timeDeviation, cutDirDeviation | タイミングのずれ、向きのずれ |
| scorePre, scorePost, scoreAcc, scoreTotal | 計算した点数(振り上げ 70・振り抜き 30・中心 15 の内訳と合計) |

点数の計算:good のみ。pre=round(70×min(1,before))、post=round(30×min(1,after))、acc=round(15×(1−min(1,距離/0.3)))。スライダー頭は post=30 固定、スライダー尻は pre=70 固定、チェーン頭は post=0、チェーンの子は合計 20 固定。bad・miss・bomb は 0。

検算:scoreTotal にゲームと同じコンボ倍率(1→2→4→8)をかけて合計すると、壁に当たらず修飾子なしの 3,200 記録のうち **3,197 記録でリプレイの score と完全に一致**した(`scripts/validate_scores.py`)。合わない 134 件はほぼ壁に当たったか修飾子つき(壁は倍率を下げるが notes に入らないため)。

## パースの注意

- 形式は [BS-Open-Replay](https://github.com/BeatLeader/BS-Open-Replay) の仕様。frames・heights は読み飛ばしている。
- 古い記録(BeatLeader mod 0.4 系)は、playerName・songName・mapper の長さを「バイト数」ではなく「文字数」で書いている。日本語の名前・曲名で読み違えるため、次の値が文字列の長さとして不自然なときは文字数として読み直している(16 件がこれに当たった)。

## 分析

- [`../findings/2026-12-11_replay_miss_patterns.md`](../findings/2026-12-11_replay_miss_patterns.md):ミス・バッドカット・精度点 0 がレーン・方向・並びで偏るか
- [`../findings/2026-12-12_replay_finish.md`](../findings/2026-12-12_replay_finish.md):外した向き(符号つき)・早い/遅い・向きコードの対応・左右差・交差・体の動き・並び・同時分析
- [`../findings/2026-12-12_new_data_items.md`](../findings/2026-12-12_new_data_items.md):新データ 11 項目(JBSL 過去回など)

## 作り直し方

```
python scripts/fetch_replays.py <作業フォルダ>                       # 一覧とリプレイを取得(既にあるものは飛ばす)
python scripts/parse_bsor.py <作業フォルダ>/raw scores_index.csv <出力>  # notes.csv.gz・replays_info.csv
python scripts/validate_scores.py <出力>/notes.csv.gz <出力>/replays_info.csv
python scripts/split_notes.py <出力>/notes.csv.gz scores_index.csv <このフォルダ>
python scripts/analyze_misses.py <出力>/notes.csv.gz scores_index.csv miss_breakdown.csv
# 2026-12-12 の分(numpy・pandas が要る)
python scripts/parse_frames.py <作業フォルダ>/raw <出力> 14                      # frames_summary.csv・notes_motion.csv.gz
python scripts/build_features.py <出力>/notes.csv.gz scores_index.csv <出力>/feat.pkl
python scripts/analyze_offsets_timing.py <出力>/feat.pkl results_20261212
python scripts/analyze_motion_sequence.py <出力>/feat.pkl notes_motion.csv.gz frames_summary.csv results_20261212
python scripts/fetch_jbsl.py <作業フォルダ>/jbsl && python scripts/analyze_jbsl.py <作業フォルダ>/jbsl ../data/jbsl
```
