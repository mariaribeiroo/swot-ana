"""Compara estimativas de vazão SWOT L4 SoS e curvas locais à referência diária ANA."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

NOMES = {"assis_brasil": "Assis Brasil", "boavista": "Boa Vista", "brasileia": "Brasiléia", "caracarai": "Caracaraí",
         "feijo": "Feijó", "floriano_peixoto": "Floriano Peixoto", "humaita": "Humaitá", "manoel_urbano": "Manoel Urbano",
         "obidos": "Óbidos", "portowalter": "Porto Walter", "riobranco": "Rio Branco", "xapuri": "Xapuri"}
ALGS = {"sos_consensus_q": "Consenso SoS", "sos_metroman_q": "MetroMan", "sos_momma_q": "MOMMA",
        "sos_sic4dvar_q": "SIC4DVar", "sos_hivdi_q": "HiVDI", "sos_sad_q": "SAD", "sos_neobam_q": "neoBAM"}


def met(q, e):
    ok = np.isfinite(q) & np.isfinite(e)
    q, e = q[ok], e[ok]
    if len(q) < 5 or np.ptp(q) == 0 or (q <= 0).any():
        return None
    r = e - q
    return dict(n=len(q), NSE=1 - (r ** 2).sum() / ((q - q.mean()) ** 2).sum(), PBIAS=100 * (q - e).sum() / q.sum(),
                NRMSE=100 * np.sqrt((r ** 2).mean()) / (q.max() - q.min()), ERM=100 * np.median(np.abs(r) / q),
                razao_mediana=np.median(e / q))



def executar(base, saida):
    SOS = base / "curva_chave/comparacao_vazoes_SWOT_SoS"
    CF = base / "curva_chave/comparacao_filtros"
    linhas = []
    for est, nome in NOMES.items():
        f = SOS / est / "planilhas" / f"{est}_vazoes_nasa.csv"
        if not f.exists():
            continue
        n = pd.read_csv(f, sep=";", encoding="utf-8-sig")
        n["data"] = pd.to_datetime(n["time_str"].str[:10], errors="coerce")
        ana = pd.read_csv(CF / est / "planilhas" / f"{est}_ana_diaria_final.csv", sep=";", encoding="utf-8-sig")
        ana["data"] = pd.to_datetime(ana["data"].str[:10])
        if "excluida_manualmente" in ana:
            ana = ana[ana["excluida_manualmente"] != True]  # noqa: E712
        ana = ana.set_index("data")["vazao"]
        n["Q_ANA"] = n["data"].map(ana)
        for c, rot in ALGS.items():
            if c not in n:
                continue
            v = pd.to_numeric(n[c], errors="coerce")
            v = v.where((v > 0) & (v < 1e9))
            m = met(n["Q_ANA"].to_numpy(float), v.to_numpy(float))
            if m:
                linhas.append(dict(estacao=nome, fonte=rot, **m))
        s = pd.read_csv(CF / est / "planilhas" / f"{est}_series_final.csv", sep=";", encoding="utf-8-sig")
        s = s[s["usada_ajuste_ambos"] == True]  # noqa: E712
        m = met(s["vazao_observada"].to_numpy(float), s["q_com_S"].to_numpy(float))
        if m: linhas.append(dict(estacao=nome, fonte="Curva com declividade (este trabalho)", **m))
    if not linhas: raise FileNotFoundError("Nenhum par SoS disponível")
    T = pd.DataFrame(linhas)
    T.to_csv(saida / "metricas_algoritmos.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
    R = T.groupby("fonte").agg(estacoes=("estacao", "nunique"), pares=("n", "sum"), NSE_mediano=("NSE", "median"),
                               NSE_positivo=("NSE", lambda x: int((x > 0).sum())), PBIAS_mediano=("PBIAS", "median"),
                               PBIAS_abs_mediano=("PBIAS", lambda x: np.median(np.abs(x))), NRMSE_mediano=("NRMSE", "median"),
                               ERM_mediano=("ERM", "median"), razao_mediana=("razao_mediana", "median"))
    R.to_csv(saida / "resumo_algoritmos.csv", sep=";", decimal=",", encoding="utf-8-sig")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Diretório SWOT local")
    parser.add_argument("--saida", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    executar(args.base, args.saida)
