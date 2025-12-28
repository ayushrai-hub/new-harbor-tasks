# System Architecture Documentation

## Detailed System Architecture

### Overview

The Snorkel Terminal-Bench Tasks system follows a layered architecture pattern designed for modularity, testability, and extensibility. The architecture separates concerns between CLI interface, task wizard logic, template processing, and external integrations.

### Core Architecture Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                    Presentation Layer                           │
│                  (CLI Interface & User Interaction)            │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Application Logic Layer                       │
│                  (Task Wizard & Processing)                     │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Template Processing Layer                     │
│                (File Generation & Structure)                    │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Integration Layer                             │
│              (Validation, Migration, External APIs)             │
└─────────────────────────────────────────────────────────────────┘
```

### Layer-by-Layer Analysis

#### 1. Presentation Layer (CLI Interface)

**Component**: `src/snorkel_tb_tasks/main.py`
**Framework**: Typer CLI framework
**Responsibility**: Command-line interface management and user interaction

**Key Responsibilities**:
- CLI command routing and parameter parsing
- Help text generation and command discovery
- Error handling and user feedback
- Integration with Typer's automatic documentation

**Implementation Details**:
```python
from typer import Typer
from snorkel_tb_tasks.tasks import tasks_app

app = Typer(no_args_is_help=True)
app.add_typer(tasks_app, name="tasks")

if __name__ == "__main__":
    app()
```

**Entry Points**:
- Primary CLI: `snorkel-tb-tasks`
- Short form: `stb`
- Subcommand: `tasks create`

**Trust Boundaries**:
- **Input Validation**: CLI parameters validated by Typer framework
- **Error Handling**: Graceful failure with informative error messages
- **Security**: No direct file system access or command execution

#### 2. Application Logic Layer

**Component**: `src/snorkel_tb_tasks/tasks.py` + `src/snorkel_tb_tasks/wizard.py`
**Framework**: Custom wizard inheriting from Terminal-Bench framework
**Responsibility**: Task creation workflow and metadata processing

**Key Responsibilities**:
- Interactive task wizard execution
- Metadata collection and validation
- Template population with user data
- Integration with external systems (Harbor)
- Error handling and recovery

**Implementation Details**:
```python
@tasks_app.command()
def create(
    task_id: Annotated[str | None, Argument(help="Task ID")] = None,
    tasks_dir: Annotated[Path, Option(help="Task directory path")] = Path("tasks"),
    instruction: Annotated[str | None, Option(help="Task instruction")] = None,
    # ... additional parameters
):
    wizard = SnorkelWizard(...)
    wizard.run()
    # Harbor migration
    migrate(input_path=..., output_path=...)
```

**Data Flow**:
1. Parameter validation and defaults
2. Wizard initialization with user config
3. Interactive collection of missing metadata
4. Template processing and file generation
5. Validation and quality checks
6. Harbor migration and cleanup

**Trust Boundaries**:
- **Input Sanitization**: All user input validated and sanitized
- **File System**: Controlled access to specified directories only
- **Template Processing**: Template files read-only, output files controlled
- **External Integration**: Harbor migration with error handling

#### 3. Template Processing Layer

**Component**: `src/snorkel_tb_tasks/wizard.py` + `template-task/`
**Framework**: Custom template system with Terminal-Bench integration
**Responsibility**: File generation and structure creation

**Key Responsibilities**:
- Template file processing and population
- Directory structure creation
- File content generation with user data
- Metadata validation and formatting

**Template Structure**:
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

**Template Processing Logic**:
1. Template directory copied to target location
2. Template variables replaced with user data
3. Required files validated for completeness
4. Directory structure validated
5. File permissions and content verified

**Trust Boundaries**:
- **Template Integrity**: Templates are read-only source files
- **Output Control**: Generated files limited to predefined structure
- **Content Validation**: Generated content validated for format and safety

#### 4. Integration Layer

**Components**: External dependencies and validation scripts
**Framework**: Multiple (Shell scripts, Python scripts, Harbor CLI)
**Responsibility**: External system integration and validation

**Key Responsibilities**:
- Harbor task migration and format conversion
- Task field validation and quality assurance
- Test execution and result processing
- CI/CD integration and automation

**External Integration Points**:

**Harbor Migration**:
```python
from harbor.cli.tasks import migrate
migrate(input_path=Path("tasks") / task_id, output_path=Path("harbor_tasks"))
```

**Validation Scripts**:
- `scripts_bash/validate-task-fields.sh`: Required field validation
- `scripts_python/summarize_runs.py`: Result processing
- Multiple validation scripts for quality assurance

**Trust Boundaries**:
- **External APIs**: Controlled API calls with error handling
- **File System**: Read-only access to validation scripts, controlled write access
- **Network**: External repository access with specific endpoints

## Data Flow Architecture

### Primary Workflow: Task Creation

```mermaid
graph TD
    A[User invokes stb tasks create] --> B[Parse CLI parameters]
    B --> C[Initialize SnorkelWizard]
    C --> D[Collect missing metadata via prompts]
    D --> E[Generate task structure from templates]
    E --> F[Validate task completeness]
    F --> G[Migrate to Harbor format]
    G --> H[Clean up temporary files]
    H --> I[Report success/failure]
