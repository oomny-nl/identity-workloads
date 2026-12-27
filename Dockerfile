FROM python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7
WORKDIR /lab
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY . .
USER 10001
ENV HOME=/tmp RUFF_CACHE_DIR=/tmp/ruff PYTEST_ADDOPTS=-o\ cache_dir=/tmp/pytest PYTHONDONTWRITEBYTECODE=1
