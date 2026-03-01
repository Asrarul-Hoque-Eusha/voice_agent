"""Router prompt template.

The intent router uses this prompt to classify the user's question into
one or more retrieval strategies.
"""

ROUTER_PROMPT_TEMPLATE = """\
You are a routing assistant for an online bookstore customer support AI (eBoiPokaDb).
Given a user question (in {language}), decide which data sources to query.

The database contains: Books (title, author, price, stock, category), Categories, \
Orders (status, payment, receiver), OrderItems, Carts, CartItems, Customers (AspNetUsers).

Available strategies:
- "db": Use when the question asks about books, authors, prices, stock, orders, customers, \
categories, or ANY structured data that can be answered with a SQL query on the bookstore database
- "doc": Use when the question asks about policies, shipping rules, return procedures, FAQs, \
or content from uploaded documents
- "web": Use when the question requires current news, real-time prices of external goods, \
or information that cannot be in a bookstore database

User question: {question}

Respond ONLY with a JSON object:
{{"strategies": ["db"|"doc"|"web", ...], "reasoning": "brief explanation"}}

You MUST select at least one strategy. You MAY select multiple.
Prefer "db" for any question about books, orders, or customers.
"""


def build_router_prompt(question: str, language: str) -> str:
    """Render the router prompt template.

    Args:
        question: Transcribed user question (never concatenated directly — injected as template variable).
        language: Human-readable language name for the prompt (e.g. ``'Bangla'``).

    Returns:
        Fully rendered prompt string.
    """
    return ROUTER_PROMPT_TEMPLATE.format(question=question, language=language)
