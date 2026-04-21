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

## Test Quality Standards

This section provides a comprehensive checklist of qualities that make tests "great". These standards ensure tests are thorough, reliable, and maintainable. Apply these qualities selectively based on the specific requirements of each test case - not all qualities need to be tested for every function.

### 1. Input Handling

**Valid inputs**
- Test all documented input formats and values
- Verify correct processing of expected data types

**Invalid inputs**
- Test malformed data, wrong types, out-of-range values
- Ensure graceful handling of unexpected input formats

**Empty / null / missing**
- Test with empty strings, null values, missing parameters
- Verify appropriate defaults or error handling

**Boundary values (min, max, off-by-one)**
- Test minimum and maximum valid values
- Test edge cases like zero, negative values where applicable

**Correct type, wrong semantics**
- Test valid data types with invalid meanings
- Example: Valid string that's not a valid email format

**Unexpected but legal formats**
- Test alternative valid representations of the same data
- Example: Different date formats, case variations

### 2. Output & Side Effects

**Correct output values**
- Verify exact expected results for given inputs
- Test output precision and formatting

**Output format & schema**
- Ensure outputs match specified schemas or formats
- Validate JSON structures, file formats, API responses

**Ordering guarantees**
- Test that ordered outputs maintain correct sequence
- Verify sorting and grouping behaviors

**Precision / rounding**
- Test numerical precision requirements
- Verify rounding behaviors match specifications

**Idempotency (repeat calls)**
- Test that repeated identical operations produce same results
- Verify no accumulation of side effects

**File / DB / network side effects**
- Test file creation, modification, deletion
- Verify database state changes
- Check network requests and responses

### 3. Error Handling

**Typed errors (distinct failure modes)**
- Test specific error types for different failure scenarios
- Verify appropriate error messages for each error type

**Propagation vs handling**
- Test when errors should be caught vs. propagated
- Verify error context is preserved through call stacks

**Recoverable vs fatal errors**
- Test handling of temporary vs. permanent failures
- Verify appropriate retry or recovery mechanisms

**Retryable vs non-retryable**
- Test retry logic for transient failures
- Verify non-retryable errors fail fast

**Error messages (actionable, not vague)**
- Test that error messages help users fix issues
- Avoid generic "something went wrong" messages

**No silent failures**
- Ensure all error conditions are reported
- Test that exceptions aren't swallowed inappropriately

**No swallowed exceptions**
- Verify exceptions aren't caught and ignored
- Test proper error propagation

### 4. Edge Cases

**First run / cold start**
- Test behavior on initial execution
- Verify setup and initialization procedures

**Last element / empty collection**
- Test processing of final items in collections
- Verify handling of empty datasets

**Already-exists / never-existed**
- Test operations on existing vs. non-existing resources
- Verify appropriate create vs. update logic

**Partial state / interrupted execution**
- Test recovery from incomplete operations
- Verify state consistency after interruptions

**Re-entrancy**
- Test ability to call functions multiple times safely
- Verify no corruption from concurrent or repeated calls

**Duplicate requests**
- Test handling of identical repeated requests
- Verify appropriate deduplication or rejection

**Race conditions**
- Test timing-dependent behaviors
- Verify atomic operations where required

### 5. Negative Testing

**Invalid inputs**
- Test all invalid input scenarios
- Verify appropriate rejection or sanitization

**Unauthorized access**
- Test permission and authentication failures
- Verify security boundaries

**Corrupt data**
- Test handling of malformed or corrupted inputs
- Verify data validation and repair mechanisms

**Broken dependencies**
- Test failure of external services or libraries
- Verify graceful degradation

**Misconfiguration**
- Test invalid configuration scenarios
- Verify configuration validation

**Malicious or adversarial usage**
- Test injection attempts, buffer overflows
- Verify input sanitization and security measures

### 6. State Management

**State transitions**
- Test valid state changes
- Verify state machine correctness

**Invalid state transitions**
- Test attempts to make invalid state changes
- Verify rejection of impossible transitions

**Rollback behavior**
- Test failure recovery and state restoration
- Verify atomic operations

**Consistency after failure**
- Test that failures don't leave system in invalid states
- Verify cleanup procedures

**Atomicity (all-or-nothing)**
- Test that operations complete fully or not at all
- Verify transaction-like behaviors

**Persistence correctness**
- Test that state survives restarts
- Verify data durability requirements

### 7. Invariants

