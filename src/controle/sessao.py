from datetime import datetime, timedelta
from typing import Callable

from entidade.usuario import Usuario

# RN02.5: a sessão expira depois de 30 minutos sem interação.
TEMPO_LIMITE_SESSAO = timedelta(minutes=30)


class Sessao:
    """Guarda quem está autenticado enquanto o painel está aberto e quando
    foi a última interação, para expirar a sessão por inatividade."""

    def __init__(self, relogio: Callable[[], datetime] = datetime.now,
                 tempo_limite: timedelta = TEMPO_LIMITE_SESSAO):
        self._relogio = relogio
        self._tempo_limite = tempo_limite
        self._usuario: Usuario | None = None
        self._ultima_interacao: datetime | None = None

    @property
    def usuario_atual(self) -> Usuario | None:
        return self._usuario

    def iniciar(self, usuario: Usuario) -> None:
        self._usuario = usuario
        self._ultima_interacao = self._relogio()

    def registrar_interacao(self) -> None:
        self._ultima_interacao = self._relogio()

    def expirou(self) -> bool:
        """30 minutos ou mais desde a última interação (RN02.5)."""
        if self._usuario is None or self._ultima_interacao is None:
            return False
        return self._relogio() - self._ultima_interacao >= self._tempo_limite

    def encerrar(self) -> None:
        self._usuario = None
        self._ultima_interacao = None
