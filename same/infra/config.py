"""Lê configurações por tarefa sem copiar segredos para o ambiente dos processos OCR."""

import os
import sys
from pathlib import Path

from dotenv import dotenv_values


def pasta_usuario() -> Path:
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "SAME"
    return Path.home() / ".local" / "share" / "SAME"


def carregar():
    base = (
        pasta_usuario()
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parents[2]
    )
    local = dotenv_values(base / ".env", interpolate=False)
    return {**local, **os.environ}
