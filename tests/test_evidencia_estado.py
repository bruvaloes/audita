"""Testes da situação da evidência com o padrão State (Issue #136).

Cobre os critérios C1 a C4 da #73 pelos próprios estados, sem passar pelo
controller, e confere que cada situação tem o seu estado.
"""
from datetime import datetime

import pytest

from entidade.decisao_gestor import DecisaoGestor
from entidade.estado_evidencia.estado_aprovada import EstadoAprovada
from entidade.estado_evidencia.estado_evidencia import EstadoEvidencia
from entidade.estado_evidencia.estado_pendente import EstadoPendente
from entidade.estado_evidencia.estado_recusada import EstadoRecusada
from entidade.estado_evidencia.estados import estado_da_situacao
from entidade.evidencia import Evidencia
from entidade.origem_evidencia import OrigemEvidencia
from entidade.situacao_validacao import SituacaoValidacao
from excecao.validacao_error import (
    EvidenciaJaDecididaError,
    JustificativaObrigatoriaError,
)

MOMENTO_DECISAO = datetime(2026, 12, 9, 15, 45, 10)
JUSTIFICATIVA_C2 = "Foto não mostra o corredor"


def evidencia(situacao=SituacaoValidacao.PENDENTE) -> Evidencia:
    return Evidencia(
        id=1, caminho_imagem="/fotos/a.jpg",
        enviada_em=datetime(2026, 12, 1, 10, 0, 0), geolocalizacao=None,
        origem=OrigemEvidencia.CAMERA, situacao=situacao, id_funcionario=5,
        numero_contrato="CT-2026-001", nome_tarefa="Limpeza do corredor")


def decisao(justificativa=None) -> DecisaoGestor:
    return DecisaoGestor(
        id_gestor=1, decidida_em=MOMENTO_DECISAO, justificativa=justificativa)


@pytest.mark.parametrize("situacao, classe", [
    (SituacaoValidacao.PENDENTE, EstadoPendente),
    (SituacaoValidacao.APROVADA, EstadoAprovada),
    (SituacaoValidacao.RECUSADA, EstadoRecusada),
])
def test_cada_situacao_tem_o_seu_estado(situacao, classe):
    estado = estado_da_situacao(situacao)

    assert isinstance(estado, classe)
    assert isinstance(estado, EstadoEvidencia)
    assert estado.situacao == situacao
    assert evidencia(situacao).estado is estado


def test_toda_situacao_de_validacao_tem_um_estado():
    for situacao in SituacaoValidacao:
        assert estado_da_situacao(situacao).situacao == situacao


def test_evidencia_nova_comeca_no_estado_pendente():
    nova = evidencia()

    assert isinstance(nova.estado, EstadoPendente)
    assert nova.esta_pendente


# C1 – Aprovação

def test_c1_pendente_aprovada_passa_para_o_estado_aprovada():
    pendente = evidencia()

    pendente.aprovar(decisao())

    assert isinstance(pendente.estado, EstadoAprovada)
    assert pendente.situacao == SituacaoValidacao.APROVADA
    assert pendente.id_gestor == 1
    assert pendente.decidida_em == MOMENTO_DECISAO
    assert pendente.justificativa is None


def test_c1_aprovacao_guarda_a_justificativa_opcional():
    pendente = evidencia()

    pendente.aprovar(decisao("Foto nítida e completa"))

    assert pendente.justificativa == "Foto nítida e completa"


# C2 – Recusa com justificativa

def test_c2_pendente_recusada_passa_para_o_estado_recusada():
    pendente = evidencia()

    pendente.recusar(decisao(JUSTIFICATIVA_C2))

    assert isinstance(pendente.estado, EstadoRecusada)
    assert pendente.situacao == SituacaoValidacao.RECUSADA
    assert pendente.justificativa == JUSTIFICATIVA_C2
    assert pendente.id_gestor == 1
    assert pendente.decidida_em == MOMENTO_DECISAO


# C3 – Recusa sem justificativa

@pytest.mark.parametrize("justificativa", [None, ""])
def test_c3_recusa_sem_justificativa_mantem_o_estado_pendente(justificativa):
    pendente = evidencia()

    with pytest.raises(JustificativaObrigatoriaError):
        pendente.recusar(decisao(justificativa))

    assert isinstance(pendente.estado, EstadoPendente)
    assert (pendente.id_gestor, pendente.decidida_em) == (None, None)


# C4 – Decisão definitiva

@pytest.mark.parametrize("situacao", [
    SituacaoValidacao.APROVADA, SituacaoValidacao.RECUSADA])
def test_c4_estado_decidido_nao_aceita_decisao(situacao):
    decidida = evidencia(situacao)

    assert not decidida.estado.aceita_decisao
    assert not decidida.esta_pendente


@pytest.mark.parametrize("situacao", [
    SituacaoValidacao.APROVADA, SituacaoValidacao.RECUSADA])
@pytest.mark.parametrize("operacao", ["aprovar", "recusar"])
def test_c4_estado_decidido_recusa_aprovar_e_recusar(situacao, operacao):
    decidida = evidencia(situacao)

    with pytest.raises(EvidenciaJaDecididaError):
        getattr(decidida, operacao)(decisao(JUSTIFICATIVA_C2))

    assert decidida.situacao == situacao
    assert (decidida.id_gestor, decidida.decidida_em) == (None, None)


def test_c4_aprovada_nao_volta_a_ser_recusada():
    pendente = evidencia()
    pendente.aprovar(decisao())

    with pytest.raises(EvidenciaJaDecididaError):
        pendente.recusar(decisao(JUSTIFICATIVA_C2))

    assert isinstance(pendente.estado, EstadoAprovada)
    assert pendente.justificativa is None


def test_so_o_estado_pendente_aceita_decisao():
    aceitam = [situacao for situacao in SituacaoValidacao
               if estado_da_situacao(situacao).aceita_decisao]

    assert aceitam == [SituacaoValidacao.PENDENTE]
