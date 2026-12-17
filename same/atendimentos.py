"""Validação e envio em blocos, com conexões de uso exclusivo da tarefa."""

from collections import Counter
from itertools import batched

from .dominio import Documento
from .infra.firebird import consultar
from .infra.sqlite import gravar_lote
from .tarefas import Controle

TAMANHO_LOTE = 500


def enviar(conexao, documentos, *, controle=None):
    """Recebe um iterável de dicionários, preservando o ID gerado pela triagem."""
    controle = controle or Controle()
    totais = Counter()
    for lote in batched(documentos, TAMANHO_LOTE):
        controle.verificar()
        valores = []
        for item in lote:
            try:
                valores.append(Documento.model_validate(item))
            except ValueError:
                totais["revisao"] += 1
        controle.verificar()
        if valores:
            totais.update(gravar_lote(conexao, valores))
        controle.atualizar(totais)
    return totais


def processar_lote(firebird, itens, banco=None, *, controle=None, organizar=None):
    controle = controle or Controle()
    totais = Counter()
    for lote in batched(itens, TAMANHO_LOTE):
        cache = {}
        validados = []
        with firebird.cursor() as cursor:
            for item in lote:
                controle.verificar()
                if not isinstance(item, dict) or item.get("estado") != "candidato":
                    totais["triagem_pendente"] += 1
                    continue
                par = (item.get("prontuario"), item.get("registro"))
                if not all(isinstance(v, str) for v in par):
                    totais["chaves_invalidas"] += 1
                    continue
                if par not in cache:
                    cache[par] = consultar(cursor, *par)
                estado, dados = cache[par]
                if dados is None:
                    totais[estado] += 1
                    continue
                documento = {**item, "internacao": dados}
                try:
                    valores = Documento.model_validate(documento)
                except ValueError:
                    totais["dados_incompletos_ou_invalidos"] += 1
                    continue
                validados.append((item, valores))
        firebird.rollback()
        controle.verificar()
        if organizar is not None:
            for item, doc in validados:
                controle.verificar()
                totais[organizar(item, doc)] += 1
        elif banco is None:
            totais["validados"] += len(validados)
        elif validados:
            totais.update(gravar_lote(banco, [doc for _, doc in validados]))
        controle.atualizar(totais)
    return totais
