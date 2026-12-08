import os

from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_evidencia import ValidadorEvidencia
from excecao.validacao_error import TamanhoFotoExcedidoError

TAMANHO_MAXIMO_MB = 5
TAMANHO_MAXIMO_BYTES = TAMANHO_MAXIMO_MB * 1024 * 1024


class ValidadorTamanhoFoto(ValidadorEvidencia):
    """A foto deve ter até 5 MB (RN09.2)."""

    def _verificar(self, dados: DadosEvidencia) -> None:
        if os.path.getsize(dados.caminho_imagem) > TAMANHO_MAXIMO_BYTES:
            raise TamanhoFotoExcedidoError(TAMANHO_MAXIMO_MB)
