# Terminal-Bench Instruction Improvement Guide (Concise)

## Objective
Transform an `instruction.md` into a rigorous, zero-ambiguity, test-aligned specification. Every requirement must map to a verifiable behavior without providing implementation hints.

## Core Principles
1. **Absolute Paths**: Never use relative paths.
2. **Explicit Formats**: Specify encoding (UTF-8), line endings (LF), and data structures precisely.
3. **Behavioral Specs**: Define *what* to do, never *how* to do it (no function/module/algorithm/command names).
4. **Hardened Constraints**: Explicitly forbid cheating (reading tests, hardcoding outputs).
5. **Determinism**: Results must be identical across multiple runs.

## Mandatory Structure

### 1. High-Level Goal
A single paragraph describing the transformation or problem to solve.

### 2. Environment & Assumptions
- **I/O Paths**: Absolute paths for all inputs and outputs.
- **Tools**: Standard Linux utilities and Python 3.13 library.
- **Security**: No network usage; specific module restrictions if applicable.

### 3. Requirements (The "What")
Break down the task into logical, named sections.
- For each section, specify the input state, the transformation logic, and the expected state/file update.
- Use unambiguous language (Avoid: "properly", "correctly", "as needed").

### 4. Input & Output Formats
- **Input**: Exact location, schema, and validation rules (what to discard/keep).
- **Output**: Exact location, schema, ordering (sort keys), and naming.

### 5. Determinism & Error Handling
- Specify exactly what happens on missing files, unreadable lines, or malformed data.
- Require bit-for-bit identical output for identical input.

## Improvement Workflow

### Phase 1: Precision & De-hinting
- Replace all "Step 1, Step 2" with "Requirement A, Requirement B".
- Remove implementation hints (grep, sort, map, class names).
- replace "the log file" with `/app/input/server.log`.

### Phase 2: Test Alignment
- Cross-reference every test in `tests/test_outputs.py` with the instructions.
- If a behavior is tested but not mentioned, add it to Requirements.
- If a requirement is not tested, either add a test or remove the requirement.

### Phase 3: Anti-Cheating
Add a "Forbidden Actions" section:
- No reading `/tests/` or files outside scope.
- No hardcoding output values.
- No modifying read-only input directories.

## Instruction–Test Alignment Checklist (Required)
| Requirement in Doc | Tested in `test_outputs.py` | Observable Outcome |
| :--- | :--- | :--- |
| Sort by Time ASC | `test_sorted_by_time` | `/app/output.txt` lines 1..N order |
| [Behavior X] | [Test Name] | [File/State Change] |

## Quality Checklist
- [ ] Every path is absolute.
- [ ] No mention of specific commands (grep/sed) or variables.
- [ ] Sort order is explicitly defined (Primary, Secondary keys).
- [ ] Error scenarios (missing input, malformed line) have defined outcomes.
- [ ] Total alignment between instruction requirements and test cases.

