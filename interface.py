"""Inicia a interface gráfica do SAME."""

from multiprocessing import freeze_support


def main():
    import tkinter as tk

    from same.interface import Janela

    raiz = tk.Tk()
    Janela(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    freeze_support()
    main()
