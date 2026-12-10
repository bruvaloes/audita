"""Testes da validação de evidência pelo gestor (RF 11, Issue #73).

Cobre os critérios de aceite C1 a C4, nos repositórios em memória e SQLite.
"""
from datetime import datetime

import pytest

from controle.acesso.controle_acesso import ControleAcesso
from controle.dados_decisao_evidencia import DadosDecisaoEvidencia
from controle.evidencia_controller import EvidenciaController
from entidade.evidencia import Evidencia
from entidade.origem_evidencia import OrigemEvidencia
from entidade.perfil import Perfil
from entidade.situacao_validacao import SituacaoValidacao
from entidade.usuario import Usuario
from excecao.acesso_negado_error import AcessoNegadoError
from excecao.validacao_error import (
    DecisaoInvalidaError,
    EvidenciaJaDecididaError,
    EvidenciaNaoEncontradaError,
    JustificativaInvalidaError,
    JustificativaObrigatoriaError,
    ValidacaoError,
)
from infraestrutura.contrato_repositorio_memoria import ContratoRepositorioMemoria
from infraestrutura.evidencia_repositorio_memoria import EvidenciaRepositorioMemoria
from infraestrutura.evidencia_repositorio_sqlite import EvidenciaRepositorioSQLite
from log.log_auditoria_memoria import LogAuditoriaMemoria
from log.operacao_log import OperacaoLog

MOMENTO_DECISAO = datetime(2026, 12, 9, 15, 45, 10)
JUSTIFICATIVA_C2 = "Foto não mostra o corredor"
LIMITE_MENSAGEM = 120


def gestor() -> Usuario:
    return Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                   Perfil.GESTOR)


def funcionario() -> Usuario:
    return Usuario(5, "Carlos", "11122233344", "carlos@email.com", "carlos",
                   "hash", Perfil.FUNCIONARIO)


def fiscal() -> Usuario:
    return Usuario(6, "Bia", "39053344705", "bia@email.com", "bia", "hash",
                   Perfil.FISCAL)


def evidencia(situacao=SituacaoValidacao.PENDENTE) -> Evidencia:
    return Evidencia(
        id=0, caminho_imagem="/fotos/a.jpg",
        enviada_em=datetime(2026, 12, 1, 10, 0, 0),
        geolocalizacao="-23.550520,-46.633308", origem=OrigemEvidencia.CAMERA,
        situacao=situacao, id_funcionario=5, numero_contrato="CT-2026-001",
        nome_tarefa="Limpeza do corredor")


def aprovar(id_evidencia, justificativa=None) -> DadosDecisaoEvidencia:
    return DadosDecisaoEvidencia(id_evidencia, "APROVADA", justificativa)


def recusar(id_evidencia, justificativa=None) -> DadosDecisaoEvidencia:
    return DadosDecisaoEvidencia(id_evidencia, "RECUSADA", justificativa)


@pytest.fixture(params=["memoria", "sqlite"])
def repo(request, tmp_path):
    if request.param == "memoria":
        return EvidenciaRepositorioMemoria()
    return EvidenciaRepositorioSQLite(str(tmp_path / "evidencias.db"))


@pytest.fixture
def log():
    return LogAuditoriaMemoria()


@pytest.fixture
def controller(repo, log):
    return EvidenciaController(
        repositorio=repo,
        consulta_contratos=ContratoRepositorioMemoria(),
        controle_acesso=ControleAcesso(),
        relogio=lambda: MOMENTO_DECISAO,
        log=log,
    )


@pytest.fixture
def pendente(repo) -> Evidencia:
    return repo.salvar(evidencia())


# C1 – Aprovação

def test_c1_aprovacao_deve_mudar_a_situacao_para_aprovada(
        controller, repo, pendente):
    controller.validar(gestor(), aprovar(pendente.id))

    aprovada = repo.buscar_por_id(pendente.id)
    assert aprovada.situacao == SituacaoValidacao.APROVADA
    assert aprovada.id_gestor == 1
    assert aprovada.decidida_em == MOMENTO_DECISAO
    assert aprovada.justificativa is None


