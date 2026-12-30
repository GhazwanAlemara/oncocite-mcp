# AGENTS.md

Guidelines for coding agents contributing to `oncocite-mcp`:
- Python 3.10+ stdlib only (zero runtime dependencies).
- Never invent or mock clinical trial statistics outside the explicitly labeled `demo` payload.
- Run `PYTHONPATH=src python -m unittest discover -s tests` before submitting changes.
