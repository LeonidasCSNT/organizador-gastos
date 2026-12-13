import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from gastos.__main__ import main
from gastos.leitura import ler_texto
from gastos.relatorio import montar, porcentagem, reais
from gastos.resumo import resumir


def relatorio(linhas, titulo="Gastos", categorias=None):
    lancamentos, erros = ler_texto("data;descricao;valor\n" + linhas)
    return montar(resumir(lancamentos, categorias or {}), erros, titulo)


class Formatos(unittest.TestCase):
    def test_reais(self):
        self.assertEqual([reais(v) for v in (0, 5, 123456789, -1230)], ["R$ 0,00", "R$ 0,05", "R$ 1.234.567,89", "-R$ 12,30"])

    def test_porcentagem_pequena_nao_vira_zero(self):
        self.assertEqual([porcentagem(1, 1000), porcentagem(500, 1000)], ["< 1%", "50%"])


class Pagina(unittest.TestCase):
    def test_textos_da_planilha_nao_viram_html(self):
        pagina = relatorio('05/01/2026;"<script>alert(1)</script> & $total";10,00\n', titulo="<b>Meus</b>")
        self.assertNotIn("<script>alert", pagina)
        self.assertNotIn("<b>Meus", pagina)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; $total", pagina)

    def test_mes_sem_gasto_aparece_zerado(self):
        pagina = relatorio("05/11/2025;Pão;1,00\n05/01/2026;Pão;1,00\n")
        self.assertIn("de novembro de 2025 a janeiro de 2026", pagina)
        self.assertIn("dezembro de 2025", pagina)

    def test_ano_digitado_errado_nao_cria_centenas_de_meses(self):
        self.assertLess(relatorio("05/01/2026;Pão;1,00\n05/01/2206;Pão;1,00\n").count("<tr"), 20)

    def test_sem_gastos_e_sem_erros(self):
        pagina = relatorio("")
        self.assertIn("Nenhum gasto encontrado", pagina)
        self.assertNotIn('class="faltou"', pagina)

    def test_nao_carrega_nada_de_fora(self):
        pagina = relatorio("05/01/2026;Pão;1,00\n")
        for trecho in ("http://", "https://", "src=", "@import", "url("):
            self.assertNotIn(trecho, pagina)


class Comando(unittest.TestCase):
    def rodar(self, *argumentos):
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = main([*map(str, argumentos), "--nao-abrir"])
        return codigo, saida.getvalue(), erro.getvalue()

    def test_salva_ao_lado_da_planilha(self):
        with tempfile.TemporaryDirectory() as pasta:
            planilha = Path(pasta) / "janeiro.csv"
            planilha.write_text("data;descricao;valor\n05/01/2026;Padaria;1.000,50\n", encoding="utf-8")
            codigo, saida, _ = self.rodar(planilha)
            self.assertEqual(codigo, 0)
            self.assertIn("Alimentação: R$ 1.000,50", saida)
            self.assertTrue((Path(pasta) / "janeiro-relatorio.html").exists())

    def test_erros_viram_mensagem(self):
        with tempfile.TemporaryDirectory() as pasta:
            planilha, categorias = Path(pasta) / "a.csv", Path(pasta) / "c.json"
            planilha.write_text("data;descricao;valor\n05/01/2026;Pão;1,00\n", encoding="utf-8")
            self.assertIn("Não encontrei", self.rodar(Path(pasta) / "nada.csv")[2])
            self.assertIn("por cima", self.rodar(planilha, "--saida", planilha)[2])
            for texto, mensagem in (('{"Casa": ["luz",]}', "linha 1"), ('{"Casa": "luz"}', "lista"), ("[]", "lista")):
                categorias.write_text(texto, encoding="utf-8")
                codigo, _, erro = self.rodar(planilha, "--categorias", categorias)
                self.assertEqual(codigo, 1)
                self.assertIn(mensagem, erro)
            self.assertTrue(planilha.read_text(encoding="utf-8").startswith("data;"))


if __name__ == "__main__":
    unittest.main()
