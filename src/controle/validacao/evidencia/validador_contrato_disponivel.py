from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_evidencia import ValidadorEvidencia
from entidade.situacao_contrato import SituacaoContrato
from excecao.validacao_error import (
    ContratoJaEncerradoError,
    ContratoNaoEncontradoError,
    FuncionarioNaoVinculadoError,
)
from negocio.contrato_repositorio import ConsultaContratos


class ValidadorContratoDisponivel(ValidadorEvidencia):
    """O contrato deve existir, estar ATIVO e ter o funcionário vinculado
    (RN09.5; C6)."""

    def __init__(self, consulta_contratos: ConsultaContratos) -> None:
        super().__init__()
        self._consulta_contratos = consulta_contratos

    def _verificar(self, dados: DadosEvidencia) -> None:
        contrato = self._consulta_contratos.buscar_por_numero(dados.numero_contrato)
        if contrato is None:
            raise ContratoNaoEncontradoError(
                f"Contrato '{dados.numero_contrato}' não encontrado")
        if contrato.situacao == SituacaoContrato.ENCERRADO:
            raise ContratoJaEncerradoError()
        if dados.id_funcionario not in contrato.usuarios_vinculados:
            raise FuncionarioNaoVinculadoError()
