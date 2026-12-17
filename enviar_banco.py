"""Grava no MySQL local triagens enriquecidas pela consulta hospitalar."""

import argparse
import json
from pathlib import Path

import mysql.connector

from same.atendimentos import enviar
from same.infra.mysql import conectar
from same.servicos import importar_documentos

__all__ = ["conectar", "enviar", "main"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", type=Path)
    args = parser.parse_args()
    try:
        totais = importar_documentos(args.arquivo)
    except (OSError, KeyError, ValueError, mysql.connector.Error):
        print('{"erro": "falha_entrada_ou_mysql"}')
        return 1
    print(json.dumps(totais))
    return int(totais["revisao"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
