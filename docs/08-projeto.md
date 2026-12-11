# 08 · Projeto

## 1. Divisão de pacotes

```
src/
├── fronteira/     # Telas de console (usuários, login, painel por perfil, contratos, relatórios)
├── controle/      # Regras de negócio
│   ├── acesso/    # Controle de acesso por perfil
│   ├── comando/   # Command: interface, executor e um comando por operação da fachada
│   ├── relatorio/ # Relatório de acessos (Template Method e formato PDF)
│   ├── seguranca/ # Hash de senha
│   ├── utils/     # Datas no padrão brasileiro
│   └── validacao/ # Um validador por regra
├── entidade/      # Usuario, Perfil, Acesso, Contrato (com o ContratoMemento) e Evidencia
├── excecao/       # Exceções de validação, de acesso e de persistência
├── log/           # Log de auditoria (interface, adaptador e versão em memória)
├── negocio/       # Interfaces dos repositórios (camada de negócio)
├── infraestrutura/ # Repositórios em memória e SQLite e as fábricas (persistência)
└── main.py        # Raiz de composição
```

**Regra de dependência:** `fronteira` → `controle` → `entidade`; `controle` depende da **interface** do repositório, em `negocio`, nunca de uma implementação de `infraestrutura`. Só o `main.py` escolhe a fábrica concreta, e ela cria as implementações que são injetadas.

## 2. Diagrama de classes de projeto

O diagrama de projeto tem quatro páginas, editáveis no draw.io a partir de [`diagramas/classes-projeto.drawio`](diagramas/classes-projeto.drawio), e cada página é exportada para um PNG. Cada padrão de projeto aparece com o seu nome, no estereótipo da classe ou no título do grupo.

| Página | PNG | Padrões identificados |
|--------|-----|-----------------------|
| Usuários | `classes-projeto-usuarios.png` | Facade e Singleton, Repository, Factory Method |
| Contratos | `classes-projeto-contratos.png` | Facade e Singleton, Repository, Adapter, Template Method |
| Persistência | `classes-projeto-persistencia.png` | Repository, Factory Method, Adapter |
| Command e Memento | `classes-projeto-command-memento.png` | Facade e Singleton, Command, Memento |

### Usuários, autenticação e controle de acesso

![Diagrama de classes de projeto do gerenciamento de usuários](diagramas/classes-projeto-usuarios.png)

O diagrama mostra as camadas, os validadores com as exceções que cada um lança, a hierarquia de exceções de validação, o repositório de usuários nas camadas de negócio e de infraestrutura com as exceções de armazenamento, a fábrica usada pelo `main.py`, e a autenticação com o controle de acesso.

As duas partes que mais importam estão também abaixo, para leitura no GitHub.

### Exceções de validação e de persistência

```mermaid
classDiagram
    Exception <|-- ValidacaoError
    Exception <|-- PersistenciaError
    ValidacaoError <|-- CampoObrigatorioError
    ValidacaoError <|-- CpfInvalidoError
    ValidacaoError <|-- EmailInvalidoError
    ValidacaoError <|-- PerfilInvalidoError
    ValidacaoError <|-- UsuarioDuplicadoError
    ValidacaoError <|-- NomeMuitoLongoError
    ValidacaoError <|-- TermosNaoAceitosError
    ValidacaoError <|-- ContratoNumeroJaCadastradoError
    ValidacaoError <|-- ContratoNaoEncontradoError
    ValidacaoError <|-- ContratoComEvidenciasError
    ValidacaoError <|-- VigenciaInvalidaError
    ValidacaoError <|-- DataInvalidaError
    ValidacaoError <|-- ArquivoInvalidoError
    ValidacaoError <|-- PerfilNaoVinculavelError
    ValidacaoError <|-- UltimoFiscalError
    ValidacaoError <|-- ContratoJaEncerradoError
    ValidacaoError <|-- SituacaoInvalidaError
    ValidacaoError <|-- NadaParaDesfazerError
    Exception <|-- AcessoNegadoError
    Exception <|-- CredenciaisInvalidasError
    ValidacaoError <|-- LoginInvalidoError
    ValidacaoError <|-- SenhaInvalidaError
    LoginInvalidoError <|-- LoginVazioError
    LoginInvalidoError <|-- LoginMuitoLongoError
    LoginInvalidoError <|-- LoginComNumerosError
    SenhaInvalidaError <|-- SenhaForaDaPoliticaError
    SenhaForaDaPoliticaError <|-- SenhaMuitoCurtaError
    SenhaForaDaPoliticaError <|-- SenhaMuitoLongaError
    SenhaForaDaPoliticaError <|-- SenhaComPoucosTiposError
    SenhaInvalidaError <|-- SenhaIgualLoginError
    SenhaInvalidaError <|-- SenhasDiferentesError
    PersistenciaError <|-- ConexaoPersistenciaError
    PersistenciaError <|-- LeituraPersistenciaError
    PersistenciaError <|-- EscritaPersistenciaError
```

