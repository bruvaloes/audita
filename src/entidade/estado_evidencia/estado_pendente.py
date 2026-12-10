from typing import TYPE_CHECKING

from entidade.decisao_gestor import DecisaoGestor
from entidade.estado_evidencia.estado_evidencia import EstadoEvidencia
from entidade.situacao_validacao import SituacaoValidacao
from excecao.validacao_error import JustificativaObrigatoriaError

if TYPE_CHECKING:
    from entidade.evidencia import Evidencia


class EstadoPendente(EstadoEvidencia):
    """Evidência recém-enviada (RN09.4): o único estado que aceita decisão."""

    situacao = SituacaoValidacao.PENDENTE
    aceita_decisao = True

    def aprovar(self, evidencia: "Evidencia", decisao: DecisaoGestor) -> None:
        self._decidir(evidencia, SituacaoValidacao.APROVADA, decisao)

    def recusar(self, evidencia: "Evidencia", decisao: DecisaoGestor) -> None:
        if not decisao.justificativa or not decisao.justificativa.strip():
            raise JustificativaObrigatoriaError()
        self._decidir(evidencia, SituacaoValidacao.RECUSADA, decisao)

    @staticmethod
    def _decidir(
        evidencia: "Evidencia",
        situacao: SituacaoValidacao,
        decisao: DecisaoGestor,
    ) -> None:
        evidencia.situacao = situacao
        evidencia.justificativa = decisao.justificativa
        evidencia.id_gestor = decisao.id_gestor
        evidencia.decidida_em = decisao.decidida_em
