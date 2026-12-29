@echo off
rem Starts the Python API in its own window, then n8n. Both listen on this computer only.
cd /d "%~dp0"
start "Campaign API" .venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
set N8N_LISTEN_ADDRESS=127.0.0.1
set N8N_DIAGNOSTICS_ENABLED=false
n8n start
