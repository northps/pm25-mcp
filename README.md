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

```bash
git clone https://github.com/northps/pm25-mcp
cd pm25-mcp
pip install -e .
```

Add it to **Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "pm25": { "command": "pm25-mcp" }
  }
}
```

Or to **Claude Code**:

```bash
claude mcp add pm25 -- pm25-mcp
```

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
- **Brief for AI contributors:** [`CLAUDE.md`](CLAUDE.md)

## Roadmap
- [ ] Feed live data into [pm25-digital-twin](https://github.com/northps)
- [ ] Optional Air4Thai (PCD) ground-station source
- [ ] `history_pm25` tool for past days

## License
MIT
