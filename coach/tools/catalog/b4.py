import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
g=rd('grid'); j=ss_with_map(); w=rd('swing'); u=rd('underswing')
g=g.merge(j[['scoreId','stars','date','status','nps','njs']],on='scoreId'); g['recent']=g.date>='2025-08-01'
g['pts']=g.avgScore*g['count']
DIR={0:'上',1:'下',2:'左',3:'右',4:'左上',5:'右上',6:'左下',7:'右下',8:'点'}
print('== A015/A172')
c=g.groupby(['scoreId','row','col','hand']).agg(n=('count','sum'),pts=('pts','sum')).reset_index(); c['avg']=c.pts/c.n
print('A172 rows',len(c))
cc=c[c.n>=5].groupby(['row','col','hand']).agg(scores=('avg','size'),mean=('avg','mean'),sd=('avg','std')).reset_index()
print(cc.sort_values('sd',ascending=False).head(8).round(2).to_string()); print(cc.sort_values('sd').head(4).round(2).to_string())
print('corr mean-sd',cc[['mean','sd']].corr().iloc[0,1].round(3))
print('== A016 bottom row down-swing by col (recent / all)')
for rc in [False,True]:
  x=g[(g.row==0)&(g.cutDir==1)&((g.recent)|(not rc))].groupby(['col','hand']).agg(n=('count','sum'),pts=('pts','sum')); x['avg']=x.pts/x.n
  print('recent' if rc else 'all'); print(x.avg.unstack().round(2))
x=g[(g.row==0)].groupby(['cutDir','col']).agg(n=('count','sum'),pts=('pts','sum')); x['avg']=x.pts/x.n; print(x.avg.unstack().round(2))
print('== A017 right-hand down-swing vs left, controlled')
d=g[g.cutDir.isin([1,0])&(g.status=='RANKED')].copy(); d['sb']=np.floor(d.stars).clip(2,6)
x=d.groupby(['recent','sb','cutDir','hand']).agg(n=('count','sum'),pts=('pts','sum')); x['avg']=x.pts/x.n
y=x.avg.unstack(); y['R-L']=y.right-y.left; print(y.round(2).to_string())
# same-score paired comparison
p=d[d.cutDir==1].groupby(['scoreId','hand']).agg(n=('count','sum'),pts=('pts','sum')); p['avg']=p.pts/p.n; p=p.avg.unstack().dropna()
q=d[d.cutDir==0].groupby(['scoreId','hand']).agg(n=('count','sum'),pts=('pts','sum')); q['avg']=q.pts/q.n; q=q.avg.unstack().dropna()
print('paired down R-L median',(p.right-p.left).median().round(2),len(p),' up R-L median',(q.right-q.left).median().round(2),len(q))
print('== A031 underswing (FC only)')
v=u.merge(w[['scoreId','leftMiss','rightMiss','leftBadCuts','rightBadCuts']],on='scoreId').merge(j[['scoreId','stars','date','nps','njs','status','bpm']],on='scoreId')
v=v[(v.leftMiss+v.rightMiss+v.leftBadCuts+v.rightBadCuts)==0]; print('FC n',len(v)); print(v.underswingLoss.describe().round(3))
print(v.groupby(pd.cut(v.stars,[-.1,.01,3,4,5,13]),observed=True).underswingLoss.agg(['median','size']).round(3))
print(v.groupby(v.date.dt.year).underswingLoss.agg(['median','size']).round(3))
print(v.groupby(pd.cut(v.nps,[0,2,3,4,6,20]),observed=True).underswingLoss.agg(['median','size']).round(3))
print(v.groupby(pd.cut(v.bpm,[0,120,150,180,400]),observed=True).underswingLoss.agg(['median','size']).round(3))
print('== A032 pre/post by dir')
x=g.groupby(['cutDir','hand']).apply(lambda t: pd.Series({'pre':np.average(t.pre,weights=t['count']),'post':np.average(t.post,weights=t['count']),'center':np.average(t.center,weights=t['count']),'n':t['count'].sum()}),include_groups=False)
print(x.round(2).to_string())
x=g.groupby(['row','col']).apply(lambda t: pd.Series({'pre':np.average(t.pre,weights=t['count']),'post':np.average(t.post,weights=t['count']),'center':np.average(t.center,weights=t['count'])}),include_groups=False); print(x.round(2).unstack().to_string())
print('== A100 miss/badcut')
m=w.merge(j[['scoreId','stars','date','nps','njs','status','duration']],on='scoreId'); m['miss']=m.leftMiss+m.rightMiss; m['bad']=m.leftBadCuts+m.rightBadCuts
print('L/R miss',m.leftMiss.sum(),m.rightMiss.sum(),'bad',m.leftBadCuts.sum(),m.rightBadCuts.sum())
print(m.groupby(pd.cut(m.stars,[-.1,.01,3,4,5,6,13]),observed=True)[['miss','bad']].agg(['mean']).round(2))
print(m.groupby(pd.cut(m.nps,[0,2,3,4,5,20]),observed=True)[['miss','bad']].mean().round(2))
print(m.groupby(m.date.dt.year)[['miss','bad']].mean().round(2))
r=m[m.status=='RANKED']; print('ranked FC rate by star', r.groupby(np.floor(r.stars))[['miss']].apply(lambda t:((t.miss==0)).mean()).round(2).to_dict())
