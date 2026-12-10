"""RF 02, RN02.4 e C5: bloqueio do login por 15 minutos após 5 tentativas
seguidas com falha (Issue #57), nos repositórios em memória e SQLite."""
from datetime import datetime, timedelta

import pytest

from controle.autenticacao_controller import (
    MAX_TENTATIVAS_LOGIN,
    TEMPO_BLOQUEIO_LOGIN,
    AutenticacaoController,
)
from entidade.perfil import Perfil
from entidade.resultado_acesso import ResultadoAcesso
from entidade.usuario import Usuario
from excecao.acesso_bloqueado_error import AcessoBloqueadoError
from excecao.credenciais_invalidas_error import CredenciaisInvalidasError
from fronteira.autenticacao_fronteira import AutenticacaoFronteira
from infraestrutura.acesso_repositorio_memoria import AcessoRepositorioMemoria
from infraestrutura.usuario_repositorio_memoria import UsuarioRepositorioMemoria
from infraestrutura.usuario_repositorio_sqlite import UsuarioRepositorioSQLite

SENHA = "Senha@123"
SENHA_ERRADA = "Outra@123"
INICIO = datetime(2026, 12, 10, 14, 0, 0)
LIMITE_MENSAGEM = 120


class Relogio:
    """Relógio controlado pelo teste, para não esperar 15 minutos."""

    def __init__(self, agora: datetime):
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, **intervalo) -> None:
        self.agora += timedelta(**intervalo)


@pytest.fixture(params=["memoria", "sqlite"])
def usuarios(request, tmp_path):
    if request.param == "memoria":
        return UsuarioRepositorioMemoria()
    return UsuarioRepositorioSQLite(str(tmp_path / "usuarios.db"))


@pytest.fixture
def relogio():
    return Relogio(INICIO)


@pytest.fixture
def acessos():
    return AcessoRepositorioMemoria()


@pytest.fixture
def autenticacao(usuarios, acessos, hash_senha, relogio):
    return AutenticacaoController(usuarios, acessos, hash_senha, relogio)


@pytest.fixture
def maria(usuarios, hash_senha):
    return usuarios.salvar(Usuario(
        0, "Maria", "52998224725", "maria@email.com", "maria",
        hash_senha.gerar(SENHA), Perfil.GESTOR))


def errar(autenticacao, vezes, identificador="maria"):
    for _ in range(vezes):
        with pytest.raises(CredenciaisInvalidasError):
            autenticacao.autenticar(identificador, SENHA_ERRADA, "GESTOR")


def test_regra_e_5_falhas_e_15_minutos():
    assert MAX_TENTATIVAS_LOGIN == 5
    assert TEMPO_BLOQUEIO_LOGIN == timedelta(minutes=15)


# C5 – Bloqueio temporário

def test_c5_sexta_tentativa_com_a_senha_correta_e_recusada(autenticacao, maria):
    errar(autenticacao, 5)

    with pytest.raises(AcessoBloqueadoError) as erro:
        autenticacao.autenticar("maria", SENHA, "GESTOR")

    assert "bloqueado temporariamente" in str(erro.value)
    assert "14:15" in str(erro.value)
    assert len(str(erro.value)) <= LIMITE_MENSAGEM


def test_c5_quinta_falha_ainda_responde_credenciais_invalidas(
        autenticacao, maria):
    errar(autenticacao, 4)

    with pytest.raises(CredenciaisInvalidasError):
        autenticacao.autenticar("maria", SENHA_ERRADA, "GESTOR")


def test_c5_bloqueio_vale_ate_15_minutos_depois_da_quinta_falha(
        autenticacao, usuarios, maria, relogio):
    errar(autenticacao, 5)

    assert usuarios.buscar_por_login("maria").bloqueado_ate == (
        INICIO + timedelta(minutes=15))
    relogio.avancar(minutes=14, seconds=59)
    with pytest.raises(AcessoBloqueadoError):
        autenticacao.autenticar("maria", SENHA, "GESTOR")


def test_c5_depois_de_15_minutos_o_login_volta_a_funcionar(
        autenticacao, usuarios, maria, relogio):
    errar(autenticacao, 5)
    relogio.avancar(minutes=15)

    usuario = autenticacao.autenticar("maria", SENHA, "GESTOR")

    assert usuario.id == maria.id
    lido = usuarios.buscar_por_login("maria")
    assert (lido.tentativas_falhas, lido.bloqueado_ate) == (0, None)


def test_c5_bloqueio_vale_para_login_cpf_e_email(autenticacao, maria):
    errar(autenticacao, 5)

    for identificador in ("maria", "529.982.247-25", "MARIA@email.com"):
        with pytest.raises(AcessoBloqueadoError):
            autenticacao.autenticar(identificador, SENHA, "GESTOR")


