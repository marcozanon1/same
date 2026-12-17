"""Copia prontuários do MySQL legado para o SQLite do usuário atual."""

import argparse
import json
from contextlib import closing

from same.infra.mysql import conectar_legado, migrar
from same.infra.sqlite import conectar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirmar",
        required=True,
        action="store_true",
        help="Autoriza copiar todos os registros para este perfil",
    )
    parser.parse_args()
    try:
        with closing(conectar_legado()) as origem, closing(conectar()) as destino:
            totais = migrar(origem, destino)
    except ImportError:
        print('{"erro":"conector_mysql_ausente"}')
        return 1
    except Exception:  # noqa: BLE001 - não exponha dados dos drivers
        print('{"erro":"falha_migracao"}')
        return 1
    print(json.dumps(totais))
    return int(totais["revisao"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
