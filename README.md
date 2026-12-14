# Step-by-Step Math & Financial Tutor

[![Hugging Face Model](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Menghak14%2Fqwen2.5--0.5b--math--tutor-yellow)](https://huggingface.co/Menghak14/qwen2.5-0.5b-math-tutor)

A containerized full-stack MLOps web application serving a fine-tuned **Qwen2.5-0.5B** model ([`Menghak14/qwen2.5-0.5b-math-tutor`](https://huggingface.co/Menghak14/qwen2.5-0.5b-math-tutor)) on CPU for structured step-by-step math and financial problem solving.

- **Fine-Tuned Model on Hugging Face:** [https://huggingface.co/Menghak14/qwen2.5-0.5b-math-tutor](https://huggingface.co/Menghak14/qwen2.5-0.5b-math-tutor)

Every response follows a strict pedagogical format:
- **Given**
- **Formula**
- **Step-by-Step Calculation**
- **Final Answer**

## Homepage Preview

![Math & Financial Tutor Homepage](results/image.png)

## Architecture

The stack runs via Docker Compose with four services:

| Service | Tech Stack | Internal Port | Host Port | Role |
| :--- | :--- | :--- | :--- | :--- |
| **`web`** | Nginx (`nginx:alpine`) + Vanilla JS | `80` | `8080` | Serves UI and reverse-proxies `/api/*` to `api` |
| **`api`** | FastAPI + `psycopg` + `httpx` | `8000` | — | Orchestrates inference requests and logs history/latency to PostgreSQL |
| **`model`** | FastAPI + PyTorch (CPU) + `transformers` | `8001` | — | Loads and serves the fine-tuned Qwen2.5-0.5B model |
| **`db`** | PostgreSQL 16 (`postgres:16-alpine`) | `5432` | — | Persists solved problems and inference latency metrics |

## Project Structure

```text
math-finance-assistance/
├── api/
│   ├── Dockerfile
│   ├── main.py            # FastAPI backend & PostgreSQL logging
│   └── requirements.txt
├── model/
│   ├── weights/           # Optional local weights mount
│   ├── Dockerfile
│   ├── requirements.txt
│   └── server.py          # Hugging Face CPU inference server
├── results/
│   └── image.png          # Homepage UI preview screenshot
├── web/
│   ├── Dockerfile
│   ├── index.html         # Single-page interactive tutor UI
│   └── nginx.conf         # Static file server + /api/ reverse proxy
├── .env.example           # Template environment variables
└── docker-compose.yml
```

## Quick Start

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/) with Docker Compose v2

### 1. Configure Environment Variables

Copy `.env.example` to `.env` and adjust values if needed:

```bash
cp .env.example .env
```

Default `.env` variables:
- `POSTGRES_USER` — PostgreSQL username (default: `llm`)
- `POSTGRES_PASSWORD` — PostgreSQL password
- `POSTGRES_DB` — PostgreSQL database name (default: `math_tutor`)
- `MODEL_ID` — Hugging Face model ID (default: [`Menghak14/qwen2.5-0.5b-math-tutor`](https://huggingface.co/Menghak14/qwen2.5-0.5b-math-tutor))

### 2. Build and Run

```bash
docker compose up --build -d
```

> **Note:** On first boot, the `model` container downloads model weights from Hugging Face (cached in the `hf_cache` Docker volume) and allows up to 3 minutes for its healthcheck start period.

Monitor model loading progress with:

```bash
docker compose logs -f model
```

### 3. Open the App

Visit **[http://localhost:8080](http://localhost:8080)** in your browser.

## API Endpoints

Proxied through Nginx at `http://localhost:8080/api/*`:

- `GET /api/health` — Health status of API, PostgreSQL, and model server
- `POST /api/chat` — Run step-by-step math inference (`prompt`, `max_new_tokens`, `temperature`)
- `GET /api/stats` — Total solved problem count and average CPU latency (ms)
- `GET /api/history` — 5 most recent solved problems from PostgreSQL
