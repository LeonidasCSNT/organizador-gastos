"""Linha de comando: python -m gastos planilha.csv"""

import argparse
import sys
import webbrowser
from pathlib import Path

from .gerar import CATEGORIAS_PADRAO, gerar
from .leitura import PlanilhaInvalida
from .relatorio import reais


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(prog="python -m gastos", description="Resume os gastos de uma planilha.")
    leitor.add_argument("planilha", type=Path, help="arquivo CSV ou XLSX com data, descricao e valor")
    leitor.add_argument("--saida", type=Path, help="onde salvar o relatório (padrão: ao lado da planilha)")
    leitor.add_argument("--categorias", type=Path, default=CATEGORIAS_PADRAO, help="arquivo com as palavras de cada categoria")
    leitor.add_argument("--titulo", default="Gastos", help="título do relatório")
    leitor.add_argument("--nao-abrir", action="store_true", help="não abre o relatório no navegador")
    opcoes = leitor.parse_args(argumentos)

    try:
        resumo, erros, saida = gerar(opcoes.planilha, opcoes.categorias, opcoes.saida, opcoes.titulo)
    except PlanilhaInvalida as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(f"Gastos: {len(resumo.gastos)}, total de {reais(resumo.total)}")
    for nome, valor in resumo.por_categoria:
        print(f"  {nome}: {reais(valor)}")
    for erro in erros:
        print(f"Fora da conta, linha {erro.numero}: {erro.motivo}")
    print(f"Relatório salvo em {saida}")
    if not opcoes.nao_abrir:
        webbrowser.open(saida.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
