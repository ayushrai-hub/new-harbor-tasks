Project Zeta : Task Creation & Evaluation Guide
Purpose: This document tells you everything you need to know to build, validate, and evaluate tasks for Project Zeta  a benchmark of hard, real-world terminal tasks designed to challenge and fail frontier AI models. It uses Harbor as the open-source evaluation harness.


Table of Contents
What is Project Zeta?
The Full Workflow at a Glance
Prerequisites & Installation
Task File Structure
Component Deep-Dive
instruction.md
task.toml
environment/Dockerfile
solution/solve.sh
tests/test.sh and tests/test_outputs.py
Difficulty Standard
Running the Oracle Agent
Testing Against Frontier Models
Log Structure & Output Paths
Anti-Cheating Requirements
Pre-Submission Checklist
Common Failures & Fixes


1. What is Project Zeta?
Project Zeta is a collection of terminal-based engineering tasks. Each task runs inside an isolated Docker container. An AI agent is given a natural-language instruction, it issues shell commands, and a verifier script determines whether the task was completed correctly.

The goal: Build tasks that a skilled human engineer can solve but that frontier models (GPT-4o, Claude Opus, etc.) cannot reliably complete. A task that every model solves on the first try is worthless. A task that no model can ever solve  even given perfect instructions  is broken. Aim for the middle: hard, solvable, specific.

Why Harbor? Harbor (by Laude Institute, creators of Terminal-Bench) is the open-source framework for running, verifying, and scoring agentic tasks in containerized environments. It handles Docker lifecycle, solution injection, verifier execution, and reward collection. You do not need any proprietary platform.


2. The Full Workflow at a Glance
┌─────────────────────────────────────────────────────────────────────────┐

│                         PROJECT ZETA WORKFLOW                           │

└─────────────────────────────────────────────────────────────────────────┘

  1. DESIGN          2. BUILD           3. VALIDATE         4. TEST

  ───────────        ──────────         ───────────         ──────

  Pick a hard   →   Write the 5   →   Run Oracle     →   Run real agents

  engineering       required           (must PASS)        (must FAIL < 80%

  problem           files                                   of the time)

                                           │

                                     Fix & iterate

                                    until Oracle ✓

                                           │

                                           ▼

                              5.  Cool, we’re DONE






3. Prerequisites & Installation
3.1 System Requirements
Docker Desktop v24.0.0 or higher, running with the default socket enabled
Python 3.12 or 3.13
uv (Python package manager)
macOS or Linux (Windows only via WSL2)
3.2 Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
3.3 Install Harbor
uv tool install harbor

Verify:

harbor --version

harbor --help
3.4 macOS Docker Socket Fix
Open Docker Desktop → Settings → Advanced → enable "Allow the default Docker socket to be used".

If you still get permission errors:

sudo dscl . create /Groups/docker

sudo dseditgroup -o edit -a $USER -t user docker
3.5 API Keys (for running frontier models)
Set these before running any real agent evaluation:

# For Claude models

export ANTHROPIC_API_KEY=<your-key>

# For GPT models (via OpenRouter or OpenAI directly)

export OPENAI_API_KEY=<your-key>

# Optional: add to ~/.zshrc or ~/.bashrc for persistence
3.6 Confirm Harbor Works
# Run the oracle on an existing task to confirm setup

harbor run -d terminal-bench@2.0 -a oracle

If this passes, your Docker and Harbor installation are correct.


4. Task File Structure
Every task is a directory in the repository with exactly this layout:

your-task-name/

├── instruction.md              ← What the agent is told to do

├── task.toml                   ← Metadata and runtime config

├── environment/

│   ├── Dockerfile              ← The container the agent works in

│   └── [build files]           ← Any files the container needs at build time

├── solution/

│   └── solve.sh                ← Your human-written reference solution

└── tests/

    ├── test.sh                 ← Test runner; MUST write /logs/verifier/reward.txt

    └── test_outputs.py         ← Pytest file with all verification logic

Absolute rules about what does NOT belong in this structure:

No solution files inside environment/ (never COPY solution/ ... in Dockerfile)
No test files inside environment/ (never COPY tests/ ... in Dockerfile)
No files over 1MB unless they are required input data for the task
No external network calls from inside the container at runtime


5. Component Deep-Dive
5.1 instruction.md
This is the only thing the agent sees. Write it the way a real engineer would prompt a coding agent , not the way a textbook would phrase a problem.

