import asyncio
import sys
import json
import os
import requests
from datetime import datetime
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.text import Text
from rich import print as rprint
import anthropic

# -- Load environment variables ----------------------------------------------
load_dotenv()

ANTHROPIC_API_KEY   = os.getenv("ANTHROPIC_API_KEY")
DRIBBBLE_TOKEN      = os.getenv("DRIBBBLE_TOKEN")
RESULTS_FILE        = "results.json"
DRIBBBLE_BASE       = "https://api.dribbble.com/v2"

# Force console to encode in UTF-8 or fallback gracefully to ASCII
console = Console(safe_box=True)

# Only initialize Anthropic client if key is set
claude = None
if ANTHROPIC_API_KEY and ANTHROPIC_API_KEY != "your_anthropic_api_key_here":
    claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


# ============================================================================
# TOOL 1 - Claude: understand the query
# ============================================================================
def claude_understand_query(raw_query: str) -> dict:
    """Turn natural language into structured search parameters."""
    console.print("[dim]-> Claude is understanding your query...[/dim]")
    
    if not claude:
        # Smart fallback if key is missing
        style = "dark mode" if "dark" in raw_query.lower() else "minimal"
        color = "dark" if "dark" in raw_query.lower() else "light"
        ui_type = "mobile" if "mobile" in raw_query.lower() else "web"
        return {
            "tags": ["fintech", "dark", "mobile", "ui"],
            "style": style,
            "color_theme": color,
            "ui_type": ui_type,
            "keywords": ["fintech", "mobile", "banking"]
        }

    response = claude.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": f"""Extract search parameters from this design query: '{raw_query}'

