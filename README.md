# RAG Project

This repository is the starting point for a student-built Retrieval-Augmented Generation (RAG)
system. It currently contains repository infrastructure and a small application scaffold; the RAG
workflow will be added incrementally.

## Project Structure

```
rag_project/
├── compose.yml                 # Main Docker Compose configuration
├── settings.toml               # Default app settings and profiles (local, docker, gwdg)
├── .env.example                # Template for local overrides and secrets
├── docker/Dockerfile.backend   # Backend (FastAPI) Dockerfile
├── docker/Dockerfile.frontend  # Frontend (Streamlit) Dockerfile
├── README.md                   # This file
├── src/
├──── backend/
│       └── main.py                 # FastAPI application
├──── frontend/
│       └── main.py                 # Streamlit application
├── data/                       # Document storage and test data
└── scripts/                    # Utility scripts
```

## Technology

Python 3.13, `uv`, Ruff, Pyright, Pytest, `pre-commit`, and `pydantic-settings`.

## Setup

Install Python 3.13 and [uv](https://docs.astral.sh/uv/), then run:

```bash
uv sync --group dev
cp .env.example .env
```

Keep real credentials in `.env`; never commit them.

Run the scaffold with `uv run python -m rag_project.main`.

## Configuration

Checked-in defaults live in [`settings.toml`](settings.toml). Select a profile via
`RAG_PROJECT_SETTINGS_PROFILE` in `.env` (or `get_settings(profile_name=...)`):

| Profile | Use |
| --- | --- |
| `local` (default) | everything on the host: Postgres/Ollama/backend on `localhost` |
| `docker` | compose network: `postgres`, `backend`, `ollama` service names (set by `compose.yml`) |
| `gwdg` | host services plus the GWDG chat-ai API |

Environment variables always override `settings.toml`. Use `.env` for secrets
(`RAG_PROJECT_LLM_API_KEY`) and for the values `compose.yml` interpolates (`DB_*`, `OLLAMA_*`,
`WEBUI_*`). Any other setting can be overridden as `RAG_PROJECT_<KEY>`, e.g.
`RAG_PROJECT_DB_PASSWORD`; see [`.env.example`](.env.example).

## Docker Compose

The project includes Docker Compose configuration for running the backend and frontend services. To build and start follow these steps:
1. Install Docker and Docker Compose
2. Use terminal commands to build and start the application

### 1 Platform-specific Docker Setup

- **Windows:** [Install Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/)
- **Linux:** [Install Docker Engine for Linux](https://docs.docker.com/engine/install/)
- **macOS:** [Install Docker Desktop for macOS](https://docs.docker.com/desktop/install/mac-install/)

### 2 Terminal Commands
```bash
# Build and start services
docker compose up --build

# Start services (after initial build)
docker compose up

# Start services detached
docker compose up -d

# Stop containers
docker compose stop

# Stop services and delete containers
docker compose down

# View logs
docker compose logs -f
```

Ensure Docker Compose is available (v2+). Verify with `docker compose version`.

### 3 Clean-up commands if setup is buggy
:warning: This will remove all of your setup including data stored in the databases! Only what is in stored in your file system or is in git is save.

```bash
# Stop services and delete containers
docker compose down -v --rmi all --remove-orphans

# Removes everything that's not running atm! Stopped containers, unused networks, dangling images, unused builds
docker system prune

# Restart docker desktop, Can also be done via UI, if this command doesn't work
docker desktop restart

```

### Setup GWDG API

### Login at GWDG https://chat-ai.academiccloud.de/
* use your Fernuni-Login at https://chat-ai.academiccloud.de/
* with Email like `firstname.lastname@studium.fernuni-hagen.de` and follow the process
* if successful you should see the ChatAI interface with

### Get your GWDG API Key
* when logged-in got to https://saia.gwdg.de/keys
* click create `Create new key` and chose an expiry date
* set `RAG_PROJECT_SETTINGS_PROFILE=gwdg` and use the API key in your `.env` with the variable `RAG_PROJECT_LLM_API_KEY`

### Select a model
* Login with GWDG and got to https://saia.gwdg.de/models
* Pick a model and copy its model ID like `deepseek-v4-flash-0731`
* set it as `llm_model_name` in `[profiles.gwdg]` in `settings.toml`, or override it in `.env` with `RAG_PROJECT_LLM_MODEL_NAME`


## Frontend URL
http://localhost:8501

## Backend URL
http://localhost:8000/doc

## Ollama Webui URL
http://localhost:8080

## Checks

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pre-commit install
uv run pre-commit run --all-files
```

Coverage can be generated with:

```bash
uv run pytest tests/unit/ --cov=rag_project --cov-report=term-missing --cov-report=xml
```

## Local CPU-only Ollama

The `ollama` service in `compose.yml` publishes port `7869` and keeps models in `./ollama`.

```bash
docker compose up -d ollama
docker compose exec ollama ollama pull qwen2.5:3b
```

The `local` profile points at `http://localhost:11434/v1` (a natively installed Ollama). To use
the compose service from the host instead, override the URL:

```bash
RAG_PROJECT_LLM_PROVIDER_URL=http://localhost:7869/v1 RAG_PROJECT_LLM_MODEL_NAME=qwen2.5:3b \
  uv run python -m rag_project.main
```

## Repository structure

- `src/rag_project/`: installable application package and future RAG modules.
- `tests/`: unit and future integration tests.
- `evaluation/`: future datasets and RAG quality evaluations.
- `docs/`: [development environment](docs/ENTWICKLUNGSUMGEBUNG.md),
  [architecture](docs/ARCHITECTURE.md), [coding guidelines](docs/CODING_GUIDELINES.md), and
  [contributing](docs/CONTRIBUTING.md) documentation.
- `.github/`: CI, Dependabot, and issue/pull-request templates.
