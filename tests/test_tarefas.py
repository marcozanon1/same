import json
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from same.servicos import triar, validar_triagem
from same.tarefas import Tarefa
from tests.test_enviar_banco import exemplo
from tests.test_hospital import LINHA
from tests.test_processar import ficha


class TesteTarefas(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.saida = self.pasta / "lote.jsonl"

    def test_ocr_em_segundo_plano(self):
        ficha().save(self.pasta / "privado.pdf", resolution=216)
        tarefa = Tarefa(triar, self.pasta, processos=1, saida=self.saida)
        final = tarefa.aguardar(30)
        self.assertEqual(final.estado, "concluida")
        self.assertEqual(final.processados, 1)
        self.assertEqual(final.totais["candidato"], 1)
        self.assertNotIn("privado", repr(final))
        self.assertNotIn("001234", repr(final))
        conteudo = self.saida.read_bytes()
        repetida = Tarefa(triar, self.pasta, saida=self.saida).aguardar(5)
        self.assertEqual(repetida.erro, "saida_existente")
        self.assertEqual(self.saida.read_bytes(), conteudo)

    def test_progresso_cancelamento(self):
        iniciou, liberar = Event(), Event()

        def operacao(*, controle):
            controle.atualizar({"candidato": 2, "erro_pdf": 1})
            iniciou.set()
            liberar.wait(5)
            controle.verificar()
            return {}

        tarefa = Tarefa(operacao)
        try:
            self.assertTrue(iniciou.wait(5))
            parcial = tarefa.progresso()
            self.assertEqual(parcial.estado, "executando")
            self.assertEqual(parcial.processados, 3)
            parcial.totais.clear()
            tarefa.cancelar()
            self.assertEqual(tarefa.progresso().estado, "cancelando")
        finally:
            liberar.set()
        final = tarefa.aguardar(5)
        self.assertEqual(final.estado, "cancelada")
        self.assertEqual(final.totais["candidato"], 2)

    @patch("same.servicos.conectar")
    @patch("same.servicos.conectar_hospital")
    def test_simulacao_sem_mysql(self, conectar_fb, conectar_mysql):
        self.saida.write_text(json.dumps(exemplo()))
        cursor = conectar_fb.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [LINHA]
        final = Tarefa(validar_triagem, self.saida).aguardar(5)
        self.assertEqual(final.totais, {"validados": 1})
        conectar_mysql.assert_not_called()
        conectar_fb.return_value.close.assert_called_once()

    @patch("same.servicos.conectar")
    @patch("same.servicos.conectar_hospital")
    def test_cancelar_antes_da_gravacao(self, conectar_fb, conectar_mysql):
        self.saida.write_text(json.dumps(exemplo()))
        iniciou, liberar = Event(), Event()

        def resposta():
            iniciou.set()
            liberar.wait(5)
            return [LINHA]

        cursor = conectar_fb.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchall.side_effect = resposta
        tarefa = Tarefa(validar_triagem, self.saida, gravar=True)
        try:
            self.assertTrue(iniciou.wait(5))
            tarefa.cancelar()
        finally:
            liberar.set()
        self.assertEqual(tarefa.aguardar(5).estado, "cancelada")
        conectar_mysql.return_value.__enter__.return_value.cursor.assert_not_called()
        conectar_fb.return_value.close.assert_called_once()

    def test_erros_sem_dados_sensiveis(self):
        def falha(*, controle):
            raise ValueError("dados confidenciais")

        final = Tarefa(falha).aguardar(5)
        self.assertEqual(final.estado, "falha")
        self.assertNotIn("confidenciais", repr(final))
