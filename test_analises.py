"""Testes isolados, sem acessar as séries da pesquisa."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
import pandas as pd
import curvas
import caracteristicas
import diagnosticos
import vazoes_sos


class Analises(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def gravar(self, nome, dados, decimal=","):
        destino = self.base / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(dados).to_csv(destino, sep=";", decimal=decimal, index=False)

    def test_modelos(self):
        h = np.linspace(2, 6, 25)
        s = 0.2 + 0.04 * np.sin(h * 6)
        q = 4 * (h - 1)**2 * np.sqrt(s)
        self.gravar("curva_chave/comparacao_filtros/demo/planilhas/demo_series_final.csv",
                    dict(cota_swot=h, S_modelo_m_km=s, vazao_observada=q, usada_ajuste_ambos=True), ".")
        curvas.executar(self.base, self.base)
        ajuste = pd.read_csv(self.base / "ajustes.csv").set_index("modelo")
        self.assertAlmostEqual(ajuste.loc["com_S", "c"], 0.5, places=5)
        self.assertLess(ajuste.loc["com_S", "rmse_m3s"], ajuste.loc["sem_S", "rmse_m3s"])

    def test_trecho_alternativo(self):
        x = [4, 2, 3, 1]
        self.gravar("discussao/etapa2_v2/metricas_estacoes.csv",
                    dict(estacao=["a", "b", "c", "a"], trecho=["original"]*3 + ["alternativo"],
                         area_km2=x, larg_sword=x, larg_obs=x, var_diaria_pct=x, razao_larguras=x,
                         NRMSE_amp_com=x, EAR_com=x))
        caracteristicas.executar(self.base, self.base)
        self.assertTrue(pd.read_csv(self.base/"correlacoes.csv").n.eq(3).all())

    def test_nadir_e_fases(self):
        self.gravar("discussao/etapa4/observacoes_por_passagem.csv",
                    dict(dist_min_km=[9, 10], cota_sinalizada=[True, False], trecho="original"))
        self.gravar("discussao/etapa5/pares_fase.csv",
                    dict(estacao="a", fase="seca", data=["a", "b"], erro_sem_S=[-2, 4], erro_com_S=[1, -1]))
        diagnosticos.executar(self.base, self.base)
        faixas = pd.read_csv(self.base/"nadir.csv").set_index("faixa")
        self.assertEqual(faixas.loc["< 10 km", "pct_sinalizadas"], 100)
        self.assertEqual(faixas.loc[">= 10 km", "pct_sinalizadas"], 0)
        self.assertEqual(pd.read_csv(self.base/"fases.csv").ERM_sem_S_pct.iloc[0], 3)

    def test_sos(self):
        q = np.arange(1., 10.)
        self.assertAlmostEqual(vazoes_sos.met(q, q)["NSE"], 1)
        self.assertIsNone(vazoes_sos.met(q[:3], q[:3]))
