"""Interpretação dos campos de texto, independente da origem do PDF."""

import re
import unicodedata

from .dominio import Resultado

ROTULO = re.compile(r"\b(prontuario|registro)\b")
NUMERO = re.compile(r"[ .:\t-]*([0-9]+)(?![ \t]+[0-9?])(?=$|\s|[|;,])")


def identificar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    campos = {"prontuario": set(), "registro": set()}
    for rotulo in ROTULO.finditer(texto):
        valor = NUMERO.match(texto, rotulo.end())
        campos[rotulo[1]].add(valor[1] if valor else None)

    if any(len(valores) > 1 for valores in campos.values()):
        return Resultado("revisao_conflito")
    if not all(campos.values()):
        return Resultado("revisao_incompleto")
    if any(None in valores for valores in campos.values()):
        return Resultado("revisao_ilegivel")
    return Resultado("candidato", campos["prontuario"].pop(), campos["registro"].pop())


def identificar_digitalizador(texto):
    nomes = set()
    for trecho in re.split(
        r"\bDOCUMENTO\s+DIGITALIZADO\s+POR\s*:", texto, flags=re.IGNORECASE
    )[1:]:
        trecho = re.split(r"\bSETOR\s*:", trecho, maxsplit=1, flags=re.IGNORECASE)[0]
        nome = (
            " ".join(trecho.strip().splitlines()[0].split()) if trecho.strip() else ""
        )
        if not re.fullmatch(r"[^\W\d_]+(?:[ ’'-][^\W\d_]+)*", nome):
            return None
        nomes.add(nome)
    return nomes.pop() if len(nomes) == 1 else None
