import os
import unittest
from datetime import date
from unittest.mock import Mock

import mysql.connector

from same.atendimentos import enviar
from same.infra.jsonl import ler_jsonl
from same.infra.mysql import conectar


def exemplo(numero=1):
    return {
        "id": f"{numero:032x}",
        "estado": "candidato",
        "prontuario": "001234",
        "registro": "000056",
        "digitalizador": "Equipe Sintética",
        "quantidade_paginas": 120,
        "internacao": {
            "nome_paciente": "Paciente Fictício",
            "cpf": "012.345.678-90",
            "data_internacao": "2025-04-02",
            "registro": "000056",
            "prontuario": "001234",
            "convenio": "Convênio Teste",
        },
    }


class TesteEnvio(unittest.TestCase):
    def test_validacao(self):
        item = exemplo()
        invalidos = [
            {**item, "estado": "revisao_ilegivel"},
            {**item, "digitalizador": " "},
            {**item, "quantidade_paginas": 0},
            {**item, "registro": "123"},
            {**item, "prontuario": "1234"},
            {**item, "internacao": None},
            {**item, "internacao": {**item["internacao"], "cpf": "12345678901"}},
            {
                **item,
                "internacao": {**item["internacao"], "data_internacao": "2025-02-30"},
            },
            *ler_jsonl(["{"]),
        ]
        conexao = Mock()
        self.assertEqual(enviar(conexao, invalidos), {"revisao": len(invalidos)})
        conexao.cursor.assert_not_called()

    def test_rollback(self):
        conexao = Mock()
        conexao.cursor.side_effect = mysql.connector.Error()
        with self.assertRaises(mysql.connector.Error):
            enviar(conexao, [exemplo()])
        conexao.rollback.assert_called_once()
        conexao.commit.assert_not_called()

    @unittest.skipUnless(os.getenv("TESTAR_MYSQL") == "1", "requer MySQL local")
    def test_mysql(self):
        with conectar() as conexao, conexao.cursor() as cursor:
            cursor.execute("SHOW CREATE TABLE prontuarios")
            ddl = cursor.fetchone()[1]
            cursor.execute(ddl.replace("CREATE TABLE", "CREATE TEMPORARY TABLE", 1))
            self.assertEqual(enviar(conexao, [exemplo()]), {"gravados": 1})
            self.assertEqual(
                enviar(conexao, [exemplo(), exemplo(2)]),
                {"gravados": 1, "ids_existentes": 1},
            )
            cursor.execute("""SELECT id_processamento, nome_paciente, cpf, data_internacao,
                            registro, prontuario, convenio, digitalizador, quantidade_paginas
                            FROM prontuarios ORDER BY id_processamento""")
            linhas = cursor.fetchall()
            self.assertEqual(len(linhas), 2)
            self.assertEqual(
                linhas[0],
                (
                    exemplo()["id"],
                    "Paciente Fictício",
                    "01234567890",
                    date(2025, 4, 2),
                    "000056",
                    "001234",
                    "Convênio Teste",
                    "Equipe Sintética",
                    120,
                ),
            )
            self.assertEqual(linhas[0][2:4], ("01234567890", date(2025, 4, 2)))
