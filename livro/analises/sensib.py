import os; os.makedirs('ed', exist_ok=True)
import pandas as pd, numpy as np, json
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from scipy.stats import chi2_contingency
b0=pd.read_csv('ed/reavaliacao.csv')
p=pd.read_csv('processed/perfis_corrigido.csv',encoding='utf-8-sig',low_memory=False).set_index('id_livro')
# teste "voltou até 1999" (publicados até 1950) — reaproveita cálculo
e=pd.read_csv('processed/edicoes_por_ano.csv',encoding='utf-8-sig'); tot=e.groupby('ano_edicao').edicoes.sum()
pre=e[e.ano_edicao<=1999]; sh=pre.groupby(['id_livro','ano_edicao']).edicoes.sum().unstack(fill_value=0); sh=sh.div(tot.reindex(sh.columns),axis=1)
v=b0[b0.ano_publicacao<=1950].copy(); rz=[]
for x in v.itertuples():
    if x.id_livro not in sh.index: rz.append(np.nan); continue
    row=sh.loc[x.id_livro]; a=int(x.ano_publicacao)
    c=row[(row.index>=a)&(row.index<a+30)].mean(); t=row[(row.index>=a+30)].mean()
    rz.append(t/c if c>0 else np.nan)
v['rz']=rz; v=v.dropna(subset=['rz']); v['voltou']=v.rz>=1
out=[]
cv=StratifiedKFold(5,shuffle=True,random_state=42)
for lim in [100,200,300]:
    b=b0.copy(); b['vivo']=(b.leitores>=lim).astype(int)
    tot1438=round(b.vivo.mean(),3)
    bb=b[~b.genero_principal.isin(['Ficção literária','Não ficção','Infantil'])].copy()
    bb['idi']=pd.cut(bb.idiomas_pre2000,[-1,1,4,100],labels=['1','2-4','5+'])
    idi=bb.groupby('idi',observed=True).vivo.mean().round(3).to_dict()
    vv=v.copy(); vv['vivo']=(vv.leitores>=lim).astype(int); vv=vv[~vv.genero_principal.isin(['Ficção literária','Não ficção','Infantil'])]
    vs=vv.groupby('voltou').vivo.mean().round(3).to_dict(); pv=chi2_contingency(pd.crosstab(vv.voltou,vv.vivo))[1]
    m=bb[bb.tem_tarde].dropna(subset=['revival']).copy()
    m['paginas']=m.paginas.fillna(m.paginas.median()); m['nota_media']=m.nota_media.fillna(m.nota_media.median()); m['log_ed']=np.log1p(m.ed_pre2000)
    gen=pd.get_dummies(m.genero_principal,drop_first=True).astype(int)
    au=lambda X: cross_val_score(LogisticRegression(max_iter=2000),StandardScaler().fit_transform(X),m.vivo,cv=cv,scoring='roc_auc').mean()
    a_l=au(pd.concat([m[['nota_media','paginas']],gen],axis=1)); a_c=au(m[['revival','idiomas_pre2000','log_ed']])
    out.append(dict(limiar=lim, vivos_1438=tot1438, idi1=idi['1'], idi24=idi['2-4'], idi5=idi['5+'], voltou=vs[True], nao_voltou=vs[False], p_volta=float(pv), auc_livro=round(a_l,2), auc_circ=round(a_c,2), base_pct=round(float((p.leitores>=lim).mean()),3)))
print(pd.DataFrame(out).to_string())
json.dump(out,open('ed/sensibilidade.json','w'))
print('n modelo',len(m), 'n 1950', len(vv))
