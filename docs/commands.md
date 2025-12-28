# Commands Documentation

## Overview

This document provides comprehensive reference for all CLI commands, scripts, Makefiles, npm scripts, and task runners available in the Snorkel Terminal-Bench Tasks system. Each command includes usage instructions, expected output, and failure cases.

## Primary CLI Commands

### snorkel-tb-tasks / stb

**Primary Commands**: `snorkel-tb-tasks` and `stb` (aliases)
**Framework**: Typer CLI framework
**Purpose**: Main entry point for all CLI operations

**Basic Usage**:
```bash
uv run snorkel-tb-tasks [COMMAND] [OPTIONS]
uv run stb [COMMAND] [OPTIONS]
```

**Available Commands**:
- `tasks create` - Create new terminal-based tasks

### tasks create

**Purpose**: Create a new terminal-based task using interactive wizard
**Usage**: `uv run stb tasks create [OPTIONS]`

**Command Variants**:

#### Interactive Mode (Default)
```bash
uv run stb tasks create
```
**Expected Output**:
```
#####################################################################
#  _____                   _             _     ______________       #
# |_   _|__ _ __ _ __ ___ (_)_ __   __ _| |   ||            ||      #
#   | |/ _ \ '__| '_ ` _ \| | '_ \ / _` | |   || >          ||      #
#   | |  __/ |  | | | | | | | | | | (_| | |   ||            ||      #
#   |_|\___|_|  |_| |_| |_|_|_| |_|\__,_|_|   ||____________||      #
#   ____                  _                   |______________|      #
#  | __ )  ___ _ __   ___| |__                 \\############\\     #
#  |  _ \ / _ \ '_ \ / __| '_ \                 \\############\\    #
#  | |_) |  __/ | | | (__| | | |                 \      ____    \   #
#  |____/ \___|_| |_|\___|_| |_|                  \_____\___\____\  #
#                                                                   #
#####################################################################
=== Snorkel Terminal-Bench Tasks ===
This wizard will help you create a new task for the Snorkel Terminal-Bench Tasks project.

Task ID: [user input]
```

#### Non-Interactive with Full Parameters
```bash
uv run stb tasks create my-task \
    --instruction "Create a Python script that prints Hello World" \
    --category software-engineering \
    --difficulty easy \
    --tag beginner --tag python \
    --expert-time-estimate-min 30 \
    --junior-time-estimate-min 60
```
**Expected Output**:
```
Task created successfully
```
**Success Indicators**:
- Task directory created in `tasks/my-task/`
- Harbor format created in `harbor_tasks/my-task/`
- No error messages

#### Partial Parameters (Hybrid Mode)
```bash
uv run stb tasks create --category software-engineering --difficulty easy
```
**Expected Output**:
- Wizard prompts for missing parameters (task_id, instruction, etc.)
- Pre-fills category and difficulty from command line

### Command Parameters Reference

#### task_id
- **Type**: Positional argument
- **Required**: No (prompts if missing)
- **Example**: `my-custom-task`
- **Validation**: Must be valid directory name

#### --tasks-dir
- **Type**: Path option
- **Default**: `tasks`
- **Example**: `--tasks-dir /custom/path`
- **Validation**: Must be existing directory

#### --instruction
- **Type**: String option
- **Required**: No (prompts if missing)
- **Example**: `--instruction "Create a file called hello.txt"`
- **Validation**: Non-empty string

#### --interactive / --no-interactive
- **Type**: Boolean flag
- **Default**: `--no-interactive` (False)
- **Usage**: `--interactive` for tasks requiring interactive commands

#### --category
- **Type**: String option
- **Required**: No (prompts if missing)
- **Example**: `--category software-engineering`
- **Valid Values**:
  - `system-administration`
  - `build-and-dependency-management`
  - `data-processing`
  - `games`
  - `software-engineering`
  - `machine-learning`
  - `debugging`
  - `security`
  - `scientific-computing`

#### --tag, -t
- **Type**: List option
- **Required**: No
- **Example**: `--tag file-operations --tag beginner`
- **Usage**: Can be specified multiple times

#### --difficulty
- **Type**: Enum option
- **Default**: `unknown`
- **Example**: `--difficulty easy`
- **Valid Values**: `easy`, `medium`, `hard`, `unknown`

#### --expert-time-estimate-min
- **Type**: Integer option
- **Required**: No
- **Example**: `--expert-time-estimate-min 120`
- **Validation**: Positive integer

#### --junior-time-estimate-min
- **Type**: Integer option
- **Required**: No
- **Example**: `--junior-time-estimate-min 60`
- **Validation**: Positive integer

## Validation Scripts

### validate-task-fields.sh

**Purpose**: Validate task.yaml files for required fields and formats
**Usage**: `./scripts_bash/validate-task-fields.sh [task.yaml files]`

#### Basic Usage
```bash
# Validate all tasks
./scripts_bash/validate-task-fields.sh

# Validate specific task
./scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml

