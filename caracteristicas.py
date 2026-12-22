"""Relaciona o erro das curvas às características físicas e à dinâmica fluvial."""
import argparse
from pathlib import Path
import pandas as pd
from scipy.stats import spearmanr


def executar(base, saida):
    tabela = base / "discussao/etapa2_v2/metricas_estacoes.csv"
    dados = pd.read_csv(tabela, sep=";", decimal=",")
    # Usar o trecho alternativo quando houver, sem duplicar estações.
    alt = dados.loc[dados.trecho == "alternativo", "estacao"]
    selecao = dados.loc[~(dados.estacao.isin(alt) & dados.trecho.eq("original"))]
    if selecao.estacao.duplicated().any():
        raise ValueError("Mais de um trecho selecionado para a mesma estação")
    linhas = []
    for x in ["area_km2", "larg_sword", "larg_obs", "var_diaria_pct", "razao_larguras"]:
        for y in ["NRMSE_amp_com", "EAR_com"]:
            pares = selecao[[x, y]].dropna()
            rho, p = spearmanr(pares[x], pares[y])
            linhas.append(dict(x=x, y=y, n=len(pares), rho=rho, p=p))
    pd.DataFrame(linhas).to_csv(saida / "correlacoes.csv", index=False)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Diretório SWOT local")
    parser.add_argument("--saida", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    executar(args.base, args.saida)
