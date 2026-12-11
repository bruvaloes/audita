# 07 · Arquitetura

## Arquitetura lógica

O Audita é uma aplicação em camadas. A dependência vai sempre de cima para baixo; a camada de persistência é acessada por interfaces.

```mermaid
flowchart TB
    subgraph Fronteira
        UF[UsuarioFronteira]
        AF[AutenticacaoFronteira]
        CF[ContratoFronteira]
        PF[PainelFronteira]
        RF[RelatorioFronteira]
    end
    subgraph Controle
        FA[FacadeSingletonController]
        EX[ExecutorComandos]
        CMD[Comandos<br/>Command · um por operação]
        UC[UsuarioController]
        AC[AutenticacaoController]
        CC[ContratoController]
        HI[HistoricoAtualizacaoContrato<br/>Memento]
        EC[EvidenciaController<br/>Subject do Observer]
        VE[ValidadorEvidencia<br/>Chain of Responsibility]
        OB[ObservadorEvidencia<br/>console · memória]
        RC[RelatorioController]
        RA[RelatorioAcessos<br/>Template Method · PDF]
        CA[ControleAcesso]
        VA[Validadores]
    end
    subgraph Entidade
        EN[Usuario · Contrato · Evidencia · Acesso<br/>ContratoMemento]
        ES[EstadoEvidencia<br/>State · Pendente/Aprovada/Recusada]
    end
    subgraph Persistencia
        RI[Interfaces dos repositórios]
        RM[Em memória]
        RS[SQLite]
    end
    LOG[Log de auditoria<br/>Adapter sobre logging]

    Fronteira --> FA
    FA --> EX
    EX --> CMD
    CMD --> UC & AC & CC & RC
    CC --> HI
    RC --> CA & RA
    RA --> RI
    UC & CC --> VA
    UC & CC --> CA
    UC & AC & CC --> RI
    UC & CC --> LOG
    UC & AC & CC --> EN
    EC --> VE & OB
    EC --> CA & RI & LOG & EN
    EN --> ES
    RI -.-> RM
    RI -.-> RS
```

`EvidenciaController` (RF 09 a RF 12) ainda não tem tela nem comando na fachada — é chamado só pelos testes, por isso não sai nenhuma seta de `Fronteira` nem de `CMD` até ele no diagrama.

| Camada | Responsabilidade | Pacote |
|--------|------------------|--------|
| Fronteira | Telas de console e painel por perfil | `fronteira/` |
| Controle | Regras de negócio, validação, controle de acesso, relatórios, a fachada e os comandos que ela executa | `controle/` |
| Entidade | Dados do domínio | `entidade/` |
| Negócio | Interfaces dos repositórios, de que os controllers dependem | `negocio/` |
| Infraestrutura | Repositórios em memória e SQLite e as fábricas de cada mecanismo | `infraestrutura/` |
| Exceção | Exceções de validação, de acesso e de persistência | `excecao/` |
| Log | Interface do log de auditoria e seu adaptador | `log/` |

**Raiz de composição:** `main.py` é o único lugar que escolhe as implementações (memória ou SQLite) e monta os controllers, a fachada e as telas.

## Arquitetura física

Nesta etapa o Audita é um **único processo Python** na máquina do usuário, com interface de console. Não há servidor, rede nem cliente separado.

```mermaid
flowchart LR
    U([Usuário]) --> T[Terminal]
    T --> P[Processo Python<br/>src/main.py]
    P --> D[(usuarios.db<br/>contratos.db<br/>evidencias.db<br/>SQLite)]
    P --> L[/auditoria.log/]
    P --> R[/relatorios/*.pdf/]
    P --> M[(Memória<br/>RAM)]
```

| Elemento | Descrição |
|----------|-----------|
| Terminal | Entrada e saída por menus numerados |
| Processo Python | Toda a aplicação, em Python 3.10 ou superior |
| `usuarios.db` | Arquivo SQLite com os usuários e os acessos (se o SQLite for escolhido) |
| `contratos.db` | Arquivo SQLite com os contratos e os vínculos (se o SQLite for escolhido) |
| `evidencias.db` | Arquivo SQLite com as evidências (se o SQLite for escolhido) |
| `auditoria.log` | Arquivo do log de auditoria (se o SQLite for escolhido) |
| `relatorios/` | Relatórios de acessos em PDF, gerados pelo Gestor (com qualquer mecanismo) |
| Memória | Mecanismo alternativo; os dados somem ao encerrar |

