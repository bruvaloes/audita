from datetime import datetime, timedelta
from typing import Callable

from controle.seguranca.hash_senha import HashSenha
from controle.validacao.validador_email import SEPARADOR_EMAIL
from entidade.acesso import Acesso
from entidade.cpf import normalizar_cpf
from entidade.email import normalizar_email
from entidade.perfil import Perfil
from entidade.resultado_acesso import ResultadoAcesso
from entidade.usuario import Usuario
from excecao.acesso_bloqueado_error import AcessoBloqueadoError
from excecao.credenciais_invalidas_error import CredenciaisInvalidasError
from negocio.acesso_repositorio import PersistenciaAcessos
from negocio.usuario_repositorio import UsuarioRepositorio

# Senha sem valor: só dá trabalho ao verificador quando o usuário não existe.
SENHA_FICTICIA = "senha-ficticia-sem-usuario"

TENTATIVAS_PARA_BLOQUEIO = 5
TEMPO_DE_BLOQUEIO = timedelta(minutes=15)


class AutenticacaoController:
    """Autentica um usuário e registra cada tentativa como um Acesso."""

    def __init__(self, usuarios: UsuarioRepositorio,
                 acessos: PersistenciaAcessos,
                 hash_senha: HashSenha,
                 relogio: Callable[[], datetime] = datetime.now):
        self._usuarios = usuarios
        self._acessos = acessos
        self._hash_senha = hash_senha
        self._relogio = relogio
        self._hash_ficticio = hash_senha.gerar(SENHA_FICTICIA)

    def autenticar(self, identificador: str, senha: str,
                   perfil: str) -> Usuario:
        """Retorna o usuário autenticado ou levanta CredenciaisInvalidasError
        ou AcessoBloqueadoError.

        `identificador` é o login, o CPF (com ou sem pontuação) ou o e-mail, sem
        diferenciar maiúsculas de minúsculas (RN02.1).
        Toda tentativa gera exatamente um Acesso; se o registro falhar, a
        PersistenciaError sobe e o login não é concedido.
        Após 5 falhas seguidas para o mesmo usuário, o login fica bloqueado
        por 15 minutos, mesmo com a senha correta (RN02.4); o contador zera
        após um login bem-sucedido.
        """
        usuario = self._localizar(identificador.strip())
        perfil_informado = self._ler_perfil(perfil)
        # A senha é sempre verificada, para a falha não ser mais rápida
        # quando o usuário não existe.
        senha_confere = self._senha_confere(usuario, senha)
        agora = self._relogio()

        if usuario is not None and self._bloqueado(usuario, agora):
            self._registrar(usuario, perfil_informado, ResultadoAcesso.BLOQUEADO)
            raise AcessoBloqueadoError()

        autenticou = (
            usuario is not None
            and senha_confere
            and usuario.ativo
            and usuario.perfil == perfil_informado
        )
        if usuario is not None:
            self._atualizar_tentativas(usuario, autenticou, agora)

        resultado = (ResultadoAcesso.SUCESSO if autenticou
                     else ResultadoAcesso.CREDENCIAIS_INVALIDAS)
        self._registrar(usuario, perfil_informado, resultado)

        if not autenticou:
            raise CredenciaisInvalidasError()
        return usuario

    @staticmethod
    def _bloqueado(usuario: Usuario, agora: datetime) -> bool:
        return (usuario.bloqueado_ate is not None
                and agora < usuario.bloqueado_ate)

    def _atualizar_tentativas(self, usuario: Usuario, autenticou: bool,
                               agora: datetime) -> None:
        if autenticou:
            usuario.tentativas_falhas = 0
            usuario.bloqueado_ate = None
        else:
            usuario.tentativas_falhas += 1
            if usuario.tentativas_falhas >= TENTATIVAS_PARA_BLOQUEIO:
                usuario.bloqueado_ate = agora + TEMPO_DE_BLOQUEIO
        self._usuarios.atualizar(usuario)

    def _localizar(self, identificador: str) -> Usuario | None:
        if SEPARADOR_EMAIL in identificador:
            return self._usuarios.buscar_por_email(
                normalizar_email(identificador))
        cpf = normalizar_cpf(identificador)
        if cpf.isascii() and cpf.isdigit():
            return self._usuarios.buscar_por_cpf(cpf)
        return self._usuarios.buscar_por_login(identificador)

    @staticmethod
    def _ler_perfil(texto: str) -> Perfil | None:
        try:
            return Perfil.de_texto(texto)
        except ValueError:
            return None

    def _senha_confere(self, usuario: Usuario | None, senha: str) -> bool:
        hash_conferido = usuario.senha_hash if usuario else self._hash_ficticio
        return self._hash_senha.verificar(senha, hash_conferido)

    def _registrar(self, usuario: Usuario | None, perfil: Perfil | None,
                   resultado: ResultadoAcesso) -> None:
        self._acessos.salvar(Acesso(
            id=0,
            usuario_id=usuario.id if usuario else None,
            perfil=perfil,
            data_hora=self._relogio(),
            resultado=resultado,
        ))
