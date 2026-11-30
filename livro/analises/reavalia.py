import os; os.makedirs('ed', exist_ok=True)
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from scipy.stats import chi2_contingency
pd.set_option('display.width',200)
e=pd.read_csv('processed/edicoes_por_ano.csv',encoding='utf-8-sig'); r=pd.read_csv('processed/edicoes_resumo.csv',encoding='utf-8-sig')
p=pd.read_csv('processed/perfis_corrigido.csv',encoding='utf-8-sig',low_memory=False).set_index('id_livro')
a=pd.read_csv('processed/livros_analise.csv',encoding='utf-8-sig',low_memory=False).drop_duplicates('id_livro').set_index('id_livro')
tot=e.groupby('ano_edicao').edicoes.sum()
b=r[r.motivo=='sucesso_passado'][['id_livro']].copy()
b=b.join(p[['ano_publicacao','genero_principal','nota_media','leitores','autor_principal']],on='id_livro')
b['paginas']=b.id_livro.map(a.paginas)
b['vivo']=(b.leitores>=200).astype(int)
na=p.groupby('autor_principal').size(); b['autor_prolifico']=(b.autor_principal.map(na)>=3).astype(int)
pre=e[e.ano_edicao<=1999]
sh=pre.groupby(['id_livro','ano_edicao']).edicoes.sum().unstack(fill_value=0); sh=sh.div(tot.reindex(sh.columns),axis=1)
rows=[]
for x in b.itertuples():
    ano=int(x.ano_publicacao); d=pre[pre.id_livro==x.id_livro]
    langs=set(d.idioma.dropna()); 
    row=sh.loc[x.id_livro] if x.id_livro in sh.index else None
    cedo=row[(row.index>=ano)&(row.index<ano+30)].mean() if row is not None else np.nan
    tarde=row[(row.index>=ano+30)].mean() if row is not None else np.nan
    rows.append(dict(id_livro=x.id_livro, pt_pre2000=int('por' in langs), idiomas_pre2000=len(langs-{''}),
        ed_pre2000=int(d.edicoes.sum()), revival=np.log((tarde+1e-9)/(cedo+1e-9)) if cedo and cedo>0 and tarde>0 else np.nan))
b=b.merge(pd.DataFrame(rows),on='id_livro')
b['tem_tarde']=b.ano_publicacao<=1969   # precisa de 30 anos antes de 2000
print('n',len(b),'vivos',b.vivo.mean().round(3))
# univariadas
for c in ['pt_pre2000','autor_prolifico']:
    t=b.groupby(c).vivo.agg(['mean','size']); print(c,t.round(3).to_dict('index'),'p=%.2g'%chi2_contingency(pd.crosstab(b[c],b.vivo))[1])
b['idiomas_cat']=pd.cut(b.idiomas_pre2000,[-1,0,1,2,4,100],labels=['0','1','2','3-4','5+'])
print(b.groupby('idiomas_cat',observed=True).vivo.agg(['mean','size']).round(3))
for c in ['nota_media','paginas']:
    print(c, b.groupby('vivo')[c].median().to_dict())
print(b.groupby('genero_principal').vivo.agg(['mean','size']).round(2).sort_values('mean').to_dict('index'))
# modelo logístico com informações só até 1999 (sem leitores, avaliações, edições recentes)
m=b[b.tem_tarde].dropna(subset=['revival']).copy()
m['paginas']=m.paginas.fillna(m.paginas.median()); m['nota_media']=m.nota_media.fillna(m.nota_media.median())
m['log_ed']=np.log1p(m.ed_pre2000)
X_traco=['nota_media','paginas']; X_circ=['revival','idiomas_pre2000','pt_pre2000','log_ed']
gen=pd.get_dummies(m.genero_principal,prefix='g',drop_first=True).astype(int)
cv=StratifiedKFold(5,shuffle=True,random_state=42)
def auc(cols, extra=None):
    X=m[cols].copy()
    if extra is not None: X=pd.concat([X,extra],axis=1)
    X=StandardScaler().fit_transform(X)
    return cross_val_score(LogisticRegression(max_iter=2000),X,m.vivo,cv=cv,scoring='roc_auc').mean()
print('n modelo',len(m),'vivos',m.vivo.mean().round(3))
print('AUC só traços do livro (nota, páginas, gênero):',round(auc(X_traco,gen),3))
print('AUC só circulação até 1999 (volta, idiomas, pt, edições):',round(auc(X_circ),3))
print('AUC tudo:',round(auc(X_traco+X_circ,gen),3))
Xs=pd.concat([m[X_traco+X_circ],gen],axis=1); sc=StandardScaler().fit(Xs)
lr=LogisticRegression(max_iter=2000).fit(sc.transform(Xs),m.vivo)
coef=pd.Series(lr.coef_[0],index=Xs.columns).sort_values(); print('odds ratio por 1 desvio-padrão:'); print(np.exp(coef).round(2).to_string())
b.to_csv('ed/reavaliacao.csv',index=False)
