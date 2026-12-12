# LangGraph Multi-Agent Research Workflow

A functional four-agent research system built with **LangGraph**, FastAPI, and an OpenAI-compatible chat model. Each specialist receives the shared workflow state, evaluates prior work, and makes routing decisions before the final response is written.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-7C3AED)](https://langchain-ai.github.io/langgraph/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Web%20API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

## Overview

Users enter a research task, then observe the specialist agents collaborate in real time:

```text
Research Agent -> Analysis Agent -> Critic Agent
      ^                                |
      |                                v
      +------ request research --------+
                                       |
Critic may request an analysis revision
                    |
                    v
              Writer Agent
                    |
                    v
            Final cited response
```

The workflow is not a fixed prompt chain. The **Critic Agent** independently reviews the research and analysis and can:

- approve the work and send it to the Writer
- return it to Research for stronger or missing evidence
- return it to Analysis for improved reasoning
- stop requesting revisions when the configured limit is reached

## Features

- Dedicated system instructions and responsibilities for every agent
- Shared LangGraph workflow state
- Critic-driven conditional routing and feedback loops
- Configurable revision limit to prevent endless cycles
- DuckDuckGo web search with deduplicated sources
- Independent agent outputs in the browser
- Live agent handoffs and execution timeline
- Streaming NDJSON activity updates
- Graceful missing-key, search-failure, and model/API-error handling
- Modular agent and graph structure for additional specialist agents

## Agents

| Agent | Responsibility | Shared-state output |
| --- | --- | --- |
| **Research** | Plans searches, retrieves web evidence, preserves URLs, and identifies evidence gaps | `research_findings`, `sources`, `research_focus` |
| **Analysis** | Compares claims, assesses source quality, detects contradictions, and qualifies conclusions | `analysis` |
| **Critic** | Independently challenges unsupported claims and decides whether to approve or request a revision | `criticism`, `critic_action`, `revision_count` |
| **Writer** | Produces the structured, cited final response using only the reviewed shared state | `final_response` |

## Architecture

```mermaid
flowchart TD
    Start([User query]) --> Research
    Research --> Analysis
    Analysis --> Critic

    Critic -- Approve --> Writer
    Critic -- Need more evidence --> Research
    Critic -- Reasoning needs revision --> Analysis
    Critic -- Revision limit reached --> Writer

    Writer --> End([Cited final response])
```

The graph starts at Research, then flows through Analysis to the Critic. Conditional edges send execution back to Research or Analysis only when the Critic requests it. The graph proceeds to Writer after approval or when `MAX_REVISION_CYCLES` is reached.

## Project Structure

```text
Task2/
├── app/
│   ├── agents.py       # Separate Research, Analysis, Critic, and Writer agents
│   ├── config.py       # Environment configuration
│   ├── graph.py        # Shared state and LangGraph routing
│   └── main.py         # FastAPI routes and NDJSON event streaming
├── static/
│   ├── app.js          # Live workflow UI behavior
│   ├── index.html      # Web interface
│   └── styles.css      # Interface styles
├── tests/
│   └── test_graph.py   # Routing and revision-limit tests
├── .env.example        # Example environment variables
├── requirements.txt    # Python dependencies
└── README.md
```

## Requirements

- Python 3.10 or newer
- An OpenAI API key or an OpenAI-compatible API endpoint
- Internet access for DuckDuckGo web search

## Quick Start

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Task2
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example configuration:

**Windows**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux**

```bash
cp .env.example .env
```

Set at least `OPENAI_API_KEY` in `.env`:

```dotenv
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=
MAX_REVISION_CYCLES=2
SEARCH_RESULTS_PER_QUERY=5
```

### 5. Run the application

```bash
python -m uvicorn app.main:app --reload
```

Open **<http://127.0.0.1:8000>**.

Useful endpoints:

| Endpoint | Description |
| --- | --- |
| `/` | Multi-agent workflow interface |
| `/api/health` | API configuration and health status |
| `/api/workflow` | Starts a workflow and streams NDJSON events |
| `/docs` | Interactive FastAPI documentation |

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `OPENAI_API_KEY` | Required | API credential for the configured chat model |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model used by all specialist agents |
| `OPENAI_BASE_URL` | Empty | Optional OpenAI-compatible gateway or local endpoint |
| `MAX_REVISION_CYCLES` | `2` | Maximum Critic-requested research or analysis revisions |
| `SEARCH_RESULTS_PER_QUERY` | `5` | Maximum web results collected for each search query |

## Sample Task

Enter this prompt in the interface:

> Compare the evidence for residential heat pumps versus gas boilers in cold climates. Focus on efficiency, operating cost, and limitations in the available evidence.

The workflow should demonstrate the complete collaboration path:

1. **Research** searches for cold-climate performance and operating-cost evidence.
2. **Analysis** compares claims and identifies assumptions or missing context.
3. **Critic** may approve the evidence or request stronger research or revised analysis.
4. **Writer** consolidates the reviewed findings into a cited final response.

## Tests

Run the routing tests:

```bash
python -m pytest tests/test_graph.py -q
```

Check Python syntax:

```bash
python -m compileall -q app tests
```

Check browser JavaScript syntax:

```bash
node --check static/app.js
```

## Workflow State

`WorkflowState` in `app/graph.py` stores:

- original user query
- research focus and findings
- source title and URL records
- analysis
- Critic feedback and routing decision
- revision counter
- execution log entries
- final response

Every agent reads the shared state and returns only the fields it owns or updates. LangGraph merges node updates into the workflow state and streams completed node values to the interface.

## Extending the System

To add another specialist:

1. Define a separate agent class and system prompt in `app/agents.py`.
2. Add its output fields to `WorkflowState` in `app/graph.py`.
3. Add the node to `build_workflow`.
4. Add routing logic if it participates in conditional transitions.
5. Add an output label or card in the browser UI.

This keeps agent responsibilities isolated and allows additional review, fact-checking, formatting, or domain specialists to be introduced without replacing the existing workflow.

## Error and Termination Behavior

- Without `OPENAI_API_KEY`, the workflow endpoint returns an explicit configuration error.
- Search exceptions are recorded in the Research findings.
- If a search returns no results, the response is marked as unverified.
- Model, parsing, and API failures are logged and surfaced by the UI.
- Critic decisions are restricted to `approve`, `request_research`, or `request_analysis`.
- Revision requests stop being accepted after `MAX_REVISION_CYCLES`.
- The Writer is the terminal agent in the workflow.

## Limitations

Web search results are snippets and should not be treated as primary sources. The application does not independently verify every source or browse linked pages. For important decisions, verify the cited primary sources and relevant local context.