A fronteira captura `ValidacaoError` e `PersistenciaError` e mostra a mensagem sem encerrar o programa.

### Os dois mecanismos de persistência

```mermaid
classDiagram
    class ConsultaUsuarios {
        <<interface>>
        +listar_todos() list
        +buscar_por_cpf(cpf) Usuario
        +buscar_por_login(login) Usuario
        +buscar_por_email(email) Usuario
    }
    class PersistenciaUsuarios {
        <<interface>>
        +salvar(usuario) Usuario
    }
    class UsuarioRepositorio {
        <<interface>>
    }
    ConsultaUsuarios <|-- UsuarioRepositorio
    PersistenciaUsuarios <|-- UsuarioRepositorio
    class RepositorioFactory {
        <<Factory Method>>
        +criar_usuario_repositorio() UsuarioRepositorio
        +criar_todos() tuple
    }
    UsuarioRepositorio <|.. UsuarioRepositorioMemoria
    UsuarioRepositorio <|.. UsuarioRepositorioSQLite
    RepositorioFactory <|-- RepositorioFactoryMemoria
    RepositorioFactory <|-- RepositorioFactorySQLite
    RepositorioFactoryMemoria ..> UsuarioRepositorioMemoria : cria
    RepositorioFactorySQLite ..> UsuarioRepositorioSQLite : cria
    UsuarioController --> UsuarioRepositorio
    ValidadorCadastroUsuario --> ConsultaUsuarios
```

A escolha do mecanismo está registrada no [ADR 0001](adr/0001-persistencia-substituivel.md), e as fábricas no [ADR 0003](adr/0003-repository-factory.md).

### Contratos, evidências, log de auditoria, relatório e fachada

![Diagrama de classes de projeto: contratos, evidências, log de auditoria, relatório e fachada](diagramas/classes-projeto-contratos.png)

O diagrama mostra o vínculo entre `Contrato` e `Usuario` (RF 08), a `Evidencia` com a sua situação e a sua origem, o log de auditoria com os papéis do Adapter e o relatório de acessos com o Template Method.

A parte de contratos e da fachada, em Mermaid, para leitura direta no GitHub:

