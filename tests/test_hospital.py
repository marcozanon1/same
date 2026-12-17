import os
import unittest
from datetime import date, datetime
from unittest.mock import MagicMock, patch

from same.atendimentos import processar_lote
from same.infra.firebird import CONSULTA, conectar_hospital, consultar
from tests.test_enviar_banco import exemplo

LINHA = (
    1234,
    56,
    "Paciente Teste",
    "01234567890",
    datetime(2025, 4, 2, 11),
    "Teste",
    "I",
)


class TesteHospital(unittest.TestCase):
    def setUp(self):
        self.fb = MagicMock()
        self.cursor = self.fb.cursor.return_value.__enter__.return_value
        self.cursor.fetchall.return_value = [LINHA]

    @patch.dict(
        os.environ,
        {
            "FIREBIRD_HOST": "localhost",
            "FIREBIRD_DATABASE": "teste",
            "FIREBIRD_USER": "leitor",
            "FIREBIRD_PASSWORD": "teste",
            "FIREBIRD_TIMEOUT": "7",
        },
        clear=True,
    )
    @patch("same.infra.config.dotenv_values", return_value={})
    @patch("same.infra.firebird.firebirdsql.connect")
    def test_conexao(self, conectar, _):
        conectar_hospital()
        self.assertTrue(conectar.call_args.kwargs["readonly"])
        self.assertEqual(conectar.call_args.kwargs["timeout"], 7)
        self.assertEqual(conectar.call_args.kwargs["statement_timeout"], 7)

    def test_consulta(self):
        par = ("001234", "000056")
        estado, dados = consultar(self.cursor, *par)
        self.assertEqual(estado, "encontrado")
        self.cursor.execute.assert_called_once_with(CONSULTA, par * 2)
        self.assertEqual(dados["data_internacao"], date(2025, 4, 2))
        self.assertEqual((dados["prontuario"], dados["registro"]), par)

    def test_chaves_invalidas(self):
        self.assertEqual(consultar(self.cursor, "1234", "")[0], "chaves_invalidas")
        self.cursor.execute.assert_not_called()

    def test_revisao(self):
        for linhas, estado in [
            ([], "nao_encontrado"),
            ([LINHA, LINHA], "ambiguo"),
            ([(1234, 57, *LINHA[2:])], "chaves_divergentes"),
            ([(1234, 56, "Teste", None, *LINHA[4:])], "dados_incompletos_ou_invalidos"),
        ]:
            self.cursor.fetchall.return_value = linhas
            banco = MagicMock()
            self.assertEqual(processar_lote(self.fb, [exemplo()], banco), {estado: 1})
            banco.executemany.assert_not_called()

    def test_cache_por_par(self):
        itens = [exemplo(), exemplo(2), {**exemplo(3), "registro": "000057"}]
        self.cursor.fetchall.side_effect = [[LINHA], [(1234, 57, *LINHA[2:])]]
        self.assertEqual(processar_lote(self.fb, itens), {"validados": 3})
        self.assertEqual(self.cursor.execute.call_count, 2)
        self.fb.rollback.assert_called_once()

    def test_timeout(self):
        self.cursor.execute.side_effect = TimeoutError()
        banco = MagicMock()
        with self.assertRaises(TimeoutError):
            processar_lote(self.fb, [exemplo()], banco)
        banco.executemany.assert_not_called()
