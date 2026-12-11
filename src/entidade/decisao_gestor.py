from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DecisaoGestor:
    """Quem decidiu, quando e com que justificativa (RN11.1 e RN11.2)."""

    id_gestor: int
    decidida_em: datetime
    justificativa: str | None = None
