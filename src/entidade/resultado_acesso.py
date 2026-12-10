from enum import Enum


class ResultadoAcesso(Enum):
    SUCESSO = "SUCESSO"
    CREDENCIAIS_INVALIDAS = "CREDENCIAIS_INVALIDAS"
    BLOQUEADO = "BLOQUEADO"
