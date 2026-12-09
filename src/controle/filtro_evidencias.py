from dataclasses import dataclass

from entidade.situacao_validacao import SituacaoValidacao

ITENS_POR_PAGINA_EVIDENCIAS = 20


@dataclass(frozen=True)
class FiltroEvidencias:
    """Filtro e página da listagem de evidências para validação (RF 10)."""

    numero_contrato: str | None = None
    id_funcionario: int | None = None
    situacao: str | SituacaoValidacao | None = None
    pagina: int = 1
    por_pagina: int = ITENS_POR_PAGINA_EVIDENCIAS
