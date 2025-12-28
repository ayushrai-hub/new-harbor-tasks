# API Reference Documentation

## Overview

The Snorkel Terminal-Bench Tasks system provides a command-line interface (CLI) API through the `snorkel-tb-tasks` and `stb` commands. This document provides detailed API reference for all available endpoints, commands, parameters, and interfaces.

## CLI API Reference

### Primary Commands

#### snorkel-tb-tasks
**Purpose**: Main CLI entry point
**Aliases**: `stb`
**Framework**: Typer CLI framework
**Usage**: 
```bash
uv run snorkel-tb-tasks [COMMAND] [OPTIONS]
uv run stb [COMMAND] [OPTIONS]
```

**Command Structure**:
```
snorkel-tb-tasks/
├── tasks
│   └── create
└── --help
```

### Task Commands

#### tasks create

**Purpose**: Creates a new terminal-based task using the interactive wizard
**Command**: `uv run stb tasks create [OPTIONS]`

**Signature**:
```python
@tasks_app.command()
def create(
    task_id: Annotated[str | None, Argument(help="Task ID (e.g. hello-world).")] = None,
    tasks_dir: Annotated[Path, Option(help="The path in which to create the new task.")] = Path("tasks"),
    instruction: Annotated[str | None, Option(help="Task instruction.")] = None,
    interactive: Annotated[bool | None, Option(help="Whether the solution is interactive.")] = False,
    category: Annotated[str | None, Option(help="Task category.")] = None,
    tags: Annotated[list[str] | None, Option("--tag", "-t", help="Task tags. Can be set multiple times to add multiple tags.")] = [],
    difficulty: Annotated[TaskDifficulty | None, Option(help="Task difficulty.")] = TaskDifficulty.UNKNOWN,
    expert_time_estimate_min: Annotated[int | None, Option(help="Expert time estimate in minutes.")] = None,
    junior_time_estimate_min: Annotated[int | None, Option(help="Junior engineer time estimate in minutes.")] = None,
):
```

**Parameters**:

##### task_id (Optional)
- **Type**: String
- **Argument**: Positional
- **Help**: "Task ID (e.g. hello-world)."
- **Required**: No
- **Default**: None (interactive input)
- **Example**: `my-custom-task`
- **Constraints**: Should be a valid directory name

##### tasks_dir (Optional)
- **Type**: Path
- **Option**: `--tasks-dir`
- **Help**: "The path in which to create the new task."
- **Required**: No
- **Default**: `Path("tasks")`
- **Example**: `--tasks-dir /path/to/tasks`
- **Constraints**: Must be an existing directory

##### instruction (Optional)
- **Type**: String
- **Option**: `--instruction`
- **Help**: "Task instruction."
- **Required**: No
- **Default**: None (interactive input)
- **Example**: `--instruction "Create a file called hello.txt"`
- **Constraints**: Non-empty string describing the task

##### interactive (Optional)
- **Type**: Boolean
- **Option**: `--interactive`
- **Help**: "Whether the solution is interactive."
- **Required**: No
- **Default**: `False`
- **Example**: `--interactive`
- **Usage**: Set to `True` if task requires interactive commands

##### category (Optional)
- **Type**: String
- **Option**: `--category`
- **Help**: "Task category."
- **Required**: No
- **Default**: None (interactive selection)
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

##### tags (Optional)
- **Type**: List[String]
- **Option**: `--tag`, `-t`
- **Help**: "Task tags. Can be set multiple times to add multiple tags."
- **Required**: No
- **Default**: `[]` (empty list)
- **Example**: `--tag file-operations --tag beginner`
- **Constraints**: Each tag should be a descriptive string

##### difficulty (Optional)
- **Type**: TaskDifficulty (Enum)
- **Option**: `--difficulty`
- **Help**: "Task difficulty."
- **Required**: No
- **Default**: `TaskDifficulty.UNKNOWN`
- **Example**: `--difficulty easy`
- **Valid Values**:
  - `TaskDifficulty.EASY`
  - `TaskDifficulty.MEDIUM`
  - `TaskDifficulty.HARD`
  - `TaskDifficulty.UNKNOWN`

