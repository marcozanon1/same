"""Leitura opcional do MySQL legado para migração única ao perfil atual."""

from collections import Counter
from itertools import batched

from ..dominio import Documento
from .config import carregar
from .sqlite import inserir, parametros


def conectar_legado():
    import mysql.connector

    ambiente = carregar()
    return mysql.connector.connect(
        host=ambiente.get("MYSQL_HOST", "127.0.0.1"),
        port=int(ambiente.get("MYSQL_PORT", "3306")),
        user=ambiente.get("MYSQL_USER", "same_app"),
        password=ambiente["MYSQL_PASSWORD"],
        database=ambiente.get("MYSQL_DATABASE", "same"),
        charset="utf8mb4",
        connection_timeout=10,
        time_zone="+00:00",
    )


def migrar(origem, destino):
    totais = Counter()
    origem.start_transaction(readonly=True)
    with origem.cursor(dictionary=True, buffered=False) as cursor:
        cursor.execute("""
            SELECT id_processamento AS id, nome_paciente, cpf, data_internacao,
                   registro, prontuario, convenio, digitalizador, quantidade_paginas, criado_em
            FROM prontuarios ORDER BY id_processamento
        """)
        for lote in batched(cursor, 500):
            linhas = []
            for item in lote:
                try:
                    doc = Documento.model_validate(
                        {**item, "estado": "candidato", "internacao": item}
                    )
                except ValueError:
                    totais["revisao"] += 1
                    continue
                linhas.append(parametros(doc, item["criado_em"].isoformat(" ")))
            if linhas:
                totais.update(inserir(destino, linhas))
    return totais
