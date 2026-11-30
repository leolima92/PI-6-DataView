import os, sys, json, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
SAIDA = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
os.makedirs('ed', exist_ok=True)
import exportar_livro as ex
r=lambda f: pd.read_csv(f, encoding='utf-8-sig', low_memory=False)
p=r('processed/perfis_corrigido.csv'); a=r('processed/livros_analise.csv'); s=r('processed/sobrevivencia_200.csv')
ex.DESTAQUES["Esquecido"]=["OL1088783W","OL362685W","OL1088888W"]
ex.DESTAQUES["Redescoberto / em alta"]=["OL2163649W","OL1833989W","OL46881W"]
d=ex.montar(p,a,s)
pr=p.set_index('id_livro')['perfil']
d['destaques']={k:[i for i in v if pr.get(i)==k] for k,v in d['destaques'].items()}
d['meta']['coletas']=40
open(SAIDA+'/dados.js','w',encoding='utf-8').write("// gerado por exportar_livro.py (base final 29/11, perfis corrigidos)\nwindow.DADOS = "+json.dumps(d,ensure_ascii=False,separators=(',',':'))+";\n")
lim=float(s.limiar_leitores.iloc[0])
p['pt']=p.tem_pt.astype(str).str.lower().eq('true')
pct={x.id_livro:[round(float(x.pct_edicoes_periodo),3),round(float(x.pct_leitores_periodo),3),int(x.pt)] for x in p.itertuples()}
hal=[]
for g in ["Ficção científica","Terror","Fantasia","Biografia","Mistério","Romance","História"]:
    b=p[p.genero_principal==g]; sm,cm=b[~b.pt],b[b.pt]
    hal.append(dict(genero=g,sem=round(float((sm.leitores>=lim).mean()),3),com=round(float((cm.leitores>=lim).mean()),3),n_sem=len(sm),n_com=len(cm)))
hal.sort(key=lambda h:h['sem']-h['com'])
rd=p[(p.perfil=='Redescoberto / em alta')&(p.id_livro!='OL239940W')].sort_values('ganho_janela',ascending=False).head(15)
ganhos=[dict(id=x.id_livro,de=int(x.leitores_13nov),para=int(x.leitores),ano=int(x.ano_publicacao),autor=x.autor_principal) for x in rd.itertuples()]
desc=a.drop_duplicates('id_livro').set_index('id_livro')['gb_descricao'].dropna()
def corta(z,n=160):
    z=re.sub(r'\s+',' ',re.sub('<[^>]+>','',str(z))).strip(); return z if len(z)<=n else z[:n].rsplit(' ',1)[0]+'…'
sin={i:corta(z) for i,z in desc.items() if i in pct}
rk_ed=pd.Series(p.qtd_edicoes.rank(ascending=False,method='min').astype(int).values,index=p.id_livro)
rk_le=pd.Series(p.leitores.rank(ascending=False,method='min').astype(int).values,index=p.id_livro)
mv=[dict(id=i,vendas=v,rk_ed=int(rk_ed[i]),rk_le=int(rk_le[i])) for i,v in [("OL503666W","mais de 500 milhões"),("OL8193465W","mais de 200 milhões"),("OL27448W","mais de 150 milhões"),("OL10263W","mais de 140 milhões")]]
modelo=dict(importancia=[["Avaliações",1.0256],["Gênero",0.1246],["Edições",0.1139],["Idade",0.0445],["Nota média",0.0234],["Edição em português",0.0110]],
            r2=[["Random Forest",0.5679],["Regressão linear",0.4719],["Random Forest sem avaliações",0.3557]], n=9364)
open(SAIDA+'/dados_extra.js','w',encoding='utf-8').write('window.EXTRA = '+json.dumps(dict(pct=pct,halteres=hal,ganhos=ganhos,sinopses=sin,mais_vendidos=mv,modelo=modelo),ensure_ascii=False,separators=(',',':'))+';\n')
print(d['meta']); print([(x['perfil'],x['livros'],x['mediana_leitores'],x['mediana_edicoes'],x['mediana_idade'],x['pct_leitores']) for x in d['resumo']])
print(mv); print([(g['id'],g['de'],g['para']) for g in ganhos]); print(hal)

# fichas: série completa de leitores dos 6 redescobertos que mais ganharam na janela
import glob
t=pd.read_csv('historico/livros_tratado.csv',usecols=['id_livro','data_coleta','leitores'],low_memory=False,encoding='utf-8-sig')
snaps=[r(f)[['id_livro','data_coleta','leitores']] for f in sorted(glob.glob('analise/*/perfis_*.csv'))]
hist=pd.concat([t]+snaps)
fich=[]
for g in ganhos[:6]:
    s_=hist[hist.id_livro==g['id']].groupby('data_coleta').leitores.max().sort_index()
    fich.append(dict(id=g['id'],autor=g['autor'],ano=g['ano'],serie=[[k,int(v)] for k,v in s_.items()]))
    print(g['id'], len(s_), s_.index[0], s_.iloc[0], s_.iloc[-1])
