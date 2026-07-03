# Custom Design Search Engine

An intelligent custom search engine helper for designers, leveraging Claude/Gemini, Dribbble, and Google Antigravity. It translates natural language design requests into structured search queries, retrieves shots, ranks them by relevance, and displays them beautifully in the terminal.

![Rich CLI Output](rich_cli.png)

## Features

- **Query Understanding:** Translates conversational query statements into structured UI/UX tags and styles.
- **Smart Dribbble Retrieval:** Fetches design assets matching query parameters (with a high-fidelity local fallback for offline/development mode).
- **Intelligent Ranking:** Uses an LLM or tag popularity/engagement heuristics to rank and explain matches.
- **Rich CLI UI:** Interactive and single-run CLI display using the `rich` terminal UI library.
- **Antigravity SDK Wrapper:** Supports execution through Google Antigravity agents.
- **Search History:** Persists search runs and suggestions locally to `results.json`.

## Setup

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API Keys:**
   Copy the example environment file and fill in your keys:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and add:
   - `GEMINI_API_KEY`: Required for Antigravity LLM connections.
   - `ANTHROPIC_API_KEY`: Used by Claude for query understanding and ranking.
   - `DRIBBBLE_TOKEN`: Used to make requests to the Dribbble API.

## Usage

### Single Query Mode
Execute a single query directly:
```bash
python main.py "dark fintech mobile app"
```

### Interactive Mode
Run the tool in an interactive command loop:
```bash
python main.py
```
Type `exit` to quit.
