from entidade.estado_evidencia.estado_aprovada import EstadoAprovada
from entidade.estado_evidencia.estado_evidencia import EstadoEvidencia
from entidade.estado_evidencia.estado_pendente import EstadoPendente
from entidade.estado_evidencia.estado_recusada import EstadoRecusada
from entidade.situacao_validacao import SituacaoValidacao

# Os estados não guardam dados próprios, então uma instância de cada basta.
ESTADOS: dict[SituacaoValidacao, EstadoEvidencia] = {
    estado.situacao: estado
    for estado in (EstadoPendente(), EstadoAprovada(), EstadoRecusada())
}


def estado_da_situacao(situacao: SituacaoValidacao) -> EstadoEvidencia:
    """Devolve o estado que responde pela situação gravada na evidência."""
    return ESTADOS[situacao]