A plataforma mobile e web do produto completo, e os serviços externos (IA, armazenamento em nuvem, notificações), não fazem parte desta etapa.

## Como cada requisito não funcional é atendido

Numeração do documento de requisitos, por categoria.

### Usabilidade

| Requisito | Como é atendido | Situação |
|-----------|-----------------|----------|
| NF001 · Mensagens de validação com campo e regra | Cada regra tem sua exceção, com mensagem que cita o campo e a regra; a fronteira só exibe a mensagem | Atendido (RF 01 e RF 04) |
| NF002 · Registrar evidência em até 5 toques | `EvidenciaController.registrar` (RF 09) existe, mas sem tela de console para o Funcionário | Versão futura |

### Confiabilidade

| Requisito | Como é atendido | Situação |
|-----------|-----------------|----------|
| NF001 · Persistência dos dados | Repositórios atrás de interface, com os mecanismos em memória e SQLite escolhidos no início (ADR 0001); falhas de E/S viram `PersistenciaError`, tratadas na fronteira | Atendido |
| NF002 · Envio de evidência sem dados pela metade | `EvidenciaController.registrar` grava o registro num único `salvar`; valida antes, então não existe um estado parcial entre a validação e a gravação | Atendido |
| NF003 · Backup e recuperação | Fora do escopo desta etapa | Versão futura |

### Desempenho

| Requisito | Como é atendido | Situação |
|-----------|-----------------|----------|
| NF001 · Resposta em até 1 s no volume de referência | Operações sobre listas curtas (até 100 usuários e 50 contratos), com paginação de 20 itens e consultas por chave única indexada no SQLite | Atendido; verificado por `tests/test_desempenho.py` (100 usuários e 50 contratos, 100 execuções de cada operação, nos dois mecanismos) |
| NF002 · Tempo de envio da foto | Depende de uma tela de console para o Funcionário, que ainda não existe | Versão futura |
| NF003 · Usuários simultâneos | A aplicação é de console, com um usuário por vez | Versão futura |

### Segurança

| Requisito | Como é atendido | Situação |
|-----------|-----------------|----------|
| NF001 · Autenticação segura | Senha só como hash Argon2id (`HashSenhaArgon2`), com salt por senha; senha conferida mesmo quando o usuário não existe | Atendido |
| NF002 · Comunicação criptografada | Não há tráfego de rede nesta etapa | Versão futura |
| NF003 · Controle de acesso no servidor | `ControleAcesso` conferido nos controllers (inclusive no `RelatorioController` e no `EvidenciaController`), com a matriz perfil × operação (`PERMISSOES_PADRAO`), e não só no menu; sem login, tudo é negado | Atendido |
| NF004 · Log de auditoria imutável | `LogAuditoria` só tem `registrar` e `listar`; `RegistroLog` é imutável (`frozen`); escrita com `flush` imediato; data e hora em dd/mm/aaaa hh:mm:ss | Atendido |

### Adequação a padrões

| Requisito | Como é atendido | Situação |
|-----------|-----------------|----------|
| NF001 · LGPD | Cada requisito de proteção de dados cita o artigo de origem; veja NF002 a NF006 | Atendido |
| NF002 · Coleta mínima e máscara do CPF | O cadastro pede só nome, CPF, e-mail, login e senha; o CPF fica fora das listagens e sai mascarado (`XXX.456.789-XX`) | Atendido |
| NF003 · Informação ao titular | Termos de Uso e Política de Privacidade na opção 2 do menu, com resumo antes do aceite; o aceite é gravado com data e hora | Atendido |
| NF004 · Direitos do titular | Fora do escopo desta etapa | Versão futura |
| NF005 · Conservação dos registros de auditoria | Fora do escopo desta etapa | Versão futura |
| NF006 · Formato de datas e horários | Módulo `utils/datas` com dd/mm/aaaa e hh:mm no fuso de Brasília, usado também no relatório de acessos em PDF | Atendido (listagem de contratos e relatório de acessos) |
