import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
b=rd('bl_scores'); m=rd('bl_maps')
x=b.merge(m[['leaderboardId','bpm','predictedAcc','speedTags','styleTags','featureTags','chains','sliders','plays']+[c for c in m.columns if c.startswith('st_')]],on='leaderboardId',how='left')
x=x[(x.status==3)&(x.accuracy>0)&(x['mode']=='Standard')].copy(); x['date']=day2date(x.timeset_day); x['recent']=x.date>='2025-08-01'
print('n ranked BL',len(x),'recent',x.recent.sum())
x['fc']=x.fullCombo.astype(bool); y=x[x.fc & (x.stars.between(2,7))].copy(); print('FC 2-7 n',len(y))
def ols(df,cols,yv='accuracy'):
    d=df[cols+[yv]].dropna(); X=(d[cols]-d[cols].mean())/d[cols].std(); X=np.c_[np.ones(len(d)),X]
    bcoef,res,*_=np.linalg.lstsq(X,d[yv].values,rcond=None); pred=X@bcoef; r2=1-((d[yv]-pred)**2).sum()/((d[yv]-d[yv].mean())**2).sum()
    return pd.Series(bcoef[1:],index=cols).round(3), round(r2,3), len(d)
print('== A061 (標準化係数: 1SD増えたときの精度%)')
for nm,df in [('all',y),('recent',y[y.recent])]:
    for cols in [['stars'],['stars','nps','njs','bpm'],['stars','nps','njs','bpm','duration'],['accRating','passRating','techRating','nps','njs','bpm']]:
        c,r2,n=ols(df,cols); print(nm,n,'R2',r2,c.to_dict())
print('== A062 mapType (bitmask) / tags')
print(x.mapType.value_counts().head(8))
y['res']=y.accuracy-np.poly1d(np.polyfit(y.stars,y.accuracy,2))(y.stars)
for bit in [1,2,4,8,16,32,64]:
    has=(y.mapType.fillna(0).astype(int)&bit)>0
    if has.sum()>=5: print('bit',bit,'n',has.sum(),'res median has/not',round(y.res[has].median(),2),round(y.res[~has].median(),2))
for col in ['speedTags','styleTags','featureTags']:
    print(col, y.groupby(col).res.agg(['median','size']).round(2).query('size>=15').to_dict('index'))
print('== A063 st_* per 100 notes, star-resid')
for c in [c for c in y.columns if c.startswith('st_')]:
    r=y[c]/y.notes*100; has=r>0
    if has.sum()>=15: print(c,'maps with',has.sum(),'res has/not',round(y.res[has].median(),2),round(y.res[~has].median(),2),'corr rate-res',np.corrcoef(r,y.res)[0,1].round(3))
print('== A065 bombs/walls')
for c in ['bombs','walls']:
    r=y[c]/y.duration*60; print(c,'per min corr res',np.corrcoef(r.fillna(0),y.res)[0,1].round(3)); print(y.groupby(pd.qcut(r.rank(method='first'),4,labels=False)).res.median().round(2).to_dict())
print('wallsHit/bombCuts totals',x.wallsHit.sum(),x.bombCuts.sum(),'scores with any',(x.wallsHit>0).sum(),(x.bombCuts>0).sum())
print('== A132 load index')
y['load']=y.nps*y.duration/60  # 1曲あたりの総ノーツ/分換算ではなく総ノーツ相当
y['notes_total']=y.notes
for c in ['notes','duration','nps','load']:
    print(c,'corr res',np.corrcoef(y[c],y.res)[0,1].round(3))
print(y.groupby(pd.cut(y.duration,[0,120,180,240,600]),observed=True).res.agg(['median','size']).round(2))
