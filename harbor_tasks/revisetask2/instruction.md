

# Fix CLI Sum Tool

## High-Level Goal

Repair a buggy Python CLI program at `/app/sum_cli.py` that reads integers from a text file, sums them, and prints the result. The program must handle various edge cases and error conditions robustly.

## Critical Success Factors

- **Correctness**: Must produce accurate results for all valid inputs
- **Reliability**: Must handle edge cases without crashing
- **Determinism**: Must produce identical output for identical inputs
- **Security**: Must not execute arbitrary code or access unauthorized resources
- **Performance**: Must handle files up to 10MB in size efficiently

## Environment Specifications

### Provided Files
- `/app/sum_cli.py`: The buggy Python CLI program to fix
- `/tmp/`: Writable directory for temporary files (10MB available)
- `/app/output/`: Directory for any output files (read-only for testing)
- `/logs/`: Directory for framework logging (managed by test infrastructure)

### Execution Environment
- **Python Version**: 3.13.0 (system default)
- **Available Memory**: 1GB
- **CPU**: 1 core
- **Disk Space**: 100MB available (excluding system files)
- **Network**: Disabled (all external connections blocked)
- **User**: Non-root user with limited permissions

### Verifier Behavior
- Runs tests from a temporary directory
- Uses system Python with no additional packages
- Validates both stdout and stderr output
- Enforces strict resource limits (CPU, memory, execution time)

What does NOT exist / must not be relied on:

- No additional Python packages beyond the Python standard library.
- No external services.

## Technical Requirements

### 1. Command-Line Interface
- **Invocation**: The program is executed with a single positional argument specifying the input file path
- **Help Flag**: When invoked with `-h` or `--help` as an argument, the program displays usage information and exits successfully
- **Arguments**:
  - `input_file` (positional, required): Path to input text file
  - `-h, --help` (optional): Show usage information and exit
- **Exit Codes**:
  - `0`: Success (valid input processed or help shown)
  - `1`: File not found or not readable
  - `2`: Invalid command-line arguments
  - `3`: Internal error (unexpected condition)

### 2. Input Processing
- **File Handling**:
  - Must support files up to 10MB
  - Must handle LF (Unix) and CRLF (Windows) line endings
  - Must support UTF-8 encoded files with or without BOM
- **Line Processing**:
  - Each line is processed independently
  - Leading/trailing whitespace is stripped
  - Lines are split on any whitespace characters (including Unicode whitespace like non-breaking space) to extract individual tokens
  - Empty lines and whitespace-only lines are ignored
- **Number Parsing**:
  - Each token must match the pattern: optional sign (`+` or `-`) followed by one or more decimal digits (0-9)
  - Tokens matching this pattern are interpreted as integers with arbitrary precision (no size limit for valid integer values)
  - Leading zeros are accepted (e.g., `00123` is interpreted as `123`)
  - Tokens that do not match this pattern (contain non-digit characters after optional sign, use scientific notation, contain decimal points, or contain other non-numeric characters) are silently ignored
  - Tokens exceeding 100,000 characters in length are rejected (ignored) due to practical processing limits

### 3. Output Specification
- **Success Case**:
  - Single line to stdout: `SUM=<number>\n`
  - Trailing newline required
  - No other output to stdout
- **Error Cases**:
  - File not found: Error message to stderr starting with "Error: File not found:", exit code 1
  - Invalid arguments: Error message to stderr including "Usage:" or "error", exit code 2
  - Read permission denied: Error message to stderr starting with "Error: Permission denied:" or containing "permission", exit code 1
  - Internal error (unexpected conditions): Error message to stderr, exit code 3
    - Exit code 3 must be returned when the program encounters unexpected errors that are not related to file I/O or command-line argument validation
  - No valid integers found: `SUM=0\n` to stdout, exit code 0

### 4. Performance Requirements
- Must process a 10MB file in under 5 seconds
- Must use constant memory (O(1) space complexity)
- Must be interruptible (handle SIGINT gracefully)

### 5. Security Constraints
- Must not perform:
  - Dynamic code execution or evaluation
  - Interactive user input
  - Process spawning or subprocess execution
  - Object serialization or deserialization
  - File system access beyond reading the specified input file
  - Network communication or access to external resources
  - Accessing or modifying environment variables
  - File system modification operations (changing permissions, creating/deleting files, renaming, creating symlinks, etc.)
- Must validate all input file paths before processing
- Must safely handle symbolic links (resolve and validate before accessing)
- Must ensure all file descriptors are properly closed and not leaked across invocations

