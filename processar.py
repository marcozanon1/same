"""Triagem local de PDFs. Os pares encontrados ainda exigem validação hospitalar."""

import argparse
import json
import os
from pathlib import Path

from same.triagem import triar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path, nargs="?", default=Path("."))
    parser.add_argument(
        "-j", "--processos", type=int, default=min(os.process_cpu_count() or 1, 4)
    )
    parser.add_argument(
        "--completo",
        action="store_true",
        help="OCR sem recortes, somente na primeira e na última página",
    )
    parser.add_argument(
        "--saida", type=Path, help="Novo arquivo privado .jsonl com resultados"
    )
    args = parser.parse_args()
    try:
        resumo = triar(
            args.pasta,
            processos=args.processos,
            completo=args.completo,
            saida=args.saida,
        )
    except ValueError:
        parser.error("Verifique a pasta, o número de processos e a extensão .jsonl.")
    except OSError:
        parser.error("Verifique o acesso à pasta e escolha um novo arquivo de saída.")
    except RuntimeError:
        parser.error("Verifique o Tesseract e o idioma por.")
    print(json.dumps(resumo))
    return int(any(chave.startswith("erro") for chave in resumo))


if __name__ == "__main__":
    raise SystemExit(main())
