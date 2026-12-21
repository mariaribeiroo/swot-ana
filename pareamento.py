"""Amostra adaptada da compatibilização SWOT–ANA do TCC de Maria Ribeiro."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
UNIDADE_COTA_ANA = "cm"
FUSO_PAREAMENTO_POR_ESTACAO = {}
AUSENTES = [-999999999999.0]


def ler_swot(arquivo, estacao):
    bruto = pd.read_csv(arquivo, dtype=str, encoding='utf-8-sig')
    bruto.columns = bruto.columns.str.strip()
    obrigatorias = {'time_str','wse','slope','reach_id','wse_units','slope_units'}
    if bruto.columns.duplicated().any() or not obrigatorias.issubset(bruto.columns):
        raise ValueError(f'CSV SWOT inválido: {arquivo.name}')
    bruto['linha_csv_swot'] = np.arange(2,len(bruto)+2)
    t = pd.to_datetime(bruto.time_str,format='ISO8601',utc=True,errors='coerce')
    invalidas = bruto.loc[t.isna()].copy()
    d = bruto.loc[t.notna()].copy()
    t = t.loc[t.notna()]
    if d.empty: raise ValueError('SWOT sem horários válidos.')
    if d.reach_id.fillna('').str.strip().eq('').any() or d.reach_id.nunique()!=1:
        raise ValueError('Esperado um único reach_id válido por CSV.')
    if not d.wse_units.fillna("").str.strip().str.lower().eq('m').all():
        raise ValueError('Cota SWOT deve estar em m.')
    un = d.slope_units.fillna('').str.strip().str.lower()
    if not un.isin(['m/m','m/km']).all(): raise ValueError('Unidade slope desconhecida.')
    fuso = FUSO_PAREAMENTO_POR_ESTACAO.get(estacao,'UTC')
    for c in ['wse','slope']:
        d[c] = pd.to_numeric(d[c],errors='coerce').replace(AUSENTES,np.nan)
        d[c] = d[c].where(np.isfinite(d[c]),np.nan)
    resultado = pd.DataFrame({
        'data':t.dt.tz_convert(fuso).dt.normalize().dt.tz_localize(None),
        'cota_swot':d.wse, 'declividade':d.slope*un.map({'m/m':1000.,'m/km':1.}),
        'data_hora_swot_utc':t.dt.tz_localize(None),
        'linha_csv_swot':d.linha_csv_swot, 'reach_id':d.reach_id,
        'orig_river_name':d.river_name if 'river_name' in d else '',
        'fuso_dia_swot':fuso,
        'fuso_diario_ana_confirmado':estacao in FUSO_PAREAMENTO_POR_ESTACAO,
    })
    resultado['id_observacao'] = arquivo.name+':linha_'+resultado.linha_csv_swot.astype(str)
    return resultado.sort_values(['data_hora_swot_utc','linha_csv_swot'],kind='stable').reset_index(drop=True), invalidas


def associar(swot,cota,vazao):
    d = swot.merge(cota,on='data',how='left',validate='many_to_one',sort=False)
    d = d.merge(vazao,on='data',how='left',validate='many_to_one',sort=False)
    d['cota_ana_cm'] = d.cota if UNIDADE_COTA_ANA=='cm' else d.cota*100
    d['cota_observada'] = d.cota/100 if UNIDADE_COTA_ANA=='cm' else d.cota
    d['vazao_observada'] = d.vazao
    d['data_ana_cota'] = d.data.where(d.cota.notna())
    d['data_ana_vazao'] = d.data.where(d.vazao.notna())
    d['tem_cota_ana'] = d.cota.notna()
    d['tem_vazao_ana'] = d.vazao.notna()
    d['par_cota_disponivel'] = d.cota_swot.notna() & d.tem_cota_ana
    d['par_para_modelo_sem_declividade'] = d.cota_swot.notna() & d.tem_vazao_ana
    # Somente disponibilidade; o sinal e a adequação de S ao modelo serão
    # definidos no ajuste. Não usa módulo nem impõe limiar de declividade.
    d['par_comum_disponivel'] = d.par_para_modelo_sem_declividade & d.declividade.notna()
    d = d.drop(columns=['cota','vazao'])
    assert len(d)==len(swot)
    assert d.id_observacao.tolist()==swot.id_observacao.tolist()
    assert np.allclose(d.cota_swot,swot.cota_swot,equal_nan=True)
    assert np.allclose(d.declividade,swot.declividade,equal_nan=True)
    return d


def executar(swot_csv, ana_csv, saida):
    """Combina uma estação diária com um único trecho já selecionado."""
    swot, rejeitadas = ler_swot(Path(swot_csv), "exemplo")
    ana = pd.read_csv(ana_csv, usecols=["data", "cota_cm", "vazao_m3s"])
    ana["data"] = pd.to_datetime(ana["data"], format="%Y-%m-%d")
    if ana.data.isna().any() or ana.data.duplicated().any():
        raise ValueError("A ANA deve ter uma data válida e única por dia.")
    for coluna in ["cota_cm", "vazao_m3s"]:
        serie = pd.to_numeric(ana[coluna], errors="raise").replace(AUSENTES, np.nan)
        if np.isinf(serie).any():
            raise ValueError(f"Valor infinito em {coluna}")
        ana[coluna] = serie
    cota = ana[["data", "cota_cm"]].rename(columns={"cota_cm": "cota"})
    vazao = ana[["data", "vazao_m3s"]].rename(columns={"vazao_m3s": "vazao"})
    pares = associar(swot, cota, vazao)
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    pares.to_csv(saida / "pares.csv", index=False)
    rejeitadas.to_csv(saida / "horarios_invalidos.csv", index=False)
    print(f"{len(pares)} observações datadas, {pares.par_comum_disponivel.sum()} "
          f"pares comuns. Horários inválidos: {len(rejeitadas)}.")
    return pares


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--swot", type=Path, default=BASE / "dados/swot.csv")
    cli.add_argument("--ana", type=Path, default=BASE / "dados/ana.csv")
    cli.add_argument("--saida", type=Path, default=BASE / "resultados")
    args = cli.parse_args()
    executar(args.swot, args.ana, args.saida)

