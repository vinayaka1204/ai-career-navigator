@echo off
title AI Career Navigator - Docker Launcher
if not exist ".env" (
  copy ".env.example" ".env"
  echo Created .env from .env.example. Edit .env to add optional API keys.
)
echo Starting AI Career Navigator (MongoDB, Redis, FastAPI, Celery, React)...
docker compose up --build
pause
