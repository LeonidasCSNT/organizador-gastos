"""Janela do programa, para usar sem terminal."""

import ctypes
import json
import os
import sys
import tempfile
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog

from .caderno import Caderno
from .gerar import CATEGORIAS_PADRAO, EXEMPLO, gerar, ler_categorias
from .janela_caderno import JanelaDoCaderno
from .leitura import PlanilhaInvalida
from .relatorio import reais
from .resumo import Resumo
from .visual import APOIO, CAMPO, ERRO, FONTE, FUNDO, TEXTO, TINTA, botao

LARGURA_DO_TEXTO = "330p"
MODELO = "data;descricao;valor\n05/01/2026;Aluguel;1.200,00\n06/01/2026;Supermercado;412,35\n08/01/2026;Conta de luz;138,90\n"


def pasta_do_usuario() -> Path:
    return Path(os.environ.get("APPDATA", Path.home())) / "OrganizadorDeGastos"


def categorias_para_texto(categorias: dict[str, list[str]]) -> str:
    return "\n".join(f"{nome}: {', '.join(palavras)}" for nome, palavras in categorias.items())


def texto_para_categorias(texto: str) -> dict[str, list[str]]:
    categorias: dict[str, list[str]] = {}
    for numero, linha in enumerate(texto.splitlines(), 1):
        if not linha.strip():
            continue
        nome, dois_pontos, palavras = linha.partition(":")
        if not dois_pontos or not nome.strip():
            raise ValueError(f"Linha {numero}: escreva o nome da categoria, dois-pontos e as palavras.")
        lista = [palavra.strip() for palavra in palavras.split(",") if palavra.strip()]
        categorias.setdefault(nome.strip(), []).extend(lista)
    return categorias


def frase_do_resultado(resumo: Resumo, fora: int) -> str:
    if not resumo.gastos:
        frase = "Nenhum gasto encontrado na planilha."
    else:
        quantos = "1 gasto" if len(resumo.gastos) == 1 else f"{len(resumo.gastos)} gastos"
        frase = f"{quantos}, total de {reais(resumo.total)}."
    if fora:
        frase += " 1 linha ficou" if fora == 1 else f" {fora} linhas ficaram"
        frase += " fora da conta. O relatório mostra o motivo."
    return frase


