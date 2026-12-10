"""RN02.5: a sessão expira após 30 minutos sem interação (C6)."""
from datetime import datetime, timedelta

from controle.acesso.controle_acesso import ControleAcesso
from controle.acesso.operacao import Operacao
from controle.sessao import Sessao
from entidade.perfil import Perfil
from entidade.usuario import Usuario
from fronteira.painel_fronteira import AcaoDoPainel, PainelFronteira

INICIO = datetime(2026, 10, 28, 10, 0, 0)


class RelogioControlavel:
    """Relógio injetável que avança sob comando, para testar a expiração
    sem esperar o tempo real."""

    def __init__(self, inicio: datetime):
        self._agora = inicio

    def __call__(self) -> datetime:
        return self._agora

    def avancar(self, minutos: int) -> None:
        self._agora += timedelta(minutes=minutos)


def nova_sessao(relogio: RelogioControlavel) -> tuple[Sessao, Usuario]:
    sessao = Sessao(relogio=relogio)
    usuario = Usuario(1, "Ana", "52998224725", "ana@email.com", "ana",
                       "hash", Perfil.GESTOR)
    sessao.iniciar(usuario)
    return sessao, usuario


def test_sessao_nao_expira_logo_apos_iniciar():
    sessao, _ = nova_sessao(RelogioControlavel(INICIO))

    assert not sessao.expirada()


def test_sessao_expira_apos_30_minutos_sem_interacao():
    relogio = RelogioControlavel(INICIO)
    sessao, _ = nova_sessao(relogio)

    relogio.avancar(30)

    assert sessao.expirada()


def test_sessao_nao_expira_antes_dos_30_minutos():
    relogio = RelogioControlavel(INICIO)
    sessao, _ = nova_sessao(relogio)

    relogio.avancar(29)

    assert not sessao.expirada()


def test_sessao_nao_expira_quando_a_interacao_e_renovada():
    relogio = RelogioControlavel(INICIO)
    sessao, _ = nova_sessao(relogio)

    relogio.avancar(20)
    sessao.registrar_interacao()
    relogio.avancar(20)

    assert not sessao.expirada()


def test_sessao_sem_usuario_nao_expira():
    sessao = Sessao(relogio=RelogioControlavel(INICIO))

    assert not sessao.expirada()


def test_encerrar_limpa_a_marca_de_interacao():
    relogio = RelogioControlavel(INICIO)
    sessao, _ = nova_sessao(relogio)

    sessao.encerrar()
    relogio.avancar(60)

    assert not sessao.expirada()


def test_c6_painel_deve_encerrar_e_nao_executar_a_acao_quando_a_sessao_expira(
        monkeypatch, capsys):
    """30 minutos se passam entre o login e a escolha da ação (C6)."""
    relogio = RelogioControlavel(INICIO)
    sessao = Sessao(relogio=relogio)
    usuario = Usuario(1, "Ana", "52998224725", "ana@email.com", "ana",
                       "hash", Perfil.GESTOR)
    executada = []
    painel = PainelFronteira(sessao, ControleAcesso())
    painel.registrar(AcaoDoPainel(
        Operacao.LISTAR_USUARIOS, "Listar usuários",
        lambda: executada.append(True)))

    def entrada(_):
        relogio.avancar(30)
        return "1"

    monkeypatch.setattr("builtins.input", entrada)
    painel.abrir(usuario)

    saida = capsys.readouterr().out
    assert "Sessão expirada" in saida
    assert not executada


def test_painel_deve_executar_a_acao_quando_a_sessao_nao_expirou(
        monkeypatch, capsys):
    """29 minutos se passam entre o login e a escolha da ação."""
    relogio = RelogioControlavel(INICIO)
    sessao = Sessao(relogio=relogio)
    usuario = Usuario(1, "Ana", "52998224725", "ana@email.com", "ana",
                       "hash", Perfil.GESTOR)
    executada = []
    painel = PainelFronteira(sessao, ControleAcesso())
    painel.registrar(AcaoDoPainel(
        Operacao.LISTAR_USUARIOS, "Listar usuários",
        lambda: executada.append(True)))
    respostas = iter(("1", "0"))

    def entrada(_):
        resposta = next(respostas)
        if resposta == "1":
            relogio.avancar(29)
        return resposta

    monkeypatch.setattr("builtins.input", entrada)
    painel.abrir(usuario)

    assert executada
