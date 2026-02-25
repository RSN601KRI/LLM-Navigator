#!/bin/bash
# LLM Navigator - Sample launch script for Mistral-7B-Q4
# Requires: llama.cpp built with ROCm, model file in same directory

export HIP_VISIBLE_DEVICES=0
export HSA_OVERRIDE_GFX_VERSION=10.3.0

./main \
  -m mistral-7b-q4.gguf \
  -ngl 35 \
  -c 4096