```mermaid
classDiagram
    class Usuario {
        <<Entity>>
    }
    class Evidencia {
        <<Entity>>
        numero_contrato
    }
    class Contrato {
        <<Entity>>
        id
        numero
        empresa_contratada
        vigencia_inicio
        vigencia_fim
        arquivo
        situacao
        usuarios_vinculados
    }
    class SituacaoContrato {
        <<Enumeration>>
        ATIVO
        ENCERRADO
    }
    class ConsultaContratos {
        <<interface>>
        +buscar_por_numero(numero) Contrato
        +listar() list
    }
    class PersistenciaContratos {
        <<interface>>
        +salvar(contrato) Contrato
        +atualizar(contrato)
        +remover(numero)
    }
    class ContratoRepositorio {
        <<interface>>
    }
    class ContratoController {
        <<Control>>
        +adicionar(solicitante, dados) Contrato
        +listar(solicitante, busca, situacao, pagina) ResultadoPaginado
        +buscar_por_numero(solicitante, numero) Contrato
        +atualizar(solicitante, numero_atual, dados, nova_situacao) Contrato
        +encerrar(solicitante, numero) Contrato
        +remover(solicitante, numero, confirmado) bool
        +vincular(solicitante, numero, id_usuario)
        +desvincular(solicitante, numero, id_usuario)
        +contar() int
    }
    class ValidadorCadastroContrato {
        <<Control>>
        +validar(dados)
    }
    class ControleAcesso {
        <<Control>>
        +permite(usuario, operacao) bool
        +verificar(usuario, operacao)
    }
    class LogAuditoria {
        <<interface>>
        +registrar(registro)
        +listar() list
    }
    class LogAuditoriaAdapter
    class LogAuditoriaMemoria
    class FacadeSingletonController {
        <<Facade, Singleton>>
        +obter_instancia()$
        +resetar_instancia()$
        +contar_entidades() int
        +contar_entidades_detalhado() dict
    }
    class UsuarioController
    class AutenticacaoController
    class ContratoFronteira
    class UsuarioFronteira
    class AutenticacaoFronteira
    class EvidenciaRepositorio {
        <<interface>>
    }
    class UsuarioRepositorio {
        <<interface>>
    }

    Contrato --> SituacaoContrato
    Contrato --> "0..*" Usuario : usuarios_vinculados
    Evidencia --> Contrato : numero_contrato
    ContratoFronteira --> FacadeSingletonController
    UsuarioFronteira --> FacadeSingletonController
    AutenticacaoFronteira --> FacadeSingletonController
    FacadeSingletonController --> EvidenciaRepositorio
    ContratoController --> EvidenciaRepositorio
    ContratoController --> UsuarioRepositorio
    ConsultaContratos <|-- ContratoRepositorio
    PersistenciaContratos <|-- ContratoRepositorio
    ContratoRepositorio <|.. ContratoRepositorioMemoria
    ContratoRepositorio <|.. ContratoRepositorioSQLite
    ContratoController --> ContratoRepositorio
    ContratoController --> ValidadorCadastroContrato
    ContratoController --> ControleAcesso
    ContratoController --> LogAuditoria
    LogAuditoria <|.. LogAuditoriaAdapter
    LogAuditoria <|.. LogAuditoriaMemoria
    FacadeSingletonController --> ContratoController
    FacadeSingletonController --> UsuarioController
    FacadeSingletonController --> AutenticacaoController
    class RelatorioController {
        <<Control>>
        +gerar_relatorio_acessos(solicitante) Path
    }
    class RelatorioAcessos {
        <<Template Method>>
        +gerar() Path
        #_formatar(estatisticas) bytes*
    }
    class RelatorioAcessosPdf
    RelatorioFronteira --> FacadeSingletonController
    FacadeSingletonController --> RelatorioController
    RelatorioController --> RelatorioAcessos
    RelatorioAcessos <|-- RelatorioAcessosPdf
```

A fachada concentra o acesso da fronteira aos controllers ([ADR 0002](adr/0002-fachada-unica.md)). A permissão é conferida nos controllers, e o log de auditoria só aceita acrescentar e consultar registros.

Este diagrama é anterior ao `EvidenciaController` e aos três padrões da Sprint 6 (Chain of Responsibility, State e Observer — [ADR 0006](adr/0006-chain-of-responsibility-evidencia.md), [ADR 0007](adr/0007-state-situacao-evidencia.md), [ADR 0008](adr/0008-observer-decisao-evidencia.md)); eles aparecem no [diagrama C4 de componentes](10-diagrama-c4.md), não aqui.

### Persistência em camadas

![Diagrama de classes de projeto: camadas de negócio e de infraestrutura](diagramas/classes-projeto-persistencia.png)

A camada de negócio (`negocio/`) guarda só as interfaces dos repositórios de usuário, acesso, contrato e evidência, separadas entre consulta e gravação (Repository e ISP). A camada de infraestrutura (`infraestrutura/`) tem os dois mecanismos de persistência, em memória e SQLite, e uma fábrica para cada um (Factory Method). Os controllers e o relatório dependem só das interfaces de `negocio`, e os dois mecanismos lançam as exceções de `PersistenciaError`. O log de auditoria é criado pela mesma fábrica: `LogAuditoriaMemoria` no mecanismo em memória e `LogAuditoriaAdapter` (Adapter da biblioteca `logging`) no SQLite.

### Command e Memento

![Diagrama de classes de projeto: Command na fachada e Memento no desfazer de contrato](diagramas/classes-projeto-command-memento.png)

**Command.** A fachada é o cliente: cada método monta o comando da operação, com o receptor e os dados do pedido, e o entrega ao `ExecutorComandos` (invoker). Os 16 comandos concretos implementam `Comando` e chamam o controller receptor, que continua conferindo a permissão. Os dados de pedidos maiores vão em dataclasses imutáveis (`Credenciais`, `FiltroContratos`, `AtualizacaoContrato`, `RemocaoContrato` e `VinculoContrato`), e a fachada recebe os receptores em `ReceptoresFachada`.

