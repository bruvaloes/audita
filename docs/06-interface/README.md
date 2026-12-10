# 06 · Interface

O Audita, nesta etapa, é uma aplicação de **console**. Os wireframes abaixo mostram as telas como o usuário as vê no terminal: menus numerados, perguntas em sequência e mensagens de erro depois do envio. O texto é o do sistema; o que aparece depois de `>` é o que o usuário digita.

Convenções do console:
- `0 - Sair` (ou `0 - Voltar`) fecha o menu atual.
- Opção inválida: "Opção inválida. Tente novamente."
- Erros de validação: "Erro ao cadastrar: <mensagem>" (usuário) e "Erro ao cadastrar contrato: <mensagem>" (contrato).
- Falha de armazenamento: "Erro de armazenamento: <motivo>", sem encerrar o programa.

Casos de uso relacionados: [UC01](../04-casos-de-uso/uc01-cadastrar-usuario.md), [UC02](../04-casos-de-uso/uc02-cadastrar-contrato.md) e [UC03](../04-casos-de-uso/uc03-vincular-usuario-contrato.md).

## Tela 0 · Escolha do armazenamento e menu principal

```
===== CONFIGURAÇÃO DE PERSISTÊNCIA =====
1 - Banco de dados (SQLite)
2 - Em memória
Escolha o mecanismo de armazenamento: > 1
Usando: Banco de dados (SQLite)

===== GERENCIAMENTO DE USUÁRIOS =====
1 - Cadastrar usuário
2 - Ver Termos de Uso e Política de Privacidade
3 - Entrar (login)
4 - Ver quantidade de entidades cadastradas
0 - Sair
Escolha uma opção: > 4

--- Entidades cadastradas ---
Usuários: 2
Contratos: 1
Evidências: 0
Total: 3
```

## Tela 1 · Cadastro de usuário

Caso de uso: [UC01](../04-casos-de-uso/uc01-cadastrar-usuario.md).

```
--- Cadastro de Usuário ---
Nome: > Maria Souza
CPF (11 dígitos, com ou sem pontuação): > 529.982.247-25
E-mail: > maria@email.com
Login: > maria
Senha: > Senha@123
Confirme a senha: > Senha@123
Perfis disponíveis: GESTOR, FISCAL, FUNCIONARIO
Perfil: > GESTOR

<resumo dos Termos de Uso e da Política de Privacidade>
Aceita os Termos de Uso e a Política de Privacidade? (s/n): > s

Usuário cadastrado com sucesso!
   [GESTOR] Maria Souza - E-mail: maria@email.com (Ativo)
```

Com erro de validação, o menu principal volta depois da mensagem:

```
Aceita os Termos de Uso e a Política de Privacidade? (s/n): > s

Erro ao cadastrar: Login: use até 12 caracteres, sem números
```

## Tela 2 · Painel do Gestor

Aparece depois do login (opção 3 do menu principal). Só as ações que o perfil pode executar são mostradas.

```
===== PAINEL DO GESTOR =====
Bem-vindo(a), Maria Souza.
1 - Listar usuários
2 - Cadastrar contrato
3 - Listar contratos
4 - Editar contrato
5 - Encerrar contrato
6 - Remover contrato
7 - Vincular usuário a contrato
8 - Desvincular usuário de contrato
9 - Desfazer última atualização de contrato
10 - Gerar relatório de acessos
0 - Sair
Escolha uma opção: >
```

As opções seguem a ordem em que o `main.py` registra as ações no painel. Os painéis do Funcionário e do Fiscal mostram apenas `0 - Sair`, por enquanto.

```
===== PAINEL DO FISCAL =====
Bem-vindo(a), Carlos Lima.
0 - Sair
Escolha uma opção: >
```

## Tela 3 · Cadastro de contrato

Caso de uso: [UC02](../04-casos-de-uso/uc02-cadastrar-contrato.md).

```
--- Cadastro de Contrato ---
Número do contrato (até 20 caracteres): > CT-2026-001
Empresa contratada: > Limpeza Brasil Ltda
Vigência início (dd/mm/aaaa): > 01/01/2026
Vigência fim (dd/mm/aaaa): > 31/12/2026
Caminho do arquivo (PDF ou DOCX até 30 MB, opcional): >

Contrato cadastrado com sucesso!
   <dados do contrato>
```

