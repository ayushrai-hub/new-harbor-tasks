# Snorkel Terminal-Bench Tasks - Complete System Documentation

## 1.1 System Overview

### What This System Does

Snorkel Terminal-Bench Tasks is a specialized CLI tool designed to facilitate the creation, validation, and management of terminal-based tasks for benchmarking AI agents. The system provides an interactive wizard that generates standardized task structures, ensuring consistency and quality across the Terminal-Bench dataset.

**Primary Function**: Task Creation and Management
- Interactive task wizard with guided prompts
- Standardized task template generation
- Integration with external task management systems (Harbor)
- Comprehensive task validation and quality assurance
- CLI interface for both development and automation workflows

### Who It Is For

**Target Users**:
- AI researchers developing terminal-based agent benchmarks
- Task creators contributing to the Terminal-Bench dataset
- AI agent developers testing their systems against standardized tasks
- Technical writers creating task documentation and examples
- Quality assurance engineers validating task completeness

**User Skill Levels**:
- **Expert**: AI researchers and benchmark designers
- **Intermediate**: Developers familiar with Docker and Python ecosystems
- **Junior**: Contributors with basic command-line experience

### What Problem It Solves

**Problem**: Inconsistent Task Creation and Quality Control
- Manual task creation leads to inconsistent structures
- Lack of standardization across contributed tasks
- Difficulty in validating task completeness and quality
- Integration challenges with external benchmarking systems

**Solution**: Automated Task Creation with Built-in Validation
- Interactive wizard guides users through task creation
- Templates enforce consistent structure and required fields
- Automated validation ensures quality and completeness
- Seamless integration with Harbor task management system

### What It Explicitly Does NOT Do

**Scope Limitations**:
- **Does NOT execute tasks** - only creates task definitions
- **Does NOT run agent evaluations** - task execution handled by Terminal-Bench framework
- **Does NOT manage task datasets** - focused on individual task creation
- **Does NOT provide task execution environments** - only defines requirements
- **Does NOT integrate with CI/CD systems directly** - requires external orchestration
- **Does NOT handle agent-specific configurations** - focuses on task standardization