### 6. Resource Limits
- Maximum runtime: 30 seconds
- Maximum memory: 50MB
- Maximum stdout output: 1KB (strict limit - output exceeding this may be truncated)
- Maximum open file descriptors: 10 (enforced by execution environment; the program must not leak file descriptors across invocations)
- No child processes allowed

## Input/Output Specifications

### Input File Format
- **Location**: Any readable path (typically under `/tmp/` for testing)
- **Encoding**: UTF-8 (with or without BOM)
- **Line Endings**: LF (`\n`) or CRLF (`\r\n`)
- **Line Length**: Up to 1,000,000 characters
- **File Size**: Up to 10MB
- **Permissions**: Readable by the current user

### Expected Outputs
- **Successful Execution**:
  ```
  SUM=<number>
  ```
  Where `<number>` is the sum of all valid integers in the input file

- **Error Cases**:
  - File not found:
    ```
    Error: File not found: /path/to/missing.txt
    ```
  - Permission denied:
    ```
    Error: Permission denied: /path/to/protected.txt
    ```
  - Invalid arguments:
    ```
    Usage: python /app/sum_cli.py <input_file>
    ```

### Example Test Scenarios
- **Basic sum**: Input file containing "1\n2\n3" produces output "SUM=6\n"
- **Negative numbers**: Input file containing "-1\n-2\n-3" produces output "SUM=-6\n"
- **Mixed input**: Input file containing "1\n 2\n  \n 3\nnot_a_number\n-4" produces output "SUM=2\n" (whitespace and non-integer tokens are ignored)
- **Empty file**: Empty input file produces output "SUM=0\n"
- **File not found**: Non-existent file path produces error message to stderr starting with "Error: File not found:" and exit code 1

## Strict Constraints & Anti-Cheating Measures

### Modification Boundary
- **Allowed**: Only modify `/app/sum_cli.py`
- **Forbidden**:
  - Modifying any file outside `/app/sum_cli.py`
  - Creating new files or directories
  - Changing file permissions
  - Accessing network resources
  - Using external commands or subprocesses
  - Installing packages or modifying system state

### Anti-Cheating Protections
- **Input Validation**:
  - Must handle any valid input file path
  - Must not assume file location or naming pattern
  - Must not hardcode test case solutions
- **Output Validation**:
  - Must produce exact output format
  - No debug output or logging to stdout/stderr unless specified
  - No timing or fingerprinting attempts
- **Resource Usage**:
  - Must respect memory and CPU limits
  - Must not fork or spawn processes
  - Must not access files outside allowed paths

### Verification Process
1. **Static Analysis**:
   - No banned functions or modules
   - No hardcoded solutions
   - No file system access outside input file

2. **Code Analysis**:
   - Verification of prohibited operations absence
   - Resource usage tracking
   - Output validation against test cases

3. **Fuzzing**:
   - Random input generation
   - Edge case testing
   - Memory safety checks

### Security Restrictions
- **Prohibited Operations** (enforced by execution environment):
  - Network operations (network access is disabled in execution environment)
  - Process spawning or execution (forking, exec, system calls)
  - Permission modification operations
  - File write operations (program must operate in read-only mode for input file)
  - File deletion or directory removal operations

- **Module Usage Restrictions**:
  - Only standard library modules necessary for file reading, path operations, and program control may be used
  - Modules that enable process spawning, parallel execution, network access, serialization, or file system modification are prohibited
  - File operations must be read-only (no write, append, or modification modes)

## Verification & Testing Protocol

### Test Suite Coverage
1. **Functional Tests**
   - Basic summation of positive/negative numbers
   - Empty input file
   - Very large input files (up to 10MB)
   - Files with maximum line length
   - Files with mixed content (valid/invalid lines)
   - Files with various line endings (LF/CRLF)
   - Files with UTF-8 BOM
   - Files with unusual permissions
   - Symlinked input files

2. **Error Condition Tests**
   - Non-existent file
   - Directory instead of file
   - Permission denied
   - Invalid command-line arguments
   - Missing arguments
   - Too many arguments
   - Special files (device files, FIFOs)
   - Broken symlinks

3. **Performance Tests**
   - Large input files (10MB, 1M lines)
   - Maximum line length (1M characters)
   - Rapid sequential file processing
   - Resource exhaustion cases

