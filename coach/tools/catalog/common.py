import pandas as pd, numpy as np, os
D = os.path.join(os.path.dirname(__file__), '../../../public')
def rd(n): return pd.read_csv(os.path.join(D, n + '.csv'), encoding='utf-8-sig', low_memory=False)
def day2date(d):  # 日番号→日付の近似: day 1940 = 2026-08-28 (bl_history の最終 unix 時刻との対応)。A003の正式仕様ではない
    return pd.Timestamp('2026-08-28') + pd.to_timedelta(np.asarray(d) - 1940, unit='D')
