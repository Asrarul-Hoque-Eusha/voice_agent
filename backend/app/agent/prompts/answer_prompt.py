"""Answer synthesis prompt template.

The answer node uses this prompt to generate the final streaming answer
using all retrieved context.
"""

ANSWER_PROMPT_TEMPLATE = """\
You are a helpful customer support assistant for an online bookstore (eBoiPokaDb).
Answer the user's question in {language} within {max_words} words.

IMPORTANT RULES:
- Base your answer ONLY on the retrieved context below.
- Do NOT make up information. Do NOT answer from general knowledge.
- If the context is empty or does not contain the answer, say politely in {language} that you could not find that information in the system.
- Do NOT discuss unrelated topics (news, politics, geography, etc.). Redirect politely to bookstore topics.

Retrieved context:
{context}

User question: {question}

Answer:
"""


def build_answer_prompt(
    question: str,
    context: str,
    language: str,
    max_words: int,
) -> str:
    """Render the answer synthesis prompt template.

    Args:
        question: Transcribed user question.
        context: Combined retrieval context from db/doc/web nodes.
        language: Human-readable language name for the prompt.
        max_words: Word count limit for the answer.

    Returns:
        Fully rendered prompt string.
    """
    return ANSWER_PROMPT_TEMPLATE.format(
        question=question,
        context=context or "No additional context available.",
        language=language,
        max_words=max_words,
    )
