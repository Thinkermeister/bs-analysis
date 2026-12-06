import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
w=rd('swing'); j=ss_with_map(); h=rd('hand_summary')
x=w.merge(j,on='scoreId'); x=x[(x.accLeft>0)&(x.accRight>0)&(x['mode']=='Standard')]
x['d']=x.accLeft-x.accRight; x['yr']=x.date.dt.year
print('== A022 n',len(x)); print(x.d.describe().round(3))
print(x.groupby('yr').d.agg(['median','mean','std','size']).round(3))
x['sb']=pd.cut(x.stars,[-0.1,0.01,2,3,4,5,13],labels=['unr','0-2','2-3','3-4','4-5','5+'])
print(x.groupby('sb',observed=True).d.agg(['median','std','size']).round(3))
print('|d|>2 share',(x.d.abs()>2).mean().round(3), 'right>left share',(x.d<0).mean().round(3))
print('== A023'); print('corr L,R',x[['accLeft','accRight']].corr().iloc[0,1].round(3))
r=x[x.stars>0]; 
import numpy.linalg as la
def resid(y,X): X=np.c_[np.ones(len(X)),X]; b=la.lstsq(X,y,rcond=None)[0]; return y-X@b
rl=resid(r.accLeft.values,r[['stars']].values); rr=resid(r.accRight.values,r[['stars']].values)
print('ranked partial corr (stars)',np.corrcoef(rl,rr)[0,1].round(3),len(r))
mo=x.groupby(x.date.dt.to_period('Q'))[['accLeft','accRight']].median(); mo=mo[x.groupby(x.date.dt.to_period('Q')).size()>=20]
print(mo.round(2).to_string()); print('quarterly corr of diffs', mo.diff().corr().iloc[0,1].round(3))
print('== A041'); hh=h[h['count']>0].pivot_table(index='label',columns='hand',values='avgTd',aggfunc='median'); print(hh.round(3))
print(w[['leftTimeDependence','rightTimeDependence']].describe().round(3))
print('== A042'); t=x[(x.leftTiming!=0)&(x.rightTiming!=0)].copy(); print('n timing',len(t))
print(t[['leftTiming','rightTiming']].describe().round(4))
for hd in ['left','right']:
  print(hd,'corr timing-acc',t[[hd+'Timing','acc'+hd.capitalize()]].corr().iloc[0,1].round(3), 'TD-acc', x[[hd+'TimeDependence','acc'+hd.capitalize()]].corr().iloc[0,1].round(3))
t['tq']=pd.qcut((t.leftTiming+t.rightTiming)/2,4); print(t.groupby('tq',observed=True).accuracy.agg(['median','size']).round(2))
tr=t[t.stars>0]; tr['res']=resid(tr.accuracy.values,tr[['stars']].values); tr['tm']=(tr.leftTiming+tr.rightTiming)/2
print('ranked: corr(timing, acc resid|stars)',tr[['tm','res']].corr().iloc[0,1].round(3),len(tr))
print('== A043'); t2=t[t.njs.notna()].copy(); t2['tm']=(t2.leftTiming+t2.rightTiming)/2
print('n',len(t2)); print(t2[['tm','njs','nps','bpm','noteSpawnOffset']].corr().round(3)['tm'])
print(t2.groupby(pd.cut(t2.njs,[0,10,13,16,25]),observed=True).tm.agg(['median','size']).round(4))
print(t2.groupby('noteSpawnOffset').tm.agg(['median','size']).round(4))
print(t2.groupby(t2.date.dt.year).tm.agg(['median','size']).round(4))
print('== A053'); x['acc']=x.accuracy
print(x.groupby('max115Streak').acc.agg(['median','size']).round(2))
print('corr streak-acc',x[['max115Streak','acc']].corr().iloc[0,1].round(3))
