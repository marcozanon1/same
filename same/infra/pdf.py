"""Leitura de documentos com PDFium e Tesseract."""

import os
import re
import sys
from dataclasses import replace
from pathlib import Path

import pypdfium2 as pdfium
import pytesseract

from ..dominio import Resultado
from ..identificacao import identificar, identificar_digitalizador

if getattr(sys, "frozen", False):
    pasta_ocr = Path(sys.executable).parent / "tesseract"
    pytesseract.pytesseract.tesseract_cmd = str(pasta_ocr / "tesseract.exe")
    os.environ["TESSDATA_PREFIX"] = str(pasta_ocr / "tessdata")


def texto_ocr(imagem, *, validar_nome=False):
    dados = pytesseract.image_to_data(
        imagem,
        lang="por",
        config="--psm 6",
        timeout=30,
        output_type=pytesseract.Output.DICT,
    )
    linhas = {}
    for i, palavra in enumerate(dados["text"]):
        if not palavra:
            continue
        chave = tuple(dados[campo][i] for campo in ("block_num", "par_num", "line_num"))
        # Conserve o rótulo, mas não aceite algarismos de baixa confiança.
        if float(dados["conf"][i]) < 80:
            if validar_nome:
                palavra = "?"
            else:
                palavra = re.sub(r"[0-9]", "?", palavra)
        linhas.setdefault(chave, []).append(palavra)
    return "\n".join(" ".join(linha) for linha in linhas.values())


def ler_ocr(pagina, regiao=None, *, validar_nome=False):
    largura, altura = pagina.get_size()
    # Margens de PDFium na ordem esquerda, inferior, direita, superior.
    cortes = {
        "cabecalho": (largura * 0.54, altura * 0.83, largura * 0.04, altura * 0.114),
        "assinatura": (largura * 0.05, altura * 0.74, largura * 0.05, altura * 0.18),
        None: (0, 0, 0, 0),
    }
    escala = min(3.5, 3500 / max(largura, altura))
    bitmap = pagina.render(scale=escala, grayscale=True, crop=cortes[regiao])
    try:
        with bitmap.to_pil() as imagem:
            return texto_ocr(imagem, validar_nome=validar_nome)
    finally:
        bitmap.close()


def texto_nativo(pagina):
    camada = pagina.get_textpage()
    try:
        return camada.get_text_bounded()
    finally:
        camada.close()


def ler_pagina(pagina, completo, *, unica=False):
    texto = texto_nativo(pagina)
    nativo = identificar(texto)
    nome = identificar_digitalizador(texto) if unica else None
    if nativo.estado == "revisao_conflito":
        return replace(nativo, digitalizador=nome)
    if not completo:
        if nativo.estado == "candidato" or nome:
            return replace(nativo, digitalizador=nome)
        resultado = identificar(ler_ocr(pagina, "cabecalho"))
        if resultado.estado != "revisao_incompleto":
            return resultado
    texto = ler_ocr(pagina)
    resultado = identificar(texto)
    if nativo.estado == resultado.estado == "candidato" and nativo != resultado:
        resultado = Resultado("revisao_conflito")
    if unica:
        nome = nome or identificar_digitalizador(texto)
    return replace(resultado, digitalizador=nome)


def ler_digitalizador(pagina, completo):
    nome = identificar_digitalizador(texto_nativo(pagina))
    if nome:
        return nome
    if not completo:
        nome = identificar_digitalizador(
            ler_ocr(pagina, "assinatura", validar_nome=True)
        )
        if nome:
            return nome
    return identificar_digitalizador(ler_ocr(pagina, validar_nome=True))


def analisar(caminho, completo=False):
    try:
        with pdfium.PdfDocument(caminho) as pdf:
            total = len(pdf)
            if not total:
                return Resultado("erro_pdf")
            primeira = pdf[0]
            try:
                resultado = ler_pagina(primeira, completo, unica=total == 1)
                resultado = replace(resultado, quantidade_paginas=total)
            finally:
                primeira.close()
            if total == 1:
                return resultado
            ultima = pdf[total - 1]
            try:
                nome = ler_digitalizador(ultima, completo)
            finally:
                ultima.close()
            return replace(resultado, digitalizador=nome)
    except (pdfium.PdfiumError, OSError, ValueError, ZeroDivisionError):
        return Resultado("erro_pdf")
    except RuntimeError:
        return Resultado("erro_ocr")


def listar_pdfs(pasta):
    with os.scandir(pasta) as entradas:
        for item in entradas:
            if item.name.lower().endswith(".pdf") and item.is_file(
                follow_symlinks=False
            ):
                yield Path(item.path)


def configurar_worker():
    # Protege também as imagens temporárias geradas pelo pytesseract.
    os.umask(0o077)
    os.environ["OMP_THREAD_LIMIT"] = "1"


def verificar_ocr():
    if "por" not in pytesseract.get_languages():
        raise RuntimeError("tesseract_por_ausente")
