import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from same.servicos import triar_para_interface
from same.tarefas import Tarefa


class TesteSaida(unittest.TestCase):
    def test_parcial(self):
        pasta = self.enterContext(tempfile.TemporaryDirectory())
        arquivo = Path(pasta) / "lote.jsonl"

        def cancelar(pasta, *, saida, controle, **kwargs):
            saida.write_text("parcial")
            controle.cancelar()
            return {}

        with patch("same.servicos.triar", cancelar):
            tarefa = Tarefa(
                triar_para_interface,
                Path(pasta),
                saida=arquivo,
                processos=1,
                completo=False,
            )
            self.assertEqual(tarefa.aguardar(3).estado, "cancelada")
        self.assertFalse(arquivo.exists())
        self.assertTrue(arquivo.with_suffix(".parcial.jsonl").exists())


@unittest.skipUnless(
    os.name == "nt" or os.environ.get("DISPLAY"), "Requer tela gráfica"
)
class TesteJanela(unittest.TestCase):
    def setUp(self):
        import tkinter as tk

        from same.interface import Janela

        self.raiz = tk.Tk()
        self.addCleanup(self.raiz.destroy)
        self.j = Janela(self.raiz)
        self.pasta = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.saida = self.pasta / "lote.jsonl"
        self.j.origem.set(str(self.pasta))
        self.j.destino.set(str(self.pasta / "prontuarios"))
        self.raiz.update()

    def concluir(self):
        limite = time.monotonic() + 30
        while self.j.tarefa and time.monotonic() < limite:
            self.raiz.update()
            time.sleep(0.02)
        self.assertIsNone(self.j.tarefa)

    def test_triagem_real(self):
        from tests.test_processar import ficha

        ficha().save(self.pasta / "privado.pdf", resolution=216)
        with patch(
            "same.interface.filedialog.asksaveasfilename", return_value=str(self.saida)
        ):
            self.j.botoes["triagem"].invoke()
        self.assertEqual(self.j.botoes["gravar"]["state"], "disabled")
        self.concluir()
        self.assertEqual(self.j.arquivo.get(), str(self.saida))
        self.assertTrue(self.saida.is_file())
        self.assertEqual(self.j.quantidade["text"], "1")
        self.assertNotIn("privado", self.j.aviso["text"])
        self.assertEqual(self.j.botoes["validar"]["state"], "normal")

    def test_gravacao_e_historico(self):
        import json

        from tests.test_enviar_banco import exemplo
        from tests.test_hospital import LINHA

        self.saida.write_text(json.dumps(exemplo()))
        self.j.arquivo.set(str(self.saida))
        with (
            patch("same.infra.sqlite.pasta_usuario", return_value=self.pasta),
            patch.object(self.j, "confirmar", return_value=True),
            patch("same.servicos.conectar_hospital") as conectar,
        ):
            cursor = conectar.return_value.cursor.return_value.__enter__.return_value
            cursor.fetchall.return_value = [LINHA]
            self.j.botoes["gravar"].invoke()
            self.concluir()
            self.j.arquivo.set("")
            self.j.botoes["historico"].invoke()
            self.concluir()
            conectar.assert_called_once()
            self.assertEqual(self.j.quantidade["text"], "1")
            self.assertEqual(len(self.j.tabela.get_children()), 3)
            self.assertNotIn("Paciente", self.j.aviso["text"])

    def test_confirmacoes(self):
        self.j.arquivo.set(str(self.saida))
        with (
            patch.object(self.j, "confirmar", return_value=False) as confirmar,
            patch("same.interface.Tarefa") as tarefa,
        ):
            for acao in ("gravar", "mover"):
                self.j.botoes[acao].invoke()
            self.assertEqual(confirmar.call_count, 2)
            tarefa.assert_not_called()

    def test_simulacao_e_validacao(self):
        self.j.arquivo.set(str(self.saida))
        with (
            patch(
                "same.servicos.organizar_triagem", return_value={"simulados": 1}
            ) as organizar,
            patch(
                "same.servicos.validar_triagem", return_value={"validados": 1}
            ) as validar,
        ):
            self.j.botoes["simular"].invoke()
            self.concluir()
            self.assertFalse(organizar.call_args.kwargs["aplicar"])
            self.j.botoes["validar"].invoke()
            self.concluir()
            self.assertFalse(validar.call_args.kwargs["gravar"])

    def test_recusar_parcial(self):
        with (
            patch(
                "same.interface.filedialog.askopenfilename",
                return_value="lote.parcial.jsonl",
            ),
            patch("same.interface.messagebox.showwarning"),
        ):
            self.j.escolher(self.j.arquivo)
        self.assertFalse(self.j.arquivo.get())
        self.assertEqual(self.j.botoes["mover"]["state"], "disabled")
