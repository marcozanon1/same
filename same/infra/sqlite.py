"""Banco individual do SAME. Datas de criação em UTC."""

import sqlite3
from collections import Counter
from contextlib import closing

from ..dominio import Documento
from .config import pasta_usuario

ESQUEMA = """
CREATE TABLE IF NOT EXISTS prontuarios (
    id_processamento TEXT PRIMARY KEY NOT NULL CHECK(length(id_processamento) = 32),
    nome_paciente TEXT NOT NULL,
    cpf TEXT NOT NULL CHECK(length(cpf) = 11),
    data_internacao TEXT NOT NULL,
    registro TEXT NOT NULL,
    prontuario TEXT NOT NULL,
    convenio TEXT NOT NULL,
    digitalizador TEXT NOT NULL,
    quantidade_paginas INTEGER NOT NULL CHECK(quantidade_paginas > 0),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;
CREATE INDEX IF NOT EXISTS idx_internacao ON prontuarios(prontuario, registro);
"""

INSERIR = """
INSERT INTO prontuarios
(id_processamento, nome_paciente, cpf, data_internacao, registro, prontuario,
 convenio, digitalizador, quantidade_paginas, criado_em)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP))
ON CONFLICT(id_processamento) DO NOTHING
"""


def caminho_banco():
    return pasta_usuario() / "banco" / "same.db"


def conectar():
    caminho = caminho_banco()
    caminho.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not caminho.exists():
        caminho.touch(mode=0o600)
    conexao = sqlite3.connect(caminho, timeout=10)
    try:
        conexao.executescript(ESQUEMA)
    except sqlite3.Error:
        conexao.close()
        raise
    return conexao


def parametros(doc: Documento, criado_em=None):
    dados = doc.internacao
    return (
        doc.id,
        dados.nome_paciente,
        dados.cpf,
        dados.data_internacao.isoformat(),
        dados.registro,
        dados.prontuario,
        dados.convenio,
        doc.digitalizador,
        doc.quantidade_paginas,
        criado_em,
    )


def inserir(conexao, linhas):
    totais = Counter()
    with conexao:
        gravados = conexao.executemany(INSERIR, linhas).rowcount
        if gravados:
            totais["gravados"] = gravados
        if gravados < len(linhas):
            totais["ids_existentes"] = len(linhas) - gravados
    return totais


def gravar_lote(conexao, documentos: list[Documento]):
    return inserir(conexao, [parametros(doc) for doc in documentos])


def historico():
    caminho = caminho_banco()
    hoje = semana = anteriores = 0
    if caminho.exists():
        with closing(sqlite3.connect(caminho.as_uri() + "?mode=ro", uri=True)) as db:
            hoje, semana, anteriores = db.execute("""
                SELECT count(*) FILTER (WHERE dia = date('now','localtime')),
                       count(*) FILTER (WHERE dia BETWEEN date('now','localtime','-6 days')
                                                     AND date('now','localtime','-1 day')),
                       count(*) FILTER (WHERE dia < date('now','localtime','-6 days'))
                FROM (SELECT date(criado_em,'localtime') AS dia FROM prontuarios)
            """).fetchone()
    return {"hoje": hoje, "seis_dias": semana, "anteriores": anteriores}
