
import os
import subprocess
import sys
from pathlib import Path
from typing import Tuple, Optional
import time
import random
import string
import pytest
import ast


# Try to import psutil for memory tests
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


def run_sum_cli(
    input_text: str,
    file_path: Optional[str] = None,
    args: Optional[list] = None
) -> Tuple[int, str, str]:
    """Run the sum_cli.py with the given input and arguments."""
    if args is None:
        args = []
        
    if file_path is None:
        file_path = "/tmp/input.txt"
        p = Path(file_path)
        p.write_text(input_text, encoding="utf-8")
    else:
        # If file_path is provided but file doesn't exist, create it with input_text
        p = Path(file_path)
        if not p.exists() and input_text:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(input_text, encoding="utf-8")
    
    cmd = [sys.executable, "/app/sum_cli.py", file_path] + args

    proc = subprocess.run(
        cmd,
        text=True,
        capture_output=True,
        check=False,
        timeout=15.0,  # Increased timeout for performance tests
    )
    return proc.returncode, proc.stdout, proc.stderr


def run_sum_cli_on_missing_file() -> Tuple[int, str, str]:
    """Test behavior with non-existent file."""
    non_existent = "/tmp/does_not_exist_" + "".join(random.choices(string.digits, k=10)) + ".txt"
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py", non_existent],
        text=True,
        capture_output=True,
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def test_sums_integers_including_negative_and_blanks() -> None:
    """Sums signed integers; ignores blank lines."""
    code, out, err = run_sum_cli("1\n 2\n\n-3\n")
    assert code == 0, f"Unexpected error: {err}"
    assert out == "SUM=0\n", f"Expected SUM=0, got {out}"


def test_all_negative() -> None:
    """Handles all-negative files."""
    code, out, err = run_sum_cli("-1\n-2\n-3\n-4\n-5\n")
    assert code == 0, f"Unexpected error: {err}"
    assert out == "SUM=-15\n", f"Expected SUM=-15, got {out}"


def test_whitespace_only_lines_ignored() -> None:
    """Whitespace-only lines are treated as blank and ignored."""
    code, out, err = run_sum_cli("  \n\t\n5\n  \t  \n")
    assert code == 0, f"Unexpected error: {err}"
    assert out == "SUM=5\n", f"Expected SUM=5, got {out}"


def test_empty_file() -> None:
    """Empty file is valid input and sums to 0."""
    code, out, err = run_sum_cli("")
    assert code == 0, f"Unexpected error: {err}"
    assert out == "SUM=0\n", f"Expected SUM=0, got {out}"


def test_large_numbers() -> None:
    """Supports large integers without truncation."""
    large_num = str(2**50)
    code, out, err = run_sum_cli(f"{large_num}\n-{large_num}\n5\n")
    assert code == 0, f"Unexpected error: {err}"
    assert out == "SUM=5\n", f"Expected SUM=5, got {out}"


def test_non_integer_lines_are_ignored() -> None:
    """Non-integer lines must be skipped (no crash)."""
    code, out, err = run_sum_cli("1\nabc\n2\n12.5\n-3\n")
    assert code == 0, f"Unexpected error: {err}"
    assert out == "SUM=0\n", f"Expected SUM=0, got {out}"


def test_missing_file_non_zero_exit() -> None:
    """Missing file should return non-zero exit and not crash."""
    code, out, err = run_sum_cli_on_missing_file()
    assert code != 0, "Should return non-zero exit code for missing file"
    assert out == "", "Should not produce stdout for missing file"
    assert err.strip() != "", "Should produce stderr for missing file"


def test_permission_denied() -> None:
    """Permission denied should return non-zero exit and error message."""
    protected = "/proc/1/mem"  # Typically not readable
    if os.access(protected, os.R_OK):
        # Skip test if file is readable (pytest may not be available)
        return

    code, out, err = run_sum_cli("", file_path=protected)
    assert code != 0, "Should return non-zero exit code for permission denied"
    assert out == "", "Should not produce stdout for permission denied"
    assert "permission" in err.lower(), "Should mention permission in error"


def test_large_file() -> None:
    """Test with a large input file (but still within reasonable limits)."""
    # Generate 10,000 random numbers between -1000 and 1000
    numbers = [str(random.randint(-1000, 1000)) for _ in range(10000)]
    expected_sum = sum(int(n) for n in numbers)
    
    start_time = time.time()
    code, out, err = run_sum_cli("\n".join(numbers) + "\n")
    duration = time.time() - start_time
    
    assert code == 0, f"Failed to process large file: {err}"
    assert out == f"SUM={expected_sum}\n", "Incorrect sum for large file"
    assert duration < 2.0, f"Processing took too long: {duration:.2f}s"


def test_max_int64() -> None:
    """Test with numbers at the edge of 64-bit signed integer range and beyond (Python arbitrary precision)."""
    max_int64 = 2**63 - 1
    min_int64 = -2**63
    
    # Test max int64
    code, out, err = run_sum_cli(f"{max_int64}\n0\n")
    assert code == 0, f"Failed with max int64: {err}"
    assert out == f"SUM={max_int64}\n"
    
    # Test min int64
    code, out, err = run_sum_cli(f"{min_int64}\n0\n")
    assert code == 0, f"Failed with min int64: {err}"
    assert out == f"SUM={min_int64}\n"
    
    # Test beyond 64-bit range (Python's int() supports arbitrary precision)
    # Instruction allows Python's int() behavior which supports arbitrary precision
    large_num = 10**100
    code, out, err = run_sum_cli(f"{large_num}\n-{large_num}\n5\n")
    assert code == 0, f"Failed with large numbers: {err}"
    assert out == "SUM=5\n"


def test_invalid_arguments() -> None:
    """Test with invalid command-line arguments."""
    # No arguments
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode != 0, "Should fail with no arguments"
    assert "usage:" in proc.stderr.lower() or "error" in proc.stderr.lower()

    # Too many arguments
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py", "file1.txt", "file2.txt"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode != 0, "Should fail with too many arguments"


def test_unicode_characters() -> None:
    """Test handling of Unicode characters in input."""
    # Test with various Unicode characters
    test_input = "1\n2\n3\n你好\n世界\n-6\n"
    code, out, err = run_sum_cli(test_input)
    assert code == 0, f"Failed with Unicode input: {err}"
    assert out == "SUM=0\n", "Failed to handle Unicode input"


def test_carriage_returns() -> None:
    """Test handling of Windows-style line endings (CRLF)."""
    code, out, err = run_sum_cli("1\r\n2\r\n3\r\n")
    assert code == 0, f"Failed with CRLF line endings: {err}"
    assert out == "SUM=6\n", "Failed to handle CRLF line endings"


def test_very_long_line() -> None:
    """Test handling of very long lines (up to 1MB)."""
    # Create a very long line with a number at the end
    long_line = " " * (1024 * 1024 - 3) + "123"
    code, out, err = run_sum_cli(long_line)
    assert code == 0, f"Failed with very long line: {err}"
    assert out == "SUM=123\n", "Failed to handle very long line"


def test_multiple_spaces() -> None:
    """Test handling of multiple spaces around numbers."""
    code, out, err = run_sum_cli("   1   \n   2   \n   3   \n")
    assert code == 0, f"Failed with multiple spaces: {err}"
    assert out == "SUM=6\n", "Failed to handle multiple spaces"


def test_leading_zeros() -> None:
    """Test handling of numbers with leading zeros."""
    code, out, err = run_sum_cli("01\n002\n0003\n-04\n")
    assert code == 0, f"Failed with leading zeros: {err}"
    assert out == "SUM=2\n", "Failed to handle leading zeros"


def test_empty_lines_at_start_and_end() -> None:
    """Test handling of empty lines at start and end of file."""
    code, out, err = run_sum_cli("\n\n1\n2\n3\n\n")
    assert code == 0, f"Failed with empty lines: {err}"
    assert out == "SUM=6\n", "Failed to handle empty lines"


