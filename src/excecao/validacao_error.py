class ValidacaoError(Exception):
    """Base para qualquer regra de validação violada no cadastro."""


class CampoObrigatorioError(ValidacaoError):
    def __init__(self, campo: str):
        super().__init__(f"O campo '{campo}' é obrigatório.")


class CpfInvalidoError(ValidacaoError):
    def __init__(self):
        super().__init__("CPF inválido")


class NomeMuitoLongoError(ValidacaoError):
    def __init__(self, tamanho_maximo: int):
        super().__init__(f"Nome: use até {tamanho_maximo} caracteres")


class EmailInvalidoError(ValidacaoError):
    def __init__(self, tamanho_maximo: int):
        super().__init__(
            f"E-mail: use o formato nome@dominio, com até "
            f"{tamanho_maximo} caracteres"
        )


class PerfilInvalidoError(ValidacaoError):
    def __init__(self, valores_aceitos: str):
        super().__init__(f"Perfil: use um destes valores: {valores_aceitos}")


class UsuarioDuplicadoError(ValidacaoError):
    def __init__(self, campo: str):
        super().__init__(f"{campo} já cadastrado")


class TermosNaoAceitosError(ValidacaoError):
    def __init__(self):
        super().__init__(
            "Termos de Uso: aceite os Termos e a Política de Privacidade "
            "para concluir o cadastro"
        )


class DataInvalidaError(ValidacaoError):
    def __init__(self, campo: str):
        super().__init__(f"O campo '{campo}' deve estar no formato dd/mm/aaaa")


class ContratoNumeroJaCadastradoError(ValidacaoError):
    def __init__(self):
        super().__init__("Número de contrato já cadastrado")


class VigenciaInvalidaError(ValidacaoError):
    def __init__(self):
        super().__init__("A data de fim deve ser igual ou posterior à data de início")


class ArquivoInvalidoError(ValidacaoError):
    def __init__(self, mensagem: str = "Arquivo: use PDF ou DOCX com até 30 MB"):
        super().__init__(mensagem)


class PerfilNaoVinculavelError(ValidacaoError):
    def __init__(self):
        super().__init__("Perfil não pode ser vinculado a contrato")


class UltimoFiscalError(ValidacaoError):
    def __init__(self):
        super().__init__("O contrato deve ter ao menos um fiscal")


class ContratoComEvidenciasError(ValidacaoError):
    def __init__(self, mensagem: str = "Contrato com evidências não pode "
                                       "ser removido; encerre-o"):
        super().__init__(mensagem)


class ContratoJaEncerradoError(ValidacaoError):
    def __init__(self):
        super().__init__("Contrato já está encerrado")


class SituacaoInvalidaError(ValidacaoError):
    def __init__(self, valores_aceitos: str):
        super().__init__(f"Situação: use um destes valores: {valores_aceitos}")


class ContratoNaoEncontradoError(ValidacaoError):
    def __init__(self, mensagem: str = "Contrato não encontrado"):
        super().__init__(mensagem)


class NadaParaDesfazerError(ValidacaoError):
    def __init__(self):
        super().__init__("Nenhuma atualização para desfazer")


class FormatoRelatorioInvalidoError(ValidacaoError):
    def __init__(self, formatos_aceitos: str):
        super().__init__(
            f"Formato do relatório: use um destes valores: {formatos_aceitos}")


class FotoObrigatoriaError(ValidacaoError):
    def __init__(self):
        super().__init__("A foto é obrigatória")


class FormatoFotoInvalidoError(ValidacaoError):
    def __init__(self, formatos_aceitos: str):
        super().__init__(f"Foto: use um destes formatos: {formatos_aceitos}")


class TamanhoFotoExcedidoError(ValidacaoError):
    def __init__(self, tamanho_maximo_mb: int):
        super().__init__(f"Foto: use até {tamanho_maximo_mb} MB")


class ResolucaoFotoInvalidaError(ValidacaoError):
    def __init__(self, largura_minima: int, altura_minima: int):
        super().__init__(
            f"Foto: use resolução mínima de {largura_minima}x{altura_minima}")


class FuncionarioNaoVinculadoError(ValidacaoError):
    def __init__(self):
        super().__init__("Funcionário não está vinculado a este contrato")



class EvidenciaNaoEncontradaError(ValidacaoError):
    def __init__(self):
        super().__init__("Evidência não encontrada")


class DecisaoInvalidaError(ValidacaoError):
    def __init__(self, valores_aceitos: str):
        super().__init__(f"Decisão: use um destes valores: {valores_aceitos}")


class JustificativaObrigatoriaError(ValidacaoError):
    def __init__(self):
        super().__init__("Informe a justificativa da recusa")


class JustificativaInvalidaError(ValidacaoError):
    def __init__(self, tamanho_minimo: int, tamanho_maximo: int):
        super().__init__(
            f"Justificativa: use de {tamanho_minimo} a {tamanho_maximo} "
            f"caracteres")


class EvidenciaJaDecididaError(ValidacaoError):
    def __init__(self):
        super().__init__(
            "Evidência já decidida; a decisão não pode ser alterada")
