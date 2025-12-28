# System Workflow Documentation

## Step-by-Step Workflow from Start to Finish

### Overview

The Snorkel Terminal-Bench Tasks system operates through well-defined workflows that guide users from task conception to deployment. This document outlines the complete workflows, including data flow, control flow, error handling, and background processes.

## Primary Workflow: Task Creation

### End-to-End Task Creation Process

```mermaid
graph TD
    A[User initiates task creation] --> B[Parse CLI parameters]
    B --> C[Validate inputs]
    C --> D{Wizard config exists?}
    D -->|No| E[Create default config]
    D -->|Yes| F[Load existing config]
    E --> F
    F --> G[Initialize SnorkelWizard]
    G --> H[Collect missing metadata]
    H --> I[Generate task structure]
    I --> J[Validate completeness]
    J --> K{Validation passed?}
    K -->|No| L[Report errors, allow retry]
    K -->|Yes| M[Migrate to Harbor format]
    M --> N[Clean up temporary files]
    N --> O[Report success]
```

### Detailed Workflow Steps

#### Step 1: CLI Invocation
**Trigger**: User executes `uv run stb tasks create [options]`
**Process**: 
1. Typer framework parses command-line arguments
2. Validates parameter types and constraints
3. Applies default values for missing parameters
4. Routes to `tasks.create()` function

**Data Flow**:
- Input: CLI arguments, environment variables
- Output: Validated parameters, task metadata

#### Step 2: Wizard Initialization
**Process**:
1. Load wizard configuration from `~/.cache/terminal-bench/wizard.json`
2. Initialize `SnorkelWizard` with parameters
3. Validate template directory exists
4. Set up wizard state and UI components

**Configuration Loading**:
```python
if self._WIZARD_CONFIG.exists():
    self._wizard_config = WizardConfig.model_validate_json(
        self._WIZARD_CONFIG.read_text()
    )
else:
    self._wizard_config = WizardConfig()
```

#### Step 3: Interactive Metadata Collection
**Process**: Wizard presents guided prompts for missing information

**Prompt Sequence**:
1. **Welcome Screen**: Display Snorkel branding and purpose
2. **Task ID**: Unique identifier for the task
3. **Instructions**: Detailed task description
4. **Author Information**: Name and email (defaults to "anonymous")
5. **Category Selection**: Choose from predefined categories
6. **Tags**: Additional descriptive tags
7. **Difficulty**: Estimated complexity level
8. **Time Estimates**: Expert and junior engineer time requirements
9. **Interactive Flag**: Whether task requires interactive commands

**Category Selection Interface**:
```
Task Category
Select the category that best describes the task:

1. System/Environment Setup & Configuration (category: system-administration)
   Tasks involving OS-level configuration, user management, package management...

2. Build / Compilation / Dependency Management (category: build-and-dependency-management)
   Tasks that compile code, manage dependencies, build components...

3. Data / File Processing / ETL / Scripting (category: data-processing)
   Tasks that transform, parse, filter, aggregate datasets or files...
```

#### Step 4: Template Processing
**Process**:
1. Copy template directory to target location
2. Replace template variables with user data
3. Generate required directory structure
4. Create task.yaml with metadata

**Template Population Logic**:
```python
# Template directory: template-task/
# Target directory: tasks/{task_id}/
# Variables replaced:
# - {{task_id}} → user-specified task ID
# - {{instruction}} → task description
# - {{author_name}} → user name or "anonymous"
# - {{author_email}} → user email or "anonymous"
# - {{category}} → selected category
# - {{tags}} → list of tags
# - {{difficulty}} → complexity level
# - {{time_estimates}} → expert and junior time requirements
```

#### Step 5: Validation Phase
**Process**:
1. Validate all required fields present
2. Check field value formats and constraints
3. Verify directory structure completeness
4. Ensure no critical files missing

**Field Validation Rules** (from `validate-task-fields.sh`):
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

# Category validation
category must be one of:
- system-administration
- build-and-dependency-management
- data-processing
- games
- software-engineering
- machine-learning
- debugging
- security
- scientific-computing

# Difficulty validation
difficulty must be one of:
- easy
- medium
- hard
- unknown
```

#### Step 6: Harbor Migration
**Process**:
1. Convert Snorkel task format to Harbor format
2. Transform YAML metadata to TOML format
3. Restructure directories for Harbor compatibility
4. Validate migrated task structure

**Migration Logic**:
```python
from harbor.cli.tasks import migrate

try:
    migrate(
        input_path=Path("tasks") / wizard._task_id,
        output_path=Path("harbor_tasks"),
    )
except Exception as e:
    print(f"Error creating task in Harbor: {e}")
```

**Format Transformation**:
- **Snorkel Format** (`tasks/{id}/task.yaml`) → **Harbor Format** (`harbor_tasks/{id}/task.toml`)
- **File Structure**: Standardized directory layout
- **Metadata**: YAML → TOML conversion

#### Step 7: Cleanup and Finalization
**Process**:
1. Remove temporary task directory (if migration successful)
2. Update wizard configuration with user preferences
3. Display success message with next steps

**Cleanup Logic**:
```python
try:
    # Migration and processing
    migrate(...)
