# Commands Specification

## CLI Commands

### snorkel-tb-tasks / stb
```bash
uv run snorkel-tb-tasks [COMMAND] [OPTIONS]
uv run stb [COMMAND] [OPTIONS]
```
Aliases: `snorkel-tb-tasks` and `stb` (interchangeable, registered in pyproject.toml)

### tasks create
```bash
uv run stb tasks create [task_id] [OPTIONS]
```

**Modes:**
- Interactive (default): Prompts for missing parameters. Banner displays ASCII art header.
- Non-interactive: Requires all parameters on command line.
- Hybrid: Partially specified parameters are pre-filled; prompts for remaining.

**Success Requirements:**
- Creates `tasks/{task_id}/` directory
- Creates `harbor_tasks/{task_id}/` directory
- Exits with code 0

**Parameters:**

- `task_id`: Positional. Not required. Prompts if missing. Must be valid directory name.
- `--tasks-dir PATH`: Optional. Default: `tasks`. Must be existing directory.
- `--instruction TEXT`: Optional. Prompts if missing. Must be non-empty string.
- `--interactive / --no-interactive`: Boolean flag. Default: `--no-interactive` (False).
- `--category CATEGORY`: Optional. Prompts if missing. Valid values: `system-administration`, `build-and-dependency-management`, `data-processing`, `games`, `software-engineering`, `machine-learning`, `debugging`, `security`, `scientific-computing`.
- `--tag TAG`, `-t TAG`: Optional. List option. May be specified multiple times.
- `--difficulty LEVEL`: Optional. Default: `unknown`. Valid values: `easy`, `medium`, `hard`, `unknown`.
- `--expert-time-estimate-min MINUTES`: Optional. Integer. Must be positive.
- `--junior-time-estimate-min MINUTES`: Optional. Integer. Must be positive.

## Validation Scripts

### validate-task-fields.sh
```bash
./scripts_bash/validate-task-fields.sh [task.yaml files...]
```
If no files specified, validates all tasks.

**Exit Codes:**
- `0`: All validations passed
- `1`: One or more validations failed

**Required Fields:**
- `instruction` (non-empty string)
- `author_name` (non-empty string)
- `author_email` (non-empty string)
- `category` (must be one of predefined categories)
- `tags` (array)
- `difficulty` (`easy`, `medium`, `hard`, or `unknown`)
- `parser_name` (non-empty string)
- `expert_time_estimate_min` (positive integer or null)
- `junior_time_estimate_min` (positive integer or null)

**Validation Rules:**
- Category must be one of predefined categories
- Difficulty must be `easy`, `medium`, `hard`, or `unknown`
- Time estimates must be positive integers or null

### check-dockerfile-references.sh
```bash
./scripts_bash/check-dockerfile-references.sh
```
Validates Dockerfile base image references and dependencies. Exit code 0 on success, 1 on failure.

### check-run-tests-sh-sanity.sh
```bash
./scripts_bash/check-run-tests-sh-sanity.sh
```
Validates run-tests.sh scripts. Exit code 0 on success, 1 on failure.

### check-task-absolute-path.sh
```bash
./scripts_bash/check-task-absolute-path.sh
```
Validates absolute paths in task files. Exit code 0 on success, 1 on failure.

## Testing Scripts

### test-modified-tasks.sh
```bash
./scripts_bash/test-modified-tasks.sh
```
Tests only modified tasks.

### harbor-test-modified-tasks.sh
```bash
./scripts_bash/harbor-test-modified-tasks.sh
```
Tests modified Harbor format tasks.

### consolidate-parallel-runs.sh
```bash
./scripts_bash/consolidate-parallel-runs.sh
```
Aggregates results from parallel test runs.

## Python Scripts

### summarize_runs.py
```bash
uv run python scripts_python/summarize_runs.py
```
Generates: `summary-of-runs-comment.md`, `summary-of-runs.json`

### harbor_summarize_runs.py
```bash
uv run python scripts_python/harbor_summarize_runs.py
```

### review_task_with_claude.py
```bash
uv run python scripts_python/review_task_with_claude.py
```

## External Commands

### Terminal-Bench
```bash
uv run tb run --task-id TASK_ID --agent AGENT
uv run tb tasks interact -t TASK_ID --tasks-dir TASKS_DIR
```

### Docker
```bash
docker build -t IMAGE:TAG PATH
docker-compose up -d
docker run --rm -v $(pwd):/workspace IMAGE:TAG
```

### UV Package Manager
```bash
uv sync
uv add PACKAGE
uv run COMMAND
```

### Git
```bash
git clone REPO_URL
git push origin BRANCH
```
