"""Lê a primeira aba de um arquivo .xlsx, que por dentro é um zip com XML."""

import posixpath
import re
from collections.abc import Iterator
from decimal import Decimal
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

ID_DA_ABA = re.compile(r"\{.*/relationships\}id")


def _coluna(referencia: str) -> int:
    """Posição da coluna: "A1" é 0, "AB7" é 27."""
    numero = 0
    for letra in re.match(r"[A-Z]+", referencia).group():
        numero = numero * 26 + ord(letra) - ord("A") + 1
    return numero - 1


def _texto(elemento: ElementTree.Element) -> str:
    """Junta os pedaços de um texto, que o Excel separa quando há negrito ou cores."""
    return "".join(t.text or "" for t in elemento.findall("{*}t") + elemento.findall("{*}r/{*}t"))


def _primeira_aba(arquivo: ZipFile) -> str:
    livro = ElementTree.fromstring(arquivo.read("xl/workbook.xml"))
    propriedades = livro.find("{*}workbookPr")
    if propriedades is not None and propriedades.get("date1904") in ("1", "true"):
        raise ValueError("datas contadas a partir de 1904")  # sairiam com 4 anos de diferença
    aba = livro.find("{*}sheets/{*}sheet")
    codigo = next(valor for nome, valor in aba.attrib.items() if ID_DA_ABA.fullmatch(nome))
    ligacoes = ElementTree.fromstring(arquivo.read("xl/_rels/workbook.xml.rels"))
    destino = next(item.get("Target") for item in ligacoes if item.get("Id") == codigo)
    return posixpath.normpath(posixpath.join("/xl", destino)).lstrip("/")


def _celula(celula: ElementTree.Element, textos: list[str]) -> str | Decimal:
    tipo = celula.get("t", "n")
    if tipo == "inlineStr":
        return _texto(celula.find("{*}is"))
    valor = celula.findtext("{*}v")
    if not valor:
        return ""
    if tipo == "s":
        return textos[int(valor)]
    return Decimal(valor) if tipo == "n" else valor


def ler_linhas_do_excel(conteudo: bytes) -> Iterator[tuple[int, list[str | Decimal]]]:
    """Devolve o número de cada linha e as células. Números e datas vêm como Decimal."""
    with ZipFile(BytesIO(conteudo)) as arquivo:
        textos = []
        if "xl/sharedStrings.xml" in arquivo.namelist():
            textos = [_texto(item) for item in ElementTree.fromstring(arquivo.read("xl/sharedStrings.xml"))]
        aba = ElementTree.fromstring(arquivo.read(_primeira_aba(arquivo)))

    numero = 0
    for linha in aba.iterfind("{*}sheetData/{*}row"):
        numero = int(linha.get("r", numero + 1))
        celulas: list[str | Decimal] = []
        for celula in linha.iterfind("{*}c"):
            posicao = _coluna(celula.get("r")) if celula.get("r") else len(celulas)
            celulas += [""] * (posicao - len(celulas))
            celulas.append(_celula(celula, textos))
        yield numero, celulas
