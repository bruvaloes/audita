from datetime import datetime


class AcessoBloqueadoError(Exception):
    """Login recusado durante o bloqueio por tentativas com falha (RN02.4).

    É recusado mesmo com a senha correta, e a mensagem diz até quando o
    bloqueio vale (C5 do RF 02).
    """

    def __init__(self, bloqueado_ate: datetime):
        self.bloqueado_ate = bloqueado_ate
        super().__init__(
            "Acesso bloqueado temporariamente após tentativas com falha; "
            f"tente novamente após as {bloqueado_ate.strftime('%H:%M')}")
