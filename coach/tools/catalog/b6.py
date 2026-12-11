import sys, json; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
w=rd('swing'); j=ss_with_map(); ps=rd('playstats'); pb=rd('playstats_buckets')
w=w.merge(j[['scoreId','stars','date','accuracy','status','nps','duration','leaderboardId_x' if 'leaderboardId_x' in j else 'leaderboardId']].rename(columns={'leaderboardId_x':'leaderboardId'}),on='scoreId')
G=w.scoreGraph.map(json.loads)
print('== A005 parse')
last=G.map(lambda v:v[-1]); print('corr last-fcAcc',np.corrcoef(last,w.fcAcc)[0,1].round(4),'median |last-fcAcc|',(last-w.fcAcc).abs().median().round(5))
# 累積か区間かの判定: 区間精度を逆算
def seg(v):
    v=np.array(v,float); n=np.arange(1,len(v)+1); return v  # 値そのもの
print('len/endTime median',(G.map(len)/w.endTime).median().round(3))
print('== A051 曲内推移: 10分位ごとの「区間精度」を累積値から近似')
def deciles(v):
    v=np.array(v,float); L=len(v)
    if L<20: return None
    # 累積平均 c_t を秒ごとの重み1とみなして区間平均を復元: s_t = t*c_t-(t-1)*c_{t-1}
    t=np.arange(1,L+1); s=t*v-np.r_[0,(t[:-1])*v[:-1]]
    idx=np.array_split(np.arange(L),10); return np.array([s[i].mean() for i in idx])
D=np.vstack([d for d in G.map(deciles) if d is not None]); keep=G.map(lambda v:len(v)>=20).values
W=w[keep].reset_index(drop=True); Dd=pd.DataFrame(D*100,columns=[f'd{i}' for i in range(10)])
Dd['rel']=Dd.sub(Dd.mean(axis=1),axis=0).values.tolist()
rel=Dd[[f'd{i}' for i in range(10)]].sub(Dd[[f'd{i}' for i in range(10)]].mean(axis=1),axis=0)
print('all n',len(rel)); print(rel.median().round(2).to_dict())
fc=(W.leftMiss+W.rightMiss+W.leftBadCuts+W.rightBadCuts)==0
print('FC only'); print(rel[fc.values].median().round(2).to_dict())
print('== A064 譜面長と後半失速 (FC, last30% - middle40%)')
r=rel[fc.values].copy(); r['late']=r[['d7','d8','d9']].mean(axis=1)-r[['d3','d4','d5','d6']].mean(axis=1); r['early']=r[['d0','d1']].mean(axis=1)-r[['d3','d4','d5','d6']].mean(axis=1)
r['dur']=W.endTime[fc.values].values; r['stars']=W.stars[fc.values].values; r['yr']=W.date[fc.values].dt.year.values
print(r.groupby(pd.cut(r.dur,[0,120,180,240,600]),observed=True)[['early','late']].median().round(2))
print(r.groupby(pd.cut(r.stars,[-.1,.01,3,4,5,13]),observed=True)[['early','late']].median().round(2))
print(r.groupby('yr')[['early','late']].median().round(2))
print('== A102 playstats (自分の試行, 20譜面)')
ps['restartRate']=ps.restartPlays/(ps.totalPlays+ps.restartPlays).replace(0,np.nan); print(ps[['leaderboardId','totalPlays','clearPlays','failPlays','quitPlays','restartPlays']].query('totalPlays>0').to_string())
print(pb.groupby('leaderboardId').apply(lambda t: (t.startSeconds*(t.failPlays+t.quitPlays+t.restartPlays)).sum()/max(1,(t.failPlays+t.quitPlays+t.restartPlays).sum()),include_groups=False).round(0).to_dict())
print('== A103 やめた位置と scoreGraph の谷')
for lb,t in pb.groupby('leaderboardId'):
    ww=w[w.leaderboardId==lb]
    if len(ww)==0: continue
    v=np.array(json.loads(ww.scoreGraph.iloc[0])); L=len(v); tt=np.arange(1,L+1); s=tt*v-np.r_[0,tt[:-1]*v[:-1]]
    sm=pd.Series(s).rolling(10,center=True,min_periods=3).mean(); dip=int(sm.idxmin())
    ev=t.startSeconds[(t.failPlays+t.quitPlays+t.restartPlays)>0].tolist()
    print(lb,'len',L,'dip sec',dip,'stop secs',ev)
