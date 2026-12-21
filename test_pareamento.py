from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import pandas as pd
from pareamento import BASE, executar


class TestPareamento(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.out = Path(pasta.name)
        self.swot = BASE / "dados/swot.csv"
        self.ana = BASE / "dados/ana.csv"

    def test_pares_e_unidades(self):
        p = executar(self.swot, self.ana, self.out)
        self.assertAlmostEqual(p.cota_observada.iloc[0], 3.1)
        self.assertAlmostEqual(p.declividade.iloc[0], 0.02)
        self.assertAlmostEqual(p.declividade.iloc[1], 0.025)
        self.assertEqual(p.par_comum_disponivel.tolist(), [True, True, False, False])
        self.assertEqual(p.par_para_modelo_sem_declividade.sum(), 3)
        self.assertEqual(len(pd.read_csv(self.out / "horarios_invalidos.csv")), 1)

    def test_data_repetida(self):
        f = self.out / "repetida.csv"
        f.write_text(self.ana.read_text() + "2025-01-01,310,580\n")
        with self.assertRaisesRegex(ValueError, "única"):
            executar(self.swot, f, self.out)

    def test_unidade_incorreta(self):
        f = self.out / "unidade.csv"
        f.write_text(self.swot.read_text().replace("m/km", "graus"))
        with self.assertRaisesRegex(ValueError, "Unidade"):
            executar(f, self.ana, self.out)
