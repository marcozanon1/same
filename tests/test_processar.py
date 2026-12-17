import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, Mock, call, patch

from PIL import Image, ImageDraw, ImageFont

from same.dominio import Resultado
from same.identificacao import identificar, identificar_digitalizador
from same.infra.pdf import (
    analisar,
    ler_pagina,
    texto_ocr,
)


def ficha(vertical=False, registro="008765", y=340):
    imagem = Image.new("L", (1800, 2546), 255)
    lapis = ImageDraw.Draw(imagem)
    fonte = ImageFont.truetype("DejaVuSans.ttf", 28)
    x = 1190 if vertical else 1140
    lapis.text((x, y), "Prontuário: 001234", font=fonte, fill=0)
    pos = (x, y + 40) if vertical else (1460, y)
    lapis.text(pos, f"Registro: {registro}", font=fonte, fill=0)
    return imagem


class TesteLeitura(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.pdf = self.pasta / "sintetico.pdf"
        self.par = Resultado("candidato", "001234", "008765")
        ambiente = patch.dict(os.environ, OMP_THREAD_LIMIT="1")
        ambiente.start()
        self.addCleanup(ambiente.stop)

    def test_rotulos(self):
        self.assertEqual(
            identificar("PRONTUÁRIO ..:001234 Registro ....: 008765"), self.par
        )
        for texto in (
            "Prontuário: 12O3 Registro: 456",
            "Registro: 123",
            "Prontuário: 123 456 Registro: 89",
            "123 456",
            "Prontuário: 123 Registro: ███",
            "Prontuário: 123 Registro: 45 Registro: 54",
        ):
            self.assertNotEqual(identificar(texto).estado, "candidato")

    def test_texto_e_misto(self):
        pagina = Mock()
        camada = pagina.get_textpage.return_value
        with patch(
            "same.infra.pdf.ler_ocr", return_value="Prontuário: 001234 Registro: 008765"
        ) as ocr:
            camada.get_text_bounded.return_value = "Prontuário: 001234 Registro: 008765"
            self.assertEqual(ler_pagina(pagina, False), self.par)
            ocr.assert_not_called()
            camada.get_text_bounded.return_value = "Hospital Sintético"
            self.assertEqual(ler_pagina(pagina, False), self.par)
            ocr.assert_called_once_with(pagina, "cabecalho")

    def test_baixa_confianca(self):
        dados = {
            "text": ["Prontuário:", "001234", "Registro:", "008765"],
            "conf": [98, 37, 98, 99],
            "block_num": [1] * 4,
            "par_num": [1] * 4,
            "line_num": [1] * 4,
        }
        with patch("same.infra.pdf.pytesseract.image_to_data", return_value=dados):
            self.assertEqual(identificar(texto_ocr(None)).estado, "revisao_ilegivel")

    def test_lote(self):
        ficha().save(self.pdf, resolution=216)
        ficha(True).save(self.pasta / "vertical.PDF", resolution=216)
        (self.pasta / "invalido.pdf").write_bytes(b"nao e pdf")
        original = self.pdf.read_bytes()
        saida = self.pasta / "teste.jsonl"
        comando = [
            sys.executable,
            "processar.py",
            str(self.pasta),
            "--saida",
            str(saida),
            "-j",
            "2",
        ]
        proc = subprocess.run(
            comando, check=False, capture_output=True, text=True, timeout=60
        )
        self.assertEqual(proc.returncode, 1, proc.stderr)
        itens = [json.loads(linha) for linha in saida.read_text().splitlines()]
        self.assertEqual(len(itens), 3)
        self.assertEqual(json.loads(proc.stdout)["erro_pdf"], 1)
        self.assertEqual(
            [
                (i["prontuario"], i["registro"])
                for i in itens
                if i["estado"] == "candidato"
            ],
            [("001234", "008765")] * 2,
        )
        self.assertEqual(self.pdf.read_bytes(), original)
        self.assertEqual(saida.stat().st_mode & 0o777, 0o600)
        for privado in ("001234", "008765", "sintetico.pdf"):
            self.assertNotIn(privado, proc.stdout + proc.stderr)

    def test_so_extremos(self):
        for completo in (True, False):
            pdf = MagicMock()
            pdf.__len__.return_value = 1000
            with (
                patch("same.infra.pdf.pdfium.PdfDocument") as abrir,
                patch(
                    "same.infra.pdf.ler_pagina",
                    return_value=Resultado("revisao_ilegivel"),
                ),
                patch("same.infra.pdf.ler_digitalizador", return_value="ALICE TESTE"),
            ):
                abrir.return_value.__enter__.return_value = pdf
                resultado = analisar(self.pdf, completo)
            self.assertEqual(pdf.__getitem__.call_args_list, [call(0), call(999)])
            self.assertEqual(resultado.digitalizador, "ALICE TESTE")
            self.assertEqual(resultado.estado, "revisao_ilegivel")

    def test_identificacao(self):
        linha = "DOCUMENTO DIGITALIZADO POR: ANA DE SÁ"
        self.assertEqual(identificar_digitalizador(linha + " SETOR: SAME"), "ANA DE SÁ")
        for texto in (
            "Usuário: ALICE",
            linha + " ?",
            linha + "\nDOCUMENTO DIGITALIZADO POR: OUTRA PESSOA",
            "DOCUMENTO DIGITALIZADO POR:\nSETOR: SAME",
        ):
            self.assertIsNone(identificar_digitalizador(texto))

    def test_multipagina(self):
        folha = Image.new("L", (1800, 2546), 255)
        lapis = ImageDraw.Draw(folha)
        fonte = ImageFont.truetype("DejaVuSans.ttf", 36)
        lapis.text(
            (260, 510), "DOCUMENTO DIGITALIZADO POR: ALICE TESTE", font=fonte, fill=0
        )
        lapis.text((390, 555), "SETOR: SAME", font=fonte, fill=0)
        ficha().save(
            self.pdf,
            resolution=216,
            save_all=True,
            append_images=[ficha(registro="009876"), folha],
        )
        for completo in (False, True):
            self.assertEqual(
                analisar(self.pdf, completo),
                Resultado("candidato", "001234", "008765", "ALICE TESTE", 3),
            )

    def test_nao_busca_par_no_restante(self):
        Image.new("L", (1800, 2546), 255).save(
            self.pdf, resolution=216, save_all=True, append_images=[ficha(), ficha()]
        )
        self.assertEqual(
            analisar(self.pdf), Resultado("revisao_incompleto", quantidade_paginas=3)
        )

    def test_fora_do_cabecalho(self):
        ficha(y=1100).save(self.pdf, resolution=216)
        self.assertEqual(analisar(self.pdf), replace(self.par, quantidade_paginas=1))
