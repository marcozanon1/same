"""Modelos e validações compartilhados pelas etapas do SAME."""

import re
from dataclasses import dataclass
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


@dataclass(frozen=True)
class Resultado:
    estado: str
    prontuario: str | None = None
    registro: str | None = None
    digitalizador: str | None = None
    quantidade_paginas: int | None = None


Chave = Annotated[str, Field(pattern=r"^[0-9]{1,50}$")]
Nome = Annotated[str, Field(min_length=1, max_length=255)]


class Internacao(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nome_paciente: Nome
    cpf: str
    data_internacao: date
    registro: Chave
    prontuario: Chave
    convenio: str = Field(min_length=1, max_length=150)
    tipo_atendimento: Literal["I", "E"] | None = None

    @field_validator("cpf")
    @classmethod
    def validar_cpf(cls, valor):
        if not re.fullmatch(r"[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}", valor):
            raise ValueError("formato_cpf")
        cpf = valor.replace(".", "").replace("-", "")
        if len(set(cpf)) == 1:
            raise ValueError("cpf_invalido")
        for i in (9, 10):
            soma = sum(int(cpf[j]) * (i + 1 - j) for j in range(i))
            if (soma * 10 % 11) % 10 != int(cpf[i]):
                raise ValueError("cpf_invalido")
        return cpf

    @field_validator("data_internacao", mode="before")
    @classmethod
    def validar_data(cls, valor):
        if type(valor) is date:
            return valor
        if not isinstance(valor, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}", valor
        ):
            raise ValueError("formato_data")
        return date.fromisoformat(valor)


class Documento(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    id: str = Field(pattern=r"^[a-f0-9]{32}$")
    estado: Literal["candidato"]
    prontuario: Chave
    registro: Chave
    digitalizador: Nome
    quantidade_paginas: int = Field(strict=True, ge=1, le=4294967295)
    internacao: Internacao

    @model_validator(mode="after")
    def conferir_chaves(self):
        dados = self.internacao
        if (self.prontuario, self.registro) != (dados.prontuario, dados.registro):
            raise ValueError("chaves_divergentes")
        return self