### High-Level Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    CLI Interface Layer                       │
│  snorkel-tb-tasks CLI (Typer-based)                         │
│  ├── Main command: stb                                      │
│  └── Subcommand: tasks create                               │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                  Task Wizard Layer                          │
│  SnorkelWizard (inherits from terminal-bench Wizard)       │
│  ├── Interactive prompts for task metadata                  │
│  ├── Template processing and file generation                │
│  └── Integration with Harbor migration                      │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                 Template System                             │
│  ├── Template directory: template-task/                     │
│  ├── File templates: Dockerfile, solution.sh, tests/        │
│  └── Metadata templates: task.yaml structure                │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│              Validation & Migration Layer                   │
│  ├── Field validation: validate-task-fields.sh              │
│  ├── Harbor migration: harbor.cli.tasks.migrate            │
│  └── Quality assurance checks                               │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                 Output Structure                            │
│  ├── Local tasks/: Snorkel task format                      │
│  └── harbor_tasks/: Harbor-compatible format                │
└─────────────────────────────────────────────────────────────┘
```

**Data Flow**:
1. User invokes `stb tasks create` with optional parameters
2. SnorkelWizard collects task metadata via interactive prompts
3. Template files are populated with user input
4. Generated task structure undergoes validation
5. Tasks are migrated to Harbor format for external integration
6. Local task files are cleaned up after successful migration

**External Dependencies**:
- **Terminal-Bench**: Core benchmarking framework and wizard base class
- **Harbor**: External task management and migration system
- **Docker**: Containerization for task execution environments
- **Python 3.12+**: Runtime environment for CLI and task processing

## 1.2 Repository Structure Explained

### Complete Directory Tree

```
snorkel-ai/
├── .gitignore                    # Git ignore patterns
├── AGENTS.md                     # Agent development guidelines
├── CLAUDE.md                     # Claude-specific instructions (alias to AGENTS.md)
├── pyproject.toml               # Python project configuration and dependencies
├── README.md                    # Project overview and basic setup
├── uv.lock                      # UV package manager lock file
│
├── src/                         # Python source code
│   └── snorkel_tb_tasks/        # Main package
│       ├── __init__.py          # Package initialization (empty)
│       ├── main.py              # CLI entry point with Typer setup
│       ├── tasks.py             # Task creation command implementation
│       └── wizard.py            # Interactive task wizard implementation
│
├── tasks/                       # Example task in Snorkel format
│   └── hello-world/             # Example "Hello World" task
│       ├── Dockerfile           # Task execution environment
│       ├── docker-compose.yaml  # Additional services configuration
│       ├── run-tests.sh         # Test execution script
│       ├── solution.sh          # Oracle/reference solution
│       ├── task.yaml            # Task metadata and instructions
│       └── tests/               # Test directory
│           └── test_outputs.py  # Pytest test cases
│
├── harbor_tasks/               # Example tasks in Harbor format
│   └── hello-world/            # Harbor-compatible task structure
│       ├── environment/        # Execution environment definition
│       │   └── Dockerfile
│       ├── instruction.md      # Task instructions
│       ├── solution/           # Solution directory
│       │   └── solve.sh
│       ├── task.toml           # Task metadata (TOML format)
│       └── tests/              # Test files
│           ├── test_outputs.py
│           └── test.sh
│
├── template-task/              # Template for new task creation
│   ├── Dockerfile             # Base template Dockerfile
│   ├── docker-compose.yaml    # Template for additional services
│   ├── run-tests.sh           # Template test execution script
│   ├── solution.sh            # Template solution script
│   ├── solution.yaml          # Alternative interactive solution format
│   └── tests/                 # Template test directory
│       └── test_outputs.py    # Template pytest tests
│
├── annotated_tasks/           # Fully documented example tasks
│   └── vim-golf/             # Vim golf challenge task
│       ├── .dockerignore      # Docker ignore patterns
│       ├── challenge.txt      # Task-specific challenge data
│       ├── Dockerfile         # Custom execution environment
│       ├── docker-compose.yaml # Additional services
│       ├── README.md          # Comprehensive task documentation
│       ├── run-tests.sh       # Custom test execution
│       ├── solution.sh        # Oracle solution
│       ├── solution.yaml      # Interactive solution format
│       ├── task.yaml          # Task metadata
│       └── tests/             # Test cases
│           └── test_outputs.py
│
├── training/                  # Training and educational tasks
│   ├── notebooks/             # Jupyter notebooks for training
│   │   ├── ci_feedback_training.ipynb
│   │   └── oracle_agent_training.ipynb
│   ├── oracle-training-task/  # Training task for oracle agents
│   │   ├── .dockerignore
│   │   ├── challenge.txt
│   │   ├── Dockerfile
│   │   ├── docker-compose.yaml
│   │   ├── README.md
│   │   ├── run-tests.sh
│   │   ├── solution.sh
│   │   ├── solution.yaml
│   │   ├── task.yaml
│   │   └── tests/
│   │       └── test_outputs.py
│   └── training-task/         # General training task
│       ├── Dockerfile
│       ├── docker-compose.yaml
│       ├── run-tests.sh
│       ├── solution.sh
│       ├── task.yaml
│       └── tests/
│           └── test_outputs.py
│
├── scripts_bash/             # Shell scripts for validation and automation
│   ├── check-canary.sh       # Verify terminal-bench canary strings
│   ├── check-dockerfile-references.sh # Validate Dockerfile references
│   ├── check-dockerfile-sanity.sh    # Basic Dockerfile validation
│   ├── check-instruction-only-change.sh # Detect instruction-only changes
│   ├── check-run-tests-sh-sanity.sh   # Validate test scripts
│   ├── check-task-absolute-path.sh    # Verify absolute paths
│   ├── check-task-sizes.sh           # Monitor task size
│   ├── check-test-file-references.sh  # Validate test file references
│   ├── consolidate-parallel-runs.sh   # Aggregate parallel test results
│   ├── harbor-check-task-absolute-path.sh # Harbor-specific path validation
│   ├── harbor-consolidate-parallel-runs.sh # Harbor result aggregation
│   ├── harbor-test-modified-tasks.sh  # Test modified Harbor tasks
│   ├── harbor-validate-task-fields.sh # Validate Harbor task fields
│   ├── local-claude-code-review.sh    # Local code review automation
│   ├── test-modified-tasks.sh         # Test changed tasks
│   └── validate-task-fields.sh        # Core field validation
│
├── scripts_python/           # Python automation scripts
│   ├── harbor_summarize_runs.py  # Harbor result summarization
│   ├── review_task_with_claude.py # Automated task review
│   └── summarize_runs.py         # Test result aggregation
│
└── tests/                   # Test suite for the CLI tool
    └── snorkel_tb_tasks/
        └── test_cli.py      # CLI functionality tests
