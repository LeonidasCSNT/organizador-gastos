"""Abre a janela do programa. Também é o ponto de partida do executável."""

import sys

sys.dont_write_bytecode = True  # não cria a pasta __pycache__ ao lado do código

from gastos.janela import abrir

abrir()
