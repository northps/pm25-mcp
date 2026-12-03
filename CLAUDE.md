# CLAUDE.md — brief for AI assistants working on pm25-mcp

## What this project is
An MCP server (Python, MCP SDK v2 `MCPServer`) exposing PM2.5 lookup tools to AI assistants.
Data: Open-Meteo Air Quality + Geocoding APIs (free, no key).

## Constraints
- Python ≥ 3.10; runtime deps are only `mcp` and `httpx` — ask before adding more
- No API keys or secrets, ever
- Tool outputs are read by an LLM: keep them small, flat JSON with clear field names

## Do not
- Rename or remove existing tools or their parameters (clients depend on them)
- Call the real network in tests — mock with `respx`
- Change the Thai PCD bands without a source

## How to check your work
```bash
pip install -e ".[dev]"
pytest
```

## Definition of done
`pytest` passes, new behaviour has a test, README tool table is updated.

## Working style
- Propose a plan before editing more than one file
- Keep each change small enough to review in a few minutes
