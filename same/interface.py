"""Interface local. Só a thread do Tk manipula os componentes da janela."""

import os
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import servicos
from .tarefas import Tarefa

MARINHO = "#102e40"
VERDE = "#00766c"
FUNDO = "#f1f5f8"
LINHA = "#d9e3ea"
CINZA = "#526979"
BRANCO = "#ffffff"
FONTE = "Segoe UI" if os.name == "nt" else "DejaVu Sans"
DESTINO = r"S:\DIGITALIZADOS COM OCR\prontuarios"

ACOES = {
    "teste": "Conexão hospitalar",
    "historico": "Histórico local",
    "triagem": "Triagem de PDFs",
    "validar": "Validação hospitalar",
    "gravar": "Gravação local",
    "simular": "Simulação de destino",
    "mover": "Movimentação de PDFs",
}
ERROS = {
    "saida_existente": "O JSONL já existe. Escolha um nome novo.",
    "tempo_limite": "Tempo de conexão ou consulta esgotado.",
    "falha_operacao": "Verifique os acessos, a configuração e os arquivos do lote.",
}
ROTULOS = {
    "hoje": "Gravados hoje",
    "seis_dias": "Nos 6 dias anteriores",
    "anteriores": "Há 7 dias ou mais",
    "candidato": "Candidatos à consulta",
    "com_digitalizador": "Com digitalizador",
    "ids_existentes": "IDs já gravados",
    "simulados": "Aptos para mover",
    "ja_organizados": "Já organizados",
    "nao_encontrado": "Sem correspondência",
    "ambiguo": "Múltiplas correspondências",
    "colisao": "Conflitos de destino",
    "revisao_movimento": "Conferir origem e destino",
    "erro_pdf": "Erro de leitura do PDF",
    "erro_ocr": "Erro de OCR",
}


def texto(pai, valor, tamanho=10, cor=MARINHO, negrito=False, **opcoes):
    return tk.Label(
        pai,
        text=valor,
        fg=cor,
        bg=pai["bg"],
        anchor="w",
        font=(FONTE, tamanho, "bold" if negrito else "normal"),
        **opcoes,
    )


def botao(pai, titulo, comando, fundo="#e7f1f2", cor=VERDE):
    return tk.Button(
        pai,
        text=titulo,
        command=comando,
        font=(FONTE, 10, "bold"),
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=14,
        pady=9,
        bg=fundo,
        fg=cor,
        activebackground="#bde5df",
        activeforeground=MARINHO,
        disabledforeground="#90a4af",
        cursor="hand2",
    )


def painel(pai):
    return tk.Frame(pai, bg=BRANCO, highlightthickness=1, highlightbackground=LINHA)


