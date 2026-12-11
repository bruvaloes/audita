import math
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from controle.acesso.controle_acesso import ControleAcesso
from controle.acesso.operacao import Operacao
from controle.dados_decisao_evidencia import DadosDecisaoEvidencia
from controle.dados_evidencia import DadosEvidencia
from controle.filtro_evidencias import (
    ITENS_POR_PAGINA_EVIDENCIAS,
    FiltroEvidencias,
)
from controle.notificacao.observador_evidencia import ObservadorEvidencia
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
from controle.validacao.validador_decisao_evidencia import (
    ValidadorDecisaoEvidencia,
)
from entidade.decisao_gestor import DecisaoGestor
from entidade.evidencia import Evidencia
from entidade.origem_evidencia import OrigemEvidencia
from entidade.situacao_validacao import SituacaoValidacao
from entidade.usuario import Usuario
from excecao.validacao_error import EvidenciaNaoEncontradaError
from log.log_auditoria import LogAuditoria
from log.operacao_log import OperacaoLog
from log.registro_log import RegistroLog
from negocio.contrato_repositorio import ConsultaContratos
from negocio.evidencia_repositorio import EvidenciaRepositorio


@dataclass
class ResultadoPaginadoEvidencias:
    """Resultado paginado da listagem de evidências (RN10.3)."""

    itens: list[Evidencia]
    pagina_atual: int
    total_paginas: int
    total_itens: int

    def __iter__(self):
        return iter((self.itens, self.total_paginas))

    def __len__(self):
        return len(self.itens)

    def __getitem__(self, index):
        return self.itens[index]


