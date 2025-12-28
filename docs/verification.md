# Verification Documentation

## Overview

This document provides comprehensive verification procedures to confirm that the Snorkel Terminal-Bench Tasks system is working correctly. It includes health checks, log inspection, metrics monitoring, and verification of expected outputs to ensure system reliability and proper functionality.

## System Health Checks

### Installation Verification

#### Basic CLI Functionality
**Purpose**: Verify CLI commands are accessible and functional
**Command**: `uv run stb --help`
**Expected Output**:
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

**Success Criteria**:
- Command executes without errors
- Help text displays correctly
- All expected commands visible

**Failure Indicators**:
- "command not found" errors
- Import errors or module not found
- Incomplete help text

#### Dependency Verification
**Purpose**: Verify all required dependencies are installed
**Command**: `uv run python -c "import typer, terminal_bench, harbor; print('All dependencies OK')"`
**Expected Output**: `All dependencies OK`

**Success Criteria**:
- No import errors
- All three packages import successfully
- No version conflicts

**Failure Indicators**:
- ModuleNotFoundError for any dependency
- Version incompatibility warnings
- Import path errors

#### Template Directory Check
**Purpose**: Verify template files are present and accessible
**Command**: `ls -la template-task/`
**Expected Output**:
```
total 24
drwxr-xr-x 8 user group 272 Dec 22 02:00 .
drwxr-xr-x 8 user group 448 Dec 22 02:00 ..
-rw-r--r-- 1 user group 1234 Dec 22 02:00 Dockerfile
-rw-r--r-- 1  2:00 docker-compose.yaml
-rw-r--r-- 2:00 run-tests.sh
-rw-r--r-- 1 creation: test.txt
-rw-r--r--  2:00 solution.sh
-rw-r--r--  2:00 solution.yaml
drwxr-xr-x 3 user group 96 Dec 22 02:00 tests
```

**Success Criteria**:
- All template files present
- Readable permissions
- No corrupted files

**Failure Indicators**:
- Missing template files
- Permission denied errors
- Corrupted or empty files

### Task Creation Verification

#### Simple Task Creation Test
**Purpose**: Verify basic task creation functionality
**Command**:
```bash
uv run stb tasks create verification-test \
    --instruction "Create a test file called /app/test.txt with content 'verification successful'" \
    --category software-engineering \
    --difficulty easy \
    --tag verification --tag test
```

**Expected Output**:
```
Task created successfully
```

**Success Criteria**:
- Task created without errors
- Exit code 0
- Success message displayed

**Verification Steps**:
1. Check local task directory created: `ls -la tasks/verification-test/`
2. Check Harbor format created: `ls -la harbor_tasks/verification-test/`
3. Validate task.yaml content: `cat tasks/verification-test/task.yaml`
4. Verify file structure completeness

**File Structure Verification**:
```
tasks/verification-test/
├── task.yaml              # Task metadata
├── Dockerfile             # Execution environment
├── docker-compose.yaml    # Additional services
├── run-tests.sh          # Test execution script
├── solution.sh           # Reference solution
└── tests/
    └── test_outputs.py   # Validation tests
```

**Cleanup**: `rm -rf tasks/verification-test harbor_tasks/verification-test`

#### Interactive Wizard Test
**Purpose**: Verify interactive wizard functionality
**Setup**: Create wizard configuration to skip overview
```bash
mkdir -p ~/.cache/terminal-bench
echo '{"skip_terminal_bench_overview": true}' > ~/.cache/terminal-bench/wizard.json
```

**Test Input Sequence**:
```
interactive-test
Create a test file for verification
END
2
verification
easy
60
30
```

**Expected Behavior**:
- Wizard starts without errors
- Prompts appear in correct sequence
- User input processed correctly
- Task created successfully

**Success Criteria**:
- All prompts display correctly
- Input accepted and processed
- Final task structure valid
- No wizard crashes or hangs

### Validation System Verification

#### Field Validation Test
**Purpose**: Verify task field validation works correctly
**Command**: `./scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml`
**Expected Output**: `✅ All task.yaml files contain the required fields with valid values`

**Success Criteria**:
- Validation script executes without errors
- All required fields detected
- Valid tasks pass validation
- Invalid tasks fail with appropriate errors

**Test Invalid Task**:
```bash
# Create task with missing field
echo "author_name: test" > test-invalid.yaml
./scripts_bash/validate-task-fields.sh test-invalid.yaml
```

**Expected Error Output**:
```
❌ Error: test-invalid.yaml is missing required field: instruction
```

#### Quality Assurance Checks
**Purpose**: Verify additional quality checks
**Commands**:
```bash
./scripts_bash/check-dockerfile-references.sh
./scripts_bash/check-run-tests-sh-sanity.sh
./scripts_bash/check-task-absolute-path.sh
```

**Expected Output for All**: `✅ All [check type] are valid`

**Success Criteria**:
- All validation scripts run successfully
- No errors reported for valid tasks
- Appropriate errors for invalid content

## Log Inspection

### Application Logs