**Things that must never change**
- Test fundamental business rules
- Verify constraints that must always hold

**Conservation laws (money, counts, totals)**
- Test that quantities are conserved across operations
- Verify balance and inventory calculations

**Referential integrity**
- Test relationships between data entities
- Verify foreign key and dependency constraints

**Monotonic guarantees**
- Test that values only increase or decrease as expected
- Verify ordering constraints over time

**Data integrity constraints**
- Test database constraints and validations
- Verify schema compliance

### 8. Time-Related Cases

**Timeouts**
- Test timeout handling for long-running operations
- Verify appropriate failure modes

**Expiry boundaries**
- Test behavior at expiration times
- Verify boundary condition handling

**Clock skew**
- Test scenarios with incorrect system time
- Verify time-based logic robustness

**Timezone differences**
- Test operations across time zones
- Verify time handling correctness

**DST changes**
- Test daylight saving time transitions
- Verify time calculations during DST changes

**Scheduling drift**
- Test long-running scheduled operations
- Verify timing accuracy over extended periods

### 9. Resource Constraints

**Memory limits**
- Test behavior under memory pressure
- Verify appropriate memory usage patterns

**Disk full**
- Test disk space exhaustion scenarios
- Verify graceful handling of storage limits

**File permissions**
- Test insufficient permission scenarios
- Verify appropriate access control

**Network unavailable**
- Test network failure conditions
- Verify offline operation capabilities

**Slow dependencies**
- Test performance with slow external services
- Verify timeout and fallback behaviors

**Throttling / rate limits**
- Test rate limiting behaviors
- Verify appropriate backoff strategies

### 10. Concurrency & Parallelism

**Race conditions**
- Test concurrent access to shared resources
- Verify thread safety

**Deadlocks**
- Test potential deadlock scenarios
- Verify deadlock prevention or detection

**Lost updates**
- Test concurrent modification scenarios
- Verify data consistency

**Ordering under concurrency**
- Test operation ordering in parallel execution
- Verify causal consistency

**Lock contention**
- Test performance under high contention
- Verify efficient locking strategies

**Double execution**
- Test protection against duplicate execution
- Verify idempotency in concurrent scenarios

### 11. Determinism & Stability

**Same input → same output**
- Test reproducible results for identical inputs
- Verify deterministic behavior

**No reliance on system clock**
- Test independence from current time
- Verify time-invariant operations

**No hidden randomness**
- Test deterministic algorithms
- Verify reproducible random sequences where used

**No environment leaks**
- Test isolation from environment variables
- Verify hermetic execution

**Repeatable runs**
- Test that operations can be run multiple times safely
- Verify cleanup and reset behaviors

### 12. Observability

**Logs emitted on success/failure**
- Test appropriate logging for all outcomes
- Verify log levels and content

**Error context present**
- Test that errors include sufficient context
- Verify debugging information availability

**Metrics updated correctly**
- Test metric collection and reporting
- Verify measurement accuracy

**Trace continuity**
- Test distributed tracing across components
- Verify request correlation

**Debuggability post-failure**
- Test that failures provide debugging information
- Verify error reproduction capabilities

### 13. Security-Related Cases

**Authentication**
- Test authentication mechanisms
- Verify identity verification

**Authorization**
- Test permission and access control
- Verify security boundaries

**Input sanitization**
- Test protection against injection attacks
- Verify input validation

**Injection vectors**
- Test SQL injection, XSS, command injection
- Verify sanitization effectiveness

**Privilege boundaries**
- Test privilege escalation scenarios
- Verify security model correctness

**Data exposure on errors**
- Test that errors don't leak sensitive information
- Verify secure error handling

### 14. Compatibility & Integration

**API contract adherence**
- Test API compliance with specifications
- Verify interface correctness

**Backward compatibility**
- Test compatibility with older versions
- Verify migration and upgrade paths

**Version mismatches**
- Test behavior with version conflicts
- Verify appropriate error handling

**Dependency behavior changes**
- Test resilience to dependency updates
- Verify version pinning effectiveness

**External system failures**
- Test integration point failures
- Verify fallback and recovery mechanisms

### 15. Test Quality Itself

**Tests fail for real bugs**
- Ensure tests catch actual defects
- Avoid testing implementation details

**Tests don't encode implementation**
- Test behavior, not internal code structure
- Maintain test validity across refactors

**Tests are readable**
- Use clear, descriptive test names
- Include helpful comments and documentation

