# Livros que desafiam o tempo

Livro de dados interativo do Book Trends, com a base final da coleta (03/09 a 29/11/2026).

## Abrir o livro

**Online:** https://leolima92.github.io/PI-6-DataView/

O site é publicado sozinho pelo GitHub Actions (`.github/workflows/livro-pages.yml`) a cada push na `main` que mexa em `livro/`.

**Sem internet:** o livro é estático. O `index.html` lê os dados de `dados.js` e `dados_extra.js`, que ficam na mesma pasta.

- **Jeito mais simples:** dê dois cliques em `livro/index.html`.
- **Pelo terminal:**

  ```
  cd livro
  python -m http.server 8000
  ```

  Depois abra http://localhost:8000 no navegador.

Para virar as páginas, use as setas ← → ou a barra de espaço. As fontes vêm do Google Fonts; sem internet, o livro abre com uma fonte serifada parecida.

## Regenerar os dados (só se a base mudar)

A coleta terminou e os `.js` já estão prontos, então este passo não é necessário para apresentar.

Rode os comandos a partir da pasta de dados (`BASE_DIR`, a pasta `book-trends` do Drive), na ordem abaixo:

```
cd "G:\Meu Drive\book-trends"
set REPO=C:\caminho\do\PI-6-DataView

python -m booktrends.etapas.edicoes_por_ano      # (na raiz do repo, uma vez só) gera processed/edicoes_por_ano.csv
python %REPO%\livro\analises\reclass.py          # perfis corrigidos e curva com limiar fixo de 200
python %REPO%\livro\analises\reavalia.py         # variáveis só até 1999 (ed/reavaliacao.csv)
python %REPO%\livro\analises\sensib.py           # sensibilidade com 100/200/300 (ed/sensibilidade.json)
python %REPO%\livro\analises\build.py            # escreve livro/dados.js e livro/dados_extra.js
```

O modelo da Yasmin (cap. VIII) está em `notebooks/10_modelo_longevidade.ipynb`. Os valores de R² e de importância desse modelo estão copiados em `build.py`, assim como os AUC e o teste de reedição do cap. VI. Se a base mudar, rode o notebook de novo e atualize esses números.

## O que cada script faz

| Script | Função |
|---|---|
| `reclass.py` | Recalcula Redescoberto com a mesma janela para todos (13/11 → 29/11, 50+ leitores no início, mesmo agrupamento de edições) e a sobrevivência com limiar fixo de 200 leitores |
| `reavalia.py` | Monta as variáveis históricas (idiomas, edições e retornos até 1999) dos livros de sucesso no passado |
| `sensib.py` | Repete os testes com 100, 200 e 300 leitores (Tabela D) |
| `exportar_livro.py` | Resumo por perfil, destaques e pontos do gráfico de dispersão |
| `build.py` | Junta tudo nos dois arquivos de dados do livro |
| `comparacao.csv` | Livros reeditados no passado × vivos hoje (cap. VI, base do “Quem circula, fica”) |