except Exception as e:
    print(f"Error creating task in Harbor: {e}")
finally:
    shutil.rmtree(Path("tasks") / wizard._task_id)
```

## Secondary Workflow: Task Validation

### Automated Validation Process

**Trigger**: CI/CD pipeline, manual validation, task submission
**Process**:
1. **Field Validation**: Check required fields and formats
2. **Structure Validation**: Verify directory and file structure
3. **Content Validation**: Ensure test cases match task description
4. **Quality Checks**: Anti-cheating measures, solution validation

### Validation Scripts Execution

#### Primary Validation: `validate-task-fields.sh`
```bash
# Usage: ./scripts_bash/validate-task-fields.sh [task.yaml files]
# If no arguments, validates all task.yaml files in tasks/ directory

for file in $FILES_TO_CHECK; do
    echo "Checking $file..."
    
    # Check required fields
    for field in "${REQUIRED_FIELDS[@]}"; do
        if ! grep -q "^${field}:" "$file"; then
            echo "❌ Error: $file is missing required field: $field"
            FAILED=1
        fi
    done
    
    # Validate field values
    validate_category "$file"
    validate_difficulty "$file"
    validate_time_estimates "$file"
done
```

#### Additional Quality Checks
- **Canary String Verification**: Ensure terminal-bench canary strings present
- **Dockerfile Validation**: Check for security issues and best practices
- **Test-File References**: Ensure test files reference correct paths
- **Task Size Monitoring**: Detect oversized tasks that may impact performance

## Background Jobs and Async Processes

### Long-Running Operations

#### Task Migration Process
**Background Operation**: Harbor migration may take several minutes for complex tasks
**Status Tracking**: Progress reported to user via console output
**Error Handling**: Graceful failure with detailed error messages

#### Validation Script Execution
**Parallel Processing**: Multiple validation scripts run in parallel for efficiency
**Result Aggregation**: Scripts consolidate results for CI/CD integration
**Failure Reporting**: Individual script failures reported separately

### Scheduled Operations

#### Wizard Configuration Updates
**Frequency**: Updated after each successful task creation
**Purpose**: Maintain user preferences and workflow history
**Location**: `~/.cache/terminal-bench/wizard.json`

#### Quality Assurance Monitoring
**Frequency**: Continuous during development
**Purpose**: Ensure task quality and consistency
**Implementation**: GitHub Actions workflow integration

## Error Handling Flow

### Error Categories and Recovery

#### 1. Configuration Errors
**Examples**:
- Missing template directory
- Invalid wizard configuration
- Corrupted configuration file

**Recovery Strategy**:
```python
if not self._TEMPLATE_DIR.exists():
    raise ValueError(f"Template directory {self._TEMPLATE_DIR} does not exist")

if not self._tasks_dir.exists():
    raise ValueError(f"Tasks directory {self._tasks_dir} does not exist")
```

**User Impact**: Task creation cannot proceed
**Resolution**: Fix configuration, reinstall if necessary

#### 2. Input Validation Errors
**Examples**:
- Invalid CLI parameters
- Missing required metadata
- Invalid field values

**Recovery Strategy**:
- Immediate validation feedback
- Clear error messages with examples
- Automatic retry with corrected input

#### 3. File System Errors
**Examples**:
- Permission denied
- Insufficient disk space
- File system corruption

**Recovery Strategy**:
```python
try:
    # File operations
    wizard.run()
except PermissionError:
    print("Error: Insufficient permissions. Please check directory access.")
except OSError as e:
    print(f"File system error: {e}")
```

**User Impact**: Operation interrupted
**Resolution**: Fix permissions, free disk space, retry

#### 4. External Integration Errors
**Examples**:
- Harbor migration failure
- Network connectivity issues
- External service unavailability

**Recovery Strategy**:
```python
try:
    migrate(input_path=..., output_path=...)
except Exception as e:
    print(f"Error creating task in Harbor: {e}")
    # Continue with local task creation
