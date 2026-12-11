"""Testes da listagem de evidências para validação (RF 10, Issue #72).

Cobre os critérios de aceite C1 a C3.
"""
from datetime import datetime

import pytest

from controle.acesso.controle_acesso import ControleAcesso
from controle.evidencia_controller import EvidenciaController
from controle.filtro_evidencias import FiltroEvidencias
from entidade.evidencia import Evidencia
from entidade.origem_evidencia import OrigemEvidencia
from entidade.perfil import Perfil
from entidade.situacao_validacao import SituacaoValidacao
from entidade.usuario import Usuario
from excecao.acesso_negado_error import AcessoNegadoError
from infraestrutura.contrato_repositorio_memoria import ContratoRepositorioMemoria
from infraestrutura.evidencia_repositorio_memoria import EvidenciaRepositorioMemoria


def gestor() -> Usuario:
    return Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                    Perfil.GESTOR)


def funcionario() -> Usuario:
    return Usuario(5, "Carlos", "11122233344", "carlos@email.com", "carlos",
                    "hash", Perfil.FUNCIONARIO)


def evidencia(
    numero_contrato="CT-2026-001", id_funcionario=5,
    enviada_em=datetime(2026, 12, 1, 10, 0, 0),
    situacao=SituacaoValidacao.PENDENTE, nome_tarefa="Poda de árvores",
) -> Evidencia:
    return Evidencia(
        id=0, caminho_imagem="/fotos/a.jpg", enviada_em=enviada_em,
        geolocalizacao=None, origem=OrigemEvidencia.CAMERA, situacao=situacao,
        id_funcionario=id_funcionario, numero_contrato=numero_contrato,
        nome_tarefa=nome_tarefa)


@pytest.fixture
def repo():
    return EvidenciaRepositorioMemoria()


@pytest.fixture
def controller(repo):
    return EvidenciaController(
        repositorio=repo,
        consulta_contratos=ContratoRepositorioMemoria(),
        controle_acesso=ControleAcesso(),
    )


def test_c1_pendentes_primeiro_da_mais_antiga_para_a_mais_recente(controller, repo):
    repo.salvar(evidencia(
        enviada_em=datetime(2026, 12, 5), situacao=SituacaoValidacao.APROVADA))
    repo.salvar(evidencia(
        enviada_em=datetime(2026, 12, 3), situacao=SituacaoValidacao.PENDENTE))
    repo.salvar(evidencia(
        enviada_em=datetime(2026, 12, 1), situacao=SituacaoValidacao.PENDENTE))
    repo.salvar(evidencia(
        enviada_em=datetime(2026, 12, 2), situacao=SituacaoValidacao.PENDENTE))
    repo.salvar(evidencia(
        enviada_em=datetime(2026, 12, 4), situacao=SituacaoValidacao.RECUSADA))

    resultado = controller.listar(gestor())

    assert [e.enviada_em.day for e in resultado.itens] == [1, 2, 3, 4, 5]
    assert [e.situacao for e in resultado.itens[:3]] == [
        SituacaoValidacao.PENDENTE] * 3


def test_c2_filtro_por_situacao_deve_trazer_so_as_recusadas(controller, repo):
    repo.salvar(evidencia(situacao=SituacaoValidacao.PENDENTE))
    repo.salvar(evidencia(situacao=SituacaoValidacao.APROVADA))
    repo.salvar(evidencia(situacao=SituacaoValidacao.RECUSADA))

    resultado = controller.listar(
        gestor(), FiltroEvidencias(situacao=SituacaoValidacao.RECUSADA))

    assert len(resultado.itens) == 1
    assert resultado.itens[0].situacao == SituacaoValidacao.RECUSADA


def test_c2_filtro_por_situacao_aceita_texto(controller, repo):
    repo.salvar(evidencia(situacao=SituacaoValidacao.RECUSADA))
    repo.salvar(evidencia(situacao=SituacaoValidacao.APROVADA))

    resultado = controller.listar(gestor(), FiltroEvidencias(situacao="recusada"))

    assert len(resultado.itens) == 1


def test_filtro_por_contrato(controller, repo):
    repo.salvar(evidencia(numero_contrato="CT-2026-001"))
    repo.salvar(evidencia(numero_contrato="CT-2026-002"))

    resultado = controller.listar(
        gestor(), FiltroEvidencias(numero_contrato="CT-2026-002"))

    assert len(resultado.itens) == 1
    assert resultado.itens[0].numero_contrato == "CT-2026-002"


def test_filtro_por_funcionario(controller, repo):
    repo.salvar(evidencia(id_funcionario=5))
    repo.salvar(evidencia(id_funcionario=9))

    resultado = controller.listar(gestor(), FiltroEvidencias(id_funcionario=9))

    assert len(resultado.itens) == 1
    assert resultado.itens[0].id_funcionario == 9


def test_paginacao_20_por_pagina(controller, repo):
    for dia in range(1, 26):
        repo.salvar(evidencia(enviada_em=datetime(2026, 11, dia)))

    primeira_pagina = controller.listar(gestor(), FiltroEvidencias(pagina=1))
    segunda_pagina = controller.listar(gestor(), FiltroEvidencias(pagina=2))

    assert len(primeira_pagina.itens) == 20
    assert len(segunda_pagina.itens) == 5
    assert primeira_pagina.total_paginas == 2
    assert primeira_pagina.total_itens == 25


def test_c3_detalhe_traz_os_dados_da_evidencia(controller, repo):
    salva = repo.salvar(evidencia())

    detalhe = controller.buscar_por_id(gestor(), salva.id)

    assert detalhe.caminho_imagem == "/fotos/a.jpg"
    assert detalhe.enviada_em == datetime(2026, 12, 1, 10, 0, 0)
    assert detalhe.origem == OrigemEvidencia.CAMERA
    assert detalhe.geolocalizacao is None
    assert detalhe.situacao == SituacaoValidacao.PENDENTE


def test_detalhe_de_id_inexistente_deve_retornar_none(controller):
    assert controller.buscar_por_id(gestor(), 999) is None


@pytest.mark.parametrize("perfil_funcionario", [True, False])
def test_perfil_sem_permissao_nao_deve_listar(controller, perfil_funcionario):
    solicitante = funcionario() if perfil_funcionario else None

    with pytest.raises(AcessoNegadoError):
        controller.listar(solicitante)


def test_perfil_sem_permissao_nao_deve_ver_detalhe(controller, repo):
    salva = repo.salvar(evidencia())

    with pytest.raises(AcessoNegadoError):
        controller.buscar_por_id(funcionario(), salva.id)