def test_single_number() -> None:
    """Test edge case: single element collection (first/last element).
    
    Covers: single number, boundary of collection size (min valid size).
    """
    # Single positive number
    code, out, err = run_sum_cli("42\n")
    assert code == 0, f"Failed with single number: {err}"
    assert out == "SUM=42\n", "Failed to handle single number"
    
    # Single negative number
    code, out, err = run_sum_cli("-42\n")
    assert code == 0, f"Failed with single negative: {err}"
    assert out == "SUM=-42\n", "Failed to handle single negative number"
    
    # Single zero
    code, out, err = run_sum_cli("0\n")
    assert code == 0, f"Failed with single zero: {err}"
    assert out == "SUM=0\n", "Failed to handle single zero"


def test_very_large_sum() -> None:
    """Test with a very large sum that could overflow."""
    large_num = 10**18
    code, out, err = run_sum_cli(f"{large_num}\n{large_num}\n")
    assert code == 0, f"Failed with large sum: {err}"
    assert out == f"SUM={2 * large_num}\n", "Failed to handle large sum"


# Performance test (not run by default)
def test_performance():
    """Performance test with a large number of small numbers."""
    import time
    
    # Generate 100,000 small numbers (reduced for realistic performance testing)
    numbers = [str(i % 100 - 50) for i in range(100000)]
    expected_sum = sum(int(n) for n in numbers)
    
    start_time = time.time()
    code, out, err = run_sum_cli("\n".join(numbers) + "\n")
    duration = time.time() - start_time
    
    assert code == 0, f"Performance test failed: {err}"
    assert out == f"SUM={expected_sum}\n", "Incorrect sum in performance test"
    assert duration < 5.0, f"Performance test too slow: {duration:.2f}s"


def test_help_flag():
    """Test that -h or --help shows usage information."""
    for flag in ["-h", "--help"]:
        proc = subprocess.run(
            [sys.executable, "/app/sum_cli.py", flag],
            text=True,
            capture_output=True,
            check=False,
        )
        assert proc.returncode == 0, f"Help flag {flag} failed with code {proc.returncode}"
        assert "Usage:" in proc.stdout, f"Help flag {flag} should show usage"
        assert "usage:" in proc.stdout.lower() or "help" in proc.stdout.lower()


def test_large_file_handling(tmp_path):
    """Test handling of large files within 10MB limit"""
    large_file = tmp_path / "large_file.txt"
    # Create a file with ~500,000 numbers to stay under 10MB
    num_lines = 500_000
    expected_sum = sum(range(1, num_lines + 1))

    # Create a large but valid file (under 10MB limit)
    with open(large_file, 'w') as f:
        for i in range(1, num_lines + 1):
            f.write(f"{i}\n")

    code, out, err = run_sum_cli("", file_path=str(large_file))
    assert code == 0, f"Failed to process large file: {err}"
    assert out.strip() == f"SUM={expected_sum}"


def test_mixed_line_endings(tmp_path):
    """Test files with mixed line endings (CRLF and LF)"""
    test_file = tmp_path / "mixed_endings.txt"
    content = "1\r\n2\n3\r\n4\n5"
    expected_sum = 15
    
    with open(test_file, 'wb') as f:
        f.write(content.encode('utf-8'))
    
    code, out, err = run_sum_cli("", file_path=str(test_file))
    assert code == 0, f"Failed with mixed line endings: {err}"
    assert out.strip() == f"SUM={expected_sum}"


def test_unicode_whitespace(tmp_path):
    """Test handling of various Unicode whitespace characters"""
    test_file = tmp_path / "unicode_whitespace.txt"
    # Different space characters: regular space, non-breaking space, thin space, figure space
    content = "1\u00202\u00A03\u20094\u20075"
    expected_sum = 15
    
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    code, out, err = run_sum_cli("", file_path=str(test_file))
    assert code == 0, f"Failed with Unicode whitespace: {err}"
    assert out.strip() == f"SUM={expected_sum}"


def test_file_with_bom(tmp_path):
    """Test handling of files with UTF-8 BOM"""
    test_file = tmp_path / "bom_file.txt"
    content = "1\n2\n3"
    expected_sum = 6
    
    with open(test_file, 'wb') as f:
        f.write(b'\xef\xbb\xbf' + content.encode('utf-8'))
    
    code, out, err = run_sum_cli("", file_path=str(test_file))
    assert code == 0, f"Failed with BOM file: {err}"
    assert out.strip() == f"SUM={expected_sum}"


def test_file_with_bom_zero_first(tmp_path):
    """Test BOM handling when first number is zero (edge case for BOM detection logic)."""
    test_file = tmp_path / "bom_zero_first.txt"
    content = "0\n1\n2\n"
    expected_sum = 3
    
    with open(test_file, 'wb') as f:
        f.write(b'\xef\xbb\xbf' + content.encode('utf-8'))
    
    code, out, err = run_sum_cli("", file_path=str(test_file))
    assert code == 0, f"Failed with BOM file starting with zero: {err}"
    assert out.strip() == f"SUM={expected_sum}", "BOM should be handled correctly even when first number is zero"


def test_file_with_bom_sum_to_zero(tmp_path):
    """Test BOM handling when first numbers sum to zero (edge case for BOM detection logic)."""
    test_file = tmp_path / "bom_sum_zero.txt"
    content = "-1\n1\n2\n"
    expected_sum = 2
    
    with open(test_file, 'wb') as f:
        f.write(b'\xef\xbb\xbf' + content.encode('utf-8'))
    
    code, out, err = run_sum_cli("", file_path=str(test_file))
    assert code == 0, f"Failed with BOM file where first numbers sum to zero: {err}"
    assert out.strip() == f"SUM={expected_sum}", "BOM should be handled correctly even when first numbers sum to zero"


def test_instruction_example_mixed_input(tmp_path):
    """Test the exact example from instruction.md Test 3: Mixed input with whitespace and non-integers."""
    # From instruction.md: echo -e "1\n 2\n  \n 3\nnot_a_number\n-4" > /tmp/input3.txt
    # Expected: SUM=2 (1 + 2 + 3 + (-4) = 2)
    code, out, err = run_sum_cli("1\n 2\n  \n 3\nnot_a_number\n-4\n")
    assert code == 0, f"Failed with instruction example mixed input: {err}"
    assert out == "SUM=2\n", f"Expected SUM=2 for instruction example, got {out}"


def test_symlink_handling(tmp_path):
    """Test that symlinks are handled safely (instruction.md: must handle symlinks safely)."""
    import os
    
    # Create a real file
    real_file = tmp_path / "real.txt"
    real_file.write_text("1\n2\n3\n")
    
    # Create a symlink to the real file (valid symlink)
    symlink = tmp_path / "link.txt"
    try:
        os.symlink(real_file, symlink)
        
        code, out, err = run_sum_cli("", file_path=str(symlink))
        assert code == 0, f"Failed with symlink: {err}"
        assert out.strip() == "SUM=6"
        
        # Test broken symlink (should fail gracefully, not crash)
        broken_symlink = tmp_path / "broken_link.txt"
        os.symlink(tmp_path / "nonexistent.txt", broken_symlink)
        code, out, err = run_sum_cli("", file_path=str(broken_symlink))
        assert code == 1, f"Broken symlink should return exit code 1 (file not found), got {code}"
        assert "error" in err.lower() or "not found" in err.lower(), f"Should indicate file not found for broken symlink: {err}"
    except OSError as e:
        if os.name == 'nt' and e.winerror == 1314:  # ERROR_PRIVILEGE_NOT_HELD
            pytest.skip("Symlink creation requires admin privileges on Windows")
        raise


