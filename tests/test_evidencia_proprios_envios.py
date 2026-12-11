"""Testes da consulta dos próprios envios de evidência (RF 12).

Cobre os critérios de aceite C1 a C3, nos repositórios em memória e SQLite.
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
from infraestrutura.contrato_repositorio_memoria import ContratoRepositorioMemoria
from infraestrutura.evidencia_repositorio_memoria import EvidenciaRepositorioMemoria
from infraestrutura.evidencia_repositorio_sqlite import EvidenciaRepositorioSQLite

JUSTIFICATIVA_RECUSA = "Foto não mostra o corredor"


def gestor() -> Usuario:
    return Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                   Perfil.GESTOR)


def funcionario() -> Usuario:
    return Usuario(5, "Carlos", "11122233344", "carlos@email.com", "carlos",
                   "hash", Perfil.FUNCIONARIO)


def outro_funcionario() -> Usuario:
    return Usuario(9, "Davi", "98765432100", "davi@email.com", "davi",
                   "hash", Perfil.FUNCIONARIO)


def fiscal() -> Usuario:
    return Usuario(6, "Bia", "39053344705", "bia@email.com", "bia", "hash",
                   Perfil.FISCAL)


def evidencia(
    enviada_em=datetime(2026, 12, 1, 10, 0, 0),
    situacao=SituacaoValidacao.PENDENTE,
    id_funcionario=5,
) -> Evidencia:
    return Evidencia(
        id=0, caminho_imagem="/fotos/a.jpg", enviada_em=enviada_em,
        geolocalizacao=None, origem=OrigemEvidencia.CAMERA, situacao=situacao,
        id_funcionario=id_funcionario, numero_contrato="CT-2026-001",
        nome_tarefa="Limpeza do corredor")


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
    )


def test_c1_quatro_envios_do_mais_recente_ao_mais_antigo_com_a_situacao(
        controller, repo):
    repo.salvar(evidencia(datetime(2026, 12, 2), SituacaoValidacao.APROVADA))
    repo.salvar(evidencia(datetime(2026, 12, 4), SituacaoValidacao.PENDENTE))
    repo.salvar(evidencia(datetime(2026, 12, 1), SituacaoValidacao.RECUSADA))
    repo.salvar(evidencia(datetime(2026, 12, 3), SituacaoValidacao.PENDENTE))

    envios = controller.listar_do_funcionario(funcionario()).itens

    assert [(e.enviada_em.day, e.situacao) for e in envios] == [
        (4, SituacaoValidacao.PENDENTE),
        (3, SituacaoValidacao.PENDENTE),
        (2, SituacaoValidacao.APROVADA),
        (1, SituacaoValidacao.RECUSADA),
    ]


def test_c1_envios_com_a_mesma_data_e_hora_trazem_o_ultimo_salvo_primeiro(
        controller, repo):
    primeiro = repo.salvar(evidencia())
    segundo = repo.salvar(evidencia())

    envios = controller.listar_do_funcionario(funcionario()).itens

    assert [e.id for e in envios] == [segundo.id, primeiro.id]


def test_funcionario_sem_envios_deve_receber_lista_vazia(controller):
    assert len(controller.listar_do_funcionario(funcionario())) == 0


def test_c2_envio_recusado_deve_mostrar_a_justificativa_do_gestor(
        controller, repo):
    enviado = repo.salvar(evidencia())
    controller.validar(gestor(), DadosDecisaoEvidencia(
        enviado.id, "RECUSADA", JUSTIFICATIVA_RECUSA))

    envios = controller.listar_do_funcionario(funcionario()).itens

    assert envios[0].situacao == SituacaoValidacao.RECUSADA
    assert envios[0].justificativa == JUSTIFICATIVA_RECUSA


def test_c3_envios_de_outro_funcionario_nao_devem_aparecer(controller, repo):
    repo.salvar(evidencia(id_funcionario=5))
    repo.salvar(evidencia(id_funcionario=9))
    repo.salvar(evidencia(id_funcionario=5))

    envios = controller.listar_do_funcionario(funcionario()).itens

    assert len(envios) == 2
    assert all(e.id_funcionario == 5 for e in envios)


def test_c3_cada_funcionario_ve_so_os_proprios_envios(controller, repo):
    repo.salvar(evidencia(id_funcionario=5))
    do_outro = repo.salvar(evidencia(id_funcionario=9))

    envios = controller.listar_do_funcionario(outro_funcionario()).itens

    assert [e.id for e in envios] == [do_outro.id]


@pytest.mark.parametrize("solicitante", [gestor(), fiscal(), None],
                         ids=["gestor", "fiscal", "sem_login"])
def test_quem_nao_e_funcionario_nao_deve_consultar_os_proprios_envios(
        controller, solicitante):
    with pytest.raises(AcessoNegadoError):
        controller.listar_do_funcionario(solicitante)


def test_paginacao_20_por_pagina_do_mais_recente_ao_mais_antigo(
        controller, repo):
    for dia in range(1, 26):
        repo.salvar(evidencia(enviada_em=datetime(2026, 11, dia)))

    primeira = controller.listar_do_funcionario(funcionario(), pagina=1)
    segunda = controller.listar_do_funcionario(funcionario(), pagina=2)

    assert len(primeira.itens) == 20
    assert len(segunda.itens) == 5
    assert primeira.total_paginas == segunda.total_paginas == 2
    assert primeira.total_itens == 25
    assert [e.enviada_em.day for e in primeira.itens + segunda.itens] == list(
        range(25, 0, -1))


def test_paginacao_conta_so_os_envios_do_proprio_funcionario(controller, repo):
    for dia in range(1, 21):
        repo.salvar(evidencia(enviada_em=datetime(2026, 11, dia)))
    repo.salvar(evidencia(id_funcionario=9))

    resultado = controller.listar_do_funcionario(funcionario())

    assert resultado.total_itens == 20
    assert resultado.total_paginas == 1


def test_pagina_alem_da_ultima_deve_vir_vazia(controller, repo):
    repo.salvar(evidencia())

    resultado = controller.listar_do_funcionario(funcionario(), pagina=2)

    assert resultado.itens == []
    assert resultado.total_paginas == 1
