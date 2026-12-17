"""Acesso somente leitura ao cadastro hospitalar."""

import re
from datetime import datetime

import firebirdsql

from .config import carregar

# EXISTS preserva o vínculo com FCCTAEXT sem multiplicar atendimentos por remessa.
CONSULTA = """
SELECT FIRST 2 PA.PRONT, RI.REG, PA.NOME, PA.CPF, CA.DATA_HORA_ENTRADA, CONV.NOME, CA.TP_ATENDIMENTO
FROM ATCABECATEND CA
JOIN RICADINT RI ON RI.ID_ATCABECATEND = CA.ID
JOIN RICADPAC PA ON PA.ID = CA.ID_RICADPAC
JOIN TBCONVEN CONV ON RI.CONV = CONV.COD
WHERE RI.PRONT = ? AND RI.REG = ? AND CA.TP_ATENDIMENTO = 'I'
UNION ALL
SELECT FIRST 2 PA.PRONT, RE.REG, PA.NOME, PA.CPF, CA.DATA_HORA_ENTRADA, CONV.NOME, CA.TP_ATENDIMENTO
FROM ATCABECATEND CA
JOIN RECADATE RE ON RE.ID_ATCABECATEND = CA.ID
JOIN RICADPAC PA ON PA.ID = CA.ID_RICADPAC
JOIN TBCONVEN CONV ON RE.CONV = CONV.COD
WHERE RE.PRONT = ? AND RE.REG = ? AND CA.TP_ATENDIMENTO = 'E'
AND EXISTS (SELECT 1 FROM FCCTAEXT EXT WHERE EXT.MATRICULA = RE.MATRICULA)
"""


class ConfiguracaoIncompleta(ValueError):
    pass


def conectar_hospital():
    ambiente = carregar()
    campos = ("HOST", "DATABASE", "USER", "PASSWORD")
    config = {campo.lower(): ambiente.get("FIREBIRD_" + campo) for campo in campos}
    if not all(config.values()):
        raise ConfiguracaoIncompleta(
            [f"FIREBIRD_{k.upper()}" for k, v in config.items() if not v]
        )
    tempo = int(ambiente.get("FIREBIRD_TIMEOUT", "10"))
    porta = int(ambiente.get("FIREBIRD_PORT", "3050"))
    if not 1 <= porta <= 65535 or tempo <= 0:
        raise ValueError("configuracao_invalida")
    return firebirdsql.connect(
        **config,
        port=porta,
        charset=ambiente.get("FIREBIRD_CHARSET", "UTF8").upper(),
        readonly=True,
        timeout=tempo,
        statement_timeout=tempo,
    )


def corresponde(valor, chave):
    # Uma coluna numérica não guarda zeros à esquerda. Colunas textuais guardam.
    if isinstance(valor, int):
        return valor == int(chave)
    return isinstance(valor, str) and valor.strip() == chave


def consultar(cursor, prontuario, registro):
    par = (prontuario, registro)
    if not all(isinstance(v, str) and re.fullmatch(r"[0-9]{1,50}", v) for v in par):
        return "chaves_invalidas", None
    cursor.execute(CONSULTA, par + par)
    linhas = cursor.fetchall()
    if not linhas:
        return "nao_encontrado", None
    if len(linhas) > 1:
        return "ambiguo", None
    pront, reg, nome, cpf, entrada, convenio, tipo = linhas[0]
    if not corresponde(pront, prontuario) or not corresponde(reg, registro):
        return "chaves_divergentes", None
    return "encontrado", {
        "prontuario": prontuario,
        "registro": registro,
        "nome_paciente": nome,
        "cpf": str(cpf).strip() if cpf is not None else None,
        "data_internacao": entrada.date() if isinstance(entrada, datetime) else entrada,
        "convenio": convenio,
        "tipo_atendimento": tipo,
    }
