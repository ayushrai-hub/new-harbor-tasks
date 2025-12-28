# Modules Documentation

## Overview

This document provides a comprehensive module-by-module explanation of the Snorkel Terminal-Bench Tasks codebase. Each module's responsibilities, inputs, outputs, side effects, and interdependencies are detailed to enable safe modification and maintenance.

## Core Application Modules

### `snorkel_tb_tasks.main`

**File**: `src/snorkel_tb_tasks/main.py`
**Purpose**: CLI entry point and application initialization
**Framework**: Typer CLI framework
**Responsibility**: Command routing and application setup

#### Internal Responsibilities
- Initialize main Typer application
- Configure CLI help and completion
- Register subcommands and command groups
- Provide unified CLI entry point for both `snorkel-tb-tasks` and `stb` commands

#### Inputs
- **Command-line arguments**: Parsed by Typer framework
- **User options**: Help flags, completion commands
- **Environment variables**: Standard OS environment

#### Outputs
- **CLI interface**: Interactive command-line interface
- **Help text**: Auto-generated help and usage information
- **Command routing**: Delegates to appropriate subcommand handlers

#### Side Effects
- **No direct file system access**
- **No network operations**
- **No configuration file modification**
- **Pure CLI interface layer**

#### Interdependencies
- **Depends on**: `snorkel_tb_tasks.tasks` for task command registration
- **Used by**: UV package manager for CLI script generation
- **Integration**: Base framework for all CLI operations

#### Public Interface
```python
# Main application instance
app = Typer(no_args_is_help=True)

# Subcommand registration
app.add_typer(tasks_app, name="tasks")

# CLI script registration (from pyproject.toml)
snorkel-tb-tasks = "snorkel_tb_tasks.main:app"
stb = "snorkel_tb_tasks.main:app"
```

### `snorkel_tb_tasks.tasks`

**File**: `src/snorkel_tb_tasks/tasks.py`
**Purpose**: Task creation command implementation and orchestration
**Framework**: Typer command decorators
**Responsibility**: Task creation workflow and command handling

#### Internal Responsibilities
- Define `tasks create` CLI command
- Validate command-line parameters
- Orchestrate SnorkelWizard execution
- Handle Harbor migration integration
- Provide parameter defaults and validation
- Error handling and user feedback

#### Inputs
- **Command parameters**: task_id, instruction, category, difficulty, tags, etc.
- **Wizard configuration**: User preferences and defaults
- **Template directory**: Source template for task generation
- **Tasks directory**: Target directory for task creation

#### Outputs
- **Generated task structure**: Complete task directory with all files
- **Harbor migration**: Converted task in Harbor format
- **Console output**: Success/error messages and progress feedback
- **Updated configuration**: User preferences saved for future use

#### Side Effects
- **File system operations**: Creates task directories and files
- **Directory modifications**: Writes to tasks/ and harbor_tasks/ directories
- **Configuration updates**: Modifies wizard configuration file
- **External process calls**: Invokes Harbor migration functionality

#### Interdependencies
- **Depends on**: 
  - `snorkel_tb_tasks.wizard` for task creation logic
  - `terminal_bench.handlers.trial_handler` for TaskDifficulty enum
  - `harbor.cli.tasks` for migration functionality
- **Used by**: `snorkel_tb_tasks.main` for CLI command registration
- **Integration**: Orchestrates the complete task creation pipeline

#### Public Interface
```python
@tasks_app.command()
def create(
    task_id: Annotated[str | None, Argument(...)] = None,
    tasks_dir: Annotated[Path, Option(...)] = Path("tasks"),
    instruction: Annotated[str | None, Option(...)] = None,
    interactive: Annotated[bool | None, Option(...)] = False,
    category: Annotated[str | None, Option(...)] = None,
    tags: Annotated[list[str] | None, Option(...)] = [],
    difficulty: Annotated[TaskDifficulty | None, Option(...)] = TaskDifficulty.UNKNOWN,
    expert_time_estimate_min: Annotated[int | None, Option(...)] = None,
    junior_time_estimate_min: Annotated[int | None, Option(...)] = None,
):
```

#### Key Methods
- **`create()`**: Main command handler that orchestrates task creation
- **Parameter validation**: Type checking and constraint enforcement
- **Wizard orchestration**: Coordinates with SnorkelWizard for interactive collection
- **Migration handling**: Integrates Harbor migration with error handling

### `snorkel_tb_tasks.wizard`

**File**: `src/snorkel_tb_tasks/wizard.py`
**Purpose**: Interactive task creation wizard implementation
**Framework**: Terminal-Bench wizard base class
**Responsibility**: User interaction, metadata collection, template processing

#### Internal Responsibilities
- Implement interactive task creation wizard
- Collect task metadata through guided prompts
- Process templates and generate task files
- Manage wizard configuration and state
- Provide user interface and input validation
- Category selection and difficulty assessment

