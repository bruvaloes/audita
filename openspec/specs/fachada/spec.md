# Fachada

## Purpose

Oferecer à camada de fronteira um ponto único de acesso aos controllers e a consulta da quantidade de entidades cadastradas.

## Requirements

### Requirement: Fachada única

O sistema SHALL oferecer uma fachada única, com uma só instância, que concentra o acesso da camada de fronteira aos controllers de autenticação, de usuários, de contratos e de relatórios.

#### Scenario: Instância única
- **WHEN** a fachada é obtida mais de uma vez
- **THEN** o sistema devolve sempre a mesma instância

#### Scenario: Fachada ainda não criada
- **WHEN** a instância é pedida antes de a fachada ser criada
- **THEN** o sistema sinaliza o erro, sem criar uma fachada vazia

#### Scenario: Delegação
- **WHEN** a fronteira pede uma operação de contrato ou de usuário pela fachada
- **THEN** a fachada executa a operação no controller correspondente e devolve o mesmo resultado

### Requirement: Quantidade de entidades cadastradas

A fachada SHALL informar a quantidade de entidades cadastradas: o total e a de cada tipo (usuários, contratos e evidências).

#### Scenario: Contagem
- **WHEN** existem 2 usuários, 1 contrato e nenhuma evidência e a consulta é feita
- **THEN** a fachada devolve 2 usuários, 1 contrato, 0 evidências e o total 3

#### Scenario: Sem nenhum registro
- **WHEN** não há nenhuma entidade cadastrada
- **THEN** a fachada devolve 0 no total e em cada tipo

#### Scenario: Consulta pelo menu principal
- **WHEN** o usuário escolhe "Ver quantidade de entidades cadastradas" no menu principal, sem login
- **THEN** o sistema exibe a quantidade de usuários, de contratos, de evidências e o total

### Requirement: Fachada baseada em Command

Toda operação de negócio exposta pela fachada SHALL ser encapsulada em um `Comando` e executada por um único `ExecutorComandos`. A fachada NÃO SHALL conter regra de negócio própria nem alias de métodos dos controllers: cada método monta o comando da operação e o entrega ao executor, e os controllers continuam conferindo as permissões, como receptores do comando.

#### Scenario: Toda operação passa pelo executor
- **WHEN** a fronteira pede qualquer operação da fachada (usuário, contrato, relatório ou contagem)
- **THEN** a fachada monta o comando correspondente e devolve o resultado da execução pelo `ExecutorComandos`

#### Scenario: Sem aliases
- **WHEN** a fachada é inspecionada
- **THEN** ela não expõe métodos que só repassam para outro método dela mesma

### Requirement: Comando de desfazer a última atualização de contrato

A fachada SHALL oferecer uma operação para desfazer a última atualização de contrato, executada como um comando pelo `ExecutorComandos`, delegando ao `ContratoController`.

#### Scenario: Desfazer pela fachada
- **WHEN** a fronteira pede à fachada para desfazer a última atualização de contrato
- **THEN** a fachada executa o comando correspondente e devolve o contrato restaurado
