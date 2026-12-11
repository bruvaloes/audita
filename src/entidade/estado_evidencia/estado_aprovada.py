from entidade.estado_evidencia.estado_evidencia import EstadoEvidencia
from entidade.situacao_validacao import SituacaoValidacao


class EstadoAprovada(EstadoEvidencia):
    """Evidência aprovada: a decisão é definitiva (RN11.3)."""

    situacao = SituacaoValidacao.APROVADA
