"""Testes do observador que exibe no terminal a notificação ao preposto
(RF 11)."""
from datetime import datetime

import pytest

from controle.acesso.controle_acesso import ControleAcesso
from controle.dados_decisao_evidencia import DadosDecisaoEvidencia
from controle.evidencia_controller import EvidenciaController
from controle.notificacao.observador_evidencia import ObservadorEvidencia
from controle.notificacao.observador_evidencia_console import (
    ObservadorEvidenciaConsole,
)
from entidade.evidencia import Evidencia
from entidade.origem_evidencia import OrigemEvidencia
from entidade.perfil import Perfil
from entidade.situacao_validacao import SituacaoValidacao
from entidade.usuario import Usuario
from excecao.validacao_error import JustificativaObrigatoriaError
from infraestrutura.contrato_repositorio_memoria import ContratoRepositorioMemoria
from infraestrutura.evidencia_repositorio_memoria import EvidenciaRepositorioMemoria

MOMENTO_DECISAO = datetime(2026, 12, 9, 15, 45, 10)
JUSTIFICATIVA_RECUSA = "Foto não mostra o corredor"


def evidencia_decidida(situacao, justificativa=None) -> Evidencia:
    return Evidencia(
        id=7, caminho_imagem="/fotos/a.jpg",
        enviada_em=datetime(2026, 12, 1, 10, 0, 0), geolocalizacao=None,
        origem=OrigemEvidencia.CAMERA, situacao=situacao, id_funcionario=5,
        numero_contrato="CT-2026-001", nome_tarefa="Limpeza do corredor",
        justificativa=justificativa, id_gestor=1, decidida_em=MOMENTO_DECISAO)


def test_e_um_observador_de_evidencia():
    assert isinstance(ObservadorEvidenciaConsole(), ObservadorEvidencia)


def test_mensagem_da_aprovacao():
    mensagem = ObservadorEvidenciaConsole.mensagem(
        evidencia_decidida(SituacaoValidacao.APROVADA))

    assert mensagem == (
        "[Notificação ao preposto] Evidência 7 APROVADA em 09/12/2026 15:45 "
        "(contrato CT-2026-001, tarefa Limpeza do corredor)")


def test_mensagem_da_recusa_traz_a_justificativa():
    mensagem = ObservadorEvidenciaConsole.mensagem(evidencia_decidida(
        SituacaoValidacao.RECUSADA, JUSTIFICATIVA_RECUSA))

    assert mensagem == (
        "[Notificação ao preposto] Evidência 7 RECUSADA em 09/12/2026 15:45 "
        "(contrato CT-2026-001, tarefa Limpeza do corredor). "
        f"Justificativa: {JUSTIFICATIVA_RECUSA}")


def test_mensagem_da_aprovacao_com_justificativa_opcional():
    mensagem = ObservadorEvidenciaConsole.mensagem(evidencia_decidida(
        SituacaoValidacao.APROVADA, "Foto nítida e completa"))

    assert mensagem.endswith(". Justificativa: Foto nítida e completa")


def test_nf006_data_da_decisao_no_padrao_brasileiro():
    mensagem = ObservadorEvidenciaConsole.mensagem(
        evidencia_decidida(SituacaoValidacao.APROVADA))

    assert "09/12/2026 15:45" in mensagem
    assert "2026-12-09" not in mensagem


@pytest.mark.parametrize("situacao, justificativa", [
    (SituacaoValidacao.APROVADA, None),
    (SituacaoValidacao.RECUSADA, JUSTIFICATIVA_RECUSA),
])
def test_exibe_a_mensagem_no_terminal(capsys, situacao, justificativa):
    evidencia = evidencia_decidida(situacao, justificativa)

    ObservadorEvidenciaConsole().evidencia_decidida(evidencia)

    assert capsys.readouterr().out == (
        ObservadorEvidenciaConsole.mensagem(evidencia) + "\n")


def test_controller_com_observador_de_console_exibe_so_as_decisoes(capsys):
    repo = EvidenciaRepositorioMemoria()
    aprovada, recusada, sem_decisao = (repo.salvar(Evidencia(
        id=0, caminho_imagem="/fotos/a.jpg",
        enviada_em=datetime(2026, 12, 1, 10, 0, 0), geolocalizacao=None,
        origem=OrigemEvidencia.CAMERA, situacao=SituacaoValidacao.PENDENTE,
        id_funcionario=5, numero_contrato="CT-2026-001",
        nome_tarefa="Limpeza do corredor")) for _ in range(3))
    controller = EvidenciaController(
        repositorio=repo,
        consulta_contratos=ContratoRepositorioMemoria(),
        controle_acesso=ControleAcesso(),
        relogio=lambda: MOMENTO_DECISAO,
    )
    controller.registrar_observador(ObservadorEvidenciaConsole())
    gestor = Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                     Perfil.GESTOR)

    controller.validar(gestor, DadosDecisaoEvidencia(aprovada.id, "APROVADA"))
    controller.validar(gestor, DadosDecisaoEvidencia(
        recusada.id, "RECUSADA", JUSTIFICATIVA_RECUSA))
    with pytest.raises(JustificativaObrigatoriaError):
        controller.validar(gestor, DadosDecisaoEvidencia(
            sem_decisao.id, "RECUSADA"))

    linhas = capsys.readouterr().out.splitlines()
    assert linhas == [
        "[Notificação ao preposto] Evidência 1 APROVADA em 09/12/2026 15:45 "
        "(contrato CT-2026-001, tarefa Limpeza do corredor)",
        "[Notificação ao preposto] Evidência 2 RECUSADA em 09/12/2026 15:45 "
        "(contrato CT-2026-001, tarefa Limpeza do corredor). "
        f"Justificativa: {JUSTIFICATIVA_RECUSA}",
    ]