```

### Directory Purposes and File Importance

**Core Application** (`src/`)
- **Why it exists**: Contains the main CLI application and task wizard logic
- **What breaks if removed**: CLI tool becomes non-functional, task creation impossible
- **Critical files**: `main.py`, `tasks.py`, `wizard.py` - all essential for core functionality

**Task Examples** (`tasks/`, `harbor_tasks/`, `annotated_tasks/`)
- **Why they exist**: Provide concrete examples of properly formatted tasks
- **What breaks if removed**: No reference implementations for task creators
- **Critical files**: All files demonstrate required structure and content

**Template System** (`template-task/`)
- **Why it exists**: Standardized starting point for new task creation
- **What breaks if removed**: Task creation wizard cannot generate consistent structure
- **Critical files**: All template files define the expected task format

**Automation Scripts** (`scripts_bash/`, `scripts_python/`)
- **Why they exist**: Quality assurance, validation, and result processing
- **What breaks if removed**: Loss of automated validation, manual quality control required
- **Critical files**: `validate-task-fields.sh`, `summarize_runs.py` for core functionality

**Training Materials** (`training/`)
- **Why it exists**: Educational resources for task creators and agent developers
- **What breaks if removed**: Reduced onboarding capability, loss of best practice examples
- **Non-critical files**: Important for adoption but not core functionality

### Key File Dependencies

**Critical Dependencies**:
- `pyproject.toml` → `src/snorkel_tb_tasks/` (defines package structure)
- `template-task/` → `src/snorkel_tb_tasks/wizard.py` (template source)
- `scripts_bash/validate-task-fields.sh` → All `*/task.yaml` files (validation)

**Build Dependencies**:
- `pyproject.toml` → `uv.lock` → Virtual environment creation
- `Dockerfile` templates → Docker image building

**Runtime Dependencies**:
- `src/snorkel_tb_tasks/main.py` → `src/snorkel_tb_tasks/tasks.py` → `src/snorkel_tb_tasks/wizard.py`
- Task validation scripts → Task metadata files

## 1.3 Environment Setup (Zero Assumptions)

### OS Requirements

**Supported Operating Systems**:
- **Linux**: Ubuntu 20.04+ (primary development platform)
- **macOS**: macOS 12.0+ (tested and supported)
- **Windows**: Windows 10+ with WSL2 (experimental, not officially supported)

**System Requirements**:
- **RAM**: Minimum 4GB, Recommended 8GB+
- **Disk Space**: Minimum 2GB free space for dependencies and Docker images
- **Network**: Internet connection required for package downloads and Docker image pulls

### Language Runtimes (Exact Versions)

**Python Requirements**:
- **Version Range**: Python 3.12.0 to Python 3.13.x (exclusive upper bound)
- **Package Manager**: UV (modern Python package manager)
- **Installation**: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Alternative**: `pip` with proper virtual environment isolation

**Required Python Packages** (from `pyproject.toml`):
```toml
dependencies = [
    "harbor @ git+https://github.com/laude-institute/harbor.git@47852c74ec7da74016becfb80e311caf7524b185",
    "terminal-bench==0.2.18",
    "typer>=0.16.0",
]
```

**Development Dependencies**:
```toml
[dependency-groups]
dev = [
    "pytest>=8.4.2",
]
```

### Package Managers

**UV Package Manager** (Primary):
- **Installation**: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Purpose**: Fast Python package manager and resolver
- **Usage**: `uv run <command>` to execute with project dependencies
- **Lock File**: `uv.lock` ensures reproducible environments

**Alternative Package Managers**:
- **pip**: Standard Python package installer (works but not recommended)
- **poetry**: Alternative modern package manager (compatibility not guaranteed)
- **conda**: Scientific computing package manager (not tested)

### Environment Variables

**System Environment Variables**:
- **PATH**: Must include UV installation directory
- **HOME**: Required for wizard configuration storage (`~/.cache/terminal-bench/`)

**Application Environment Variables**:
- **GITHUB_OUTPUT**: GitHub Actions output file (set by CI/CD)
- **HOME/.cache/terminal-bench/wizard.json**: Wizard configuration storage

### .env Structure

**Configuration File**: `~/.cache/terminal-bench/wizard.json`
**Purpose**: Stores wizard preferences and skip settings
**Structure**:
```json
{
    "skip_terminal_bench_overview": true,
    "last_category": "software-engineering",
    "default_difficulty": "medium"
}
```

**Sample Values**:
- `skip_terminal_bench_overview`: Boolean, default `false`
- `last_category`: String, one of the predefined categories
- `default_difficulty`: String, one of `easy`, `medium`, `hard`, `unknown`

### Secrets Handling

**What Must NEVER Be Committed**:
1. **Personal Information**:
   - Real names and email addresses in task metadata
   - API keys or authentication tokens
   - Private repository credentials

2. **Solution Information**:
   - Hardcoded solutions in task descriptions
   - Oracle solutions in public task definitions
   - Test case answers or expected outputs

3. **Development Credentials**:
   - Docker registry authentication tokens
   - GitHub personal access tokens
   - Harbor system credentials

**Security Best Practices**:
- Use `anonymous` for author fields in development
- Store secrets in environment variables, not configuration files
- Use Docker Hub/Registry tokens instead of passwords
- Rotate credentials regularly
- Use separate credentials for development and production

## 1.4 Dependency Breakdown

### Runtime Dependencies

**1. harbor @ git+https://github.com/laude-institute/harbor.git@47852c74ec7da74016becfb80e311caf7524b185**
- **Purpose**: External task management and migration system
- **Functionality Enabled**: 
  - Task format conversion between Snorkel and Harbor formats
  - Task validation and quality assurance
  - Integration with external benchmarking systems
- **What Breaks if Removed**: Task migration functionality, integration with Harbor system
- **Known Risks**: External dependency on private repository, potential breaking changes
- **Alternatives**: Manual task format conversion (not recommended)

**2. terminal-bench==0.2.18**
- **Purpose**: Core benchmarking framework and wizard base implementation
- **Functionality Enabled**:
  - Base wizard class inheritance and configuration
  - Task execution framework integration
  - Benchmarking harness compatibility
- **What Breaks if Removed**: Core wizard functionality, task execution compatibility
- **Known Risks**: Version-specific compatibility requirements
- **Alternatives**: Custom wizard implementation (major effort required)

**3. typer>=0.16.0**
- **Purpose**: Modern CLI framework built on Click
- **Functionality Enabled**:
  - Command-line interface with automatic help generation
  - Type hints for CLI parameters
  - Nested command structures (main app with subcommands)
- **What Breaks if Removed**: CLI interface becomes non-functional
- **Known Risks**: Minimal, stable and well-maintained library
- **Alternatives**: argparse, click, or custom CLI implementation

### Development Dependencies

**Testing Framework**: `pytest>=8.4.2`
- **Purpose**: Unit testing and integration testing
- **Usage**: `uv run pytest tests/` for test execution
- **Configuration**: Uses default pytest discovery patterns

**Code Quality Tools** (optional):
```toml
[dependency-groups]
dev = [
    "pytest>=8.4.2",
    "ruff>=0.7.0",  # Linting and formatting
    "mypy>=1.0.0",  # Type checking
]
```

### Build and Compilation Dependencies

**No Compilation Required**: This is a pure Python project with no compiled components.

**Build Process**:
1. UV resolves dependencies from `pyproject.toml`
2. Creates isolated virtual environment
3. No compilation or native builds required
4. Direct execution via `uv run <command>`

**Wheel Generation**:
- Automatically handled by UV package manager
- No manual wheel building required for development
- Distribution via standard Python package mechanisms

### External Service Dependencies

**Docker** (Runtime Requirement):
- **Purpose**: Containerization for task execution environments
- **Version**: Docker 20.10+ recommended
- **Alternative**: Docker Desktop for macOS/Windows
- **What breaks if missing**: Task execution testing becomes impossible

**Git** (Development Requirement):
- **Purpose**: Version control and dependency resolution
- **Version**: Git 2.20+ recommended
- **Usage**: Resolving Harbor dependency from Git repository

**Harbor System** (External Service):
- **Purpose**: Task management and migration service
- **Access**: Requires network connectivity to GitHub
- **Authentication**: May require personal access token for private repositories
- **What breaks if missing**: Task migration functionality unavailable

## 1.5 Installation and Setup

### Quick Start (5 Minutes)

**Step 1: Install UV Package Manager**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.zshrc  # or ~/.bashrc
uv --version  # Verify installation
```