##### expert_time_estimate_min (Optional)
- **Type**: Integer
- **Option**: `--expert-time-estimate-min`
- **Help**: "Expert time estimate in minutes."
- **Required**: No
- **Default**: None (interactive input)
- **Example**: `--expert-time-estimate-min 120`
- **Constraints**: Positive integer or None

##### junior_time_estimate_min (Optional)
- **Type**: Integer
- **Option**: `--junior-time-estimate-min`
- **Help**: "Junior engineer time estimate in minutes."
- **Required**: No
- **Default**: None (interactive input)
- **Example**: `--junior-time-estimate-min 60`
- **Constraints**: Positive integer or None

**Usage Examples**:

##### Basic Usage (Interactive)
```bash
uv run stb tasks create
# Prompts for all required information
```

##### Pre-filled Parameters
```bash
uv run stb tasks create my-task \
    --instruction "Create a Python script that prints Hello World" \
    --category software-engineering \
    --difficulty easy \
    --tag beginner --tag python \
    --expert-time-estimate-min 30 \
    --junior-time-estimate-min 60
```

##### Non-interactive with Partial Pre-fill
```bash
uv run stb tasks create --category software-engineering --difficulty medium
# Still prompts for task_id, instruction, and other missing parameters
```

##### Custom Tasks Directory
```bash
uv run stb tasks create --tasks-dir /custom/tasks/path
```

**Return Values**:
- **Success**: Task created successfully, migration to Harbor format completed
- **Failure**: Error message with specific failure reason
- **Exit Code**: 0 for success, 1 for failure

**Error Cases**:

##### Template Directory Missing
```
Error: Template directory /path/to/template-task does not exist
```
**Resolution**: Check repository integrity, re-clone if necessary

##### Tasks Directory Does Not Exist
```
Error: Tasks directory /path/to/tasks does not exist
```
**Resolution**: Create the directory or specify existing directory with `--tasks-dir`

##### Harbor Migration Failure
```
Error creating task in Harbor: [specific error]
```
**Resolution**: Check Harbor dependency installation, network connectivity

##### Permission Denied
```
Error: Permission denied while creating task files
```
**Resolution**: Check directory permissions, ensure write access

### Help and Information Commands

#### --help
**Purpose**: Display help information
**Usage**:
```bash
uv run stb --help
uv run stb tasks create --help
```

**Help Output Structure**:
```
Usage: stb [OPTIONS] COMMAND [ARGS]...

Options:
  --install-completion  Install completion for the current shell.
  --show-completion     Show completion for the current shell, to copy it or customize the installation.
  --help                Show this message and exit.

Commands:
  tasks
    create  Starts an interactive wizard to create a new task.
```

#### Command-specific Help
**tasks create --help**:
```
Usage: stb tasks create [OPTIONS] [TASK_ID]

  Starts an interactive wizard to create a new task.

Arguments:
  [TASK_ID]  Task ID (e.g. hello-world). [default: None]

Options:
  --tasks-dir PATH               The path in which to create the new task.
                                 [default: tasks]
  --instruction TEXT             Task instruction. [default: None]
  --interactive / --no-interactive
                                 Whether the solution is interactive. [default: False]
  --category TEXT                Task category. [default: None]
  --tag, -t TEXT                 Task tags. Can be set multiple times to add
                                 multiple tags. [default: None]
  --difficulty [easy|medium|hard|unknown]
                                 Task difficulty. [default: unknown]
  --expert-time-estimate-min INT
                                 Expert time estimate in minutes. [default: None]
  --junior-time-estimate-min INT
                                 Junior engineer time estimate in minutes. [default: None]
  --help                         Show this message and exit.
```