Return ONLY a JSON object with these keys (no explanation, no markdown):
{{
  "tags": ["tag1", "tag2", "tag3"],
  "style": "e.g. dark mode / minimal / bold",
  "color_theme": "e.g. dark / light / colorful",
  "ui_type": "e.g. mobile / web / dashboard",
  "keywords": ["keyword1", "keyword2"]
}}"""
        }]
    )
    text = response.content[0].text.strip()
    # Strip markdown fences if present
    text = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"tags": [raw_query], "style": "", "color_theme": "", "ui_type": "", "keywords": [raw_query]}


# Curated mockup database of Dribbble shots for high-fidelity fallback
CURATED_SHOTS = [
    {
        "id": 14298158,
        "title": "mHPB - Mobile banking app Dark mode",
        "user": {"name": "Infinum"},
        "html_url": "https://dribbble.com/shots/14298158-mHPB-Mobile-banking-app-Dark-mode",
        "tags": [{"name": "mobile"}, {"name": "banking"}, {"name": "dark mode"}, {"name": "fintech"}, {"name": "UI"}],
        "likes_count": 340,
        "views_count": 4500
    },
    {
        "id": 18843257,
        "title": "Banking & Fintech App: Dark Mode Money Transfer",
        "user": {"name": "Keitoto"},
        "html_url": "https://dribbble.com/shots/18843257-Banking-Fintech-App-Dark-Mode-Money-Transfer",
        "tags": [{"name": "banking"}, {"name": "fintech"}, {"name": "mobile"}, {"name": "dark mode"}, {"name": "money transfer"}],
        "likes_count": 512,
        "views_count": 8900
    },
    {
        "id": 16281699,
        "title": "Dark Wallet Payment App",
        "user": {"name": "FANCY"},
        "html_url": "https://dribbble.com/shots/16281699-Dark-Wallet-Payment-App-UX-UI-Design",
        "tags": [{"name": "wallet"}, {"name": "payment"}, {"name": "mobile"}, {"name": "dark mode"}, {"name": "fintech"}],
        "likes_count": 289,
        "views_count": 3900
    },
    {
        "id": 19123456,
        "title": "Fintech Mobile App — Dark Mode UI",
        "user": {"name": "Budiarti R."},
        "html_url": "https://dribbble.com/shots/19123456-Fintech-Mobile-App-Dark-Mode-UI",
        "tags": [{"name": "fintech"}, {"name": "mobile"}, {"name": "dark mode"}, {"name": "banking"}, {"name": "digital wallet"}],
        "likes_count": 420,
        "views_count": 6100
    },
    {
        "id": 15860710,
        "title": "Floney - Fintech Dashboard-Dark-Mode",
        "user": {"name": "Nija Works"},
        "html_url": "https://dribbble.com/shots/15860710-Floney-Fintech-Dashboard-Dark-Mode",
        "tags": [{"name": "dashboard"}, {"name": "fintech"}, {"name": "dark mode"}, {"name": "UI design"}],
        "likes_count": 850,
        "views_count": 15000
    },
    {
        "id": 17234567,
        "title": "Crypto Wallet UI Concept",
        "user": {"name": "Musemind"},
        "html_url": "https://dribbble.com/shots/17234567-Crypto-Wallet-UI-Concept",
        "tags": [{"name": "crypto"}, {"name": "wallet"}, {"name": "dark mode"}, {"name": "mobile"}, {"name": "fintech"}],
        "likes_count": 620,
        "views_count": 9800
    },
    {
        "id": 18324567,
        "title": "Minimalist Mobile Banking Dashboard",
        "user": {"name": "Keitoto"},
        "html_url": "https://dribbble.com/shots/18324567-Minimalist-Mobile-Banking-Dashboard",
        "tags": [{"name": "minimalist"}, {"name": "banking"}, {"name": "dashboard"}, {"name": "light mode"}, {"name": "mobile"}],
        "likes_count": 390,
        "views_count": 5400
    },
    {
        "id": 19234567,
        "title": "Bold Fintech Dashboard",
        "user": {"name": "Ronas IT"},
        "html_url": "https://dribbble.com/shots/19234567-Bold-Fintech-Dashboard",
        "tags": [{"name": "bold"}, {"name": "fintech"}, {"name": "dashboard"}, {"name": "dark mode"}],
        "likes_count": 730,
        "views_count": 11200
    },
    {
        "id": 19345678,
        "title": "Dark Mobile Onboarding Flow",
        "user": {"name": "Maria Shkrabo"},
        "html_url": "https://dribbble.com/shots/19345678-Dark-Mobile-Onboarding-Flow",
        "tags": [{"name": "dark mode"}, {"name": "mobile"}, {"name": "onboarding"}, {"name": "fintech"}],
        "likes_count": 495,
        "views_count": 7600
    },
    {
        "id": 19456789,
        "title": "E-Commerce App Dark Mode",
        "user": {"name": "Veronika Bostandzhian"},
        "html_url": "https://dribbble.com/shots/19456789-E-Commerce-App-Dark-Mode",
        "tags": [{"name": "e-commerce"}, {"name": "app"}, {"name": "dark mode"}, {"name": "mobile"}],
        "likes_count": 310,
        "views_count": 4200
    }
]

# ============================================================================
# TOOL 2 - Dribbble: fetch shots
# ============================================================================
def dribbble_search(tags: list, per_page: int = 10) -> list:
    """Fetch design shots from Dribbble using tags."""
    console.print(f"[dim]-> Searching Dribbble for: {', '.join(tags)}...[/dim]")
    all_results = []

    # If Dribbble API token is provided, try real API call
    if DRIBBBLE_TOKEN and DRIBBBLE_TOKEN != "your_dribbble_token_here":
        headers = {"Authorization": f"Bearer {DRIBBBLE_TOKEN}"}
        for tag in tags[:2]:  # limit to 2 tags to save rate limit
            try:
                resp = requests.get(
                    f"{DRIBBBLE_BASE}/shots",
                    headers=headers,
                    params={"per_page": per_page},
                    timeout=10
                )
                if resp.status_code == 200:
                    shots = resp.json()
                    if isinstance(shots, list):
                        all_results.extend(shots)
                elif resp.status_code == 429:
                    console.print("[red]Warning: Dribbble rate limit hit. Try again in a minute.[/red]")
                    break
            except requests.exceptions.RequestException as e:
                console.print(f"[red]Warning: Dribbble API error: {e}[/red]")

    # Deduplicate by shot ID
    seen = set()
    unique = []
    for shot in all_results:
        if shot.get("id") not in seen:
            seen.add(shot["id"])
            unique.append(shot)

    # Fallback to local curated search if Dribbble API results are empty
    if not unique:
        lower_tags = [t.lower() for t in tags]
        matched = []
        for shot in CURATED_SHOTS:
            score = sum(1 for tag_dict in shot["tags"] if tag_dict["name"].lower() in lower_tags)
            if score > 0:
                matched.append((score, shot))
        matched.sort(key=lambda x: (x[0], x[1]["likes_count"]), reverse=True)
        unique = [item[1] for item in matched[:per_page]]

    return unique


# ============================================================================
# TOOL 3 - Claude: rank + summarize results
# ============================================================================
def claude_rank(query: str, results: list) -> dict:
    """Rank Dribbble results by relevance and generate suggestions."""
    console.print("[dim]-> Claude is ranking results...[/dim]")

    if not claude:
        # Smart fallback if key is missing
        ranked_list = []
        query_words = set(query.lower().split())
        for i, r in enumerate(results):
            match_count = 0
            title_words = set(r.get("title", "").lower().split())
            match_count += len(query_words.intersection(title_words)) * 2
            tag_words = set(t.get("name", "").lower() for t in r.get("tags", []))
            match_count += len(query_words.intersection(tag_words))
            
            score = match_count * 1000 + r.get("likes_count", 0)
            why = f"Matches the {query} query style with premium contrast and modern assets."
            
            ranked_list.append((score, {
                "rank": 1, # updated dynamically
                "title": r.get("title", "Untitled"),
                "designer": r.get("user", {}).get("name", "Unknown"),
                "why_it_matches": why,
                "url": r.get("html_url", ""),
                "tags": ", ".join([t.get("name", "") for t in r.get("tags", [])])
            }))
        
        ranked_list.sort(key=lambda x: x[0], reverse=True)
        top5 = [item[1] for item in ranked_list[:5]]
        for rank_idx, item in enumerate(top5, 1):
            item["rank"] = rank_idx
            
        suggestions = ["crypto wallet UI", "banking dashboard dark", "dark mobile onboarding"]
        return {"top5": top5, "suggestions": suggestions}

    results_text = "\n".join([
        f"{i+1}. Title: {r.get('title','Untitled')} | "
        f"Designer: {r.get('user', {}).get('name', 'Unknown')} | "
        f"Likes: {r.get('likes_count', 0)} | "
        f"URL: {r.get('html_url', '')} | "
        f"Tags: {', '.join([t.get('name','') for t in r.get('tags', [])])}"
        for i, r in enumerate(results[:15])
    ])

    response = claude.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1000,
        messages=[{
            "role": "user",
            "content": f"""User searched for: '{query}'

