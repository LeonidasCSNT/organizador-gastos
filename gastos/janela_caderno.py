"""Janela para anotar gastos sem planilha."""

import tkinter as tk
from datetime import date
from tkinter import font, messagebox, ttk

from .caderno import Caderno
from .relatorio import reais
from .resumo import SEM_CATEGORIA
from .visual import APOIO, CAMPO, ERRO, FONTE, FUNDO, TEXTO, TINTA, botao


class JanelaDoCaderno(tk.Toplevel):
    def __init__(self, janela: tk.Tk, caderno: Caderno, categorias: list[str], ver_grafico) -> None:
        super().__init__(janela, bg=FUNDO, padx="20p", pady="18p")
        self.title("Anotar gastos")
        self.transient(janela)
        self.caderno = caderno

        nomes = [*categorias, *([] if SEM_CATEGORIA in categorias else [SEM_CATEGORIA])]
        self.categoria = tk.StringVar(self, nomes[0])
        self.descricao, self.valor = tk.StringVar(self), tk.StringVar(self)
        self.data = tk.StringVar(self, f"{date.today():%d/%m/%Y}")

        formulario = tk.Frame(self, bg=FUNDO)
        formulario.pack(fill="x")
        formulario.columnconfigure(1, weight=1)
        self.option_add("*TCombobox*Listbox.font", (FONTE, 12))
        lista_de_categorias = ttk.Combobox(
            formulario, textvariable=self.categoria, values=nomes, state="readonly", font=(FONTE, 12), height=12
        )
        self.campo_descricao = self._campo(formulario, self.descricao, 24)
        campos = (
            ("Categoria", lista_de_categorias),
            ("Gasto", self.campo_descricao),
            ("Valor (R$)", self._campo(formulario, self.valor, 11)),
            ("Data", self._campo(formulario, self.data, 11)),
        )
        for coluna, (nome, campo) in enumerate(campos):
            margem = (0 if coluna == 0 else "8p", 0)
            tk.Label(formulario, text=nome, font=(FONTE, 11), bg=FUNDO, fg=APOIO).grid(row=0, column=coluna, sticky="w", padx=margem)
            campo.grid(row=1, column=coluna, sticky="nsew", padx=margem)
            campo.bind("<Return>", lambda _: self.adicionar())
        botao(self, "Adicionar", self.adicionar, principal=True).pack(anchor="w", pady=("10p", "4p"))
        self.aviso = tk.Label(self, font=(FONTE, 11), bg=FUNDO, fg=TEXTO, wraplength="480p", justify="left")
        self.aviso.pack(anchor="w", pady=(0, "8p"))

        rodape = tk.Frame(self, bg=FUNDO)
        rodape.pack(side="bottom", fill="x", pady=("10p", 0))
        self.grafico = botao(rodape, "Ver gráfico", ver_grafico, principal=True)
        self.grafico.pack(side="left")
        self.apagar = botao(rodape, "Apagar selecionado", self.remover)
        self.apagar.pack(side="left", padx="8p")
        self.total = tk.Label(rodape, font=(FONTE, 14), bg=FUNDO, fg=TEXTO)
        self.total.pack(side="right")

        self._montar_lista()
        self.atualizar()
        self.bind("<Escape>", lambda _: self.destroy())
        self.grab_set()
        self.campo_descricao.focus_set()

    def _campo(self, pai: tk.Misc, texto: tk.StringVar, largura: int) -> tk.Entry:
        return tk.Entry(
            pai, textvariable=texto, width=largura, font=(FONTE, 12), bg=CAMPO, fg=TINTA, insertbackground=TINTA,
            relief="flat", highlightthickness=2, highlightbackground=APOIO, highlightcolor="white",
        )

    def _montar_lista(self) -> None:
        estilo = ttk.Style(self)
        altura = font.Font(self, (FONTE, 11)).metrics("linespace")
        estilo.configure("Gastos.Treeview", font=(FONTE, 11), rowheight=int(altura * 1.5), foreground=TINTA)
        estilo.configure("Gastos.Treeview.Heading", font=(FONTE, 11))
        moldura = tk.Frame(self, bg=FUNDO)
        moldura.pack(fill="both", expand=True)
        self.lista = ttk.Treeview(
            moldura, style="Gastos.Treeview", columns=("data", "gasto", "categoria", "valor"), show="headings",
            height=9, selectmode="browse",
        )
        for coluna, nome, largura, lado in (
            ("data", "Data", 80, "w"), ("gasto", "Gasto", 200, "w"), ("categoria", "Categoria", 110, "w"), ("valor", "Valor", 95, "e"),
        ):
            self.lista.heading(coluna, text=nome, anchor=lado)
            self.lista.column(coluna, width=int(self.winfo_fpixels(f"{largura}p")), anchor=lado, stretch=coluna == "gasto")
        rolagem = ttk.Scrollbar(moldura, command=self.lista.yview)
        self.lista.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.lista.pack(side="left", fill="both", expand=True)
        self.lista.bind("<<TreeviewSelect>>", lambda _: self._ajustar_botoes())
        self.lista.bind("<Delete>", lambda _: self.remover())

    def _ajustar_botoes(self) -> None:
        self.apagar.ligar(bool(self.lista.selection()))
        self.grafico.ligar(bool(self.caderno.gastos))

    def _avisar(self, texto: str, erro: bool = False) -> None:
        self.aviso.configure(text=texto, fg=ERRO if erro else TEXTO)

    def atualizar(self) -> None:
        self.lista.delete(*self.lista.get_children())
        # O último anotado fica no topo. O código de cada linha é a posição no caderno.
        for posicao, gasto in reversed(list(enumerate(self.caderno.gastos))):
            valores = (f"{gasto.data:%d/%m/%Y}", gasto.descricao, gasto.categoria, reais(gasto.centavos))
            self.lista.insert("", "end", iid=str(posicao), values=valores)
        self.total.configure(text=f"Total: {reais(sum(gasto.centavos for gasto in self.caderno.gastos))}")
        if not self.caderno.gastos:
            self._avisar("Escolha a categoria, escreva o gasto e o valor, e clique em Adicionar.")
        self._ajustar_botoes()

    def adicionar(self) -> None:
        try:
            gasto = self.caderno.adicionar(self.categoria.get(), self.descricao.get(), self.valor.get(), self.data.get())
        except ValueError as erro:
            self._avisar(str(erro), erro=True)
            return
        except OSError as erro:
            self._avisar(f"Não consegui salvar: {erro.strerror}. Se o arquivo estiver aberto no Excel, feche-o.", erro=True)
            return
        self.atualizar()
        self._avisar(f"Adicionado: {gasto.descricao}, {reais(gasto.centavos)}.")
        self.descricao.set("")
        self.valor.set("")
        self.campo_descricao.focus_set()

    def remover(self) -> None:
        if not self.lista.selection():
            return
        posicao = int(self.lista.selection()[0])
        gasto = self.caderno.gastos[posicao]
        pergunta = f"Apagar {gasto.descricao}, {reais(gasto.centavos)}? Não dá para desfazer."
        if not messagebox.askyesno("Apagar gasto", pergunta, parent=self):
            return
        try:
            self.caderno.remover(posicao)
        except OSError as erro:
            self._avisar(f"Não consegui salvar: {erro.strerror}. Se o arquivo estiver aberto no Excel, feche-o.", erro=True)
            return
        self._avisar(f"Apagado: {gasto.descricao}, {reais(gasto.centavos)}.")
        self.atualizar()
