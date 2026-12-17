"""Coordena o processamento paralelo sem depender da interface."""

import multiprocessing
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from contextlib import nullcontext
from itertools import islice
from pathlib import Path

from .dominio import Resultado
from .infra.arquivos import assinatura
from .infra.jsonl import criar_saida, registrar
from .infra.pdf import analisar, configurar_worker, listar_pdfs, verificar_ocr
from .tarefas import Controle


def analisar_arquivo(caminho, completo, com_saida):
    if not com_saida:
        return analisar(caminho, completo), None
    try:
        antes = caminho.lstat()
        resultado = analisar(caminho, completo)
        if resultado.estado != "candidato":
            return resultado, None
        resumo = assinatura(caminho)
        depois = caminho.lstat()
        if (antes.st_dev, antes.st_ino, antes.st_size, antes.st_mtime_ns) != (
            depois.st_dev,
            depois.st_ino,
            depois.st_size,
            depois.st_mtime_ns,
        ):
            return Resultado("erro_pdf"), None
        return resultado, resumo
    except OSError:
        return Resultado("erro_pdf"), None


def distribuir(pool, arquivos, processos, completo, controle, com_saida):
    # Reponha as tarefas conforme terminam, mesmo se o primeiro PDF for longo.
    pendentes = {}
    try:
        while True:
            controle.verificar()
            for caminho in islice(arquivos, 2 * processos - len(pendentes)):
                pendentes[
                    pool.submit(analisar_arquivo, caminho, completo, com_saida)
                ] = caminho
            if not pendentes:
                return
            prontos, _ = wait(pendentes, timeout=0.25, return_when=FIRST_COMPLETED)
            for tarefa in prontos:
                yield pendentes.pop(tarefa), tarefa.result()
    finally:
        for tarefa in pendentes:
            tarefa.cancel()


def triar(
    pasta: Path,
    *,
    processos: int = 2,
    completo: bool = False,
    saida: Path | None = None,
    controle: Controle | None = None,
) -> dict:
    controle = controle or Controle()
    controle.verificar()
    if not pasta.is_dir() or processos < 1:
        raise ValueError("parametros_invalidos")
    verificar_ocr()
    inicio = time.monotonic()
    totais = Counter()
    identificados = 0
    with (
        criar_saida(saida) if saida is not None else nullcontext() as arquivo,
        ProcessPoolExecutor(
            max_workers=processos,
            initializer=configurar_worker,
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool,
    ):
        for caminho, (resultado, resumo) in distribuir(
            pool, listar_pdfs(pasta), processos, completo, controle, arquivo is not None
        ):
            if arquivo:
                registrar(arquivo, caminho, resultado, resumo)
            totais[resultado.estado] += 1
            identificados += int(resultado.digitalizador is not None)
            controle.atualizar(totais)
    return {
        "total": totais.total(),
        **totais,
        "com_digitalizador": identificados,
        "segundos": round(time.monotonic() - inicio, 2),
    }