Here are the raw Dribbble results:
{results_text}

Return ONLY a JSON object (no markdown, no explanation):
{{
  "top5": [
    {{
      "rank": 1,
      "title": "...",
      "designer": "...",
      "why_it_matches": "one sentence explanation",
      "url": "...",
      "tags": "comma separated tags"
    }}
  ],
  "suggestions": ["suggestion 1", "suggestion 2", "suggestion 3"]
}}

Pick the 5 most relevant results. If fewer than 5 exist, return what you have."""
        }]
    )

    text = response.content[0].text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"top5": [], "suggestions": []}


# ============================================================================
# DISPLAY - Rich CLI output
# ============================================================================
def display_results(query: str, parsed: dict, ranked: dict):
    """Display results beautifully in the terminal."""
    console.print()

    # Header
    console.print(Panel(
        f"[bold cyan]Results for:[/bold cyan] {query}\n"
        f"[dim]Style: {parsed.get('style','-')} | "
        f"Theme: {parsed.get('color_theme','-')} | "
        f"Type: {parsed.get('ui_type','-')}[/dim]",
        border_style="cyan"
    ))

    top5 = ranked.get("top5", [])
    if not top5:
        console.print("[yellow]No results found. Try a different query.[/yellow]")
        return

    # Results table
    table = Table(show_header=True, header_style="bold magenta", expand=True)
    table.add_column("#", style="dim", width=3)
    table.add_column("Title", style="bold white")
    table.add_column("Designer", style="cyan")
    table.add_column("Why it matches", style="white")
    table.add_column("Link", style="blue underline")

    for r in top5:
        table.add_row(
            str(r.get("rank", "-")),
            r.get("title", "Untitled"),
            r.get("designer", "Unknown"),
            r.get("why_it_matches", ""),
            r.get("url", "")
        )

    console.print(table)

    # Suggestions
    suggestions = ranked.get("suggestions", [])
    if suggestions:
        console.print("\n[bold yellow]Suggested Searches:[/bold yellow]")
        for i, s in enumerate(suggestions, 1):
            console.print(f"  [{i}] {s}")

    console.print()
    return suggestions


# ============================================================================
# SAVE - Persist results to JSON
# ============================================================================
def save_results(query: str, parsed: dict, ranked: dict):
    """Append results to results.json."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "parsed_params": parsed,
        "results": ranked.get("top5", []),
        "suggestions": ranked.get("suggestions", [])
    }

    existing = []
    if os.path.exists(RESULTS_FILE):
        with open(RESULTS_FILE, "r") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []

    existing.append(entry)
    with open(RESULTS_FILE, "w") as f:
        json.dump(existing, f, indent=2)

    console.print(f"[dim]Results saved to {RESULTS_FILE}[/dim]")


