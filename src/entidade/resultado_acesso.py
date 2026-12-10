from enum import Enum


class ResultadoAcesso(Enum):
    SUCESSO = "SUCESSO"
    CREDENCIAIS_INVALIDAS = "CREDENCIAIS_INVALIDAS"
    # Tentativa durante o bloqueio por falhas seguidas (RN02.4).
    BLOQUEADO = "BLOQUEADO"
