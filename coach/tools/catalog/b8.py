"""A124: ★3の特徴量表(11/25)で、精度を★+配置の特徴で説明し、残差で「取り直せば届きそう」と「配置が課題」を分ける。"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from common import *
f=pd.read_csv(os.path.join(os.path.dirname(__file__),'../../data/ss_star3_map_features_20261125.csv'))
f=f[f.fc==True].copy(); print('★3 FC maps',len(f))
cols=['ss_stars','nps','njs','cross','frev','fast','bup','sbsc','outward_horiz_pairs']
d=f.dropna(subset=cols+['best_acc']).copy(); X=np.c_[np.ones(len(d)),d[cols].values]; bcoef=np.linalg.lstsq(X,d.best_acc.values,rcond=None)[0]
d['pred']=X@bcoef; d['res']=d.best_acc-d.pred; r2=1-(d.res**2).sum()/((d.best_acc-d.best_acc.mean())**2).sum()
print('R2',round(r2,3)); print(dict(zip(['const']+cols,np.round(bcoef,3))))
sd=d[cols].std(); print('per SD', (pd.Series(bcoef[1:],index=cols)*sd).round(3).to_dict())
u=d[~d.reached].copy()
u['kind']=np.where(u.pred>=u.target,'取り直し候補(特徴からは届く見込み)','配置が課題(特徴から見て届きにくい)')
print(u.kind.value_counts())
out=u.sort_values(['kind','res'])[['song','mapper','difficulty','ss_stars','best_acc','target','pred','res','kind','nps','cross','frev','outward_horiz_pairs']].round(3)
out.to_csv(os.path.join(os.path.dirname(__file__),'../../data/ss_star3_practice_split_20261207.csv'),index=False)
print(out.head(12).to_string())