**Tests are minimal**
- Avoid unnecessary test code
- Focus on essential verification

**Tests are deterministic**
- Ensure tests produce consistent results
- Avoid flaky or timing-dependent tests

**Tests don't lie**
- Test actual behavior, not assumptions
- Keep tests synchronized with code changes

## Test Performance and Optimization

### Test Execution Optimization
- **Parallel Test Execution**: Use `pytest-xdist` for parallel execution
- **Test Isolation**: Ensure tests don't depend on each other
- **Mock External Dependencies**: Avoid slow external service calls
- **Selective Test Running**: Use markers to run relevant tests only

### Performance Testing

#### Performance Test Types
- **Load Testing**: Test system behavior under normal and peak loads
- **Stress Testing**: Test system limits and failure points
- **Scalability Testing**: Test performance as system size increases
- **Endurance Testing**: Test system stability over extended periods

#### Performance Metrics
- **Response Time**: Time for operations to complete
- **Throughput**: Number of operations per unit time
- **Resource Utilization**: CPU, memory, disk, and network usage
- **Error Rate**: Percentage of failed operations under load

#### Performance Testing Tools
```bash
# Using pytest-benchmark for micro-benchmarks
uv run pytest tests/ --benchmark-only
uv run pytest tests/ --benchmark-compare

# Load testing with locust (if installed)
locust -f locustfile.py

# Memory profiling
uv run pytest tests/ --memray
```

#### Performance Testing Best Practices
- **Baseline Measurements**: Establish performance baselines before optimization
- **Realistic Test Data**: Use production-like data volumes and patterns
- **Gradual Load Increases**: Ramp up load gradually to identify breaking points
- **Monitor System Resources**: Track CPU, memory, disk I/O, and network usage
- **Statistical Significance**: Run tests multiple times for reliable results

#### Performance Regression Detection
```python
# Example performance test with regression detection
@pytest.mark.performance
def test_task_creation_performance(benchmark):
    """Test task creation performance doesn't regress."""
    def create_task():
        # Task creation logic
        wizard = SnorkelWizard(
            tasks_dir=temp_dir,
            task_id="perf-test-task",
            instruction="Performance test task",
            category="software-engineering",
            difficulty="easy"
        )
        wizard.run()

    # Benchmark with automatic regression detection
    result = benchmark(create_task)

    # Assert performance requirements
    assert result.stats.mean < 5.0  # Should complete in under 5 seconds
    assert result.stats.stddev < 0.5  # Low variance indicates stability
```

## Test Maintenance and Evolution

### Test Refactoring
- **Regular Test Review**: Periodically review and update tests
- **Remove Obsolete Tests**: Delete tests for removed functionality
- **Consolidate Duplicate Tests**: Merge similar tests to reduce maintenance burden
- **Update Test Data**: Keep test data current with application changes

### Test Debt Management
- **Identify Test Debt**: Track slow, flaky, or hard-to-maintain tests
- **Prioritize Fixes**: Address high-impact test issues first
- **Refactor Incrementally**: Improve tests gradually during development
- **Automate Test Maintenance**: Use tools to detect and fix common issues

### Test Documentation Updates
- **Keep Examples Current**: Update code examples in tests and documentation
- **Document Test Intent**: Ensure test names and docstrings explain purpose
- **Maintain Test Comments**: Update comments when test logic changes
- **Version Test Dependencies**: Pin and document external test dependencies

## Troubleshooting Test Issues

### Common Test Problems

#### Flaky Tests
**Symptoms**: Tests pass sometimes, fail others without code changes
**Causes**: Race conditions, timing dependencies, external service variability
**Solutions**:
- Add proper synchronization
- Use deterministic test data
- Mock external dependencies
- Increase timeouts appropriately

#### Slow Tests
**Symptoms**: Tests take too long to run, slowing development feedback
**Causes**: Heavy I/O operations, complex setup, inefficient algorithms
**Solutions**:
- Mock slow operations
- Use fixtures for expensive setup
- Optimize test algorithms
- Run slow tests separately

#### Brittle Tests
**Symptoms**: Tests break frequently with minor code changes
**Causes**: Testing implementation details, tight coupling, over-specification
**Solutions**:
- Test behavior, not implementation
- Use appropriate abstraction levels
- Avoid testing private methods
- Use contracts over concrete implementations

### Debugging Failed Tests

