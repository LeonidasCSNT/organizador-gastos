import tempfile
import unittest
from pathlib import Path

from gastos.caderno import Caderno
from gastos.gerar import gerar
from gastos.leitura import PlanilhaInvalida, ler_texto
from gastos.resumo import resumir


class Anotacoes(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / "nova pasta" / "meus-gastos.csv"

    def test_gastos_continuam_depois_de_fechar(self):
        caderno = Caderno(self.caminho)
        caderno.adicionar("Lazer", '  Pão; "doce"\n e café ', "1.234,56", "05/01/2026")
        caderno.adicionar("Outros", "=1+1", "0,05", "06/01/2026")
        self.assertEqual(Caderno(self.caminho).gastos, caderno.gastos)
        self.assertEqual(caderno.gastos[0].descricao, 'Pão; "doce" e café')
        caderno.remover(0)
        self.assertEqual([gasto.descricao for gasto in Caderno(self.caminho).gastos], ["=1+1"])

    def test_campos_errados_explicam_e_nao_salvam(self):
        caderno = Caderno(self.caminho)
        for campos, mensagem in (
            (("Lazer", " ", "10", "05/01/2026"), "gasto"),
            (("Lazer", "Cinema", "dez", "05/01/2026"), "valor"),
            (("Lazer", "Cinema", "0", "05/01/2026"), "valor"),
            (("Lazer", "Cinema", "-10", "05/01/2026"), "valor"),
            (("Lazer", "Cinema", "10", "31/02/2026"), "data"),
        ):
            with self.assertRaisesRegex(ValueError, mensagem):
                caderno.adicionar(*campos)
        self.assertEqual(caderno.gastos, [])
        self.assertFalse(self.caminho.exists())

    def test_relatorio_usa_a_categoria_escolhida(self):
        caderno = Caderno(self.caminho)
        caderno.adicionar("Lazer", "Supermercado", "10", "05/01/2026")
        resumo, erros, _ = gerar(self.caminho)
        self.assertEqual((resumo.por_categoria, erros), ([("Lazer", 1000)], []))

    def test_arquivo_com_linha_ruim_nao_e_sobrescrito(self):
        self.caminho.parent.mkdir()
        self.caminho.write_text("data;descricao;valor\n99/99/2026;Pão;1,00\n", encoding="utf-8")
        with self.assertRaisesRegex(PlanilhaInvalida, "linha 2"):
            Caderno(self.caminho)


class ColunaDeCategoria(unittest.TestCase):
    def test_planilha_pode_trazer_a_categoria(self):
        texto = "data;descricao;valor;categoria\n05/01/2026;Luz;1,00;casa\n05/01/2026;Luz;1,00;\n05/01/2026;Luz;1,00\n"
        lancamentos, erros = ler_texto(texto)
        resumo = resumir(lancamentos, {"Casa": [], "Contas": ["luz"]})
        self.assertEqual(erros, [])
        self.assertEqual([gasto.categoria for gasto in resumo.gastos], ["Casa", "Contas", "Contas"])


if __name__ == "__main__":
    unittest.main()