```

### Data Processing Flow

**Input Data**:
- CLI parameters (task_id, instruction, category, etc.)
- Interactive responses (name, email, additional metadata)
- Template files (read-only source)

**Processing Steps**:
1. **Parameter Validation**: CLI arguments validated by Typer
2. **Configuration Loading**: Wizard config loaded from `~/.cache/terminal-bench/wizard.json`
3. **Metadata Collection**: Interactive prompts for missing information
4. **Template Population**: User data inserted into template files
5. **Structure Creation**: Directory and file structure generated
6. **Validation**: Generated content validated for completeness and format
7. **Migration**: Task converted to Harbor format using `harbor.cli.tasks.migrate`
8. **Cleanup**: Temporary files removed

**Output Data**:
- Local task directory: `tasks/{task_id}/`
- Harbor task directory: `harbor_tasks/{task_id}/`
- Console output: Success/failure messages
- Log entries: Wizard configuration updates

## Control Flow Architecture

### Error Handling Strategy

**Error Categories and Handling**:

1. **Configuration Errors**:
   - Missing template directory
   - Invalid wizard configuration
   - **Handling**: Graceful failure with informative error messages

2. **Input Validation Errors**:
   - Invalid CLI parameters
   - Missing required metadata
   - **Handling**: Typer validation, wizard prompts, user correction

3. **File System Errors**:
   - Permission denied
   - Insufficient disk space
   - **Handling**: Controlled access, error recovery, cleanup

4. **External Integration Errors**:
   - Harbor migration failures
   - Network connectivity issues
   - **Handling**: Try-catch blocks, error reporting, cleanup

5. **Template Processing Errors**:
   - Missing template files
   - Invalid template content
   - **Handling**: Template validation, error reporting

**Error Recovery Mechanisms**:
- Automatic cleanup on failure
- Rollback of partial file creation
- User notification and guidance
- Graceful degradation where possible

### State Management

**Wizard State**:
- **Configuration State**: Stored in `~/.cache/terminal-bench/wizard.json`
- **Task State**: In-memory during execution, persisted in generated files
- **Validation State**: Checkpointed at each validation step

**State Transitions**:
```
Initial State → Parameter Validation → Configuration Loading → 
Metadata Collection → Template Processing → Validation → 
Migration → Cleanup → Final State
```

**State Persistence**:
- **Persistent**: Wizard configuration and preferences
- **Transient**: In-memory task metadata and processing state
- **Generated**: Final task files and directories

## Internal vs External Components

### Internal Components (Core System)

**Python Modules**:
- `src/snorkel_tb_tasks/main.py`: CLI entry point
- `src/snorkel_tb_tasks/tasks.py`: Task creation commands
- `src/snorkel_tb_tasks/wizard.py`: Wizard implementation
- `src/snorkel_tb_tasks/__init__.py`: Package initialization

**Configuration Files**:
- `pyproject.toml`: Python project configuration
- `template-task/`: Task template directory
- `.gitignore`: Version control exclusions

**Validation Scripts**:
- `scripts_bash/validate-task-fields.sh`: Core validation
- `scripts_python/summarize_runs.py`: Result processing

### External Components (Dependencies)

**Core Dependencies**:
- `terminal-bench==0.2.18`: Base framework and wizard
- `harbor @ git+https://...`: External task management system
- `typer>=0.16.0`: CLI framework