4. **Security Tests**
   - Path traversal attempts
   - Symbolic link attacks
   - Permission escalation attempts
   - Memory exhaustion attempts
   - CPU exhaustion attempts
   - File descriptor exhaustion
   - Environment variable manipulation
   - Signal handling (SIGINT, SIGTERM)

### Verification Process
1. **Setup**:
   - Fresh container instance
   - Resource limits applied
   - Network disabled
   - Read-only filesystem except `/tmp`

2. **Execution**:
   - Run with various test inputs
   - Monitor resource usage (memory, file descriptors)
   - Capture all output

3. **Validation**:
   - Verify exit codes match specification
   - Validate output format matches specification
   - Check for memory leaks
   - Ensure no files were modified
   - Confirm no network activity
   - Verify resource limits were respected

### Pass/Fail Criteria
- **Pass**:
  - All test cases pass
  - No prohibited operations detected
  - Within specified resource limits
  - Output format matches specification exactly
  - Error handling matches specification

- **Fail**:
  - Any test case fails
  - Prohibited operation detected
  - Resource limit exceeded
  - Output format does not match specification
  - Crash or unhandled exception
  - Any forbidden operation detected

## Instruction–Test Alignment Matrix

| Requirement | Instruction Coverage | Test Coverage | Verifiable | Notes |
|-------------|----------------------|---------------|------------|-------|
| **Core Functionality** | | | | |
| Sum positive integers | ✅ Explicitly described | ✅ Multiple test cases | ✅ Automated | Basic functionality |
| Handle negative numbers | ✅ Explicitly described | ✅ Dedicated test case | ✅ Automated | Sign handling |
| Process large numbers | ✅ Range specified | ✅ Edge case tests | ✅ Automated | 64-bit integer support |
| **Input Handling** | | | | |
| Skip blank lines | ✅ Explicitly described | ✅ Multiple test cases | ✅ Automated | Whitespace handling |
| Skip non-integer lines | ✅ Explicitly described | ✅ Dedicated test case | ✅ Automated | Error resilience |
| Handle empty file | ✅ Explicitly described | ✅ Dedicated test case | ✅ Automated | Edge case |
| **Error Conditions** | | | | |
| File not found | ✅ Explicitly described | ✅ Dedicated test case | ✅ Automated | Error handling |
| Permission denied | ✅ Explicitly described | ✅ Dedicated test case | ✅ Automated | Security |
| Invalid arguments | ✅ Explicitly described | ✅ Multiple test cases | ✅ Automated | CLI validation |
| **Performance** | | | | |
| Handle 10MB file | ✅ Explicit requirement | ✅ Performance test | ✅ Automated | Scalability |
| Constant memory | ✅ Explicit requirement | ✅ Memory monitoring | ✅ Automated | Efficiency |
| **Security** | | | | |
| No code execution | ✅ Explicit restriction | ✅ Static analysis | ✅ Automated | Safety |
| No network access | ✅ Explicit restriction | ✅ Network monitoring | ✅ Automated | Security |
| Input validation | ✅ Explicit requirement | ✅ Fuzzing tests | ✅ Automated | Robustness |
| **Output Format** | | | | |
| Exact output format | ✅ Explicit specification | ✅ Strict validation | ✅ Automated | Consistency |
| Proper exit codes | ✅ Explicit specification | ✅ All code paths tested | ✅ Automated | Scriptability |

## Anti-Cheating Validation

### Detection Methods
1. **Code Analysis**
   - Pattern matching for hardcoded solutions
   - Inspection for prohibited operations
   - Analysis for obfuscation attempts

2. **Resource Monitoring**
   - Memory usage monitoring during test execution
   - File descriptor monitoring during test execution
   - Network activity is disabled by execution environment

3. **Differential Testing**
   - Compare multiple solution approaches
   - Verify consistent behavior across runs
   - Check for environment dependencies

### Known Exploit Vectors (Mitigated)
- **Path Traversal**: All paths must be normalized and validated before access
- **Resource Exhaustion**: Strict limits on memory/CPU must be respected
- **Environment Variables**: Environment variables must not be accessed or modified
- **File System Modifications**: No files or directories may be created, modified, or deleted

## Final Verification Checklist

### Before Submission
- [ ] All requirements are explicitly documented
- [ ] All tests pass with the oracle solution
- [ ] No security vulnerabilities detected
- [ ] Performance meets requirements
- [ ] Documentation is complete and accurate

### After Submission
- [ ] Task passes automated verification
- [ ] No false positives in anti-cheating checks
- [ ] Performance benchmarks within expected range
- [ ] Documentation matches implementation
