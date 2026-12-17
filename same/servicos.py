"""Operações compartilhadas pelo terminal e por interfaces gráficas."""

import os
from contextlib import closing, nullcontext
from pathlib import Path

from .atendimentos import enviar, processar_lote
from .infra.firebird import CONSULTA, conectar_hospital
from .infra.jsonl import ler_jsonl
from .infra.sqlite import conectar, historico
from .renomeacao import Organizador
from .tarefas import Controle
from .triagem import triar

__all__ = [
    "consultar_historico",
    "importar_documentos",
    "organizar_triagem",
    "testar_hospital",
    "triar",
    "triar_para_interface",
    "validar_triagem",
]


def testar_hospital(*, controle: Controle | None = None) -> dict:
    if controle:
        controle.verificar()
    with closing(conectar_hospital()) as fb, fb.cursor() as cursor:
        cursor.prep(CONSULTA).close()
    return {}


def validar_triagem(
    arquivo: Path, *, gravar: bool = False, controle: Controle | None = None
) -> dict:
    """Consulta o hospital. Apenas gravar=True abre uma conexão com o SQLite."""
    if controle:
        controle.verificar()
    with (
        arquivo.open(encoding="utf-8") as entrada,
        closing(conectar_hospital()) as fb,
        closing(conectar()) if gravar else nullcontext() as banco,
    ):
        return processar_lote(fb, ler_jsonl(entrada), banco, controle=controle)


def importar_documentos(arquivo: Path, *, controle: Controle | None = None) -> dict:
    """Grava um JSONL já enriquecido, sem consultar o Firebird."""
    if controle:
        controle.verificar()
    with arquivo.open(encoding="utf-8") as entrada, closing(conectar()) as banco:
        return enviar(banco, ler_jsonl(entrada), controle=controle)


def organizar_triagem(
    arquivo: Path,
    origem: Path,
    *,
    destino: Path | None = None,
    aplicar: bool = False,
    controle: Controle | None = None,
) -> dict:
    """Confirma no hospital e simula ou executa a movimentação dos PDFs."""
    controle = controle or Controle()
    controle.verificar()
    organizar = Organizador(origem, aplicar, controle, destino)
    with arquivo.open(encoding="utf-8") as entrada, closing(conectar_hospital()) as fb:
        return processar_lote(
            fb, ler_jsonl(entrada), controle=controle, organizar=organizar
        )


def triar_para_interface(
    pasta: Path, *, saida: Path, processos: int, completo: bool, controle: Controle
) -> dict:
    """Publica o JSONL com o nome escolhido apenas depois de concluir o lote."""
    controle.verificar()
    if saida.exists():
        raise FileExistsError
    parcial = saida.with_suffix(".parcial.jsonl")
    resumo = triar(
        pasta, saida=parcial, processos=processos, completo=completo, controle=controle
    )
    controle.verificar()
    if os.name == "nt":
        parcial.rename(saida)
    else:
        os.link(parcial, saida)
        parcial.unlink()
    return resumo


def consultar_historico(*, controle: Controle) -> dict:
    controle.verificar()
    totais = historico()
    controle.verificar()
    controle.atualizar(totais)
    return totais
