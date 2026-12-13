"""Monta o relatório em uma única página HTML, sem depender da internet."""

from html import escape
from pathlib import Path
from string import Template

from .leitura import LinhaComErro
from .resumo import Gasto, Resumo

MODELO = Path(__file__).with_name("modelo.html")
MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)


def reais(centavos: int) -> str:
    inteiro, resto = divmod(abs(centavos), 100)
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}R$ {inteiro:,}".replace(",", ".") + f",{resto:02}"


def nome_do_mes(chave: str) -> str:
    ano, mes = chave.split("-")
    return f"{MESES[int(mes) - 1]} de {ano}"


def porcentagem(parte: int, total: int) -> str:
    if parte and parte * 100 < total:
        return "< 1%"
    return f"{parte * 100 / total:.0f}%"


def _barra(centavos: int, maior: int) -> str:
    if not centavos:
        return ""
    return f'<span class="barra" style="width:max(3px,{centavos * 100 / maior:.1f}%)"></span>'


def _linha_de_barra(nome: str, centavos: int, maior: int, parte: str | None = None) -> str:
    celula_parte = "" if parte is None else f'<td class="parte valor">{escape(parte)}</td>'
    return (
        f'<tr><th scope="row">{escape(nome)}</th><td class="trilho">{_barra(centavos, maior)}</td>'
        f'{celula_parte}<td class="valor">{reais(centavos)}</td></tr>'
    )


def _linha_de_gasto(gasto: Gasto) -> str:
    return (
        f'<tr data-categoria="{escape(gasto.categoria)}" data-centavos="{gasto.centavos}">'
        f"<td>{gasto.data:%d/%m/%Y}</td><td>{escape(gasto.descricao)}</td>"
        f'<td class="categoria">{escape(gasto.categoria)}</td><td class="valor">{reais(gasto.centavos)}</td></tr>'
    )


def _periodo(resumo: Resumo) -> str:
    if not resumo.por_mes:
        return "Nenhum gasto encontrado na planilha."
    primeiro, ultimo = resumo.por_mes[0][0], resumo.por_mes[-1][0]
    if primeiro == ultimo:
        return f"em {nome_do_mes(primeiro)}"
    if primeiro[:4] == ultimo[:4]:
        return f"de {MESES[int(primeiro[5:]) - 1]} a {nome_do_mes(ultimo)}"
    return f"de {nome_do_mes(primeiro)} a {nome_do_mes(ultimo)}"


def _fatos(resumo: Resumo) -> str:
    fatos = []
    if len(resumo.por_mes) > 1:
        fatos.append(("Média por mês", reais(round(resumo.total / len(resumo.por_mes)))))
    if resumo.por_categoria:
        nome, centavos = resumo.por_categoria[0]
        fatos.append(("Maior categoria", f"{nome}, {porcentagem(centavos, resumo.total)} do total"))
    if resumo.entradas:
        fatos.append(("Entradas", reais(resumo.entradas)))
        fatos.append(("Entradas menos gastos", reais(resumo.entradas - resumo.total)))
    return "".join(f"<div><dt>{escape(nome)}</dt><dd>{escape(valor)}</dd></div>" for nome, valor in fatos)


def _erros(erros: list[LinhaComErro]) -> tuple[str, str]:
    """Devolve o aviso do topo e a seção com os detalhes."""
    if not erros:
        return "", ""
    quantas = "1 linha da planilha ficou" if len(erros) == 1 else f"{len(erros)} linhas da planilha ficaram"
    aviso = f'<p class="faltou">{quantas} fora da conta. <a href="#erros">Ver o que corrigir</a></p>'
    linhas = "".join(f'<tr><th scope="row">Linha {e.numero}</th><td>{escape(e.motivo)}</td></tr>' for e in erros)
    secao = (
        '<section class="larga" id="erros"><h2>Linhas que ficaram de fora</h2>'
        f'<div class="folha"><table><tbody>{linhas}</tbody></table></div></section>'
    )
    return aviso, secao


def montar(resumo: Resumo, erros: list[LinhaComErro], titulo: str) -> str:
    maior_categoria = max((valor for _, valor in resumo.por_categoria), default=0)
    maior_mes = max((valor for _, valor in resumo.por_mes), default=0)
    aviso, secao_de_erros = _erros(erros)
    return Template(MODELO.read_text(encoding="utf-8")).substitute(
        titulo=escape(titulo),
        total=reais(resumo.total),
        periodo=escape(_periodo(resumo)),
        faltou=aviso,
        fatos=_fatos(resumo),
        categorias="".join(
            _linha_de_barra(nome, valor, maior_categoria, porcentagem(valor, resumo.total))
            for nome, valor in resumo.por_categoria
        ),
        meses="".join(_linha_de_barra(nome_do_mes(mes), valor, maior_mes) for mes, valor in resumo.por_mes),
        maiores="".join(map(_linha_de_gasto, resumo.maiores)),
        erros=secao_de_erros,
        opcoes="".join(f"<option>{escape(nome)}</option>" for nome, _ in resumo.por_categoria),
        gastos="".join(map(_linha_de_gasto, resumo.gastos)),
    )
