"""
Edições de cada livro por ano de publicação: a "vida" do livro ao longo da história.

Pergunta: os livros que continuam sendo lidos voltam a ser reeditados em
momentos históricos diferentes, enquanto os esquecidos têm um pico só?
O nº de edições lançadas em cada ano funciona como sinal de procura naquela
época (só se reedita o que alguém quer comprar).

Coleta única, fora da rotina diária: as datas das edições não mudam de um dia
para o outro. Lê processed/perfis_livros.csv, escolhe os livros que interessam
à análise e baixa, para cada obra (e para as obras agrupadas com ela), a lista
de edições da Open Library (/works/OL...W/editions.json).

Livros escolhidos:
- todos os que já foram sucesso no passado: publicados até ANO_CORTE e com
  edições acima da mediana da sua época (a "comparação justa": uns seguem
  vivos, outros sumiram);
- todos os clássicos vivos, esquecidos, redescobertos e fenômenos;
- os TOP_LEITORES livros mais lidos.

Grava:
    cache/edicoes/OL...W.json            respostas da API (permite retomar)
    processed/edicoes_por_ano.csv        id_livro, ano_edicao, idioma, edicoes
    processed/edicoes_resumo.csv         uma linha por livro: total, anos, picos

Uso (a partir da raiz do projeto):
    python -m booktrends.etapas.edicoes_por_ano
    python -m booktrends.etapas.edicoes_por_ano --limite 50     # teste rápido

Pode ser interrompido e rodado de novo: obras já baixadas vêm do cache.
"""

import argparse
import json
import logging
import re
import time
from collections import Counter

import pandas as pd

from booktrends.config import BASE_DIR, PAUSA_SEGUNDOS
from booktrends.extract.openlibrary import _get_json
from booktrends.load.csv_writer import salvar_csv
from booktrends.logging_setup import configurar_logging

logger = logging.getLogger(__name__)

ANO_CORTE = 1976          # "antigo" para a comparação justa
TOP_LEITORES = 300
LIMITE_POR_PAGINA = 1000  # máximo aceito pela API de edições
MAX_PAGINAS = 10          # até 10.000 edições por obra
ANO_MIN, ANO_MAX = 1450, 2026

CACHE_DIR = BASE_DIR / "cache" / "edicoes"
RE_ANO = re.compile(r"(?<!\d)(1[4-9]\d\d|20[0-2]\d)(?!\d)")


def ano_da_edicao(edicao):
    """Ano de publicação de uma edição (campo publish_date é texto livre: '1998', 'May 3, 2003', 'c1960')."""
    texto = str(edicao.get("publish_date") or "")
    anos = [int(a) for a in RE_ANO.findall(texto)]
    anos = [a for a in anos if ANO_MIN <= a <= ANO_MAX]
    return min(anos) if anos else None


def idiomas_da_edicao(edicao):
    return [str(l.get("key", "")).split("/")[-1] for l in edicao.get("languages") or []]


def baixar_edicoes(id_obra):
    """Edições de uma obra, do cache ou da API. Devolve lista de {ano, idiomas}."""
    caminho = CACHE_DIR / f"{id_obra}.json"
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))

    url = f"https://openlibrary.org/works/{id_obra}/editions.json"
    edicoes = []
    for pagina in range(MAX_PAGINAS):
        dados = _get_json(url, {"limit": LIMITE_POR_PAGINA, "offset": pagina * LIMITE_POR_PAGINA}, f"edições de {id_obra}")
        entradas = (dados or {}).get("entries") or []
        edicoes += [{"ano": ano_da_edicao(e), "idiomas": idiomas_da_edicao(e)} for e in entradas]
        if len(entradas) < LIMITE_POR_PAGINA:
            break
        time.sleep(PAUSA_SEGUNDOS)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(edicoes, ensure_ascii=False), encoding="utf-8")
    time.sleep(PAUSA_SEGUNDOS)
    return edicoes


def escolher_livros(perfis):
    """IDs dos livros da análise, com o motivo de cada um entrar."""
    antigos = (perfis["ano_publicacao"] <= ANO_CORTE) & (perfis["pct_edicoes_periodo"] >= 0.5)
    destaque = perfis["perfil"] != "Estável"
    top = perfis["id_livro"].isin(perfis.nlargest(TOP_LEITORES, "leitores")["id_livro"])
    escolhidos = perfis[antigos | destaque | top].copy()
    escolhidos["motivo"] = "top_leitores"
    escolhidos.loc[destaque[escolhidos.index], "motivo"] = "perfil"
    escolhidos.loc[antigos[escolhidos.index], "motivo"] = "sucesso_passado"
    logger.info(
        "Livros escolhidos: %d (sucesso no passado: %d, perfis de destaque: %d, top %d leitores: %d)",
        len(escolhidos), antigos.sum(), destaque.sum(), TOP_LEITORES, top.sum(),
    )
    return escolhidos


