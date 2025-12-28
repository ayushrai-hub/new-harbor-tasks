# Snorkel Terminal-Bench Tasks - Project Overview & Issues

## 📋 Project Overview

### What is This Project?

**Snorkel Terminal-Bench Tasks** is a command-line tool (CLI) that helps create standardized tasks for benchmarking AI agents. Think of it as a "task generator" that ensures all tasks follow the same format and structure.

### Purpose

- **Creates standardized tasks** for testing AI agents in terminal environments
- **Ensures consistency** across different tasks
- **Automates the boring parts** of task creation (file structure, metadata, etc.)
- **Validates tasks** to ensure they meet quality standards
- **Integrates with Harbor** - converts tasks to a format compatible with an external system

### How It Works (Simple Explanation)

1. **You run a command**: `uv run stb tasks create`
2. **Wizard asks questions**: What's the task name? What category? How difficult?
3. **System generates files**: Creates a folder with all necessary files (Dockerfile, tests, solution, etc.)
4. **Converts to Harbor format**: Automatically migrates the task to a format used by external systems
5. **Cleans up**: Removes temporary files

### Key Components

- **CLI Tool** (`stb` command) - The main interface
- **Task Wizard** - Interactive tool that guides you through task creation
- **Template System** - Pre-built file templates that ensure consistency
- **Validation Scripts** - Check that tasks are properly formatted
- **Harbor Integration** - Converts tasks to external format

### Directory Structure

```
snorkel-ai/
├── src/                    # Main application code
│   └── snorkel_tb_tasks/   # CLI tool source code
├── tasks/                  # Example tasks (Snorkel format)
├── harbor_tasks/           # Tasks in Harbor format (external system)
├── annotated_tasks/        # Fully documented example tasks
├── template-task/          # Template files for new tasks
├── scripts_bash/           # Validation and utility scripts
└── docs/                   # Documentation
```

### Two Task Formats

1. **Snorkel Format** (`tasks/` directory)
   - Uses `task.yaml` for metadata
   - Has `solution.sh` for reference solutions
   - Standard Terminal-Bench format

2. **Harbor Format** (`harbor_tasks/` directory)
   - Uses `task.toml` for metadata
   - Has `solution/solve.sh` for solutions
   - Different directory structure (`environment/`, `instruction.md`)
   - Used by external Harbor system

---

## 🐛 Issues and Inconsistencies Found

### Critical Issues

#### 1. ❌ Python Version Inconsistency
**Location**: `pyproject.toml` vs `CLAUDE.md`

- **pyproject.toml says**: `requires-python = ">=3.12, <3.14"` (Python 3.12 to 3.13.x)
- **CLAUDE.md says**: "Python 3.13+ is used" (suggests 3.13 minimum)
- **Issue**: Documentation doesn't match actual requirements
- **Impact**: Users might think they need 3.13+ when 3.12 works fine
- **Fix**: Update CLAUDE.md to match pyproject.toml: "Python 3.12+ is used (3.12 to 3.13.x)"

#### 2. ❌ Duplicate Documentation Files
**Location**: `AGENTS.md` and `CLAUDE.md`

- **Issue**: `AGENTS.md` appears to be identical to `CLAUDE.md` (both contain the same content)
- **Impact**: Confusion about which file to update, documentation drift risk
- **Fix**: Either merge them into one file or clearly differentiate their purposes

#### 3. ❌ Typo in Directory Name: `fix_crod` should be `fix_cron`
**Location**: `harbor_tasks/fix_crod/`

