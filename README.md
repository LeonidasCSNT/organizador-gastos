# Organizador de Gastos

Programa para Windows, feito em Python, para anotar gastos e ver para onde o dinheiro foi. O relatório, com gráficos, abre no navegador.

**Baixar o programa:** https://github.com/LeonidasCSNT/organizador-gastos/releases/latest/download/OrganizadorDeGastos.exe

**Ver um relatório de exemplo:** https://leonidascsnt.github.io/organizador-gastos/

Os gastos do exemplo são inventados.

## O que faz

- Guarda os gastos anotados no próprio programa, sem precisar de planilha.
- Soma os gastos por mês e por categoria e destaca os maiores.
- Também lê planilhas do Excel (.xlsx) e CSV. Nelas, descobre a categoria pelas palavras da descrição, que você muda no botão Categorias.
- Avisa quais linhas da planilha não conseguiu ler e por quê, em vez de ignorá-las.
- Gera uma página única, que funciona sem internet, no computador e no celular.

Tudo fica no próprio computador. Nada é enviado.

## Usar

1. Baixe o programa no link acima e abra com dois cliques. Não é preciso instalar nada.
2. Clique em **Anotar gastos**. Escolha a categoria, escreva o gasto e o valor e clique em **Adicionar**.
3. Clique em **Ver gráfico**. O relatório abre no navegador.

Os gastos continuam lá quando o programa é aberto de novo. Eles ficam no arquivo `%APPDATA%\OrganizadorDeGastos\meus-gastos.csv`.

O programa não tem assinatura digital paga, por isso o Windows pode mostrar um aviso azul na primeira vez. Se você baixou do link acima, clique em **Mais informações** e depois em **Executar assim mesmo**.

## Usar uma planilha

Se você já controla os gastos em uma planilha, clique em **Usar uma planilha**. O relatório fica salvo na mesma pasta dela. Use três colunas, com estes nomes na primeira linha:

| data | descrição | valor |
| --- | --- | --- |
| 05/01/2026 | Aluguel | 1.200,00 |
| 06/01/2026 | Supermercado Bom Dia | 412,35 |

Uma quarta coluna, `categoria`, é opcional. Em arquivos do Excel, vale a primeira aba. Se houver valores negativos, eles contam como gastos e os positivos como entradas.

## Como foi feito

- O programa usa só o que já vem com o Python, sem bibliotecas. Até o arquivo do Excel é lido diretamente, como o zip de XML que ele é.
- Os valores são guardados em centavos inteiros, para a soma nunca errar por arredondamento.
- A leitura aceita arquivos separados por ponto e vírgula, vírgula ou tabulação, com a acentuação do Excel ou a padrão.
- Todo texto da planilha é tratado antes de entrar na página, para não ser executado como código.

## Rodar pelo código

Precisa do Python 3.10 ou mais novo. Abra `OrganizadorDeGastos.pyw` ou use o terminal:

```
python -m gastos exemplos/gastos.csv
python -m unittest
```

Para gerar o executável, com o PyInstaller instalado:

```
pyinstaller --onefile --windowed --icon gastos/icone.ico --add-data "categorias.json;." --add-data "gastos/modelo.html;gastos" --add-data "gastos/icone.ico;gastos" --add-data "exemplos/gastos.csv;exemplos" OrganizadorDeGastos.pyw
```

## Organização

- `gastos/janela.py`, `gastos/janela_caderno.py` e `gastos/visual.py`: janelas do programa
- `gastos/caderno.py`: guarda os gastos anotados
- `gastos/leitura.py` e `gastos/excel.py`: leem a planilha, as datas e os valores
- `gastos/resumo.py`: separa por categoria e soma
- `gastos/relatorio.py` e `gastos/modelo.html`: montam a página
- `gastos/__main__.py`: comando do terminal
- `categorias.json`: categorias padrão
- `exemplos`: planilha inventada
- `docs`: relatório de exemplo publicado
- `tests`: testes automáticos
