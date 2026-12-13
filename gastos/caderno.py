"""Gastos anotados no próprio programa, guardados em um CSV que o leitor de planilhas também entende."""

import csv
import io
from pathlib import Path

from .leitura import Lancamento, PlanilhaInvalida, ler_centavos, ler_data, ler_planilha


class Caderno:
    def __init__(self, caminho: Path) -> None:
        self.caminho = caminho
        self.gastos: list[Lancamento] = []
        if caminho.exists():
            self.gastos, erros = ler_planilha(caminho)
            if erros:  # salvar por cima apagaria estas linhas
                raise PlanilhaInvalida(
                    f"O arquivo dos seus gastos tem um problema na linha {erros[0].numero}: {erros[0].motivo}. "
                    f"Corrija em {caminho}."
                )

    def adicionar(self, categoria: str, descricao: str, valor: str, data: str) -> Lancamento:
        """Recebe os textos como foram digitados. ValueError traz a mensagem para a pessoa."""
        descricao = " ".join(descricao.split())
        if not descricao:
            raise ValueError("Escreva qual foi o gasto.")
        try:
            centavos = ler_centavos(valor)
        except ValueError:
            centavos = 0
        if centavos <= 0:
            raise ValueError("Escreva o valor em números, como 25,90.")
        try:
            dia = ler_data(data)
        except ValueError:
            raise ValueError("Escreva a data com dia, mês e ano, como 05/01/2026.") from None
        gasto = Lancamento(dia, descricao, centavos, categoria)
        self._salvar([*self.gastos, gasto])
        return gasto

    def remover(self, posicao: int) -> None:
        self._salvar(self.gastos[:posicao] + self.gastos[posicao + 1 :])

    def _salvar(self, gastos: list[Lancamento]) -> None:
        texto = io.StringIO(newline="")
        escritor = csv.writer(texto, delimiter=";")
        escritor.writerow(("data", "descricao", "valor", "categoria"))
        for gasto in gastos:
            valor = f"{gasto.centavos // 100},{gasto.centavos % 100:02}"
            escritor.writerow((gasto.data.strftime("%d/%m/%Y"), gasto.descricao, valor, gasto.categoria))

        # Grava ao lado e só depois troca, para uma queda de luz não deixar o arquivo pela metade.
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        novo = self.caminho.with_suffix(".novo")
        novo.write_bytes(texto.getvalue().encode("utf-8-sig"))
        novo.replace(self.caminho)
        self.gastos = gastos
