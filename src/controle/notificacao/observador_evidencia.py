from abc import ABC, abstractmethod

from entidade.evidencia import Evidencia


class ObservadorEvidencia(ABC):
    """Observer (GoF) da decisão do gestor sobre uma evidência (RF 11).

    O `EvidenciaController` é o Subject: ao aprovar ou recusar uma evidência,
    avisa cada observador registrado, sem conhecer nenhum deles. É por aqui
    que o preposto da empresa terceirizada fica sabendo da decisão. Para um
    novo destino da notificação, basta implementar um observador e
    registrá-lo; o controller não muda.
    """

    @abstractmethod
    def evidencia_decidida(self, evidencia: Evidencia) -> None:
        """Recebe a evidência já aprovada ou recusada, com a situação, o
        gestor, a data e hora e a justificativa da decisão (RN11.2)."""
