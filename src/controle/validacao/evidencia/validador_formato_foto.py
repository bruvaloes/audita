from pathlib import Path

from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_evidencia import ValidadorEvidencia
from excecao.validacao_error import FormatoFotoInvalidoError

EXTENSOES_PERMITIDAS = {".jpg", ".jpeg", ".png"}


class ValidadorFormatoFoto(ValidadorEvidencia):
    """A foto deve ser JPG, JPEG ou PNG (RN09.2)."""

    def _verificar(self, dados: DadosEvidencia) -> None:
        extensao = Path(dados.caminho_imagem).suffix.lower()
        if extensao not in EXTENSOES_PERMITIDAS:
            raise FormatoFotoInvalidoError("JPG, JPEG, PNG")
