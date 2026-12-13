"""Da planilha ao relatório salvo. Usado pela janela e pelo comando do terminal."""

import json
from pathlib import Path

from .leitura import LinhaComErro, PlanilhaInvalida, ler_planilha
from .relatorio import montar
from .resumo import Resumo, resumir

PASTA = Path(__file__).resolve().parent.parent
CATEGORIAS_PADRAO = PASTA / "categorias.json"
EXEMPLO = PASTA / "exemplos" / "gastos.csv"


def ler_categorias(caminho: Path) -> dict[str, list[str]]:
    try:
        categorias = json.loads(caminho.read_text(encoding="utf-8-sig"))
    except OSError:
        raise PlanilhaInvalida(f"Não consegui abrir as categorias em {caminho}.") from None
    except ValueError as erro:
        detalhe = f", linha {erro.lineno}" if isinstance(erro, json.JSONDecodeError) else ""
        raise PlanilhaInvalida(f"O arquivo {caminho.name} tem um erro de escrita{detalhe}. Confira vírgulas e aspas.") from None
    certo = isinstance(categorias, dict) and all(
        isinstance(palavras, list) and all(isinstance(palavra, str) for palavra in palavras)
        for palavras in categorias.values()
    )
    if not certo:
        raise PlanilhaInvalida(f'Em {caminho.name}, cada categoria precisa de uma lista, como "Saúde": ["farmácia"].')
    return categorias


def gerar(
    planilha: Path, categorias: Path = CATEGORIAS_PADRAO, saida: Path | None = None, titulo: str = "Gastos"
) -> tuple[Resumo, list[LinhaComErro], Path]:
    """Salva o relatório, por padrão ao lado da planilha, e devolve o resumo, os erros e o caminho."""
    saida = (saida or planilha.with_name(f"{planilha.stem}-relatorio.html")).resolve()
    lancamentos, erros = ler_planilha(planilha)
    resumo = resumir(lancamentos, ler_categorias(categorias))
    if saida == planilha.resolve():
        raise PlanilhaInvalida("O relatório não pode ser salvo por cima da planilha.")
    try:
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(montar(resumo, erros, titulo), encoding="utf-8")
    except OSError as erro:
        raise PlanilhaInvalida(f"Não consegui salvar em {saida}: {erro.strerror}.") from None
    return resumo, erros, saida
