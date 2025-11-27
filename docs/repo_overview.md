# vLLM Repository Functional Overview

This document summarizes the primary functionality and structure of the vLLM repository for reference by newcomers and contributors.

## Project Purpose and Capabilities
- Fast and easy-to-use large language model (LLM) inference and serving library with state-of-the-art throughput and latency optimizations.
- Key acceleration features include PagedAttention KV cache management, continuous batching, CUDA/HIP graphs, and optimized kernels (FlashAttention/FlashInfer) with quantization options such as GPTQ, AWQ, INT4/INT8/FP8.
- Flexible serving with streaming outputs, prefix caching, multi-LoRA, speculative decoding, chunked prefill, and multi-parallelism (tensor, pipeline, data, expert) for distributed inference.
- Supports OpenAI-compatible APIs and Hugging Face integration across diverse hardware backends (NVIDIA/AMD/Intel/PowerPC/Arm/TPU plus Gaudi, Spyre, Ascend plugins).

## Primary Entrypoints
- **LLM class**: Offline inference interface for generating text directly from Python. Implementation in `vllm/entrypoints/llm.py`; usage examples include initializing an `LLM` with a model name, providing `SamplingParams`, and calling `.generate(...)` on a list of prompts.
- **OpenAI-compatible API server**: Online serving interface launched via `vllm serve <model>` or `python -m vllm.entrypoints.openai.api_server --model <model>` (deprecated). CLI wiring lives in `vllm/entrypoints/cli/main.py`, while the server handler resides in `vllm/entrypoints/openai/api_server.py`.

## Engine Architecture
- **LLMEngine**: Core orchestrator that tokenizes inputs, schedules batched steps, executes models (single or distributed), and decodes outputs. Defined in `vllm/engine/llm_engine.py`.
- **AsyncLLMEngine**: Asynchronous wrapper around `LLMEngine` that drives continuous processing and streaming for online serving; used by the API server. Located in `vllm/engine/async_llm_engine.py` with a minimal demo server at `vllm/entrypoints/api_server.py`.
- **Workers**: Per-accelerator processes identified by rank/local_rank that execute model runners. Parallel configurations (e.g., tensor or pipeline parallelism) spawn multiple workers.
- **Model Runners and Models**: Each worker owns a model runner responsible for loading/preparing models, handling cudagraph capture, and invoking the underlying `torch.nn.Module`. Constructors follow a uniform signature accepting a shared `VllmConfig` for extensibility.

## Extensibility and Plugin Surface
- Configuration-driven design centralizes options in `VllmConfig`, enabling new features without changing constructor signatures across the hierarchy.
- Plugin systems extend functionality for model loading, I/O processing, LoRA resolution, and hardware accelerators via documented extension points in `docs/design` and `docs/plugins`.

## Repository Layout Highlights
- **vllm/**: Source code for engines, model definitions, parallelism utilities, serving entrypoints, and extensions.
- **docs/**: User guides, design notes (e.g., architecture, PagedAttention, multiprocessing, metrics), deployment recipes, and examples.
- **examples/**: Scripts demonstrating offline inference, API server usage, distributed configurations, and integrations.
- **benchmarks/**: Performance measurement utilities for throughput/latency comparisons.
- **tests/**: Automated test suites covering core behaviors and integrations.
- **tools/**: Helper scripts for development workflows and maintenance.

## Typical Usage Flows
1. Install vLLM (from PyPI or source) and choose a supported Hugging Face model.
2. Offline inference: create `LLM(model=..., tokenizer=...)`, provide `SamplingParams`, and call `.generate` to obtain outputs.
3. Online serving: start the API server via `vllm serve <model>`, send OpenAI-compatible requests, and stream responses powered by `AsyncLLMEngine`.
4. Scale out: configure tensor/pipeline/data/expert parallelism, enable quantization or cached decoding features, and monitor metrics via exposed instrumentation.

## Additional Resources
- Full design documentation under `docs/design/` (architecture overview, KV cache strategies, multiprocessing model, metrics, plugin system, and more).
- Getting started, configuration, and usage guides in `docs/getting_started`, `docs/configuration`, and `docs/usage`.
- Community information, roadmap, and release history available through the README links and documentation navigation.