**Memento.** O `Contrato` é o originator: `criar_memento()` copia os valores em um `ContratoMemento` imutável, e `restaurar(memento)` os devolve. O `ContratoController` guarda o memento no `HistoricoAtualizacaoContrato` (caretaker, com um único espaço) antes de atualizar, encerrar, vincular ou desvincular, e `desfazer_ultima_atualizacao` o restaura. Sem nada guardado, a operação levanta `NadaParaDesfazerError`.

```mermaid
classDiagram
    class Comando {
        <<Interface, Command>>
        +executar() Resultado*
    }
    class ExecutorComandos {
        <<Invoker>>
        +executar(comando) Resultado
    }
    class FacadeSingletonController {
        <<Facade, Singleton, Client>>
        +desfazer_ultima_atualizacao_contrato(solicitante) Contrato
    }
    class DesfazerUltimaAtualizacaoContratoComando {
        <<Command>>
        +executar() Contrato
    }
    class ContratoController {
        <<Control>>
        +desfazer_ultima_atualizacao(solicitante) Contrato
    }
    class Contrato {
        <<Entity, Originator>>
        +criar_memento() ContratoMemento
        +restaurar(memento)
    }
    class ContratoMemento {
        <<Memento>>
    }
    class HistoricoAtualizacaoContrato {
        <<Caretaker>>
        +salvar(numero_atual, memento)
        +obter() tuple
        +limpar()
    }
    FacadeSingletonController *-- ExecutorComandos
    FacadeSingletonController ..> DesfazerUltimaAtualizacaoContratoComando : cria
    ExecutorComandos ..> Comando : executa
    Comando <|.. DesfazerUltimaAtualizacaoContratoComando
    DesfazerUltimaAtualizacaoContratoComando --> ContratoController : receptor
    ContratoController *-- HistoricoAtualizacaoContrato
    HistoricoAtualizacaoContrato --> "0..1" ContratoMemento
    Contrato ..> ContratoMemento : cria
```

A escolha do Command está registrada no [ADR 0005](adr/0005-fachada-baseada-em-command.md), e o comportamento do desfazer, na change [`desfazer-atualizacao`](../openspec/changes/archive/2026-11-25-desfazer-atualizacao/proposal.md).

## 3. Padrões e princípios usados

Tabela preenchida a cada sprint, conforme os padrões entram no código.

| Padrão / princípio | Onde | Para quê |
|--------------------|------|----------|
| Segregação de interfaces (ISP) | `ConsultaUsuarios` e `PersistenciaUsuarios` | Quem só consulta não depende de gravação |
| Inversão de dependência (DIP) | `UsuarioController` → `UsuarioRepositorio` | Trocar o mecanismo sem mexer na regra de negócio |
| Raiz de composição | `main.py` | Único lugar que escolhe as implementações |
| Uma regra por classe | `Validador` e seus filhos | Incluir ou mudar uma regra sem tocar nas outras |
| DTO | `DadosCadastroUsuario` e `DadosCadastroContrato` | Levar os dados da fronteira ao controle |
| Facade (GoF) | `FacadeSingletonController` | Ponto único de acesso da fronteira aos controllers ([ADR 0002](adr/0002-fachada-unica.md)); desde a Sprint 5, cada operação é montada como comando e executada pelo `ExecutorComandos` ([ADR 0005](adr/0005-fachada-baseada-em-command.md)) |
| Singleton (GoF) | `FacadeSingletonController` | Uma só instância da fachada em toda a aplicação |
| Adapter (GoF) | `src/log/log_auditoria_adapter.py` (`LogAuditoriaAdapter`) | Isolar a biblioteca `logging` atrás da interface `LogAuditoria` |
| Repository (GoF) | `src/negocio/usuario_repositorio.py`, `src/negocio/contrato_repositorio.py`, `src/negocio/evidencia_repositorio.py`, `src/negocio/acesso_repositorio.py` | Separar a regra de negócio do mecanismo de persistência; qualquer implementação (memória ou SQLite) é substituível sem alterar os controllers |
| Factory Method (GoF) | `src/infraestrutura/repositorio_factory.py` (`RepositorioFactory`, `RepositorioFactoryMemoria`, `RepositorioFactorySQLite`); instanciado em `src/main.py` | Encapsular a criação da implementação concreta; a escolha do mecanismo (memória ou SQLite) não vaza para os controllers |
| Template Method (GoF) | `src/controle/relatorio/relatorio_acessos.py` (`RelatorioAcessos`); subclasses `relatorio_acessos_pdf.py` e `relatorio_acessos_html.py` | Definir o esqueleto da geração do relatório uma vez (`gerar`) e variar apenas a renderização (`_formatar`) por subclasse — a #119 somou o segundo formato sem mudar a classe base |
| Command (GoF) | `src/controle/comando/` (`Comando`, `ExecutorComandos` e um comando concreto por operação); montado pela `FacadeSingletonController` | Encapsular cada operação da fachada em um objeto com o receptor e os dados do pedido, e passar todas pelo mesmo executor |
| Memento (GoF) | `src/entidade/contrato_memento.py` (`ContratoMemento`), `Contrato` (originator) e `src/controle/historico_atualizacao_contrato.py` (caretaker); usado pelo `ContratoController` | Desfazer a última atualização de contrato sem expor nem compartilhar o estado interno do `Contrato` |
| Chain of Responsibility (GoF) | `src/controle/validacao/evidencia/` (`ValidadorEvidencia` e os handlers concretos); usado pelo `EvidenciaController` | Validar o envio de uma evidência em etapas sequenciais, parando na primeira regra que falhar ([ADR 0006](adr/0006-chain-of-responsibility-evidencia.md)) |
| State (GoF) | `src/entidade/estado_evidencia/` (`EstadoEvidencia`, `EstadoPendente`, `EstadoAprovada` e `EstadoRecusada`); `Evidencia` (context), usada pelo `EvidenciaController` | Cada situação da evidência decide se aceita aprovar ou recusar, e a decisão do gestor fica definitiva sem `if` sobre a situação no controller ([ADR 0007](adr/0007-state-situacao-evidencia.md)) |
| Observer (GoF) | `src/controle/notificacao/` (`ObservadorEvidencia` e os observadores concretos); `EvidenciaController` (subject) | Avisa o preposto (e qualquer outro observador registrado) quando o gestor aprova ou recusa uma evidência (RF 11), sem o controller conhecer quem recebe o aviso ([ADR 0008](adr/0008-observer-decisao-evidencia.md)) |

