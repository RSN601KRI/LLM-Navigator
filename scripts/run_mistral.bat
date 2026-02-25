@echo off
REM LLM Navigator - Sample launch script for Mistral-7B-Q4
REM Requires: llama.cpp built with ROCm, model file in same directory

set HIP_VISIBLE_DEVICES=0
set HSA_OVERRIDE_GFX_VERSION=10.3.0

main.exe -m mistral-7b-q4.gguf -ngl 35 -c 4096

pause
