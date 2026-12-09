from datetime import datetime
from typing import Callable

from controle.acesso.controle_acesso import ControleAcesso
from controle.acesso.operacao import Operacao
from controle.dados_evidencia import DadosEvidencia
from controle.validacao.evidencia.validador_contrato_disponivel import (
    ValidadorContratoDisponivel,
)
from controle.validacao.evidencia.validador_dados_tarefa import ValidadorDadosTarefa
from controle.validacao.evidencia.validador_foto_obrigatoria import (
    ValidadorFotoObrigatoria,
)
from controle.validacao.evidencia.validador_formato_foto import ValidadorFormatoFoto
from controle.validacao.evidencia.validador_resolucao_foto import (
    ValidadorResolucaoFoto,
)
from controle.validacao.evidencia.validador_tamanho_foto import ValidadorTamanhoFoto
from entidade.evidencia import Evidencia
from entidade.origem_evidencia import OrigemEvidencia
from entidade.situacao_validacao import SituacaoValidacao
from entidade.usuario import Usuario
from log.log_auditoria import LogAuditoria
from log.operacao_log import OperacaoLog
from log.registro_log import RegistroLog
from negocio.contrato_repositorio import ConsultaContratos
from negocio.evidencia_repositorio import EvidenciaRepositorio


class EvidenciaController:
    """Registro de evidências fotográficas de tarefa (RF 09)."""

    def __init__(
        self,
        repositorio: EvidenciaRepositorio,
        consulta_contratos: ConsultaContratos,
        controle_acesso: ControleAcesso,
        relogio: Callable[[], datetime] = datetime.now,
        log: LogAuditoria | None = None,
    ):
        self._repositorio = repositorio
        self._controle_acesso = controle_acesso
        self._relogio = relogio
        self._log = log
        self._validador = self._montar_cadeia(consulta_contratos)

    @staticmethod
    def _montar_cadeia(
        consulta_contratos: ConsultaContratos,
    ) -> ValidadorDadosTarefa:
        primeiro = ValidadorDadosTarefa()
        primeiro \
            .encadear(ValidadorFotoObrigatoria()) \
            .encadear(ValidadorFormatoFoto()) \
            .encadear(ValidadorTamanhoFoto()) \
            .encadear(ValidadorResolucaoFoto()) \
            .encadear(ValidadorContratoDisponivel(consulta_contratos))
        return primeiro

    def registrar(
        self, solicitante: Usuario | None, dados: DadosEvidencia
    ) -> Evidencia:
        """Registra a evidência como PENDENTE (RN09.4).

        Levanta AcessoNegadoError se o solicitante não for Funcionário, e
        uma subclasse de ValidacaoError se algum dado for inválido.
        """
        self._controle_acesso.verificar(solicitante, Operacao.REGISTRAR_EVIDENCIA)
        dados_com_funcionario = DadosEvidencia(
            numero_contrato=dados.numero_contrato,
            nome_tarefa=dados.nome_tarefa,
            caminho_imagem=dados.caminho_imagem,
            origem=dados.origem,
            descricao=dados.descricao,
            geolocalizacao=dados.geolocalizacao,
            id_funcionario=solicitante.id,
        )
        self._validador.validar(dados_com_funcionario)
        evidencia = self._repositorio.salvar(Evidencia(
            id=0,
            caminho_imagem=dados.caminho_imagem,
            enviada_em=self._relogio(),
            geolocalizacao=dados.geolocalizacao,
            origem=OrigemEvidencia.de_texto(dados.origem),
            situacao=SituacaoValidacao.PENDENTE,
            id_funcionario=solicitante.id,
            numero_contrato=dados.numero_contrato,
            nome_tarefa=dados.nome_tarefa,
        ))
        if self._log:
            self._log.registrar(RegistroLog(
                usuario=solicitante.login,
                operacao=OperacaoLog.CADASTRO,
                data_hora=self._relogio(),
                detalhes=f"Evidência registrada para o contrato {dados.numero_contrato}",
            ))
        return evidencia