- **Issue**: Directory is named `fix_crod` but should be `fix_cron` (it's a cron-related task)
- **Evidence**: 
  - Instruction file mentions "cron job" throughout
  - Task is about fixing MySQL backup cron jobs
  - Reference in `terminal-bench-task-auditor.md` mentions `fix_cron`
- **Impact**: Confusing naming, potential broken references
- **Fix**: Rename directory from `fix_crod` to `fix_cron`

#### 4. ❌ Typo in README.md: Wrong Path
**Location**: `README.md` line 22

- **Current**: `Read annotated_task/README.md`
- **Should be**: `Read annotated_tasks/README.md` (plural, matches actual directory)
- **Issue**: Path uses singular `annotated_task` but directory is `annotated_tasks` (plural)
- **Impact**: Broken link, users can't find the file
- **Fix**: Change to `annotated_tasks/README.md`

#### 5. ❌ Typo in Code Comment: "Windoes" → "Windows"
**Location**: `src/snorkel_tb_tasks/wizard.py` line 95

- **Current**: `# Comment them out to avoid the unicode encoding error in Windoes.`
- **Should be**: `Windows` (not "Windoes")
- **Impact**: Minor - just a typo in a comment, but unprofessional
- **Fix**: Correct spelling to "Windows"

### Medium Priority Issues

#### 6. ⚠️ Harbor Task Migration Risk
**Location**: `src/snorkel_tb_tasks/tasks.py` lines 72-80

- **Issue**: Task files are deleted even if Harbor migration fails
- **Code Problem**:
  ```python
  try:
      migrate(...)
  except Exception as e:
      print(f"Error creating task in Harbor: {e}")
  finally:
      shutil.rmtree(Path("tasks") / wizard._task_id)  # Always deletes!
  ```
- **Impact**: Users lose their work if migration fails
- **Fix**: Only delete if migration succeeds, or keep local copy as backup

#### 7. ⚠️ Hardcoded Paths in Wizard
**Location**: `src/snorkel_tb_tasks/tasks.py` lines 54-55, 74-75

- **Issue**: `tasks_dir` parameter is accepted but then hardcoded to `Path("tasks")`
- **Code Problem**:
  ```python
  tasks_dir: Annotated[Path, Option(...)] = Path("tasks"),  # Parameter accepted
  # ...
  wizard = SnorkelWizard(tasks_dir=Path("tasks"), ...)  # Hardcoded!
  # ...
  migrate(input_path=Path("tasks") / wizard._task_id, ...)  # Hardcoded!
  ```
- **Impact**: Parameter is ignored, could confuse users
- **Fix**: Use the `tasks_dir` parameter instead of hardcoding

#### 8. ⚠️ Missing `hello-world` in harbor_tasks
**Location**: Documentation references `harbor_tasks/hello-world/` but it doesn't exist

- **Issue**: Multiple docs mention `harbor_tasks/hello-world/` as an example, but the directory doesn't exist
- **Impact**: Confusing documentation, users can't find the example
- **Fix**: Either create the example or update documentation to reference an existing task

#### 9. ⚠️ Python Version Inconsistency in Harbor Tasks
**Location**: Various `harbor_tasks/*/environment/Dockerfile` files

- **Issue**: Different tasks use different Python versions:
  - `fix-cli`, `new_task_cron`, `fix_crod`: `python:3.13-slim-bookworm`
  - `fix-cli-sum`: `python:3.11.10-slim`
- **Impact**: Inconsistent environments, harder to maintain
- **Fix**: Standardize on a single Python version (preferably matching project requirement: 3.12 or 3.13)

#### 10. ⚠️ Inconsistent Task Directory Naming
**Location**: `harbor_tasks/` directory

- **Issue**: Mix of naming conventions:
  - `fix-cli` (kebab-case)
  - `fix-cli-sum` (kebab-case)
  - `fix_crod` (snake_case) - also a typo
  - `new_task_cron` (snake_case)
- **Impact**: Inconsistent naming makes tasks harder to find and reference
- **Fix**: Standardize on one naming convention (recommend kebab-case to match `fix-cli`)

### Documentation Issues

#### 11. 📝 Incomplete Documentation References
**Location**: Multiple documentation files

- **Issue**: Some documentation references paths or examples that may not exist
- **Examples**:
  - References to `harbor_tasks/hello-world/` (doesn't exist)
  - Template references that might be outdated
- **Fix**: Audit all documentation and verify all referenced paths exist

#### 12. 📝 Missing Template File Documentation
**Location**: `template-task/` directory

- **Issue**: Documentation mentions `template-task/task.yaml` but file doesn't exist
- **Evidence**: Attempted to read file, got error
- **Impact**: Confusing for users trying to understand template structure
- **Fix**: Either create the file or update documentation to reflect actual template structure

#### 13. 📝 Inconsistent Terminology
**Location**: Throughout documentation

- **Issue**: Mixed usage of:
  - "Terminal-Bench" vs "Terminal Bench" vs "T-Bench" vs "TB"
  - "task" vs "Task" (capitalization)
- **Impact**: Inconsistent documentation, harder to search
- **Fix**: Standardize terminology (recommend "Terminal-Bench" consistently)

### Code Quality Issues

#### 14. 🔧 Error Handling Could Be Better
**Location**: `src/snorkel_tb_tasks/tasks.py`

- **Issue**: Generic error messages, no retry logic, no rollback
- **Impact**: Poor user experience when things go wrong
- **Fix**: Add detailed error messages, retry logic, and rollback mechanisms

#### 15. 🔧 Missing Type Hints in Some Places
**Location**: Various Python files

- **Issue**: Some functions might be missing complete type hints
- **Impact**: Less IDE support, harder to understand code
- **Fix**: Add comprehensive type hints (though most files seem to have them)

### Structural Issues

#### 16. 🏗️ Two Separate Task Formats Creates Complexity
**Location**: `tasks/` and `harbor_tasks/` directories

- **Issue**: Maintaining two formats increases complexity
- **Impact**: More code to maintain, potential for drift between formats
- **Note**: This is by design (Harbor integration requirement), but worth noting as a complexity source

#### 17. 🏗️ Template System Could Be More Flexible
**Location**: `template-task/` directory

- **Issue**: Fixed template structure limits customization
- **Impact**: Users can't easily create specialized task types
- **Note**: Already documented in `docs/known-issues.md`, but worth repeating

---

## ✅ Summary of Issues by Priority

### Must Fix (Critical)
1. ✅ Python version documentation mismatch
2. ✅ Directory name typo: `fix_crod` → `fix_cron`
3. ✅ README.md path typo: `annotated_task` → `annotated_tasks`
4. ✅ Code comment typo: "Windoes" → "Windows"
5. ✅ Duplicate documentation: AGENTS.md vs CLAUDE.md

### Should Fix (Medium Priority)
6. ⚠️ Harbor migration risk (loses data on failure)
7. ⚠️ Hardcoded paths ignore parameters
8. ⚠️ Missing example in harbor_tasks/hello-world
9. ⚠️ Python version inconsistency in Harbor tasks
10. ⚠️ Inconsistent task naming conventions

### Nice to Fix (Low Priority)
11. 📝 Incomplete documentation references
12. 📝 Missing template file documentation
13. 📝 Inconsistent terminology
14. 🔧 Better error handling
15. 🔧 Additional type hints

---

## 📊 Project Health Score

- **Critical Issues**: 5 found
- **Medium Issues**: 5 found
- **Low Priority Issues**: 5 found
- **Overall**: Generally healthy project with some inconsistencies that should be addressed

---

## 🎯 Recommended Action Plan

### Immediate Actions (Do First)
1. Fix typo in `harbor_tasks/fix_crod` → rename to `fix_cron`
2. Fix README.md path typo
3. Fix Python version documentation
4. Fix "Windoes" typo in wizard.py
5. Resolve AGENTS.md/CLAUDE.md duplication

### Short-term Actions (This Week)
6. Fix hardcoded paths in tasks.py
7. Add error handling for Harbor migration
8. Standardize Python versions in Harbor tasks
9. Standardize task naming conventions

### Long-term Actions (This Month)
10. Audit and fix all documentation references
11. Improve error messages throughout codebase
12. Add missing template documentation
13. Standardize terminology across all docs

---

## 📚 Additional Notes

- The project has comprehensive documentation in the `docs/` directory
- Known issues are already documented in `docs/known-issues.md` (good practice!)
- The codebase follows modern Python practices (type hints, etc.)
- Overall structure is clean and well-organized

---

*Last Updated: Generated from codebase analysis*
*Total Issues Found: 15*
*Critical Issues: 5*
