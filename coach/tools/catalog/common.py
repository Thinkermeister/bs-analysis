import pandas as pd, numpy as np, os
D = os.path.join(os.path.dirname(__file__), '../../../public')
def rd(n): return pd.read_csv(os.path.join(D, n + '.csv'), encoding='utf-8-sig', low_memory=False)
def day2date(d):  # 日番号→日付の近似: day 1940 = 2026-08-28 (bl_history の最終 unix 時刻との対応)。A003の正式仕様ではない
    return pd.Timestamp('2026-08-28') + pd.to_timedelta(np.asarray(d) - 1940, unit='D')

def ss_with_map():
    """SSスコアにBLの譜面情報(njs・nps・tags等)を付ける。キーは songName+難易度+モード(一意なものだけ)、BPM一致で確認。"""
    s = rd('scores'); m = rd('bl_maps')
    s['diff'] = s.difficulty.str.split('_').str[1]; s['mode'] = s.gameMode.str.replace('Solo', '')
    m = m.drop_duplicates(['songName', 'difficulty', 'mode'], keep=False).rename(columns={'difficulty': 'blDiff', 'leaderboardId': 'blLb', 'stars': 'blStars', 'bpm': 'blBpm', 'mapper': 'blMapper', 'status': 'blStatus'})
    j = s.merge(m, left_on=['songName', 'diff', 'mode'], right_on=['songName', 'blDiff', 'mode'], how='left')
    j.loc[j.blBpm.notna() & (j.blBpm != j.bpm), m.columns.drop(['songName', 'mode'])] = np.nan
    j['date'] = day2date(j.createdAt_day)
    return j
