import sqlite3
from datetime import datetime

from entidade.usuario import Usuario
from entidade.perfil import Perfil
from negocio.usuario_repositorio import UsuarioRepositorio
from excecao.persistencia_error import (
    ConexaoPersistenciaError,
    EscritaPersistenciaError,
    LeituraPersistenciaError,
)

COLUNAS_USUARIO = (
    "id, nome, cpf, email, login, senha, perfil, ativo, aceite_termos_em, "
    "tentativas_falhas, bloqueado_ate"
)

# Colunas do bloqueio por tentativas (RN02.4), acrescentadas a bancos
# criados antes delas.
COLUNAS_BLOQUEIO = {
    "tentativas_falhas": "INTEGER NOT NULL DEFAULT 0",
    "bloqueado_ate": "TEXT",
}


class UsuarioRepositorioSQLite(UsuarioRepositorio):
    """Implementação do repositório de usuários utilizando SQLite."""

    def __init__(self, db_name: str = "usuarios.db"):
        self.db_name = db_name
        self._criar_tabela()

    def _conectar(self) -> sqlite3.Connection:
        try:
            conexao = sqlite3.connect(self.db_name)
            conexao.create_function("casefold", 1, str.casefold)
            return conexao
        except sqlite3.Error as e:
            raise ConexaoPersistenciaError(f"Erro ao conectar ao banco de dados: {e}") from e

    def _criar_tabela(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            login TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            perfil TEXT NOT NULL,
            ativo BOOLEAN NOT NULL DEFAULT 1,
            aceite_termos_em TEXT,
            tentativas_falhas INTEGER NOT NULL DEFAULT 0,
            bloqueado_ate TEXT
        )
        """
        try:
            with self._conectar() as conn:
                conn.execute(query)
                self._incluir_colunas_bloqueio(conn)
        except sqlite3.Error as e:
            raise ConexaoPersistenciaError(f"Erro ao criar tabela no banco: {e}") from e

    @staticmethod
    def _incluir_colunas_bloqueio(conn: sqlite3.Connection) -> None:
        existentes = {
            coluna[1] for coluna in conn.execute("PRAGMA table_info(usuarios)")
        }
        for nome, tipo in COLUNAS_BLOQUEIO.items():
            if nome not in existentes:
                conn.execute(f"ALTER TABLE usuarios ADD COLUMN {nome} {tipo}")

    def salvar(self, usuario: Usuario) -> Usuario:
        query = """
        INSERT INTO usuarios (nome, cpf, email, login, senha, perfil, ativo,
                              aceite_termos_em)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        try:
            with self._conectar() as conn:
                cursor = conn.execute(query, (
                    usuario.nome,
                    usuario.cpf,
                    usuario.email,
                    usuario.login,
                    usuario.senha_hash,
                    usuario.perfil.value,
                    usuario.ativo,
                    self._formatar_data(usuario.aceite_termos_em)
                ))
                usuario.id = cursor.lastrowid
                return usuario
        except sqlite3.Error as e:
            raise EscritaPersistenciaError(f"Erro ao salvar usuário no banco: {e}") from e

    def atualizar_tentativas_login(self, usuario: Usuario) -> None:
        query = """
        UPDATE usuarios SET tentativas_falhas = ?, bloqueado_ate = ?
        WHERE id = ?
        """
        try:
            with self._conectar() as conn:
                conn.execute(query, (
                    usuario.tentativas_falhas,
                    self._formatar_data(usuario.bloqueado_ate),
                    usuario.id,
                ))
        except sqlite3.Error as e:
            raise EscritaPersistenciaError(
                f"Erro ao atualizar as tentativas de login no banco: {e}"
            ) from e

    def listar_todos(self) -> list[Usuario]:
        query = f"SELECT {COLUNAS_USUARIO} FROM usuarios"
        usuarios = []
        try:
            with self._conectar() as conn:
                cursor = conn.execute(query)
                for row in cursor.fetchall():
                    usuarios.append(self._montar_usuario(row))
        except sqlite3.Error as e:
            raise LeituraPersistenciaError(f"Erro ao listar usuários: {e}") from e
        return usuarios

    def buscar_por_cpf(self, cpf: str) -> Usuario | None:
        return self._buscar_um("cpf", cpf, "CPF")

    def buscar_por_login(self, login: str) -> Usuario | None:
        # O login é único sem diferenciar maiúsculas de minúsculas.
        return self._buscar_um("casefold(login)", login.casefold(), "login")

    def buscar_por_email(self, email: str) -> Usuario | None:
        return self._buscar_um("email", email, "E-mail")

    def _buscar_um(self, coluna: str, valor: str,
                   descricao: str) -> Usuario | None:
        # `coluna` vem sempre de código interno, nunca de entrada do usuário.
        query = f"SELECT {COLUNAS_USUARIO} FROM usuarios WHERE {coluna} = ?"
        try:
            with self._conectar() as conn:
                row = conn.execute(query, (valor,)).fetchone()
        except sqlite3.Error as e:
            raise LeituraPersistenciaError(
                f"Erro ao buscar usuário por {descricao}: {e}"
            ) from e
        return self._montar_usuario(row) if row else None

    def _montar_usuario(self, row: tuple) -> Usuario:
        return Usuario(
            id=row[0],
            nome=row[1],
            cpf=row[2],
            email=row[3],
            login=row[4],
            senha_hash=row[5],
            perfil=Perfil(row[6]),
            ativo=bool(row[7]),
            aceite_termos_em=self._ler_data(row[8]),
            tentativas_falhas=row[9],
            bloqueado_ate=self._ler_data(row[10]),
        )

    @staticmethod
    def _formatar_data(data: datetime | None) -> str | None:
        return data.isoformat() if data else None

    @staticmethod
    def _ler_data(texto: str | None) -> datetime | None:
        return datetime.fromisoformat(texto) if texto else None