# Validate multiple tasks
./scripts_bash/validate-task-fields.sh task1.yaml task2.yaml
```

**Expected Output (Success)**:
```
✅ All task.yaml files contain the required fields with valid values
```

**Expected Output (Failure)**:
```
❌ Error: tasks/my-task/task.yaml is missing required field: instruction
❌ Error: tasks/my-task/task.yaml has invalid category: invalid-category
Some task.yaml files are missing required fields or have invalid values
```

**Exit Codes**:
- `0`: All validations passed
- `1`: One or more validations failed

**Required Fields Validated**:
- `instruction`
- `author_name`
- `author_email`
- `category`
- `tags`
- `difficulty`
- `parser_name`
- `expert_time_estimate_min`
- `junior_time_estimate_min`

**Validation Rules**:
- **Category**: Must be one of predefined categories
- **Difficulty**: Must be `easy`, `medium`, `hard`, or `unknown`
- **Time Estimates**: Must be positive numbers or null

### check-dockerfile-references.sh

**Purpose**: Validate Dockerfile references and dependencies
**Usage**: `./scripts_bash/check-dockerfile-references.sh`

**Expected Output (Success)**:
```
✅ All Dockerfile references are valid
```

**Expected Output (Failure)**:
```
❌ Error: Invalid base image reference in tasks/my-task/Dockerfile
```

### check-run-tests-sh-sanity.sh

**Purpose**: Validate run-tests.sh scripts for sanity
**Usage**: `./scripts_bash/check-run-tests-sh-sanity.sh`

**Expected Output (Success)**:
```
✅ All run-tests.sh scripts are valid
```

**Expected Output (Failure)**:
```
❌ Error: Missing pytest installation in tasks/my-task/run-tests.sh
```

### check-task-absolute-path.sh

**Purpose**: Verify absolute paths are used correctly
**Usage**: `./scripts_bash/check-task-absolute-path.sh`

**Expected Output (Success)**:
```
✅ All paths are absolute and valid
```

**Expected Output (Failure)**:
```
❌ Error: Relative path found in tasks/my-task/Dockerfile
```

## Testing and Validation Commands

### test-modified-tasks.sh

**Purpose**: Test only modified tasks to speed up validation
**Usage**: `./scripts_bash/test-modified-tasks.sh`

**Expected Output**:
```
Testing modified tasks...
✅ tasks/my-task/task.yaml - Validation passed
✅ tasks/my-task/tests/test_outputs.py - Tests passed
```

### harbor-test-modified-tasks.sh

**Purpose**: Test modified tasks in Harbor format
**Usage**: `./scripts_bash/harbor-test-modified-tasks.sh`

**Expected Output**:
```
Testing modified Harbor tasks...
✅ harbor_tasks/my-task/task.toml - Validation passed
```

### consolidate-parallel-runs.sh

**Purpose**: Aggregate results from parallel test runs
**Usage**: `./scripts_bash/consolidate-parallel-runs.sh`

**Expected Output**:
```
Consolidated results:
- Total tasks tested: 10
- Passed: 8
- Failed: 2
```

## Python Automation Scripts

### summarize_runs.py

**Purpose**: Process and summarize test run results
**Usage**: `uv run python scripts_python/summarize_runs.py`

**Expected Output**:
```
Reading results from runs/github-action-*/results.json for task hello-world with agent oracle
Task results for task hello-world with agent oracle: [...]
## Summary of Runs for "hello-world"
### Difficulty: easy
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| oracle | 10 | 10 | 0 | 0 | 1.0 |
```

**Generated Files**:
- `summary-of-runs-comment.md` - Markdown summary for PR comments
- `summary-of-runs.json` - Structured data output

### harbor_summarize_runs.py

**Purpose**: Summarize Harbor task run results
**Usage**: `uv run python scripts_python/harbor_summarize_runs.py`

**Expected Output**: Similar to summarize_runs.py but for Harbor format tasks

### review_task_with_claude.py

**Purpose**: Automated task review using Claude
**Usage**: `uv run python scripts_python/review_task_with_claude.py`

**Expected Output**:
```
Reviewing task: my-task
✅ Task structure validation passed
⚠️  Recommendation: Consider adding more test cases
```

## Docker and Environment Commands

### docker build

**Purpose**: Build task execution environment
**Usage**: `cd tasks/my-task && docker build -t my-task:latest .`

**Expected Output**:
```
Step 1/5 : FROM ghcr.io/laude-institute/t-bench/python-3-13:20250620
Successfully built abc123def456
Successfully tagged my-task:latest
```

### docker-compose up

**Purpose**: Start additional services for complex tasks
**Usage**: `cd tasks/my-task && docker-compose up -d`

**Expected Output**:
```
Creating network "my-task_default" with the default driver
Creating my-task_app_1 ... done
```

### docker run

**Purpose**: Execute task in container
**Usage**: `docker run --rm -v $(pwd):/workspace my-task:latest`

## UV Package Manager Commands

### uv sync

**Purpose**: Install project dependencies
**Usage**: `uv sync`

**Expected Output**:
```
Using Python 3.12.0
Creating virtual environment using .venv
Installed 15 packages in 2.34ms
```

### uv add

**Purpose**: Add new dependencies
**Usage**: `uv add package-name`

**Expected Output**:
```
Added package-name==1.0.0 to dependencies
```

### uv run

**Purpose**: Execute commands in project environment
**Usage**: `uv run command-name`

**Expected Output**: Command output with proper environment

## Git Commands

### git clone

**Purpose**: Clone repository
**Usage**: `git clone git@github.com:snorkel-ai/snorkel-tb-tasks.git`

**Expected Output**:
```
Cloning into 'snorkel-tb-tasks'...
remote: Enumerating objects: 100, done.
remote: Counting objects: 100% (100/100), done.
remote: Compressing objects: 100% (50/50), done.
remote: Total 100 (delta 20), reused 0 (delta 0), pack-reused 0
Receiving objects: 100% (100/100), 15.00 KiB | 2.50 MiB/s, done.
Resolving deltas: 100% (20/20), done.
```

### git push

**Purpose**: Push changes to repository
**Usage**: `git push origin main`

**Expected Output**:
```
Enumerating objects: 10, done.
Counting objects: 100% (10/10), done.
Delta compression using up to 8 threads
Compressing objects: 100% (5/5), done.
Writing objects: 100% (5/5), 512 bytes | 512.00 KiB/s, done.
Total 5 (delta 2), reused 0 (delta 0), pack-reused 0
To github.com:snorkel-ai/snorkel-tb-tasks.git
   abc1234..def5678  main -> main
