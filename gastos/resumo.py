"""Categorias e totais. Nada aqui lê arquivos ou monta páginas."""

import re
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date

from .leitura import Lancamento, simplificar

SEM_CATEGORIA = "Outros"


@dataclass(frozen=True)
class Gasto:
    data: date
    descricao: str
    centavos: int
    categoria: str


@dataclass(frozen=True)
class Resumo:
    gastos: list[Gasto]
    total: int
    entradas: int
    por_mes: list[tuple[str, int]]  # ("2026-01", centavos), em ordem de data
    por_categoria: list[tuple[str, int]]  # da maior para a menor
    maiores: list[Gasto]


def categorizar(descricao: str, categorias: dict[str, list[str]]) -> str:
    """Procura palavras inteiras. Se várias servirem, vale a mais longa."""
    texto = simplificar(descricao)
    melhor, tamanho = SEM_CATEGORIA, 0
    for categoria, palavras in categorias.items():
        for palavra in map(simplificar, palavras):
            if len(palavra) > tamanho and re.search(rf"(?<!\w){re.escape(palavra)}(?!\w)", texto):
                melhor, tamanho = categoria, len(palavra)
    return melhor


def separar(lancamentos: list[Lancamento]) -> tuple[list[Lancamento], int]:
    """Devolve os gastos com valor positivo e o total de entradas.

    Extratos de banco marcam gastos com sinal de menos. Planilhas feitas à mão
    costumam não ter sinal, e aí tudo é gasto.
    """
    if not any(item.centavos < 0 for item in lancamentos):
        return [item for item in lancamentos if item.centavos > 0], 0
    gastos = [replace(item, centavos=-item.centavos) for item in lancamentos if item.centavos < 0]
    return gastos, sum(item.centavos for item in lancamentos if item.centavos > 0)


def completar_meses(por_mes: dict[str, int]) -> list[tuple[str, int]]:
    """Inclui com zero os meses sem gastos entre o primeiro e o último."""
    if not por_mes:
        return []
    (ano, mes), (ultimo_ano, ultimo_mes) = (map(int, chave.split("-")) for chave in (min(por_mes), max(por_mes)))
    if (ultimo_ano - ano) * 12 + ultimo_mes - mes > 60:
        return sorted(por_mes.items())  # provável ano digitado errado: não inventa centenas de meses
    meses = []
    while (ano, mes) <= (ultimo_ano, ultimo_mes):
        chave = f"{ano:04}-{mes:02}"
        meses.append((chave, por_mes.get(chave, 0)))
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
    return meses


def resumir(lancamentos: list[Lancamento], categorias: dict[str, list[str]], quantos_maiores: int = 5) -> Resumo:
    saidas, entradas = separar(lancamentos)
    nomes = {simplificar(nome): nome for nome in categorias}

    def escolher(item: Lancamento) -> str:
        """A categoria que veio na planilha vale mais que as palavras da descrição."""
        if item.categoria:
            return nomes.get(simplificar(item.categoria), item.categoria)
        return categorizar(item.descricao, categorias)

    gastos = [
        Gasto(item.data, item.descricao, item.centavos, escolher(item))
        for item in sorted(saidas, key=lambda item: item.data)
    ]
    por_mes: Counter[str] = Counter()
    por_categoria: Counter[str] = Counter()
    for gasto in gastos:
        por_mes[f"{gasto.data:%Y-%m}"] += gasto.centavos
        por_categoria[gasto.categoria] += gasto.centavos

    return Resumo(
        gastos=gastos,
        total=sum(gasto.centavos for gasto in gastos),
        entradas=entradas,
        por_mes=completar_meses(por_mes),
        por_categoria=sorted(por_categoria.items(), key=lambda par: (-par[1], par[0])),
        maiores=sorted(gastos, key=lambda gasto: -gasto.centavos)[:quantos_maiores],
    )