**Step 2: Clone Repository**
```bash
git clone https://github.com/snorkel-ai/snorkel-tb-tasks.git
cd snorkel-tb-tasks
```

**Step 3: Verify Installation**
```bash
uv run stb --help
```

**Step 4: Create Your First Task**
```bash
uv run stb tasks create my-first-task
```

### Detailed Installation

**Prerequisites Check**:
```bash
# Check Python version (must be 3.12-3.13)
python3 --version

# Check Docker installation
docker --version
docker run hello-world

# Check Git installation
git --version
```

**UV Installation Options**:

*Option A: Official Installer (Recommended)*
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

*Option B: pip Installation*
```bash
pip install uv
# May require sudo depending on system configuration
```

*Option C: Package Manager Installation*
```bash
# macOS with Homebrew
brew install uv

# Arch Linux
yay -S uv

# Or using pip
pip install --user uv
```

**Repository Setup**:
```bash
# Clone the repository
git clone https://github.com/snorkel-ai/snorkel-tb-tasks.git
cd snorkel-tb-tasks

# Install dependencies
uv sync

# Verify installation
uv run python -c "import snorkel_tb_tasks; print('Installation successful')"
```

### Development Environment Setup

**Virtual Environment Activation**:
```bash
# Activate UV environment (automatic with uv run)
uv run python -c "import sys; print(sys.executable)"

# Or activate manually
source .venv/bin/activate
```