**Runtime Environment**:
- Python 3.12-3.13: Runtime environment
- UV package manager: Dependency management
- Docker: Containerization platform

**External Services**:
- Harbor repository: Task migration target
- Terminal-Bench framework: Benchmarking harness
- GitHub Actions: CI/CD integration

### Component Interactions

**Tight Coupling** (Internal):
- CLI → Task Command → Wizard (direct method calls)
- Wizard → Template System (file system operations)
- Validation → Generated Tasks (file system validation)

**Loose Coupling** (External):
- Harbor Migration → External API (command-line interface)
- Terminal-Bench → Framework Integration (inheritance)
- Docker → Container Platform (file system and process isolation)

## Trust Boundaries

### Security Boundaries

**1. CLI Input Boundary**:
- **Trust Level**: Low (user-provided input)
- **Protection**: Parameter validation, input sanitization
- **Access**: Limited to predefined command parameters

**2. Template Processing Boundary**:
- **Trust Level**: Medium (controlled templates)
- **Protection**: Read-only template access, controlled output
- **Access**: Template files read-only, output files generated

**3. File System Boundary**:
- **Trust Level**: High (controlled directories)
- **Protection**: Path validation, permission checks
- **Access**: Limited to specified task directories

**4. External Integration Boundary**:
- **Trust Level**: Medium (external dependencies)
- **Protection**: API validation, error handling
- **Access**: Specific Harbor migration endpoints

### Data Boundaries

**Input Data**:
- **CLI Parameters**: Type-validated by Typer
- **User Responses**: Interactive validation and sanitization
- **Template Files**: Read-only, validated structure

**Processing Data**:
- **Wizard Configuration**: JSON schema validation
- **Generated Content**: Template-based, no arbitrary code execution
- **External Data**: Harbor API responses, validated before use

**Output Data**:
- **Generated Tasks**: Validated structure and content
- **Migration Results**: Harbor format validation
- **Console Output**: Sanitized text output

## Failure Points

### Critical Failure Points

**1. Template Directory Missing** (`src/snorkel_tb_tasks/wizard.py`):
```python
if not self._TEMPLATE_DIR.exists():
    raise ValueError(f"Template directory {self._TEMPLATE_DIR} does not exist")
```
**Impact**: Complete failure of task creation
**Mitigation**: Template validation during initialization

**2. Harbor Migration Failure** (`src/snorkel_tb_tasks/tasks.py`):
```python
try:
    migrate(input_path=..., output_path=...)
except Exception as e:
    print(f"Error creating task in Harbor: {e}")
```
**Impact**: Tasks created locally but not migrated to Harbor format
**Mitigation**: Error handling, cleanup, user notification

**3. Invalid Task Directory** (`src/snorkel_tb_tasks/wizard.py`):
```python
if not self._tasks_dir.exists():
    raise ValueError(f"Tasks directory {self._tasks_dir} does not exist")
```
**Impact**: Task creation cannot proceed
**Mitigation**: Directory validation, automatic creation where appropriate

### Degradation Strategies

**Graceful Degradation**:
1. **Template Processing Failure**: Stop processing, report error, cleanup
2. **Harbor Migration Failure**: Complete local task, report migration failure
3. **Validation Failure**: Report specific issues, allow user correction
4. **Configuration Error**: Use defaults, report configuration issues

**Recovery Mechanisms**:
1. **Temporary File Cleanup**: Automatic cleanup on any failure
2. **Rollback Operations**: Reverse partial file creation
3. **User Guidance**: Clear error messages with resolution steps
4. **State Preservation**: Maintain wizard configuration across failures

### Monitoring and Alerting

**Error Monitoring Points**:
- CLI parameter validation failures
- Template processing errors
- File system access errors
- Harbor migration failures
- Validation script failures

**Logging Strategy**:
- Error messages to stderr with context
- Wizard configuration updates logged
- Migration status reported to user
- Validation results summarized

**User Feedback**:
- Immediate error reporting with context
- Clear resolution steps provided
- Success confirmation with next steps
- Progress indicators for long operations
