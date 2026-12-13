"""Cores, letra e botões usados por todas as janelas."""

import tkinter as tk

FUNDO, TEXTO, APOIO, ERRO = "#17402f", "#eef2f1", "#b9c9c2", "#ffb4a8"  # verde escuro e o que se lê sobre ele
CAMPO, TINTA = "#f3f5f6", "#12291f"  # campos claros e o que se lê sobre eles e sobre a prata
PRATA = ((250, 251, 252), (205, 212, 215), (158, 168, 173))  # brilho em cima, meio e sombra embaixo
PRATA_CLARA = ((255, 255, 255), (228, 233, 235), (186, 195, 199))  # com o mouse em cima
FONTE = "Bahnschrift"


def _degrade(pai: tk.Misc, largura: int, altura: int, cores) -> tk.PhotoImage:
    imagem = tk.PhotoImage(master=pai, width=largura, height=altura)
    for y in range(altura):
        posicao = 2 * y / max(altura - 1, 1)
        de, ate = (cores[0], cores[1]) if posicao < 1 else (cores[1], cores[2])
        mistura = [round(a + (b - a) * (posicao % 1 if posicao < 2 else 1)) for a, b in zip(de, ate)]
        imagem.put("#{:02x}{:02x}{:02x}".format(*mistura), to=(0, y, largura, y + 1))
    return imagem


class Botao(tk.Button):
    """Botão prateado. O degradê é redesenhado quando o tamanho muda."""

    def __init__(self, pai: tk.Misc, texto: str, acao, principal: bool) -> None:
        super().__init__(
            pai, text=texto, command=acao, fg=TINTA, activeforeground=TINTA, disabledforeground="#a3b3ab",
            bg="#2b5341", activebackground="#e4e9eb", font=(FONTE, 15 if principal else 11), relief="flat", bd=0,
            cursor="hand2", padx="14p", pady="8p" if principal else "5p",
            highlightthickness="2p", highlightbackground=FUNDO, highlightcolor="white",
        )
        self.borda = 2 * int(self.winfo_fpixels("2p"))
        # Com imagem, o tamanho passa a ser em pixels: fixa o que o texto pedia.
        largura, altura = self.winfo_reqwidth() - self.borda, self.winfo_reqheight() - self.borda
        self.vazia = tk.PhotoImage(master=self, width=1, height=1)
        self.configure(image=self.vazia, compound="center", padx=0, pady=0, width=largura, height=altura)
        self.normal = self.clara = self.vazia
        self.bind("<Configure>", self._redesenhar)
        self.bind("<Enter>", lambda _: self._pintar(self.clara), add="+")
        self.bind("<Leave>", lambda _: self._pintar(self.normal), add="+")
        self.bind("<Return>", lambda _: self.invoke())

    def _redesenhar(self, evento: tk.Event) -> None:
        tamanho = max(evento.width - self.borda, 1), max(evento.height - self.borda, 1)
        if tamanho == (self.normal.width(), self.normal.height()):
            return
        self.normal, self.clara = _degrade(self, *tamanho, PRATA), _degrade(self, *tamanho, PRATA_CLARA)
        self._pintar(self.normal)

    def _pintar(self, imagem: tk.PhotoImage) -> None:
        self.configure(image=self.vazia if self.cget("state") == "disabled" else imagem)

    def ligar(self, ligado: bool) -> None:
        self.configure(state="normal" if ligado else "disabled")
        self._pintar(self.normal)


def botao(pai: tk.Misc, texto: str, acao, principal: bool = False) -> Botao:
    return Botao(pai, texto, acao, principal)