**Development Dependencies**:
```bash
# Install development tools
uv sync --group dev

# Run linting
uv run ruff check .

# Run tests
uv run pytest tests/

# Type checking
uv run mypy src/
```

**IDE Configuration** (VS Code):
```json
{
    "python.defaultInterpreterPath": "./.venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.ruffEnabled": true,
    "python.formatting.provider": "none"
}
```

### Troubleshooting Common Issues

**Issue 1: UV Installation Fails**
```bash
# Error: curl: (35) SSL certificate problem
curl -k -LsSf https://astral.sh/uv/install.sh | sh

# Or use package manager
brew install uv  # macOS
yay -S uv        # Arch Linux
```

**Issue 2: Python Version Compatibility**
```bash
# Check available Python versions
ls /usr/bin/python*

# Install specific Python version (Ubuntu/Debian)
sudo apt update
sudo apt install python3.12 python3.12-venv python3.12-dev

# Install via pyenv (recommended)
curl https://pyenv.run | bash
pyenv install 3.12.7
pyenv local 3.12.7
```

**Issue 3: Docker Permission Denied**
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Log out and back in, or
newgrp docker

# Test Docker access
docker run hello-world
```

**Issue 4: Harbor Dependency Resolution**
```bash
# Clear UV cache
uv cache clean

# Re-sync dependencies
uv sync --refresh

# Check Git connectivity
git ls-remote https://github.com/laude-institute/harbor.git
```

**Issue 5: Wizard Configuration Issues**
```bash
# Reset wizard configuration
rm ~/.cache/terminal-bench/wizard.json