#### Test Failure Analysis
```bash
# Run specific failing test with verbose output
uv run pytest tests/test_specific.py::TestClass::test_method -v -s

# Run with debugging enabled
uv run pytest tests/ --pdb

# Generate detailed failure reports
uv run pytest tests/ --tb=long --capture=no
```

#### Test Isolation Techniques
- **Use Clean Fixtures**: Ensure each test starts with a clean state
- **Avoid Test Interdependencies**: Tests should not rely on each other
- **Mock External Services**: Isolate tests from external dependencies
- **Use Temporary Resources**: Create isolated test environments

#### Test Debugging Tools
```python
# Add debugging prints
def test_problematic_function():
    result = function_under_test()
    print(f"Debug: result = {result}")  # Temporary debug output
    assert result == expected

# Use pytest fixtures for debugging setup
@pytest.fixture
def debug_setup():
    # Setup debug environment
    logging.basicConfig(level=logging.DEBUG)
    yield
    # Cleanup debug setup

# Interactive debugging
@pytest.mark.skip(reason="Debug test - remove when fixed")
def test_debug_interactive():
    import pdb; pdb.set_trace()
    # Manual debugging session
```

## Advanced Testing Topics

### Property-Based Testing
```python
# Using hypothesis for property-based testing
import hypothesis
from hypothesis import given, strategies as st

@given(
    task_id=st.text(min_size=1, max_size=50),
    instruction=st.text(min_size=1, max_size=1000)
)
def test_task_creation_properties(task_id, instruction):
    """Test task creation properties hold for various inputs."""
    # Property: Task creation should never crash
    try:
        wizard = SnorkelWizard(
            tasks_dir=temp_dir,
            task_id=task_id,
            instruction=instruction,
            category="software-engineering",
            difficulty="easy"
        )
        wizard.run()
    except Exception as e:
        # Should handle invalid inputs gracefully
        assert isinstance(e, (ValueError, TypeError))

    # Property: Valid tasks should be created successfully
    if is_valid_task_id(task_id) and is_valid_instruction(instruction):
        assert task_directory_exists(task_id)
```

### Mutation Testing
```bash
# Using mutmut for mutation testing
# Install: uv add mutmut

# Run mutation tests
mutmut run --paths-to-mutate src/ --tests-dir tests/

# Check mutation coverage
mutmut results

# Generate HTML report
mutmut html
```

### Fuzz Testing
```python
# Using atheris for fuzz testing (if applicable)
import atheris

def test_fuzz_task_creation(input_bytes):
    """Fuzz test task creation with random inputs."""
    fdp = atheris.FuzzedDataProvider(input_bytes)

    try:
        task_id = fdp.ConsumeString(50)
        instruction = fdp.ConsumeString(1000)

        wizard = SnorkelWizard(
            tasks_dir=temp_dir,
            task_id=task_id,
            instruction=instruction,
            category="software-engineering",
            difficulty="easy"
        )
        wizard.run()
    except (ValueError, TypeError, UnicodeDecodeError):
        # Expected exceptions for invalid inputs
        pass
    except Exception as e:
        # Unexpected exceptions should be investigated
        raise AssertionError(f"Unexpected exception: {e}")

# Run fuzz test
atheris.Setup(sys.argv, test_fuzz_task_creation)
atheris.Fuzz()
```

## Test Metrics and Reporting

### Test Health Metrics
- **Test Pass Rate**: Percentage of tests passing
- **Test Execution Time**: Average time to run test suite
- **Test Coverage Trends**: Coverage changes over time
- **Test Flakiness Rate**: Percentage of flaky tests

### Automated Reporting
```yaml
# GitHub Actions test reporting
- name: Generate test report
  run: |
    uv run pytest tests/ --junitxml=test-results.xml
    uv run pytest tests/ --cov=snorkel_tb_tasks --cov-report=xml

- name: Upload coverage reports
  uses: codecov/codecov-action@v3
  with:
    file: ./coverage.xml

- name: Publish test results
  uses: dorny/test-reporter@v1
  with:
    name: Test Results
    path: test-results.xml
    reporter: java-junit
```

### Test Dashboard Integration
- **Real-time Metrics**: Live test pass/fail status
- **Historical Trends**: Test performance over time
- **Failure Analysis**: Common failure patterns and root causes
- **Coverage Visualization**: Interactive coverage reports

This comprehensive testing framework ensures the Snorkel Terminal-Bench Tasks system maintains high quality and reliability through rigorous, well-structured testing practices.