def test_c1_aprovacao_deve_registrar_gestor_data_e_hora_no_log(
        controller, log, pendente):
    controller.validar(gestor(), aprovar(pendente.id))

    registro = log.listar()[-1]
    assert registro.operacao == OperacaoLog.VALIDACAO
    assert registro.usuario == "ana"
    assert registro.data_hora == MOMENTO_DECISAO
    assert f"Evidência {pendente.id} APROVADA" in registro.detalhes
    assert "CT-2026-001" in registro.detalhes


def test_aprovacao_aceita_justificativa_opcional(controller, repo, pendente):
    controller.validar(gestor(), aprovar(pendente.id, "Foto nítida e completa"))

    assert repo.buscar_por_id(pendente.id).justificativa == (
        "Foto nítida e completa")


def test_aprovacao_com_justificativa_curta_deve_recusar(controller, pendente):
    with pytest.raises(JustificativaInvalidaError):
        controller.validar(gestor(), aprovar(pendente.id, "Ok"))


# C2 – Recusa com justificativa

def test_c2_recusa_com_justificativa_deve_gravar_a_justificativa(
        controller, repo, pendente):
    controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_C2))

    recusada = repo.buscar_por_id(pendente.id)
    assert recusada.situacao == SituacaoValidacao.RECUSADA
    assert recusada.justificativa == JUSTIFICATIVA_C2
    assert recusada.id_gestor == 1
    assert recusada.decidida_em == MOMENTO_DECISAO


def test_c2_recusa_deve_registrar_a_justificativa_no_log(
        controller, log, pendente):
    controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_C2))

    registro = log.listar()[-1]
    assert registro.operacao == OperacaoLog.VALIDACAO
    assert f"Evidência {pendente.id} RECUSADA" in registro.detalhes
    assert JUSTIFICATIVA_C2 in registro.detalhes


def test_c2_justificativa_e_gravada_sem_espacos_nas_pontas(
        controller, repo, pendente):
    controller.validar(gestor(), recusar(pendente.id, f"  {JUSTIFICATIVA_C2} "))

    assert repo.buscar_por_id(pendente.id).justificativa == JUSTIFICATIVA_C2


# C3 – Recusa sem justificativa

@pytest.mark.parametrize("justificativa", [None, "", "   "])
def test_c3_recusa_sem_justificativa_deve_bloquear(
        controller, repo, log, pendente, justificativa):
    with pytest.raises(JustificativaObrigatoriaError) as erro:
        controller.validar(gestor(), recusar(pendente.id, justificativa))

    assert str(erro.value) == "Informe a justificativa da recusa"
    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.PENDENTE
    assert log.listar() == []


@pytest.mark.parametrize("tamanho", [9, 501])
def test_rn11_1_justificativa_fora_de_10_a_500_caracteres_deve_recusar(
        controller, repo, pendente, tamanho):
    with pytest.raises(JustificativaInvalidaError) as erro:
        controller.validar(gestor(), recusar(pendente.id, "a" * tamanho))

    assert str(erro.value) == "Justificativa: use de 10 a 500 caracteres"
    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.PENDENTE


@pytest.mark.parametrize("tamanho", [10, 500])
def test_rn11_1_justificativa_nos_limites_deve_ser_aceita(
        controller, repo, pendente, tamanho):
    controller.validar(gestor(), recusar(pendente.id, "a" * tamanho))

    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.RECUSADA


# C4 – Decisão definitiva

@pytest.mark.parametrize("decidida", [
    SituacaoValidacao.APROVADA, SituacaoValidacao.RECUSADA])
