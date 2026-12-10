from dataclasses import dataclass

from entidade.situacao_validacao import SituacaoValidacao


@dataclass(frozen=True)
class DadosDecisaoEvidencia:
    """Decisão do gestor sobre uma evidência (RF 11)."""

    id_evidencia: int
    decisao: str | SituacaoValidacao
    justificativa: str | None = None
