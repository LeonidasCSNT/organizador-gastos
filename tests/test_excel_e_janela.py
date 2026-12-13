import io
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

from gastos.gerar import CATEGORIAS_PADRAO, EXEMPLO, gerar, ler_categorias
from gastos.janela import MODELO, categorias_para_texto, frase_do_resultado, texto_para_categorias
from gastos.leitura import PlanilhaInvalida, ler_conteudo, ler_texto

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def excel(linhas, textos="", propriedades=""):
    """Monta um .xlsx mínimo, com o mesmo formato que o Excel salva."""
    arquivo = io.BytesIO()
    with zipfile.ZipFile(arquivo, "w") as pacote:
        pacote.writestr(
            "xl/workbook.xml",
            f'<workbook {NS} xmlns:r="{REL}">{propriedades}<sheets><sheet name="Gastos" sheetId="1" r:id="rId7"/></sheets></workbook>',
        )
        pacote.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Target="styles.xml"/><Relationship Id="rId7" Target="worksheets/sheet3.xml"/></Relationships>',
        )
        pacote.writestr("xl/sharedStrings.xml", f"<sst {NS}>{textos}</sst>")
        pacote.writestr("xl/worksheets/sheet3.xml", f"<worksheet {NS}><sheetData>{linhas}</sheetData></worksheet>")
    return arquivo.getvalue()


TEXTOS = (
    "<si><t>Data</t></si><si><t>Descrição</t></si><si><t>Valor</t></si>"
    "<si><r><t>Super</t></r><r><t>mercado</t></r></si><si><t>05/02/2026</t></si><si><t>R$ 1.200,50</t></si>"
)
CABECALHO = '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c><c r="D1" t="s"><v>2</v></c></row>'


class Excel(unittest.TestCase):
    def test_numeros_datas_e_colunas_vazias(self):
        linhas = CABECALHO + (
            '<row r="3"><c r="A3" s="1"><v>46028</v></c><c r="C3" t="s"><v>3</v></c><c r="D3"><v>412.34999999999997</v></c></row>'
            '<row r="4"><c r="A4" t="s"><v>4</v></c><c r="C4"><v>99</v></c><c r="D4" t="s"><v>5</v></c></row>'
        )
        lancamentos, erros = ler_conteudo(excel(linhas, TEXTOS))
        self.assertEqual(erros, [])
        self.assertEqual(
            [(item.data, item.descricao, item.centavos) for item in lancamentos],
            [(date(2026, 1, 6), "Supermercado", 41235), (date(2026, 2, 5), "99", 120050)],
        )

    def test_erro_cita_a_linha_do_excel(self):
        linhas = CABECALHO + '<row r="9"><c r="A9"><v>-5</v></c><c r="C9" t="s"><v>3</v></c><c r="D9"><v>1</v></c></row>'
        _, erros = ler_conteudo(excel(linhas, TEXTOS))
        self.assertEqual([erro.numero for erro in erros], [9])

    def test_arquivos_que_nao_da_para_ler(self):
        for conteudo in (b"PK quebrado", excel(CABECALHO, ""), b"\xd0\xcf\x11\xe0antigo", excel(CABECALHO, TEXTOS, '<workbookPr date1904="1"/>')):
            with self.assertRaises(PlanilhaInvalida):
                ler_conteudo(conteudo)


class Janela(unittest.TestCase):
    def test_categorias_vao_e_voltam(self):
        categorias = ler_categorias(CATEGORIAS_PADRAO)
        self.assertEqual(texto_para_categorias(categorias_para_texto(categorias)), categorias)

    def test_categorias_digitadas(self):
        self.assertEqual(texto_para_categorias("\n Casa : luz, , água \nCasa: gás"), {"Casa": ["luz", "água", "gás"]})
        with self.assertRaisesRegex(ValueError, "Linha 2"):
            texto_para_categorias("Casa: luz\nsem dois pontos")

    def test_modelo_pode_ser_lido(self):
        lancamentos, erros = ler_texto(MODELO)
        self.assertEqual((len(lancamentos), erros), (3, []))

    def test_frase_do_resultado(self):
        with tempfile.TemporaryDirectory() as pasta:
            resumo, erros, _ = gerar(EXEMPLO, saida=Path(pasta) / "r.html")
        self.assertEqual(
            frase_do_resultado(resumo, len(erros)),
            "24 gastos, total de R$ 6.846,95. 2 linhas ficaram fora da conta. O relatório mostra o motivo.",
        )


if __name__ == "__main__":
    unittest.main()
