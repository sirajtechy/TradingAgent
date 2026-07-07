# Requirements — Orchestrator & Intelligence

> **Code:** `agents/orchestrator/`, `agents/intelligence/`, `agents/fa/`

## Introduction

The orchestrator coordinates multi-agent pipelines: Phoenix backtest, full fusion analyze, and intelligence agents (macro, geopolitics, market summary, FA). Intelligence context feeds session bundles for research ops.

## Requirements

### R-ORCH-001 Agent registry

**Acceptance criteria:**
1. `agents/_registry.py` lists AgentSpec for all agents
2. Each spec includes id, entrypoint, capabilities
3. New agents follow `docs/specs/AGENT_TEMPLATE.md`

### R-ORCH-002 Full fusion analyze

**Acceptance criteria:**
1. `./bin/mts analyze --fusion full` runs multi-agent breakdown
2. Output includes technical + FA + intelligence summaries
3. Single-ticker interactive use case

### R-ORCH-003 Backtest orchestration

**Acceptance criteria:**
1. Sector-parallel scheduling with configurable workers
2. Graceful per-ticker failure isolation
3. Merged JSON schema stable for dashboard

### R-INT-001 Session intelligence agents

**Acceptance criteria:**
1. Agents: macro, market_summary, geopolitics
2. Output cached: `data/output/context/context_{date}.json`
3. Three agents OK required for healthy ops check

### R-INT-002 FA agent

**Acceptance criteria:**
1. Fundamental analysis agent registered and callable from fusion
2. Respects halal universe constraints where applicable

### R-INT-003 Context bundle

**Acceptance criteria:**
1. Daily context bundle aggregates intelligence outputs
2. `./bin/mts loop ops` validates cache health
3. Missing cache reported with actionable path

## Global constraints

- **GL-006:** Intelligence agents MUST NOT alter Phoenix scores retroactively