## Internal API Reference

### SnorkelWizard Class

**Module**: `src/snorkel_tb_tasks/wizard.py`
**Base Class**: `terminal_bench.cli.wizard.Wizard`

#### Constructor
```python
def __init__(
    self,
    tasks_dir: Path,
    task_id: str | None = None,
    instruction: str | None = None,
    interactive: bool | None = None,
    name: str | None = None,
    email: str | None = None,
    category: str | None = None,
    tags: list[str] | None = None,
    difficulty: str | None = None,
    expert_time_estimate_min: int | None = None,
    junior_time_estimate_min: int | None = None,
):
```

**Parameters**:
- `tasks_dir`: Path to tasks directory (required)
- `task_id`: Task identifier (optional)
- `instruction`: Task description (optional)
- `interactive`: Whether task requires interactive commands (optional)
- `name`: Author name (optional, defaults to "anonymous")
- `email`: Author email (optional, defaults to "anonymous")
- `category`: Task category (optional)
- `tags`: List of task tags (optional)
- `difficulty`: Task difficulty level (optional)
- `expert_time_estimate_min`: Expert time estimate in minutes (optional)
- `junior_time_estimate_min`: Junior engineer time estimate in minutes (optional)

#### Methods

##### run()
**Purpose**: Execute the task creation wizard
**Signature**: `def run(self) -> None`
**Process**:
1. Load wizard configuration
2. Collect missing metadata via interactive prompts
3. Generate task structure from templates
4. Validate generated task
5. Update configuration with user preferences

##### _show_welcome(color: str) -> None
**Purpose**: Display welcome screen with Snorkel branding
**Parameters**: `color` - Text color for terminal output

##### _get_category(color: str) -> None
**Purpose**: Display category selection interface and collect user choice
**Parameters**: `color` - Text color for terminal output
**Process**:
1. Display category list with descriptions
2. Accept user selection
3. Validate selection
4. Store selected category

#### Class Variables

##### _TEMPLATE_DIR
**Type**: Path
**Value**: `Path(__file__).parent.parent.parent / "template-task"`
**Purpose**: Template directory for task generation

##### CATEGORIES
**Type**: List[Dict[str, str]]
**Purpose**: Predefined task categories with descriptions
**Structure**:
```python
[
    {
        "category": "system-administration",
        "name": "System/Environment Setup & Configuration",
        "description": "Tasks involving OS-level configuration..."
    },
    # ... additional categories
]
```

### Task Creation Process API

#### Template Processing
**Module**: `src/snorkel_tb_tasks/wizard.py`
**Process**:
1. **Directory Copy**: Copy template directory to target location
2. **Variable Substitution**: Replace template variables with user data
3. **File Generation**: Create required files with populated content
4. **Structure Validation**: Ensure all required files present

#### Harbor Migration API
**Module**: `src/snorkel_tb_tasks/tasks.py`
**Function**: `migrate()`
**Signature**:
```python
from harbor.cli.tasks import migrate

migrate(
    input_path: Path,
    output_path: Path
) -> None
```

**Parameters**:
- `input_path`: Source path in Snorkel format (e.g., `tasks/{task_id}`)
- `output_path`: Destination path in Harbor format (e.g., `harbor_tasks`)

**Process**:
1. Convert YAML metadata to TOML format
2. Restructure directories for Harbor compatibility
3. Validate migrated task structure
4. Handle migration errors gracefully

### Validation API

#### Field Validation
**Module**: `scripts_bash/validate-task-fields.sh`
**Purpose**: Validate task.yaml files for required fields and formats

**Required Fields**:
```bash
REQUIRED_FIELDS=(
    "instruction"
    "author_name"
    "author_email"
    "category"
    "tags"
    "difficulty"
    "parser_name"
    "expert_time_estimate_min"
    "junior_time_estimate_min"
)
```

