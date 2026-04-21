# Sum Tool CLI

Create a Python CLI tool at `/app/sum_tool.py` that reads integers from a text file, sums them, and prints the result.

There's a buggy reference at `/app/sum_cli.py` - you can look at it but don't rely on it. Build your own correct version.

## Usage

```bash
python /app/sum_tool.py <input_file>
python /app/sum_tool.py -h  # or --help for usage info
```

## Exit Codes

- `0`: Success (including help and valid empty/zero sums)
- `1`: File error (not found, permission denied)
- `2`: Invalid arguments (missing arg, too many args)
- `3`: Internal error (unexpected exceptions)

## Output

On success, print exactly `SUM=<number>` to stdout followed by a newline.

On error, print error message to stderr:
- File not found: `Error: File not found: <filename>`
- Permission denied: `Error: Permission denied: <filename>` or message containing "permission"
- Argument error: message containing "Usage:" or "error"

## Input Processing

Read files up to 10MB. Support LF and CRLF line endings. Handle UTF-8 encoding (BOM is fine).

Split lines by whitespace. Parse valid integers (signed like `+1`, `-5`, large integers). Silently skip non-integer tokens (like `abc`, `12.5`). Silently skip empty lines and whitespace.

## Constraints

- Standard library only (no external packages)
- No `eval`, `exec`, or subprocess spawning
- No network access
- Don't write to files other than stdout/stderr (and `/tmp` if absolutely necessary)
- Process 10MB file in <5 seconds
- Minimal memory usage (stream processing preferred)
- Don't leak file descriptors (max 10 open files)

## Example

Input file:
```
1
-2
not_a_number 3
```

Output:
```
SUM=2
```
