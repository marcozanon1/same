"""Entrada e saída privada de triagens."""

import json
import os
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from ..dominio import Resultado


def criar_saida(caminho: Path):
    if caminho.suffix != ".jsonl":
        raise ValueError("extensao_invalida")
    fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    return os.fdopen(fd, "w", encoding="utf-8")


def registrar(saida, caminho: Path, resultado: Resultado, resumo=None):
    item = {"id": uuid4().hex, "arquivo": caminho.name, **asdict(resultado)}
    if resumo is not None:
        item["sha256"] = resumo
    saida.write(json.dumps(item, ensure_ascii=False) + "\n")
    saida.flush()


def ler_jsonl(arquivo):
    for linha in arquivo:
        try:
            yield json.loads(linha)
        except json.JSONDecodeError:
            yield None
