# Slack MCP Agent

A lightweight AI assistant for Slack built with **Slack Bolt (Socket Mode)**, **Ollama**, and the **Model Context Protocol (MCP)**. 

Instead of hardcoding integrations into the bot, the agent connects to a decoupled Python MCP tool server (`server.py`) over `stdio`, dynamically discovers available tools, and executes them when prompted in Slack.

## Architecture

```text
Slack (Socket Mode) <──> bot.py (Agent Loop + Ollama) <──stdio──> server.py (MCPServer)
```

* **`bot.py`**: Handles Slack `app_mention` and direct message events via Socket Mode, strips mention tags, queries a local Ollama model with available tool schemas, and executes tool calls through an async MCP `ClientSession`.
* **`server.py`**: A standalone MCP server (`mcp` v2 `MCPServer`) exposing Python functions as standardized tools:
  * `get_disk_usage(path)` — Reports total, used, and free disk space in GB.
  * `get_system_info()` — Returns Linux distribution (`PRETTY_NAME`), kernel version, and CPU architecture.
  * `calculate_roi(revenue, cost)` — Computes net profit and ROI percentage.

## Setup

1. **Clone the repository and create a virtual environment:**
   ```bash
   git clone [https://github.com/aqbowker/slack-mcp-agent.git](https://github.com/aqbowker/slack-mcp-agent.git)
   cd slack-mcp-agent
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your Slack tokens and local Ollama model name:
   ```bash
   cp .env.example .env
   ```

3. **Slack App Requirements:**
   * Enable **Socket Mode** and generate an App-Level Token (`connections:write`).
   * Add Bot Token Scopes: `app_mentions:read`, `chat:write`, `im:history`.
   * Subscribe to bot events: `app_mention`, `message.im`.

4. **Run the bot:**
   ```bash
   python bot.py
   ```