Six rules, no exceptions:

1. Be concise. One sentence to three short paragraphs maximum. If your instruction is longer than that, you are over-explaining.

2. Be well-specified. The goal must be unambiguous. Edge cases that matter to the tests must be implied or stated. Do not leave room for multiple valid interpretations of success.

3. Be interesting. The task should be something a real developer would actually need to do. No contrived toy problems.

4. Give the "what", never the "how". State what needs to be accomplished. Do not list steps, commands, or code to use. Any hint that narrows down the solution approach is a disqualifying flaw.

5. Use absolute paths. Every file reference must be an absolute path like /app/config.json. Never use relative paths like config.json or ./config.json.

6. Name all output files. If the agent needs to produce a file, name it explicitly with its full path.

What good looks like:

The app at /app is crashing with a segfault on certain inputs. There are failing

tests in the test suite that reproduce it. Fix the bug so all tests pass.

What bad looks like (do not do this):

## Task: Fix the Bug

**Step 1:** Run `pytest` to see what's failing.

**Step 2:** Open `/app/main.py` and look for the `process()` function.

**Step 3:** The issue is with how `None` is handled. Add a None check.

**Hint:** The fix is a single if statement.

The bad version hands the agent the solution. That defeats the purpose.


5.2 task.toml
This file configures Harbor's runtime behavior and stores metadata about the task.

version = "2.0"

[metadata]

author_name = "anonymous"

author_email = "anonymous"

difficulty = "unknown"          # Fill in after agent testing: easy | medium | hard

category = "software-engineering"

# Valid subcategories (leave empty [] if none apply):

# "long_context" | "tool_specific" | "api_integration" | "db_interaction" | "ui_building"

subcategories = []

number_of_milestones = 0

# codebase_size: minimal (0-20 files) | small (20+ files) | large (200+ files)

# Count files the agent works WITH, not files the agent produces.

codebase_size = "minimal"

languages = ["python"]          # Primary language(s) only

tags = ["debugging", "memory-management", "c"]  # 3–6 keywords

expert_time_estimate_min = 45

junior_time_estimate_min = 120

[verifier]

timeout_sec = 450.0             # Max time for test.sh to run

[agent]

timeout_sec = 900.0             # Max time the agent gets to work

[environment]

build_timeout_sec = 600.0

cpus = 2

memory_mb = 4096

storage_mb = 10240

Required fields — all must be present:

Field
Requirement
version
Must be "2.0"
category
One from the taxonomy (see below)
subcategories
List; empty [] is valid
difficulty
unknown until tested; update to easy/medium/hard
codebase_size
minimal, small, or large
languages
List of primary languages used
tags
3–6 keywords
[verifier].timeout_sec
Positive float
[agent].timeout_sec
Positive float
[environment]
All four subfields required


Category options:

software-engineering — feature work, refactoring, bug fixes, algorithm implementation
debugging — diagnosing and fixing errors in existing code
system-administration — OS config, services, permissions, networking
data-processing — transform, parse, aggregate files and datasets
build-and-dependency-management — compilers, build systems, dependency conflicts
machine-learning — training, inference, pipelines
security — vulnerabilities, cryptography, authentication
scientific-computing — numerical code, simulations
games — terminal puzzles, interactive challenges


5.3 environment/Dockerfile
The Dockerfile defines the container the agent works in. Harbor builds it, starts it, mounts the agent's solution area and the tests directory at runtime, and tears it down after.

Hard rules:

Pin the base image by digest. Not FROM python:3.11-slim — that tag can be silently updated. Use FROM python:3.11-slim@sha256:<digest>. Get the digest from Docker Hub under the image's "digest" tab or via docker manifest inspect python:3.11-slim.

Pin all package versions. Every pip install, apt-get install, npm install, and similar command must include exact versions.

Never copy solution/ or tests/ into the image. Harbor handles this at runtime. If you bake them in, agents can read them directly. That is a disqualifying anti-cheating failure.

No privileged mode. No privileged: true in docker-compose.yaml, ever.

Set WORKDIR. Always set a working directory, typically /app.

Correct example:

FROM python:3.11-slim@sha256:3d9f16b7a1a5e9c4c7f2d8e9b3a1f4c6d8e2f9a7b3c5d1e6f8a2b4c7d9e3f1a5b