class Janela:
    def __init__(self, raiz):
        self.raiz = raiz
        estilo = ttk.Style(raiz)
        estilo.theme_use("clam")
        estilo.configure(
            "Horizontal.TProgressbar",
            troughcolor=FUNDO,
            background=VERDE,
            bordercolor=FUNDO,
            lightcolor=VERDE,
            darkcolor=VERDE,
            thickness=5,
        )
        estilo.configure(
            "Dados.Treeview.Heading",
            background=FUNDO,
            foreground=CINZA,
            font=(FONTE, 9, "bold"),
            padding=6,
            relief="flat",
        )
        estilo.configure(
            "Dados.Treeview", bordercolor=LINHA, lightcolor=LINHA, darkcolor=LINHA
        )
        raiz.title("SAME • Gestão de prontuários")
        raiz.configure(bg=FUNDO)
        raiz.minsize(960, 680)
        raiz.geometry(
            f"{min(1120, raiz.winfo_screenwidth())}x{min(750, raiz.winfo_screenheight() - 85)}"
        )
        raiz.protocol("WM_DELETE_WINDOW", self.fechar)
        self.tarefa = None
        self.fechar_apos = False
        self.controles = []
        self.botoes = {}
        self.origem = tk.StringVar()
        self.arquivo = tk.StringVar()
        self.destino = tk.StringVar(value=DESTINO if os.name == "nt" else "")
        self.processos = tk.StringVar(value="2")
        self.completo = tk.BooleanVar()
        self.cabecalho()
        corpo = tk.Frame(raiz, bg=FUNDO)
        corpo.pack(fill="both", expand=True, padx=26, pady=20)
        corpo.columnconfigure(0, weight=3, uniform="col")
        corpo.columnconfigure(1, weight=2, uniform="col")
        corpo.rowconfigure(1, weight=1)
        self.entradas(corpo)
        self.operacoes(corpo)
        self.resultados(corpo)
        for campo in (self.origem, self.destino, self.arquivo):
            campo.trace_add("write", self.habilitar)
        self.habilitar()

    def acao(self, pai, codigo, titulo, **cores):
        b = botao(pai, titulo, lambda: self.iniciar(codigo), **cores)
        self.botoes[codigo] = b
        return b

    def cabecalho(self):
        topo = tk.Frame(self.raiz, bg=MARINHO, padx=26, pady=16)
        topo.pack(fill="x")
        marca = tk.Canvas(topo, width=38, height=38, bg=MARINHO, highlightthickness=0)
        marca.pack(side="left", padx=(0, 12))
        marca.create_rectangle(0, 0, 38, 38, fill="#43cfb8", outline="")
        for coords in ((15, 7, 23, 31), (7, 15, 31, 23)):
            marca.create_rectangle(*coords, fill=MARINHO, outline="")
        texto(topo, "SAME", 19, BRANCO, True).pack(side="left")
        texto(topo, "Gestão de prontuários", 11, "#c1d5e1").pack(side="left", padx=20)
        self.acao(
            topo, "teste", "Testar conexão hospitalar", fundo="#20465a", cor=BRANCO
        ).pack(side="right")

        self.acao(
            topo, "historico", "Histórico local", fundo="#20465a", cor=BRANCO
        ).pack(side="right", padx=10)

    def entradas(self, corpo):
        quadro = painel(corpo)
        quadro.grid(row=0, column=0, sticky="ew", padx=(0, 18), pady=(0, 16))
        quadro.columnconfigure(0, weight=1)
        texto(quadro, "Arquivos do lote", 14, negrito=True).grid(
            row=0, column=0, sticky="w", padx=18, pady=(14, 6)
        )
        campos = [
            ("Pasta de origem dos PDFs", self.origem, "Selecionar"),
            ("Triagem concluída (.jsonl)", self.arquivo, "Abrir lote"),
            ("Pasta de destino • prontuarios", self.destino, "Selecionar"),
        ]
        for i, (titulo, campo, acao) in enumerate(campos):
            linha = 2 * i + 1
            texto(quadro, titulo, 9, CINZA, True).grid(
                row=linha, column=0, sticky="w", padx=18
            )
            entrada = tk.Entry(
                quadro,
                textvariable=campo,
                font=(FONTE, 10),
                fg=MARINHO,
                bg=BRANCO,
                relief="flat",
                highlightthickness=1,
                highlightbackground=LINHA,
                highlightcolor=VERDE,
                readonlybackground=FUNDO,
                width=12,
            )
            entrada.grid(
                row=linha + 1,
                column=0,
                sticky="nsew",
                padx=(18, 8),
                pady=(4, 12),
                ipady=5,
            )
            if campo is self.arquivo:
                entrada.configure(state="readonly")
            else:
                self.controles.append(entrada)
            b = botao(quadro, acao, lambda c=campo: self.escolher(c))
            b.grid(row=linha + 1, column=1, sticky="ew", padx=(0, 18), pady=(4, 12))
            self.controles.append(b)

    def operacoes(self, corpo):
        quadro = painel(corpo)
        quadro.grid(row=1, column=0, sticky="nsew", padx=(0, 18))
        quadro.columnconfigure(1, weight=1)
        etapas = [
            ("Triagem", [("triagem", "Iniciar triagem")]),
            ("Hospital", [("validar", "Validar"), ("gravar", "Gravar localmente")]),
            ("Organização", [("simular", "Simular"), ("mover", "Renomear e mover")]),
        ]
        for i, (nome, acoes) in enumerate(etapas):
            linha = i * 2
            quadro.rowconfigure(linha, weight=1)
            texto(quadro, f"0{i + 1}", 10, VERDE, True).grid(
                row=linha, column=0, padx=(18, 8)
            )
            texto(quadro, nome, 11, negrito=True).grid(row=linha, column=1, sticky="w")
            grupo = tk.Frame(quadro, bg=BRANCO)
            grupo.grid(row=linha, column=2, sticky="e", padx=(0, 18), pady=8)
            for codigo, titulo in acoes:
                cores = {"fundo": VERDE, "cor": BRANCO} if codigo == "triagem" else {}
                self.acao(grupo, codigo, titulo, **cores).pack(side="left", padx=(6, 0))
            if i == 1:
                tk.Frame(quadro, bg=LINHA, height=1).grid(
                    row=linha + 1, column=0, columnspan=3, sticky="ew", padx=18
                )
        opcoes = tk.Frame(quadro, bg=BRANCO)
        opcoes.grid(row=1, column=0, columnspan=3, sticky="ew", padx=18, pady=(0, 10))
        texto(opcoes, "Processos", 9, CINZA).pack(side="left")
        numero = ttk.Spinbox(
            opcoes,
            from_=1,
            to=os.process_cpu_count() or 2,
            width=4,
            textvariable=self.processos,
        )
        numero.pack(side="left", padx=(8, 20))
        completo = tk.Checkbutton(
            opcoes,
            text="OCR completo",
            variable=self.completo,
            bg=BRANCO,
            fg=CINZA,
            activebackground=BRANCO,
            font=(FONTE, 9),
        )
        completo.pack(side="left")
        self.controles.extend([numero, completo])
        texto(
            quadro, "Destino por tipo de atendimento, ano e mês de entrada.", 9, CINZA
        ).grid(row=5, column=0, columnspan=3, sticky="w", padx=18, pady=(0, 15))

    def resultados(self, corpo):
        lado = painel(corpo)
        lado.grid(row=0, column=1, rowspan=2, sticky="nsew")
        caixa = tk.Frame(lado, bg=BRANCO)
        caixa.pack(fill="both", expand=True, padx=20, pady=18)
        texto(caixa, "Acompanhamento", 14, negrito=True).pack(fill="x")
        self.estado = texto(caixa, "Aguardando seleção", 10, VERDE, True)
        self.estado.pack(fill="x", pady=(16, 6))
        self.barra = ttk.Progressbar(caixa, mode="determinate")
        self.barra.pack(fill="x")
        self.aviso = texto(
            caixa,
            "Selecione a origem para iniciar uma triagem ou abra um lote concluído.",
            10,
            CINZA,
            wraplength=310,
            justify="left",
        )
        self.aviso.pack(fill="x", pady=(12, 16))
        self.quantidade = texto(caixa, "0", 26, negrito=True)
        self.quantidade.pack(fill="x")
        texto(caixa, "Documentos processados", 9, CINZA).pack(fill="x", pady=(0, 14))
        lista = tk.Frame(caixa, bg=BRANCO)
        lista.pack(fill="both", expand=True)
        estilo = ttk.Style()
        estilo.configure(
            "Dados.Treeview", font=(FONTE, 9), rowheight=28, foreground=MARINHO
        )
        self.tabela = ttk.Treeview(
            lista,
            columns=("estado", "valor"),
            show="headings",
            style="Dados.Treeview",
            height=5,
        )
        self.tabela.heading("estado", text="Resultado", anchor="w")
        self.tabela.heading("valor", text="Total", anchor="e")
        self.tabela.column("estado", width=170)
        self.tabela.column("valor", width=66, stretch=False, anchor="e")
        rolagem = ttk.Scrollbar(lista, command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.tabela.pack(fill="both", expand=True)
        self.cancelar = botao(
            caixa, "Cancelar operação", self.interromper, "#f9eeee", "#a43f42"
        )
        self.cancelar.pack(fill="x", pady=(16, 0))

    def escolher(self, campo):
        if campo is self.arquivo:
            valor = filedialog.askopenfilename(
                title="Abrir triagem concluída", filetypes=[("Triagem", "*.jsonl")]
            )
            if valor and valor.lower().endswith(".parcial.jsonl"):
                messagebox.showwarning(
                    "Lote incompleto", "Escolha uma triagem concluída."
                )
                return
        else:
            valor = filedialog.askdirectory(title="Selecionar pasta")
        if valor:
            campo.set(valor)
            if campo is self.origem and not self.destino.get():
                self.destino.set(str(Path(valor) / "prontuarios"))

    def habilitar(self, *_):
        livre = self.tarefa is None
        origem = bool(self.origem.get().strip())
        lote = bool(self.arquivo.get())
        for c in self.controles:
            c.configure(state="normal" if livre else "disabled")
        for codigo, b in self.botoes.items():
            pronto = {
                "teste": True,
                "historico": True,
                "triagem": origem,
                "validar": lote,
                "gravar": lote,
            }.get(codigo, lote and origem and bool(self.destino.get().strip()))
            b.configure(state="normal" if livre and pronto else "disabled")
        self.cancelar.configure(state="disabled" if livre else "normal")

    def iniciar(self, codigo):
        if self.tarefa:
            return
        origem = Path(self.origem.get().strip())
        lote = Path(self.arquivo.get())
        if codigo == "triagem":
            try:
                processos = int(self.processos.get())
                if processos < 1:
                    raise ValueError
            except ValueError:
                messagebox.showwarning(
                    "Triagem", "Informe um número positivo de processos."
                )
                return
            nome = filedialog.asksaveasfilename(
                title="Criar uma nova triagem",
                initialfile=datetime.now().strftime("triagem-%Y%m%d-%H%M%S.jsonl"),
                defaultextension=".jsonl",
                filetypes=[("Triagem", "*.jsonl")],
            )
            if not nome:
                return
            if not nome.endswith(".jsonl") or nome.endswith(".parcial.jsonl"):
                messagebox.showwarning(
                    "Triagem", "Escolha um novo nome com extensão .jsonl."
                )
                return
            self.saida = Path(nome)
            self.arquivo.set("")
            tarefa = Tarefa(
                servicos.triar_para_interface,
                origem,
                saida=self.saida,
                processos=processos,
                completo=self.completo.get(),
            )
        elif codigo == "historico":
            tarefa = Tarefa(servicos.consultar_historico)
        elif codigo == "teste":
            tarefa = Tarefa(servicos.testar_hospital)
        elif codigo in ("validar", "gravar"):
            gravar = codigo == "gravar"
            if gravar and not self.confirmar(
                "Gravar os documentos válidos deste lote no banco SQLite deste usuário?"
            ):
                return
            tarefa = Tarefa(servicos.validar_triagem, lote, gravar=gravar)
        else:
            aplicar = codigo == "mover"
            if aplicar and not self.confirmar(
                "Renomear e mover os PDFs válidos para o destino selecionado? Após a verificação, eles serão removidos da origem."
            ):
                return
            tarefa = Tarefa(
                servicos.organizar_triagem,
                lote,
                origem,
                destino=Path(self.destino.get().strip()),
                aplicar=aplicar,
            )
        self.codigo = codigo
        self.tarefa = tarefa
        self.habilitar()
        self.barra.configure(mode="indeterminate")
        self.barra.start(14)
        self.atualizar()

    def confirmar(self, mensagem):
        return messagebox.askyesno(
            "Confirmar operação", mensagem, default="no", parent=self.raiz
        )

    def atualizar(self):
        p = self.tarefa.progresso()
        self.quantidade.configure(text=str(p.processados))
        posicao = self.tabela.yview()[0]
        self.tabela.delete(*self.tabela.get_children())
        for chave, valor in p.totais.items():
            if chave not in {"total", "segundos"}:
                self.tabela.insert(
                    "",
                    "end",
                    values=(
                        ROTULOS.get(chave, chave.replace("_", " ").capitalize()),
                        valor,
                    ),
                )
        self.tabela.yview_moveto(posicao)
        self.estado.configure(text=ACOES[self.codigo], fg=VERDE)
        if p.estado in ("executando", "cancelando"):
            self.aviso.configure(
                text="Cancelando…"
                if p.estado == "cancelando"
                else "Operação em andamento…"
            )
            self.raiz.after(200, self.atualizar)
            return
        self.barra.stop()
        self.barra.configure(
            mode="determinate", value=100 if p.estado == "concluida" else 0
        )
        self.tarefa = None
        if p.estado == "concluida":
            if self.codigo == "triagem":
                self.arquivo.set(str(self.saida))
            aviso = {
                "historico": "Documentos gravados neste perfil, por data de gravação.",
                "teste": "Conexão e consulta preparadas com sucesso.",
                "triagem": "Triagem concluída. Confira os resultados antes de validar.",
                "validar": "Validação concluída sem gravação.",
                "gravar": "Envio encerrado. Confira os totais.",
                "simular": "Simulação concluída. Nenhum PDF foi movido.",
                "mover": "Movimentação encerrada. Confira os totais.",
            }[self.codigo]
        else:
            self.estado.configure(fg="#a43f42")
            aviso = (
                "Operação cancelada."
                if p.estado == "cancelada"
                else ERROS.get(p.erro, "Falha na operação.")
            )
            if self.codigo in ("mover", "gravar"):
                aviso += " As alterações já concluídas permanecem."
        self.aviso.configure(text=aviso)
        self.habilitar()
        if self.fechar_apos:
            self.raiz.destroy()

    def interromper(self):
        if self.tarefa:
            self.tarefa.cancelar()
            self.cancelar.configure(state="disabled")

    def fechar(self):
        if not self.tarefa:
            self.raiz.destroy()
        elif self.confirmar("Cancelar a operação e fechar quando ela terminar?"):
            self.fechar_apos = True
            self.interromper()
