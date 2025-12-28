# Testing Documentation

## Overview

This document provides comprehensive testing strategy, procedures, and guidelines for the Snorkel Terminal-Bench Tasks system. It covers unit testing, integration testing, validation testing, and quality assurance procedures to ensure system reliability and correctness.

## Test Strategy

### Testing Philosophy

**Primary Goals**:
- Ensure task creation works reliably across different environments
- Validate task quality and completeness automatically
- Prevent regressions in core functionality
- Maintain high standards for task submissions
- Provide automated quality assurance for contributors

**Testing Principles**:
- **Test Pyramid**: More unit tests, fewer integration tests, minimal end-to-end tests
- **Fast Feedback**: Tests should run quickly to enable rapid development
- **Reliability**: Tests should be deterministic and not flaky
- **Coverage**: Focus on critical paths and edge cases
- **Maintainability**: Tests should be easy to understand and modify

### Testing Levels

#### 1. Unit Testing
**Scope**: Individual functions and methods in isolation
**Purpose**: Verify correct behavior of small, focused components
**Speed**: Fast (milliseconds to seconds)
**Frequency**: Run on every code change

#### 2. Integration Testing
**Scope**: Interaction between components and external systems
**Purpose**: Verify component integration works correctly
**Speed**: Medium (seconds to minutes)
**Frequency**: Run on pull requests and scheduled builds

#### 3. Validation Testing
**Scope**: Task structure and content validation
**Purpose**: Ensure tasks meet quality standards and requirements
**Speed**: Fast (seconds)
**Frequency**: Run on all task submissions

#### 4. End-to-End Testing
**Scope**: Complete workflows from CLI to task execution
**Purpose**: Verify complete system functionality
**Speed**: Slow (minutes to hours)
**Frequency**: Run on release candidates and scheduled builds

## Test Types and Implementation

### Unit Tests

#### CLI Command Testing
**File**: `tests/snorkel_tb_tasks/test_cli.py`
**Framework**: `typer.testing.CliRunner` + `pytest`
**Coverage**: CLI command parsing, parameter validation, basic execution

**Test Example**:
```python
from typer.testing import CliRunner
from snorkel_tb_tasks.main import app

runner = CliRunner()

def test_tasks_create_harbor():
    """Test the tasks create command."""
    # Setup wizard configuration
    wizard_config = Path.home() / ".cache/terminal-bench/wizard.json"
    if not wizard_config.parent.exists():
        wizard_config.parent.mkdir(parents=True)
    with open(wizard_config, "w") as f:
        json.dump({"skip_terminal_bench_overview": True}, f)
    
    # Simulate user input
    input = "my-first-task\n"
    input += "Create a file called /app/hello.txt. Write 'Hello, world!' to it.\n"
    input += "END\n"
    input += "2\n"
    input += "tag1\n"
    input += "easy\n"
    input += "120\n"
    input += "60\n"
    
    # Execute command
    result = runner.invoke(app, ["tasks", "create"], input=input)
    
    # Validate results
    assert result.exit_code == 0, result.output
    assert "Task created successfully" in result.output
    
    # Verify file creation
    assert Path("harbor_tasks/my-first-task/task.toml").exists()
    assert Path("harbor_tasks/my-first-task/instruction.md").exists()
    assert Path("harbor_tasks/my-first-task/solution/solve.sh").exists()
    
    # Cleanup
    shutil.rmtree("harbor_tasks/my-first-task")
```

#### Template Processing Tests
**Purpose**: Verify template file generation and variable substitution
**Coverage**: Template copying, content generation, file validation

**Test Structure**:
```python
def test_template_processing():
    """Test that templates are processed correctly."""
    # Setup
    with tempfile.TemporaryDirectory() as temp_dir:
        wizard = SnorkelWizard(
            tasks_dir=Path(temp_dir),
            task_id="test-task",
            instruction="Test instruction",
            category="software-engineering",
            difficulty="easy"
        )
        
        # Execute
        wizard.run()
        
        # Verify structure
        task_dir = Path(temp_dir) / "test-task"
        assert (task_dir / "task.yaml").exists()
        assert (task_dir / "Dockerfile").exists()
        assert (task_dir / "solution.sh").exists()
        
        # Verify content
        task_yaml = yaml.safe_load((task_dir / "task.yaml").read_text())
        assert task_yaml["instruction"] == "Test instruction"
        assert task_yaml["category"] == "software-engineering"
        assert task_yaml["difficulty"] == "easy"
```