# Or edit manually
mkdir -p ~/.cache/terminal-bench
echo '{"skip_terminal_bench_overview": false}' > ~/.cache/terminal-bench/wizard.json
```

## 1.6 Core Concepts and Terminology

### Task Definition

**What is a Task?**
A task is a self-contained challenge designed to test AI agent capabilities in a terminal environment. Each task includes:

- **Instructions**: Clear description of what the agent should accomplish
- **Environment**: Docker container with required tools and dependencies
- **Tests**: Automated validation of task completion
- **Solution**: Oracle/reference implementation for verification

**Task Properties**:
- **Category**: Domain area (system-administration, software-engineering, etc.)
- **Difficulty**: Complexity level (easy, medium, hard, unknown)
- **Estimated Duration**: Expected completion time
- **Author**: Task creator identifier
- **Description**: Brief task overview
- **Prerequisites**: Required knowledge or tools

### Task Categories

**1. system-administration**
- File system operations
- Process management
- System configuration
- User and permission management
- Network administration

**2. build-and-dependency-management**
- Package managers (pip, npm, cargo, etc.)
- Build systems (make, cmake, etc.)
- Dependency resolution
- Environment setup
- Compilation tasks

**3. data-processing**
- File parsing and manipulation
- Data transformation
- Analysis workflows
- Report generation
- Database operations

**4. games**
- Text-based games
- Puzzle solving
- Strategy games
- Interactive entertainment
- Game development

**5. software-engineering**
- Code development and debugging
- Testing and quality assurance
- Documentation generation
- Code review and refactoring
- Version control operations

**6. machine-learning**
- Model training and evaluation
- Data preprocessing
- Feature engineering
- Experiment tracking
- Model deployment

**7. debugging**
- Error diagnosis and resolution
- Performance optimization
- Code analysis
- Log analysis
- System troubleshooting

**8. security**
- Vulnerability assessment
- Security scanning
- Penetration testing
- Cryptographic operations
- Access control

**9. scientific-computing**
- Mathematical computations
- Simulation and modeling
- Statistical analysis
- Research workflows
- Visualization

### Task Formats

**Snorkel Format** (Local Tasks):
```
tasks/
├── task-name/
│   ├── Dockerfile              # Execution environment
│   ├── docker-compose.yaml     # Additional services
│   ├── run-tests.sh           # Test execution script
│   ├── solution.sh            # Oracle solution
│   ├── task.yaml              # Task metadata
│   └── tests/                 # Test cases
│       └── test_outputs.py    # Pytest tests
```

**Harbor Format** (External Integration):
```
harbor_tasks/
├── task-name/
│   ├── environment/           # Environment definition
│   │   └── Dockerfile
│   ├── instruction.md         # Task instructions
│   ├── solution/              # Solution directory
│   │   └── solve.sh
│   ├── task.toml              # Task metadata (TOML)
│   └── tests/                 # Test files
│       ├── test_outputs.py
│       └── test.sh
```

### Validation Levels

**Field Validation**:
- Required fields present and correctly formatted
- Metadata consistency checks
- File structure validation
- Naming convention compliance

**Content Validation**:
- Instruction clarity and completeness
- Test case coverage
- Solution correctness
- Documentation quality

**Integration Validation**:
- Docker build success
- Test execution reliability
- Harbor migration compatibility
- Template compliance

## 1.7 Quick Reference Guide

### Essential Commands

**Task Creation**:
```bash
# Create new task interactively
uv run stb tasks create

# Create task with parameters
uv run stb tasks create --name "my-task" --category "software-engineering" --difficulty "medium"
```

**Task Validation**:
```bash
# Validate specific task
./scripts_bash/validate/my-task

# Validate all tasks
./scripts_bash/test-modified-tasks-task-fields.sh tasks.sh
```

**Development Commands**:
```bash
# Run CLI tests
uv run pytest tests/

# Check code quality
uv run ruff check . --fix

# Run specific test
uv run pytest tests/snorkel_tb_tasks/test_cli.py -v
```

### File Templates

**task.yaml Structure**:
```yaml
name: "task-name"
category: "category-name"
difficulty: "medium"
estimated_duration_minutes: 30
author: "anonymous"
description: "Brief task description"

instructions: |
  Detailed task instructions here.
  Should be clear and unambiguous.

starting_files:
  - "file1.txt"
  - "file2.py"

expected_outputs:
  - "output1.txt"
  - "output2.log"

environment:
  base_image: "python:3.12-slim"
  packages:
    - "package1"
    - "package2"

tests:
  - test_name: "Test Case 1"
    command: "python test_script.py"
    timeout: 300
```

**Dockerfile Template**:
```dockerfile
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    package1 \
    package2 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy task files
COPY . /task
WORKDIR /task

