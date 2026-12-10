from controle.notificacao.observador_evidencia import ObservadorEvidencia
from entidade.evidencia import Evidencia


class ObservadorEvidenciaMemoria(ObservadorEvidencia):
    """Observador que só guarda, em memória, as evidências de que foi
    avisado, na ordem das decisões. Serve aos testes para conferir quem foi
    notificado e com quais dados."""

    def __init__(self) -> None:
        self._notificadas: list[Evidencia] = []

    def evidencia_decidida(self, evidencia: Evidencia) -> None:
        self._notificadas.append(evidencia)

    @property
    def notificadas(self) -> list[Evidencia]:
        """Cópia da lista, para quem consulta não alterar o que foi
        guardado."""
        return list(self._notificadas)
