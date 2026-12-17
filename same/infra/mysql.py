"""Persistência transacional de documentos validados."""

from collections import Counter

import mysql.connector

from ..dominio import Documento
from .config import carregar


def conectar():
    ambiente = carregar()
    return mysql.connector.connect(
        host=ambiente.get("MYSQL_HOST", "127.0.0.1"),
        port=int(ambiente.get("MYSQL_PORT", "3306")),
        user=ambiente.get("MYSQL_USER", "same_app"),
        password=ambiente["MYSQL_PASSWORD"],
        database=ambiente.get("MYSQL_DATABASE", "same"),
        charset="utf8mb4",
        connection_timeout=10,
        autocommit=False,
    )


INSERIR = """
INSERT INTO prontuarios
(id_processamento, nome_paciente, cpf, data_internacao, registro, prontuario,
 convenio, digitalizador, quantidade_paginas)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def parametros(doc: Documento):
    dados = doc.internacao
    return (
        doc.id,
        dados.nome_paciente,
        dados.cpf,
        dados.data_internacao,
        dados.registro,
        dados.prontuario,
        dados.convenio,
        doc.digitalizador,
        doc.quantidade_paginas,
    )


def gravar_lote(conexao, documentos: list[Documento]):
    valores = [parametros(doc) for doc in documentos]
    totais = Counter()
    try:
        with conexao.cursor() as cursor:
            try:
                cursor.executemany(INSERIR, valores)
                totais["gravados"] = len(valores)
            except mysql.connector.IntegrityError as erro:
                if erro.errno != 1062:
                    raise
                # Um reenvio não deve bloquear os novos itens do mesmo lote.
                conexao.rollback()
                for linha in valores:
                    try:
                        cursor.execute(INSERIR, linha)
                        totais["gravados"] += 1
                    except mysql.connector.IntegrityError as duplicado:
                        if duplicado.errno != 1062:
                            raise
                        totais["ids_existentes"] += 1
        conexao.commit()
    except mysql.connector.Error:
        conexao.rollback()
        raise
    return totais