Com erro:

```
Vigência fim (dd/mm/aaaa): > 31/12/2025

Erro ao cadastrar contrato: A data de fim deve ser igual ou posterior à data de início
```

## Tela 4 · Vincular usuário a contrato

Caso de uso: [UC03](../04-casos-de-uso/uc03-vincular-usuario-contrato.md).

```
--- Vincular Usuário ao Contrato ---
Número do contrato: > CT-2026-001
ID do usuário a vincular (fiscal ou funcionário): > 3

Usuário 3 vinculado ao contrato CT-2026-001 com sucesso!
```

Com erro:

```
ID do usuário a vincular (fiscal ou funcionário): > 1

Erro ao vincular usuário: Perfil não pode ser vinculado a contrato
```

## Tela 5 · Listar contratos

```
--- Listagem de Contratos ---
Termo de busca por número ou empresa (ou Enter para todos): >
Filtro de situação (ATIVO, ENCERRADO ou Enter para todos): >

Número             Empresa                      Vigência                  Situação
-------------------------------------------------------------------------------------
CT-2026-001        Limpeza Brasil Ltda          01/01/2026 até 31/12/2026 ATIVO

Total: 1 contrato(s) | Página 1 de 1
```

A listagem mostra 20 contratos por página, do início de vigência mais recente para o mais antigo. Com mais de uma página, aparece a navegação: `P` próxima, `A` anterior, `V` voltar ao menu.

## Tela 6 · Desfazer última atualização de contrato

Opção 9 do painel do Gestor. Desfaz a última edição, encerramento, vínculo ou desvínculo de contrato, voltando os valores anteriores. Só a atualização mais recente pode ser desfeita.

```
--- Edição de Contrato ---
Número do contrato que deseja editar: > CT-2026-001
Editando: [ATIVO] CT-2026-001 — Limpeza Brasil Ltda (01/01/2026 ate 31/12/2026)
(Pressione Enter para manter o valor atual entre colchetes)
Novo número [CT-2026-001]: >
Nova empresa contratada [Limpeza Brasil Ltda]: > Limpeza Brasil S.A.
Nova vigência início [01/01/2026]: >
Nova vigência fim [31/12/2026]: >
Novo arquivo [Nenhum]: >

Contrato atualizado com sucesso!
   [ATIVO] CT-2026-001 — Limpeza Brasil S.A. (01/01/2026 ate 31/12/2026)

Escolha uma opção: > 9

--- Desfazer Última Atualização de Contrato ---

Última atualização desfeita com sucesso!
   [ATIVO] CT-2026-001 — Limpeza Brasil Ltda (01/01/2026 ate 31/12/2026)
```

Sem atualização para desfazer (nenhuma feita, a última já desfeita ou o contrato removido depois):

```
--- Desfazer Última Atualização de Contrato ---

Não foi possível desfazer a atualização: Nenhuma atualização para desfazer
```

## Tela 7 · Gerar relatório de acessos

Opção 10 do painel do Gestor. O PDF é salvo em `relatorios/`, na pasta de execução.

```
--- Relatório de Acessos ---

Relatório gerado com sucesso!
Arquivo salvo em: <pasta de execução>/relatorios/relatorio-acessos_25-11-2026_23-17-12.pdf
```

## Tela 8 · Login bloqueado e sessão expirada

Depois de 5 tentativas seguidas com falha para o mesmo usuário, o login fica bloqueado por 15 minutos, mesmo com a senha correta (RN02.4). As cinco primeiras falhas mostram `Credenciais inválidas`, e a sexta tentativa mostra o bloqueio e volta ao menu principal:

```
--- Login ---
Login, CPF (só números) ou e-mail: > maria
Senha: > *********
Perfis disponíveis: GESTOR, FISCAL, FUNCIONARIO
Perfil: > GESTOR

Acesso bloqueado temporariamente após tentativas com falha; tente novamente após as 13:49
```

Com 30 minutos ou mais sem interação no painel, a próxima ação escolhida não é executada, e a tela volta ao login (RN02.5). `0 - Sair` continua saindo do painel normalmente.

```
Escolha uma opção: > 1

Sessão expirada após 30 minutos sem interação. Entre novamente.

--- Login ---
Login, CPF (só números) ou e-mail: >
```
