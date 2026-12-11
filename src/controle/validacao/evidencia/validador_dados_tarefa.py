from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_evidencia import ValidadorEvidencia
from excecao.validacao_error import CampoObrigatorioError, ValidacaoError

TAMANHO_MAXIMO_NOME_TAREFA = 100
TAMANHO_MAXIMO_DESCRICAO = 255


class ValidadorDadosTarefa(ValidadorEvidencia):
    """Nome da tarefa obrigatório e até 100 caracteres, descrição opcional
    até 255 caracteres (RN09.1)."""

    def _verificar(self, dados: DadosEvidencia) -> None:
        if not dados.nome_tarefa or not dados.nome_tarefa.strip():
            raise CampoObrigatorioError("Nome da tarefa")
        if len(dados.nome_tarefa.strip()) > TAMANHO_MAXIMO_NOME_TAREFA:
            raise ValidacaoError(
                f"Nome da tarefa: use até {TAMANHO_MAXIMO_NOME_TAREFA} caracteres")
        if dados.descricao and len(dados.descricao.strip()) > TAMANHO_MAXIMO_DESCRICAO:
            raise ValidacaoError(
                f"Descrição: use até {TAMANHO_MAXIMO_DESCRICAO} caracteres")