#### Inputs
- **User responses**: Interactive input from command line
- **Template files**: Read-only source templates from template-task/
- **Wizard configuration**: User preferences and saved state
- **Command parameters**: Pre-filled values from CLI

#### Outputs
- **Generated task structure**: Complete task directory with populated files
- **Task metadata**: YAML file with all task information
- **Template files**: Copied and customized from template directory
- **Updated configuration**: User preferences saved for future sessions

#### Side Effects
- **File system modifications**: Creates task directory structure
- **File content generation**: Writes populated template files
- **Configuration updates**: Modifies wizard preferences
- **Directory creation**: Creates tasks/ subdirectories

#### Interdependencies
- **Depends on**: 
  - `terminal_bench.cli.wizard` for base wizard functionality
  - `template-task/` directory for source templates
- **Used by**: `snorkel_tb_tasks.tasks` for task creation execution
- **Integration**: Core logic for converting user input to task structure

#### Class Structure

##### `SnorkelWizard`
**Base Class**: `terminal_bench.cli.wizard.Wizard`
**Key Attributes**:
- `_TEMPLATE_DIR`: Path to template directory
- `_task_id`: Generated or provided task identifier
- `_instruction`: Task description
- `_category`: Selected task category
- `_difficulty`: Task difficulty level
- `_tags`: List of task tags
- `_wizard_config`: User preferences and configuration

**Key Methods**:
- **`__init__()`**: Initialize wizard with parameters and configuration
- **`run()`**: Execute complete wizard workflow
- **`_show_welcome()`**: Display welcome screen
- **`_get_category()`**: Handle category selection interface
- Template processing and file generation methods

##### `CATEGORIES`
**Type**: List[Dict[str, str]]
**Purpose**: Predefined task categories with descriptions
**Structure**:
```python
CATEGORIES = [
    {
        "category": "system-administration",
        "name": "System/Environment Setup & Configuration",
        "description": "Tasks involving OS-level configuration..."
    },
    # ... 8 additional categories
]
```

#### Template Processing Logic
1. **Directory copying**: Copy template-task/ to target location
2. **Variable substitution**: Replace template placeholders with user data
3. **File validation**: Ensure all required files are present
4. **Content generation**: Create task.yaml with metadata
5. **Structure verification**: Validate generated task completeness

## Configuration and Support Modules

### `snorkel_tb_tasks.__init__`

**File**: `src/snorkel_tb_tasks/__init__.py`
**Purpose**: Package initialization and exports
**Responsibility**: Module-level imports and package structure

#### Internal Responsibilities
- Define package namespace
- Import and expose public APIs
- Set package-level metadata
- Enable clean imports

#### Inputs
- **Package installation**: Standard Python package mechanisms
- **Import statements**: User code importing the package

#### Outputs
- **Public API surface**: Clean module interface
- **Package structure**: Organized namespace for users

#### Side Effects
- **No direct operations**
- **Pure configuration module**

#### Interdependencies
- **Used by**: External code importing the package
- **Depends on**: All core modules for public API exposure

## External Dependencies (Integration Points)

### Terminal-Bench Framework Integration

#### `terminal_bench.cli.wizard.Wizard`
**Purpose**: Base wizard class providing core functionality
**Responsibilities**:
- Interactive UI components
- Color output support
- Input validation and sanitization
- Configuration management
- Base wizard lifecycle management

#### `terminal_bench.handlers.trial_handler.TaskDifficulty`
**Purpose**: Enumerated difficulty levels
**Values**: `EASY`, `MEDIUM`, `HARD`, `UNKNOWN`
**Used in**: CLI parameter validation and task metadata

### Harbor Integration

#### `harbor.cli.tasks.migrate`
**Purpose**: Task format conversion between Snorkel and Harbor
**Input**: Snorkel task structure (`tasks/{task_id}/`)
**Output**: Harbor task structure (`harbor_tasks/{task_id}/`)
**Functionality**:
- YAML to TOML format conversion
- Directory structure transformation
- Metadata restructuring
- Validation of migrated tasks

### Typer Framework Integration

#### `typer.Typer`
**Purpose**: CLI application framework
**Responsibilities**:
- Command parsing and routing
- Help text generation
- Parameter validation
- Error handling and user feedback

#### `typer.Argument` and `typer.Option`
**Purpose**: CLI parameter definitions
**Functionality**:
- Type validation
- Help text generation
- Default value handling
- Parameter constraints

## Task Template System

### Template Directory Structure

**Location**: `template-task/`
**Purpose**: Source templates for task generation
**Structure**:
```
template-task/
├── Dockerfile                    # Base execution environment
├── docker-compose.yaml          # Additional services
├── run-tests.sh                 # Test execution script
├── solution.sh                  # Reference solution template
├── solution.yaml               # Interactive solution template
└── tests/
    └── test_outputs.py         # Pytest test template
```