```

## Terminal-Bench Commands

### tb run

**Purpose**: Run tasks with specified agent
**Usage**: `uv run tb run --task-id hello-world --agent oracle`

**Expected Output**:
```
Running task hello-world with agent oracle
✅ Task completed successfully
```

### tb tasks interact

**Purpose**: Interactive task execution
**Usage**: `uv run tb tasks interact -t hello-world --tasks-dir tasks`

## Failure Cases and Troubleshooting

### Common CLI Failures

#### Command Not Found
**Error**: `command not found: stb`
**Causes**: 
- UV not installed or not in PATH
- Dependencies not installed
**Resolution**:
```bash
# Check UV installation
uv --version

# Reinstall dependencies
uv sync

# Use full command path
uv run stb --help
```

#### Template Directory Missing
**Error**: `Template directory /path/to/template-task does not exist`
**Causes**: 
- Repository not properly cloned
- Template directory deleted
**Resolution**:
```bash
# Verify template directory exists
ls -la template-task/

# Re-clone repository if necessary
git pull origin main
```

#### Harbor Migration Failure
**Error**: `Error creating task in Harbor: [specific error]`
**Causes**: 
- Harbor dependency not installed
- Network connectivity issues
**Resolution**:
```bash
# Check Harbor installation
uv run python -c "import harbor; print('OK')"

# Retry task creation
uv run stb tasks create my-task --instruction "Test task"
```

#### Permission Denied
**Error**: `Permission denied while creating task files`
**Causes**: 
- Insufficient directory permissions
- Read-only file system
**Resolution**:
```bash
# Fix directory permissions
chmod -R 755 /path/to/tasks

# Check disk space
df -h

# Verify write access
touch /path/to/tasks/test.txt
rm /path/to/tasks/test.txt
```

### Validation Script Failures

#### Missing Required Fields
**Error**: `❌ Error: task.yaml is missing required field: instruction`
**Resolution**: Add missing field to task.yaml file

#### Invalid Category
**Error**: `❌ Error: task.yaml has invalid category: invalid-category`
**Resolution**: Use one of the predefined categories

#### Invalid Difficulty
**Error**: `❌ Error: task.yaml has invalid difficulty: super-hard`
**Resolution**: Use `easy`, `medium`, `hard`, or `unknown`

#### Time Estimate Validation
**Error**: `❌ Error: task.yaml has invalid expert_time_estimate_min: -5`
**Resolution**: Use positive numbers or null

### Docker Failures

#### Docker Daemon Not Running
**Error**: `Cannot connect to the Docker daemon`
**Resolution**:
```bash
# Start Docker daemon
sudo systemctl start docker

# Check Docker status
sudo systemctl status docker

# Add user to docker group
sudo usermod -aG docker $USER
```

#### Image Build Failure
**Error**: `ERROR: failed to solve: failed to build`
**Resolution**:
```bash
# Check Dockerfile syntax
cat tasks/my-task/Dockerfile

# Verify base image exists
docker pull ghcr.io/laude-institute/t-bench/python-3-13:20250620

# Build with verbose output
docker build --progress=plain -t my-task:latest tasks/my-task/
```

## Command Aliases and Shortcuts

### CLI Aliases
- `stb` = `snorkel-tb-tasks`
- Both commands are registered in pyproject.toml

### Script Shortcuts
All scripts can be made executable and called directly:
```bash
chmod +x scripts_bash/*.sh
./validate-task-fields.sh  # Instead of bash scripts_bash/validate-task-fields.sh
```

### UV Command Patterns
```bash
# Instead of typing full path
uv run stb tasks create

# Create alias for convenience
alias stb="uv run stb"
stb tasks create  # Now works without uv run prefix
```

This comprehensive commands documentation ensures users can effectively use all available tools and troubleshoot common issues in the Snorkel Terminal-Bench Tasks system.
