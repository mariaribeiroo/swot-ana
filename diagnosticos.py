"""Resume sinalizações de cota por distância ao nadir e erros por fase hidrológica."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd


def executar(base, saida):
    pasta = base / "discussao"
    obs = pd.read_csv(pasta / "etapa4/observacoes_por_passagem.csv", sep=";", decimal=",")
    obs = obs.dropna(subset=["dist_min_km", "cota_sinalizada"]).copy()
    obs["faixa"] = np.where(obs.dist_min_km < 10, "< 10 km", ">= 10 km")
    grupos = obs.groupby(["trecho", "faixa"]).cota_sinalizada
    resumo = grupos.agg(n_obs="size", n_sinalizadas="sum")
    resumo["pct_sinalizadas"] = 100 * resumo.n_sinalizadas / resumo.n_obs
    resumo.to_csv(saida / "nadir.csv")

    # Preserva a classificação hidrológica da série diária feita antes do pareamento.
    pares = pd.read_csv(pasta / "etapa5/pares_fase.csv", sep=";", decimal=",")
    erros = pares.groupby(["estacao", "fase"]).agg(
        n=("data", "size"),
        ERM_sem_S_pct=("erro_sem_S", lambda x: x.abs().median()),
        ERM_com_S_pct=("erro_com_S", lambda x: x.abs().median()),
        vies_sem_S_pct=("erro_sem_S", "median"))
    erros.to_csv(saida / "fases.csv")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Diretório SWOT local")
    parser.add_argument("--saida", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    executar(args.base, args.saida)
