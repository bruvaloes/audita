from abc import ABC
from typing import TYPE_CHECKING

from entidade.decisao_gestor import DecisaoGestor
from entidade.situacao_validacao import SituacaoValidacao
from excecao.validacao_error import EvidenciaJaDecididaError

if TYPE_CHECKING:
    from entidade.evidencia import Evidencia


class EstadoEvidencia(ABC):
    """State (GoF): a situação da evidência decide se ela aceita uma decisão
    do gestor (RF 11).

    Por padrão, nenhum estado aceita aprovar nem recusar: a decisão é
    definitiva (RN11.3). Só o estado PENDENTE sobrescreve essas operações.
    Um estado novo é uma subclasse a mais, sem `if` sobre a situação no
    controller nem na evidência.
    """

    situacao: SituacaoValidacao
    aceita_decisao: bool = False

    def aprovar(self, evidencia: "Evidencia", decisao: DecisaoGestor) -> None:
        raise EvidenciaJaDecididaError()

    def recusar(self, evidencia: "Evidencia", decisao: DecisaoGestor) -> None:
        raise EvidenciaJaDecididaError()
