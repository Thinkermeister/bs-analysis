# 95項目の仕分け一覧(2026-12-07 Claude)

集計: 済 18、実行 48、リプレイ 14、新データ 11、閉じる 4

元: ai-common-source の台帳 v1.8(2026-09-08)。今回の方針: 既存データでできるものを束ねて実行し、数字・方法・限界を記録する(多重監査はしない)。

仕分け: **済**=以前に完了 / **実行**=今回 bs-analysis の public/ で実行 / **リプレイ**=BLリプレイ取得後にまとめて / **新データ**=新しいデータが必要(本人確認待ち) / **閉じる**=理由つきで閉じる

束: B1=仕様・データ確認 / B2=左右・タイミング / B3=精度分布・★帯・閾値 / B4=マス(grid)の深掘り / B5=譜面特徴の寄与 / B6=曲内の推移(scoreGraph) / B7=時系列・稼働量 / B8=練習への統合

| ID | 名称 | 台帳の状態 | 価値 | 仕分け | 束 | 決着・メモ |
|---|---|---|---|---|---|---|
| A001 | データ辞書・健全性 | CONFIRMED（監査修正済み） | 中 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A002 | SS↔BL 結合キー | CONFIRMED | 高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A003 | 日時復元・observed record block | CONFIRMED / PROVISIONAL | 中 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A004 | grid 多軸集計 | DERIVE | 高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A005 | scoreGraph パース | DERIVE | 高 | 実行 | B6 | 決着 → [findings](../findings/2026-12-07_B6_in_song.md) |
| A006 | acc_dist bin 定義 | CONFIRMED | 中 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A010 | 12マス×左右 | CONFIRMED | — | 済 |  | GPT期に完了(台帳の記録どおり) |
| A011 | マス×方向×左右 全展開 | READY | 高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A012 | cutOffset/cutAngle 構造 | LIMITED | 高 | リプレイ | R | offsetの単位・符号が集計値では決まらない。A170(ノーツ単位)で決着 |
| A013 | マス別失点のSS★帯別再現 | DERIVE | 高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A014 | 失点寄与の分解 | DERIVE | 最高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A015 | セル内ばらつき | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md) |
| A016 | 下段×下振り列U字 | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md)。限定つき: 向きコードの名前はA171待ち |
| A017 | 右下振り文脈交絡 | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md)。限定つき: 向きコードの名前はA171待ち |
| A018 | C1身体負荷 | NEW_DATA | 高 | 新データ | N | A156(主観記録)待ち |
| A019 | cutOffset分散 | DERIVE/LIMITED | 中 | リプレイ | R | A012と同じ理由。A170の表で計算 |
| A020 | 順手/逆手×左右 | CONFIRMED | — | 済 |  | GPT期に完了(台帳の記録どおり) |
| A021 | クロスオーバー分解 | DERIVE | 中〜高 | リプレイ | R | offset依存部分はA170待ち。配置としての中央越えはカルテ11/25で記録済み |
| A022 | 左右差のスコア内変動 | READY | 中 | 実行 | B2 | 決着 → [findings](../findings/2026-12-07_B2_hands_timing.md) |
| A023 | 左右の連動性 | READY | 中 | 実行 | B2 | 決着 → [findings](../findings/2026-12-07_B2_hands_timing.md) |
| A030 | pre/center/post 分解 | CONFIRMED | — | 済 |  | GPT期に完了(台帳の記録どおり) |
| A031 | underswing 条件別 | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md) |
| A032 | pre/post が落ちる場面 | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md) |
| A040 | タイミング長期推移 | CONFIRMED | — | 済 |  | GPT期に完了(台帳の記録どおり) |
| A041 | timeDependence 空間構造 | DERIVE | 中 | 実行 | B2 | 決着 → [findings](../findings/2026-12-07_B2_hands_timing.md)。限定つき: ラベル単位まで(マス単位のTDはデータ無し) |
| A042 | タイミングと精度 | DERIVE | 中 | 実行 | B2 | 決着 → [findings](../findings/2026-12-07_B2_hands_timing.md) |
| A043 | 遅れは設定由来か | DERIVE | 高 | 実行 | B2 | 決着 → [findings](../findings/2026-12-07_B2_hands_timing.md)。限定つき: 早い/遅いの向きはリプレイ(A141)で |
| A050 | カット精度の分布形状 | DERIVE | 中〜高 | 実行 | B3 | 決着 → [findings](../findings/2026-12-07_B3_distribution_thresholds.md) |
| A051 | 曲内の精度推移 | DERIVE | 高 | 実行 | B6 | 決着 → [findings](../findings/2026-12-07_B6_in_song.md) |
| A052 | 再挑戦の分散 | LIMITED | 中 | 新データ | N | A150待ち。同一譜面の再挑戦履歴が手元にない |
| A053 | streak と acc | READY | 中 | 実行 | B2 | 決着 → [findings](../findings/2026-12-07_B2_hands_timing.md) |
| A054 | ★帯別の分散 | READY | 中 | 実行 | B3 | 決着 → [findings](../findings/2026-12-07_B3_distribution_thresholds.md) |
| A060 | acc–★曲線 | CONFIRMED | — | 済 |  | GPT期に完了(台帳の記録どおり) |
| A061 | NPS/njs/BPM 独立寄与 | DERIVE | 高 | 実行 | B5 | 決着 → [findings](../findings/2026-12-07_B5_map_features.md) |
| A062 | tags/mapType（★統制） | DERIVE | 中 | 実行 | B5 | 決着 → [findings](../findings/2026-12-07_B5_map_features.md) |
| A063 | 配置パターン st_* | DERIVE | 高 | 実行 | B5 | 決着 → [findings](../findings/2026-12-07_B5_map_features.md) |
| A064 | 譜面長と後半失速 | DERIVE | 中 | 実行 | B6 | 決着 → [findings](../findings/2026-12-07_B6_in_song.md) |
| A065 | ボム・壁の影響 | DERIVE | 低〜中 | 実行 | B5 | 決着 → [findings](../findings/2026-12-07_B5_map_features.md) |
| A070 | predictedAcc 仕様確認＋差分 | CONFIRMED WITH CAVEATS | 高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A071 | 差分 × 譜面特徴 | CANONICAL-READY WITH CAVEATS | 中〜高 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A072 | 差分の時系列 | DERIVE | 中〜高 | 済 |  | 11/1 計算PASS・注意つきで閉鎖(STATUS.md) |
| A080 | 月次推移 | READY | 中 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
| A081 | ブランク明け回復 | DERIVE | 高 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
| A082 | 稼働量と上達 | DERIVE | 中 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
| A083 | 自己ベスト更新構造 | READY | 中〜高 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
| A084 | 同一譜面の習熟曲線 | LIMITED | 中 | 新データ | N | A150待ち |
| A085 | 停滞の検出 | DERIVE | 中 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
| A090 | HMD別性能差 | LIMITED | 中 | 閉じる |  | 検証済(失敗)。HMDはQuest 2のみでほぼ比較対象がない |
| A091 | modバージョン履歴 | READY | 中 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A092 | 姿勢・立ち位置ドリフト | READY | 中〜高 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md)。限定つき: 立ち位置の効果とは断定できない |
| A093 | saberHitOffset 分布 | READY | 中 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A094 | ポーズの分布 | READY | 低 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A100 | ミス・バッドカット条件 | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md) |
| A101 | 生存バイアス見積もり | LIMITED | 中 | 閉じる |  | A155が無いと見積もれない。A155を取ったら再開 |
| A102 | playstats 難所指標 | DERIVE | 中〜高 | 実行 | B6 | 決着 → [findings](../findings/2026-12-07_B6_in_song.md)。限定つき: 20譜面のみ |
| A103 | 失速位置 vs 母集団難所 | DERIVE | 高 | 実行 | B6 | 決着 → [findings](../findings/2026-12-07_B6_in_song.md)。限定つき: 20譜面のみ |
| A110 | 両サービス被覆率 | DERIVE | 中 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A111 | 指標の相互補完マップ | DERIVE | 中 | 済 |  | GPT期に完了(台帳の記録どおり) |
| A112 | BL欠測期間の補完 | LIMITED | 低〜中 | 閉じる |  | 価値が低い(低〜中)。A110で被覆の穴は把握済み |
| A120 | 閾値表の再設計 | READY | 高 | 実行 | B3 | 決着 → [findings](../findings/2026-12-07_B3_distribution_thresholds.md)。限定つき: 基準の変更案。採否は本人 |
| A121 | 未達曲抽出の妥当性 | DERIVE | 中〜高 | 実行 | B3 | 決着 → [findings](../findings/2026-12-07_B3_distribution_thresholds.md) |
| A122 | JBSL 昇格シミュレーション | DERIVE | 高 | 新データ | N | JBSLの昇格ルールと過去回の点数(A154)が必要 |
| A123 | pp効率マップ | READY | 中 | 実行 | B3 | 決着 → [findings](../findings/2026-12-07_B3_distribution_thresholds.md) |
| A124 | 残差ベース練習課題 | DERIVE | 中 | 実行 | B8 | 決着 → [findings](../findings/2026-12-07_B8_practice.md) |
| A125 | 精度上限×身体負荷2軸 | DERIVE/NEW | 高 | 新データ | N | A156(主観記録)待ち |
| A130 | 反復パターン定量化 | REPLAY/NEW | 高 | リプレイ | R | A142と譜面JSON(A151)が前提。リプレイ取得後に判断 |
| A131 | セッション長と性能 | DERIVE | 中〜高 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
| A132 | 譜面側の負荷指標 | DERIVE | 中 | 実行 | B5 | 決着 → [findings](../findings/2026-12-07_B5_map_features.md) |
| A140 | リプレイDLパイプライン | REPLAY | 高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A141 | timeDeviation 条件別 | REPLAY | 高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A142 | same-hand Δt | REPLAY | 高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A143 | transition 行列 | REPLAY | 高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A144 | 局所NPS | REPLAY | 中〜高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A145 | 実軌道の解析 | REPLAY | 中〜高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A146 | 手の位置・速度時系列 | REPLAY | 中 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A150 | SS試行履歴150件 | NEW_DATA | 中 | 新データ | N | SSの試行履歴。取得方法と要否は本人確認待ち |
| A151 | 譜面JSON取得 | NEW_DATA | 高 | 新データ | N | 譜面JSONの一括取得。★3の一部はカルテ用に取得済み(coach/data)。全件取得は本人確認待ち |
| A152 | Steam移行ベンチマーク | NEW_DATA | 高 | 新データ | N | Steam版で同じ曲を遊ぶ比較。本人のプレイが必要 |
| A153 | Saber Tailor ABテスト | NEW_DATA | 中 | 閉じる |  | Saber Tailorは1.40.8で使えなくなった(changelog 11/25)。ABテストの前提が消えた |
| A154 | JBSL 過去回データ | NEW_DATA | 中〜高 | 新データ | N | JBSL過去回の成績。公開ページからの取得可否は本人確認待ち |
| A155 | 全試行ログ | NEW_DATA | 中 | 新データ | N | 全試行ログ(失敗・やり直し含む)。BLのリプレイ一覧で一部代替できるかをリプレイ取得時に確認 |
| A156 | 主観記録 | NEW_DATA | 中〜高 | 新データ | N | 主観記録(日付・時間・握り・張り)。11/18に4項目で合意済み、記録の開始は本人 |
| A160 | プレイ前アドバイス特徴 | DERIVE | 中 | 実行 | B8 | 決着 → [findings](../findings/2026-12-07_B8_practice.md) |
| A161 | プレイ後FB指標 | DERIVE | 中 | 実行 | B8 | 決着 → [findings](../findings/2026-12-07_B8_practice.md) |
| A162 | 練習課題生成 | DERIVE | 中 | 実行 | B8 | 決着 → [findings](../findings/2026-12-07_B8_practice.md)。限定つき: 練習リストへの反映案。採否は本人 |
| A170 | ノーツ単位offset/angle分布 | REPLAY | 中〜高 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A171 | cutDir4 angle反転原因 | REPLAY/仕様 | 中 | リプレイ | R | BLリプレイ(BSOR)を一度取得して共通の表にしてからまとめて実行 |
| A172 | scoreId×cell×hand派生 | DERIVE | 中 | 実行 | B4 | 決着 → [findings](../findings/2026-12-07_B4_grid.md) |
| A173 | C2左右非対称要因 | DERIVE/REPLAY | 中 | リプレイ | R | A012・A170待ち |
| A174 | hasReplayと詳細集合2件差 | DERIVE | 低〜中 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A175 | underswingLoss定義 | DERIVE/仕様 | 高 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A176 | streak仕様 | DERIVE/仕様 | 中 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A177 | Timing==0仕様 | DERIVE/仕様 | 高 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A178 | miss/bad cut包含仕様 | DERIVE/仕様 | 中 | 実行 | B1 | 決着 → [findings](../findings/2026-12-07_B1_spec_checks.md) |
| A179 | 実稼働量補完 | DERIVE | 高 | 実行 | B7 | 決着 → [findings](../findings/2026-12-07_B7_timeline.md) |
