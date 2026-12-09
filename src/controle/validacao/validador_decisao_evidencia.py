from controle.dados_decisao_evidencia import DadosDecisaoEvidencia
from entidade.situacao_validacao import SituacaoValidacao
from excecao.validacao_error import (
    DecisaoInvalidaError,
    JustificativaInvalidaError,
    JustificativaObrigatoriaError,
)

TAMANHO_MINIMO_JUSTIFICATIVA = 10
TAMANHO_MAXIMO_JUSTIFICATIVA = 500
DECISOES_VALIDAS = (SituacaoValidacao.APROVADA, SituacaoValidacao.RECUSADA)


class ValidadorDecisaoEvidencia:
    """Valida a decisão e a justificativa do gestor (RN11.1).

    A recusa exige justificativa de 10 a 500 caracteres. Na aprovação ela
    é opcional, mas, se informada, segue o mesmo tamanho.
    """

    def validar(
        self, dados: DadosDecisaoEvidencia
    ) -> tuple[SituacaoValidacao, str | None]:
        decisao = self._converter_decisao(dados.decisao)
        justificativa = (dados.justificativa or "").strip() or None

        if justificativa is None:
            if decisao == SituacaoValidacao.RECUSADA:
                raise JustificativaObrigatoriaError()
            return decisao, None

        if not (TAMANHO_MINIMO_JUSTIFICATIVA <= len(justificativa)
                <= TAMANHO_MAXIMO_JUSTIFICATIVA):
            raise JustificativaInvalidaError(
                TAMANHO_MINIMO_JUSTIFICATIVA, TAMANHO_MAXIMO_JUSTIFICATIVA)
        return decisao, justificativa

    @staticmethod
    def _converter_decisao(
        decisao: str | SituacaoValidacao,
    ) -> SituacaoValidacao:
        valores_aceitos = ", ".join(d.value for d in DECISOES_VALIDAS)
        try:
            situacao = (decisao if isinstance(decisao, SituacaoValidacao)
                        else SituacaoValidacao.de_texto(decisao or ""))
        except ValueError:
            raise DecisaoInvalidaError(valores_aceitos) from None
        if situacao not in DECISOES_VALIDAS:
            raise DecisaoInvalidaError(valores_aceitos)
        return situacao