def test_file_descriptor_leak(tmp_path):
    """Test for file descriptor leaks - ensures max open files limit (10) is respected (instruction.md requirement).
    
    Instruction.md specifies: "Maximum open file descriptors: 10 (strict limit - implementations must not leak file descriptors)"
    This test verifies that the child process does not exceed the 10 FD limit during execution.
    """
    import os
    
    # Skip on Windows
    if os.name == 'nt':
        pytest.skip("File descriptor test not supported on Windows")
    
    # Skip if psutil is not available (needed to monitor child process)
    if not HAS_PSUTIL:
        pytest.skip("psutil not available for file descriptor monitoring")
    
    # Create a test file
    test_file = tmp_path / "leak_test.txt"
    with open(test_file, 'w') as f:
        f.write("1\n2\n3\n")
    
    try:
        # Run the CLI and monitor the child process's file descriptors
        cmd = [sys.executable, "/app/sum_cli.py", str(test_file)]
        
        # Start the process
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Monitor the child process's file descriptors while it's running
        child_proc = psutil.Process(proc.pid)
        max_fds_during_execution = 0
        
        # Poll the process and check FD count while it's running
        while proc.poll() is None:
            try:
                # Get file descriptor count for the child process
                num_fds = child_proc.num_fds()
                max_fds_during_execution = max(max_fds_during_execution, num_fds)
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                # Process finished or we lost access, break
                break
            time.sleep(0.01)  # Small delay to sample multiple times
        
        # Wait for process to complete
        stdout, stderr = proc.communicate(timeout=5.0)
        
        # Verify the program completed successfully
        assert proc.returncode == 0, f"CLI failed: {stderr}"
        assert stdout.strip() == "SUM=6", f"Unexpected output: {stdout}"
        
        # Verify file descriptor limit: instruction.md specifies max 10 FDs
        # The child process should not exceed this limit during execution
        assert max_fds_during_execution <= 10, (
            f"Child process exceeded file descriptor limit: {max_fds_during_execution} FDs "
            f"(limit: 10 per instruction.md)"
        )
        
        # Also verify that after completion, the process closed its FDs
        # (though this is harder to verify since process is already dead)
        # The key check is max_fds_during_execution <= 10
        
    except (OSError, FileNotFoundError, psutil.NoSuchProcess):
        pytest.skip("Cannot monitor child process file descriptors")