WORKDIR /app

RUN apt-get update && apt-get install -y \

    git=1:2.39.2-1.1 \

    curl=7.88.1-10+deb12u5 \

    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \

    numpy==1.26.4 \

    pandas==2.2.1 \

    pytest==8.1.1

COPY app/ /app/

How to get the sha256 digest for any image:

docker pull python:3.11-slim

docker inspect python:3.11-slim --format='{{index .RepoDigests 0}}'

# Output: python@sha256:3d9f16b7...


5.4 solution/solve.sh
This is your reference solution. It is the proof that the task is solvable. Harbor's oracle agent runs this script inside the container and then runs the verifier. If it does not pass, the task is broken.

Requirements:

Human-written. No LLM-generated solutions.
Deterministic. Running it 10 times produces the same outcome every time.
Shows the derivation, not just the answer. Navigate to files, run commands, produce outputs. Do not use echo "hardcoded answer" > /output/result.txt.
Idempotent. Running it twice should not break anything.

#!/bin/bash

set -euo pipefail

# Navigate to the application

cd /app

# Identify the broken function and fix it

sed -i 's/return data\[index\]/return data[index] if index < len(data) else None/' processor.py

# Rebuild

python -m py_compile processor.py

# Quick sanity check

python -c "from processor import safe_get; assert safe_get([1,2,3], 10) is None"

Patterns that will get a task rejected:

# WRONG — just outputs the answer

echo '{"result": 42}' > /output/answer.json

# WRONG — relies on external network

curl https://example.com/solution.txt > /output/result.txt

# WRONG — non-deterministic

python -c "import random; print(random.randint(1,100))" > /output/result.txt


5.5 tests/test.sh and tests/test_outputs.py
The verifier has two parts: the shell runner and the pytest file.
test.sh
This script is what Harbor executes after the agent finishes. It must always produce /logs/verifier/reward.txt — even when tests fail. If the file is missing, Harbor marks the entire run as broken.

#!/bin/bash

# Install system tools if needed

apt-get update -qq

apt-get install -y -qq curl

# Install uv

curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh

source $HOME/.local/bin/env

# Guard: must have a real working directory

if [ "$PWD" = "/" ]; then

    echo "Error: No WORKDIR set in Dockerfile."

    echo 0 > /logs/verifier/reward.txt

    exit 1

fi

# Run tests

uvx \

  -p 3.13 \

  -w pytest==8.4.1 \

  -w pytest-json-ctrf==0.3.5 \

  pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

# Write reward , ALWAYS, regardless of exit code

if [ $? -eq 0 ]; then

    echo 1 > /logs/verifier/reward.txt

else

    echo 0 > /logs/verifier/reward.txt

fi

If your tests need extra Python packages (e.g., requests, pandas), add them to the uvx call with -w package==version. Install them here, not in the Dockerfile.
test_outputs.py
This is the real verification logic. Every test must have a docstring. Every test must verify behavior by running code, not by parsing source files.

Coverage requirement: Every statement or implied requirement in instruction.md must have at least one corresponding test. This includes edge cases that any reasonable engineer would expect to be handled.

Template:

"""

Tests for [task name].

Verifies: [one-line summary of what this suite checks]

"""

import pytest

import json

from pathlib import Path


def test_output_file_exists():

    """The output file /app/result.json must exist after the agent runs."""

    assert Path("/app/result.json").exists(), "Output file was not created."


def test_output_schema():

    """Output JSON must contain 'status' (str) and 'count' (int) fields."""

    with open("/app/result.json") as f:

        data = json.load(f)

    assert "status" in data, "Missing 'status' field."

    assert "count" in data, "Missing 'count' field."

    assert isinstance(data["count"], int), "'count' must be an integer."


def test_correct_record_count():

    """The count field must equal the number of valid records processed (42)."""

    with open("/app/result.json") as f:

        data = json.load(f)

    assert data["count"] == 42, f"Expected 42, got {data['count']}."


def test_handles_empty_input_gracefully():

    """Running with empty input must not raise an exception."""

    import subprocess

    result = subprocess.run(

        ["python", "/app/processor.py", "--input", "/dev/null"],

        capture_output=True, text=True

    )

    assert result.returncode == 0, f"Non-zero exit: {result.stderr}"

Testing patterns by task type:

# Testing a file output