def obras_do_livro(linha):
    """O livro e as obras duplicadas agrupadas com ele no tratamento."""
    ids = [linha.id_livro]
    if isinstance(linha.ids_agrupados, str):
        ids += [i.strip() for i in linha.ids_agrupados.split(";")]
    return list(dict.fromkeys(i for i in ids if i.startswith("OL")))


def resumir(linhas_ano):
    """Uma linha por livro: total de edições datadas, primeira e última, década de pico e nº de 'ondas'."""
    resumo = []
    for id_livro, bloco in linhas_ano.groupby("id_livro"):
        por_ano = bloco.groupby("ano_edicao")["edicoes"].sum()
        por_decada = por_ano.groupby((por_ano.index // 10) * 10).sum()
        # onda = década com pelo menos o dobro da média das duas décadas anteriores
        media_antes = por_decada.shift(1).rolling(2, min_periods=1).mean()
        ondas = int(((por_decada >= 2 * media_antes) & (por_decada >= 5)).sum())
        resumo.append({
            "id_livro": id_livro,
            "edicoes_datadas": int(por_ano.sum()),
            "primeira_edicao": int(por_ano.index.min()),
            "ultima_edicao": int(por_ano.index.max()),
            "decada_pico": int(por_decada.idxmax()),
            "edicoes_pico": int(por_decada.max()),
            "edicoes_desde_2000": int(por_ano[por_ano.index >= 2000].sum()),
            "edicoes_desde_2015": int(por_ano[por_ano.index >= 2015].sum()),
            "ondas": ondas,
        })
    return pd.DataFrame(resumo)


def main(limite=None):
    entrada = BASE_DIR / "processed" / "perfis_livros.csv"
    if not entrada.exists():
        logger.error("Não encontrei %s. Rode 'python run_diario.py' primeiro.", entrada)
        return
    perfis = pd.read_csv(entrada, encoding="utf-8-sig", low_memory=False)
    livros = escolher_livros(perfis)
    if limite:
        livros = livros.head(limite)

    linhas = []
    inicio = time.time()
    for n, linha in enumerate(livros.itertuples(index=False), 1):
        contagem = Counter()
        for id_obra in obras_do_livro(linha):
            try:
                edicoes = baixar_edicoes(id_obra)
            except RuntimeError as erro:          # API fora do ar: segue e tenta de novo na próxima rodada
                logger.warning("%s: %s", id_obra, erro)
                continue
            for e in edicoes:
                if e["ano"]:
                    idioma = "por" if "por" in e["idiomas"] else (e["idiomas"][0] if e["idiomas"] else "")
                    contagem[(e["ano"], idioma)] += 1
        linhas += [{"id_livro": linha.id_livro, "ano_edicao": a, "idioma": i, "edicoes": c} for (a, i), c in contagem.items()]
        if n % 100 == 0:
            logger.info("%d de %d livros (%.0f min)", n, len(livros), (time.time() - inicio) / 60)

    tabela = pd.DataFrame(linhas, columns=["id_livro", "ano_edicao", "idioma", "edicoes"]).sort_values(["id_livro", "ano_edicao"])
    salvar_csv(tabela, BASE_DIR / "processed" / "edicoes_por_ano.csv")

    resumo = resumir(tabela).merge(
        livros[["id_livro", "titulo", "autor_principal", "ano_publicacao", "perfil", "leitores", "qtd_edicoes", "motivo"]],
        on="id_livro", how="right",
    )
    salvar_csv(resumo, BASE_DIR / "processed" / "edicoes_resumo.csv")
    datadas = resumo["edicoes_datadas"].fillna(0)
    logger.info(
        "Concluído: %d livros, %d com edições datadas; %.0f%% das edições contadas têm ano.",
        len(resumo), (datadas > 0).sum(), 100 * datadas.sum() / max(1, resumo["qtd_edicoes"].sum()),
    )


if __name__ == "__main__":
    configurar_logging()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--limite", type=int, help="só os N primeiros livros (teste)")
    main(parser.parse_args().limite)