txt=open(SAIDA+'/dados_extra.js',encoding='utf-8').read()
e=json.loads(txt[len('window.EXTRA = '):-2]); e['fichas']=fich
open(SAIDA+'/dados_extra.js','w',encoding='utf-8').write('window.EXTRA = '+json.dumps(e,ensure_ascii=False,separators=(',',':'))+';\n')

# capítulo novo: ondas de reedição (participação de cada livro no catálogo de cada ano)
ed=pd.read_csv('processed/edicoes_por_ano.csv',encoding='utf-8-sig')
totano=ed.groupby('ano_edicao').edicoes.sum()
ONDAS={"OL1168083W":[[1984,"o ano do título"]],
       "OL468431W":[[2013,"filme com DiCaprio"],[2021,"domínio público nos EUA"]],
       "OL893414W":[[1965,"lançamento"],[1984,"filme de Lynch"]],
       "OL27482W":[[1966,"edições de bolso nos EUA"],[2001,"filmes do Senhor dos Anéis"],[2012,"filme"]],
       "OL10263W":[[2000,"centenário do autor"],[2015,"animação"]],
       "OL29983W":[[1994,"filme"],[2019,"filme de Greta Gerwig"]]}
ondas=[]
for i,ev in ONDAS.items():
    s=ed[ed.id_livro==i].groupby('ano_edicao').edicoes.sum().reindex(range(1950,2023),fill_value=0)
    sh=s/totano.reindex(s.index); sh=sh.rolling(3,center=True,min_periods=1).mean()
    idx=sh/sh[sh>0].median()
    ondas.append(dict(id=i,serie=[[int(a),round(float(v),2)] for a,v in idx.items()],eventos=ev,ano=int(p.set_index('id_livro').ano_publicacao[i])))
cmp_=pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comparacao.csv'))
volta=dict(sim=dict(n=int(cmp_.voltou.sum()),vivos=round(float(cmp_[cmp_.voltou].vivo.mean()),3)),
           nao=dict(n=int((~cmp_.voltou).sum()),vivos=round(float(cmp_[~cmp_.voltou].vivo.mean()),3)),
           total=len(cmp_), vivos=round(float(cmp_.vivo.mean()),3),
           frac2015=dict(vivos=round(float(cmp_[cmp_.vivo].frac2015.median()),3),mortos=round(float(cmp_[~cmp_.vivo].frac2015.median()),3)),
           razao=dict(vivos=round(float(cmp_[cmp_.vivo].razao_tarde.median()),3),mortos=round(float(cmp_[~cmp_.vivo].razao_tarde.median()),3)),
           edicoes_datadas=int(ed.edicoes.sum()), livros_ed=int(ed.id_livro.nunique()))
txt=open(SAIDA+'/dados_extra.js',encoding='utf-8').read()
e2=json.loads(txt[len('window.EXTRA = '):-2]); e2['ondas']=ondas; e2['volta']=volta
open(SAIDA+'/dados_extra.js','w',encoding='utf-8').write('window.EXTRA = '+json.dumps(e2,ensure_ascii=False,separators=(',',':'))+';\n')
print(volta)
for o in ondas:
    s=dict(o['serie']); print(o['id'], {a:s.get(a) for a,_ in o['eventos']}, max(o['serie'],key=lambda x:x[1]))

# reavaliação: só informações até 1999 (sem leitores de hoje), gêneros corrigidos à mão fora
rv=pd.read_csv('ed/reavaliacao.csv'); rv=rv[~rv.genero_principal.isin(['Ficção literária','Não ficção','Infantil'])]
rv['idi']=pd.cut(rv.idiomas_pre2000,[-1,1,4,100],labels=['1','2-4','5+'])
idi={k:dict(n=int(len(g)),vivos=round(float(g.vivo.mean()),3)) for k,g in rv.groupby('idi',observed=True)}
v1950=pd.read_csv('ed/reavaliacao.csv')
txt=open(SAIDA+'/dados_extra.js',encoding='utf-8').read()
e3=json.loads(txt[len('window.EXTRA = '):-2])
e3['reavaliacao']=dict(idiomas=idi, n=len(rv), vivos=round(float(rv.vivo.mean()),3),
    auc=dict(livro=0.53, circulacao=0.72), volta1999=dict(sim=0.452, nao=0.369, n=745, p=0.10), sensibilidade=json.load(open('ed/sensibilidade.json')))
open(SAIDA+'/dados_extra.js','w',encoding='utf-8').write('window.EXTRA = '+json.dumps(e3,ensure_ascii=False,separators=(',',':'))+';\n')
print(e3['reavaliacao'])
