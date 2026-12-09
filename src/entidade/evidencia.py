from dataclasses import dataclass
from datetime import datetime

from entidade.decisao_gestor import DecisaoGestor
from entidade.estado_evidencia.estado_evidencia import EstadoEvidencia
from entidade.estado_evidencia.estados import estado_da_situacao
from entidade.origem_evidencia import OrigemEvidencia
from entidade.situacao_validacao import SituacaoValidacao


@dataclass
class Evidencia:
    """Evidência fotográfica de uma tarefa auditada.

    Atributos
    ---------
    id              : identificador único atribuído pelo repositório.
    caminho_imagem  : caminho no sistema de arquivos onde a imagem está armazenada.
                      A imagem deve ser JPG/JPEG/PNG com até 5 MB e mínimo 1024×768.
    enviada_em      : data e hora do envio.
    geolocalizacao  : string com coordenadas geográficas (opcional).
    origem          : CAMERA ou GALERIA.
    situacao        : PENDENTE, APROVADA ou RECUSADA.
    id_funcionario  : id do funcionário que enviou a evidência.
    numero_contrato : número do contrato ao qual a evidência pertence.
    nome_tarefa     : nome da tarefa auditada.
    justificativa   : justificativa do gestor; obrigatória na recusa (RN11.1).
    id_gestor       : id do gestor que decidiu (RN11.2).
    decidida_em     : data e hora da decisão (RN11.2).

    A situação é guardada como valor, para os repositórios a gravarem, e o
    comportamento de cada situação fica no estado correspondente (State).
    """

    id: int
    caminho_imagem: str
    enviada_em: datetime
    geolocalizacao: str | None
    origem: OrigemEvidencia
    situacao: SituacaoValidacao
    id_funcionario: int
    numero_contrato: str
    nome_tarefa: str
    justificativa: str | None = None
    id_gestor: int | None = None
    decidida_em: datetime | None = None

    @property
    def estado(self) -> EstadoEvidencia:
        return estado_da_situacao(self.situacao)

    @property
    def esta_pendente(self) -> bool:
        """A evidência ainda aguarda a decisão do gestor (RN11.3)."""
        return self.estado.aceita_decisao

    def aprovar(self, decisao: DecisaoGestor) -> None:
        """Levanta EvidenciaJaDecididaError se a evidência já foi decidida."""
        self.estado.aprovar(self, decisao)

    def recusar(self, decisao: DecisaoGestor) -> None:
        """Levanta EvidenciaJaDecididaError se a evidência já foi decidida, e
        JustificativaObrigatoriaError se faltar a justificativa (RN11.1)."""
        self.estado.recusar(self, decisao)

    def __repr__(self) -> str:
        """Representação técnica completa da Evidencia."""
        decidida_em = (self.decidida_em.isoformat()
                       if self.decidida_em else None)
        return (
            f"Evidencia(id={self.id}, "
            f"caminho_imagem={self.caminho_imagem!r}, "
            f"enviada_em={self.enviada_em.isoformat()}, "
            f"geolocalizacao={self.geolocalizacao!r}, "
            f"origem={self.origem.name}, "
            f"situacao={self.situacao.name}, "
            f"id_funcionario={self.id_funcionario}, "
            f"numero_contrato={self.numero_contrato!r}, "
            f"nome_tarefa={self.nome_tarefa!r}, "
            f"justificativa={self.justificativa!r}, "
            f"id_gestor={self.id_gestor}, "
            f"decidida_em={decidida_em})"
        )

    def __str__(self) -> str:
        """Representação legível para exibição em menus, logs, etc."""
        enviada = self.enviada_em.strftime("%d/%m/%Y %H:%M")
        return (
            f"[{self.situacao.name}] {self.nome_tarefa} — "
            f"{self.numero_contrato} ({enviada}, {self.origem.name})"
        )
