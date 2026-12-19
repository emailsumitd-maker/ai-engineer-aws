# AI Engineer on AWS: course code

The full scripts for the book. The book shows short excerpts; each excerpt names its script
(for example `ch13/02_agent.py`). Folder `chNN` holds the scripts of Chapter NN.

1. Unzip so this folder becomes D:\Learn\Dhyan\ai-engineer (or anywhere you like), or clone
   the repository (Chapter 2): `git clone https://github.com/emailsumitd-maker/ai-engineer-aws ai-engineer`.
2. Open it in VS Code. In a terminal: `uv sync`
3. Copy `.env.example` to `.env`, set AWS_PROFILE and AWS_REGION, then run
   `uv run python scripts/pick_models.py` and paste the suggested model IDs into `.env`.
   Keys such as TAVILY_API_KEY go in your own `.env` only, never in chat or in git.
4. `uv run python scripts/check_env.py --call`
5. Offline tests (no AWS needed). Make the generated data files, then run the tests:
   `uv run python scripts/make_sample_data.py`, `make_rag_corpus.py`, `make_injection_cases.py`,
   `make_triage_eval.py`, `make_synthetic_traces.py`, `make_messy_export.py`, `make_mapper_sample.py`, `make_findings.py`
   (all in `scripts/`), then `uv run python scripts/freeze_baseline.py --system v2`, then
   `uv run pytest -q` (about 500 tests; the last run here: 512 passed, 1 skipped).
6. Where things are: `src/aie/` library; `chNN/` the scripts of each chapter; `infra/` CDK stacks
   (app_*.py are the entry points); `deploy/` Dockerfiles; `.github/workflows/ci.yml` the pipeline;
   `data/eval/` evaluation files; `docs/` extra notes; `app/` the Streamlit page of Chapter 43.

Status of the scripts: the offline tests and offline demos run without AWS. Scripts that need
Bedrock, AWS resources, the internet or a search key say so in their first docstring line.
Cloud steps were written from the vendors' documentation; items to re-check against current
documentation are listed in CHECKS.md. Nothing here creates AWS resources unless a chapter tells
you to run a deploy command, and you run those commands yourself.