# Set default command
CMD ["/bin/bash"]
```

### Configuration Files

**pyproject.toml Key Sections**:
```toml
[project]
name = "snorkel-tb-tasks"
version = "0.1.0"
dependencies = [
    "harbor @ git+https://github.com/laude-institute/harbor.git@47852c74ec7da74016becfb80e311caf7524b185",
    "terminal-bench==0.2.18",
    "typer>=0.16.0",
]

[dependency-groups]
dev = [
    "pytest>=8.4.2",
]
```

### Environment Variables

**Wizard Configuration** (`~/.cache/terminal-bench/wizard.json`):
```json
{
    "skip_terminal_bench_overview": true,
    "last_category": "software-engineering",
    "default_difficulty": "medium"
}
```

### Troubleshooting Checklist

- [ ] Python version 3.12-3.13 installed
- [ ] UV package manager installed and working
- [ ] Docker installed and accessible
- [ ] Git installed and configured
- [ ] Repository cloned and dependencies installed
- [ ] Network connectivity for Harbor dependency
- [ ] Proper file permissions for task creation
- [ ] Valid wizard configuration (if issues persist, reset)

## 1.8 Next Steps and Advanced Usage

### Advanced Task Creation

**Batch Task Creation**:
```bash
# Create multiple tasks from CSV
python3 -c "
import csv
import subprocess
with open('task_list.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        subprocess.run([
            'uv', 'run', 'stb', 'tasks', 'create',
            '--name', row['name'],
            '--category', row['category'],
            '--difficulty', row['difficulty']
        ])
"
```

**Custom Template Creation**:
```bash
# Create template directory
mkdir custom-template
cp -r template-task/* custom-template/

# Modify template files
# Edit custom-template/task.yaml to add custom fields
# Use --template-path parameter in task creation
```

### Integration with External Systems

**CI/CD Integration**:
```yaml
# .github/workflows/task-validation.yml
name: Validate Tasks
on: [push, pull_request]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup UV
        uses: astral-sh/setup-uv@v2
      - name: Install dependencies
        run: uv sync
      - name: Validate tasks
        run: ./scripts_bash/test-modified-tasks.sh
```

**Harbor Integration**:
```bash
# Export tasks to Harbor format
uv run stb tasks create --export-harbor

# Validate Harbor format
./scripts_bash/harbor-validate-task-fields.sh harbor_tasks/
```

### Custom Validation Rules

**Adding Custom Validators**:
```python
# scripts_python/custom_validator.py
import yaml
import sys

def validate_custom_field(task_path):
    with open(f"{task_path}/task.yaml") as f:
        task = yaml.safe_load(f)
    
    if "custom_field" not in task:
        print(f"ERROR: Missing custom_field in {task_path}")
        return False
    
    return True

if __name__ == "__main__":
    validate_custom_field(sys.argv[1])
```

### Performance Optimization

**Large-Scale Task Processing**:
```bash
# Parallel validation
find tasks/ -name "task.yaml" | xargs -P 4 -I {} bash -c '
    echo "Validating {}"
    ./scripts_bash/validate-task-fields.sh $(dirname {})
'

# Docker image optimization
# Use multi-stage builds in Dockerfiles
# Leverage Docker layer caching
```

### Best Practices

**Task Design**:
1. **Clear Instructions**: Avoid ambiguity in task descriptions
2. **Realistic Scenarios**: Use practical, real-world examples
3. **Gradual Complexity**: Start simple, build complexity gradually
4. **Comprehensive Tests**: Cover edge cases and expected behaviors
5. **Documentation**: Include helpful comments and documentation

**Development Workflow**:
1. **Version Control**: Use Git for all changes
2. **Testing**: Validate changes before committing
3. **Documentation**: Update documentation with changes
4. **Code Review**: Use pull requests for significant changes
5. **Automation**: Leverage validation scripts in CI/CD

**Security Considerations**:
1. **Input Validation**: Validate all user inputs
2. **Sandboxing**: Use Docker for isolation
3. **Access Control**: Limit permissions in containerized environments
4. **Data Handling**: Avoid exposing sensitive information
5. **Regular Updates**: Keep dependencies current

---

This completes the comprehensive system documentation for Snorkel Terminal-Bench Tasks. The documentation covers all aspects from basic installation to advanced usage patterns, providing a complete reference for developers, contributors, and users of the system.