class Janela(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Organizador de Gastos")
        self.configure(bg=FUNDO, padx="28p", pady="24p")
        self.resizable(False, False)
        if sys.platform == "win32":
            self.iconbitmap(default=Path(__file__).with_name("icone.ico"))
        self.categorias = pasta_do_usuario() / "categorias.json"
        self.relatorio: Path | None = None

        self._texto("Organizador de Gastos", 22, TEXTO).pack(anchor="w")
        self._texto(
            "Anote seus gastos aqui e veja o gráfico no navegador. "
            "Se já tiver uma planilha do Excel ou CSV, use-a no lugar.", 11, APOIO,
        ).pack(anchor="w", pady=("4p", "16p"))
        self.anotar = botao(self, "Anotar gastos", self.abrir_caderno, principal=True)
        self.anotar.pack(fill="x")
        botao(self, "Usar uma planilha", self.ao_escolher).pack(fill="x", pady=("8p", 0))

        linha = tk.Frame(self, bg=FUNDO)
        linha.pack(fill="x", pady=("8p", "16p"))
        acoes = (("Ver um exemplo", self.ver_exemplo), ("Planilha modelo", self.criar_modelo), ("Categorias", self.abrir_categorias))
        for coluna, (texto, acao) in enumerate(acoes):
            linha.columnconfigure(coluna, weight=1, uniform="acoes")
            botao(linha, texto, acao).grid(row=0, column=coluna, sticky="ew", padx=(6 if coluna else 0, 0))

        self.aviso = self._texto("Seus gastos ficam neste computador. Nada é enviado.", 11, TEXTO)
        self.aviso.pack(anchor="w")
        self.reabrir = botao(self, "Abrir relatório de novo", self.abrir_relatorio)
        self.anotar.focus_set()

    def _texto(self, texto: str, tamanho: int, cor: str) -> tk.Label:
        return tk.Label(self, text=texto, font=(FONTE, tamanho), bg=FUNDO, fg=cor, wraplength=LARGURA_DO_TEXTO, justify="left")

    def report_callback_exception(self, _tipo, erro, _rastro) -> None:
        """Sem terminal, um erro inesperado precisa aparecer na própria janela."""
        self.aviso.configure(text=f"Algo deu errado: {erro}")

    def categorias_em_uso(self) -> Path:
        return self.categorias if self.categorias.exists() else CATEGORIAS_PADRAO

    def abrir_caderno(self) -> None:
        try:
            caderno = Caderno(pasta_do_usuario() / "meus-gastos.csv")
            nomes = list(ler_categorias(self.categorias_em_uso()))
        except PlanilhaInvalida as erro:
            self.aviso.configure(text=str(erro))
            return
        JanelaDoCaderno(self, caderno, nomes, lambda: self.processar(caderno.caminho, titulo="Meus gastos"))

    def ao_escolher(self) -> None:
        caminho = filedialog.askopenfilename(
            parent=self, title="Escolher planilha", filetypes=[("Planilhas", "*.xlsx *.csv"), ("Todos os arquivos", "*.*")]
        )
        if caminho:
            self.processar(Path(caminho))

    def ver_exemplo(self) -> None:
        saida = Path(tempfile.gettempdir()) / "gastos-exemplo.html"
        self.processar(EXEMPLO, saida=saida, titulo="Gastos de exemplo, com dados inventados")

    def processar(self, planilha: Path, **opcoes) -> None:
        self.reabrir.pack_forget()
        try:
            resumo, erros, self.relatorio = gerar(planilha, self.categorias_em_uso(), **opcoes)
        except PlanilhaInvalida as erro:
            self.aviso.configure(text=str(erro))
            return
        frase = frase_do_resultado(resumo, len(erros))
        if not opcoes:  # planilha escolhida pela pessoa
            frase += f"\nO relatório ficou na mesma pasta da planilha, com o nome {self.relatorio.name}."
        self.aviso.configure(text=frase)
        self.reabrir.pack(anchor="w", pady=("10p", 0))
        self.abrir_relatorio()

    def abrir_relatorio(self) -> None:
        webbrowser.open(self.relatorio.as_uri())

    def criar_modelo(self) -> None:
        caminho = filedialog.asksaveasfilename(
            parent=self, title="Salvar planilha modelo", initialfile="meus-gastos.csv",
            defaultextension=".csv", filetypes=[("Planilha CSV", "*.csv")],
        )
        if not caminho:
            return
        try:
            Path(caminho).write_text(MODELO, encoding="utf-8-sig")  # com a marca que o Excel usa para ler acentos
        except OSError as erro:
            self.aviso.configure(text=f"Não consegui salvar em {caminho}: {erro.strerror}.")
            return
        self.aviso.configure(text=f"Modelo salvo em {caminho}. Abra no Excel, troque as linhas pelos seus gastos e salve.")

    def abrir_categorias(self) -> None:
        EditorDeCategorias(self)


class EditorDeCategorias(tk.Toplevel):
    def __init__(self, janela: Janela) -> None:
        super().__init__(janela, bg=FUNDO, padx="20p", pady="18p")
        self.title("Categorias")
        self.transient(janela)
        self.destino = janela.categorias

        explicacao = "Uma categoria por linha: o nome, dois-pontos e as palavras que aparecem na descrição do gasto, separadas por vírgula."
        tk.Label(self, text=explicacao, font=(FONTE, 11), bg=FUNDO, fg=TEXTO, wraplength="420p", justify="left").pack(anchor="w")
        self.campo = tk.Text(
            self, width=62, height=14, font=(FONTE, 11), wrap="word", undo=True, bg=CAMPO, fg=TINTA,
            insertbackground=TINTA, relief="flat", padx="10p", pady="8p", spacing3="5p",
        )
        self.aviso = tk.Label(self, font=(FONTE, 11), bg=FUNDO, fg=ERRO, wraplength="420p", justify="left")
        rodape = tk.Frame(self, bg=FUNDO)
        rodape.pack(side="bottom", fill="x")
        self.aviso.pack(side="bottom", anchor="w")
        self.campo.pack(fill="both", expand=True, pady=("10p", "6p"))
        botao(rodape, "Salvar", self.salvar, principal=True).pack(side="left")
        botao(rodape, "Voltar ao padrão", lambda: self.preencher(CATEGORIAS_PADRAO)).pack(side="left", padx="8p")
        botao(rodape, "Cancelar", self.destroy).pack(side="left")

        try:
            self.preencher(janela.categorias_em_uso())
        except PlanilhaInvalida as erro:
            self.preencher(CATEGORIAS_PADRAO)
            self.aviso.configure(text=f"{erro} Mostrando as categorias padrão.")
        self.bind("<Escape>", lambda _: self.destroy())
        self.grab_set()
        self.campo.focus_set()

    def preencher(self, caminho: Path) -> None:
        texto = categorias_para_texto(ler_categorias(caminho))
        self.campo.delete("1.0", "end")
        self.campo.insert("1.0", texto)

    def salvar(self) -> None:
        try:
            categorias = texto_para_categorias(self.campo.get("1.0", "end"))
            self.destino.parent.mkdir(parents=True, exist_ok=True)
            self.destino.write_text(json.dumps(categorias, ensure_ascii=False, indent=2), encoding="utf-8")
        except ValueError as erro:
            self.aviso.configure(text=str(erro))
            return
        except OSError as erro:
            self.aviso.configure(text=f"Não consegui salvar: {erro.strerror}.")
            return
        self.master.aviso.configure(text="Categorias salvas. Elas valem a partir do próximo relatório.")
        self.destroy()


def abrir() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sem isso, o texto fica embaçado em telas com zoom
        except OSError:
            pass
    janela = Janela()
    if len(sys.argv) > 1:  # planilha arrastada para cima do programa
        janela.after(100, lambda: janela.processar(Path(sys.argv[1])))
    janela.mainloop()
