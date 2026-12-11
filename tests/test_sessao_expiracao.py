"""RF 02, RN02.5 e C6: a sessão expira após 30 minutos sem interação e a
tela volta ao login (Issue #57)."""
from datetime import datetime, timedelta

import pytest

from controle.acesso.controle_acesso import ControleAcesso
from controle.acesso.operacao import Operacao
from controle.autenticacao_controller import AutenticacaoController
from controle.sessao import TEMPO_LIMITE_SESSAO, Sessao
from entidade.perfil import Perfil
from entidade.usuario import Usuario
from fronteira.autenticacao_fronteira import AutenticacaoFronteira
from fronteira.painel_fronteira import (
    MENSAGEM_SESSAO_EXPIRADA,
    AcaoDoPainel,
    PainelFronteira,
)

SENHA = "Senha@123"
INICIO = datetime(2026, 12, 10, 14, 0, 0)


class Relogio:
    """Relógio controlado pelo teste, para não esperar 30 minutos."""

    def __init__(self, agora: datetime):
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, **intervalo) -> None:
        self.agora += timedelta(**intervalo)


def ana() -> Usuario:
    return Usuario(1, "Ana", "52998224725", "ana@email.com", "ana", "hash",
                   Perfil.GESTOR)


@pytest.fixture
def relogio():
    return Relogio(INICIO)


@pytest.fixture
def sessao(relogio):
    return Sessao(relogio)


@pytest.fixture
def execucoes():
    return []


@pytest.fixture
def painel(sessao, execucoes):
    painel = PainelFronteira(sessao, ControleAcesso())
    painel.registrar(AcaoDoPainel(
        Operacao.LISTAR_USUARIOS, "Listar usuários",
        lambda: execucoes.append("listar")))
    return painel


def responder(monkeypatch, relogio, *passos):
    """Cada passo é (minutos de espera antes de responder, resposta)."""
    fila = iter(passos)

    def entrada(_):
        minutos, resposta = next(fila)
        relogio.avancar(minutes=minutos)
        return resposta

    monkeypatch.setattr("builtins.input", entrada)


# Sessao

def test_tempo_limite_e_30_minutos():
    assert TEMPO_LIMITE_SESSAO == timedelta(minutes=30)


def test_sessao_nao_expira_antes_de_30_minutos(sessao, relogio):
    sessao.iniciar(ana())
    relogio.avancar(minutes=29, seconds=59)

    assert not sessao.expirou()


def test_sessao_expira_com_30_minutos_sem_interacao(sessao, relogio):
    sessao.iniciar(ana())
    relogio.avancar(minutes=30)

    assert sessao.expirou()


def test_interacao_renova_o_prazo(sessao, relogio):
    sessao.iniciar(ana())
    relogio.avancar(minutes=20)
    sessao.registrar_interacao()
    relogio.avancar(minutes=20)

    assert not sessao.expirou()


def test_sessao_sem_usuario_nao_expira(sessao, relogio):
    relogio.avancar(hours=2)

    assert not sessao.expirou()


def test_encerrar_limpa_o_usuario_e_o_prazo(sessao, relogio):
    sessao.iniciar(ana())
    sessao.encerrar()
    relogio.avancar(hours=1)

    assert sessao.usuario_atual is None
    assert not sessao.expirou()


# Painel

def test_c6_acao_depois_de_30_minutos_nao_e_executada(
        painel, relogio, execucoes, monkeypatch, capsys):
    responder(monkeypatch, relogio, (30, "1"))

    expirou = painel.abrir(ana())

    assert expirou is True
    assert execucoes == []
    assert MENSAGEM_SESSAO_EXPIRADA in capsys.readouterr().out


def test_c6_painel_encerra_a_sessao_ao_expirar(
        painel, sessao, relogio, monkeypatch):
    responder(monkeypatch, relogio, (45, "1"))

    painel.abrir(ana())

    assert sessao.usuario_atual is None


def test_acao_antes_de_30_minutos_e_executada(
        painel, relogio, execucoes, monkeypatch):
    responder(monkeypatch, relogio, (29, "1"), (0, "0"))

    expirou = painel.abrir(ana())

    assert expirou is False
    assert execucoes == ["listar"]


def test_cada_escolha_renova_o_prazo(painel, relogio, execucoes, monkeypatch):
    responder(monkeypatch, relogio, (20, "1"), (20, "1"), (20, "1"), (0, "0"))

    assert painel.abrir(ana()) is False
    assert execucoes == ["listar"] * 3


def test_opcao_invalida_tambem_conta_como_interacao(
        painel, relogio, execucoes, monkeypatch):
    responder(monkeypatch, relogio, (20, "9"), (20, "1"), (0, "0"))

    assert painel.abrir(ana()) is False
    assert execucoes == ["listar"]


def test_tempo_dentro_da_acao_conta_como_interacao(
        sessao, relogio, monkeypatch):
    """Uma ação demorada (o usuário preenchendo um formulário) não faz a
    sessão expirar logo em seguida."""
    painel = PainelFronteira(sessao, ControleAcesso())
    painel.registrar(AcaoDoPainel(
        Operacao.LISTAR_USUARIOS, "Listar usuários",
        lambda: relogio.avancar(minutes=40)))
    responder(monkeypatch, relogio, (0, "1"), (5, "1"), (0, "0"))

    assert painel.abrir(ana()) is False


def test_sair_depois_de_30_minutos_sai_normalmente(
        painel, relogio, monkeypatch, capsys):
    responder(monkeypatch, relogio, (60, "0"))

    assert painel.abrir(ana()) is False
    saida = capsys.readouterr().out
    assert "Saindo do painel..." in saida
    assert MENSAGEM_SESSAO_EXPIRADA not in saida


# Tela de login

@pytest.fixture
def autenticacao(repositorio, acessos, hash_senha, relogio):
    repositorio.salvar(Usuario(
        0, "Maria", "52998224725", "maria@email.com", "maria",
        hash_senha.gerar(SENHA), Perfil.GESTOR))
    return AutenticacaoController(repositorio, acessos, hash_senha, relogio)


def test_c6_sessao_expirada_volta_para_a_tela_de_login(
        autenticacao, painel, relogio, execucoes, monkeypatch, capsys):
    # login, painel sem uso por 30 minutos, novo login e saída do painel
    responder(monkeypatch, relogio,
              (0, "maria"), (0, "GESTOR"),
              (30, "1"),
              (0, "maria"), (0, "GESTOR"),
              (0, "1"), (0, "0"))

    AutenticacaoFronteira(autenticacao, painel,
                          ler_senha=lambda _: SENHA).entrar()

    saida = capsys.readouterr().out
    assert saida.count("--- Login ---") == 2
    assert saida.count("PAINEL DO GESTOR") == 2
    assert MENSAGEM_SESSAO_EXPIRADA in saida
    assert execucoes == ["listar"]


def test_c6_novo_login_com_erro_volta_ao_menu(
        autenticacao, painel, relogio, monkeypatch, capsys):
    responder(monkeypatch, relogio,
              (0, "maria"), (0, "GESTOR"),
              (31, "1"),
              (0, "maria"), (0, "FISCAL"))

    AutenticacaoFronteira(autenticacao, painel,
                          ler_senha=lambda _: SENHA).entrar()

    saida = capsys.readouterr().out
    assert saida.count("--- Login ---") == 2
    assert "Credenciais inválidas" in saida