#### Configuration Management Tests
**Purpose**: Verify wizard configuration loading and saving
**Coverage**: Configuration file I/O, default values, user preferences

### Integration Tests

#### Harbor Migration Testing
**Purpose**: Verify integration with Harbor task management system
**Coverage**: Format conversion, directory restructuring, metadata transformation

**Test Considerations**:
- Mock Harbor migration to avoid external dependencies
- Test format conversion accuracy
- Verify error handling for migration failures

#### Terminal-Bench Framework Integration
**Purpose**: Verify compatibility with Terminal-Bench base classes
**Coverage**: Wizard inheritance, enum usage, framework compatibility

#### External Dependency Testing
**Purpose**: Verify behavior with external systems
**Coverage**: Network failures, service unavailability, dependency conflicts

### Validation Testing

#### Task Field Validation
**Script**: `scripts_bash/validate-task-fields.sh`
**Purpose**: Ensure all required fields present and valid
**Coverage**: Field presence, value validation, constraint checking

**Validation Rules Tested**:
```bash
# Required fields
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

# Value constraints
- category ∈ {system-administration, build-and-dependency-management, ...}
- difficulty ∈ {easy, medium, hard, unknown}
- time_estimates ∈ {positive integers} ∪ {null}
```

**Test Coverage**:
```bash
# Test missing fields
test_missing_field() {
    local missing_field="$1"
    # Create task with missing field
    # Run validation
    # Verify error reported
}

# Test invalid values
test_invalid_value() {
    local field="$1"
    local invalid_value="$2"
    # Create task with invalid value
    # Run validation
    # Verify error reported
}

# Test valid tasks
test_valid_task() {
    # Create properly formatted task
    # Run validation
    # Verify success
}
```

#### Quality Assurance Testing
**Scripts**: Various validation scripts in `scripts_bash/`
**Purpose**: Comprehensive task quality validation

**Quality Checks**:
- **Canary String Verification**: Ensure terminal-bench canary strings present
- **Dockerfile Validation**: Check for security issues and best practices
- **Test-File References**: Ensure test files reference correct paths
- **Task Size Monitoring**: Detect oversized tasks
- **Anti-cheating Measures**: Verify no hardcoded solutions

### End-to-End Testing

#### Complete Task Creation Workflow
**Purpose**: Test full task creation from CLI to validation
**Coverage**: End-to-end user experience

**Test Workflow**:
1. User invokes `stb tasks create`
2. Interactive wizard collects metadata
3. Task structure generated from templates
4. Validation scripts run
5. Harbor migration executed
6. Final verification of outputs

#### Multi-Environment Testing
**Purpose**: Verify compatibility across different environments
**Coverage**: Different OS, Python versions, dependency versions

## How to Run Tests

### Unit Tests

#### Run All Unit Tests
```bash
# Using pytest directly
pytest tests/

# Using UV
uv run pytest tests/

# With coverage
uv run pytest tests/ --cov=snorkel_tb_tasks

# With specific markers
uv run pytest tests/ -m "not slow"
```

#### Run Specific Test Files
```bash
# Test CLI functionality
uv run pytest tests/snorkel_tb_tasks/test_cli.py -v

# Test specific function
uv run pytest tests/snorkel_tb_tasks/test_cli.py::test_tasks_create_harbor -v
```

#### Test Configuration
**pytest.ini**:
```ini
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --tb=short"
markers = [
    "slow: marks tests as slow (deselect with '-m \"not slow\"')",
    "integration: marks tests as integration tests",
    "unit: marks tests as unit tests",
]
```

### Integration Tests

#### Run Integration Tests
```bash
# Run integration tests only
uv run pytest tests/ -m integration

# Run with Docker
uv run pytest tests/integration/ --docker
```

