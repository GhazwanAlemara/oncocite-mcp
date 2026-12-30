# oncocite-mcp

Open-source, zero-dependency Python CLI and stdio Model Context Protocol (MCP) server for **[OncoCite](https://oncocite.com)** — cited oncology clinical trial benchmarks extracted from posted ClinicalTrials.gov results.

- **License:** Apache-2.0
- **Runtime dependencies:** None (Python 3.10+ stdlib only)
- **Hosted SaaS & Pro/Team API:** https://oncocite.com ($99/mo Pro · $499/mo Team)

## Quick Start

```bash
pip install https://github.com/GhazwanAlemara/oncocite-mcp/releases/download/v1.0.0/oncocite_mcp-1.0.0-py3-none-any.whl

# Offline schema demo (zero network calls)
oncocite-mcp demo

# Deterministic offline query parser
oncocite-mcp parse "phase 3 NSCLC progression-free survival"

# Live cited benchmark query
oncocite-mcp ask "phase 3 breast cancer overall survival" --limit 5

# Fetch a single trial outcome table
oncocite-mcp trial NCT01234337

# Corpus coverage statistics
oncocite-mcp stats
```

## MCP Client Configuration (Claude Desktop / Cursor / Windsurf)

```json
{
  "mcpServers": {
    "oncocite": {
      "command": "oncocite-mcp",
      "args": ["mcp-stdio"],
      "env": {
        "ONCOCITE_API_TOKEN": ""
      }
    }
  }
}
```

Anonymous calls work against the public OncoCite free quota; set `ONCOCITE_API_TOKEN` for Pro (5,000 queries/mo) or Team (50,000 queries/mo) capacity.

## Exposed Tools
- `oncocite_ask` — benchmark questions with arm attribution and ClinicalTrials.gov citations
- `oncocite_trial` — normalized outcome table for one NCT trial identifier
- `oncocite_stats` — live corpus counts by endpoint
