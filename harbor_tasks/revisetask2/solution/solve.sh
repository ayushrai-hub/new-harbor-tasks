#!/bin/sh

# Oracle solution for revisetask2
# Fixes the sum_cli.py program to handle large files and edge cases.

set -e

echo "=== Starting Oracle Solution for revisetask2 ==="

# Define the target file
TARGET_FILE="/app/sum_cli.py"

echo "Creating fixed $TARGET_FILE..."

cat > "$TARGET_FILE" <<'PYTHON'
#!/usr/bin/env python3
import os
import sys
import re
from pathlib import Path
from typing import Optional, List, Union


def safe_int(s: str) -> Optional[int]:
    """Safely convert string to integer, returning None if not a valid integer."""
    # Check token length limit (100,000 characters)
    if len(s) > 100000:
        return None
    
    s = s.strip()
    if not s:
        return None
    
    # Pattern: optional sign followed by one or more digits
    if not re.match(r'^[-+]?\d+$', s):
        return None
    
    try:
        return int(s)
    except ValueError:
        return None


def split_whitespace(text: str) -> List[str]:
    """Split text on any whitespace characters (including Unicode whitespace)."""
    # Use regex to split on any Unicode whitespace character
    return re.split(r'\s+', text.strip())


def parse_arguments(argv: List[str]) -> tuple[Union[str, None], int]:
    """Parse command line arguments and return (path, exit_code)."""
    if len(argv) == 1:
        print("Usage: python /app/sum_cli.py <input_file>", file=sys.stderr)
        return None, 2
    elif len(argv) == 2:
        path = argv[1]
        return path, 0
    else:
        print("Usage: python /app/sum_cli.py <input_file>", file=sys.stderr)
        return None, 2


def process_file(path: str) -> tuple[int, int]:
    """Process the input file and return (sum, exit_code)."""
    if not Path(path).is_file():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 0, 1
    if not os.access(path, os.R_OK):
        print(f"Error: Permission denied: {path}", file=sys.stderr)
        return 0, 1

    total = 0
    try:
        # Check for BOM first (in binary mode)
        with open(path, "rb") as bf:
            first_bytes = bf.read(3)
            has_bom = (first_bytes == b'\xef\xbb\xbf')
        
        # Open in text mode for efficient line-by-line reading
        # This uses buffered I/O which is memory-efficient (constant memory)
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            # Skip BOM if present (text mode doesn't auto-skip it)
            if has_bom:
                f.read(1)  # Skip BOM character
            
            # Process file line-by-line to maintain constant memory
            # Python's file iteration uses buffered I/O internally
            for line in f:
                # Strip leading/trailing whitespace but preserve for splitting
                stripped_line = line.strip()
                if not stripped_line:
                    continue
                
                # Split on any whitespace (including Unicode whitespace)
                tokens = split_whitespace(line)
                
                for token in tokens:
                    if not token:
                        continue
                    value = safe_int(token)
                    if value is not None:
                        total += value
        
        return total, 0
    except OSError as e:
        if hasattr(e, 'strerror') and e.strerror:
            if 'Permission denied' in str(e) or 'permission' in str(e).lower():
                print(f"Error: Permission denied: {path}", file=sys.stderr)
            else:
                print(f"Error: File not found: {path}", file=sys.stderr)
        else:
            print(f"Error: File not found: {path}", file=sys.stderr)
        return 0, 1
    except Exception as e:
        print(f"Internal error: {str(e)}", file=sys.stderr)
        return 0, 3


def main() -> None:
    argv = sys.argv
    if any(arg in ("-h", "--help") for arg in argv[1:]):
        print("Usage: python /app/sum_cli.py <input_file>")
        print("Sums all integers in the input file.")
        sys.exit(0)

    path, exit_code = parse_arguments(argv)
    if path is None:
        sys.exit(exit_code)

    total, exit_code = process_file(path)
    if exit_code != 0:
        sys.exit(exit_code)

    print(f"SUM={total}")
    sys.exit(0)


if __name__ == "__main__":
    main()
PYTHON

# Make the script executable
chmod +x "$TARGET_FILE"
echo "✓ Created executable $TARGET_FILE"

echo "=== Oracle solution completed successfully ==="
exit 0
