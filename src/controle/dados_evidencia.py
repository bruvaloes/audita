from dataclasses import dataclass


@dataclass(frozen=True)
class DadosEvidencia:
    """Dados do envio de uma evidência fotográfica (RF 09)."""

    numero_contrato: str
    nome_tarefa: str
    caminho_imagem: str | None
    origem: str
    descricao: str | None = None
    geolocalizacao: str | None = None
    id_funcionario: int = 0
