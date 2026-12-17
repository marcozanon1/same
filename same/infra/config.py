"""Lê configurações por tarefa sem copiar segredos para o ambiente dos processos OCR."""

import os
from pathlib import Path

from dotenv import dotenv_values


def carregar():
    local = dotenv_values(
        Path(__file__).resolve().parents[2] / ".env", interpolate=False
    )
    return {**local, **os.environ}
