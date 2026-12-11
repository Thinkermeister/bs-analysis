import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
s=rd('scores'); w=rd('swing'); u=rd('underswing'); a=rd('acc_dist'); g=rd('grid'); b=rd('bl_scores')
print('== A174'); ids=set(w.scoreId); s['inStats']=s.scoreId.isin(ids)
print(pd.crosstab(s.hasReplay,s.inStats)); x=s[s.inStats & ~s.hasReplay]
print(x[['scoreId','status','stars','accuracy','playOutcome','personalBest','hasHistory','createdAt_day','mods']].to_string())
print('stats dates range', s[s.inStats].createdAt_day.describe()[['min','max']].tolist())
print('== A175'); d=(u.fullSwingAcc-u.fcAcc).round(4)-u.underswingLoss
print('max|fullSwingAcc-fcAcc-loss|', d.abs().max(), 'n',len(u)); print('fullSwingFc==fullSwing', (u.fullSwingFcAcc==u.fullSwingAcc).mean())
print(u.underswingLoss.describe())
print('== A176'); print(w.max115Streak.describe()); print('streak<=maxCombo', (w.max115Streak<=w.maxCombo).mean())
print('== A177'); 
for h in ['left','right']: print(h,'Timing==0',(w[h+'Timing']==0).sum(),'TD==0',(w[h+'TimeDependence']==0).sum())
z=w[(w.leftTiming==0)|(w.rightTiming==0)].merge(s[['scoreId','createdAt_day','mods','difficulty']],on='scoreId')
print(z[['scoreId','leftTiming','rightTiming','accLeft','accRight','leftMiss','rightMiss','createdAt_day','difficulty']].head(15).to_string()); print('nz',len(z))
print('accLeft==0 among left timing0', ((z.leftTiming==0)&(z.accLeft==0)).sum())
print('== A178')
gc=g.drop_duplicates(['scoreId','cell','hand','cutDir']).groupby('scoreId')['count'].sum()
at=a.drop_duplicates(['scoreId','hand']).groupby('scoreId')['total'].sum()
m=u.set_index('scoreId')[['noteCount']].join(w.set_index('scoreId')[['leftMiss','rightMiss','leftBadCuts','rightBadCuts']]).join(gc.rename('grid')).join(at.rename('accd'))
m['miss']=m.leftMiss+m.rightMiss; m['bad']=m.leftBadCuts+m.rightBadCuts
for col in ['grid','accd']:
  for f,expr in [('=notes',m.noteCount),('=notes-miss',m.noteCount-m.miss),('=notes-miss-bad',m.noteCount-m.miss-m.bad)]:
    print(col,f,round(((m[col]-expr).abs()<=0).mean(),4))
print('rows with miss>0',(m.miss>0).sum(),'bad>0',(m.bad>0).sum())
print('== A093'); print(w[['leftSaberHitOffset','rightSaberHitOffset']].describe().round(3).to_string())
w2=w.merge(s[['scoreId','createdAt_day']],on='scoreId'); w2['yr']=day2date(w2.createdAt_day).year
print(w2.groupby('yr')[['leftSaberHitOffset','rightSaberHitOffset','noteSpawnOffset']].median().round(3))
print('== A094'); print(w.pauseCount.describe()); print(w.pauseCount.value_counts(dropna=False).head()); print('scores pauses', b.pauses.value_counts().head())
print('== A091'); b['ver']=b.platform.str.split(',').str[1].str.split('_').str[0]; b['date']=day2date(b.timeset_day)
v=b.groupby('ver').agg(n=('scoreId','size'),first=('date','min'),last=('date','max'),acc=('accuracy','median')).sort_values('first'); print(v.to_string())
print(b.platform.str.split(',').str[0].value_counts()); print(b.hmd.value_counts())