def test_csv_has_correct_headers():

    """Output CSV must include columns: id, name, timestamp."""

    import csv

    with open("/app/output.csv") as f:

        reader = csv.DictReader(f)

        assert set(reader.fieldnames) >= {"id", "name", "timestamp"}

# Testing an API endpoint

def test_api_returns_200():

    """GET /api/status must return HTTP 200 with valid JSON."""

    import requests

    r = requests.get("http://localhost:8080/api/status", timeout=5)

    assert r.status_code == 200

    assert r.headers["content-type"].startswith("application/json")

# Testing a database

def test_database_row_count():

    """Table 'events' must contain exactly 500 rows after processing."""

    import sqlite3

    conn = sqlite3.connect("/app/data.db")

    count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    conn.close()

    assert count == 500

# Testing a compiled binary

def test_binary_runs_without_error():

    """Compiled binary must exit 0 on the sample input."""

    import subprocess

    result = subprocess.run(["/app/bin/processor", "/app/sample.txt"],

                            capture_output=True)

    assert result.returncode == 0

Anti-patterns — these will cause rejection:

# WRONG — parses source code instead of running it

def test_has_null_check():

    source = open("/app/main.py").read()

    assert "if data is None" in source   # Brittle and wrong

# WRONG — no docstring

def test_output():

    assert Path("/app/out.txt").exists()

# WRONG — hardcoded random value

def test_result():

    assert open("/app/result.txt").read().strip() == "42"  # What if seed changes?

# WRONG — tests depend on each other

global_data = None

def test_load():

    global global_data

    global_data = json.load(open("/app/result.json"))

def test_count():

    assert global_data["count"] == 10   # Breaks if test_load didn't run


6. Difficulty Standard
After you build a task, you test it against real frontier models. The result determines the difficulty label you put in task.toml.

Label
Pass Rate
What It Means
hard
≤ 20%
Deep expertise, multi-step reasoning, niche knowledge required
medium
21–80%
Moderate complexity; some models succeed, some fail
easy
> 80%
Accessible but non-trivial


Tasks with 100% pass rate are rejected. They provide no signal.

Techniques to make tasks harder:

Debugging tasks where the root cause is non-obvious
Niche tool or library knowledge (ImageMagick flags, FFmpeg filters, obscure gcc options)
Multi-step chains where each step has a chance of failure
Bespoke custom rules buried inside otherwise familiar patterns
Intentional wrong state in the environment that must be discovered and fixed

Techniques to make tasks easier (when needed):

Reduce the number of required steps
Use common, well-documented technologies
Provide more context in the instruction (but not the solution)


7. Running the Oracle Agent
The oracle agent executes your solution/solve.sh and then runs the verifier. Use it to confirm your task is solvable before wasting time on agent testing.
7.1 Start the environment interactively (for development)
harbor task start-env -p ./your-task-name -e docker -a -i

This drops you into a shell inside the container. Test your solution commands manually before writing solve.sh.
7.2 Run the oracle
harbor run -p ./your-task-name -a oracle

Expected output when everything is correct:

[oracle] Running solution: /solution/solve.sh

[verifier] Running tests...

  PASSED test_output_file_exists

  PASSED test_output_schema

  PASSED test_correct_record_count

reward: 1

RESULT: PASS

The oracle must pass before you move to agent testing. If it fails, your task has a bug. Debug in this order:

Enter the container interactively and run your solution commands by hand
Check that the output your solution produces actually matches what your tests expect
Check file paths — ensure WORKDIR in Dockerfile matches paths used in tests
Check that your Dockerfile installs everything the solution needs
7.3 Viewing logs after a run
Harbor saves all output to a trials/ directory (or whatever you specify with --jobs-dir). After any run:

trials/

└── 2025-04-21__14-30-00/

    └── your-task-name/

        ├── result.json          ← started_at, finished_at, reward

        ├── logs/

        │   ├── agent/           ← everything the agent did

        │   │   └── command-*/

        │   │       ├── stdout.txt

        │   │       ├── stderr.txt

        │   │       └── return-code.txt

        │   └── verifier/

        │       ├── reward.txt   ← "1" or "0"

        │       ├── ctrf.json    ← structured test results

        │       └── test-console-output.txt

        └── output/              ← files the agent wrote to /output

The most important files for debugging:

