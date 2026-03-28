# canvas-tasks

Sincronização automática entre Canvas LMS e Google Tasks. Script Python que roda via cron job local (1-2x/dia), consome a API do Canvas com token do estudante, e cria/atualiza tarefas no Google Tasks. Usa LLM para gerar alias dos cursos e resumir descrições de atividades.

## Stack

- Python 3.12 (gerenciado com `uv`)
- `httpx` — requisições HTTP para a API do Canvas
- `google-api-python-client` + `google-auth-oauthlib` — integração com Google Tasks
- `python-dotenv` — leitura do `.env`
- `litellm` — wrapper LLM agnóstico (OpenAI, Anthropic, Google, etc.)
- `beautifulsoup4` — extração de texto a partir do HTML das descrições do Canvas

## Configuração

Credenciais em `.env` (nunca commitar):

```
CANVAS_BASE_URL=https://canvas.suainstituicao.edu.br
CANVAS_ACCESS_TOKEN=seu_token_aqui
GOOGLE_CLIENT_SECRET_FILE=client_secret.json
LLM_API_KEY=sua_chave_aqui
LLM_MODEL=openai/gpt-4o-mini
```

`LLM_MODEL` segue o formato do `litellm` (ex: `openai/gpt-4o-mini`, `anthropic/claude-3-5-haiku-20241022`, `gemini/gemini-2.0-flash`). Trocar de provedor é só alterar essa variável.

Exemplos de alias para guiar o LLM em `llm_examples.json` (não contém segredos, pode commitar):

```json
[
  {
    "full_name": "Redes de Computadores II - Ciência da Computação - Campus Lourdes - 2026/1",
    "alias": "redes2"
  },
  {
    "full_name": "Inteligência Artificial - Ciência da Computação - Campus Lourdes - 2026/1",
    "alias": "IA"
  }
]
```

## Arquitetura

```
main.py              — entrypoint, orquestra o fluxo
canvas_client.py     — consome API do Canvas (cursos, assignments, quizzes)
tasks_client.py      — lê e escreve no Google Tasks
sync.py              — lógica de mapeamento Canvas → Google Tasks
state.py             — leitura/escrita do state.json (deduplicação)
llm_client.py        — chamadas LLM via litellm (alias de curso, resumo de descrição)
```

## Fluxo principal

1. Buscar cursos ativos do usuário (`enrollment_state=active`)
2. Para cada curso sem alias conhecido, chamar LLM para gerar alias a partir do nome completo (usando exemplos de `llm_examples.json` como few-shot)
3. Cursos sem alias (falha no LLM ou sem curso correspondente) são ignorados
4. Para cada curso, buscar assignments e quizzes pendentes
5. Comparar com `state.json` para detectar novos ou modificados
6. Para cada item novo/modificado com descrição HTML, chamar LLM para gerar resumo em texto simples
7. Criar ou atualizar tasks no Google Tasks
8. Persistir estado atualizado em `state.json`

## LLM — uso e comportamento

### Alias de curso
- Input: nome completo do curso (ex: `"Redes de Computadores II - Ciência da Computação - Campus Lourdes - PLU - Manhã - G1/T1 - 2026/1"`)
- Few-shot: exemplos de `llm_examples.json` passados no prompt
- Output esperado: string curta sem espaços (ex: `"redes2"`)
- Gerado uma vez por curso e cacheado no `state.json` para não re-chamar a cada sync

### Resumo de descrição
- Input: HTML da descrição do assignment (extraído via `beautifulsoup4`)
- Output esperado: resumo em texto simples (2-4 linhas), focado no que o estudante precisa fazer
- Sem descrição ou descrição vazia → campo omitido nas notas da task

## Formato das tasks no Google Tasks

- **Título:** `[alias_do_curso] Nome da Atividade`
- **Notas:**
  ```
  Due: 2026-04-15 23:59
  Link: https://canvas.edu/courses/273913/assignments/123456
  Resumo: <texto gerado pelo LLM, se houver descrição>
  ```
- **Due date:** baseado em `due_at` do Canvas (sem `due_at` → task sem deadline)
- **Lista:** lista única chamada `"Canvas"`

## Deduplicação

`state.json` mapeia `canvas_item_id → google_task_id` e também cacheia `course_id → alias` gerado pelo LLM. Se o assignment já existe no estado, a task é atualizada (não duplicada). Se um assignment é deletado no Canvas, a task correspondente no Google Tasks não é alterada.

## Escopo do MVP

- Sincroniza apenas assignments e quizzes (itens que o usuário precisa fazer)
- Sem sincronização de conclusão (nem Canvas→Tasks, nem Tasks→Canvas)
- Alias de curso gerado por LLM com few-shot via `llm_examples.json`
- Descrição resumida por LLM a partir do HTML do Canvas
- Provedor de LLM configurável via `LLM_MODEL` no `.env` (agnóstico via `litellm`)
- Execução via cron job local

## Comandos úteis

```bash
# Instalar dependências
uv sync

# Rodar sincronização manualmente
uv run python main.py

# Exemplo de cron (2x ao dia: 7h e 19h)
# 0 7,19 * * * cd /path/to/canvas-tasks && uv run python main.py
```
