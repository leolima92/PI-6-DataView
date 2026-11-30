import os, sys, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from booktrends.etapas import perfis as P, sobrevivencia as S
r=lambda f: pd.read_csv(f,encoding='utf-8-sig',low_memory=False)
p=r('processed/perfis_livros.csv'); a=r('analise/2026-11/perfis_2026-11-13.csv').set_index('id_livro')
antes=p.perfil.copy()
p['leitores_13nov']=p.id_livro.map(a.leitores); ids13=p.id_livro.map(a.ids_agrupados)
ok=p.leitores_13nov.notna()&(ids13==p.ids_agrupados)&(p.leitores_13nov>=50)
p['ganho_janela']=(p.leitores-p.leitores_13nov).where(ok)
p['crescimento_janela']=(p.ganho_janela/(p.leitores_13nov+5)*100).where(ok)
ano=p.ano_publicacao; pl,pe=p.pct_leitores_periodo,p.pct_edicoes_periodo
lim=p.crescimento_janela.quantile(P.PCT_EM_ALTA)
em_alta=(p.crescimento_janela>=lim)&(p.ganho_janela>=P.MIN_GANHO)
p['perfil']='Estável'
for nome,m in [("Fenômeno recente",(ano>=P.ANO_RECENTE)&(pl>=P.PCT_FENOMENO)),("Redescoberto / em alta",(ano<=P.ANO_ANTIGO)&em_alta),
  ("Esquecido",(ano<=P.ANO_ANTIGO)&(pe>=P.PCT_ESQUECIDO_EDICOES)&(pl<=P.PCT_BAIXO)),("Clássico vivo",(ano<=P.ANO_CLASSICO)&(pe>=P.PCT_ALTO)&(pl>=P.PCT_ALTO))]:
    p.loc[m,'perfil']=nome
print('livros',len(p),'| comparáveis na janela 13/11-29/11:',ok.sum(),'| limiar em alta: +%.1f%%'%lim)
print(p.perfil.value_counts().to_string()); print(pd.crosstab(antes,p.perfil).to_string())
p.to_csv('processed/perfis_corrigido.csv',index=False,encoding='utf-8-sig')
t=S.calcular(p,200); t.to_csv('processed/sobrevivencia_200.csv',index=False,encoding='utf-8-sig')
rd=p[p.perfil=='Redescoberto / em alta']
print(rd.sort_values('crescimento_janela',ascending=False).head(10)[['id_livro','titulo_exibicao','autor_principal','ano_publicacao','leitores_13nov','leitores','crescimento_janela']].to_string())
print(rd.sort_values('leitores',ascending=False).head(10)[['id_livro','titulo_exibicao','autor_principal','ano_publicacao','leitores_13nov','leitores','crescimento_janela']].to_string())
