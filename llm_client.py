import logging

import litellm
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)


def _extract_text(html: str) -> str:
    """Strip HTML tags and return clean plain text."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["style", "script", "link"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


class LLMClient:
    def __init__(self, api_key: str, model: str):
        self._api_key = api_key
        self._model = model

    def _complete(self, system: str, user: str) -> str | None:
        try:
            response = litellm.completion(
                model=self._model,
                api_key=self._api_key,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0,
                max_tokens=200,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            log.error("chamada LLM falhou: %s", e)
            return None

    def generate_course_alias(self, full_name: str, examples: list[dict]) -> str | None:
        """Generate a short alias from the full Canvas course name using few-shot examples."""
        shots = "\n".join(
            f'- "{ex["full_name"]}" → {ex["alias"]}' for ex in examples
        )
        system = (
            "Você gera aliases curtos para nomes de disciplinas universitárias. "
            "Regras: use apenas o nome da disciplina (ignore campus, turma, período, curso); "
            "use sigla com iniciais se o nome for longo, ou o nome simplificado se for curto; "
            "converta números romanos para arábicos (ex: II → 2); "
            "tudo em minúsculo, sem espaços, sem caracteres especiais. "
            "Se o nome da disciplina for muito longo, use apenas as iniciais do nome da disciplina (ex: Computação Paralela → cp)"
            "Responda APENAS com o alias, nada mais."
        )
        user = (
            f"Exemplos:\n{shots}\n\n"
            f'Agora gere um alias para: "{full_name}"'
        )
        result = self._complete(system, user)
        if result and " " not in result and len(result) <= 20:
            return result
        return None

    def summarize_description(self, html: str) -> str | None:
        """Extract plain text from HTML and return a concise summary of what needs to be done."""
        text = _extract_text(html)
        if not text:
            return None
        system = (
            "Você resume descrições de atividades acadêmicas em 1 a 2 frases curtas. "
            "Foque apenas no que o estudante precisa entregar ou fazer. "
            "Ignore instruções de formatação, prazos e informações administrativas. "
            "Responda no mesmo idioma da descrição. "
            "Responda APENAS com o resumo, sem prefixos como 'Resumo:' ou 'O aluno deve'."
        )
        user = f"Descrição:\n{text[:3000]}"
        return self._complete(system, user)