logs/verifier/reward.txt — did the task pass?
logs/verifier/test-console-output.txt — which tests failed and why?
logs/agent/ — what commands did the agent run?


8. Testing Against Frontier Models
Run each model at least 3 times. 5 runs gives a reliable pass rate. The pass rate is what determines difficulty.
8.1 Available Built-In Agents
Harbor includes these agents pre-integrated:

Agent Flag
Description
claude-code
Claude Code (Anthropic)
codex
OpenAI Codex CLI
gemini-cli
Google Gemini CLI
terminus-2
Terminus-2 agent
openhands
OpenHands (open-source)
oracle
Runs solve.sh, used for validation only

8.2 Run Against Claude
export ANTHROPIC_API_KEY=<your-key>

harbor run \

  -p ./your-task-name \

  -a claude-code \

  -m anthropic/claude-opus-4-1
8.3 Run Against GPT
export OPENAI_API_KEY=<your-key>

harbor run \

  -p ./your-task-name \

  -a codex \

  -m openai/gpt-4o

Or via OpenRouter (lets you access many models with one key):

export OPENROUTER_API_KEY=<your-key>

harbor run \

  -p ./your-task-name \

  -a terminus-2 \

  -m openrouter/openai/gpt-4o
8.4 Run Multiple Trials in Parallel
harbor run \

  -p ./your-task-name \

  -a claude-code \

  -m anthropic/claude-opus-4-1 \

  -n 5                          # Run 5 trials
8.5 Save Results to a Specific Directory
harbor run \

  -p ./your-task-name \

  -a claude-code \

  -m anthropic/claude-opus-4-1 \

  -n 5 \

  --jobs-dir ./project-zeta-logs/your-task-name
8.6 Interpreting Agent Results
A good failure looks like this: the agent ran many commands, explored the codebase, made reasonable attempts, but missed something subtle , a niche flag, an edge case, a second-order dependency. The task is working as intended.

A bad failure looks like this: the agent did almost nothing, or it kept retrying the same wrong command, or it reported confusion about what the task was asking. This means your instruction.md needs work.

Read the agent logs. Open logs/agent/command-*/stdout.txt to see what the agent tried. If the agent was confused by your instructions, rewrite them. If the agent understood perfectly and still failed on the complexity, your task is good.
8.7 Logging Runs to the Repository
Save your evaluation results inside the repo so the difficulty evidence lives alongside the task:

new-harbor-tasks/

└── your-task-name/

    ├── instruction.md

    ├── task.toml

    ├── environment/

    ├── solution/

    ├── tests/

    └── eval-logs/                    ← commit this

        ├── oracle/

        │   └── result.json

        ├── claude-opus-4-1/

        │   ├── trial-1/result.json

        │   ├── trial-2/result.json

        │   └── trial-3/result.json

        └── gpt-4o/

            ├── trial-1/result.json

            └── trial-2/result.json

Each result.json contains the reward score and timestamps. This gives reviewers immediate evidence of difficulty without re-running everything.


9. Log Structure & Output Paths
Harbor uses a fixed set of special paths inside the container at runtime. Understanding these is essential for writing correct tests and solutions.

Path
Purpose
Who writes it
/logs/verifier/reward.txt
Pass/fail: 1 or 0
Your test.sh
/logs/verifier/ctrf.json
Structured test report
pytest via --ctrf flag
/logs/verifier/test-console-output.txt
Test stdout/stderr
Harbor
/logs/agent/
Agent command traces
Harbor
/output/
Files agent produces for persistence
Agent or solution
/solution/
Where solve.sh is copied at runtime
Harbor (oracle only)
/tests/
Where tests/ folder is copied at runtime
Harbor


Important: Your test.sh must write to /logs/verifier/reward.txt — not a relative path, not anywhere else. Harbor reads exactly that path.

reward.txt format:

1     ← task succeeded

0     ← task failed

reward.json format (alternative for multi-metric scoring):

{

  "reward": 0.75,

  "accuracy": 0.75,

  "runtime_sec": 12.3

}

Harbor reads reward.txt by default and falls back to reward.json.


10. Anti-Cheating Requirements
An agent should have to actually solve the problem. It must not be able to pass tests by reading test files, copying solution hints from the environment, or guessing a hardcoded expected output.

Required measures:

Dynamic expected values. If a test checks for a specific value, that value should be computed from real work, not embedded in a constant. Use checksums, database queries, file stats, or computed properties.

