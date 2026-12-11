from controle.notificacao.observador_evidencia import ObservadorEvidencia
from controle.utils.datas import formatar_data_hora
from entidade.evidencia import Evidencia

PREFIXO_NOTIFICACAO = "[Notificação ao preposto]"


class ObservadorEvidenciaConsole(ObservadorEvidencia):
    """Observador que avisa o preposto da empresa terceirizada exibindo a
    decisão no terminal.

    Não há envio por e-mail, SMS ou outro canal externo: a notificação fica
    só exibida. Para um canal de verdade, basta outro observador.
    """

    def evidencia_decidida(self, evidencia: Evidencia) -> None:
        print(self.mensagem(evidencia))

    @staticmethod
    def mensagem(evidencia: Evidencia) -> str:
        """Texto da notificação, com a data e hora no padrão brasileiro
        (NF006)."""
        texto = (
            f"{PREFIXO_NOTIFICACAO} Evidência {evidencia.id} "
            f"{evidencia.situacao.value} em "
            f"{formatar_data_hora(evidencia.decidida_em)} "
            f"(contrato {evidencia.numero_contrato}, "
            f"tarefa {evidencia.nome_tarefa})"
        )
        if evidencia.justificativa:
            texto += f". Justificativa: {evidencia.justificativa}"
        return texto