@pytest.mark.parametrize("nova_decisao", [aprovar, recusar])
def test_c4_evidencia_decidida_nao_aceita_nova_decisao(
        controller, repo, log, decidida, nova_decisao):
    ja_decidida = repo.salvar(evidencia(situacao=decidida))

    with pytest.raises(EvidenciaJaDecididaError) as erro:
        controller.validar(
            gestor(), nova_decisao(ja_decidida.id, JUSTIFICATIVA_C2))

    assert str(erro.value) == (
        "Evidência já decidida; a decisão não pode ser alterada")
    assert repo.buscar_por_id(ja_decidida.id).situacao == decidida
    assert log.listar() == []


def test_c4_segunda_decisao_nao_altera_a_primeira(controller, repo, pendente):
    controller.validar(gestor(), aprovar(pendente.id))

    with pytest.raises(EvidenciaJaDecididaError):
        controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_C2))

    aprovada = repo.buscar_por_id(pendente.id)
    assert aprovada.situacao == SituacaoValidacao.APROVADA
    assert aprovada.justificativa is None


def test_c4_evidencia_aprovada_nao_esta_mais_pendente(
        controller, repo, pendente):
    assert pendente.esta_pendente

    controller.validar(gestor(), aprovar(pendente.id))

    assert not repo.buscar_por_id(pendente.id).esta_pendente


def test_detalhe_mostra_a_decisao_depois_de_validar(controller, pendente):
    controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_C2))

    detalhe = controller.buscar_por_id(gestor(), pendente.id)

    assert detalhe.situacao == SituacaoValidacao.RECUSADA
    assert detalhe.justificativa == JUSTIFICATIVA_C2
    assert detalhe.id_gestor == 1
    assert detalhe.decidida_em == MOMENTO_DECISAO


# Decisão, evidência e permissão

@pytest.mark.parametrize("decisao", ["PENDENTE", "talvez", ""])
def test_decisao_fora_de_aprovada_ou_recusada_deve_recusar(
        controller, pendente, decisao):
    with pytest.raises(DecisaoInvalidaError) as erro:
        controller.validar(
            gestor(), DadosDecisaoEvidencia(pendente.id, decisao, None))

    assert str(erro.value) == (
        "Decisão: use um destes valores: APROVADA, RECUSADA")


def test_decisao_aceita_texto_sem_distinguir_maiusculas(
        controller, repo, pendente):
    controller.validar(
        gestor(), DadosDecisaoEvidencia(pendente.id, " aprovada ", None))

    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.APROVADA


def test_decisao_aceita_a_propria_situacao(controller, repo, pendente):
    controller.validar(gestor(), DadosDecisaoEvidencia(
        pendente.id, SituacaoValidacao.RECUSADA, JUSTIFICATIVA_C2))

    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.RECUSADA


def test_evidencia_inexistente_deve_recusar(controller):
    with pytest.raises(EvidenciaNaoEncontradaError) as erro:
        controller.validar(gestor(), aprovar(999))

    assert str(erro.value) == "Evidência não encontrada"


@pytest.mark.parametrize("solicitante", [funcionario(), fiscal(), None])
def test_so_o_gestor_pode_validar(controller, repo, log, pendente, solicitante):
    with pytest.raises(AcessoNegadoError):
        controller.validar(solicitante, aprovar(pendente.id))

    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.PENDENTE
    assert log.listar() == []


@pytest.mark.parametrize("dados", [
    recusar(1, None),
    recusar(1, "curta"),
    DadosDecisaoEvidencia(1, "talvez", None),
    aprovar(999),
])
def test_nf001_mensagens_cabem_no_limite(controller, pendente, dados):
    with pytest.raises(ValidacaoError) as erro:
        controller.validar(gestor(), dados)

    assert len(str(erro.value)) <= LIMITE_MENSAGEM


def test_sem_log_configurado_a_decisao_e_gravada(repo, pendente):
    controller = EvidenciaController(
        repositorio=repo,
        consulta_contratos=ContratoRepositorioMemoria(),
        controle_acesso=ControleAcesso(),
        relogio=lambda: MOMENTO_DECISAO,
    )

    controller.validar(gestor(), aprovar(pendente.id))

    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.APROVADA
