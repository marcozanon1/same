import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from same.atendimentos import enviar
from same.infra.config import carregar
from same.infra.jsonl import ler_jsonl
from same.infra.mysql import migrar
from same.infra.sqlite import caminho_banco, conectar, historico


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
        conexao.executemany.assert_not_called()

    def setUp(self):
        self.pasta = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch("same.infra.sqlite.pasta_usuario", return_value=self.pasta)
        )

    def abrir(self):
        db = conectar()
        self.addCleanup(db.close)
        return db

    def test_configuracao_instalada(self):
        (self.pasta / ".env").write_text("FIREBIRD_HOST=ficticio", encoding="utf-8")
        with (
            patch.object(sys, "frozen", True, create=True),
            patch("same.infra.config.pasta_usuario", return_value=self.pasta),
            patch.dict(os.environ, {}, clear=True),
        ):
            self.assertEqual(carregar()["FIREBIRD_HOST"], "ficticio")
            self.assertNotIn("FIREBIRD_HOST", os.environ)
            os.environ["FIREBIRD_HOST"] = "outro"
            self.assertEqual(carregar()["FIREBIRD_HOST"], "outro")

    def test_terminal(self):
        arquivo = self.pasta / "entrada.jsonl"
        arquivo.write_text(json.dumps(exemplo()) + "\n{", encoding="utf-8")
        ambiente = dict(os.environ, HOME=str(self.pasta), LOCALAPPDATA=str(self.pasta))
        for chave in ("gravados", "ids_existentes"):
            resultado = subprocess.run(
                [sys.executable, "enviar_banco.py", str(arquivo)],
                check=False,
                env=ambiente,
                capture_output=True,
                text=True,
            )
            self.assertEqual(resultado.returncode, 1)
            self.assertEqual(resultado.stderr, "")
            self.assertEqual(json.loads(resultado.stdout), {chave: 1, "revisao": 1})

    def test_rollback(self):
        db = self.abrir()
        db.execute("""CREATE TRIGGER falhar BEFORE INSERT ON prontuarios
            WHEN NEW.quantidade_paginas = 9 BEGIN SELECT RAISE(ABORT, 'teste'); END""")
        itens = [exemplo(i) for i in range(502)]
        itens[-1]["quantidade_paginas"] = 9
        with self.assertRaises(sqlite3.IntegrityError):
            enviar(db, itens)
        self.assertEqual(
            self.abrir().execute("SELECT count(*) FROM prontuarios").fetchone(), (500,)
        )

    def test_sqlite(self):
        self.assertFalse(caminho_banco().exists())
        self.assertEqual(sum(historico().values()), 0)
        self.assertFalse(caminho_banco().exists())
        db = self.abrir()
        self.assertEqual(enviar(db, [exemplo()]), {"gravados": 1})
        db.close()
        db = self.abrir()
        self.assertEqual(
            enviar(db, [{**exemplo(), "quantidade_paginas": 9}, exemplo(2)]),
            {"gravados": 1, "ids_existentes": 1},
        )
        self.assertEqual(enviar(db, [exemplo()]), {"ids_existentes": 1})
        linhas = db.execute(
            "SELECT * FROM prontuarios ORDER BY id_processamento"
        ).fetchall()
        self.assertEqual(len(linhas), 2)
        self.assertEqual(
            linhas[0][:-1],
            (
                exemplo()["id"],
                "Paciente Fictício",
                "01234567890",
                "2025-04-02",
                "000056",
                "001234",
                "Convênio Teste",
                "Equipe Sintética",
                120,
            ),
        )
        self.assertTrue(linhas[0][-1])
        self.assertEqual(historico()["hoje"], 2)
        with patch(
            "same.infra.sqlite.pasta_usuario", return_value=self.pasta / "outro"
        ):
            self.assertEqual(sum(historico().values()), 0)
            self.assertEqual(enviar(self.abrir(), [exemplo()]), {"gravados": 1})

    def test_migracao(self):
        db = self.abrir()
        origem = MagicMock()
        item = exemplo()
        linha = {**item, **item["internacao"], "criado_em": datetime(2020, 2, 1, 11)}
        origem.cursor.return_value.__enter__.return_value.__iter__.return_value = [
            linha,
            {**linha, "cpf": "invalido"},
        ]
        self.assertEqual(migrar(origem, db), {"gravados": 1, "revisao": 1})
        origem.start_transaction.assert_called_once_with(readonly=True)
        self.assertEqual(
            db.execute("SELECT criado_em FROM prontuarios").fetchone(),
            ("2020-02-01 11:00:00",),
        )
        self.assertEqual(historico()["anteriores"], 1)
        self.assertEqual(migrar(origem, db), {"ids_existentes": 1, "revisao": 1})