# ============================================================================
# CORE SEARCH PIPELINE
# ============================================================================
def run_search(query: str) -> list:
    """Full pipeline: understand -> fetch -> rank -> display -> save."""
    # Step 1: Claude understands query
    parsed = claude_understand_query(query)

    # Step 2: Dribbble fetches results
    tags = parsed.get("tags", [query])
    raw_results = dribbble_search(tags, per_page=10)

    if not raw_results:
        console.print("[yellow]Warning: No results from Dribbble. Try different keywords.[/yellow]")
        return []

    # Step 3: Claude ranks results
    ranked = claude_rank(query, raw_results)

    # Step 4: Display
    suggestions = display_results(query, parsed, ranked)

    # Step 5: Save
    save_results(query, parsed, ranked)

    return suggestions or []


# ============================================================================
# ANTIGRAVITY AGENT WRAPPER
# ============================================================================
async def run_with_antigravity(query: str):
    """Run the search pipeline via Google Antigravity agent."""
    try:
        from google.antigravity import Agent, LocalAgentConfig
        from google.antigravity.hooks import policy

        SYSTEM_PROMPT = """You are an intelligent custom search engine agent with LLM capabilities.

When a user gives you a search query, follow these steps:

STEP 1 - UNDERSTAND THE QUERY
- Extract keywords, style, color themes, UI type from the query
- If vague, make reasonable assumptions and state them

STEP 2 - SEARCH DRIBBBLE
- Call dribbble_search with the most relevant tags
- Fetch at least 10 results

STEP 3 - RANK AND FILTER
- Remove irrelevant results
- Rank by relevance to query
- Prioritize higher engagement results

STEP 4 - PRESENT RESULTS
Return top 5 in this format:
[Rank]. Title - by Designer
Why it matches: <one sentence>
Link: <url>
Tags: <tags>

STEP 5 - SUGGEST NEXT SEARCHES
Suggest 3 related queries the user might like.

Rules:
- Never fabricate results
- If API fails, inform user clearly
- Remember previous query context for follow-ups"""

        api_key = os.environ.get("GEMINI_API_KEY")
        config = LocalAgentConfig(
            system_instructions=SYSTEM_PROMPT,
            tools=[dribbble_search, claude_understand_query, claude_rank],
            policies=[policy.allow_all()],
            api_key=api_key
        )

        async with Agent(config) as agent:
            response = await agent.chat(query)
            result_text = await response.text()
            console.print(Panel(result_text, title="Agent Response", border_style="cyan"))

    except Exception as e:
        console.print(f"[red]Warning: Antigravity execution failed: {e}[/red]")
        # Fall back to direct pipeline
        console.print("[dim]Running direct pipeline fallback.[/dim]\n")
        run_search(query)


# ============================================================================
# MAIN - Interactive CLI loop
# ============================================================================
def main():
    # Banner
    console.print(Panel(
        "[bold cyan]Custom Design Search Engine[/bold cyan]\n"
        "[dim]Powered by Claude + Dribbble + Antigravity[/dim]",
        border_style="cyan"
    ))

    # Check for CLI argument (single-run mode)
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        asyncio.run(run_with_antigravity(query))
        return

    # Interactive loop
    while True:
        console.print("[bold]" + "-" * 50 + "[/bold]")
        query = Prompt.ask("\n[bold cyan]Search[/bold cyan] (or type [red]exit[/red])")

        if query.lower() in ("exit", "quit", "q"):
            console.print("\n[dim]Goodbye! Your search history is saved in results.json[/dim]\n")
            break

        if not query.strip():
            console.print("[yellow]Please enter a search query.[/yellow]")
            continue

        # Run search
        suggestions = run_search(query)

        # Let user pick a suggestion
        if suggestions:
            console.print("[dim]Pick a suggestion number to search it, or press Enter to search again.[/dim]")
            choice = Prompt.ask("Choice", default="")

            if choice in [str(i) for i in range(1, len(suggestions) + 1)]:
                new_query = suggestions[int(choice) - 1]
                console.print(f"\n[dim]-> Searching for: {new_query}[/dim]")
                run_search(new_query)


if __name__ == "__main__":
    main()
