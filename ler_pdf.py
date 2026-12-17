import argparse

import pypdfium2 as pdfium
import pytesseract


def ler_pagina(pagina):
    texto = pagina.get_textpage().get_text_bounded().strip()
    if texto:
        return texto
    imagem = pagina.render(scale=300 / 72).to_pil()
    return pytesseract.image_to_string(imagem, lang="por").strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extrai texto de um PDF com OCR em português.")
    parser.add_argument("arquivo")
    args = parser.parse_args()
    with pdfium.PdfDocument(args.arquivo) as documento:
        for pagina in documento:
            print(ler_pagina(pagina))
            pagina.close()
