from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_evidencia import ValidadorEvidencia
from excecao.validacao_error import FotoObrigatoriaError


class ValidadorFotoObrigatoria(ValidadorEvidencia):
    """A foto é obrigatória (RN09.2)."""

    def _verificar(self, dados: DadosEvidencia) -> None:
        if not dados.caminho_imagem or not dados.caminho_imagem.strip():
            raise FotoObrigatoriaError()
