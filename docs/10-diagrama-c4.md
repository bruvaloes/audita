# 10 · Diagrama C4 com os padrões de projeto

Visão final da arquitetura no modelo C4 (Contexto, Contêineres e Componentes), com cada padrão de projeto identificado por cor no diagrama de componentes. Complementa [07 · Arquitetura](07-arquitetura/README.md) (camadas e requisitos não funcionais) e [08 · Projeto](08-projeto.md) (diagramas de classe e a tabela completa de padrões).

## Nível 1 · Contexto

Quem usa o Audita e quem recebe efeito dele, sem entrar em como o sistema é construído por dentro.

```mermaid
C4Context
    title Audita — Diagrama de contexto

    Person(gestor, "Gestor", "Cadastra contratos, lista/valida evidências e gera relatórios")
    Person(fiscal, "Fiscal", "Acompanha a execução do contrato (só autentica nesta etapa)")
    Person(funcionario, "Funcionário", "Registra evidências e consulta os próprios envios")

    System(audita, "Audita", "Aplicação de console para fiscalização de contratos terceirizados")

    Person_Ext(preposto, "Preposto", "Recebe notificações da decisão sobre evidências; não opera o sistema")

    Rel(gestor, audita, "Usa")
    Rel(fiscal, audita, "Usa")
    Rel(funcionario, audita, "Usa")
    Rel(audita, preposto, "Notifica")
```

O Preposto é externo: o documento de visão já o descreve como quem "não opera o sistema, recebe notificações e relatórios" — o gatilho é a decisão do Gestor sobre uma evidência (RF 11, padrão Observer, ver abaixo).

## Nível 2 · Contêineres