**Validation Rules**:
- **Category**: Must be one of predefined categories
- **Difficulty**: Must be `easy`, `medium`, `hard`, or `unknown`
- **Time Estimates**: Must be positive numbers or null
- **Tags**: Must be a list of strings

#### Usage
```bash
# Validate all tasks
./scripts_bash/validate-task-fields.sh

# Validate specific task
./scripts_bash/validate-task-fields.sh tasks/my-task/task.yaml
```

### Configuration API

#### Wizard Configuration
**File**: `~/.cache/terminal-bench/wizard.json`
**Format**: JSON
**Structure**:
```json
{
    "skip_terminal_bench_overview": true,
    "last_category": "software-engineering",
    "default_difficulty": "medium",
    "author_name": "anonymous",
    "author_email": "anonymous",
    "preferred_tags": [],
    "expert_time_estimate_min": 120,
    "junior_time_estimate_min": 60,
    "wizard_version": "1.0"
}
```

**Loading Configuration**:
```python
if self._WIZARD_CONFIG.exists():
    self._wizard_config = WizardConfig.model_validate_json(
        self._WIZARD_CONFIG.read_text()
    )
else:
    self._wizard_config = WizardConfig()
```

**Saving Configuration**:
```python
# Configuration is automatically saved after successful task creation
# User preferences are stored for future sessions
```

## Integration APIs

### Terminal-Bench Integration

#### Wizard Base Class
**Module**: `terminal_bench.cli.wizard`
**Class**: `Wizard`
**Purpose**: Base wizard implementation for task creation

**Key Features**:
- Interactive UI components
- Color output support
- Input validation
- Configuration management

#### Task Difficulty Enum
**Module**: `terminal_bench.handlers.trial_handler`
**Enum**: `TaskDifficulty`
**Values**:
- `EASY`
- `MEDIUM`
- `HARD`
- `UNKNOWN`

### Harbor Integration

#### Migration API
**Module**: `harbor.cli.tasks`
**Function**: `migrate()`
**Purpose**: Convert tasks between Snorkel and Harbor formats

**Input Format**: Snorkel task structure
```
tasks/{task_id}/
├── task.yaml
├── Dockerfile
├── docker-compose.yaml
├── run-tests.sh
├── solution.sh
└── tests/
    └── test_outputs.py
```

**Output Format**: Harbor task structure
```
harbor_tasks/{task_id}/
├── task.toml
├── environment/
│   └── Dockerfile
├── instruction.md
├── solution/
│   └── solve.sh
└── tests/
    ├── test_outputs.py
    └── test.sh
```

### External Dependencies

#### Typer CLI Framework
**Purpose**: Command-line interface framework
**Version**: `>=0.16.0`
**Key Features**:
- Type hint-based parameter parsing
- Automatic help generation
- Nested command structures
- Error handling and validation

#### UV Package Manager
**Purpose**: Fast Python package management
**Usage**: `uv run <command>` for executing with project dependencies
**Integration**: Used for running CLI commands with proper environment

## Rate Limits and Constraints

### CLI Command Rate Limits
**Current Implementation**: No explicit rate limiting
**Recommendation**: Implement rate limiting for production use
**Considerations**:
- Task creation should not be overly frequent
- Harbor migration may have external rate limits
- File system operations should be reasonable

### File System Constraints
**Task Directory**: Must be existing directory with write permissions
**Template Directory**: Must exist and be readable
**Wizard Configuration**: Must be writable for user preferences

### Input Constraints
**Task ID**: Must be valid directory name (no special characters)
**Category**: Must be one of predefined values
**Difficulty**: Must be enum value
**Time Estimates**: Must be positive integers
**Tags**: Must be list of strings

### Network Constraints
**Harbor Migration**: Requires network connectivity to external service
**Package Downloads**: Requires internet access for UV package management
**Git Operations**: Requires network access for repository operations

This comprehensive API reference provides detailed information for all interfaces, commands, and integration points in the Snorkel Terminal-Bench Tasks system.