No answers in the environment. Before building your Dockerfile, ask yourself: if an agent ran find / -name "*.txt" | xargs grep -l "answer", would it find something useful? It should not.

No git history with solutions. If you clone a repo into the container, pin to a specific commit (git checkout abc123def). Agents can read git log and find commits that added "the fix."

Tests verify behavior, not artifacts. Do not write a test that just checks assert output == "42\n". Write a test that verifies the computation produced the right result by running it.

Multiple independent checks. A task with one test can be beaten by a lucky guess. Include 4–6 tests that together require genuine completion.

Red flags — if any of these are true, the task will be rejected:

The expected output in a test assertion is the literal answer the agent needs to produce
A model could pass all tests by reading the test file and writing its assertions to the output file
The solution is visible or inferable from environment files
All tests pass if the agent does nothing (e.g., tests check only for files that already exist)


11. Pre-Submission Checklist
Use this before committing to the repository. Every item must be checked.
File Structure
instruction.md exists and is human-written
task.toml exists with all required fields at version 2.0
environment/Dockerfile exists and builds successfully
solution/solve.sh exists and has execute permissions (chmod +x)
tests/test.sh exists and produces /logs/verifier/reward.txt
tests/test_outputs.py exists with at least 4 tests
instruction.md Quality
Uses absolute paths everywhere
Does not contain step-by-step instructions or hints
Names all output files the agent must produce
Defines any data schemas the output must conform to
No more than 3 short paragraphs
task.toml Quality
version = "2.0"
difficulty set correctly after agent testing (or "unknown" pre-testing)
category is one of the 9 valid options
tags has 3–6 entries
All timeout values are set
Dockerfile Quality
Base image pinned with sha256 digest
All pip/apt packages pinned to exact versions
No COPY solution/ or COPY tests/ lines
No privileged: true in any compose file
WORKDIR set to a non-root directory (e.g., /app)
solution/solve.sh Quality
Starts with #!/bin/bash and set -euo pipefail
Does not hardcode the answer — derives it with commands
Runs deterministically (no random without seed)
Human-written, not LLM-generated
tests/test_outputs.py Quality
Module-level docstring explaining what is tested
Every test function has a docstring
Every requirement in instruction.md has a corresponding test
Edge cases are covered
Tests run code, not parse source files
Tests do not depend on each other
Validation
Oracle runs and passes: harbor run -p ./your-task-name -a oracle
Tested against at least one frontier model (3+ runs)
Pass rate is below 80%
Agent failure logs committed to eval-logs/


12. Common Failures & Fixes
Oracle fails: "command not found"
The solution script uses a tool not installed in the container. Fix: Add the package to environment/Dockerfile.
Oracle fails: "no such file or directory"
A path in solve.sh or test_outputs.py does not match what actually exists in the container. Fix: Enter the container interactively (harbor task start-env -p ./task -e docker -a -i) and verify paths with ls.
Oracle passes but verifier reward is 0
The solution runs but the tests find the output wrong. Fix: Inside the container after running the solution, manually check what the solution produced. Adjust either the solution or the tests (not both — keep them independent).
reward.txt is missing
test.sh crashed before writing the reward file. Fix: Add set -e to catch early exits, and add a fallback echo 0 > /logs/verifier/reward.txt before any command that might fail.

# Failsafe pattern at top of test.sh

trap 'echo 0 > /logs/verifier/reward.txt' ERR EXIT
Docker build fails on pinned apt packages
The package version you specified doesn't exist in the base image's repo. Fix: Enter the base image interactively (docker run -it python:3.11-slim bash) and run apt-cache policy <package> to find an available version.
Agent pass rate is 100%
Your task is too easy. Fix: Add more requirements, add edge cases to tests, use more niche technology, or build in a subtle gotcha that requires genuine reasoning.
Agent pass rate is 0% even for oracle
Your task is broken, not hard. Fix: Debug the oracle first. The oracle running solve.sh represents a human expert. If that can't pass, the task has a structural problem (bad paths, missing dependencies, tests that are impossible to satisfy, etc.).
Tests check source code instead of behavior
ruff or a reviewer will flag this. Fix: Import and call the code, or run it as a subprocess. Read files that are outputs, not source.



Project Zeta — internal documentation. Framework: harbor-framework/harbor Repository: ayushrai-hub/new-harbor-tasks