#### CLI Execution Logs
**Location**: Console output (stdout/stderr)
**Content**: Success messages, error reports, progress indicators

**Normal Operation Log Example**:
```
Task created successfully
✅ Local task structure created in tasks/verification-test/
✅ Harbor migration completed
✅ All validation checks passed
```

**Error Log Example**:
```
❌ Error: Template directory does not exist
Resolution: Check repository integrity, re-clone if necessary
```

**Debug Log Example** (if debug mode enabled):
```
[DEBUG] Initializing SnorkelWizard with task_id=verification-test
[DEBUG] Loading wizard configuration from ~/.cache/terminal-bench/wizard.json
[DEBUG] Template directory validated: /path/to/template-task
[DEBUG] Task structure generation completed
```

#### System Logs
**Location**: Operating system logs (varies by OS)
**Purpose**: System-level events and errors

**Log Locations**:
- **Linux**: `/var/log/syslog`, `/var/log/messages`
- **macOS**: `/var/log/system.log`
- **Windows**: Event Viewer logs

**Relevant Log Entries**:
- Docker daemon status
- File system permissions
- Network connectivity
- Process execution

### Configuration Logs

#### Wizard Configuration Logs
**Location**: `~/.cache/terminal-bench/wizard.json` changes
**Content**: User preferences, version info, settings

**Log Example**:
```json
{
    "wizard_version": "1.0",
    "last_category": "software-engineering",
    "default_difficulty": "easy",
    "author_name": "anonymous",
    "author_email": "anonymous"
}
```

**Monitoring**: Changes to configuration indicate user activity

#### Validation Logs
**Location**: Validation script output
**Content**: Field validation results, quality checks

**Log Analysis**:
```bash
# Check validation history
./scripts_bash/validate-task-fields.sh 2>&1 | tee validation.log

# Analyze validation results
grep -E "(Error|✅|❌)" validation.log
```

## Metrics and Performance Monitoring

### Task Creation Metrics

#### Creation Time Measurement
**Purpose**: Monitor task creation performance
**Command**:
```bash
time uv run stb tasks create perf-test \
    --instruction "Performance test task" \
    --category software-engineering \
    --difficulty easy
```

**Expected Performance**:
- **Simple task**: < 10 seconds
- **Complex task**: < 30 seconds
- **Harbor migration**: < 15 seconds

**Performance Alert Thresholds**:
- **Warning**: > 30 seconds
- **Critical**: > 60 seconds

#### Success Rate Monitoring
**Purpose**: Track task creation success rate
**Calculation**: `successful_creations / total_attempts * 100`

**Success Rate Targets**:
- **Target**: > 95%
- **Warning**: < 90%
- **Critical**: < 80%

**Monitoring Command**:
```bash
# Track success rate over time
echo "$(date): Attempting task creation" >> creation-metrics.log
if uv run stb tasks create metric-test --instruction "Metric test" --category software-engineering --difficulty easy > /dev/null 2>&1; then
    echo "$(date): SUCCESS" >> creation-metrics.log
else
    echo "$(date): FAILURE" >> creation-metrics.log
fi
rm -rf tasks/metric-test harbor_tasks/metric-test 2>/dev/null
```

### Validation Performance

#### Validation Speed Metrics
**Purpose**: Monitor validation script performance
**Command**:
```bash
time ./scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml
```

**Expected Performance**:
- **Single task validation**: < 1 second
- **Batch validation (10 tasks)**: < 5 seconds
- **Complete repository**: < 30 seconds

**Performance Monitoring**:
```bash
# Monitor validation times
for task in tasks/*/task.yaml; do
    echo "Validating $task..."
    start_time=$(date +%s.%N)
    ./scripts_bash/validate-task-fields.sh "$task"
    end_time=$(date +%s.%N)
    duration=$(echo "$end_time - $start_time" | bc)
    echo "Duration: $duration seconds"
done
```

### System Resource Monitoring

#### Disk Space Monitoring
**Purpose**: Ensure adequate disk space for task creation
**Command**: `df -h`
**Critical Thresholds**:
- **Warning**: < 1GB free
- **Critical**: < 500MB free

**Automated Check**:
```bash
# Check disk space before task creation
available_space=$(df /path/to/workspace | awk 'NR==2 {print $4}')
if [ "$available_space" -lt 1048576 ]; then  # 1GB in KB
    echo "WARNING: Low disk space ($available_space KB available)"
fi
```

#### Memory Usage Monitoring
**Purpose**: Monitor memory usage during task creation
**Command**: `ps aux | grep -E "(stb|uv|python)" | grep -v grep`

**Memory Thresholds**:
- **Normal**: < 500MB
- **Warning**: 500MB - 1GB
- **Critical**: > 1GB

## Known False Positives and False Negatives

### False Positives

#### Validation Script False Positives
**Issue**: Validation scripts may report errors for valid configurations
**Examples**:
1. **Category validation**: Valid custom categories flagged as invalid
2. **Time estimate validation**: Zero or negative values accepted when they should be rejected
3. **Path validation**: Absolute paths flagged as relative

