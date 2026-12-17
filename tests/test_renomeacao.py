import json
import os
import tempfile
import unittest
from concurrent.futures import CancelledError
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from same.infra.arquivos import assinatura
from same.servicos import organizar_triagem
from same.tarefas import Controle
from tests.test_enviar_banco import exemplo
from tests.test_hospital import LINHA
from tests.test_processar import ficha


class TesteOrganizacao(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.raiz = self.pasta / "prontuarios"
        self.pdf = self.pasta / "privado.PDF"
        ficha().save(self.pdf, resolution=216)
        self.conteudo = self.pdf.read_bytes()
        self.lote = self.pasta / "lote.jsonl"
        self.item = {
            **exemplo(),
            "arquivo": self.pdf.name,
            "sha256": assinatura(self.pdf),
        }
        conectar = self.enterContext(patch("same.servicos.conectar_hospital"))
        self.cursor = conectar.return_value.cursor.return_value.__enter__.return_value
        self.cursor.fetchall.return_value = [LINHA]
        self.destino = (
            self.raiz
            / "interno/2025/4/Paciente Teste_01234567890_2025-04-02_000056_001234_Teste.pdf"
        )

    def executar(self, aplicar=True, controle=None):
        self.lote.write_text(json.dumps(self.item))
        return organizar_triagem(
            self.lote, self.pasta, aplicar=aplicar, controle=controle
        )

    def test_simular_mover_repetir(self):
        self.assertEqual(self.executar(False), {"simulados": 1})
        self.assertFalse(self.raiz.exists())
        self.assertEqual(self.executar(), {"movidos": 1})
        self.assertFalse(self.pdf.exists())
        self.assertEqual(self.destino.read_bytes(), self.conteudo)
        for tipo in ("interno", "externo"):
            self.assertEqual(
                {p.name for p in (self.raiz / tipo / "2025").iterdir()},
                {str(i) for i in range(1, 13)},
            )
        self.assertEqual(self.executar(), {"ja_organizados": 1})

    def test_externo_dezembro(self):
        self.cursor.fetchall.return_value = [
            (
                1234,
                56,
                "João  Teste",
                LINHA[3],
                datetime(2024, 12, 31, 23),
                "A/B:*",
                "E",
            )
        ]
        self.assertEqual(self.executar(), {"movidos": 1})
        destino = (
            self.raiz
            / "externo/2024/12/João Teste_01234567890_2024-12-31_000056_001234_A-B--.pdf"
        )
        self.assertEqual(destino.read_bytes(), self.conteudo)

    def test_colisao_concorrente(self):
        operacao = "rename" if os.name == "nt" else "link"
        publicar = getattr(os, operacao)

        def concorrer(origem, destino, **kwargs):
            destino.write_bytes(b"outro")
            publicar(origem, destino, **kwargs)

        with patch.object(os, operacao, side_effect=concorrer):
            self.assertEqual(self.executar(), {"colisao": 1})
        self.assertEqual(self.executar(False), {"colisao": 1})
        self.assertEqual(self.destino.read_bytes(), b"outro")
        self.assertEqual(self.pdf.read_bytes(), self.conteudo)

    def test_origem_e_destino_invalidos(self):
        self.item["arquivo"] = "../privado.PDF"
        self.assertEqual(self.executar(), {"origem_invalida": 1})
        self.item["arquivo"] = self.pdf.name
        self.raiz.symlink_to(self.pasta, target_is_directory=True)
        self.assertEqual(self.executar(), {"destino_invalido": 1})
        self.assertFalse((self.pasta / "interno").exists())
        self.assertEqual(self.pdf.read_bytes(), self.conteudo)

    def test_revisao(self):
        for linha, erro in [
            ((*LINHA[:-1], None), "tipo_invalido"),
            ((*LINHA[:2], "Á" * 150, *LINHA[3:]), "nome_longo"),
            ((*LINHA[:2], "\x00", *LINHA[3:]), "destino_invalido"),
            ((*LINHA[:4], None, *LINHA[5:]), "dados_incompletos_ou_invalidos"),
        ]:
            self.cursor.fetchall.return_value = [linha]
            self.assertEqual(self.executar(), {erro: 1})
        self.assertEqual(self.pdf.read_bytes(), self.conteudo)

    def test_troca_de_arquivo(self):
        self.pdf.write_bytes(b"troca")
        self.assertEqual(self.executar(), {"arquivo_alterado": 1})
        self.assertFalse(self.raiz.exists())

    def test_falha_remocao(self):
        unlink = Path.unlink

        def remover(arquivo, **kwargs):
            if arquivo == self.pdf:
                raise PermissionError
            unlink(arquivo, **kwargs)

        with patch.object(Path, "unlink", remover):
            self.assertEqual(self.executar(), {"revisao_movimento": 1})
        self.assertEqual(self.destino.read_bytes(), self.conteudo)
        self.assertEqual(self.pdf.read_bytes(), self.conteudo)

    def test_cancelar(self):
        controle = Controle()

        def cancelar():
            controle.cancelar()
            return [LINHA]

        self.cursor.fetchall.side_effect = cancelar
        with self.assertRaises(CancelledError):
            self.executar(controle=controle)
        self.assertFalse(self.raiz.exists())
        self.assertEqual(self.pdf.read_bytes(), self.conteudo)

    def test_destino_separado(self):
        base = self.pasta / "DIGITALIZADOS COM OCR"
        base.mkdir()
        raiz = base / "prontuarios"
        self.cursor.fetchall.return_value = [
            (*LINHA[:4], datetime(2020, 12, 10), *LINHA[5:])
        ]
        self.lote.write_text(json.dumps(self.item))
        totais = organizar_triagem(self.lote, self.pasta, destino=raiz, aplicar=True)
        self.assertEqual(totais, {"movidos": 1})
        destino = next((raiz / "interno/2020/12").glob("*.pdf"))
        self.assertEqual(destino.read_bytes(), self.conteudo)
        self.assertFalse(self.pdf.exists())
        self.assertFalse(self.raiz.exists())

    def test_copia_incompleta(self):
        with patch("same.renomeacao.shutil.copyfileobj"):
            self.assertEqual(self.executar(), {"erro_arquivo": 1})
        self.assertEqual(self.pdf.read_bytes(), self.conteudo)
        self.assertFalse(list(self.destino.parent.iterdir()))
