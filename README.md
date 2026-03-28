# canvas-tasks

Sincroniza automaticamente assignments e quizzes pendentes do Canvas LMS para o Google Tasks, rodando como cron job local. Cada atividade vira uma task com título `[alias] - Nome da Atividade`, data de conclusão e link direto para o Canvas. Aliases de cursos e resumos de descrição são gerados por LLM.

![canvas-tasks](banner.svg)

## Pré-requisitos

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
- Token de acesso do Canvas
- Credenciais OAuth do Google Tasks
- Chave de API de um provedor LLM (OpenAI, Anthropic, etc.)

## Configuração

Inicialize o projeto seguindo o passo a passo abaixo

```bash
uv sync              # instalar dependências
cp .env.example .env # Copie o arquivo de exemplo
nano .env            # Preencha o arquivo .env com suas credenciais
```


`LLM_MODEL` segue o formato do [litellm](https://docs.litellm.ai/docs/providers) — para trocar de provedor basta alterar essa variável (ex: `anthropic/claude-3-5-haiku-20241022`).

### Google Tasks — credenciais OAuth

1. Acesse o [Google Cloud Console](https://console.cloud.google.com)
2. Crie um projeto e ative a **Google Tasks API**
3. Em **Credenciais → Criar → ID do cliente OAuth**, selecione **App para computador**
4. Faça o download do JSON e salve como `client_secret.json` na raiz do projeto
5. Na tela de consentimento OAuth, adicione seu e-mail como usuário de teste

Na primeira execução o browser abre para autorização. Após isso, o token fica salvo em `token.json` e não é necessário repetir.

### Nomes dos cursos

Edite `llm_examples.json` com exemplos dos seus cursos. A IA usa esses exemplos para aprender o padrão e gerar automaticamente o nome curto de novos cursos:

```json
[
  {
    "full_name": "Redes de Computadores II - Ciência da Computação - Campus Lourdes - 2026/1",
    "alias": "redes2"
  }
]
```

O nome gerado é salvo em `state.json` — a IA só é consultada uma vez por curso.

## Execução

```bash
uv run python main.py
```

Logs são gravados em `canvas_tasks.log` e exibidos no terminal simultaneamente.

## Cron job

Para rodar automaticamente 2x ao dia (7h e 19h):

```bash
crontab -e
```

Adicione a linha:

```
0 7,19 * * * cd /home/thom/projects/canvas-tasks && uv run python main.py
```

Para verificar se está ativo:

```bash
crontab -l
```
