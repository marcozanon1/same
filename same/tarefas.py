"""Execução local para interfaces que precisam manter a thread principal livre."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from threading import Event, Lock, Thread
from typing import Literal

type Estado = Literal["executando", "cancelando", "cancelada", "concluida", "falha"]


@dataclass(frozen=True)
class Progresso:
    estado: Estado
    processados: int
    totais: dict[str, int | float]
    erro: str | None = None


class Controle:
    """Cancelamento cooperativo e último resumo, sem uma fila de eventos por PDF."""

    def __init__(self):
        self._cancelar = Event()
        self._lock = Lock()
        self._progresso = Progresso("executando", 0, {})

    def verificar(self):
        if self._cancelar.is_set():
            raise CancelledError

    def cancelar(self):
        self._cancelar.set()

    def atualizar(self, totais):
        with self._lock:
            self._progresso = Progresso(
                "executando", sum(totais.values()), dict(totais)
            )

    def finalizar(self, estado: Estado, *, resumo=None, erro=None):
        with self._lock:
            anterior = self._progresso
            totais = anterior.totais if resumo is None else resumo
            self._progresso = Progresso(
                estado, anterior.processados, dict(totais), erro
            )

    def progresso(self) -> Progresso:
        with self._lock:
            p = self._progresso
            estado = (
                "cancelando"
                if p.estado == "executando" and self._cancelar.is_set()
                else p.estado
            )
            return Progresso(estado, p.processados, p.totais.copy(), p.erro)


class Tarefa:
    """Inicia uma operação que recebe controle= e retorna contagens agregadas."""

    def __init__(self, operacao: Callable, /, *args, **kwargs):
        self._controle = Controle()
        self._thread = Thread(
            target=self._executar, args=(operacao, args, kwargs), daemon=False
        )
        self._thread.start()

    def _executar(self, operacao, args, kwargs):
        try:
            self._controle.verificar()
            resumo = operacao(*args, **kwargs, controle=self._controle)
            self._controle.finalizar("concluida", resumo=resumo)
        except CancelledError:
            self._controle.finalizar("cancelada")
        except FileExistsError:
            self._controle.finalizar("falha", erro="saida_existente")
        except TimeoutError:
            self._controle.finalizar("falha", erro="tempo_limite")
        except Exception:  # noqa: BLE001 - fronteira de isolamento da tarefa
            # Uma exceção do driver pode conter parâmetros SQL ou dados pessoais.
            self._controle.finalizar("falha", erro="falha_operacao")

    def cancelar(self):
        self._controle.cancelar()

    def progresso(self) -> Progresso:
        return self._controle.progresso()

    def aguardar(self, timeout: float | None = None) -> Progresso:
        self._thread.join(timeout)
        return self.progresso()
