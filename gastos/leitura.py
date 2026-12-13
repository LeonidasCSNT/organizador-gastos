"""Leitura da planilha, CSV ou Excel: datas, valores e linhas com problema."""

import csv
import io
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .excel import ler_linhas_do_excel

NOMES_DAS_COLUNAS = {
    "data": ("data", "data da compra", "data lancamento", "data do lancamento", "dia"),
    "descricao": ("descricao", "historico", "lancamento", "estabelecimento", "titulo"),
    "valor": ("valor", "valor (r$)", "valor r$", "quantia"),
}
COLUNA_DE_CATEGORIA = "categoria"  # opcional
FORMATOS_DE_DATA = ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y")


class PlanilhaInvalida(Exception):
    """A planilha inteira não pode ser lida. A mensagem vai para a pessoa."""


@dataclass(frozen=True)
class Lancamento:
    data: date
    descricao: str
    centavos: int  # sempre inteiro, para a soma nunca errar por arredondamento
    categoria: str = ""  # vazia quando a planilha não diz


@dataclass(frozen=True)
class LinhaComErro:
    numero: int
    motivo: str


def simplificar(texto: str) -> str:
    """Tira acentos, maiúsculas e espaços repetidos: "Descrição " vira "descricao"."""
    decomposto = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in decomposto if unicodedata.category(c) != "Mn")
    return " ".join(sem_acento.lower().split())


def ler_data(texto: str | Decimal) -> date:
    if isinstance(texto, Decimal):  # o Excel guarda datas como dias desde 30/12/1899
        if not 1 <= texto < 2_958_466:  # até o ano 9999
            raise ValueError(f'data "{texto}" não reconhecida')
        return date(1899, 12, 30) + timedelta(days=int(texto))
    for formato in FORMATOS_DE_DATA:
        try:
            return datetime.strptime(texto.strip(), formato).date()
        except ValueError:
            continue
    raise ValueError(f'data "{texto.strip()}" não reconhecida')


def ler_centavos(texto: str | Decimal) -> int:
    """Aceita "1.234,56", "R$ -12,30", "1234.56" e "(12,00)", que é negativo."""
    if isinstance(texto, Decimal):
        return int(round(texto * 100))
    limpo = re.sub(r"R\$|\s", "", texto).replace("−", "-")
    negativo = limpo.startswith("-") or limpo.endswith("-") or (limpo.startswith("(") and limpo.endswith(")"))
    numero = limpo.strip("()+-")

    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{1,2})?|\d+,\d{1,2}", numero):
        numero = numero.replace(".", "").replace(",", ".")  # 1.234,56
    elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?", numero):
        numero = numero.replace(",", "")  # 1,234.56
    elif not re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", numero):
        raise ValueError(f'valor "{texto.strip()}" não reconhecido')

    centavos = int(Decimal(numero) * 100)
    return -centavos if negativo else centavos


def _decodificar(conteudo: bytes) -> str:
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return conteudo.decode("cp1252", errors="replace")  # como o Excel costuma salvar


def _achar_colunas(cabecalho: list[str | Decimal]) -> dict[str, int]:
    nomes = [simplificar(str(nome)) for nome in cabecalho]
    colunas = {}
    for campo, aceitos in NOMES_DAS_COLUNAS.items():
        posicao = next((nomes.index(nome) for nome in aceitos if nome in nomes), None)
        if posicao is not None:
            colunas[campo] = posicao
    return colunas


def ler_texto(texto: str) -> tuple[list[Lancamento], list[LinhaComErro]]:
    primeira_linha = next((linha for linha in texto.splitlines() if linha.strip()), "")
    separador = max(";\t,", key=primeira_linha.count)
    leitor = csv.reader(io.StringIO(texto, newline=""), delimiter=separador)
    return ler_linhas((leitor.line_num, celulas) for celulas in leitor)


def ler_linhas(linhas: Iterable[tuple[int, list[str | Decimal]]]) -> tuple[list[Lancamento], list[LinhaComErro]]:
    colunas: dict[str, int] | None = None
    coluna_de_categoria: int | None = None
    lancamentos: list[Lancamento] = []
    erros: list[LinhaComErro] = []
    for numero, celulas in linhas:
        if not any(str(celula).strip() for celula in celulas):
            continue
        if colunas is None:
            colunas = _achar_colunas(celulas)
            faltam = [campo for campo in NOMES_DAS_COLUNAS if campo not in colunas]
            if faltam:
                raise PlanilhaInvalida(
                    "A primeira linha precisa ter as colunas data, descricao e valor. "
                    f"Não encontrei: {', '.join(faltam)}."
                )
            nomes = [simplificar(str(nome)) for nome in celulas]
            coluna_de_categoria = nomes.index(COLUNA_DE_CATEGORIA) if COLUNA_DE_CATEGORIA in nomes else None
            continue
        try:
            if len(celulas) <= max(colunas.values()):
                raise ValueError("faltam colunas nesta linha")
            descricao = " ".join(str(celulas[colunas["descricao"]]).split())
            if not descricao:
                raise ValueError("descrição vazia")
            categoria = ""
            if coluna_de_categoria is not None and coluna_de_categoria < len(celulas):
                categoria = " ".join(str(celulas[coluna_de_categoria]).split())
            data, centavos = ler_data(celulas[colunas["data"]]), ler_centavos(celulas[colunas["valor"]])
            lancamentos.append(Lancamento(data, descricao, centavos, categoria))
        except ValueError as erro:
            erros.append(LinhaComErro(numero, str(erro)))

    if colunas is None:
        raise PlanilhaInvalida("A planilha está vazia.")
    return lancamentos, erros


def ler_planilha(caminho: Path) -> tuple[list[Lancamento], list[LinhaComErro]]:
    try:
        conteudo = caminho.read_bytes()
    except FileNotFoundError:
        raise PlanilhaInvalida(f"Não encontrei o arquivo {caminho}.") from None
    except OSError as erro:
        raise PlanilhaInvalida(f"Não consegui abrir {caminho}: {erro.strerror}.") from None
    return ler_conteudo(conteudo)


def ler_conteudo(conteudo: bytes) -> tuple[list[Lancamento], list[LinhaComErro]]:
    if conteudo.startswith(b"\xd0\xcf\x11\xe0"):
        raise PlanilhaInvalida("Este arquivo é de um Excel antigo ou tem senha. Salve uma cópia sem senha no formato .xlsx.")
    if not conteudo.startswith(b"PK"):
        return ler_texto(_decodificar(conteudo))
    try:
        linhas = list(ler_linhas_do_excel(conteudo))
    except Exception:  # um .xlsx danificado pode falhar de muitas formas, e a saída é a mesma
        raise PlanilhaInvalida("Não consegui ler este arquivo do Excel. Abra-o e salve como CSV.") from None
    return ler_linhas(linhas)