```

**User Impact**: Partial functionality available
**Resolution**: Retry migration, contact system administrator

#### 5. Template Processing Errors
**Examples**:
- Missing template files
- Invalid template content
- Template variable replacement failure

**Recovery Strategy**:
- Template validation during initialization
- Fallback to default templates
- Clear error messages with resolution steps

### Error Recovery Mechanisms

#### Automatic Cleanup
**Process**: On any failure, temporary files are automatically cleaned up
**Implementation**: `finally` blocks ensure cleanup execution
**Benefit**: Prevents accumulation of partial task files

#### Rollback Operations
**Process**: Reverse partial file creation on failure
**Implementation**: Track created files, remove on error
**Benefit**: Maintains clean working directory

#### User Guidance
**Process**: Provide clear error messages with resolution steps
**Implementation**: Contextual error messages based on error type
**Benefit**: Users can resolve issues independently

## Retry Logic

### Retry Strategies

#### 1. Interactive Retry
**Trigger**: User input validation errors
**Process**: Allow user to correct input and retry
**Implementation**: Wizard prompts continue until valid input received

#### 2. Automatic Retry
**Trigger**: Transient external service failures
**Process**: Retry operation with exponential backoff
**Implementation**: Limited retry attempts with delays

#### 3. Manual Retry
**Trigger**: Persistent failures requiring user action
**Process**: Provide clear instructions for resolution
**Implementation**: Detailed error messages with next steps

### Retry Configuration

**Maximum Attempts**: 3 for automatic retries
**Backoff Strategy**: Exponential (1s, 2s, 4s)
**Failure Handling**: Final failure with detailed error report
**User Notification**: Progress updates during retry attempts

## Data Flow Through System

### Input Data Sources

#### User Inputs
- **CLI Parameters**: Task ID, instructions, category, etc.
- **Interactive Responses**: Name, email, detailed preferences
- **Configuration Files**: Wizard settings, user preferences

#### Template Data
- **Template Files**: Read-only source files
- **Default Values**: Fallback values for missing inputs
- **Validation Rules**: Field constraints and formats

### Processing Pipeline

#### Stage 1: Input Validation
**Input**: Raw user inputs and CLI parameters
**Processing**: Type validation, format checking, constraint validation
**Output**: Validated inputs ready for processing

#### Stage 2: Metadata Processing
**Input**: Validated inputs and template configuration
**Processing**: Template variable substitution, metadata formatting
**Output**: Processed task metadata and file content

#### Stage 3: File Generation
**Input**: Processed metadata and template files
**Processing**: Directory creation, file writing, structure validation
**Output**: Complete task directory structure

#### Stage 4: Validation and Migration
**Input**: Generated task structure
**Processing**: Field validation, format conversion, quality checks
**Output**: Validated task ready for submission

### Output Data Destinations

#### Local File System
- **Task Directories**: `tasks/{task_id}/` for local development
- **Configuration Files**: Updated wizard preferences
- **Log Files**: Operation status and error reports

#### External Systems
- **Harbor Format**: `harbor_tasks/{task_id}/` for production
- **CI/CD Integration**: Validation results and status reports
- **Monitoring Systems**: Performance metrics and error tracking

## Performance Considerations

### Optimization Strategies

#### 1. Template Processing
**Strategy**: Cache template files to avoid repeated disk access
**Benefit**: Faster task creation for multiple tasks
**Implementation**: Template validation and caching

#### 2. Validation Optimization
**Strategy**: Parallel validation script execution
**Benefit**: Reduced validation time for large task sets
**Implementation**: Concurrent script execution

#### 3. Migration Optimization
**Strategy**: Batch migration for multiple tasks
**Benefit**: Reduced overhead for Harbor integration
**Implementation**: Grouped migration operations

### Performance Monitoring

#### Key Metrics
- **Task Creation Time**: Time from invocation to completion
- **Validation Time**: Time for complete validation suite
- **Migration Time**: Time for Harbor format conversion
- **Error Rate**: Percentage of failed operations

#### Monitoring Implementation
```python
import time

start_time = time.time()
# Operation execution
end_time = time.time()
duration = end_time - start_time
print(f"Operation completed in {duration:.2f} seconds")
```

## Integration Points

### External System Integration

#### Harbor Migration System
**Integration**: `harbor.cli.tasks.migrate`
**Data Format**: Snorkel YAML → Harbor TOML
**Error Handling**: Graceful failure with local task preservation

#### Terminal-Bench Framework
**Integration**: Wizard base class inheritance
**Purpose**: Framework compatibility and standardization
**Dependency**: `terminal-bench==0.2.18`

#### CI/CD Integration
**Integration**: GitHub Actions workflows
**Purpose**: Automated validation and testing
**Implementation**: Shell script execution and result aggregation

### Internal System Integration

#### Configuration Management
**Integration**: Wizard configuration persistence
**Purpose**: User preference maintenance
**Implementation**: JSON file read/write operations

#### Template System
**Integration**: File template processing
**Purpose**: Consistent task structure generation
**Implementation**: File copying and variable substitution

## Workflow Customization

### User Preferences

#### Wizard Configuration
**Location**: `~/.cache/terminal-bench/wizard.json`
**Purpose**: Persistent user preferences
**Options**: Skip overview, default categories, preferred difficulty

#### Command Line Overrides
**Purpose**: Override default behavior
**Examples**: Specific task directory, pre-filled instructions
**Implementation**: Parameter validation and default application

### Workflow Extensions

#### Custom Validation Scripts
**Purpose**: Additional quality checks
**Integration**: Hook into validation pipeline
**Implementation**: Script execution with result reporting

#### Custom Templates
**Purpose**: Specialized task types
**Integration**: Template directory substitution
**Implementation**: Configuration-based template selection

This comprehensive workflow documentation ensures that users, developers, and maintainers understand the complete system operation, from simple task creation to complex validation and integration processes.
