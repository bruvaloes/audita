"""Testes da notificação da decisão sobre uma evidência com o padrão
Observer (RF 11, Issue #137).

Confere que o EvidenciaController avisa os observadores registrados na
aprovação e na recusa, nos repositórios em memória e SQLite, e que ninguém é
avisado quando a decisão não acontece.
"""
from datetime import datetime

import pytest

from controle.acesso.controle_acesso import ControleAcesso
from controle.dados_decisao_evidencia import DadosDecisaoEvidencia
from controle.evidencia_controller import EvidenciaController
from controle.notificacao.observador_evidencia import ObservadorEvidencia
from controle.notificacao.observador_evidencia_memoria import (
    ObservadorEvidenciaMemoria,
)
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
)
from infraestrutura.contrato_repositorio_memoria import ContratoRepositorioMemoria
from infraestrutura.evidencia_repositorio_memoria import EvidenciaRepositorioMemoria
from infraestrutura.evidencia_repositorio_sqlite import EvidenciaRepositorioSQLite
from log.log_auditoria_memoria import LogAuditoriaMemoria

MOMENTO_DECISAO = datetime(2026, 12, 9, 15, 45, 10)
JUSTIFICATIVA_RECUSA = "Foto não mostra o corredor"


def gestor() -> Usuario:
    return Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                   Perfil.GESTOR)


def funcionario() -> Usuario:
    return Usuario(5, "Carlos", "11122233344", "carlos@email.com", "carlos",
                   "hash", Perfil.FUNCIONARIO)


def evidencia() -> Evidencia:
    return Evidencia(
        id=0, caminho_imagem="/fotos/a.jpg",
        enviada_em=datetime(2026, 12, 1, 10, 0, 0), geolocalizacao=None,
        origem=OrigemEvidencia.CAMERA, situacao=SituacaoValidacao.PENDENTE,
        id_funcionario=5, numero_contrato="CT-2026-001",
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
def controller(repo):
    return EvidenciaController(
        repositorio=repo,
        consulta_contratos=ContratoRepositorioMemoria(),
        controle_acesso=ControleAcesso(),
        relogio=lambda: MOMENTO_DECISAO,
        log=LogAuditoriaMemoria(),
    )


@pytest.fixture
def observador(controller) -> ObservadorEvidenciaMemoria:
    observador = ObservadorEvidenciaMemoria()
    controller.registrar_observador(observador)
    return observador


@pytest.fixture
def pendente(repo) -> Evidencia:
    return repo.salvar(evidencia())


# Aprovação

def test_aprovacao_notifica_o_observador_com_a_evidencia_aprovada(
        controller, observador, pendente):
    controller.validar(gestor(), aprovar(pendente.id))

    [notificada] = observador.notificadas
    assert notificada.id == pendente.id
    assert notificada.situacao == SituacaoValidacao.APROVADA
    assert notificada.id_gestor == 1
    assert notificada.decidida_em == MOMENTO_DECISAO
    assert notificada.numero_contrato == "CT-2026-001"
    assert notificada.nome_tarefa == "Limpeza do corredor"


def test_aprovacao_notifica_a_mesma_evidencia_devolvida_pelo_controller(
        controller, observador, pendente):
    decidida = controller.validar(gestor(), aprovar(pendente.id))

    assert observador.notificadas == [decidida]


# Recusa

def test_recusa_notifica_o_observador_com_a_justificativa(
        controller, observador, pendente):
    controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_RECUSA))

    [notificada] = observador.notificadas
    assert notificada.id == pendente.id
    assert notificada.situacao == SituacaoValidacao.RECUSADA
    assert notificada.justificativa == JUSTIFICATIVA_RECUSA
    assert notificada.id_gestor == 1
    assert notificada.decidida_em == MOMENTO_DECISAO


def test_notificacao_acontece_depois_de_a_decisao_ser_gravada(
        controller, repo, pendente):
    situacoes_gravadas = []

    class ObservadorQueConsultaORepositorio(ObservadorEvidencia):
        def evidencia_decidida(self, evidencia):
            situacoes_gravadas.append(
                repo.buscar_por_id(evidencia.id).situacao)

    controller.registrar_observador(ObservadorQueConsultaORepositorio())

    controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_RECUSA))

    assert situacoes_gravadas == [SituacaoValidacao.RECUSADA]


