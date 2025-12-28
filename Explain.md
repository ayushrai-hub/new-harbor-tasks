# Snorkel Terminal-Bench Tasks - System Overview

## Quick Start

This repository contains comprehensive documentation for the Snorkel Terminal-Bench Tasks system. The documentation is organized into two main locations:

### Root-Level Documentation
- **Explain.md** (this file) - High-level system overview and navigation

### Detailed Documentation (`/docs/` directory)
1. **architecture.md** - Detailed system architecture and design patterns
2. **workflow.md** - Complete workflows and process documentation  
3. **setup.md** - Comprehensive installation and setup guide
4. **environment.md** - Environment configuration and variables
5. **api.md** - Complete API reference documentation
6. **modules.md** - Module-by-module code documentation
7. **commands.md** - All commands and scripts reference
8. **checklists.md** - Operational checklists for all phases
9. **testing.md** - Testing strategy and procedures
10. **verification.md** - System verification and monitoring
11. **known-issues.md** - Known issues and technical debt documentation
12. **todo.md** - Task tracking and completion status

## System Overview

Snorkel Terminal-Bench Tasks is a specialized CLI tool designed to facilitate the creation, validation, and management of terminal-based tasks for benchmarking AI agents. The system provides an interactive wizard that generates standardized task structures, ensuring consistency and quality across the Terminal-Bench dataset.

### Key Components

**CLI Interface**: Typer-based command-line interface with `stb tasks create` command

**Task Wizard**: Interactive wizard that guides users through task creation with:
- Template-based task generation
- Standardized file structure enforcement
- Automated validation
- Harbor format migration

**Template System**: Standardized templates for:
- Task metadata (task.yaml)
- Execution environments (Dockerfile)
- Test automation (run-tests.sh)
- Oracle solutions (solution.sh)

**Validation System**: 16+ validation scripts ensuring:
- Field completeness and correctness
- Docker build success
- Test execution reliability
- Harbor format compatibility

### Supported Task Categories

1. **system-administration** - File operations, process management, system configuration
2. **build-and-dependency-management** - Package managers, build systems, dependency resolution
3. **data-processing** - File parsing, data transformation, analysis workflows
4. **games** - Text-based games, puzzles, interactive entertainment
5. **software-engineering** - Code development, debugging, testing, documentation
6. **machine-learning** - Model training, data preprocessing, experiment tracking
7. **debugging** - Error diagnosis, performance optimization, system troubleshooting
8. **security** - Vulnerability assessment, security scanning, access control
9. **scientific-computing** - Mathematical computations, simulation, statistical analysis

### Core Dependencies

**Runtime Dependencies**:
- `harbor @ git+https://github.com/laude-institute/harbor.git@47852c74ec7da74016becfb80e311caf7524b185`
- `terminal-bench==0.2.18`
- `typer>=0.16.0`

**Development Dependencies**:
- `pytest>=8.4.2` (testing framework)

**External Requirements**:
- Docker 20.10+ (containerization)
- Python 3.12-3.13 (runtime environment)
- UV package manager (dependency management)

### Quick Installation

```bash
# Install UV package manager
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone repository
git clone https://github.com/snorkel-ai/snorkel-tb-tasks.git
cd snorkel-tb-tasks

# Install dependencies
uv sync

# Verify installation
uv run stb --help

# Create your first task
uv run stb tasks create my-first-task
```

### Usage Examples

**Interactive Task Creation**:
```bash
uv run stb tasks create
```

**Parameterized Task Creation**:
```bash
uv run stb tasks create --name "my-task" --category "software-engineering" --difficulty "medium"
```

**Task Validation**:
```bash
./scripts_bash/validate-task-fields.sh tasks/my-task
```

**Development Testing**:
```bash
uv run pytest tests/
uv run ruff check .
```

### Documentation Structure

The documentation is designed for different user types:

**For Beginners**: Start with `setup.md` for installation, then `workflow.md` for understanding the process

**For Developers**: Focus on `architecture.md`, `modules.md`, and `api.md` for technical details

**For Operators**: Use `commands.md`, `checklists.md`, and `verification.md` for operational procedures

**For Contributors**: Reference `testing.md`, `known-issues.md`, and `todo.md` for contribution guidelines

### Key Files

**Configuration Files**:
- `pyproject.toml` - Python project configuration and dependencies
- `template-task/` - Base templates for new task creation

**Core Application**:
- `src/snorkel_tb_tasks/main.py` - CLI entry point
- `src/snorkel_tb_tasks/tasks.py` - Task creation command implementation
- `src/snorkel_tb_tasks/wizard.py` - Interactive task wizard

**Example Tasks**:
- `tasks/hello-world/` - Basic task example in Snorkel format
- `harbor_tasks/hello-world/` - Same task in Harbor format
- `annotated_tasks/vim-golf/` - Comprehensive documented example

**Validation Scripts**:
- `scripts_bash/validate-task-fields.sh` - Core field validation
- `scripts_python/summarize_runs.py` - Test result aggregation

### Security Considerations

**External Dependencies**: The Harbor dependency points to a private GitHub repository, which may require authentication and poses supply chain risks.

**Task Execution**: All tasks run in Docker containers for isolation, but proper sandboxing should be verified.

**Secrets Handling**: Never commit API keys, personal information, or solution data to task files.

### Troubleshooting

**Common Issues**:
1. **UV Installation Failures**: Use package managers or alternative installation methods
2. **Python Version Compatibility**: Ensure Python 3.12-3.13 is installed
3. **Docker Permission Issues**: Add user to docker group or use Docker Desktop
4. **Harbor Dependency Resolution**: Check GitHub connectivity and authentication

### Contributing

Before contributing:
1. Read the complete documentation in `/docs/`
2. Review existing task examples in `tasks/`, `harbor_tasks/`, and `annotated_tasks/`
3. Understand the validation process using scripts in `scripts_bash/`
4. Follow the coding standards and testing procedures

### Additional Resources

- **Terminal-Bench Framework**: Core benchmarking framework documentation
- **Harbor System**: External task management system documentation
- **UV Package Manager**: Modern Python package manager documentation
- **Typer Framework**: CLI framework documentation

---

For detailed technical documentation, navigate to the `/docs/` directory and start with `architecture.md` for system design details or `setup.md` for installation instructions.