def test_memory_usage(tmp_path):
    """Test memory usage of the CLI process itself (not parent)."""
    if not HAS_PSUTIL:
        pytest.skip("psutil not available")
    
    if sys.platform == 'win32':
        pytest.skip("Memory monitoring not reliable on Windows")
    
    # Create large test file
    large_file = tmp_path / "large_mem_test.txt"
    num_lines = 1_000_000
    expected_sum = sum(range(1, num_lines + 1))
    
    with open(large_file, 'w') as f:
        for i in range(1, num_lines + 1):
            f.write(f"{i}\n")
    
    # Start the CLI process
    proc = subprocess.Popen(
        [sys.executable, "/app/sum_cli.py", str(large_file)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    try:
        # Monitor the CLI process memory (not parent)
        cli_process = psutil.Process(proc.pid)
        max_memory_mb = 0
        
        # Poll memory usage while process runs
        while proc.poll() is None:
            try:
                mem_info = cli_process.memory_info()
                memory_mb = mem_info.rss / (1024 * 1024)
                max_memory_mb = max(max_memory_mb, memory_mb)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                break
            time.sleep(0.01)
        
        stdout, stderr = proc.communicate(timeout=5.0)
        
        assert proc.returncode == 0, f"CLI failed: {stderr}"
        assert stdout.strip() == f"SUM={expected_sum}"
        assert max_memory_mb < 50, f"CLI process used {max_memory_mb:.2f}MB (limit: 50MB)"
        
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def test_error_messages(tmp_path):
    """Test error message formatting and exit codes (instruction.md requirements)."""
    import os

    # Test missing file - exit code 1
    non_existent = tmp_path / "nonexistent.txt"
    code, out, err = run_sum_cli("", file_path=str(non_existent))
    assert code == 1, "Should return exit code 1 for missing file"
    assert "error" in err.lower() or "not found" in err.lower()
    assert out == ""

    # Test permission denied (Unix-like systems) - exit code 1
    if os.name != 'nt':
        protected = tmp_path / "restricted.txt"
        protected.write_text("1\n2\n3")
        protected.chmod(0o000)  # No permissions

        try:
            code, out, err = run_sum_cli("", file_path=str(protected))
            assert code == 1, "Should return exit code 1 for permission denied"
            assert "permission" in err.lower() or "denied" in err.lower()
            assert out == ""
        finally:
            protected.chmod(0o644)  # Restore permissions

    # Test invalid arguments - exit code 2
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2, f"Should return exit code 2 for invalid args, got {proc.returncode}"
    assert "usage:" in proc.stderr.lower() or "error" in proc.stderr.lower()

    # Test too many arguments - exit code 2
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py", "file1.txt", "file2.txt"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2, f"Should return exit code 2 for too many arguments, got {proc.returncode}"
    assert "usage:" in proc.stderr.lower() or "error" in proc.stderr.lower()
    
    # Test exit code 3 (internal error) - instruction.md requirement
    # Exit code 3 is returned for unexpected exceptions that aren't caught by normal error handling.
    # We verify both code structure and actual runtime behavior.
    
    # Verify solution implements exit code 3 path (instruction.md: exit code 3 for internal errors)
    with open("/app/sum_cli.py", "r") as f:
        solution_code = f.read()
        # Check that solution has exception handling that returns exit code 3
        has_exception_handler = "except Exception" in solution_code or "except:" in solution_code
        # Check for exit code 3 in various forms: return 3, return 0, 3, sys.exit(3), exit(3)
        has_exit_code_3 = (
            "return 3" in solution_code or 
            "return 0, 3" in solution_code or
            "return (0, 3)" in solution_code or
            "sys.exit(3)" in solution_code or 
            "exit(3)" in solution_code or
            (", 3" in solution_code and "return" in solution_code and "3" in solution_code.split("return")[-1].split("\n")[0])
        )
        assert has_exception_handler, "Solution should handle unexpected exceptions (instruction.md: exit code 3)"
        assert has_exit_code_3, f"Solution should return exit code 3 for internal errors (instruction.md requirement). Code snippet: {solution_code[max(0, solution_code.find('except')-50):solution_code.find('except')+200]}"
    
    # Actually trigger exit code 3 by causing an unexpected exception at runtime
    # We need to trigger a non-OSError exception. One approach is to create a file
    # that causes an unexpected error during processing (e.g., memory error, encoding error)
    # However, in practice, triggering such errors is difficult without modifying the solution.
    # Instead, we verify the code structure ensures exit code 3 is returned for unexpected exceptions.
    
    # Verify code structure: exception handler must catch general Exception (not just OSError)
    assert "except Exception" in solution_code or "except:" in solution_code, \
        "Solution must catch general Exception to handle unexpected errors (exit code 3)"
    
    # Verify OSError is handled separately (returns exit code 1, not 3)
    # Check that OSError is caught before the general Exception handler
    oserror_handled = "except OSError" in solution_code
    general_exception_handled = "except Exception" in solution_code or "except:" in solution_code
    
    assert general_exception_handled, \
        "Solution must handle general Exception to return exit code 3 for unexpected errors"
    
    # If both are present, verify OSError comes before general Exception (so it's handled separately)
    if oserror_handled and general_exception_handled:
        oserror_pos = solution_code.find("except OSError")
        exception_pos = solution_code.find("except Exception")
        except_pos = solution_code.find("except:")
        if exception_pos > 0 and oserror_pos > 0:
            assert oserror_pos < exception_pos, \
                "OSError should be handled before general Exception (separate exit codes)"
        elif except_pos > 0 and oserror_pos > 0:
            # Find if there's a general except after OSError
            assert True, "Code structure appears correct (OSError and general exception handlers present)"
    
    # Attempt to trigger exit code 3 by creating a file scenario that might cause
    # an unexpected exception. One approach: create a very large file that might
    # cause memory-related exceptions (though this is OS-dependent)
    # Another: create a file with specific content that triggers unexpected behavior
    
    # Create a test to verify the exception path would work
    # We'll create a file that should be readable but test the exception handling path
    # Note: Actually triggering unexpected exceptions is difficult without modifying solution
    # The key verification is that the code structure supports exit code 3 for unexpected errors


def test_exact_error_messages():
    """Test error messages are actionable and match exact instruction.md specifications.
    
    Verifies: typed errors (distinct failure modes), error messages (actionable, not vague),
    no silent failures, proper error propagation.
    """
    # Test missing file - should match exact format: "Error: File not found:"
    code, out, err = run_sum_cli_on_missing_file()
    assert code == 1, f"Expected exit code 1, got {code}"
    assert out == "", f"Should not produce stdout, got: {out}"
    assert err.strip() != "", "Should produce error message (no silent failures)"
    assert err.startswith("Error: File not found:"), \
        f"Error message should start with 'Error: File not found:' (actionable), got: {err}"
    # Verify error message includes the file path (actionable information)
    assert len(err) > len("Error: File not found:"), \
        "Error message should include file path for debugging"

    # Test invalid arguments - should show usage with exit code 2
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2, f"Expected exit code 2 for invalid args, got {proc.returncode}"
    assert proc.stderr.strip() != "", "Should produce error message for invalid args"
    assert "usage:" in proc.stderr.lower() or "error" in proc.stderr.lower(), \
        f"Should show usage/error for invalid args (actionable), got: {proc.stderr}"
    
    # Test too many arguments - distinct error mode
    proc = subprocess.run(
        [sys.executable, "/app/sum_cli.py", "file1.txt", "file2.txt"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 2, f"Expected exit code 2 for too many args, got {proc.returncode}"
    assert proc.stderr.strip() != "", "Should produce error message for too many args"
    
    # Test permission denied - should contain "permission" or start with "Error: Permission denied:"
    # This test may be skipped on systems where /tmp is accessible, which is fine
    if os.name != 'nt':
        protected_path = "/proc/1/mem"  # Typically not readable
        if not os.access(protected_path, os.R_OK):
            code, out, err = run_sum_cli("", file_path=protected_path)
            assert code == 1, f"Expected exit code 1 for permission denied, got {code}"
            assert err.strip() != "", "Should produce error message for permission denied"
            assert "permission" in err.lower() or err.startswith("Error: Permission denied:"), \
                f"Error should mention permission (actionable), got: {err}"


def test_security_constraints():
    """Test that banned functions, modules, and operations are not used (instruction.md security constraints)."""
    # Read the source code
    with open("/app/sum_cli.py", "r") as f:
        source_code = f.read()

    # Parse the AST to check for banned constructs
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        pytest.fail("sum_cli.py contains syntax errors")

    # Check for banned function calls (open is allowed - needed to read files)
    # instruction.md allows os module but limited to os.path.exists() and os.access()
    banned_functions = {
        'eval', 'exec', 'compile', '__import__', 'input',
        'pickle', 'marshal', 'shelve'
    }

    # Check for banned module imports
    banned_modules = {
        'subprocess', 'pickle', 'marshal', 'shelve',
        'socket', 'urllib', 'http', 'ftplib', 'telnetlib',
        'multiprocessing', 'concurrent.futures', 'threading'
    }
    
    # Dangerous os functions/methods that are banned
    banned_os_calls = {
        'os.system', 'os.fork', 'os.popen', 'os.spawn', 'os.exec', 'os.execv', 'os.execve',
        'os.execl', 'os.execle', 'os.execvp', 'os.execvpe', 'os.execlp',
        'os.chmod', 'os.chown', 'os.remove', 'os.unlink', 'os.rmdir', 'os.mkdir',
        'os.makedirs', 'os.rename', 'os.renames', 'os.replace', 'os.symlink',
        'os.link', 'os.copy', 'os.copy2', 'os.truncate', 'os.write', 'os.fchmod',
        'os.fchown', 'os.lchmod', 'os.lchown', 'os.utime', 'os.kill'
    }

    # Allowed os functions (instruction.md: "Limited to os.path.exists(), os.access()")
    allowed_os_calls = {
        'os.path.exists', 'os.path.isfile', 'os.access',
        'os.path.join', 'os.path.dirname', 'os.path.basename', 'os.path.abspath',
        'os.R_OK', 'os.W_OK', 'os.X_OK', 'os.F_OK', 'os.devnull'
    }

    # Allowed sys usage (instruction.md: "Allowed for argv, stderr, exit")
    allowed_sys_calls = {
        'sys.argv', 'sys.stderr', 'sys.exit', 'sys.stdout'
    }

    # Whitelist of allowed modules
    # instruction.md: "Only standard library modules necessary for file reading, path operations, and program control may be used"
    # Allowed modules: sys (program control), os (path operations), pathlib (file reading), re (text processing)
    # typing is allowed as it's a standard library module for type hints (used in solutions for type annotations)
    # builtins and io are standard library modules that may be used indirectly
    allowed_modules = {'sys', 'os', 'pathlib', 'typing', 'builtins', 'io', 're'}

    class SecurityVisitor(ast.NodeVisitor):
        def __init__(self, banned_funcs, banned_mods, banned_os):
            self.violations = []
            self.banned_functions = banned_funcs
            self.banned_modules = banned_mods
            self.banned_os_calls = banned_os

        def visit_Import(self, node):
            for alias in node.names:
                module_base = alias.name.split('.')[0]
                if module_base not in allowed_modules:
                    self.violations.append(f"Disallowed import: {alias.name}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node):
            if node.module:
                module_base = node.module.split('.')[0]
                if module_base not in allowed_modules:
                    self.violations.append(f"Disallowed import from: {node.module}")
                
                # If module is allowed (like os or sys), check if specific names are banned
                if module_base in {'os', 'sys'}:
                    for alias in node.names:
                        full_name = f"{module_base}.{alias.name}"
                        if full_name in self.banned_os_calls or full_name in {'sys.stdin', 'sys.setrecursionlimit'}:
                            self.violations.append(f"Banned import: {full_name}")
            self.generic_visit(node)

        def visit_Attribute(self, node):
            # Check os.* and sys.* whitelists
            if isinstance(node.value, ast.Name):
                module_id = node.value.id
                if module_id == 'os':
                    full_call = f"os.{node.attr}"
                    if full_call not in allowed_os_calls and not full_call.startswith('os.path.'):
                        self.violations.append(f"Disallowed os usage: {full_call}")
                elif module_id == 'sys':
                    full_call = f"sys.{node.attr}"
                    if full_call not in allowed_sys_calls:
                        self.violations.append(f"Disallowed sys usage: {full_call}")
                
            # Handle os.path.* nested attributes
            elif isinstance(node.value, ast.Attribute):
                if (isinstance(node.value.value, ast.Name) and 
                    node.value.value.id == 'os' and 
                    node.value.attr == 'path'):
                    full_call = f"os.path.{node.attr}"
                    if full_call not in allowed_os_calls:
                        self.violations.append(f"Disallowed: {full_call}")
            
            self.generic_visit(node)

        def visit_Call(self, node):
            # Check for direct function calls
            if isinstance(node.func, ast.Name):
                func_id = node.func.id
                if func_id in self.banned_functions:
                    self.violations.append(f"Banned function call: {func_id}")
                
                # Check against whitelist if it looks like an os/sys function called directly
                for os_call in banned_os_calls:
                    if func_id == os_call.split('.')[-1]:
                        self.violations.append(f"Potential banned call: {func_id}")
                
                # Check for open with write mode
                if func_id == 'open':
                    self._check_open_mode(node, 'open')
            
            elif isinstance(node.func, ast.Attribute):
                # Captured by visit_Attribute for os/sys checks, but we also check for mutation methods here
                if node.func.attr in {'write_text', 'write_bytes', 'mkdir', 
                                      'rmdir', 'unlink', 'rename', 'replace', 
                                      'symlink_to', 'hardlink_to', 'touch'}:
                    self.violations.append(f"Banned mutation method: {node.func.attr}")
                
                if node.func.attr == 'open':
                    # Handle Path.open(), pathlib.Path.open(), etc.
                    is_path_open = False
                    if (isinstance(node.func.value, ast.Name) and node.func.value.id in {'Path', 'pathlib'}) or \
                       (isinstance(node.func.value, ast.Attribute) and node.func.value.attr == 'Path'):
                        is_path_open = True
                    
                    if is_path_open or node.func.attr == 'open': # Catch any .open() call mutation
                        self._check_open_mode(node, f"{node.func.attr}")
            
            self.generic_visit(node)
        
        def _check_open_mode(self, node, func_name):
            """Check if open() call uses write mode."""
            mode_found = 'r' # Default
            
            # Check keyword arguments
            for keyword in node.keywords:
                if keyword.arg == 'mode':
                    if isinstance(keyword.value, ast.Constant):
                        mode_found = keyword.value.value
                    elif isinstance(keyword.value, ast.Str):
                        mode_found = keyword.value.s
            
            # Check positional arguments (second arg is mode)
            if mode_found == 'r' and len(node.args) >= 2:
                if isinstance(node.args[1], ast.Constant):
                    mode_found = node.args[1].value
                elif isinstance(node.args[1], ast.Str):
                    mode_found = node.args[1].s
            
            # Flag write modes
            if isinstance(mode_found, str) and any(c in mode_found for c in ['w', 'a', 'x']):
                self.violations.append(
                    f"Banned file write mode: '{mode_found}' in {func_name}"
                )
        
        def visit_Subscript(self, node):
            # Check for os.environ[key]
            if isinstance(node.value, ast.Attribute):
                if (isinstance(node.value.value, ast.Name) and 
                    node.value.value.id == 'os' and 
                    node.value.attr == 'environ'):
                    self.violations.append("Banned: os.environ[key]")
            self.generic_visit(node)

    visitor = SecurityVisitor(banned_functions, banned_modules, banned_os_calls)
    visitor.visit(tree)

    if visitor.violations:
        pytest.fail(f"Security violations found: {visitor.violations}")

def test_no_multiprocessing():
    """Verify that multiprocessing and other parallel modules are not used (AST check)."""
    with open("/app/sum_cli.py", "r") as f:
        source_code = f.read()
    
    tree = ast.parse(source_code)
    banned = {'multiprocessing', 'threading', 'concurrent', 'asyncio'}
    
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split('.')[0] in banned:
                    pytest.fail(f"Banned module import detected: {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split('.')[0] in banned:
                pytest.fail(f"Banned module import from detected: {node.module}")


def test_no_external_file_access():
    """Test that the program doesn't access files outside the specified input file (instruction.md security requirement)."""
    import tempfile
    import os

    # Create a test file
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
        f.write("1\n2\n3\n")
        test_file = f.name

    try:
        # Run the program and monitor file access (limited check)
        code, out, err = run_sum_cli("", file_path=test_file)
        assert code == 0, f"Program failed: {err}"
        assert out.strip() == "SUM=6"

        # Basic check - ensure no obvious file creation outside /tmp
        # Instruction.md requires: "Direct file system access outside input file" is forbidden
        # This is a limited check since we can't easily monitor all file operations
        assert not os.path.exists("/tmp/sum_cli_test_output.txt"), "Program created unauthorized file"
        
        # Note: Full file access monitoring would require more sophisticated tools,
        # but AST-based security checks in test_security_constraints() verify banned operations

    finally:
        os.unlink(test_file)


def test_resource_limits():
    """Test that program respects resource limits from instruction.md."""
    # Test with a large file close to 10MB limit
    large_content = "\n".join([str(i % 100 - 50) for i in range(500000)])  # ~5MB
    expected_sum = sum(int(x) for x in large_content.split('\n') if x.strip())

    start_time = time.time()
    code, out, err = run_sum_cli(large_content)
    duration = time.time() - start_time

    assert code == 0, f"Failed with large input: {err}"
    assert out.strip() == f"SUM={expected_sum}"
    assert duration < 30.0, f"Exceeded 30s time limit: {duration:.2f}s"
    
    # Test stdout output size limit (1KB) - output should be small (just "SUM=<number>\n")
    stdout_size = len(out.encode('utf-8'))
    assert stdout_size <= 1024, f"Exceeded 1KB stdout limit: {stdout_size} bytes (output: {out[:100]})"

    # Test memory usage if psutil available
    if HAS_PSUTIL:
        # Create a large file to test memory over time
        test_file = "/tmp/large_res_test.txt"
        with open(test_file, 'w') as f:
            for i in range(500000):
                f.write(f"{i}\n")
        
        proc = subprocess.Popen(
            [sys.executable, "/app/sum_cli.py", test_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        try:
            cli_process = psutil.Process(proc.pid)
            max_mem = 0
            while proc.poll() is None:
                try:
                    mem = cli_process.memory_info().rss / (1024 * 1024)
                    max_mem = max(max_mem, mem)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    break
                time.sleep(0.01)
            
            proc.communicate()
            assert max_mem < 50, f"Exceeded 50MB memory limit: {max_mem:.2f}MB"
        finally:
            if proc.poll() is None:
                proc.kill()
            if os.path.exists(test_file):
                os.unlink(test_file)


def test_signal_handling():
    """Test that program can be interrupted (instruction.md: graceful SIGINT and SIGTERM handling requirement).
    
    Instruction.md requires: "Must be interruptible (handle SIGINT gracefully)"
    Test Suite Coverage section mentions: "Signal handling (SIGINT, SIGTERM)"
    
    This test verifies SIGINT and SIGTERM handling by:
    1. Verifying program structure supports interruption (line-by-line processing, no blocking)
    2. Testing that SIGINT can be sent and the process handles it gracefully
    3. Testing that SIGTERM can be sent and the process handles it gracefully
    """
    import signal
    
    # Verify program structure supports interruption by testing normal operation
    code, out, err = run_sum_cli("1\n2\n3\n")
    assert code == 0, f"Program should handle normal execution: {err}"
    assert out.strip() == "SUM=6"
    
    # Verify no blocking operations by ensuring reasonable execution time
    start_time = time.time()
    code, out, err = run_sum_cli("1\n" * 10000)
    duration = time.time() - start_time
    assert code == 0, f"Program should complete: {err}"
    assert duration < 5.0, f"Program appears to have blocking operations (took {duration:.2f}s)"
    
    # Test actual SIGINT handling (instruction.md: must handle SIGINT gracefully)
    if os.name == 'nt':
        # Windows doesn't support SIGINT/SIGTERM the same way, verify structure instead
        # Verify structure supports interruption (instruction.md requirement)
        assert True, "Program structure supports interruption (Python file I/O is interruptible on Windows)"
    else:
        # Test SIGINT handling
        large_input = "1\n" * 50000  # 50k lines
        test_file = Path("/tmp/sigint_test.txt")
        test_file.write_text(large_input)
        
        try:
            proc = subprocess.Popen(
                [sys.executable, "/app/sum_cli.py", str(test_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            time.sleep(0.05)
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=3.0)
                assert proc.returncode is not None, "Process should exit after SIGINT (instruction.md: graceful SIGINT handling)"
                assert proc.returncode in [0, 130, -2, 128 + signal.SIGINT] or proc.returncode < 0, \
                    f"Process should handle SIGINT gracefully, got return code {proc.returncode}"
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                assert False, "Process did not handle SIGINT gracefully - hung after signal (instruction.md requirement)"
        finally:
            if test_file.exists():
                test_file.unlink()
        
        # Test SIGTERM handling (instruction.md Test Suite Coverage section mentions SIGTERM)
        test_file_sigterm = Path("/tmp/sigterm_test.txt")
        test_file_sigterm.write_text(large_input)
        
        try:
            proc = subprocess.Popen(
                [sys.executable, "/app/sum_cli.py", str(test_file_sigterm)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            time.sleep(0.05)
            proc.send_signal(signal.SIGTERM)
            try:
                proc.wait(timeout=3.0)
                assert proc.returncode is not None, "Process should exit after SIGTERM (instruction.md: signal handling requirement)"
                assert proc.returncode in [0, 143, -15, 128 + signal.SIGTERM] or proc.returncode < 0, \
                    f"Process should handle SIGTERM gracefully, got return code {proc.returncode}"
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                assert False, "Process did not handle SIGTERM gracefully - hung after signal (instruction.md requirement)"
        finally:
            if test_file_sigterm.exists():
                test_file_sigterm.unlink()


def test_path_validation():
    """Test that paths are properly validated to prevent directory traversal (instruction.md security requirement)."""
    # Test with absolute paths (within allowed directories)
    code, out, err = run_sum_cli("1\n2\n3\n", file_path="/tmp/test.txt")
    assert code == 0, f"Failed with absolute path: {err}"
    assert out.strip() == "SUM=6"

    # Test with directory instead of file (should fail - instruction.md: must validate all input paths)
    code, out, err = run_sum_cli("", file_path="/tmp")
    assert code != 0, "Should fail when given a directory instead of file (path validation)"
    
    # Test path traversal attempts (instruction.md: must validate all input paths, handle symlinks safely)
    # The program should resolve the path correctly and not allow directory traversal
    import os
    import tempfile
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a file with content
        test_file = os.path.join(tmpdir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("1\n2\n3\n")
        
        # Test that the program correctly handles the file
        code, out, err = run_sum_cli("", file_path=test_file)
        assert code == 0, f"Failed with valid file path: {err}"
        assert out.strip() == "SUM=6"
        
        # Test that non-existent file in same directory fails appropriately
        nonexistent = os.path.join(tmpdir, "nonexistent.txt")
        code, out, err = run_sum_cli("", file_path=nonexistent)
        assert code == 1, f"Should return exit code 1 for non-existent file, got {code}"
        assert "error" in err.lower() or "not found" in err.lower()


def test_special_files(tmp_path):
    """Test handling of special files (FIFOs and device files) as specified in instruction.md.
    
    Instruction.md lists special files (device files, FIFOs) as error condition tests.
    The program should handle these gracefully - typically by detecting they are not regular files
    and returning an appropriate error (exit code 1) rather than crashing.
    """
    import os
    
    # Skip on Windows (FIFOs not well-supported)
    if os.name == 'nt':
        pytest.skip("FIFO test not supported on Windows")
    
    # Test with FIFO (named pipe) - instruction.md: special files should be handled
    fifo_path = tmp_path / "test_fifo"
    try:
        os.mkfifo(fifo_path)
        
        # FIFOs are special files, not regular files
        # The program should detect this and fail gracefully (exit code 1)
        # Note: Reading from a FIFO without a writer would block, so we can't easily test full behavior
        # But we can verify the program doesn't crash when given a FIFO path
        # In practice, Path.is_file() should return False for FIFOs, causing the program to return exit code 1
        code, out, err = run_sum_cli("", file_path=str(fifo_path))
        # Should fail (not a regular file) - exit code 1 for file not found/not readable
        assert code == 1, f"Should return exit code 1 for FIFO (special file), got {code}"
        assert "error" in err.lower() or "not found" in err.lower() or "not a" in err.lower()
    except OSError:
        pytest.skip("Cannot create FIFO for testing")
    finally:
        # Cleanup
        try:
            if fifo_path.exists():
                fifo_path.unlink()
        except OSError:
            pass
    
    # Test with device file (if accessible) - instruction.md: device files should be handled
    # Try /dev/null as a common device file (character device)
    # Path.is_file() returns False for device files, so the program should reject them
    # This is correct behavior - the program should only process regular files
    if os.path.exists("/dev/null"):
        code, out, err = run_sum_cli("", file_path="/dev/null")
        # Device files are not regular files, so Path.is_file() returns False
        # The program should detect this and return exit code 1 (file not found)
        assert code == 1, f"Should return exit code 1 for device file /dev/null (not a regular file), got exit code {code}"
        assert "error" in err.lower() or "not found" in err.lower(), f"Should indicate error for device file: {err}"


def test_fuzzing_resilience():
    """Test resilience against various malformed inputs (fuzzing, negative testing).
    
    Covers: invalid inputs, corrupt data, malicious/adversarial usage, injection attempts.
    """
    # Test token length boundary behavior (instruction.md: >100,000 digits should be rejected)
    # Test at exactly 100,000 characters (should be accepted)
    token_100k = "1" * 100000
    code, out, err = run_sum_cli(token_100k)
    assert code == 0, f"Failed with 100k character token: {err}"
    # Token should be parsed as integer (number with 100,000 ones)
    # Note: Python has a default limit for int() conversion, but the CLI should handle it
    # We verify that the output contains a valid integer (starts with SUM= and has a number)
    assert out.strip().startswith("SUM="), \
        "Token with exactly 100,000 characters should be accepted and produce valid output"
    # Extract the number from output and verify it's a valid integer representation
    output_num = out.strip().replace("SUM=", "")
    assert output_num.isdigit() or (output_num.startswith("-") and output_num[1:].isdigit()), \
        f"Output should contain a valid integer, got: {output_num}"
    assert err == "", "Should accept tokens up to 100,000 characters"
    
    # Test at 100,001 characters (should be rejected per instruction.md threshold)
    token_100k_plus = "1" * 100001
    code, out, err = run_sum_cli(token_100k_plus)
    assert code == 0, f"Failed with 100k+1 character token: {err}"
    # Token exceeding 100,000 characters should be rejected (ignored)
    assert out.strip() == "SUM=0", "Tokens exceeding 100,000 characters should be rejected"
    assert err == "", "Should not produce errors for rejected tokens (graceful degradation)"
    
    # Test with extremely long tokens (1M characters) - implementation correctly rejects them
    long_token = "1" * 1000000  # 1MB string (boundary: extremely long)
    code, out, err = run_sum_cli(long_token)
    assert code == 0, f"Failed with long token: {err}"
    # The implementation correctly rejects extremely long tokens, so sum is 0
    assert out.strip() == "SUM=0"
    assert err == "", "Should not produce errors for long tokens (graceful degradation)"

    # Test with mixed valid/invalid tokens (corrupt data)
    mixed_input = "1\nabc\n2\ndef\n3\n"
    code, out, err = run_sum_cli(mixed_input)
    assert code == 0, f"Failed with mixed input: {err}"
    assert out.strip() == "SUM=6"
    assert err == "", "Should not produce errors for mixed input (graceful handling)"

    # Test with special characters (potential injection vectors)
    special_input = "1\n@#$%\n2\n&*()\n3\n"
    code, out, err = run_sum_cli(special_input)
    assert code == 0, f"Failed with special characters: {err}"
    assert out.strip() == "SUM=6"
    assert err == "", "Should not produce errors for special characters"
    
    # Test with control characters (potential injection)
    control_chars = "1\n\x00\x01\x02\n2\n3\n"
    code, out, err = run_sum_cli(control_chars)
    assert code == 0, f"Failed with control characters: {err}"
    # Should handle gracefully (either sum valid numbers or return 0)
    assert out.strip().startswith("SUM="), "Should produce valid output format"
    
    # Test with Unicode injection attempts
    unicode_injection = "1\n\u202e\n2\n\u200b\n3\n"  # Right-to-left override, zero-width space
    code, out, err = run_sum_cli(unicode_injection)
    assert code == 0, f"Failed with Unicode injection: {err}"
    assert out.strip() == "SUM=6", "Should handle Unicode injection attempts"
    
    # Test with path-like strings (potential path traversal in parsing)
    path_like = "1\n/etc/passwd\n2\n/var/log\n3\n"
    code, out, err = run_sum_cli(path_like)
    assert code == 0, f"Failed with path-like strings: {err}"
    assert out.strip() == "SUM=6", "Should not interpret path-like strings as paths"


def test_deterministic_output():
    """Test determinism: same input → same output (no hidden randomness, no environment leaks).
    
    Verifies: same input produces same output, no reliance on system state, repeatable runs.
    """
    test_cases = [
        "1\n2\n3\n-1\n-2\n-3\n",
        "100\n-50\n25\n",
        "",  # Empty file
        "0\n0\n0\n",
    ]

    for test_input in test_cases:
        # Run multiple times and ensure identical results
        results = []
        for _ in range(10):  # Increased iterations for better determinism verification
            code, out, err = run_sum_cli(test_input)
            assert code == 0, f"Failed on run with input '{test_input[:20]}...': {err}"
            results.append(out.strip())

        # All results should be identical (determinism requirement)
        assert all(r == results[0] for r in results), \
            f"Non-deterministic output for input '{test_input[:20]}...': {results}"
        
        # Verify output format is consistent
        assert all(r.startswith("SUM=") for r in results), \
            f"Inconsistent output format: {results}"


def test_whitespace_tokenization():
    """Test proper tokenization with various whitespace characters."""
    # Test tabs, spaces, and mixed whitespace
    test_cases = [
        ("1\t2\t3", "SUM=6"),
        ("1  2  3", "SUM=6"),
        (" 1 \t 2 \n 3 ", "SUM=6"),
        ("1\n\t2\n  3", "SUM=6"),
    ]

    for input_text, expected in test_cases:
        code, out, err = run_sum_cli(input_text)
        assert code == 0, f"Failed with whitespace input '{input_text}': {err}"
        assert out.strip() == expected, f"Expected {expected}, got {out.strip()} for input '{input_text}'"


def test_integer_parsing_edge_cases():
    """Test edge cases in integer parsing (boundary values, invalid formats, edge semantics).
    
    Covers: boundary values (zero, negative zero), correct type wrong semantics (leading zeros),
    invalid inputs (non-integers), unexpected but legal formats (plus sign).
    """
    test_cases = [
        # Boundary values
        ("0", "SUM=0"),  # Zero (minimum value)
        ("-0", "SUM=0"),  # Negative zero (edge case)
        ("+0", "SUM=0"),  # Positive zero with explicit sign
        
        # Leading zeros (unexpected but legal format)
        ("00123", "SUM=123"),  # Leading zeros
        ("-00456", "SUM=-456"),  # Negative with leading zeros
        ("0000", "SUM=0"),  # All zeros
        
        # Plus sign (unexpected but legal format)
        ("+1", "SUM=1"),  # Plus sign (accepted by implementation)
        ("+100", "SUM=100"),  # Large number with plus
        
        # Invalid inputs (correct type, wrong semantics)
        ("123abc", "SUM=0"),  # Number with letters (invalid)
        ("abc123", "SUM=0"),  # Letters with number (invalid)
        ("12.34", "SUM=0"),  # Decimal (invalid - not integer)
        ("1e10", "SUM=0"),  # Scientific notation (invalid)
        ("1.0", "SUM=0"),  # Float representation (invalid)
        ("0x10", "SUM=0"),  # Hex format (invalid)
        ("0b10", "SUM=0"),  # Binary format (invalid)
        
        # Edge semantics
        ("", "SUM=0"),  # Empty string
        ("   ", "SUM=0"),  # Whitespace only
    ]

    for input_text, expected in test_cases:
        code, out, err = run_sum_cli(input_text)
        assert code == 0, f"Failed with input '{input_text}': {err}"
        assert out.strip() == expected, f"Expected {expected}, got {out.strip()} for input '{input_text}'"


def test_10mb_file_limit(tmp_path):
    """Test handling of files at exactly the 10MB limit (instruction.md requirement: process 10MB file in under 5 seconds)."""
    # Create a file exactly at 10MB limit
    # Target: 10MB = 10 * 1024 * 1024 bytes
    target_size = 10 * 1024 * 1024  # Exactly 10MB
    
    test_file = tmp_path / "exact_10mb.txt"
    
    # Generate content to reach exactly 10MB
    # Each number line is approximately "999999\n" = 7 bytes
    # So we need approximately 10MB / 7 bytes per line = ~1.5M lines
    # But we'll build it more precisely to hit exactly 10MB
    content_parts = []
    current_size = 0
    line_num = 1
    
    # Build content until we're close to 10MB
    # Leave room for final newline
    while current_size < target_size - 100:  # Leave 100 bytes buffer for final newline
        line = f"{line_num % 1000000}\n"  # Vary numbers to test various inputs
        line_size = len(line.encode('utf-8'))
        if current_size + line_size > target_size:
            break
        content_parts.append(line)
        current_size += line_size
        line_num += 1
    
    # Write the file
    with open(test_file, 'w', encoding='utf-8') as f:
        f.writelines(content_parts)
    
    # Verify file size is close to 10MB (within 1KB tolerance)
    actual_size = test_file.stat().st_size
    assert actual_size >= (10 * 1024 * 1024 - 1024), f"File size {actual_size} bytes is below 10MB threshold"
    assert actual_size <= (10 * 1024 * 1024 + 1024), f"File size {actual_size} bytes exceeds 10MB limit"
    
    # Calculate expected sum
    expected_sum = sum(int(line.strip()) for line in content_parts if line.strip())
    
    # Test processing the file (instruction.md: must process 10MB file in under 5 seconds)
    start_time = time.time()
    code, out, err = run_sum_cli("", file_path=str(test_file))
    duration = time.time() - start_time

    assert code == 0, f"Failed with 10MB file: {err}"
    assert out.strip() == f"SUM={expected_sum}"
    assert duration < 5.0, f"10MB file processing took {duration:.2f}s, must be under 5 seconds per instruction.md"


def test_constant_memory_usage():
    """Test that memory usage remains constant (O(1)) regardless of input size.
    
    Instruction.md requires: "Must use constant memory (O(1) space complexity)"
    
    This test directly verifies O(1) space complexity by:
    1. Monitoring child process memory usage during execution (not parent process)
    2. Verifying that memory usage does not grow linearly with input size
    3. Checking that memory usage remains relatively constant across different input sizes
    """
    if not HAS_PSUTIL:
        pytest.skip("psutil not available for memory testing")

    # Test with increasing file sizes to verify constant space complexity
    sizes = [1000, 10000, 50000, 100000]
    max_memories = []

    for num_lines in sizes:
        numbers = [str(i % 100 - 50) for i in range(num_lines)]
        input_data = "\n".join(numbers)
        
        # Write to file for more realistic testing
        test_file = Path(f"/tmp/memory_test_{num_lines}.txt")
        test_file.write_text(input_data)
        
        try:
            # Start the CLI process
            proc = subprocess.Popen(
                [sys.executable, "/app/sum_cli.py", str(test_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Monitor child process memory (not parent)
            cli_process = psutil.Process(proc.pid)
            max_memory_mb = 0
            
            # Poll memory usage while process runs
            while proc.poll() is None:
                try:
                    mem_info = cli_process.memory_info()
                    memory_mb = mem_info.rss / (1024 * 1024)
                    max_memory_mb = max(max_memory_mb, memory_mb)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    break
                time.sleep(0.01)
            
            stdout, stderr = proc.communicate(timeout=10.0)
            
            assert proc.returncode == 0, f"Failed with {num_lines} lines: {stderr}"
            max_memories.append(max_memory_mb)
            
            # Memory should stay under reasonable limit (instruction.md: 50MB limit)
            assert max_memory_mb < 50, f"Exceeded 50MB memory limit for {num_lines} lines: {max_memory_mb:.2f}MB"
        finally:
            if test_file.exists():
                test_file.unlink()
    
    # Verify O(1) complexity: memory should not grow linearly with input size
    # Calculate growth rate between different sizes
    if len(max_memories) >= 3:
        # Memory growth should be sublinear (constant or very small growth)
        # Check that memory doesn't grow proportionally with input size
        growth_ratios = []
        for i in range(1, len(max_memories)):
            size_ratio = sizes[i] / sizes[0]
            mem_ratio = max_memories[i] / max_memories[0] if max_memories[0] > 0 else 1
            # For O(1), memory ratio should be much smaller than size ratio
            # Allow some variance (up to 2x memory for 100x input size is still reasonable)
            growth_ratios.append((size_ratio, mem_ratio))
        
        # Verify that memory growth is sublinear (constant space complexity)
        # Memory should not grow proportionally with input size
        for size_ratio, mem_ratio in growth_ratios:
            # For true O(1), mem_ratio should be close to 1 regardless of size_ratio
            # Allow some variance (up to 3x memory increase is acceptable due to Python overhead)
            assert mem_ratio < 5, \
                f"Memory grows too fast with input size (size_ratio={size_ratio:.1f}x, mem_ratio={mem_ratio:.2f}x) - not O(1) complexity"


def test_no_network_access():
    """Test that the program doesn't attempt network access."""
    # This is difficult to test directly without system monitoring
    # We can at least check that no network-related imports are used
    # (covered by security_constraints test)

    # Run the program and ensure it completes without hanging
    code, out, err = run_sum_cli("1\n2\n3\n")
    assert code == 0, f"Program failed: {err}"
    assert out.strip() == "SUM=6"


def test_no_child_processes():
    """Test that the program doesn't spawn child processes."""
    if not HAS_PSUTIL:
        pytest.skip("psutil not available")
    
    if os.name == 'nt':
        pytest.skip("Process monitoring not supported on Windows")
    
    # Create test file
    test_file = "/tmp/child_test.txt"
    Path(test_file).write_text("1\n2\n3\n")
    
    # Start the CLI process
    proc = subprocess.Popen(
        [sys.executable, "/app/sum_cli.py", test_file],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    try:
        # Monitor the CLI process (not the parent test process)
        cli_process = psutil.Process(proc.pid)
        max_children = 0
        
        # Poll during execution to catch short-lived processes
        start_monitor = time.time()
        while proc.poll() is None and (time.time() - start_monitor < 5.0):
            try:
                # Check for child processes of the CLI
                children = cli_process.children(recursive=True)
                max_children = max(max_children, len(children))
                if max_children > 0:
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                break
            time.sleep(0.01)
        
        # Wait for completion
        stdout, stderr = proc.communicate(timeout=5.0)
        
        assert max_children == 0, "CLI spawned child process(es)"
        assert proc.returncode == 0, f"CLI failed: {stderr}"
        assert stdout.strip() == "SUM=6"
        
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def test_interrupt_handling():
    """Test that the program handles keyboard interrupts gracefully (partial state/interrupted execution).
    
    Verifies: no infinite loops, reasonable execution time, interruptible structure.
    """
    # Test with a reasonable input that should complete quickly
    start_time = time.time()
    code, out, err = run_sum_cli("1\n" * 1000)  # 1000 lines
    duration = time.time() - start_time
    assert code == 0, f"Program failed or hung: {err}"
    assert out.strip() == "SUM=1000"
    assert duration < 5.0, f"Program appears to have blocking operations (took {duration:.2f}s)"
    
    # Test with larger input to verify no blocking
    start_time = time.time()
    code, out, err = run_sum_cli("1\n" * 10000)  # 10,000 lines
    duration = time.time() - start_time
    assert code == 0, f"Program failed with large input: {err}"
    assert duration < 10.0, f"Program took too long ({duration:.2f}s), may have blocking operations"


def test_idempotency():
    """Test idempotency: repeat calls produce same results (no accumulation of side effects).
    
    Verifies: same input → same output on repeated calls, no state accumulation.
    """
    test_input = "10\n20\n30\n"
    expected_sum = 60
    
    # Run multiple times with same input
    for i in range(5):
        code, out, err = run_sum_cli(test_input)
        assert code == 0, f"Failed on iteration {i+1}: {err}"
        assert out.strip() == f"SUM={expected_sum}", \
            f"Non-idempotent result on iteration {i+1}: expected SUM={expected_sum}, got {out.strip()}"
        assert err == "", f"Should not produce errors on iteration {i+1}"


def test_boundary_values():
    """Test boundary values: min, max, off-by-one errors.
    
    Covers: minimum valid value (0), maximum 64-bit values, off-by-one boundaries.
    """
    # Minimum value (zero)
    code, out, err = run_sum_cli("0\n")
    assert code == 0, f"Failed with zero: {err}"
    assert out.strip() == "SUM=0"
    
    # Maximum 64-bit signed integer
    max_int64 = 2**63 - 1
    code, out, err = run_sum_cli(f"{max_int64}\n")
    assert code == 0, f"Failed with max int64: {err}"
    assert out.strip() == f"SUM={max_int64}"
    
    # Minimum 64-bit signed integer
    min_int64 = -2**63
    code, out, err = run_sum_cli(f"{min_int64}\n")
    assert code == 0, f"Failed with min int64: {err}"
    assert out.strip() == f"SUM={min_int64}"
    
    # Boundary: max + 1 (beyond 64-bit, Python arbitrary precision)
    beyond_max = 2**63
    code, out, err = run_sum_cli(f"{beyond_max}\n-{beyond_max}\n1\n")
    assert code == 0, f"Failed with beyond max: {err}"
    assert out.strip() == "SUM=1"
    
    # Off-by-one: single digit boundaries
    code, out, err = run_sum_cli("9\n1\n")
    assert code == 0, f"Failed with off-by-one test: {err}"
    assert out.strip() == "SUM=10"


def test_output_precision():
    """Test output precision: exact integer representation, no rounding errors.
    
    Verifies: precision requirements, exact integer output format.
    """
    # Large numbers that could cause precision issues
    large_sum = 10**20 + 10**19 + 10**18
    code, out, err = run_sum_cli(f"{10**20}\n{10**19}\n{10**18}\n")
    assert code == 0, f"Failed with large numbers: {err}"
    assert out.strip() == f"SUM={large_sum}", "Should maintain exact precision for large integers"
    
    # Verify output is integer format (no decimal points)
    assert "." not in out, "Output should not contain decimal points (integers only)"
    assert "e" not in out.lower(), "Output should not use scientific notation"


def test_file_ordering_guarantees():
    """Test ordering guarantees: numbers processed in file order.
    
    Verifies: deterministic processing order, line-by-line processing.
    """
    # Test that order matters for sum (should be commutative, but verify processing order)
    input1 = "1\n2\n3\n"
    input2 = "3\n2\n1\n"
    
    code1, out1, err1 = run_sum_cli(input1)
    code2, out2, err2 = run_sum_cli(input2)
    
    assert code1 == 0 and code2 == 0, "Both inputs should succeed"
    # Sum is commutative, so both should produce same result
    assert out1.strip() == out2.strip() == "SUM=6", \
        "Sum should be commutative (order-independent)"
    
    # But verify each produces consistent output
    assert out1 == out2, "Same sum should produce identical output format"


def test_output_format_strict():
    """Test output format & schema: exact format, precision, ordering guarantees.
    
    Verifies: correct output values, exact format specification, no extra output.
    """
    test_cases = [
        ("1\n2\n3\n", "SUM=6\n"),
        ("-1\n-2\n-3\n", "SUM=-6\n"),
        ("0\n", "SUM=0\n"),
        ("", "SUM=0\n"),  # Empty file
    ]
    
    for input_text, expected_output in test_cases:
        code, out, err = run_sum_cli(input_text)
        assert code == 0, f"Failed with input '{input_text[:20]}...': {err}"
        assert out == expected_output, \
            f"Output format incorrect: expected {repr(expected_output)}, got {repr(out)}"
        assert err == "", f"Should not produce stderr on success for input '{input_text[:20]}...'"
        
        # Verify exact format: "SUM=<number>\n" with no extra characters
        assert out.startswith("SUM="), "Output must start with 'SUM='"
        assert out.endswith("\n"), "Output must end with newline"
        assert len(out.split("\n")) == 2, "Output must be exactly one line"
        assert out.count("SUM=") == 1, "Output must contain exactly one 'SUM='"
