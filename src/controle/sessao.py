from datetime import datetime, timedelta
from typing import Callable

from entidade.usuario import Usuario

TEMPO_LIMITE_SESSAO = timedelta(minutes=30)


class Sessao:
    """Guarda quem está autenticado enquanto o painel está aberto.

    Expira após 30 minutos sem interação (RN02.5); cada ação escolhida no
    painel conta como uma interação.
    """

    def __init__(self, relogio: Callable[[], datetime] = datetime.now):
        self._usuario: Usuario | None = None
        self._relogio = relogio
        self._ultima_interacao: datetime | None = None

    @property
    def usuario_atual(self) -> Usuario | None:
        return self._usuario

    def iniciar(self, usuario: Usuario) -> None:
        self._usuario = usuario
        self.registrar_interacao()

    def encerrar(self) -> None:
        self._usuario = None
        self._ultima_interacao = None

    def registrar_interacao(self) -> None:
        self._ultima_interacao = self._relogio()

    def expirada(self) -> bool:
        return (self._ultima_interacao is not None
                and self._relogio() - self._ultima_interacao
                >= TEMPO_LIMITE_SESSAO)