class EvidenciaController:
    """Registro, listagem e validação de evidências fotográficas de tarefa
    (RF 09 a RF 11).

    É o Subject do Observer (GoF) da decisão: ao aprovar ou recusar uma
    evidência, avisa os `ObservadorEvidencia` registrados, como o que
    notifica o preposto da empresa terceirizada.
    """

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
        self._validador_decisao = ValidadorDecisaoEvidencia()
        self._observadores: list[ObservadorEvidencia] = []

    def registrar_observador(self, observador: ObservadorEvidencia) -> None:
        """Passa a avisar o observador a cada decisão; registrar o mesmo
        observador de novo não o faz ser avisado duas vezes."""
        if observador not in self._observadores:
            self._observadores.append(observador)

    def remover_observador(self, observador: ObservadorEvidencia) -> None:
        """Deixa de avisar o observador; se ele não estava registrado, nada
        muda."""
        if observador in self._observadores:
            self._observadores.remove(observador)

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

    def listar(
        self,
        solicitante: Usuario | None,
        filtro: FiltroEvidencias | None = None,
    ) -> ResultadoPaginadoEvidencias:
        """Lista evidências para validação, com filtro e paginação (RF 10).

        RN10.2: pendentes primeiro, da mais antiga para a mais recente.
        """
        self._controle_acesso.verificar(solicitante, Operacao.LISTAR_EVIDENCIAS)
        filtro = filtro or FiltroEvidencias()
        evidencias = self._repositorio.listar(
            numero_contrato=filtro.numero_contrato,
            id_funcionario=filtro.id_funcionario,
        )

        if filtro.situacao:
            situacao = filtro.situacao
            if isinstance(situacao, str):
                situacao = SituacaoValidacao.de_texto(situacao)
            evidencias = [e for e in evidencias if e.situacao == situacao]

        evidencias.sort(
            key=lambda e: (e.situacao != SituacaoValidacao.PENDENTE, e.enviada_em))

        return self._paginar(evidencias, filtro.pagina, filtro.por_pagina)

    @staticmethod
    def _paginar(
        evidencias: list[Evidencia], pagina: int, por_pagina: int
    ) -> ResultadoPaginadoEvidencias:
        """Recorta a página pedida de evidências já filtradas e ordenadas."""
        total_itens = len(evidencias)
        total_paginas = (
            math.ceil(total_itens / por_pagina) if total_itens > 0 else 0)
        pagina_atual = max(1, pagina)
        inicio_idx = (pagina_atual - 1) * por_pagina
        fim_idx = inicio_idx + por_pagina

        return ResultadoPaginadoEvidencias(
            itens=evidencias[inicio_idx:fim_idx],
            pagina_atual=pagina_atual,
            total_paginas=total_paginas,
            total_itens=total_itens,
        )

    def listar_do_funcionario(
        self, solicitante: Usuario | None, pagina: int = 1
    ) -> ResultadoPaginadoEvidencias:
        """Lista os envios de evidência do próprio funcionário (RF 12).

        RN12.1: o funcionário vem do usuário autenticado, nunca de um
        parâmetro, pra não dar para consultar envios de outro.
        RN12.2: do envio mais recente para o mais antigo; no empate de data
        e hora, o de id maior, salvo depois, vem primeiro; 20 por página.
        """
        self._controle_acesso.verificar(
            solicitante, Operacao.CONSULTAR_PROPRIOS_ENVIOS)
        evidencias = self._repositorio.listar(id_funcionario=solicitante.id)
        evidencias.sort(key=lambda e: (e.enviada_em, e.id), reverse=True)
        return self._paginar(evidencias, pagina, ITENS_POR_PAGINA_EVIDENCIAS)

    def buscar_por_id(
        self, solicitante: Usuario | None, id_evidencia: int
    ) -> Evidencia | None:
        """Detalhe de uma evidência (RN10.4)."""
        self._controle_acesso.verificar(solicitante, Operacao.LISTAR_EVIDENCIAS)
        return self._repositorio.buscar_por_id(id_evidencia)

    def validar(
        self, solicitante: Usuario | None, dados: DadosDecisaoEvidencia
    ) -> Evidencia:
        """Aprova ou recusa uma evidência PENDENTE (RF 11).

        Grava o gestor e a data e hora da decisão (RN11.2) e registra a
        operação VALIDACAO no log (RN11.4). Quem decide se a evidência
        ainda aceita a decisão é o estado dela (State): uma evidência já
        decidida levanta EvidenciaJaDecididaError (RN11.3).

        Depois de a decisão ser gravada, avisa os observadores registrados
        (Observer). Se a decisão falhar, ninguém é avisado.
        """
        self._controle_acesso.verificar(solicitante, Operacao.VALIDAR_EVIDENCIA)
        evidencia = self._repositorio.buscar_por_id(dados.id_evidencia)
        if evidencia is None:
            raise EvidenciaNaoEncontradaError()
        situacao, justificativa = self._validador_decisao.validar(dados)
        decisao = DecisaoGestor(solicitante.id, self._relogio(), justificativa)

        if situacao == SituacaoValidacao.APROVADA:
            evidencia.aprovar(decisao)
        else:
            evidencia.recusar(decisao)
        self._repositorio.registrar_decisao(evidencia)
        self._registrar_validacao(solicitante, evidencia)
        self._notificar(evidencia)
        return evidencia

    def _notificar(self, evidencia: Evidencia) -> None:
        # Percorre uma cópia, para um observador poder se remover ao ser
        # avisado sem pular o próximo.
        for observador in list(self._observadores):
            observador.evidencia_decidida(evidencia)

    def _registrar_validacao(
        self, gestor: Usuario, evidencia: Evidencia
    ) -> None:
        if not self._log:
            return
        detalhes = (
            f"Evidência {evidencia.id} {evidencia.situacao.value} "
            f"(contrato {evidencia.numero_contrato}, "
            f"tarefa {evidencia.nome_tarefa})"
        )
        if evidencia.justificativa:
            detalhes += f": {evidencia.justificativa}"
        self._log.registrar(RegistroLog(
            usuario=gestor.login,
            operacao=OperacaoLog.VALIDACAO,
            data_hora=evidencia.decidida_em,
            detalhes=detalhes,
        ))