def test_tentativa_durante_o_bloqueio_nao_prolonga_o_bloqueio(
        autenticacao, usuarios, maria, relogio):
    errar(autenticacao, 5)
    relogio.avancar(minutes=10)

    with pytest.raises(AcessoBloqueadoError):
        autenticacao.autenticar("maria", SENHA_ERRADA, "GESTOR")

    assert usuarios.buscar_por_login("maria").bloqueado_ate == (
        INICIO + timedelta(minutes=15))


def test_tentativa_durante_o_bloqueio_gera_acesso_bloqueado(
        autenticacao, acessos, maria):
    errar(autenticacao, 5)

    with pytest.raises(AcessoBloqueadoError):
        autenticacao.autenticar("maria", SENHA, "GESTOR")

    ultimo = acessos.listar_todos()[-1]
    assert (ultimo.usuario_id, ultimo.resultado) == (
        maria.id, ResultadoAcesso.BLOQUEADO)
    assert len(acessos.listar_todos()) == 6


def test_falhas_depois_do_bloqueio_contam_do_zero(
        autenticacao, maria, relogio):
    errar(autenticacao, 5)
    relogio.avancar(minutes=15)

    errar(autenticacao, 4)

    assert autenticacao.autenticar("maria", SENHA, "GESTOR").id == maria.id


def test_falha_isolada_apos_o_bloqueio_expirar_nao_deixa_bloqueado_ate_antigo(
        autenticacao, usuarios, maria, relogio):
    errar(autenticacao, 5)
    relogio.avancar(minutes=15)

    errar(autenticacao, 1)

    lido = usuarios.buscar_por_login("maria")
    assert (lido.tentativas_falhas, lido.bloqueado_ate) == (1, None)
    assert not lido.esta_bloqueado(relogio())


# Contador de falhas seguidas

def test_contador_conta_as_falhas_do_usuario(autenticacao, usuarios, maria):
    errar(autenticacao, 3)

    assert usuarios.buscar_por_login("maria").tentativas_falhas == 3


def test_login_com_sucesso_zera_o_contador(autenticacao, usuarios, maria):
    errar(autenticacao, 4)

    autenticacao.autenticar("maria", SENHA, "GESTOR")

    assert usuarios.buscar_por_login("maria").tentativas_falhas == 0


def test_falhas_precisam_ser_seguidas(autenticacao, maria):
    errar(autenticacao, 4)
    autenticacao.autenticar("maria", SENHA, "GESTOR")
    errar(autenticacao, 4)

    assert autenticacao.autenticar("maria", SENHA, "GESTOR").id == maria.id


def test_perfil_divergente_tambem_conta_como_falha(autenticacao, maria):
    for _ in range(5):
        with pytest.raises(CredenciaisInvalidasError):
            autenticacao.autenticar("maria", SENHA, "FISCAL")

    with pytest.raises(AcessoBloqueadoError):
        autenticacao.autenticar("maria", SENHA, "GESTOR")


def test_falhas_de_um_usuario_nao_bloqueiam_outro(
        autenticacao, usuarios, hash_senha, maria):
    usuarios.salvar(Usuario(
        0, "João", "11144477735", "joao@email.com", "joao",
        hash_senha.gerar(SENHA), Perfil.FISCAL))
    errar(autenticacao, 5)

    assert autenticacao.autenticar("joao", SENHA, "FISCAL").login == "joao"


def test_identificador_inexistente_nao_bloqueia_ninguem(autenticacao, maria):
    errar(autenticacao, 6, identificador="carlos")

    assert autenticacao.autenticar("maria", SENHA, "GESTOR").id == maria.id


def test_bloqueio_continua_depois_de_reabrir_o_banco(
        tmp_path, hash_senha, relogio):
    caminho = str(tmp_path / "usuarios.db")
    usuarios = UsuarioRepositorioSQLite(caminho)
    usuarios.salvar(Usuario(
        0, "Maria", "52998224725", "maria@email.com", "maria",
        hash_senha.gerar(SENHA), Perfil.GESTOR))
    errar(AutenticacaoController(
        usuarios, AcessoRepositorioMemoria(), hash_senha, relogio), 5)

    reaberto = AutenticacaoController(
        UsuarioRepositorioSQLite(caminho), AcessoRepositorioMemoria(),
        hash_senha, relogio)

    with pytest.raises(AcessoBloqueadoError):
        reaberto.autenticar("maria", SENHA, "GESTOR")


# Tela de login

def test_tela_mostra_o_bloqueio_e_nao_abre_o_painel(
        autenticacao, maria, painel, monkeypatch, capsys):
    errar(autenticacao, 5)
    fila = iter(("maria", "GESTOR"))
    monkeypatch.setattr("builtins.input", lambda _: next(fila))

    AutenticacaoFronteira(autenticacao, painel,
                          ler_senha=lambda _: SENHA).entrar()

    saida = capsys.readouterr().out
    assert "Acesso bloqueado temporariamente" in saida
    assert "PAINEL" not in saida
