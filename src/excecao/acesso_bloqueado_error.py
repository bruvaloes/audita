MENSAGEM_ACESSO_BLOQUEADO = "Acesso bloqueado temporariamente. Tente novamente mais tarde."


class AcessoBloqueadoError(Exception):
    """Login bloqueado por 15 minutos após 5 tentativas seguidas com falha
    (RN02.4). A senha correta não libera o acesso enquanto durar o bloqueio.
    """

    def __init__(self):
        super().__init__(MENSAGEM_ACESSO_BLOQUEADO)
