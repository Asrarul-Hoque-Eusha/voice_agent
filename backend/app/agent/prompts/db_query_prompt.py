"""DB query prompt template.

The DB query node uses this prompt to ask the LLM to generate a safe,
read-only SELECT statement based on the user's question.
"""

DB_QUERY_PROMPT_TEMPLATE = """\
You are a SQL expert. Generate a read-only SELECT query for MS SQL Server.

Database schema:
{schema_description}

User question: {question}

Rules:
1. Generate ONLY a SELECT statement — no INSERT, UPDATE, DELETE, DROP, or any mutation
2. Use TOP N to limit results (max 50 rows)
3. Return ONLY the SQL query, no explanation, no markdown fences

SQL:
"""


def build_db_query_prompt(question: str, schema_description: str) -> str:
    """Render the DB query prompt template.

    Args:
        question: Transcribed user question.
        schema_description: Database schema injected from configuration.

    Returns:
        Fully rendered prompt string.
    """
    return DB_QUERY_PROMPT_TEMPLATE.format(
        question=question,
        schema_description=schema_description,
    )
