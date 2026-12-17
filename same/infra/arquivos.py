"""Conferência do conteúdo sem carregar o PDF inteiro em memória."""

from hashlib import file_digest


def assinatura(caminho):
    with caminho.open("rb") as pdf:
        return file_digest(pdf, "sha256").hexdigest()