Nesta etapa o Audita é um processo único, sem servidor nem rede — veja a justificativa completa em [07 · Arquitetura](07-arquitetura/README.md#arquitetura-física).

```mermaid
C4Container
    title Audita — Diagrama de contêineres

    Person(usuario, "Usuário", "Funcionário, Fiscal ou Gestor")

    System_Boundary(audita, "Audita") {
        Container(app, "Aplicação Python", "Python 3.10+, console", "Fronteira, regras de negócio e persistência")
        ContainerDb(sqlite, "Bancos SQLite", "usuarios.db, contratos.db, evidencias.db", "Persistência durável, opcional")
        ContainerDb(memoria, "Memória", "estruturas em RAM", "Persistência volátil, alternativa ao SQLite")
        Container(log, "Log de auditoria", "auditoria.log", "Registro imutável das operações")
        Container(relatorios, "Relatórios", "arquivos PDF/HTML", "Gerados em relatorios/")
    }

    Rel(usuario, app, "Usa", "Terminal")
    Rel(app, sqlite, "Lê/grava")
    Rel(app, memoria, "Lê/grava")
    Rel(app, log, "Grava")
    Rel(app, relatorios, "Gera")
```

O mecanismo de persistência (SQLite ou memória) é escolhido uma única vez, ao iniciar o processo — nunca os dois ao mesmo tempo (ver [ADR 0001](adr/0001-persistencia-substituivel.md)).

## Nível 3 · Componentes, com os padrões de projeto

Visão dentro do contêiner "Aplicação Python", organizada pelas camadas do projeto (Fronteira, Controle, Entidade, Negócio, Infraestrutura). Cada componente colorido implementa um padrão de projeto do GoF; os componentes em azul-claro não implementam um padrão específico.

```mermaid
flowchart TB
    subgraph Fronteira["Fronteira (Boundary)"]
        TELAS["Telas de console<br/>UsuarioFronteira · AutenticacaoFronteira<br/>ContratoFronteira · RelatorioFronteira · PainelFronteira"]
    end

    subgraph Controle["Controle (Container)"]
        FACADE["FacadeSingletonController<br/><b>Facade · Singleton</b>"]
        CMD["ExecutorComandos + Comandos<br/><b>Command</b>"]
        CTRL["Controllers<br/>Usuario · Autenticacao · Contrato · Evidencia · Relatorio"]
        MEMC["HistoricoAtualizacaoContrato<br/><b>Memento (caretaker)</b>"]
        TEMPLATE["RelatorioAcessos (Pdf/Html)<br/><b>Template Method</b>"]
        CHAIN["ValidadorEvidencia (cadeia)<br/><b>Chain of Responsibility</b>"]
        OBS["ObservadorEvidencia<br/><b>Observer</b>"]
        VALID["Validadores de cadastro<br/>uma regra por classe"]
    end

    subgraph Entidade["Entidade"]
        USU["Usuario · Acesso"]
        MEMO["Contrato + ContratoMemento<br/><b>Memento (originator)</b>"]
        STATE["Evidencia + EstadoEvidencia<br/><b>State</b>"]
    end

    subgraph Negocio["Negócio"]
        REPOIF["Interfaces de repositório<br/><b>Repository · ISP</b>"]
    end

    subgraph Infra["Infraestrutura"]
        FACTORY["RepositorioFactory<br/><b>Factory Method</b>"]
        REPOIMPL["Repositórios (memória/SQLite)"]
        ADAPTER["LogAuditoriaAdapter<br/><b>Adapter</b>"]
    end

    TELAS --> FACADE
    FACADE --> CMD
    CMD --> CTRL
    CTRL --> MEMC
    CTRL --> TEMPLATE
    CTRL --> CHAIN
    CTRL --> OBS
    CTRL --> VALID
    CTRL --> USU
    CTRL --> MEMO
    CTRL --> STATE
    CTRL --> REPOIF
    REPOIF -.-> REPOIMPL
    FACTORY -.-> REPOIMPL
    FACTORY -.-> ADAPTER

    classDef facade fill:#1f77b4,color:#fff,stroke:#14517d
    classDef command fill:#ff7f0e,color:#fff,stroke:#b35a00
    classDef memento fill:#9467bd,color:#fff,stroke:#6a4a8a
    classDef template fill:#2ca02c,color:#fff,stroke:#1e6e1e
    classDef chain fill:#17becf,color:#fff,stroke:#0f8a96
    classDef observer fill:#e377c2,color:#fff,stroke:#a84e8e
    classDef state fill:#bcbd22,color:#000,stroke:#8a8a18
    classDef repository fill:#8c564b,color:#fff,stroke:#5e3933
    classDef factory fill:#7f7f7f,color:#fff,stroke:#595959
    classDef adapter fill:#d62728,color:#fff,stroke:#9c1c1c
    classDef plain fill:#aec7e8,color:#000,stroke:#5a7fa6

    class FACADE facade
    class CMD command
    class MEMC,MEMO memento
    class TEMPLATE template
    class CHAIN chain
    class OBS observer
    class STATE state
    class REPOIF repository
    class FACTORY factory
    class ADAPTER adapter
    class TELAS,CTRL,VALID,USU,REPOIMPL plain
```

### Legenda: padrão, classes envolvidas e objetivo

| Cor | Padrão (GoF) | Classes envolvidas | Objetivo |
|-----|--------------|---------------------|----------|
| 🔵 Azul | Facade, Singleton | `FacadeSingletonController` | Ponto único de acesso da fronteira aos controllers, com uma só instância em toda a aplicação |
| 🟠 Laranja | Command | `Comando`, `ExecutorComandos`, um comando concreto por operação | Encapsular cada operação da fachada em um objeto com o receptor e os dados do pedido, passando todas pelo mesmo executor |
| 🟣 Roxo | Memento | `ContratoMemento` (memento), `Contrato` (originator), `HistoricoAtualizacaoContrato` (caretaker) | Desfazer a última atualização de contrato sem expor nem compartilhar o estado interno do `Contrato` |
| 🟢 Verde | Template Method | `RelatorioAcessos` (passo a passo), `RelatorioAcessosPdf`, `RelatorioAcessosHtml` | Fixar o esqueleto da geração do relatório uma vez e variar só a renderização por subclasse |
| 🩵 Ciano | Chain of Responsibility | `ValidadorEvidencia` e os handlers concretos em `controle/validacao/evidencia/` | Validar o envio de uma evidência em etapas sequenciais, parando na primeira regra que falhar |
| 🩷 Rosa | Observer | `ObservadorEvidencia` e os observadores concretos em `controle/notificacao/` | Avisar o preposto (e qualquer outro observador registrado) quando o gestor decide sobre uma evidência, sem o controller conhecer quem recebe o aviso |
| 🟡 Oliva | State | `EstadoEvidencia`, `EstadoPendente`, `EstadoAprovada`, `EstadoRecusada` (estados), `Evidencia` (context) | Cada situação da evidência decide se aceita aprovar ou recusar; a decisão do gestor fica definitiva sem `if` sobre a situação no controller |
| 🟤 Marrom | Repository (+ ISP/DIP) | `UsuarioRepositorio`, `ContratoRepositorio`, `EvidenciaRepositorio`, `AcessoRepositorio` (interfaces, cada uma dividida em consulta e persistência) | Separar a regra de negócio do mecanismo de persistência; qualquer implementação é substituível sem alterar os controllers |
| ⚪ Cinza | Factory Method | `RepositorioFactory`, `RepositorioFactoryMemoria`, `RepositorioFactorySQLite` | Encapsular a criação da implementação concreta; a escolha do mecanismo não vaza para os controllers |
| 🔴 Vermelho | Adapter | `LogAuditoriaAdapter` | Isolar a biblioteca `logging` atrás da interface `LogAuditoria` |

A lista completa de padrões e princípios — incluindo os que não aparecem coloridos aqui por não serem um padrão do GoF (DTO, raiz de composição, uma regra por classe) — está na tabela de [08 · Projeto, §3](08-projeto.md#3-padrões-e-princípios-usados), com a ADR correspondente quando há alternativa descartada.
