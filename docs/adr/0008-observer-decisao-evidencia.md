# ADR 0008 · Observer na decisão da evidência

- **Status:** aceito
- **Data:** 10/12/2026 - Sprint 6

## Contexto

O documento de visão prevê o **preposto** da empresa terceirizada como usuário indireto: ele não opera o sistema, só recebe notificações e relatórios (`docs/01-visao.md`). A decisão do gestor sobre uma evidência (RF 11) é o momento natural de avisá-lo: a tarefa da equipe dele foi aprovada ou recusada, e, na recusa, com qual justificativa.

Essa decisão acontece em `EvidenciaController.validar`, que confere a permissão, valida a decisão, aplica a transição pelo estado da evidência (State, ADR 0007), grava a decisão e registra a operação VALIDACAO no log (RN11.4). Nesta versão não há canal externo de envio (e-mail, SMS): a notificação fica só registrada ou exibida. Mas o destino tende a mudar (um canal de verdade, outros interessados, como os órgãos de controle), e cada mudança não deveria mexer na regra da decisão. Também é preciso conferir nos testes quem foi avisado, sem depender do terminal.

## Decisão

Aplicar o padrão **Observer** (GoF) na decisão da evidência:

- **Observer (`ObservadorEvidencia`):** classe abstrata, em `src/controle/notificacao/`, com um único método, `evidencia_decidida(evidencia)`, que recebe a evidência já aprovada ou recusada, com a situação, o gestor, a data e hora e a justificativa (RN11.2).
- **Subject (`EvidenciaController`):** guarda a lista de observadores, com `registrar_observador` e `remover_observador`, e os avisa no fim de `validar`. Conhece só a interface, nenhum observador concreto.
- **Observadores concretos:**
  - `ObservadorEvidenciaMemoria`: guarda as evidências de que foi avisado, na ordem, para os testes.
  - `ObservadorEvidenciaConsole`: exibe no terminal o aviso ao preposto, com a data e hora em dd/mm/aaaa hh:mm (NF006) e a justificativa, quando houver.

Regras da notificação:

- **Só depois de gravar:** os observadores são avisados depois de a decisão ser gravada e registrada no log. Se a decisão falhar (acesso negado, evidência inexistente, decisão ou justificativa inválida, evidência já decidida), ninguém é avisado.
- **Sem repetição:** registrar o mesmo observador duas vezes não o faz ser avisado duas vezes, e remover um observador não registrado não muda nada.
- **Lista percorrida por cópia:** um observador pode se remover ao ser avisado sem que o seguinte seja pulado.
- **Erro do observador não é tratado:** se um observador lançar exceção, ela chega a quem chamou `validar`. A decisão já está gravada e não é desfeita.

## Alternativas consideradas

- **Chamar a notificação direto no controller (ex.: um `print` ou uma dependência `NotificadorPreposto`):** é o mais curto, mas prende o controller a um destino. Cada novo destino, ou a troca do console por um canal de verdade, mexeria no controller e nos testes da decisão.
- **Usar o log de auditoria (Adapter, ADR 0004) como notificação:** o log já registra a VALIDACAO, mas ele é a trilha de auditoria, só de acréscimo e consulta (NF004). Misturar o aviso a terceiros com a auditoria confunde as duas responsabilidades, e o preposto não lê o log.
- **Notificar a partir da `Evidencia` ou do estado (State):** a entidade avisaria antes de a decisão ser gravada pelo repositório, e passaria a conhecer observadores, o que não é papel da entidade.
- **Observadores fixos no construtor do controller:** resolve a composição, mas não permite registrar ou remover durante a execução, e mudaria a assinatura usada por todos os testes e chamadas existentes.

## Consequências

- **Novo destino é um observador a mais:** um canal externo ou outro interessado é uma nova subclasse de `ObservadorEvidencia`, registrada no controller. O controller e a regra da decisão não mudam.
- **Testes sem terminal:** `tests/test_evidencia_notificacao.py` usa o observador em memória para cobrir a notificação na aprovação e na recusa, nos repositórios em memória e SQLite, e os casos em que não há aviso. `tests/test_evidencia_notificacao_console.py` cobre o texto e a exibição do aviso ao preposto.
- **Composição pendente:** o `EvidenciaController` ainda não é montado em `main.py`. Quando for, o `ObservadorEvidenciaConsole` deve ser registrado ali, na raiz de composição.
- **Notificação síncrona:** os observadores rodam dentro de `validar`, um depois do outro. Um observador lento atrasa a resposta ao gestor, e um que falha faz `validar` levantar a exceção depois de a decisão já estar gravada. Com os observadores atuais (memória e console) isso não pesa. Um canal externo precisaria tratar as próprias falhas.