A tabela cobre todos os padrões implementados até a Sprint 6.

### 3.1 Auditoria de padrões pendentes (Sprint 6, #28)

Antes da entrega final, cada padrão da tabela acima foi reconferido contra a própria ADR (quando existe) e contra a composição em `src/main.py`, para garantir que está de fato instanciado e acessível pela aplicação, não só presente no código:

| Padrão | Onde é instanciado em `main.py` | Situação |
|--------|----------------------------------|----------|
| Facade / Singleton | `FacadeSingletonController(ReceptoresFachada(...))` | OK — sem aliases nem propriedades expostas (#118, #120) |
| Adapter | `RepositorioFactorySQLite.criar_log_auditoria()` → `LogAuditoriaAdapter` | OK — usado de fato no modo SQLite, não é código morto |
| Factory Method | `RepositorioFactoryMemoria` / `RepositorioFactorySQLite`, escolhidas pelo menu inicial | OK |
| Repository + ISP/DIP | Instâncias devolvidas por `factory.criar_todos()` | OK |
| Template Method | `relatorio_acessos_pdf.py` e `relatorio_acessos_html.py`, escolhidos por `RelatorioController` | OK — corrigida a linha da tabela, que só citava o PDF |
| Command | `ExecutorComandos`, usado por todo método da fachada | OK |
| Memento | `HistoricoAtualizacaoContrato`, dentro do `ContratoController` | OK |
| Chain of Responsibility | `ValidadorEvidencia`, usado só por `EvidenciaController` | **Desconectado** — `EvidenciaController` não é instanciado em `main.py`; só os testes o chamam |
| State | `EstadoEvidencia`, usado só por `Evidencia`/`EvidenciaController` | **Desconectado** — mesma causa: sem `EvidenciaController` na composição, o estado nunca entra em jogo fora dos testes |
| Observer | `ObservadorEvidencia`, registrado só nos testes de `EvidenciaController` | **Desconectado** — sem `EvidenciaController` em `main.py`, não há quem registre um observador de verdade |

O ajuste do Template Method (linha que só citava o PDF) segue valendo. A reconferência pós-#29 achou um padrão incompleto: os três padrões novos da Sprint 6 (Chain of Responsibility, State, Observer) têm `EvidenciaController` com cobertura de testes completa, mas esse controller nunca é instanciado em `main.py` nem tem tela ou comando de fachada — o RF 09 a RF 12 existem na regra de negócio, mas não são alcançáveis pela aplicação em execução. Ficam como trabalho futuro (fora do escopo desta issue, que é só de documentação).