#### External Service Testing
```bash
# Test with real Harbor integration (if available)
HARBOR_INTEGRATION_TEST=1 uv run pytest tests/integration/test_harbor.py

# Test with mocked external services
uv run pytest tests/integration/ -m "not external"
```

### Validation Tests

#### Run All Validation Scripts
```bash
# Run field validation on all tasks
./scripts_bash/validate-task-fields.sh

# Run specific validation
./scripts_bash/check-dockerfile-references.sh
./scripts_bash/check-run-tests-sh-sanity.sh
./scripts_bash/check-task-absolute-path.sh
```

#### Task-Specific Validation
```bash
# Validate specific task
./scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml

# Validate multiple tasks
./scripts_bash/validate-task-fields.sh task1.yaml task2.yaml
```

### End-to-End Tests

#### Complete Workflow Testing
```bash
# Test complete task creation
uv run stb tasks create e2e-test \
    --instruction "End-to-end test task" \
    --category software-engineering \
    --difficulty easy

# Verify outputs
ls -la tasks/e2e-test/
ls -la harbor_tasks/e2e-test/

# Run validation
./scripts_bash/validate-task-fields.sh tasks/e2e-test/task.yaml

# Cleanup
rm -rf tasks/e2e-test harbor_tasks/e2e-test
```

## How to Add New Tests

### Adding Unit Tests

#### Test File Structure
```python
# tests/test_new_feature.py
import pytest
from pathlib import Path
from snorkel_tb_tasks.module import function_to_test

class TestNewFeature:
    """Test cases for new feature."""
    
    def test_basic_functionality(self):
        """Test basic functionality."""
        # Arrange
        input_data = "test_input"
        expected_output = "expected_result"
        
        # Act
        actual_output = function_to_test(input_data)
        
        # Assert
        assert actual_output == expected_output
    
    def test_edge_cases(self):
        """Test edge cases and error conditions."""
        # Test with None
        with pytest.raises(ValueError):
            function_to_test(None)
        
        # Test with empty string
        result = function_to_test("")
        assert result is not None
    
    @pytest.mark.parametrize("input_val,expected", [
        ("case1", "result1"),
        ("case2", "result2"),
        ("case3", "result3"),
    ])
    def test_parametrized(self, input_val, expected):
        """Test multiple input/output combinations."""
        result = function_to_test(input_val)
        assert result == expected
```

#### Test Naming Conventions
- **File names**: `test_<module_name>.py`
- **Class names**: `Test<ClassName>`
- **Function names**: `test_<functionality>_<scenario>`
- **Test descriptions**: Use docstrings to explain what is being tested

### Adding Integration Tests

#### Integration Test Structure
```python
# tests/integration/test_harbor_integration.py
import pytest
from unittest.mock import patch, MagicMock
from snorkel_tb_tasks.tasks import create_task

@pytest.mark.integration
class TestHarborIntegration:
    """Test Harbor integration functionality."""
    
    @patch('harbor.cli.tasks.migrate')
    def test_successful_migration(self, mock_migrate):
        """Test successful Harbor migration."""
        # Arrange
        mock_migrate.return_value = None  # Successful migration
        
        # Act
        result = create_task(task_id="test-task", instruction="Test")
        
        # Assert
        mock_migrate.assert_called_once()
        assert result.success is True
    
    @patch('harbor.cli.tasks.migrate')
    def test_migration_failure(self, mock_migrate):
        """Test Harbor migration failure handling."""
        # Arrange
        mock_migrate.side_effect = Exception("Network error")
        
        # Act
        result = create_task(task_id="test-task", instruction="Test")
        
        # Assert
        assert result.success is False
        assert "Network error" in result.error_message
```

### Adding Validation Tests

