# ADR 0006 · Chain of Responsibility na validação da evidência

- **Status:** aceito
- **Data:** 08/12/2026 - Sprint 6

## Contexto

O RF 09 (RN09.1, RN09.2 e RN09.5) exige várias conferências antes de registrar uma evidência fotográfica: nome da tarefa obrigatório e até 100 caracteres, descrição opcional até 255, foto obrigatória, formato JPG/JPEG/PNG, até 5 MB, resolução mínima 1024x768, e o contrato deve existir, estar ATIVO e ter o funcionário vinculado. Cada regra recusa com uma mensagem própria (C2 a C6 da #71), e a primeira que falhar deve interromper as demais — não faz sentido, por exemplo, checar a resolução de um arquivo que já foi recusado por formato.

O projeto já tem um jeito de separar uma regra por classe (`ValidadorCadastroUsuario`, em `src/controle/validacao/`): uma lista de `Validador`/`RegraCadastro`, percorrida por um laço no controller, que chama `validar()` em cada um. Essa lista funciona bem quando todas as regras são independentes e sempre precisam rodar, mas aqui o pedido é sequencial por natureza (um dado só existe se o anterior passou) e a #29 pede um padrão novo, ainda não usado no projeto.

## Decisão

Aplicar o padrão **Chain of Responsibility** (GoF) na validação do envio de evidência, em `src/controle/validacao/evidencia/`:

- **Handler (`ValidadorEvidencia`):** classe abstrata com `encadear(proximo)` e `validar(dados)`; cada handler implementa `_verificar(dados)` com a sua regra e, se ela passar, `validar()` encaminha para o próximo da cadeia.
- **Handlers concretos:** `ValidadorDadosTarefa` (RN09.1), `ValidadorFotoObrigatoria`, `ValidadorFormatoFoto`, `ValidadorTamanhoFoto`, `ValidadorResolucaoFoto` (RN09.2) e `ValidadorContratoDisponivel` (RN09.5), nessa ordem.
- **Client (`EvidenciaController`):** monta a cadeia uma vez, no construtor, e só chama `validar()` no primeiro handler; não sabe quantos handlers existem nem em que ordem checam.

Diferença do estilo já usado em `ValidadorCadastroUsuario`: lá, o controller é quem decide percorrer a lista inteira (nenhum `Validador` conhece o próximo); aqui, cada handler é que decide se o pedido segue adiante, o que encaixa melhor numa sequência onde parar no primeiro erro é o comportamento esperado.

## Alternativas consideradas

- **Lista de validadores (estilo `ValidadorCadastroUsuario`):** já usado no projeto, não atende ao pedido de um padrão novo (#29) e deixa a ordem/interrupção por conta do laço do controller, não de cada regra.
- **State:** resolve a situação da evidência (PENDENTE/APROVADA/RECUSADA, issue #136), não a sequência de validações do envio — são problemas diferentes.
- **Template Method:** fixaria o passo a passo numa única classe com métodos abstratos por etapa; obrigaria uma subclasse por combinação de regras, em vez de handlers reaproveitáveis e reordenáveis.

## Consequências

- **Uma classe por regra, reaproveitável:** cada handler testa só a própria regra; incluir uma regra nova é um handler mais, sem mudar os existentes.
- **Ordem explícita e única:** a cadeia é montada num só lugar (`EvidenciaController._montar_cadeia`), então a ordem de verificação (dados da tarefa → foto → contrato) fica visível e fácil de ajustar.
- **Testado pelo controller:** os testes de `EvidenciaController.registrar` já cobrem a cadeia inteira (C2 a C6 da #71); não há teste isolado por handler porque cada um é trivial e sem ramificação própria.
