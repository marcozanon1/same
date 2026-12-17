"""Organização de PDFs validados por tipo, ano e mês de entrada."""

import hashlib
import os
import re
import shutil
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile
from unicodedata import category

from .dominio import Documento
from .infra.arquivos import assinatura

TIPOS = {"I": "interno", "E": "externo"}


def limpar(valor):
    texto = "".join(c for c in valor if category(c) not in {"Cc", "Cf"})
    texto = re.sub(r'[<>:"/\\|?*]', "-", texto)
    texto = " ".join(texto.split()).strip(" .")
    if not texto:
        raise ValueError("campo_vazio")
    return texto


def nome_final(doc: Documento):
    dados = doc.internacao
    return (
        "_".join(
            (
                limpar(dados.nome_paciente),
                dados.cpf,
                dados.data_internacao.isoformat(),
                doc.registro,
                doc.prontuario,
                limpar(dados.convenio),
            )
        )
        + ".pdf"
    )


def conferir_pasta(pasta, criar):
    if criar:
        pasta.mkdir(mode=0o700, exist_ok=True)
    if (
        pasta.is_symlink()
        or pasta.is_junction()
        or (pasta.exists() and not pasta.is_dir())
    ):
        raise ValueError("pasta_invalida")


def preparar_pastas(raiz, ano):
    conferir_pasta(raiz, True)
    for tipo in TIPOS.values():
        conferir_pasta(raiz / tipo, True)
        conferir_pasta(raiz / tipo / ano, True)
        for mes in range(1, 13):
            conferir_pasta(raiz / tipo / ano / str(mes), True)


def publicar(origem, destino, resumo, controle):
    # O temporário fica na unidade de destino, inclusive em compartilhamentos.
    temporario = None
    try:
        with (
            origem.open("rb") as entrada,
            NamedTemporaryFile(dir=destino.parent, delete=False) as saida,
        ):
            temporario = Path(saida.name)
            shutil.copyfileobj(entrada, saida, length=1024 * 1024)
            saida.flush()
            os.fsync(saida.fileno())
        if assinatura(temporario) != resumo:
            raise OSError("copia_divergente")
        controle.verificar()
        # No Windows rename recusa destino existente. Em POSIX use link exclusivo.
        if os.name == "nt":
            temporario.rename(destino)
            temporario = None
            return
        os.link(temporario, destino)
    finally:
        if temporario is not None:
            temporario.unlink(missing_ok=True)


class Organizador:
    def __init__(self, origem: Path, aplicar, controle, destino=None):
        self.origem = origem.resolve(strict=True)
        if not self.origem.is_dir():
            raise ValueError("origem_invalida")
        self.raiz = (
            destino.absolute() if destino is not None else self.origem / "prontuarios"
        )
        if not self.raiz.parent.is_dir():
            raise ValueError("base_invalida")
        self.aplicar = aplicar
        self.controle = controle
        self.anos = set()
        self.previstos = set()

    def __call__(self, item, doc):
        arquivo = item.get("arquivo")
        if (
            not isinstance(arquivo, str)
            or Path(arquivo).name != arquivo
            or Path(arquivo).suffix.lower() != ".pdf"
            or "\\" in arquivo
            or ":" in arquivo
            or "\x00" in arquivo
        ):
            return "origem_invalida"
        tipo = TIPOS.get(doc.internacao.tipo_atendimento)
        if not tipo:
            return "tipo_invalido"
        try:
            return self._organizar(self.origem / arquivo, doc, tipo, item.get("sha256"))
        except FileExistsError:
            return "colisao"
        except ValueError:
            return "destino_invalido"
        except OSError:
            return "erro_arquivo"

    def _organizar(self, origem, doc, tipo, resumo):
        data = doc.internacao.data_internacao
        ano, mes = f"{data.year:04d}", str(data.month)
        pasta = self.raiz / tipo / ano / mes
        for diretorio in (self.raiz, self.raiz / tipo, pasta.parent, pasta):
            conferir_pasta(diretorio, False)
        nome = nome_final(doc)
        tamanho = (
            len(nome.encode("utf-16-le")) // 2
            if os.name == "nt"
            else len(os.fsencode(nome))
        )
        if tamanho > 255:
            return "nome_longo"
        destino = pasta / nome
        if destino.is_symlink():
            return "colisao"
        try:
            info = origem.lstat()
        except FileNotFoundError:
            if resumo and destino.is_file() and assinatura(destino) == resumo:
                return "ja_organizados"
            return "origem_ausente"
        if not stat.S_ISREG(info.st_mode):
            return "origem_invalida"
        # Na simulação, guarde apenas o resumo de cada destino.
        chave = hashlib.sha256(os.fsencode(os.path.normcase(destino))).digest()
        if origem == destino:
            return "ja_organizados"
        if destino.exists() or chave in self.previstos:
            return "colisao"
        atual = assinatura(origem)
        if resumo is not None and atual != resumo:
            return "arquivo_alterado"
        self.controle.verificar()
        if not self.aplicar:
            self.previstos.add(chave)
            return "simulados"
        if ano not in self.anos:
            preparar_pastas(self.raiz, ano)
            self.anos.add(ano)
        self.controle.verificar()
        publicar(origem, destino, atual, self.controle)
        try:
            if assinatura(destino) != atual:
                return "revisao_movimento"
            depois = origem.lstat()
            if (
                not os.path.samestat(info, depois)
                or info.st_mtime_ns != depois.st_mtime_ns
                or info.st_size != depois.st_size
            ):
                return "revisao_movimento"
            origem.unlink()
        except OSError:
            return "revisao_movimento"
        return "movidos"
