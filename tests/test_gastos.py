import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from gastos.leitura import PlanilhaInvalida, ler_centavos, ler_data, ler_planilha, ler_texto
from gastos.resumo import SEM_CATEGORIA, categorizar, resumir

PASTA = Path(__file__).resolve().parent.parent
CATEGORIAS = {"Alimentação": ["mercado", "padaria"], "Transporte": ["99", "uber"], "Lazer": ["mercado de pulgas"]}


class Leitura(unittest.TestCase):
    def test_valores_em_varios_formatos(self):
        casos = {
            "12,30": 1230, "1.234,56": 123456, "R$ 1.234,56": 123456, "1234.56": 123456, "1,234.56": 123456,
            "1.234": 123400, "50": 5000, "7,5": 750, "-12,30": -1230, "R$ -12,30": -1230, "(12,30)": -1230,
        }
        for texto, esperado in casos.items():
            with self.subTest(texto):
                self.assertEqual(ler_centavos(texto), esperado)

    def test_valores_invalidos(self):
        for texto in ("", "oitenta", "1,2,3", "12,345,6", "-", "1.2.3"):
            with self.subTest(texto), self.assertRaises(ValueError):
                ler_centavos(texto)

    def test_datas(self):
        for texto in ("05/01/2026", "05/01/26", "2026-01-05", "05-01-2026"):
            with self.subTest(texto):
                self.assertEqual(ler_data(texto), date(2026, 1, 5))
        with self.assertRaises(ValueError):
            ler_data("31/02/2026")

    def test_aceita_virgula_aspas_e_colunas_em_outra_ordem(self):
        lancamentos, erros = ler_texto('Valor,Histórico,Data\n"1.234,56","Mercado, centro",05/01/2026\n')
        self.assertEqual(erros, [])
        self.assertEqual((lancamentos[0].centavos, lancamentos[0].descricao), (123456, "Mercado, centro"))

    def test_linha_ruim_nao_derruba_as_outras(self):
        lancamentos, erros = ler_texto("data;descricao;valor\n05/01/2026;Padaria;10,00\n\n06/01/2026;Uber;abc\n07/01/2026\n")
        self.assertEqual(len(lancamentos), 1)
        self.assertEqual([erro.numero for erro in erros], [4, 5])

    def test_planilha_sem_colunas_ou_vazia(self):
        for texto in ("", "\n\n", "nome;preco\nPão;1,00\n"):
            with self.subTest(texto), self.assertRaises(PlanilhaInvalida):
                ler_texto(texto)

    def test_arquivos(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "gastos.csv"
            for codificacao in ("utf-8", "utf-8-sig", "cp1252"):
                arquivo.write_bytes("data;descrição;valor\n05/01/2026;Pão;1,00\n".encode(codificacao))
                with self.subTest(codificacao):
                    self.assertEqual(ler_planilha(arquivo)[0][0].descricao, "Pão")
            arquivo.write_bytes(b"PK\x03\x04")
            with self.assertRaisesRegex(PlanilhaInvalida, "Excel"):
                ler_planilha(arquivo)
            with self.assertRaisesRegex(PlanilhaInvalida, "Não encontrei"):
                ler_planilha(Path(pasta) / "nada.csv")


class Categorias(unittest.TestCase):
    def test_ignora_acentos_e_maiusculas(self):
        self.assertEqual(categorizar("PADARIA São João", CATEGORIAS), "Alimentação")

    def test_so_palavras_inteiras(self):
        self.assertEqual(categorizar("99 corrida", CATEGORIAS), "Transporte")
        self.assertEqual(categorizar("Loja 1999", CATEGORIAS), SEM_CATEGORIA)

    def test_a_palavra_mais_longa_vence(self):
        self.assertEqual(categorizar("Mercado de Pulgas", CATEGORIAS), "Lazer")


class Totais(unittest.TestCase):
    def resumir(self, linhas):
        return resumir(ler_texto("data;descricao;valor\n" + linhas)[0], CATEGORIAS)

    def test_sem_sinal_tudo_e_gasto(self):
        resumo = self.resumir("05/02/2026;Uber;0,10\n05/01/2026;Padaria;0,20\n")
        self.assertEqual((resumo.total, resumo.entradas), (30, 0))
        self.assertEqual(resumo.por_mes, [("2026-01", 20), ("2026-02", 10)])
        self.assertEqual(resumo.por_categoria, [("Alimentação", 20), ("Transporte", 10)])

    def test_em_extrato_o_positivo_e_entrada(self):
        resumo = self.resumir("05/01/2026;Salário;1.000,00\n06/01/2026;Padaria;-10,00\n")
        self.assertEqual((resumo.total, resumo.entradas), (1000, 100000))

    def test_planilha_sem_gastos(self):
        resumo = self.resumir("")
        self.assertEqual((resumo.total, resumo.por_mes, resumo.maiores), (0, [], []))

    def test_exemplo_fecha_por_mes_e_por_categoria(self):
        lancamentos, erros = ler_planilha(PASTA / "exemplos" / "gastos.csv")
        resumo = resumir(lancamentos, json.loads((PASTA / "categorias.json").read_text(encoding="utf-8")))
        self.assertEqual((len(lancamentos), len(erros)), (24, 2))
        self.assertEqual(sum(valor for _, valor in resumo.por_mes), resumo.total)
        self.assertEqual(sum(valor for _, valor in resumo.por_categoria), resumo.total)
        self.assertEqual(resumo.maiores[0].descricao, "Aluguel")


if __name__ == "__main__":
    unittest.main()
