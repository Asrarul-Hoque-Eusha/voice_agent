"""Uvicorn entry point.

Run from the project virtual environment:
    agent_env\\Scripts\\activate        (Windows — activates the venv)
    python main.py
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