#### Validation Script Tests
```bash
#!/bin/bash
# tests/validate-task-fields-test.sh

# Test validation script behavior
test_validate_missing_field() {
    echo "Testing missing field validation..."
    
    # Create task with missing instruction
    cat > test-task.yaml << EOF
author_name: test
author_email: test@test.com
difficulty: easy
category: software-engineering
tags: []
EOF
    
    # Run validation
    output=$(./scripts_bash/validate-task-fields.sh test-task.yaml 2>&1)
    
    # Verify error reported
    assert_contains "$output" "missing required field: instruction"
    
    # Cleanup
    rm -f test-task.yaml
}

test_validate_invalid_category() {
    echo "Testing invalid category validation..."
    
    # Create task with invalid category
    cat > test-task.yaml << EOF
instruction: Test instruction
author_name: test
author_email: test@test.com
difficulty: easy
category: invalid-category
tags: []
EOF
    
    # Run validation
    output=$(./scripts_bash/validate-task-fields.sh test-task.yaml 2>&1)
    
    # Verify error reported
    assert_contains "$output" "invalid category: invalid-category"
    
    # Cleanup
    rm -f test-task.yaml
}

# Run all tests
test_validate_missing_field
test_validate_invalid_category
echo "All validation tests passed"
```

## Test Data and Fixtures

### Test Fixtures
```python
# tests/conftest.py
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import MagicMock

@pytest.fixture
def temp_dir():
    """Create temporary directory for tests."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)

@pytest.fixture
def wizard_config():
    """Create wizard configuration for tests."""
    config_dir = Path.home() / ".cache" / "terminal-bench"
    config_dir.mkdir(parents=True, exist_ok=True)
    
    config_file = config_dir / "wizard.json"
    config_data = {"skip_terminal_bench_overview": True}
    
    with open(config_file, "w") as f:
        json.dump(config_data, f)
    
    yield config_file
    
    # Cleanup
    if config_file.exists():
        config_file.unlink()

@pytest.fixture
def sample_task_metadata():
    """Provide sample task metadata for testing."""
    return {
        "task_id": "test-task",
        "instruction": "Create a test file",
        "category": "software-engineering",
        "difficulty": "easy",
        "tags": ["test", "example"],
        "expert_time_estimate_min": 30,
        "junior_time_estimate_min": 60,
        "author_name": "test-user",
        "author_email": "test@example.com"
    }

@pytest.fixture
def mock_harbor_migration():
    """Mock Harbor migration for testing."""
    with patch('harbor.cli.tasks.migrate') as mock_migrate:
        mock_migrate.return_value = None
        yield mock_migrate
```

### Test Data Files
```
tests/data/
├── valid-task/
│   ├── task.yaml
│   ├── Dockerfile
│   ├── solution.sh
│   └── tests/
│       └── test_outputs.py
├── invalid-task-missing-field/
│   └── task.yaml (missing instruction)
├── invalid-task-bad-category/
│   └── task.yaml (invalid category)
└── edge-cases/
    ├── empty-tags.yaml
    ├── null-time-estimates.yaml
    └── special-characters.yaml
```

## Test Coverage and Metrics

### Coverage Goals
- **Unit Tests**: >90% line coverage
- **Integration Tests**: >80% line coverage
- **Overall Coverage**: >85% line coverage

### Coverage Measurement
```bash
# Generate coverage report
uv run pytest tests/ --cov=snorkel_tb_tasks --cov-report=html --cov-report=term

# View coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

### Coverage Exclusions
```python
# pytest.ini
[tool.pytest.ini_options]
addopts = [
    "--cov=snorkel_tb_tasks",
    "--cov-report=html",
    "--cov-report=term-missing",
    "--cov-fail-under=85"
]
```

## Continuous Integration Testing

### GitHub Actions Integration
```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.12, 3.13]
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install UV
      run: pip install uv
    
    - name: Install dependencies
      run: uv sync
    
    - name: Run unit tests
      run: uv run pytest tests/ -m "not slow"
    
    - name: Run integration tests
      run: uv run pytest tests/ -m integration
    
    - name: Run validation scripts
      run: |
        ./scripts_bash/validate-task-fields.sh
        ./scripts_bash/check-dockerfile-references.sh
    
    - name: Generate coverage report
      run: uv run pytest tests/ --cov=snorkel_tb_tasks --cov-report=xml
```

## Test Performance and Optimization

### Test Execution Optimization
- **Parallel Test Execution**: Use `pytest-xdist` for parallel execution
- **Test Isolation**: Ensure tests don't depend on each other
- **Mock External Dependencies**: Avoid slow external service calls
- **Selective Test Running**: Use markers to run relevant tests only

### Performance Testing
