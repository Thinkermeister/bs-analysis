"""0点カット(切れたノーツの中の精度点0)と、ミス・バッドカット(切れなかったノーツ)を年別に分けて数える。"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from common import *
a=rd('acc_dist'); w=rd('swing'); u=rd('underswing'); j=ss_with_map()
z=a[a.bin==0].assign(n0=lambda d:(d.fraction*d.total).round()).groupby('scoreId').n0.sum()
cut=a.drop_duplicates(['scoreId','hand']).groupby('scoreId').total.sum()
x=w[['scoreId','leftMiss','rightMiss','leftBadCuts','rightBadCuts']].merge(j[['scoreId','date','stars','status','mode']],on='scoreId')
x=x.join(z.rename('zero'),on='scoreId').join(cut.rename('cut'),on='scoreId')
x['miss']=x.leftMiss+x.rightMiss; x['bad']=x.leftBadCuts+x.rightBadCuts; x['all']=x.cut+x.miss+x.bad
def tab(d):
    g=d.groupby(d.date.dt.year)[['zero','miss','bad','all']].sum()
    g['0点/100ノーツ']=g.zero/g['all']*100; g['ミス/100']=g.miss/g['all']*100; g['バッド/100']=g.bad/g['all']*100; g['記録数']=d.groupby(d.date.dt.year).size()
    return g[['記録数','0点/100ノーツ','ミス/100','バッド/100']].round(2)
print('全記録'); print(tab(x))
for lo,hi in [(3,4),(4,5)]:
    print(f'SSランク★{lo}〜{hi}'); print(tab(x[(x.status=='RANKED')&x.stars.between(lo,hi)]))
