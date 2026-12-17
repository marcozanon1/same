"""Consulta o hospital e organiza PDFs por tipo, ano e mês de entrada."""

import argparse
import json
from pathlib import Path

import firebirdsql

from same.servicos import organizar_triagem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--triagem", required=True, type=Path, help="JSONL da triagem concluída"
    )
    parser.add_argument(
        "--origem", required=True, type=Path, help="Pasta dos PDFs da triagem"
    )
    parser.add_argument(
        "--destino",
        type=Path,
        help="Raiz prontuarios (padrão: prontuarios dentro da origem)",
    )
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Move os PDFs para prontuarios. Sem esta opção, apenas simula.",
    )
    args = parser.parse_args()
    try:
        totais = organizar_triagem(
            args.triagem, args.origem, destino=args.destino, aplicar=args.aplicar
        )
    except TimeoutError:
        print('{"erro":"tempo_limite_firebird"}')
        return 1
    except firebirdsql.Error:
        print('{"erro":"falha_firebird"}')
        return 1
    except (OSError, ValueError, KeyError, OverflowError):
        print('{"erro":"verifique_configuracao_e_entrada"}')
        return 1
    print(json.dumps(totais))
    return int(bool(set(totais) - {"simulados", "movidos", "ja_organizados"}))


if __name__ == "__main__":
    raise SystemExit(main())
