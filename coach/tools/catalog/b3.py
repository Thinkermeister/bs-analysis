import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
a=rd('acc_dist'); j=ss_with_map(); b=rd('bl_scores')
print('== A050')
p=a.pivot_table(index=['scoreId','hand'],columns='bin',values='fraction').fillna(0).reset_index()
p=p.merge(j[['scoreId','accuracy','stars','date','chains','sliders']],on='scoreId')
p['b0']=p[0]; p['top']=p[15]; p['hi']=p[[13,14,15]].sum(axis=1); p['mid']=p[list(range(1,13))].sum(axis=1)
print(p.groupby('hand')[['b0','hi','top']].median().round(3))
print('b0 by year'); print(p.groupby(p.date.dt.year).b0.agg(['median','mean']).round(3))
print('chains>0 vs b0', p.groupby(p.chains.fillna(-1)>0).b0.median().round(3))
print('corr acc ~ b0, hi', p[['accuracy','b0','hi']].corr().round(3)['accuracy'])
q=p[p.b0<0.02]; m=q[list(range(1,16))].mean(); 
cm=(m*np.arange(1,16)).sum()/m.sum(); print('mean bin excl b0',round(cm,2), 'mode',m.idxmax())
r=p[(p.stars>=3)&(p.stars<5)]; r['g']=pd.qcut(r.accuracy,3,labels=['low','mid','high'])
print(r.groupby('g',observed=True)[[0,10,11,12,13,14,15]].mean().round(3))
print('== A054')
s=j[(j.status=='RANKED')&(j.stars>0)].copy(); s['sb']=np.floor(s.stars).clip(upper=8)
print(s.groupby('sb').accuracy.agg(['size','median','std',lambda x:x.quantile(.25),lambda x:x.quantile(.75)]).round(2))
print('== A120')
th={0:97,1:97,2:97,3:96,4:93,5:90}
s['th']=s.sb.map(th); s['ok']=s.accuracy>=s.th
print(s.groupby('sb').agg(n=('ok','size'),reach=('ok','mean'),p50=('accuracy','median'),p75=('accuracy',lambda x:x.quantile(.75)),p90=('accuracy',lambda x:x.quantile(.9))).round(3))
rec=s[s.date>='2025-08-01']; print('recent(>=2025-08)'); print(rec.groupby('sb').agg(n=('ok','size'),reach=('ok','mean'),p50=('accuracy','median'),p75=('accuracy',lambda x:x.quantile(.75))).round(3))
print('== A121')
u=s[s.sb.isin([0,1,2,3,4,5])&~s.ok].copy(); print('below n',len(u))
u['old']=u.date<'2025-08-01'; print('old share',u.old.mean().round(3)); print('FC share',u.fullCombo.mean().round(3))
u['gap']=u.th-u.accuracy; print(u.groupby('sb').gap.describe()[['count','25%','50%','75%']].round(2))
u['pa']=u.predictedAcc*100; v=u[u.pa.notna()]; print('with predictedAcc',len(v),'gap to predicted median', (v.pa-v.accuracy).median().round(2), 'share predicted>=th', (v.pa>=v.th).mean().round(3))
print('below & old & gap<1', ((u.old)&(u.gap<1)).sum(), 'recent & gap<1', ((~u.old)&(u.gap<1)).sum())
print('== A123')
bb=b[(b.status==3)&(b.pp>0)].copy(); bb['sb']=np.floor(bb.stars).clip(upper=9)
bb['fcGain']=bb.fcPp-bb.pp; print('weight top', bb.sort_values('pp',ascending=False).weight.head(3).tolist())
# 精度1%あたりppの経験的傾き(★帯内の回帰)
for sb,g in bb.groupby('sb'):
    if len(g)>30: 
        k=np.polyfit(g.accuracy,g.pp,1)[0]; print('star',int(sb),'n',len(g),'pp/1%acc',round(k,1),'median pp',round(g.pp.median(),1),'median fcGain',round(g.fcGain.median(),1),'nonFC',(~g.fullCombo).mean().round(2))
top=bb.sort_values('pp',ascending=False).head(50); print('top50 pp min',top.pp.min().round(1),'star median',top.stars.median().round(2),'acc median',top.accuracy.median().round(2))
cand=bb[(bb.stars>=bb.stars.quantile(.0))].copy(); cand['gain1']=0
