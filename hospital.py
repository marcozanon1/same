"""Consulta o Firebird hospitalar sem modificar os dados de origem."""

import argparse
import json
from pathlib import Path

import firebirdsql
from mysql.connector import Error as ErroMySQL

from same.infra.firebird import ConfiguracaoIncompleta
from same.servicos import testar_hospital, validar_triagem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument(
        "--testar", action="store_true", help="Testa conexão e preparo do SQL"
    )
    grupo.add_argument("--triagem", type=Path, help="Arquivo JSONL do processar.py")
    parser.add_argument(
        "--gravar", action="store_true", help="Envia os documentos validados ao MySQL"
    )
    args = parser.parse_args()
    if args.testar and args.gravar:
        parser.error("Use --gravar com --triagem.")
    try:
        if args.testar:
            testar_hospital()
            print('{"firebird":"conectado","consulta":"preparada"}')
            return 0
        totais = validar_triagem(args.triagem, gravar=args.gravar)
    except ConfiguracaoIncompleta as erro:
        print(json.dumps({"erro": "configuracao_incompleta", "faltam": erro.args[0]}))
        return 1
    except TimeoutError:
        print('{"erro":"tempo_limite_firebird"}')
        return 1
    except firebirdsql.Error:
        print('{"erro":"falha_firebird"}')
        return 1
    except ErroMySQL:
        print('{"erro":"mysql"}')
        return 1
    except (OSError, ValueError, KeyError, OverflowError):
        print('{"erro":"verifique_firebird_configuracao_e_entrada"}')
        return 1
    print(json.dumps(totais))
    return int(bool(set(totais) - {"validados", "gravados", "ids_existentes"}))


if __name__ == "__main__":
    raise SystemExit(main())
