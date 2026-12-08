from abc import ABC, abstractmethod

from controle.dados_evidencia import DadosEvidencia


class ValidadorEvidencia(ABC):
    """Handler da cadeia de validação do envio de evidência (Chain of
    Responsibility, GoF — Issue #135).

    Cada handler confere a sua própria regra e, se ela passar, encaminha o
    pedido para o próximo da cadeia. Para incluir uma nova regra, basta
    implementar um handler e encadeá-lo; os handlers existentes não mudam.
    """

    def __init__(self) -> None:
        self._proximo: "ValidadorEvidencia | None" = None

    def encadear(self, proximo: "ValidadorEvidencia") -> "ValidadorEvidencia":
        self._proximo = proximo
        return proximo

    def validar(self, dados: DadosEvidencia) -> None:
        self._verificar(dados)
        if self._proximo is not None:
            self._proximo.validar(dados)

    @abstractmethod
    def _verificar(self, dados: DadosEvidencia) -> None:
        ...
