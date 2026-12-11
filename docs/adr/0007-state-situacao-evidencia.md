# ADR 0007 · State na situação da evidência

- **Status:** aceito
- **Data:** 09/12/2026 - Sprint 6

## Contexto

A evidência fotográfica nasce PENDENTE (RN09.4) e o gestor a aprova ou recusa (RF 11). A decisão é definitiva: não pode ser editada nem desfeita, e uma nova versão exige novo envio do funcionário (RN11.3). Na recusa, a justificativa é obrigatória (RN11.1).

Na #73, essa regra ficou em uma conferência no `EvidenciaController` (`if not evidencia.esta_pendente: raise ...`), seguida do preenchimento da situação e dos dados da decisão campo a campo. Funciona com três situações, mas a regra de quais transições são válidas fica espalhada: quem quiser decidir uma evidência em outro ponto (uma tela, um comando da fachada, o Observer da #137) precisa repetir a mesma conferência, e uma situação nova exigiria procurar cada `if` sobre `SituacaoValidacao`. A #29 também pede padrões novos, ainda não usados no projeto.

## Decisão

Aplicar o padrão **State** (GoF) na situação da evidência, em `src/entidade/estado_evidencia/`:

- **State (`EstadoEvidencia`):** classe abstrata com `aprovar(evidencia, decisao)` e `recusar(evidencia, decisao)`, que por padrão levantam `EvidenciaJaDecididaError`, e com `aceita_decisao`, falso por padrão.
- **Estados concretos:** `EstadoPendente`, o único que aceita a decisão, passa a evidência para APROVADA ou RECUSADA, grava o gestor, a data e hora e a justificativa (RN11.2) e exige a justificativa na recusa. `EstadoAprovada` e `EstadoRecusada` só dizem a situação que representam e herdam a recusa.
- **Context (`Evidencia`):** `aprovar(decisao)` e `recusar(decisao)` repassam ao estado atual, e `esta_pendente` pergunta ao estado se ele aceita decisão. A decisão chega como `DecisaoGestor` (gestor, data e hora e justificativa).
- **Situação guardada como valor:** a `Evidencia` continua com o campo `situacao` (`SituacaoValidacao`), que é o que os repositórios em memória e SQLite gravam. O estado é encontrado a partir dela por `estado_da_situacao`, em `estados.py`. Como os estados não têm dados próprios, há uma instância de cada.

O `EvidenciaController` continua validando a decisão e o tamanho da justificativa (`ValidadorDecisaoEvidencia`), monta a `DecisaoGestor` e chama `aprovar` ou `recusar` conforme o pedido do gestor. Ele não confere mais a situação da evidência.

## Alternativas consideradas

- **Manter o `if` no controller (como na #73):** é o mais curto, mas deixa a regra de transição fora da evidência. Cada novo ponto que decide uma evidência teria de repeti-la, e a #29 pede um padrão novo.
- **Métodos na `Evidencia` com `if` sobre a situação:** tira a regra do controller, mas concentra um `if`/`elif` por operação na entidade. Cada situação nova mexe em todos eles.
- **Guardar o objeto de estado na `Evidencia`, em vez do valor:** é a forma clássica do padrão, mas obrigaria os repositórios a traduzir o objeto de estado na gravação e na leitura. Derivar o estado do valor dá o mesmo comportamento sem mudar a persistência.
- **Tabela de transições (dicionário de situação para situações permitidas):** resolve quais transições valem, mas não onde fica o comportamento de cada uma (gravar a decisão, exigir a justificativa). Ele voltaria para o controller.

## Consequências

- **A regra de transição fica nos estados:** qualquer chamada a `aprovar` ou `recusar`, venha de onde vier, respeita a RN11.3. O C4 da #73 é cumprido pelo próprio estado.
- **Situação nova é um estado a mais:** basta uma subclasse de `EstadoEvidencia` e uma linha em `estados.py`. Nem o controller nem a `Evidencia` mudam.
- **A justificativa é conferida em dois níveis:** o validador confere o tamanho (10 a 500 caracteres) e dá a mensagem de NF001, e o `EstadoPendente` garante que nenhuma recusa fique sem justificativa, mesmo fora do controller.
- **Ordem das conferências:** a decisão e a justificativa são validadas antes de o estado conferir se a evidência já foi decidida. Uma evidência já decidida com justificativa curta responde primeiro sobre a justificativa.
- **Testes por estado:** `tests/test_evidencia_estado.py` cobre C1 a C4 nos próprios estados, e `tests/test_evidencia_validacao.py` continua cobrindo o fluxo completo pelo controller.