### Template Processing Pipeline

#### Template Variables
**Source**: User input from wizard or CLI parameters
**Targets**: Template files and generated task metadata
**Variables**:
- `{{task_id}}`: Task identifier
- `{{instruction}}`: Task description
- `{{author_name}}`: Author name (defaults to "anonymous")
- `{{author_email}}`: Author email (defaults to "anonymous")
- `{{category}}`: Selected category
- `{{tags}}`: List of tags
- `{{difficulty}}`: Difficulty level
- `{{time_estimates}}`: Expert and junior time requirements

#### File Generation Process
1. **Directory copy**: Copy template directory to target location
2. **Variable substitution**: Replace placeholders with user data
3. **Content validation**: Ensure generated content is valid
4. **Structure verification**: Confirm all required files present
5. **Metadata creation**: Generate task.yaml with complete metadata

## Task Examples and References

### Example Task: Hello World
**Location**: `tasks/hello-world/`
**Purpose**: Basic task example demonstrating structure
**Components**:
- `task.yaml`: Task metadata
- `Dockerfile`: Execution environment
- `solution.sh`: Reference solution
- `tests/test_outputs.py`: Validation tests

### Annotated Example: Vim Golf
**Location**: `annotated_tasks/vim-golf/`
**Purpose**: Fully documented task with comprehensive examples
**Components**:
- `README.md`: Detailed task documentation
- `challenge.txt`: Task-specific data
- Custom execution environment
- Comprehensive test suite

### Harbor Format Example
**Location**: `harbor_tasks/hello-world/`
**Purpose**: Harbor-compatible task structure
**Components**:
- `task.toml`: TOML metadata format
- `instruction.md`: Separated instructions
- `environment/`: Execution environment
- `solution/`: Solution directory

## Inter-module Dependencies

### Dependency Graph

```
main.py
├── tasks.py
│   ├── wizard.py
│   │   ├── template-task/ (file system)
│   │   └── terminal-bench framework
│   └── harbor.cli.tasks (external)
└── typer framework

tasks.py
├── wizard.py
├── terminal_bench.handlers.trial_handler
└── harbor.cli.tasks

wizard.py
├── terminal_bench.cli.wizard (base class)
├── template-task/ (read-only source)
└── ~/.cache/terminal-bench/wizard.json (read/write)
```

### Data Flow Dependencies

#### Input Data Flow
1. **CLI parameters** → `tasks.create()` → `SnorkelWizard.__init__()`
2. **User responses** → `SnorkelWizard.run()` → Template processing
3. **Template files** → File generation → Task structure creation

#### Output Data Flow
1. **Generated task** → Harbor migration → `harbor_tasks/`
2. **User preferences** → Wizard configuration → `~/.cache/terminal-bench/`
3. **Console output** → User feedback → Success/failure reporting

## Modification Guidelines

### Safe Modification Points

#### Low Risk Changes
- **Help text updates**: Modify help strings in parameter definitions
- **Default value changes**: Adjust parameter defaults
- **Category descriptions**: Update CATEGORIES list descriptions
- **Configuration schema**: Add non-breaking configuration options

#### Medium Risk Changes
- **Template modifications**: Changes to template files
- **Parameter addition**: New CLI parameters with defaults
- **Validation rule updates**: Stricter input validation
- **Output format changes**: Modifications to generated file structure

#### High Risk Changes
- **Core workflow changes**: Modifications to wizard execution flow
- **Template variable changes**: Changes to template processing logic
- **External API changes**: Modifications to Harbor or Terminal-Bench integration
- **Configuration schema breaks**: Changes that break existing configurations

### Dependency Management

#### Adding New Dependencies
1. **Update pyproject.toml**: Add to dependencies section
2. **Update uv.lock**: Regenerate lock file
3. **Test integration**: Ensure new dependency works with existing code
4. **Update documentation**: Document new dependency usage

#### Removing Dependencies
1. **Audit usage**: Find all references to dependency
2. **Replace functionality**: Implement alternative or remove feature
3. **Test thoroughly**: Ensure removal doesn't break functionality
4. **Update documentation**: Remove dependency references

### Testing Considerations

#### Unit Testing
- **Mock external dependencies**: Harbor, Terminal-Bench
- **Test template processing**: Verify file generation
- **Test parameter validation**: Ensure CLI validation works
- **Test configuration handling**: Verify wizard config operations

#### Integration Testing
- **End-to-end task creation**: Full wizard execution
- **Harbor migration**: Test format conversion
- **CLI command testing**: Verify all command variants
- **Error handling**: Test failure scenarios

This module documentation provides the detailed understanding needed for safe modification and maintenance of the Snorkel Terminal-Bench Tasks system.
