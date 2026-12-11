from PIL import Image

from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_evidencia import ValidadorEvidencia
from excecao.validacao_error import ResolucaoFotoInvalidaError

LARGURA_MINIMA = 1024
ALTURA_MINIMA = 768


class ValidadorResolucaoFoto(ValidadorEvidencia):
    """A foto deve ter resolução mínima de 1024x768 (RN09.2)."""

    def _verificar(self, dados: DadosEvidencia) -> None:
        with Image.open(dados.caminho_imagem) as imagem:
            largura, altura = imagem.size
        if largura < LARGURA_MINIMA or altura < ALTURA_MINIMA:
            raise ResolucaoFotoInvalidaError(LARGURA_MINIMA, ALTURA_MINIMA)
