"""Testes do registro de evidência fotográfica (RF 09, Issue #71).

Cobre os critérios de aceite C1 a C7, e a cadeia de validação por Chain of
Responsibility (Issue #135).
"""
from datetime import date, datetime

import pytest
from PIL import Image

from controle.acesso.controle_acesso import ControleAcesso
from controle.dados_evidencia import DadosEvidencia
from controle.evidencia_controller import EvidenciaController
from entidade.contrato import Contrato
from entidade.perfil import Perfil
from entidade.situacao_contrato import SituacaoContrato
from entidade.situacao_validacao import SituacaoValidacao
from entidade.usuario import Usuario
from excecao.acesso_negado_error import AcessoNegadoError
from excecao.validacao_error import (
    CampoObrigatorioError,
    ContratoJaEncerradoError,
    ContratoNaoEncontradoError,
    FormatoFotoInvalidoError,
    FotoObrigatoriaError,
    FuncionarioNaoVinculadoError,
    ResolucaoFotoInvalidaError,
    TamanhoFotoExcedidoError,
)
from infraestrutura.contrato_repositorio_memoria import ContratoRepositorioMemoria
from infraestrutura.evidencia_repositorio_memoria import EvidenciaRepositorioMemoria


def funcionario(id_=5) -> Usuario:
    return Usuario(id_, "Carlos", "11122233344", "carlos@email.com", "carlos",
                    "hash", Perfil.FUNCIONARIO)


def gestor() -> Usuario:
    return Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                    Perfil.GESTOR)


@pytest.fixture
def contratos():
    return ContratoRepositorioMemoria()


@pytest.fixture
def contrato_ativo(contratos):
    contrato = contratos.salvar(Contrato(
        id=0, numero="CT-2026-001", empresa_contratada="Empresa Alpha",
        vigencia_inicio=date(2026, 1, 1), vigencia_fim=date(2026, 12, 31),
        arquivo=None, situacao=SituacaoContrato.ATIVO,
        usuarios_vinculados=[5]))
    return contrato


@pytest.fixture
def controller(contratos):
    return EvidenciaController(
        repositorio=EvidenciaRepositorioMemoria(),
        consulta_contratos=contratos,
        controle_acesso=ControleAcesso(),
        relogio=lambda: datetime(2026, 12, 8, 10, 0, 0),
    )


def foto(tmp_path, nome="foto.jpg", tamanho=(1280, 960), tamanho_bytes=None):
    caminho = tmp_path / nome
    Image.new("RGB", tamanho).save(caminho)
    if tamanho_bytes is not None:
        with open(caminho, "ab") as arquivo:
            faltam = tamanho_bytes - caminho.stat().st_size
            if faltam > 0:
                arquivo.write(b"\0" * faltam)
    return str(caminho)


def dados(numero_contrato="CT-2026-001", caminho_imagem=None):
    return DadosEvidencia(
        numero_contrato=numero_contrato, nome_tarefa="Poda de árvores",
        caminho_imagem=caminho_imagem, origem="CAMERA")


def test_c1_envio_valido_deve_registrar_a_evidencia(
        controller, contrato_ativo, tmp_path):
    caminho = foto(tmp_path, tamanho=(1280, 960))

    evidencia = controller.registrar(funcionario(), dados(caminho_imagem=caminho))

    assert evidencia.id == 1
    assert evidencia.situacao == SituacaoValidacao.PENDENTE
    assert evidencia.numero_contrato == "CT-2026-001"
    assert evidencia.id_funcionario == 5


def test_c2_sem_foto_deve_recusar(controller, contrato_ativo):
    with pytest.raises(FotoObrigatoriaError) as erro:
        controller.registrar(funcionario(), dados(caminho_imagem=None))
    assert str(erro.value) == "A foto é obrigatória"


def test_c3_foto_acima_de_5mb_deve_recusar_informando_o_limite(
        controller, contrato_ativo, tmp_path):
    caminho = foto(tmp_path, tamanho_bytes=8 * 1024 * 1024)

    with pytest.raises(TamanhoFotoExcedidoError) as erro:
        controller.registrar(funcionario(), dados(caminho_imagem=caminho))
    assert "5 MB" in str(erro.value)


def test_c4_formato_invalido_deve_recusar_informando_os_formatos(
        controller, contrato_ativo, tmp_path):
    caminho = tmp_path / "foto.gif"
    Image.new("RGB", (1280, 960)).save(caminho, format="GIF")

    with pytest.raises(FormatoFotoInvalidoError) as erro:
        controller.registrar(funcionario(), dados(caminho_imagem=str(caminho)))
    assert "JPG" in str(erro.value) and "PNG" in str(erro.value)


def test_c5_resolucao_abaixo_do_minimo_deve_recusar_informando_o_minimo(
        controller, contrato_ativo, tmp_path):
    caminho = foto(tmp_path, tamanho=(640, 480))

    with pytest.raises(ResolucaoFotoInvalidaError) as erro:
        controller.registrar(funcionario(), dados(caminho_imagem=caminho))
    assert "1024x768" in str(erro.value)


def test_c6_contrato_encerrado_nao_deve_registrar(controller, contratos, tmp_path):
    contratos.salvar(Contrato(
        id=0, numero="CT-2026-002", empresa_contratada="Empresa Beta",
        vigencia_inicio=date(2026, 1, 1), vigencia_fim=date(2026, 12, 31),
        arquivo=None, situacao=SituacaoContrato.ENCERRADO,
        usuarios_vinculados=[5]))
    caminho = foto(tmp_path)

    with pytest.raises(ContratoJaEncerradoError):
        controller.registrar(
            funcionario(), dados(numero_contrato="CT-2026-002", caminho_imagem=caminho))


def test_c6_contrato_inexistente_nao_deve_registrar(controller, tmp_path):
    caminho = foto(tmp_path)

    with pytest.raises(ContratoNaoEncontradoError):
        controller.registrar(
            funcionario(), dados(numero_contrato="CT-9999", caminho_imagem=caminho))


def test_c6_funcionario_nao_vinculado_nao_deve_registrar(
        controller, contrato_ativo, tmp_path):
    caminho = foto(tmp_path)

    with pytest.raises(FuncionarioNaoVinculadoError):
        controller.registrar(
            funcionario(id_=99), dados(caminho_imagem=caminho))


def test_c7_sem_geolocalizacao_deve_aceitar_e_gravar_sem_coordenadas(
        controller, contrato_ativo, tmp_path):
    caminho = foto(tmp_path)

    evidencia = controller.registrar(funcionario(), dados(caminho_imagem=caminho))

    assert evidencia.geolocalizacao is None


def test_nome_da_tarefa_obrigatorio(controller, contrato_ativo, tmp_path):
    caminho = foto(tmp_path)
    dados_sem_nome = DadosEvidencia(
        numero_contrato="CT-2026-001", nome_tarefa="  ",
        caminho_imagem=caminho, origem="CAMERA")

    with pytest.raises(CampoObrigatorioError):
        controller.registrar(funcionario(), dados_sem_nome)


@pytest.mark.parametrize("perfil_solicitante", [None, "GESTOR"])
def test_perfil_sem_permissao_nao_deve_registrar(
        controller, contrato_ativo, tmp_path, perfil_solicitante):
    caminho = foto(tmp_path)
    solicitante = gestor() if perfil_solicitante else None

    with pytest.raises(AcessoNegadoError):
        controller.registrar(solicitante, dados(caminho_imagem=caminho))
