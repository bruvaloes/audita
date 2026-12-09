from entidade.evidencia import Evidencia
from negocio.evidencia_repositorio import EvidenciaRepositorio


class EvidenciaRepositorioMemoria(EvidenciaRepositorio):

    def __init__(self):
        self._evidencias: dict[int, Evidencia] = {}
        self._proximo_id: int = 1

    def salvar(self, evidencia: Evidencia) -> Evidencia:
        evidencia.id = self._proximo_id
        self._evidencias[evidencia.id] = evidencia
        self._proximo_id += 1
        return evidencia

    def buscar_por_id(self, id_evidencia: int) -> Evidencia | None:
        return self._evidencias.get(id_evidencia)

    def listar(
        self,
        numero_contrato: str | None = None,
        id_funcionario: int | None = None,
    ) -> list[Evidencia]:
        resultado = list(self._evidencias.values())
        if numero_contrato is not None:
            resultado = [e for e in resultado if e.numero_contrato == numero_contrato]
        if id_funcionario is not None:
            resultado = [e for e in resultado if e.id_funcionario == id_funcionario]
        return resultado

    def registrar_decisao(self, evidencia: Evidencia) -> None:
        guardada = self._evidencias.get(evidencia.id)
        if guardada is None:
            return
        guardada.situacao = evidencia.situacao
        guardada.justificativa = evidencia.justificativa
        guardada.id_gestor = evidencia.id_gestor
        guardada.decidida_em = evidencia.decidida_em

