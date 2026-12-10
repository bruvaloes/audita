from entidade.estado_evidencia.estado_evidencia import EstadoEvidencia
from entidade.situacao_validacao import SituacaoValidacao


class EstadoRecusada(EstadoEvidencia):
    """Evidência recusada: a decisão é definitiva e uma nova versão exige
    novo envio pelo funcionário (RN11.3)."""

    situacao = SituacaoValidacao.RECUSADA