**Mitigation**:
- Review validation logic for edge cases
- Test with various input formats
- Update validation rules based on real usage

#### Template Processing False Positives
**Issue**: Template validation may fail for legitimate template modifications
**Examples**:
- **Dockerfile validation**: Valid Dockerfile changes flagged as invalid
- **Test file references**: Correct path references flagged as incorrect

**Mitigation**:
- Maintain template compatibility
- Document template modification guidelines
- Provide validation override mechanisms

### False Negatives

#### Security Check False Negatives
**Issue**: Security validation may miss actual security issues
**Examples**:
1. **Hardcoded credentials**: May not detect all credential patterns
2. **Insecure file permissions**: May not catch all permission issues
3. **Network security**: May not detect all network-related vulnerabilities

**Mitigation**:
- Implement comprehensive security scanning
- Use external security tools for validation
- Regular security audits

#### Quality Check False Negatives
**Issue**: Quality checks may miss task quality issues
**Examples**:
- **Incomplete instructions**: Vague or unclear task descriptions
- **Test coverage gaps**: Missing test cases for edge cases
- **Anti-cheating bypasses**: Solutions that can be easily circumvented

**Mitigation**:
- Manual review of task quality
- Peer review process
- Regular quality assessments

### Verification Strategies

#### Multi-Level Verification
**Purpose**: Reduce impact of false positives and negatives
**Approach**:
1. **Automated checks**: Run all validation scripts
2. **Manual review**: Human verification of critical tasks
3. **Peer review**: Multiple reviewers for quality tasks
4. **Testing**: Execute tasks in controlled environment

#### Cross-Validation
**Purpose**: Verify results through multiple independent methods
**Examples**:
1. **Field validation**: Multiple validation scripts
2. **Quality checks**: Different quality assessment tools
3. **Security scanning**: Multiple security tools

#### Monitoring and Alerting
**Purpose**: Detect issues with verification systems
**Approach**:
- Monitor validation script success rates
- Track false positive/negative rates
- Alert on unusual patterns
- Regular verification system audits

## Automated Verification Scripts

### System Health Check Script
```bash
#!/bin/bash
# verify-system-health.sh

echo "=== Snorkel Terminal-Bench Tasks System Health Check ==="
echo "Timestamp: $(date)"
echo

# Check CLI functionality
echo "1. CLI Functionality Check"
if uv run stb --help > /dev/null 2>&1; then
    echo "✅ CLI commands accessible"
else
    echo "❌ CLI commands not accessible"
fi
echo

# Check dependencies
echo "2. Dependency Check"
if uv run python -c "import typer, terminal_bench, harbor; print('OK')" > /dev/null 2>&1; then
    echo "✅ All dependencies installed"
else
    echo "❌ Missing dependencies"
fi
echo

# Check template directory
echo "3. Template Directory Check"
if [ -d "template-task" ] && [ -f "template-task/Dockerfile" ]; then
    echo "✅ Template directory accessible"
else
    echo "❌ Template directory issues"
fi
echo

# Check disk space
echo "4. Disk Space Check"
available_space=$(df . | awk 'NR==2 {print $4}')
if [ "$available_space" -gt 1048576 ]; then  # 1GB
    echo "✅ Adequate disk space ($available_space KB available)"
else
    echo "⚠️ Low disk space ($available_space KB available)"
fi
echo

# Check Docker
echo "5. Docker Check"
if docker --version > /dev/null 2>&1; then
    echo "✅ Docker accessible"
else
    echo "❌ Docker not accessible"
fi
echo

echo "=== Health Check Complete ==="
```

### Task Creation Verification Script
```bash
#!/bin/bash
# verify-task-creation.sh

TEST_TASK_ID="verification-test-$(date +%s)"
echo "Creating test task: $TEST_TASK_ID"

# Create task
if uv run stb tasks create "$TEST_TASK_ID" \
    --instruction "Verification test task" \
    --category software-engineering \
    --difficulty easy \
    --tag verification > /dev/null 2>&1; then
    
    echo "✅ Task creation successful"
    
    # Verify file structure
    if [ -f "tasks/$TEST_TASK_ID/task.yaml" ] && [ -f "harbor_tasks/$TEST_TASK_ID/task.toml" ]; then
        echo "✅ Task structure valid"
        
        # Run validation
        if ./scripts_bash/validate-task-fields.sh "tasks/$TEST_TASK_ID/task.yaml" > /dev/null 2>&1; then
            echo "✅ Task validation passed"
        else
            echo "❌ Task validation failed"
        fi
    else
        echo "❌ Task structure incomplete"
    fi
    
    # Cleanup
    rm -rf "tasks/$TEST_TASK_ID" "harbor_tasks/$TEST_TASK_ID"
    echo "✅ Cleanup completed"
else
    echo "❌ Task creation failed"
fi

echo "Task creation verification complete"
```

This comprehensive verification documentation ensures that the Snorkel Terminal-Bench Tasks system can be reliably monitored, validated, and maintained throughout its operational lifecycle.