def test_cada_decisao_gera_uma_notificacao_na_ordem(
        controller, observador, repo):
    primeira = repo.salvar(evidencia())
    segunda = repo.salvar(evidencia())

    controller.validar(gestor(), aprovar(primeira.id))
    controller.validar(gestor(), recusar(segunda.id, JUSTIFICATIVA_RECUSA))

    assert [(e.id, e.situacao) for e in observador.notificadas] == [
        (primeira.id, SituacaoValidacao.APROVADA),
        (segunda.id, SituacaoValidacao.RECUSADA),
    ]


# Decisão que não acontece não notifica

@pytest.mark.parametrize("dados, erro", [
    (lambda id_: recusar(id_), JustificativaObrigatoriaError),
    (lambda id_: recusar(id_, "Curta"), JustificativaInvalidaError),
    (lambda id_: DadosDecisaoEvidencia(id_, "TALVEZ"), DecisaoInvalidaError),
    (lambda id_: aprovar(999), EvidenciaNaoEncontradaError),
])
def test_decisao_invalida_nao_notifica(
        controller, observador, pendente, dados, erro):
    with pytest.raises(erro):
        controller.validar(gestor(), dados(pendente.id))

    assert observador.notificadas == []


@pytest.mark.parametrize("solicitante", [None, funcionario()])
def test_acesso_negado_nao_notifica(
        controller, observador, pendente, solicitante):
    with pytest.raises(AcessoNegadoError):
        controller.validar(solicitante, aprovar(pendente.id))

    assert observador.notificadas == []


def test_evidencia_ja_decidida_nao_notifica_de_novo(
        controller, observador, pendente):
    controller.validar(gestor(), aprovar(pendente.id))

    with pytest.raises(EvidenciaJaDecididaError):
        controller.validar(gestor(), recusar(pendente.id, JUSTIFICATIVA_RECUSA))

    assert len(observador.notificadas) == 1


# Registro e remoção de observadores

def test_sem_observador_registrado_a_decisao_e_gravada(
        controller, repo, pendente):
    controller.validar(gestor(), aprovar(pendente.id))

    assert repo.buscar_por_id(pendente.id).situacao == SituacaoValidacao.APROVADA


def test_todos_os_observadores_registrados_sao_notificados(
        controller, observador, pendente):
    outro = ObservadorEvidenciaMemoria()
    controller.registrar_observador(outro)

    controller.validar(gestor(), aprovar(pendente.id))

    assert len(observador.notificadas) == 1
    assert len(outro.notificadas) == 1


def test_observador_registrado_duas_vezes_e_notificado_uma_vez(
        controller, observador, pendente):
    controller.registrar_observador(observador)

    controller.validar(gestor(), aprovar(pendente.id))

    assert len(observador.notificadas) == 1


def test_observador_removido_deixa_de_ser_notificado(
        controller, observador, repo):
    primeira = repo.salvar(evidencia())
    segunda = repo.salvar(evidencia())
    controller.validar(gestor(), aprovar(primeira.id))

    controller.remover_observador(observador)
    controller.validar(gestor(), aprovar(segunda.id))

    assert [e.id for e in observador.notificadas] == [primeira.id]


def test_remover_observador_nao_registrado_nao_muda_nada(
        controller, observador, pendente):
    controller.remover_observador(ObservadorEvidenciaMemoria())

    controller.validar(gestor(), aprovar(pendente.id))

    assert len(observador.notificadas) == 1


def test_observador_que_se_remove_ao_ser_avisado_nao_pula_o_proximo(
        controller, pendente):
    class ObservadorDeUmaVez(ObservadorEvidencia):
        def evidencia_decidida(self, evidencia):
            controller.remover_observador(self)

    seguinte = ObservadorEvidenciaMemoria()
    controller.registrar_observador(ObservadorDeUmaVez())
    controller.registrar_observador(seguinte)

    controller.validar(gestor(), aprovar(pendente.id))

    assert len(seguinte.notificadas) == 1
