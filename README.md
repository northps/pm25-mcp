# pm25-mcp

An [MCP](https://modelcontextprotocol.io) server that lets AI assistants answer air-quality questions with real data:

> *"Is it OK to go running in Chiang Mai this evening?"*
> *"Which is cleaner right now — Bangkok, Chiang Mai or Hat Yai?"*

The assistant calls these tools instead of guessing. Data comes from the free
[Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) — no API key needed.

[![CI](https://github.com/northps/pm25-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/northps/pm25-mcp/actions/workflows/ci.yml)

## Tools

| Tool | What it does |
|---|---|
| `current_pm25` | Current PM2.5, PM10 and US AQI for a place name or coordinates, with a level and advice |
| `forecast_pm25` | Hourly PM2.5 forecast (up to 120 h) with the best and worst hour |
| `compare_pm25` | Ranks up to 10 places from cleanest to dirtiest |

Levels follow Thailand's PCD PM2.5 bands (µg/m³): ≤15 very good · ≤25 good · ≤37.5 moderate · ≤75 unhealthy for some · >75 unhealthy.

## Quick start

Install into its own virtual environment (the MCP SDK pulls in a newer `starlette`,
which can break FastAPI/Gradio in a shared environment):

```bash
git clone https://github.com/northps/pm25-mcp
cd pm25-mcp
python -m venv .venv
# macOS/Linux
.venv/bin/pip install -e .
# Windows
.venv\Scripts\pip install -e .
```

Check it against the live API:

```bash
.venv/bin/python -c "import asyncio; from pm25_mcp.server import current_pm25; print(asyncio.run(current_pm25(place='Chiang Mai')))"
```

### Claude Desktop
Settings → Developer → Edit Config, then add the **full path** to the venv's executable:

```json
{
  "mcpServers": {
    "pm25": { "command": "/path/to/pm25-mcp/.venv/bin/pm25-mcp" }
  }
}
```

On Windows: `"C:\\path\\to\\pm25-mcp\\.venv\\Scripts\\pm25-mcp.exe"`. Quit Claude Desktop fully and reopen.

### Claude Code

```bash
claude mcp add pm25 -- /path/to/pm25-mcp/.venv/bin/pm25-mcp
```

> `us_aqi` covers several pollutants (incl. ozone), so it can be "moderate" while PM2.5 alone is "very good".

## Development

```bash
pip install -e ".[dev]"
pytest
```

Tests mock the HTTP API, so they run offline and in CI.

## How this was built with AI

Built with Claude as a pair programmer, following my [ai-dev-playbook](https://github.com/northps/ai-dev-playbook).

- **I decided:** the tool set (three small tools instead of one do-everything tool), Thai PCD bands instead of US AQI only, and no API keys so anyone can run it.
- **AI wrote:** the first draft of the server and tests.
- **Caught in review:** the first draft targeted the MCP SDK v1 API (`FastMCP`); the installed SDK was v2 (`MCPServer`). The tests failed on import, which is exactly what they're for.
- **Caught on first real install:** the AI's install steps used `pip install` into whatever environment was active. On a real machine that upgraded shared packages and broke other projects. Fixed: README now uses a dedicated venv.
- **Brief for AI contributors:** [`CLAUDE.md`](CLAUDE.md)

## Roadmap
- [ ] Feed live data into [pm25-digital-twin](https://github.com/northps)
- [ ] Optional Air4Thai (PCD) ground-station source
- [ ] `history_pm25` tool for past days

## License
MIT
