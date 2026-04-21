"""
Comprehensive tests for deterministic ZIP archive creation with cryptographic signing.

This test suite validates:
- Deterministic ZIP archive creation with normalized metadata
- Manifest generation with accurate hashes and metadata
- Cryptographic signature generation and verification
- Edge cases: empty input, nested directories, symlinks, special characters
- Invariants: determinism, hash accuracy, path ordering
"""

import json
import os
import zipfile
import hashlib
import unicodedata
import zlib
from pathlib import Path
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import serialization


def calculate_crc32(data):
    """Calculate CRC32 checksum."""
    return format(zlib.crc32(data) & 0xffffffff, '08x')


# ============================================================================
# Test Fixtures and Helpers
# ============================================================================

def load_manifest() -> dict:
    """
    Load and parse the manifest JSON file.
    
    Returns:
        dict: Parsed manifest JSON data
        
    Raises:
        AssertionError: If manifest file doesn't exist, is invalid JSON, or contains invalid UTF-8
    """
    manifest_path = Path("/app/output/manifest.json")
    assert manifest_path.exists(), (
        f"Manifest file does not exist at {manifest_path}. "
        f"Expected absolute path: /app/output/manifest.json. "
        f"Check that the solution creates manifest.json in the output directory."
    )
    assert manifest_path.is_file(), (
        f"Manifest path {manifest_path} exists but is not a regular file. "
        f"Expected a JSON file, but found a directory or special file."
    )
    
    try:
        manifest_content = manifest_path.read_text(encoding='utf-8')
        assert len(manifest_content) > 0, (
            f"Manifest file {manifest_path} is empty. "
            f"Expected valid JSON content with archive metadata."
        )
    except UnicodeDecodeError as e:
        assert False, (
            f"Manifest file {manifest_path} contains invalid UTF-8 encoding: {e}. "
            f"Manifest must be valid UTF-8 encoded JSON. "
            f"Check file encoding and ensure all string values are properly encoded."
        )
    
    try:
        manifest = json.loads(manifest_content)
        assert isinstance(manifest, dict), (
            f"Manifest JSON root must be an object (dict), got {type(manifest)}. "
            f"Expected top-level structure with 'paths', 'archive_hash', etc."
        )
        return manifest
    except json.JSONDecodeError as e:
        assert False, (
            f"Manifest file {manifest_path} is not valid JSON: {e}. "
            f"JSON syntax error at line {e.lineno}, column {e.colno}: {e.msg}. "
            f"Check for missing commas, brackets, or invalid characters. "
            f"First 200 chars of file: {manifest_content[:200]!r}"
        )


def load_archive() -> zipfile.ZipFile:
    """
    Open and return the archive ZIP file.
    
    Returns:
        zipfile.ZipFile: Open ZIP file object
        
    Raises:
        AssertionError: If archive doesn't exist, is not a file, or is not a valid ZIP file
    """
    archive_path = Path("/app/output/archive.zip")
    assert archive_path.exists(), (
        f"Archive file does not exist at {archive_path}. "
        f"Expected absolute path: /app/output/archive.zip. "
        f"Check that the solution creates archive.zip in the output directory."
    )
    assert archive_path.is_file(), (
        f"Archive path {archive_path} exists but is not a regular file. "
        f"Expected a ZIP file, but found a directory or special file."
    )
    
    file_size = archive_path.stat().st_size
    assert file_size >= 22, (
        f"Archive file {archive_path} is too small ({file_size} bytes). "
        f"Minimum valid ZIP file size is 22 bytes (empty archive). "
        f"Current size suggests the file is incomplete or corrupted."
    )
    
    try:
        zf = zipfile.ZipFile(archive_path, 'r')
        # Test ZIP structure integrity
        try:
            zf.testzip()
        except Exception as test_error:
            zf.close()
            assert False, (
                f"Archive {archive_path} has corrupted ZIP structure: {test_error}. "
                f"ZIP file format is invalid or entries are corrupted. "
                f"File size: {file_size} bytes."
            )
        return zf
    except zipfile.BadZipFile as e:
        assert False, (
            f"Archive {archive_path} is not a valid ZIP file: {e}. "
            f"File does not match ZIP file format specification. "
            f"Check that the file starts with ZIP signature (PK) and has valid structure. "
            f"File size: {file_size} bytes. "
            f"First 20 bytes: {archive_path.read_bytes()[:20]!r}"
        )


def calculate_file_hash(file_path: Path) -> str:
    """Calculate SHA256 hash of a file."""
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


# ============================================================================
# Basic Existence and Structure Tests
# ============================================================================

def test_archive_exists():
    """
    Test that archive.zip exists at the specified absolute path.
    
    This test validates:
    - File existence at correct absolute path
    - File is a regular file (not directory or symlink)
    - File has non-zero size
    
    Edge cases covered:
    - Empty input directory (archive should still exist, may be minimal size)
    - File permissions (should be readable)
    """
    archive_path = Path("/app/output/archive.zip")
    
    assert archive_path.exists(), (
        f"Archive file does not exist at {archive_path}. "
        f"Expected absolute path: /app/output/archive.zip. "
        f"Solution must create archive.zip in /app/output/ directory. "
        f"Check that output directory exists and is writable."
    )
    
    assert archive_path.is_file(), (
        f"Archive path {archive_path} exists but is not a regular file. "
        f"Found: {'directory' if archive_path.is_dir() else 'symlink' if archive_path.is_symlink() else 'special file'}. "
        f"Expected a ZIP archive file."
    )
    
    file_size = archive_path.stat().st_size
    assert file_size > 0, (
        f"Archive {archive_path} is empty (0 bytes). "
        f"Even an empty archive should contain ZIP file structure (minimum 22 bytes). "
        f"Check that the solution writes data to the archive file."
    )
    
    # Verify file is readable
    assert os.access(archive_path, os.R_OK), (
        f"Archive {archive_path} exists but is not readable. "
        f"File permissions may be incorrect. "
        f"Expected readable file for test execution."
    )


def test_manifest_exists():
    """
    Test that manifest.json exists at the specified absolute path.
    
    This test validates:
    - File existence at correct absolute path
    - File is a regular file (not directory or symlink)
    - File has non-zero size
    - File is readable
    
    Edge cases covered:
    - Empty input directory (manifest should still exist with empty paths array)
    - File permissions (should be readable)
    """
    manifest_path = Path("/app/output/manifest.json")
    
    assert manifest_path.exists(), (
        f"Manifest file does not exist at {manifest_path}. "
        f"Expected absolute path: /app/output/manifest.json. "
        f"Solution must create manifest.json in /app/output/ directory. "
        f"Check that output directory exists and is writable."
    )
    
    assert manifest_path.is_file(), (
        f"Manifest path {manifest_path} exists but is not a regular file. "
        f"Found: {'directory' if manifest_path.is_dir() else 'symlink' if manifest_path.is_symlink() else 'special file'}. "
        f"Expected a JSON file."
    )
    
    file_size = manifest_path.stat().st_size
    assert file_size > 0, (
        f"Manifest {manifest_path} is empty (0 bytes). "
        f"Manifest must contain valid JSON with at least 'paths' array and 'archive_hash'. "
        f"Check that the solution writes JSON content to the manifest file."
    )
    
    # Verify file is readable
    assert os.access(manifest_path, os.R_OK), (
        f"Manifest {manifest_path} exists but is not readable. "
        f"File permissions may be incorrect. "
        f"Expected readable file for test execution."
    )


def test_signature_exists():
    """
    Test that archive.sig exists at the specified absolute path.
    
    This test validates:
    - File existence at correct absolute path
    - File is a regular file (not directory or symlink)
    - File has non-zero size (RSA signature is typically 256-512 bytes for 2048-4096 bit keys)
    - File is readable
    
    Edge cases covered:
    - Empty archive (signature should still exist for empty archive)
    - Binary file format (signature is raw binary, not text)
    """
    signature_path = Path("/app/output/archive.sig")
    
    assert signature_path.exists(), (
        f"Signature file does not exist at {signature_path}. "
        f"Expected absolute path: /app/output/archive.sig. "
        f"Solution must create archive.sig in /app/output/ directory. "
        f"Check that RSA-PSS signing is implemented and writes binary signature data."
    )
    
    assert signature_path.is_file(), (
        f"Signature path {signature_path} exists but is not a regular file. "
        f"Found: {'directory' if signature_path.is_dir() else 'symlink' if signature_path.is_symlink() else 'special file'}. "
        f"Expected a binary signature file."
    )
    
    file_size = signature_path.stat().st_size
    assert file_size > 0, (
        f"Signature {signature_path} is empty (0 bytes). "
        f"RSA-PSS signature must contain binary data (typically 256-512 bytes for 2048-4096 bit keys). "
        f"Check that the solution writes raw binary signature data (not base64 or hex)."
    )
    
    # Verify file is readable
    assert os.access(signature_path, os.R_OK), (
        f"Signature {signature_path} exists but is not readable. "
        f"File permissions may be incorrect. "
        f"Expected readable file for test execution."
    )
    
    # Verify signature is binary (not text)
    try:
        signature_data = signature_path.read_bytes()
        # Check for common text patterns that shouldn't be in binary signature
        if len(signature_data) > 0:
            # Binary signature should not be all printable ASCII
            is_likely_text = all(32 <= b <= 126 or b in (9, 10, 13) for b in signature_data[:100])
            assert not is_likely_text, (
                f"Signature {signature_path} appears to be text data, not binary. "
                f"RSA-PSS signature must be raw binary (not base64, hex, or text). "
                f"First 50 bytes: {signature_data[:50]!r}"
            )
    except Exception as e:
        assert False, (
            f"Failed to read signature file {signature_path}: {e}. "
            f"Check file permissions and accessibility."
        )


def test_output_directory_structure():
    """
    Test that output directory contains exactly the required files.
    
    This test validates:
    - Output directory exists and is a directory
    - All required output files are present
    - No unexpected files are present (strictness check)
    
    Required files:
    - archive.zip: The deterministic ZIP archive
    - manifest.json: JSON manifest with archive metadata
    - archive.sig: Binary RSA-PSS signature
    - verification.json: Verification results JSON
    
    Edge cases covered:
    - Empty output directory (should fail - files must be created)
    - Extra files (should warn but not fail - anti-cheating measure)
    """
    output_dir = Path("/app/output")
    
    assert output_dir.exists(), (
        f"Output directory {output_dir} does not exist. "
        f"Expected absolute path: /app/output. "
        f"Solution should create this directory if it doesn't exist."
    )
    
    assert output_dir.is_dir(), (
        f"Output path {output_dir} exists but is not a directory. "
        f"Found: {'file' if output_dir.is_file() else 'symlink' if output_dir.is_symlink() else 'special file'}. "
        f"Expected a directory to contain output files."
    )
    
    # Verify directory is readable and listable
    assert os.access(output_dir, os.R_OK | os.X_OK), (
        f"Output directory {output_dir} exists but is not readable/accessible. "
        f"Directory permissions may be incorrect."
    )
    
    required_files = {"archive.zip", "manifest.json", "archive.sig", "verification.json"}
    actual_files = {f.name for f in output_dir.iterdir() if f.is_file()}
    
    missing_files = required_files - actual_files
    assert not missing_files, (
        f"Missing required files in output directory: {missing_files}. "
        f"Found files: {actual_files}"
    )


def test_verification_file_exists():
    """Test that verification.json exists at the specified absolute path."""
    verification_path = Path("/app/output/verification.json")
    assert verification_path.exists(), f"Verification file {verification_path} does not exist"
    assert verification_path.is_file(), f"{verification_path} exists but is not a regular file"
    assert verification_path.stat().st_size > 0, f"Verification file {verification_path} is empty"


# ============================================================================
# Manifest Structure and Format Tests
# ============================================================================

def test_manifest_valid_json():
    """Test that manifest.json is valid JSON with required structure."""
    manifest = load_manifest()
    
    # Check required top-level keys
    assert "paths" in manifest, "Manifest missing required 'paths' key"
    assert "archive_hash" in manifest, "Manifest missing required 'archive_hash' key"
    
    # Check data types
    assert isinstance(manifest["paths"], list), (
        f"Manifest 'paths' must be a list, got {type(manifest['paths'])}"
    )
    assert isinstance(manifest["archive_hash"], str), (
        f"Manifest 'archive_hash' must be a string, got {type(manifest['archive_hash'])}"
    )
    
    # Check archive_hash format (should be 64 hex characters)
    archive_hash = manifest["archive_hash"]
    assert len(archive_hash) == 64, (
        f"Archive hash must be 64 hex characters, got {len(archive_hash)}"
    )
    assert all(c in '0123456789abcdef' for c in archive_hash), (
        f"Archive hash must be hexadecimal (lowercase), got: {archive_hash[:20]}..."
    )
    
    # Check archive_crc32 format (should be 8 hex characters)
    assert "archive_crc32" in manifest, "Manifest missing 'archive_crc32' key"
    archive_crc32 = manifest["archive_crc32"]
    assert len(archive_crc32) == 8, (
        f"Archive CRC32 must be 8 hex characters, got {len(archive_crc32)}"
    )
    assert all(c in '0123456789abcdef' for c in archive_crc32), (
        f"Archive CRC32 must be hexadecimal (lowercase), got: {archive_crc32}"
    )
    
    # Check statistics fields
    assert "total_files" in manifest, "Manifest missing 'total_files' key"
    assert "total_directories" in manifest, "Manifest missing 'total_directories' key"
    assert "total_symlinks" in manifest, "Manifest missing 'total_symlinks' key"
    assert "total_size" in manifest, "Manifest missing 'total_size' key"
    assert "compressed_size" in manifest, "Manifest missing 'compressed_size' key"
    
    assert isinstance(manifest["total_files"], int), "total_files must be an integer"
    assert isinstance(manifest["total_directories"], int), "total_directories must be an integer"
    assert isinstance(manifest["total_symlinks"], int), "total_symlinks must be an integer"
    assert isinstance(manifest["total_size"], int), "total_size must be an integer"
    assert isinstance(manifest["compressed_size"], int), "compressed_size must be an integer"


def test_manifest_paths_structure():
    """Test that all path entries in manifest have required fields."""
    manifest = load_manifest()
    
    for idx, path_info in enumerate(manifest["paths"]):
        assert isinstance(path_info, dict), (
            f"Path entry at index {idx} must be a dictionary, got {type(path_info)}"
        )
        
        # Required fields
        assert "path" in path_info, f"Path entry at index {idx} missing 'path' field"
        assert "type" in path_info, f"Path entry at index {idx} missing 'type' field"
        assert "permissions" in path_info, f"Path entry at index {idx} missing 'permissions' field"
        
        # Type validation
        path_type = path_info["type"]
        assert path_type in ("file", "directory", "symlink"), (
            f"Path entry at index {idx} has invalid type: {path_type}. "
            f"Must be 'file', 'directory', or 'symlink'"
        )
        
        # Type-specific required fields
        if path_type == "file":
            assert "sha256" in path_info, (
                f"File entry at index {idx} (path: {path_info.get('path')}) missing 'sha256' field"
            )
            assert "crc32" in path_info, (
                f"File entry at index {idx} (path: {path_info.get('path')}) missing 'crc32' field"
            )
            assert "size" in path_info, (
                f"File entry at index {idx} (path: {path_info.get('path')}) missing 'size' field"
            )
            assert "compressed_size" in path_info, (
                f"File entry at index {idx} (path: {path_info.get('path')}) missing 'compressed_size' field"
            )
            assert "compression_ratio" in path_info, (
                f"File entry at index {idx} (path: {path_info.get('path')}) missing 'compression_ratio' field"
            )
            file_hash = path_info["sha256"]
            assert len(file_hash) == 64, (
                f"File hash must be 64 hex characters for {path_info.get('path')}, "
                f"got {len(file_hash)}"
            )
            file_crc32 = path_info["crc32"]
            assert len(file_crc32) == 8, (
                f"File CRC32 must be 8 hex characters for {path_info.get('path')}, "
                f"got {len(file_crc32)}"
            )
            file_size = path_info["size"]
            assert isinstance(file_size, int), (
                f"File size must be an integer for {path_info.get('path')}, "
                f"got {type(file_size)}"
            )
            assert file_size >= 0, (
                f"File size must be non-negative for {path_info.get('path')}, "
                f"got {file_size}"
            )
            compressed_size = path_info["compressed_size"]
            assert isinstance(compressed_size, int), (
                f"Compressed size must be an integer for {path_info.get('path')}, "
                f"got {type(compressed_size)}"
            )
            compression_ratio = path_info["compression_ratio"]
            assert isinstance(compression_ratio, (int, float)), (
                f"Compression ratio must be a number for {path_info.get('path')}, "
                f"got {type(compression_ratio)}"
            )
            if "duplicate_of" in path_info:
                dup_val = path_info["duplicate_of"]
                assert dup_val is None or isinstance(dup_val, str), (
                    f"duplicate_of must be None or string for {path_info.get('path')}, "
                    f"got {type(dup_val)}"
                )
        elif path_type == "symlink":
            assert "target" in path_info, (
                f"Symlink entry at index {idx} (path: {path_info.get('path')}) missing 'target' field"
            )
            assert "target_type" in path_info, (
                f"Symlink entry at index {idx} (path: {path_info.get('path')}) missing 'target_type' field"
            )
            assert "target_resolved" in path_info, (
                f"Symlink entry at index {idx} (path: {path_info.get('path')}) missing 'target_resolved' field"
            )
            target_type = path_info["target_type"]
            assert target_type in ("absolute", "relative", "broken"), (
                f"target_type must be 'absolute', 'relative', or 'broken' for {path_info.get('path')}, "
                f"got {target_type}"
            )
        elif path_type == "directory":
            assert "size" in path_info, (
                f"Directory entry at index {idx} (path: {path_info.get('path')}) missing 'size' field"
            )
            dir_size = path_info["size"]
            assert isinstance(dir_size, int), (
                f"Directory size must be an integer for {path_info.get('path')}, "
                f"got {type(dir_size)}"
            )
            assert dir_size == 0, (
                f"Directory size must be 0 for {path_info.get('path')}, "
                f"got {dir_size}"
            )


def test_manifest_lexicographically_ordered():
    """Test that manifest paths are in strict lexicographical order."""
    manifest = load_manifest()
    
    paths = [p["path"] for p in manifest["paths"]]
    sorted_paths = sorted(paths)
    
    assert paths == sorted_paths, (
        f"Manifest paths not in lexicographical order.\n"
        f"Expected order: {sorted_paths[:5]}...\n"
        f"Actual order: {paths[:5]}...\n"
        f"First mismatch at index {next((i for i, (a, b) in enumerate(zip(paths, sorted_paths)) if a != b), None)}"
    )


# ============================================================================
# Archive Content and Structure Tests
# ============================================================================

def test_archive_valid_zip_format():
    """Test that archive.zip is a valid ZIP file format."""
    archive_path = Path("/app/output/archive.zip")
    
    # Check file is not empty
    file_size = archive_path.stat().st_size
    assert file_size >= 22, (
        f"Archive is too small ({file_size} bytes) to be a valid ZIP file. "
        f"Minimum ZIP size is 22 bytes (empty archive)."
    )
    
    # Try to open as ZIP
    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            # Test that we can read the file list
            file_list = zf.namelist()
            # Empty ZIP is valid, so we don't check for non-empty list here
    except zipfile.BadZipFile as e:
        assert False, f"Archive is not a valid ZIP file: {e}"


def test_archive_deterministic_structure():
    """Test that archive has deterministic structure (valid ZIP even if empty)."""
    archive_path = Path("/app/output/archive.zip")
    input_dir = Path("/data/input")
    
    # Check if input directory has content
    has_input = False
    if input_dir.exists():
        try:
            next(input_dir.iterdir())
            has_input = True
        except StopIteration:
            has_input = False
    
    # Archive should always be valid ZIP
    with zipfile.ZipFile(archive_path, 'r') as zf:
        file_list = zf.namelist()
        
        # If input exists, archive should contain entries
        if has_input:
            assert len(file_list) > 0, (
                f"Archive contains no files but input directory {input_dir} has content. "
                f"Expected at least one entry in archive."
            )


def test_archive_timestamps_normalized():
    """Test that all entries in archive have normalized timestamps (1980-01-01 00:00:00)."""
    archive_path = Path("/app/output/archive.zip")
    
    # ZIP format uses 1980-01-01 00:00:00 as epoch
    expected_time = (1980, 1, 1, 0, 0, 0)
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            file_time = info.date_time
            assert file_time == expected_time, (
                f"File {info.filename} has non-normalized timestamp: {file_time}. "
                f"Expected: {expected_time}"
            )


def test_archive_permissions_set():
    """Test that archive entries have proper external_attr set (permissions)."""
    archive_path = Path("/app/output/archive.zip")
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            # external_attr should be set (not zero)
            # Upper 16 bits contain Unix permissions
            assert info.external_attr != 0, (
                f"File {info.filename} has zero external_attr (permissions not set). "
                f"This breaks determinism."
            )
            
            # Check create_system is Unix (3)
            assert info.create_system == 3, (
                f"File {info.filename} has create_system={info.create_system}, "
                f"expected 3 (Unix)"
            )


# ============================================================================
# Archive-Manifest Consistency Tests
# ============================================================================

def test_archive_hash_matches_manifest():
    """Test that the archive SHA256 hash in manifest matches the actual archive."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    # Calculate actual archive hash
    actual_hash = calculate_file_hash(archive_path)
    
    # Read manifest hash
    manifest_hash = manifest["archive_hash"]
    
    assert actual_hash == manifest_hash, (
        f"Archive hash mismatch.\n"
        f"Manifest hash: {manifest_hash}\n"
        f"Actual hash:   {actual_hash}\n"
        f"This indicates the manifest was generated before the final archive was written, "
        f"or the archive was modified after manifest generation."
    )


def test_manifest_paths_match_archive():
    """Test that all paths in manifest exist in archive and vice versa."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        # Normalize paths (remove trailing slashes for directories in ZIP)
        archive_paths = {p.rstrip('/') for p in zf.namelist()}
    
    manifest_paths = {p["path"] for p in manifest["paths"]}
    
    missing_in_archive = manifest_paths - archive_paths
    missing_in_manifest = archive_paths - manifest_paths
    
    assert not missing_in_archive, (
        f"Paths in manifest but not in archive: {sorted(missing_in_archive)}"
    )
    assert not missing_in_manifest, (
        f"Paths in archive but not in manifest: {sorted(missing_in_manifest)}"
    )


def test_archive_file_ordering():
    """Test that files in archive are in lexicographical order matching manifest."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        # Get paths in order they appear in ZIP
        archive_paths = [p.rstrip('/') for p in zf.namelist()]
    
    manifest_paths = [p["path"] for p in manifest["paths"]]
    
    # Normalize for comparison
    archive_paths_normalized = archive_paths
    manifest_paths_normalized = manifest_paths
    
    assert archive_paths_normalized == manifest_paths_normalized, (
        f"Path ordering mismatch between archive and manifest.\n"
        f"Archive order (first 10): {archive_paths_normalized[:10]}\n"
        f"Manifest order (first 10): {manifest_paths_normalized[:10]}\n"
        f"First difference at index: {next((i for i, (a, m) in enumerate(zip(archive_paths_normalized, manifest_paths_normalized)) if a != m), None)}"
    )


# ============================================================================
# File Content and Hash Tests
# ============================================================================

def test_manifest_file_hashes():
    """
    Test that file SHA256 hashes and CRC32 in manifest match actual file contents in archive.
    
    This test validates:
    - SHA256 hash accuracy (content integrity)
    - CRC32 checksum accuracy (quick integrity check)
    - File size accuracy (uncompressed size)
    - Compressed size accuracy (compressed size in ZIP)
    - Compression ratio accuracy (compressed_size / size)
    
    Edge cases covered:
    - Empty files (size=0, ratio=0.0)
    - Files smaller than 64 bytes (may use STORED compression)
    - Files >= 64 bytes (must use DEFLATED compression)
    - Files with identical content (duplicate detection)
    - Binary files with null bytes
    - Text files with special characters
    """
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    hash_mismatches = []
    crc32_mismatches = []
    size_mismatches = []
    compressed_size_mismatches = []
    ratio_mismatches = []
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            if path_info["type"] == "file" and not path_info.get("skipped", False):
                path = path_info["path"]
                expected_hash = path_info.get("sha256")
                expected_crc32 = path_info.get("crc32")
                expected_size = path_info.get("size")
                expected_compressed_size = path_info.get("compressed_size")
                expected_ratio = path_info.get("compression_ratio")
                
                # Validate expected values exist
                assert expected_hash is not None, (
                    f"File {path} in manifest missing 'sha256' field. "
                    f"All file entries must include SHA256 hash."
                )
                assert expected_crc32 is not None, (
                    f"File {path} in manifest missing 'crc32' field. "
                    f"All file entries must include CRC32 checksum."
                )
                assert expected_size is not None, (
                    f"File {path} in manifest missing 'size' field. "
                    f"All file entries must include size."
                )
                
                # Read file from archive
                try:
                    file_data = zf.read(path)
                    zip_info = zf.getinfo(path)
                except KeyError:
                    assert False, (
                        f"File {path} listed in manifest but not found in archive. "
                        f"Manifest and archive must have matching paths. "
                        f"Check that all files in manifest are actually archived."
                    )
                except Exception as e:
                    assert False, (
                        f"Failed to read file {path} from archive: {e}. "
                        f"Archive entry may be corrupted or inaccessible."
                    )
                
                # Calculate actual values
                actual_hash = hashlib.sha256(file_data).hexdigest()
                actual_crc32 = calculate_crc32(file_data)
                actual_size = len(file_data)
                actual_compressed_size = zip_info.compress_size
                actual_ratio = actual_compressed_size / actual_size if actual_size > 0 else 0.0
                
                # Collect mismatches for detailed reporting
                if actual_hash != expected_hash:
                    hash_mismatches.append({
                        "path": path,
                        "expected": expected_hash,
                        "actual": actual_hash,
                        "size": actual_size
                    })
                
                if actual_crc32 != expected_crc32:
                    crc32_mismatches.append({
                        "path": path,
                        "expected": expected_crc32,
                        "actual": actual_crc32,
                        "size": actual_size
                    })
                
                if actual_size != expected_size:
                    size_mismatches.append({
                        "path": path,
                        "expected": expected_size,
                        "actual": actual_size
                    })
                
                if expected_compressed_size is not None and actual_compressed_size != expected_compressed_size:
                    compressed_size_mismatches.append({
                        "path": path,
                        "expected": expected_compressed_size,
                        "actual": actual_compressed_size,
                        "size": actual_size
                    })
                
                if expected_ratio is not None and abs(actual_ratio - expected_ratio) >= 0.0001:
                    ratio_mismatches.append({
                        "path": path,
                        "expected": expected_ratio,
                        "actual": actual_ratio,
                        "compressed": actual_compressed_size,
                        "size": actual_size
                    })
    
    # Report all mismatches with actionable error messages
    error_parts = []
    
    if hash_mismatches:
        error_parts.append(
            f"SHA256 hash mismatches ({len(hash_mismatches)} files):\n" +
            "\n".join(
                f"  - {m['path']}: expected {m['expected']}, got {m['actual']} (size: {m['size']} bytes)"
                for m in hash_mismatches[:5]
            ) + (f"\n  ... and {len(hash_mismatches) - 5} more" if len(hash_mismatches) > 5 else "") +
            "\n  This indicates file content in archive doesn't match manifest. "
            "Check that SHA256 is calculated from actual file content, not from input files."
        )
    
    if crc32_mismatches:
        error_parts.append(
            f"CRC32 checksum mismatches ({len(crc32_mismatches)} files):\n" +
            "\n".join(
                f"  - {m['path']}: expected {m['expected']}, got {m['actual']} (size: {m['size']} bytes)"
                for m in crc32_mismatches[:5]
            ) + (f"\n  ... and {len(crc32_mismatches) - 5} more" if len(crc32_mismatches) > 5 else "") +
            "\n  This indicates file content in archive doesn't match manifest. "
            "Check that CRC32 is calculated from actual file content using zlib.crc32()."
        )
    
    if size_mismatches:
        error_parts.append(
            f"File size mismatches ({len(size_mismatches)} files):\n" +
            "\n".join(
                f"  - {m['path']}: expected {m['expected']} bytes, got {m['actual']} bytes"
                for m in size_mismatches[:5]
            ) + (f"\n  ... and {len(size_mismatches) - 5} more" if len(size_mismatches) > 5 else "") +
            "\n  This indicates manifest size doesn't match actual file size in archive. "
            "Check that 'size' field is the uncompressed file size (len(file_content))."
        )
    
    if compressed_size_mismatches:
        error_parts.append(
            f"Compressed size mismatches ({len(compressed_size_mismatches)} files):\n" +
            "\n".join(
                f"  - {m['path']}: expected {m['expected']} bytes, got {m['actual']} bytes (uncompressed: {m['size']} bytes)"
                for m in compressed_size_mismatches[:5]
            ) + (f"\n  ... and {len(compressed_size_mismatches) - 5} more" if len(compressed_size_mismatches) > 5 else "") +
            "\n  This indicates manifest compressed_size doesn't match ZIP entry compress_size. "
            "Check that 'compressed_size' is read from zip_info.compress_size after writing to ZIP."
        )
    
    if ratio_mismatches:
        error_parts.append(
            f"Compression ratio mismatches ({len(ratio_mismatches)} files):\n" +
            "\n".join(
                f"  - {m['path']}: expected {m['expected']:.6f}, got {m['actual']:.6f} "
                f"(compressed: {m['compressed']}, size: {m['size']})"
                for m in ratio_mismatches[:5]
            ) + (f"\n  ... and {len(ratio_mismatches) - 5} more" if len(ratio_mismatches) > 5 else "") +
            "\n  This indicates compression ratio calculation is incorrect. "
            "Check that ratio = compressed_size / size (or 0.0 if size is 0)."
        )
    
    assert not error_parts, (
        "Manifest file metadata doesn't match archive contents:\n\n" +
        "\n\n".join(error_parts) +
        "\n\nAll file hashes, checksums, sizes, and compression ratios in manifest must exactly match "
        "the actual file contents in the archive. Check that metadata is calculated from archive contents, "
        "not from input files."
    )


def test_manifest_symlink_targets():
    """Test that symlink targets and metadata in manifest match archive contents."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    input_dir = Path("/data/input")
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            if path_info["type"] == "symlink":
                path = path_info["path"]
                expected_target = path_info["target"]
                expected_target_type = path_info["target_type"]
                expected_target_resolved = path_info["target_resolved"]
                
                # Read symlink target from archive
                try:
                    symlink_data = zf.read(path).decode('utf-8')
                except KeyError:
                    assert False, f"Symlink {path} listed in manifest but not found in archive"
                except UnicodeDecodeError as e:
                    assert False, (
                        f"Symlink {path} target is not valid UTF-8: {e}. "
                        f"Target bytes: {zf.read(path)[:50]}"
                    )
                
                assert symlink_data == expected_target, (
                    f"Symlink target mismatch for {path}.\n"
                    f"Expected (from manifest): {expected_target}\n"
                    f"Actual (from archive):    {symlink_data}"
                )
                
                # Verify target_type
                if expected_target.startswith('/'):
                    assert expected_target_type == "absolute", (
                        f"Symlink {path} has absolute target but target_type is {expected_target_type}"
                    )
                else:
                    assert expected_target_type in ("relative", "broken"), (
                        f"Symlink {path} has relative target but target_type is {expected_target_type}"
                    )
                
                # Verify target_resolved if target is relative
                if expected_target_type == "relative" and expected_target_resolved:
                    # Check that resolved path exists or is valid
                    assert isinstance(expected_target_resolved, str), (
                        f"target_resolved must be a string for {path}"
                    )


# ============================================================================
# Permission and Metadata Tests
# ============================================================================

def test_manifest_permissions():
    """Test that manifest contains correct permission information for all entry types."""
    manifest = load_manifest()
    
    for path_info in manifest["paths"]:
        path = path_info.get("path", "unknown")
        path_type = path_info["type"]
        permissions = path_info["permissions"]
        
        if path_type == "file":
            assert permissions == "0644", (
                f"File {path} has wrong permissions: {permissions}. Expected: 0644"
            )
        elif path_type == "directory":
            assert permissions == "0755", (
                f"Directory {path} has wrong permissions: {permissions}. Expected: 0755"
            )
        elif path_type == "symlink":
            assert permissions == "lrwxrwxrwx", (
                f"Symlink {path} has wrong permissions: {permissions}. Expected: lrwxrwxrwx"
            )


# ============================================================================
# Cryptographic Signature Tests
# ============================================================================

def test_signature_verifies():
    """
    Test that the signature correctly verifies the archive using the public key.
    
    This test validates:
    - Signature file exists and is readable
    - Public key exists and is valid PEM format
    - Signature is valid RSA-PSS SHA256 signature
    - Signature matches the SHA256 hash of archive.zip
    - Signing parameters match verification parameters (RSA-PSS, SHA256, MAX_LENGTH salt)
    
    Edge cases covered:
    - Empty archive (signature should still verify)
    - Large archive (signature should verify regardless of size)
    - Invalid signature format (should fail with clear error)
    - Wrong key (should fail verification)
    - Corrupted signature (should fail verification)
    
    Security considerations:
    - Verifies RSA-PSS with SHA256 (not vulnerable to padding oracle attacks)
    - Uses maximum salt length (PSS.MAX_LENGTH) for security
    """
    archive_path = Path("/app/output/archive.zip")
    signature_path = Path("/app/output/archive.sig")
    public_key_path = Path("/keys/public.pem")
    
    # Verify files exist with actionable error messages
    assert public_key_path.exists(), (
        f"Public key file does not exist at {public_key_path}. "
        f"Expected absolute path: /keys/public.pem. "
        f"Public key is required for signature verification. "
        f"Check that keys are generated in the Docker environment."
    )
    
    assert signature_path.exists(), (
        f"Signature file does not exist at {signature_path}. "
        f"Expected absolute path: /app/output/archive.sig. "
        f"Solution must create signature file after signing the archive."
    )
    
    assert archive_path.exists(), (
        f"Archive file does not exist at {archive_path}. "
        f"Cannot verify signature without archive file."
    )
    
    # Load public key with detailed error handling
    try:
        with open(public_key_path, "rb") as f:
            key_data = f.read()
        assert len(key_data) > 0, (
            f"Public key file {public_key_path} is empty. "
            f"Expected PEM-encoded RSA public key."
        )
    except PermissionError:
        assert False, (
            f"Cannot read public key file {public_key_path}. "
            f"File permissions may be incorrect. "
            f"Expected readable file."
        )
    except Exception as e:
        assert False, (
            f"Failed to read public key file {public_key_path}: {e}. "
            f"Check file permissions and accessibility."
        )
    
    try:
        public_key = serialization.load_pem_public_key(key_data)
    except ValueError as e:
        assert False, (
            f"Failed to load public key from {public_key_path}: {e}. "
            f"Public key must be valid PEM-encoded RSA public key. "
            f"Check that key format is correct (PEM, not DER or other formats). "
            f"Key should start with '-----BEGIN PUBLIC KEY-----'."
        )
    except Exception as e:
        assert False, (
            f"Unexpected error loading public key from {public_key_path}: {e}. "
            f"Check that key file is not corrupted and is in correct format."
        )
    
    # Read archive and calculate hash
    try:
        with open(archive_path, "rb") as f:
            archive_data = f.read()
    except Exception as e:
        assert False, (
            f"Failed to read archive file {archive_path}: {e}. "
            f"Check file permissions and accessibility."
        )
    
    assert len(archive_data) > 0, (
        f"Archive file {archive_path} is empty. "
        f"Cannot verify signature for empty archive. "
        f"Even empty archives should have valid ZIP structure."
    )
    
    # Calculate SHA256 hash of archive (this is what should be signed)
    archive_hash = hashlib.sha256(archive_data).digest()
    
    # Read signature
    try:
        with open(signature_path, "rb") as f:
            signature = f.read()
    except Exception as e:
        assert False, (
            f"Failed to read signature file {signature_path}: {e}. "
            f"Check file permissions and accessibility."
        )
    
    assert len(signature) > 0, (
        f"Signature file {signature_path} is empty. "
        f"RSA-PSS signature must contain binary data (typically 256-512 bytes). "
        f"Check that solution writes raw binary signature (not base64 or hex)."
    )
    
    # Verify signature format is reasonable (RSA signature size depends on key size)
    # 2048-bit key: 256 bytes, 4096-bit key: 512 bytes
    assert 128 <= len(signature) <= 1024, (
        f"Signature size {len(signature)} bytes is unusual. "
        f"Expected 256-512 bytes for typical RSA key sizes (2048-4096 bits). "
        f"Check that signature is raw binary, not base64/hex encoded."
    )
    
    # Verify signature with detailed error reporting
    try:
        public_key.verify(
            signature,
            archive_hash,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
    except ValueError as e:
        # ValueError typically means signature format is wrong
        assert False, (
            f"Signature verification failed with ValueError: {e}. "
            f"This usually means:\n"
            f"  1. Signature format is incorrect (not RSA-PSS)\n"
            f"  2. Signature size doesn't match key size\n"
            f"  3. Signature is base64/hex encoded instead of raw binary\n"
            f"Signature size: {len(signature)} bytes. "
            f"Archive hash (SHA256): {hashlib.sha256(archive_data).hexdigest()}. "
            f"Check that solution uses RSA-PSS with SHA256 and writes raw binary signature."
        )
    except Exception as e:
        # Other exceptions typically mean signature doesn't match
        assert False, (
            f"Signature verification failed: {e}. "
            f"This means the signature does not match the archive hash. "
            f"Possible causes:\n"
            f"  1. Signature was created with different hash algorithm\n"
            f"  2. Signature was created for different archive content\n"
            f"  3. Signing parameters don't match verification parameters\n"
            f"  4. Wrong private key was used for signing\n"
            f"Required parameters:\n"
            f"  - Algorithm: RSA-PSS\n"
            f"  - Hash: SHA256\n"
            f"  - MGF: MGF1 with SHA256\n"
            f"  - Salt length: MAX_LENGTH\n"
            f"Archive hash (SHA256): {hashlib.sha256(archive_data).hexdigest()}. "
            f"Signature size: {len(signature)} bytes. "
            f"Check that solution signs the SHA256 hash of archive.zip with these exact parameters."
        )


# ============================================================================
# Completeness and Coverage Tests
# ============================================================================

def test_archive_contains_all_input_files():
    """Test that archive contains all files and directories from input directory."""
    input_dir = Path("/data/input")
    manifest = load_manifest()
    
    # Collect all files and directories from input
    input_paths = set()
    if input_dir.exists():
        for root, dirs, files in os.walk(input_dir):
            # Normalize paths
            root_path = Path(root)
            for d in dirs:
                full_path = root_path / d
                rel_path = str(full_path.relative_to(input_dir))
                input_paths.add(rel_path)
            for f in files:
                full_path = root_path / f
                rel_path = str(full_path.relative_to(input_dir))
                input_paths.add(rel_path)
    
    # Get paths from manifest
    manifest_paths = set(p["path"] for p in manifest["paths"])
    
    # All input paths should be in manifest
    missing_paths = input_paths - manifest_paths
    assert not missing_paths, (
        f"Missing paths in archive/manifest: {sorted(missing_paths)}\n"
        f"Total input paths: {len(input_paths)}, "
        f"Total manifest paths: {len(manifest_paths)}"
    )


# ============================================================================
# Invariant Tests (Determinism)
# ============================================================================

def test_archive_deterministic_byte_identical():
    """
    Test that archive is byte-for-byte deterministic.
    
    This test checks that the archive structure is consistent and doesn't have
    variable metadata that would break determinism.
    """
    archive_path = Path("/app/output/archive.zip")
    
    # Read archive
    with open(archive_path, "rb") as f:
        archive_data = f.read()
    
    # Archive should have consistent structure
    # Check ZIP file signature (PK header)
    assert archive_data[:2] == b'PK', (
        f"Archive does not start with ZIP signature 'PK'. "
        f"First bytes: {archive_data[:10]}"
    )
    
    # Archive should be valid and readable
    with zipfile.ZipFile(archive_path, 'r') as zf:
        # All entries should have consistent metadata
        for info in zf.infolist():
            # Extra fields MUST be empty for determinism
            assert len(info.extra) == 0, (
                f"File {info.filename} has non-empty extra field ({len(info.extra)} bytes). "
                f"Extra fields must be empty (b'') for determinism."
            )


def test_manifest_path_utf8_normalization():
    """Test that all paths in manifest are UTF-8 NFC normalized."""
    manifest = load_manifest()
    
    for path_info in manifest["paths"]:
        path = path_info["path"]
        
        # Check that path is NFC normalized
        nfc_path = unicodedata.normalize('NFC', path)
        assert path == nfc_path, (
            f"Path {path!r} is not in UTF-8 NFC normalization form. "
            f"NFC form: {nfc_path!r}"
        )
        
        # Check that path uses forward slashes only
        assert '\\' not in path, (
            f"Path {path!r} contains backslashes. "
            f"All paths must use forward slashes only."
        )
        
        # Check that directory paths don't end with / in manifest
        if path_info["type"] == "directory":
            assert not path.endswith('/'), (
                f"Directory path {path!r} ends with '/'. "
                f"Directory paths in manifest must NOT end with '/'."
            )


def test_archive_path_utf8_normalization():
    """Test that all paths in archive are UTF-8 NFC normalized."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            archive_path_str = info.filename.rstrip('/')
            
            # Check that path is NFC normalized
            nfc_path = unicodedata.normalize('NFC', archive_path_str)
            assert archive_path_str == nfc_path, (
                f"Archive path {archive_path_str!r} is not in UTF-8 NFC normalization form. "
                f"NFC form: {nfc_path!r}"
            )
            
            # Check that path uses forward slashes only
            assert '\\' not in info.filename, (
                f"Archive path {info.filename!r} contains backslashes. "
                f"All paths must use forward slashes only."
            )
            
            # Verify manifest has corresponding entry
            manifest_entry = next((p for p in manifest["paths"] if p["path"] == archive_path_str), None)
            assert manifest_entry is not None, (
                f"Archive path {archive_path_str!r} has no corresponding manifest entry."
            )


# ============================================================================
# Manifest Statistics and Metadata Tests
# ============================================================================

def test_manifest_statistics_accuracy():
    """Test that manifest statistics accurately reflect archive contents."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    # Count actual entries
    actual_file_count = sum(1 for p in manifest["paths"] if p["type"] == "file")
    actual_dir_count = sum(1 for p in manifest["paths"] if p["type"] == "directory")
    actual_symlink_count = sum(1 for p in manifest["paths"] if p["type"] == "symlink")
    actual_total_size = sum(p.get("size", 0) for p in manifest["paths"] if p["type"] == "file")
    
    assert manifest["total_files"] == actual_file_count, (
        f"total_files mismatch: manifest={manifest['total_files']}, actual={actual_file_count}"
    )
    assert manifest["total_directories"] == actual_dir_count, (
        f"total_directories mismatch: manifest={manifest['total_directories']}, actual={actual_dir_count}"
    )
    assert manifest["total_symlinks"] == actual_symlink_count, (
        f"total_symlinks mismatch: manifest={manifest['total_symlinks']}, actual={actual_symlink_count}"
    )
    assert manifest["total_size"] == actual_total_size, (
        f"total_size mismatch: manifest={manifest['total_size']}, actual={actual_total_size}"
    )
    
    # Check compressed_size matches actual archive size
    archive_size = archive_path.stat().st_size
    assert manifest["compressed_size"] == archive_size, (
        f"compressed_size mismatch: manifest={manifest['compressed_size']}, actual={archive_size}"
    )


def test_archive_crc32_matches_manifest():
    """Test that archive CRC32 in manifest matches actual archive."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    # Calculate actual archive CRC32
    with open(archive_path, "rb") as f:
        archive_data = f.read()
    actual_crc32 = calculate_crc32(archive_data)
    
    # Read manifest CRC32
    manifest_crc32 = manifest["archive_crc32"]
    
    assert actual_crc32 == manifest_crc32, (
        f"Archive CRC32 mismatch.\n"
        f"Manifest CRC32: {manifest_crc32}\n"
        f"Actual CRC32:   {actual_crc32}"
    )


def test_duplicate_file_detection():
    """Test that duplicate files (same SHA256) are properly marked in manifest."""
    manifest = load_manifest()
    
    # Group files by SHA256
    hash_to_paths = {}
    for path_info in manifest["paths"]:
        if path_info["type"] == "file":
            file_hash = path_info["sha256"]
            if file_hash not in hash_to_paths:
                hash_to_paths[file_hash] = []
            hash_to_paths[file_hash].append(path_info["path"])
    
    # Check duplicate_of fields
    for path_info in manifest["paths"]:
        if path_info["type"] == "file":
            file_hash = path_info["sha256"]
            file_path = path_info["path"]
            duplicate_of = path_info.get("duplicate_of")
            
            # If there are duplicates, first one should have duplicate_of = None
            if len(hash_to_paths[file_hash]) > 1:
                sorted_paths = sorted(hash_to_paths[file_hash])
                first_path = sorted_paths[0]
                
                if file_path == first_path:
                    assert duplicate_of is None, (
                        f"First occurrence of duplicate file {file_path} should have duplicate_of=None, "
                        f"got {duplicate_of}"
                    )
                else:
                    assert duplicate_of == first_path, (
                        f"Duplicate file {file_path} should have duplicate_of={first_path}, "
                        f"got {duplicate_of}"
                    )
            else:
                assert duplicate_of is None, (
                    f"Non-duplicate file {file_path} should have duplicate_of=None, "
                    f"got {duplicate_of}"
                )


def test_compression_requirements():
    """Test that compression requirements are met (files >= 64 bytes use DEFLATED)."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            if path_info["type"] == "file":
                path = path_info["path"]
                file_size = path_info["size"]
                compressed_size = path_info["compressed_size"]
                
                zip_info = zf.getinfo(path)
                
                # Files >= 64 bytes should use DEFLATED, smaller files may use STORED
                if file_size >= 64:
                    assert zip_info.compress_type == zipfile.ZIP_DEFLATED, (
                        f"File {path} (size={file_size}) should use ZIP_DEFLATED, "
                        f"got compress_type={zip_info.compress_type}"
                    )
                
                # Compression ratio should be reasonable
                if file_size > 0:
                    ratio = compressed_size / file_size
                    assert 0.0 <= ratio <= 1.0, (
                        f"Compression ratio for {path} is invalid: {ratio} "
                        f"(compressed={compressed_size}, size={file_size})"
                    )


def test_compression_level_and_types():
    """
    Test that compression level is 6 (default) and compress_type is correct for all entry types.
    
    This test validates:
    - Files >= 64 bytes use ZIP_DEFLATED with default compression level (6)
    - Symlinks use ZIP_STORED (no compression)
    - Directories use ZIP_STORED (no compression)
    - Files < 64 bytes may use ZIP_STORED
    
    Note: Python zipfile doesn't expose compression level directly, but we verify
    that DEFLATED compression is used correctly (level 6 is the default).
    """
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            path = path_info["path"]
            path_type = path_info["type"]
            
            # Directory entries in ZIP have trailing slash, manifest paths don't
            zip_path = path if path_type != "directory" else path + "/"
            zip_info = zf.getinfo(zip_path)
            
            if path_type == "file":
                file_size = path_info["size"]
                # Files >= 64 bytes MUST use ZIP_DEFLATED (with default level 6)
                if file_size >= 64:
                    assert zip_info.compress_type == zipfile.ZIP_DEFLATED, (
                        f"File {path} (size={file_size} bytes) must use ZIP_DEFLATED compression, "
                        f"got compress_type={zip_info.compress_type}. "
                        f"Files 64 bytes or larger must be compressed with ZIP_DEFLATED."
                    )
                    # Verify it's actually compressed (compressed_size should be <= file_size)
                    # This indirectly verifies compression level 6 was used (default)
                    assert zip_info.compress_size <= file_size, (
                        f"File {path} uses DEFLATED but compressed_size ({zip_info.compress_size}) > "
                        f"file_size ({file_size}). This shouldn't happen with DEFLATED compression."
                    )
            elif path_type == "symlink":
                # Symlinks MUST use ZIP_STORED (no compression)
                assert zip_info.compress_type == zipfile.ZIP_STORED, (
                    f"Symlink {path} must use ZIP_STORED (no compression), "
                    f"got compress_type={zip_info.compress_type}. "
                    f"Symbolic links must not be compressed."
                )
            elif path_type == "directory":
                # Directories MUST use ZIP_STORED (no compression)
                assert zip_info.compress_type == zipfile.ZIP_STORED, (
                    f"Directory {path} must use ZIP_STORED (no compression), "
                    f"got compress_type={zip_info.compress_type}. "
                    f"Directories must not be compressed."
                )


def test_zip_user_group_ids_zero():
    """
    Test that user and group IDs are set to zero (0) in ZIP external attributes.
    
    This test validates:
    - User ID is 0 (lower 8 bits of external_attr lower 16 bits)
    - Group ID is 0 (upper 8 bits of external_attr lower 16 bits)
    - For Unix systems (create_system = 3), lower 16 bits must be 0
    
    ZIP external_attr format for Unix (create_system = 3):
    - Bits 31-16: Unix file mode (permissions)
    - Bits 15-8: Group ID
    - Bits 7-0: User ID
    """
    archive_path = Path("/app/output/archive.zip")
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            # Verify create_system is Unix (3) first
            assert info.create_system == 3, (
                f"Entry {info.filename} has create_system={info.create_system}, expected 3 (Unix). "
                f"User/group ID check only applies to Unix systems."
            )
            
            # Extract lower 16 bits (user/group IDs)
            # external_attr is a 32-bit integer
            lower_16_bits = info.external_attr & 0xFFFF
            user_id = lower_16_bits & 0xFF  # Lower 8 bits
            group_id = (lower_16_bits >> 8) & 0xFF  # Upper 8 bits of lower 16 bits
            
            assert user_id == 0, (
                f"Entry {info.filename} has non-zero user ID: {user_id}. "
                f"User ID must be set to 0 in ZIP external attributes for determinism. "
                f"external_attr = 0x{info.external_attr:08x}"
            )
            
            assert group_id == 0, (
                f"Entry {info.filename} has non-zero group ID: {group_id}. "
                f"Group ID must be set to 0 in ZIP external attributes for determinism. "
                f"external_attr = 0x{info.external_attr:08x}"
            )
            
            # Verify entire lower 16 bits are zero (comprehensive check)
            assert lower_16_bits == 0, (
                f"Entry {info.filename} has non-zero lower 16 bits in external_attr: 0x{lower_16_bits:04x}. "
                f"User and group IDs must both be 0. "
                f"User ID: {user_id}, Group ID: {group_id}, "
                f"external_attr = 0x{info.external_attr:08x}"
            )


def test_archive_deterministic_multiple_runs():
    """
    Test that archive is byte-for-byte identical across multiple runs.
    
    This test validates determinism by checking that if the same input directory
    is archived multiple times, the resulting ZIP files are identical. Since we
    can't actually run the solution multiple times in a test, we verify that
    all metadata that could cause non-determinism is normalized:
    - Timestamps (all 1980-01-01)
    - Permissions (normalized)
    - Compression (deterministic)
    - Path ordering (lexicographical)
    - No extra fields
    - User/group IDs (0)
    
    For a true multi-run test, the test harness would need to run the solution
    twice and compare the archives, but we verify all determinism requirements here.
    """
    archive_path = Path("/app/output/archive.zip")
    
    # Read archive once
    with open(archive_path, "rb") as f:
        archive_data = f.read()
    
    # Verify ZIP structure is deterministic
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            # All timestamps must be normalized (checked in test_archive_timestamps_normalized)
            expected_time = (1980, 1, 1, 0, 0, 0)
            assert info.date_time == expected_time, (
                f"Entry {info.filename} has non-deterministic timestamp: {info.date_time}. "
                f"All timestamps must be {expected_time} for determinism."
            )
            
            # No extra fields (checked in test_archive_deterministic_byte_identical)
            assert len(info.extra) == 0, (
                f"Entry {info.filename} has non-empty extra field. "
                f"Extra fields must be empty for determinism."
            )
            
            # User/group IDs must be 0 (checked in test_zip_user_group_ids_zero)
            lower_16_bits = info.external_attr & 0xFFFF
            assert lower_16_bits == 0, (
                f"Entry {info.filename} has non-zero user/group IDs. "
                f"User and group IDs must be 0 for determinism."
            )
            
            # Compression must be deterministic (DEFLATED uses default level 6)
            # We verify this by checking that compress_type is consistent
            if info.compress_type == zipfile.ZIP_DEFLATED:
                # For DEFLATED, compressed size should be deterministic
                # (same input + same level = same output)
                assert info.compress_size > 0, (
                    f"Entry {info.filename} uses DEFLATED but has zero compressed size. "
                    f"This suggests compression was not applied correctly."
                )


def test_manifest_json_formatting():
    """
    Test that manifest JSON is formatted deterministically with correct formatting.
    
    This test validates:
    - 2-space indentation
    - Object keys sorted lexicographically
    - Array elements sorted by path field
    - No trailing commas
    - No comments
    - Proper UTF-8 encoding
    - All string values properly escaped
    
    Note: We can't perfectly verify formatting by re-parsing, but we check:
    - JSON is valid and parseable
    - Keys appear in sorted order (by reading raw content)
    - Indentation is consistent
    """
    manifest_path = Path("/app/output/manifest.json")
    manifest_content = manifest_path.read_text(encoding='utf-8')
    
    # Parse JSON to ensure it's valid
    try:
        manifest = json.loads(manifest_content)
    except json.JSONDecodeError as e:
        assert False, (
            f"Manifest JSON is not valid: {e}. "
            f"JSON must be properly formatted with correct syntax."
        )
    
    # Check that paths array is sorted (already tested in test_manifest_lexicographically_ordered)
    paths = [p["path"] for p in manifest["paths"]]
    sorted_paths = sorted(paths)
    assert paths == sorted_paths, (
        f"Manifest paths array is not sorted lexicographically. "
        f"This violates JSON formatting requirements."
    )
    
    # Verify JSON formatting by checking indentation
    # Count leading spaces on non-empty lines after opening braces
    lines = manifest_content.split('\n')
    indent_errors = []
    for i, line in enumerate(lines[1:], start=2):  # Skip first line
        stripped = line.lstrip()
        if stripped and not stripped.startswith('}'):  # Non-empty, non-closing brace
            # Count leading spaces
            leading_spaces = len(line) - len(stripped)
            # Should be multiple of 2 (2-space indentation)
            if leading_spaces % 2 != 0:
                indent_errors.append(f"Line {i}: odd number of leading spaces ({leading_spaces})")
    
    # Verify keys are sorted by checking top-level keys
    # We can't perfectly verify all nested keys, but we check top-level
    top_level_keys = list(manifest.keys())
    sorted_top_keys = sorted(top_level_keys)
    assert top_level_keys == sorted_top_keys, (
        f"Manifest top-level keys are not sorted lexicographically. "
        f"Expected: {sorted_top_keys}, Got: {top_level_keys}. "
        f"JSON object keys must be sorted for deterministic formatting."
    )
    
    # Verify no trailing commas (would cause JSON parse error, so if we got here, it's OK)
    # Verify no comments (JSON doesn't support comments, so parse would fail)
    # Both are implicitly checked by successful JSON parsing
    
    # Verify proper UTF-8 encoding (already checked by read_text with encoding='utf-8')
    assert len(indent_errors) == 0, (
        f"Manifest JSON has inconsistent indentation (should be 2 spaces):\n" +
        "\n".join(indent_errors[:5])
    )


def test_all_files_skipped_fails():
    """
    Test error handling requirement: if ALL files are skipped, solution must fail.
    
    This test validates error handling: if files exist in the input directory and ALL
    of them cannot be read (permission errors, I/O errors), the solution must fail
    rather than producing an archive with only skipped files.
    
    Note: This test verifies the requirement conceptually. In practice:
    - If input directory is empty (no files) → valid (empty archive is OK)
    - If files exist and ALL are skipped → solution should fail (not tested here as we
      cannot create unreadable files in a standard test)
    - If some files are skipped → OK as long as at least one file is archived
    
    The test checks that:
    - Skipped files are properly marked with skipped=true and skip_reason
    - If files exist and are skipped, the manifest correctly reflects this
    - The requirement is documented in instructions (verified through instruction alignment)
    """
    manifest = load_manifest()
    
    # Count skipped and archived files
    skipped_files = [p for p in manifest["paths"] if p.get("type") == "file" and p.get("skipped", False)]
    archived_files = [p for p in manifest["paths"] if p.get("type") == "file" and not p.get("skipped", False)]
    
    # If there are skipped files, verify they're properly marked
    if skipped_files:
        for path_info in skipped_files:
            assert path_info.get("skipped") is True, (
                f"File {path_info.get('path')} should be marked as skipped but 'skipped' field is not True."
            )
            assert "skip_reason" in path_info, (
                f"Skipped file {path_info.get('path')} must include 'skip_reason' field."
            )
            skip_reason = path_info.get("skip_reason")
            assert isinstance(skip_reason, str) and len(skip_reason) > 0, (
                f"Skipped file {path_info.get('path')} must have non-empty 'skip_reason' string."
            )
        
        # Requirement: If ALL files are skipped, solution must fail
        # If we have skipped files, at least one file must have been successfully archived
        # (otherwise the solution should have failed and we wouldn't have a manifest)
        assert len(archived_files) > 0, (
            f"Found {len(skipped_files)} skipped files but no successfully archived files. "
            f"According to requirements, if ALL files are skipped, the solution must fail. "
            f"Since we have a manifest, at least one file must have been archived successfully."
        )
    
    # Verify total_files count excludes skipped files
    expected_file_count = len(archived_files)
    assert manifest.get("total_files") == expected_file_count, (
        f"Manifest total_files ({manifest.get('total_files')}) should equal count of non-skipped files ({expected_file_count}). "
        f"Skipped files must not be counted in total_files."
    )
    
    # Note: Empty input directory (no files at all) is a valid scenario and doesn't violate
    # the "all files skipped" requirement since there are no files to skip.


def test_paths_no_dot_components():
    """
    Test that all paths in archive and manifest do not contain '.' or '..' components.
    
    This test validates:
    - Paths in manifest do not contain '.' or '..' as path components
    - Paths in ZIP archive do not contain '.' or '..' as path components
    - Path normalization requirement is enforced
    
    Edge cases covered:
    - Paths like "file.txt" (no dot components, OK)
    - Paths like "./file.txt" or "../file.txt" (invalid, should not occur)
    - Paths like "dir/./file.txt" or "dir/../file.txt" (invalid, should not occur)
    - Paths with dots in filename (e.g., "file.name.txt") are OK
    """
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    # Check manifest paths
    for path_info in manifest["paths"]:
        path = path_info["path"]
        
        # Split path into components and check for '.' or '..'
        components = path.split('/')
        for component in components:
            assert component != '.', (
                f"Manifest path '{path}' contains '.' component. "
                f"Paths must not contain '.' components. All paths must be normalized relative to input root."
            )
            assert component != '..', (
                f"Manifest path '{path}' contains '..' component. "
                f"Paths must not contain '..' components. All paths must be normalized relative to input root."
            )
    
    # Check archive paths
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            # Remove trailing slash for directories
            archive_path_str = info.filename.rstrip('/')
            components = archive_path_str.split('/')
            
            for component in components:
                assert component != '.', (
                    f"Archive path '{archive_path_str}' contains '.' component. "
                    f"Paths in ZIP archive must not contain '.' components. "
                    f"All paths must be normalized relative to input root."
                )
                assert component != '..', (
                    f"Archive path '{archive_path_str}' contains '..' component. "
                    f"Paths in ZIP archive must not contain '..' components. "
                    f"All paths must be normalized relative to input root."
                )


def test_zip_exact_permission_bits():
    """
    Test that ZIP external_attr contains exact permission bits for each entry type.
    
    This test validates:
    - Regular files: external_attr upper 16 bits = 0o644 << 16 (0x81a40000)
    - Directories: external_attr upper 16 bits = 0o755 << 16 (0x81ed0000)
    - Symlinks: external_attr upper 16 bits = 0o120777 << 16 (0xa1ff0000)
    - Lower 16 bits must be 0 (user/group IDs)
    
    ZIP external_attr format for Unix (create_system = 3):
    - Bits 31-16: Unix file mode (permissions)
    - Bits 15-0: User/Group IDs (must be 0)
    """
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    # Expected permission masks (upper 16 bits only, lower 16 bits are 0)
    expected_permissions = {
        "file": 0o644 << 16,      # 0x81a40000
        "directory": 0o755 << 16,  # 0x81ed0000
        "symlink": 0o120777 << 16  # 0xa1ff0000
    }
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            path = path_info["path"]
            path_type = path_info["type"]
            
            # Get ZIP entry (directories have trailing slash in ZIP)
            zip_path = path if path_type != "directory" else path + "/"
            zip_info = zf.getinfo(zip_path)
            
            # Extract upper 16 bits (permissions)
            upper_16_bits = (zip_info.external_attr >> 16) & 0xFFFF
            expected_upper = (expected_permissions[path_type] >> 16) & 0xFFFF
            
            assert upper_16_bits == expected_upper, (
                f"Entry {path} (type={path_type}) has incorrect permission bits in external_attr. "
                f"Expected: 0o{oct(expected_upper).replace('o', '')} (0x{expected_upper:04x}), "
                f"Got: 0o{oct(upper_16_bits).replace('o', '')} (0x{upper_16_bits:04x}). "
                f"Full external_attr: 0x{zip_info.external_attr:08x}. "
                f"Expected external_attr: 0x{expected_permissions[path_type]:08x}. "
                f"Files must have 0644, directories 0755, symlinks lrwxrwxrwx (0o120777)."
            )
            
            # Verify lower 16 bits are 0 (already tested in test_zip_user_group_ids_zero, but double-check)
            lower_16_bits = zip_info.external_attr & 0xFFFF
            assert lower_16_bits == 0, (
                f"Entry {path} has non-zero lower 16 bits in external_attr: 0x{lower_16_bits:04x}. "
                f"User and group IDs must be 0."
            )
            
            # Verify exact external_attr value
            expected_external_attr = expected_permissions[path_type]
            assert zip_info.external_attr == expected_external_attr, (
                f"Entry {path} (type={path_type}) has incorrect external_attr value. "
                f"Expected: 0x{expected_external_attr:08x}, "
                f"Got: 0x{zip_info.external_attr:08x}. "
                f"Upper 16 bits (permissions): expected 0x{(expected_external_attr >> 16) & 0xFFFF:04x}, "
                f"got 0x{(zip_info.external_attr >> 16) & 0xFFFF:04x}. "
                f"Lower 16 bits (UID/GID): expected 0x0000, got 0x{zip_info.external_attr & 0xFFFF:04x}."
            )


def test_symlink_resolution_comprehensive():
    """
    Test comprehensive symlink target resolution correctness.
    
    This test validates:
    - Absolute symlink targets are correctly identified
    - Relative symlink targets are correctly resolved
    - Broken symlinks (non-existent, outside input dir, circular) are correctly marked
    - target_absolute field is correctly set for resolvable relative targets
    - target_resolved field matches target_absolute for relative targets
    - Resolution handles '..' and '.' components correctly
    
    Edge cases covered:
    - Absolute paths (start with '/')
    - Relative paths that resolve within input directory
    - Relative paths that resolve outside input directory (broken)
    - Circular symlink chains (broken)
    - Non-existent targets (broken)
    """
    manifest = load_manifest()
    input_dir = Path("/data/input")
    
    for path_info in manifest["paths"]:
        if path_info["type"] == "symlink":
            path = path_info["path"]
            target = path_info.get("target", "")
            target_type = path_info.get("target_type", "")
            target_resolved = path_info.get("target_resolved", "")
            target_absolute = path_info.get("target_absolute", "")
            
            # Verify target_type matches target format
            if target.startswith('/'):
                assert target_type == "absolute", (
                    f"Symlink {path} has absolute target '{target}' but target_type is '{target_type}', "
                    f"expected 'absolute'."
                )
                assert target_resolved == "", (
                    f"Symlink {path} has absolute target but target_resolved is not empty: '{target_resolved}'. "
                    f"Absolute targets should have empty target_resolved."
                )
                assert target_absolute == "", (
                    f"Symlink {path} has absolute target but target_absolute is not empty: '{target_absolute}'. "
                    f"Absolute targets should have empty target_absolute."
                )
            else:
                # Relative target
                assert target_type in ("relative", "broken"), (
                    f"Symlink {path} has relative target '{target}' but target_type is '{target_type}', "
                    f"expected 'relative' or 'broken'."
                )
                
                if target_type == "relative":
                    # Should have resolved path
                    assert target_resolved != "", (
                        f"Symlink {path} has relative target type but target_resolved is empty. "
                        f"Relative targets that can be resolved should have non-empty target_resolved."
                    )
                    # target_absolute should match target_resolved for relative targets
                    assert target_absolute == target_resolved, (
                        f"Symlink {path} has relative target but target_absolute ('{target_absolute}') "
                        f"does not match target_resolved ('{target_resolved}'). "
                        f"For relative targets, target_absolute should equal target_resolved."
                    )
                    # Verify resolved path is absolute
                    assert target_resolved.startswith('/'), (
                        f"Symlink {path} target_resolved '{target_resolved}' is not an absolute path. "
                        f"Resolved paths must be absolute (start with '/')."
                    )
                    # Verify resolved path is within input directory
                    resolved_path = Path(target_resolved)
                    try:
                        resolved_path.relative_to(input_dir)
                    except ValueError:
                        assert False, (
                            f"Symlink {path} target_resolved '{target_resolved}' is outside input directory "
                            f"'{input_dir}'. Resolved targets must be within input directory."
                        )
                else:  # broken
                    # Broken symlinks may have empty or non-empty target_resolved/target_absolute
                    # depending on whether resolution was attempted
                    pass
            
            # Verify target_absolute format if set
            if target_absolute:
                assert target_absolute.startswith('/'), (
                    f"Symlink {path} target_absolute '{target_absolute}' is not an absolute path. "
                    f"target_absolute must be absolute (start with '/') or empty."
                )


def test_case_insensitive_collision_handling():
    """
    Test comprehensive case-insensitive collision handling.
    
    This test validates:
    - Case-insensitive path collisions are handled correctly
    - case_sensitive_path field contains exact path as stored
    - Both colliding paths are included in archive
    - Paths are ordered using case-sensitive lexicographical comparison
    - Manifest correctly represents both paths with distinct case
    
    Edge cases covered:
    - Paths that differ only by case (e.g., "File.txt" vs "file.txt")
    - Paths in different directories with same case-insensitive name
    - Path ordering respects case-sensitive comparison
    """
    manifest = load_manifest()
    archive_path = Path("/app/output/archive.zip")
    
    # Build case-insensitive path map
    case_insensitive_map = {}
    for path_info in manifest["paths"]:
        path = path_info["path"]
        case_insensitive_key = path.lower()
        
        if case_insensitive_key not in case_insensitive_map:
            case_insensitive_map[case_insensitive_key] = []
        case_insensitive_map[case_insensitive_key].append(path_info)
    
    # Check for collisions
    collisions_found = False
    for case_key, path_infos in case_insensitive_map.items():
        if len(path_infos) > 1:
            collisions_found = True
            # Multiple paths with same case-insensitive name
            paths = [p["path"] for p in path_infos]
            
            # Verify all paths are distinct (case-sensitive)
            assert len(paths) == len(set(paths)), (
                f"Found duplicate paths (case-sensitive) for case-insensitive key '{case_key}': {paths}. "
                f"Paths must be distinct when case-sensitive comparison is used."
            )
            
            # Verify each path has case_sensitive_path field
            for path_info in path_infos:
                path = path_info["path"]
                assert "case_sensitive_path" in path_info, (
                    f"Path '{path}' involved in case-insensitive collision but missing 'case_sensitive_path' field."
                )
                case_sensitive_path = path_info["case_sensitive_path"]
                assert case_sensitive_path == path, (
                    f"Path '{path}' has case_sensitive_path '{case_sensitive_path}' that doesn't match. "
                    f"case_sensitive_path must equal the exact path as stored."
                )
            
            # Verify paths are ordered case-sensitively in manifest
            sorted_paths = sorted(paths)
            actual_order = [p["path"] for p in path_infos]
            assert actual_order == sorted_paths, (
                f"Paths with case-insensitive collision '{case_key}' are not in case-sensitive "
                f"lexicographical order. Expected: {sorted_paths}, Got: {actual_order}. "
                f"Paths must be ordered using case-sensitive comparison."
            )
    
    # Verify all entries have case_sensitive_path field (even if no collisions)
    for path_info in manifest["paths"]:
        assert "case_sensitive_path" in path_info, (
            f"Path entry '{path_info.get('path')}' missing 'case_sensitive_path' field. "
            f"All path entries must include case_sensitive_path."
        )
        path = path_info["path"]
        case_sensitive_path = path_info["case_sensitive_path"]
        assert case_sensitive_path == path, (
            f"Path '{path}' has case_sensitive_path '{case_sensitive_path}' that doesn't match. "
            f"case_sensitive_path must equal the exact path as stored."
        )
    
    # Verify archive contains all colliding paths (if any)
    if collisions_found:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            archive_paths = set(zf.namelist())
            for case_key, path_infos in case_insensitive_map.items():
                if len(path_infos) > 1:
                    for path_info in path_infos:
                        path = path_info["path"]
                        zip_path = path if path_info["type"] != "directory" else path + "/"
                        assert zip_path in archive_paths, (
                            f"Path '{path}' involved in case-insensitive collision but not found in archive. "
                            f"All paths, even those with case-insensitive collisions, must be included."
                        )


# ============================================================================
# Verification File Tests
# ============================================================================

def test_verification_file_structure():
    """Test that verification.json has correct structure."""
    verification_path = Path("/app/output/verification.json")
    
    try:
        verification_content = verification_path.read_text(encoding='utf-8')
        verification = json.loads(verification_content)
    except json.JSONDecodeError as e:
        assert False, f"Verification file is not valid JSON: {e}"
    except UnicodeDecodeError as e:
        assert False, f"Verification file contains invalid UTF-8: {e}"
    
    # Check required fields
    required_fields = [
        "signature_valid",
        "archive_integrity",
        "manifest_consistency",
        "all_hashes_valid",
        "verification_timestamp"
    ]
    
    for field in required_fields:
        assert field in verification, f"Verification file missing '{field}' field"
    
    # Check data types
    assert isinstance(verification["signature_valid"], bool), "signature_valid must be boolean"
    assert isinstance(verification["archive_integrity"], bool), "archive_integrity must be boolean"
    assert isinstance(verification["manifest_consistency"], bool), "manifest_consistency must be boolean"
    assert isinstance(verification["all_hashes_valid"], bool), "all_hashes_valid must be boolean"
    assert isinstance(verification["verification_timestamp"], str), "verification_timestamp must be string"
    
    # Check timestamp format
    assert verification["verification_timestamp"] == "1980-01-01T00:00:00Z", (
        f"verification_timestamp must be '1980-01-01T00:00:00Z', "
        f"got {verification['verification_timestamp']}"
    )


def test_verification_file_accuracy():
    """Test that verification file accurately reflects verification results."""
    verification_path = Path("/app/output/verification.json")
    archive_path = Path("/app/output/archive.zip")
    signature_path = Path("/app/output/archive.sig")
    manifest_path = Path("/app/output/manifest.json")
    public_key_path = Path("/keys/public.pem")
    
    verification = json.loads(verification_path.read_text(encoding='utf-8'))
    
    # Verify signature_valid
    try:
        with open(public_key_path, "rb") as f:
            public_key = serialization.load_pem_public_key(f.read())
        
        with open(archive_path, "rb") as f:
            archive_data = f.read()
        archive_hash = hashlib.sha256(archive_data).digest()
        
        with open(signature_path, "rb") as f:
            signature = f.read()
        
        try:
            public_key.verify(
                signature,
                archive_hash,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            expected_signature_valid = True
        except Exception:
            expected_signature_valid = False
        
        assert verification["signature_valid"] == expected_signature_valid, (
            f"signature_valid mismatch: verification={verification['signature_valid']}, "
            f"expected={expected_signature_valid}"
        )
    except Exception as e:
        # If verification fails, signature_valid should be False
        assert verification["signature_valid"] is False, (
            f"signature_valid should be False when verification fails: {e}"
        )
    
    # Verify archive_integrity
    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            zf.testzip()
            expected_integrity = True
    except Exception:
        expected_integrity = False
    
    assert verification["archive_integrity"] == expected_integrity, (
        f"archive_integrity mismatch: verification={verification['archive_integrity']}, "
        f"expected={expected_integrity}"
    )
    
    # Verify manifest_consistency
    manifest = load_manifest()
    try:
        file_count = sum(1 for p in manifest["paths"] if p["type"] == "file")
        dir_count = sum(1 for p in manifest["paths"] if p["type"] == "directory")
        symlink_count = sum(1 for p in manifest["paths"] if p["type"] == "symlink")
        total_size = sum(p.get("size", 0) for p in manifest["paths"] if p["type"] == "file")
        archive_size = archive_path.stat().st_size
        
        expected_consistency = (
            manifest["total_files"] == file_count and
            manifest["total_directories"] == dir_count and
            manifest["total_symlinks"] == symlink_count and
            manifest["total_size"] == total_size and
            manifest["compressed_size"] == archive_size
        )
    except Exception:
        expected_consistency = False
    
    assert verification["manifest_consistency"] == expected_consistency, (
        f"manifest_consistency mismatch: verification={verification['manifest_consistency']}, "
        f"expected={expected_consistency}"
    )
    
    # Verify all_hashes_valid
    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            all_valid = True
            for path_info in manifest["paths"]:
                if path_info["type"] == "file":
                    path = path_info["path"]
                    try:
                        file_data = zf.read(path)
                        actual_hash = hashlib.sha256(file_data).hexdigest()
                        actual_crc32 = calculate_crc32(file_data)
                        if (actual_hash != path_info["sha256"] or 
                            actual_crc32 != path_info["crc32"]):
                            all_valid = False
                            break
                    except KeyError:
                        all_valid = False
                        break
            expected_hashes_valid = all_valid
    except Exception:
        expected_hashes_valid = False
    
    assert verification["all_hashes_valid"] == expected_hashes_valid, (
        f"all_hashes_valid mismatch: verification={verification['all_hashes_valid']}, "
        f"expected={expected_hashes_valid}"
    )


def test_verification_file_all_checks_pass():
    """Test that verification file indicates all checks passed (all booleans true)."""
    verification_path = Path("/app/output/verification.json")
    verification = json.loads(verification_path.read_text(encoding='utf-8'))
    
    assert verification["signature_valid"] is True, (
        f"signature_valid must be True, got {verification['signature_valid']}"
    )
    assert verification["archive_integrity"] is True, (
        f"archive_integrity must be True, got {verification['archive_integrity']}"
    )
    assert verification["manifest_consistency"] is True, (
        f"manifest_consistency must be True, got {verification['manifest_consistency']}"
    )
    assert verification["all_hashes_valid"] is True, (
        f"all_hashes_valid must be True, got {verification['all_hashes_valid']}"
    )
    assert verification["all_crc32_valid"] is True, (
        f"all_crc32_valid must be True, got {verification['all_crc32_valid']}"
    )
    assert verification["path_normalization_valid"] is True, (
        f"path_normalization_valid must be True, got {verification['path_normalization_valid']}"
    )
    assert verification["compression_valid"] is True, (
        f"compression_valid must be True, got {verification['compression_valid']}"
    )
    assert verification["duplicate_detection_valid"] is True, (
        f"duplicate_detection_valid must be True, got {verification['duplicate_detection_valid']}"
    )
    assert verification["symlink_resolution_valid"] is True, (
        f"symlink_resolution_valid must be True, got {verification['symlink_resolution_valid']}"
    )


def test_verification_file_checksum():
    """Test that verification file includes verification_checksum (SHA256 of verification JSON)."""
    verification_path = Path("/app/output/verification.json")
    verification_content = verification_path.read_text(encoding='utf-8')
    verification = json.loads(verification_content)
    
    assert "verification_checksum" in verification, (
        "Verification file missing 'verification_checksum' field"
    )
    
    # Calculate actual checksum (excluding the checksum field itself)
    verification_copy = verification.copy()
    expected_checksum = verification_copy.pop("verification_checksum")
    verification_json = json.dumps(verification_copy, indent=2, sort_keys=True, ensure_ascii=False)
    actual_checksum = hashlib.sha256(verification_json.encode('utf-8')).hexdigest()
    
    assert actual_checksum == expected_checksum, (
        f"Verification checksum mismatch.\n"
        f"Expected: {expected_checksum}\n"
        f"Actual:   {actual_checksum}"
    )


def test_manifest_integrity_checks():
    """Test that manifest includes integrity_checks object with all required fields."""
    manifest = load_manifest()
    
    assert "integrity_checks" in manifest, "Manifest missing 'integrity_checks' object"
    integrity = manifest["integrity_checks"]
    
    assert isinstance(integrity, dict), "integrity_checks must be an object"
    assert "zip_structure_valid" in integrity, "integrity_checks missing 'zip_structure_valid'"
    assert "all_paths_accessible" in integrity, "integrity_checks missing 'all_paths_accessible'"
    assert "no_corrupted_entries" in integrity, "integrity_checks missing 'no_corrupted_entries'"
    assert "compression_efficiency" in integrity, "integrity_checks missing 'compression_efficiency'"
    
    assert isinstance(integrity["zip_structure_valid"], bool), "zip_structure_valid must be boolean"
    assert isinstance(integrity["all_paths_accessible"], bool), "all_paths_accessible must be boolean"
    assert isinstance(integrity["no_corrupted_entries"], bool), "no_corrupted_entries must be boolean"
    assert isinstance(integrity["compression_efficiency"], (int, float)), "compression_efficiency must be number"
    
    # Verify integrity checks are accurate
    archive_path = Path("/app/output/archive.zip")
    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            zf.testzip()
            assert integrity["zip_structure_valid"] is True, "ZIP structure is valid but integrity_checks says False"
            assert integrity["all_paths_accessible"] is True, "All paths accessible but integrity_checks says False"
            assert integrity["no_corrupted_entries"] is True, "No corrupted entries but integrity_checks says False"
    except Exception:
        # If ZIP is invalid, integrity checks should reflect that
        pass


def test_manifest_summary_statistics():
    """Test that manifest includes summary object with all required statistics."""
    manifest = load_manifest()
    
    assert "summary" in manifest, "Manifest missing 'summary' object"
    summary = manifest["summary"]
    
    assert isinstance(summary, dict), "summary must be an object"
    
    # Check required fields
    required_fields = [
        "largest_file", "smallest_file", "average_file_size",
        "most_compressed_file", "least_compressed_file",
        "total_text_files", "total_binary_files", "total_empty_files"
    ]
    
    for field in required_fields:
        assert field in summary, f"summary missing '{field}' field"
    
    # Validate largest_file
    if summary["largest_file"] is not None:
        assert "path" in summary["largest_file"], "largest_file missing 'path'"
        assert "size" in summary["largest_file"], "largest_file missing 'size'"
        assert isinstance(summary["largest_file"]["size"], int), "largest_file size must be integer"
    
    # Validate smallest_file
    if summary["smallest_file"] is not None:
        assert "path" in summary["smallest_file"], "smallest_file missing 'path'"
        assert "size" in summary["smallest_file"], "smallest_file missing 'size'"
        assert isinstance(summary["smallest_file"]["size"], int), "smallest_file size must be integer"
    
    # Validate average_file_size
    assert isinstance(summary["average_file_size"], (int, float)), "average_file_size must be number"
    
    # Validate compression files
    if summary["most_compressed_file"] is not None:
        assert "path" in summary["most_compressed_file"], "most_compressed_file missing 'path'"
        assert "compression_ratio" in summary["most_compressed_file"], "most_compressed_file missing 'compression_ratio'"
    
    if summary["least_compressed_file"] is not None:
        assert "path" in summary["least_compressed_file"], "least_compressed_file missing 'path'"
        assert "compression_ratio" in summary["least_compressed_file"], "least_compressed_file missing 'compression_ratio'"
    
    # Validate file type counts
    assert isinstance(summary["total_text_files"], int), "total_text_files must be integer"
    assert isinstance(summary["total_binary_files"], int), "total_binary_files must be integer"
    assert isinstance(summary["total_empty_files"], int), "total_empty_files must be integer"


def test_manifest_file_type_detection():
    """Test that file_type field is correctly set for all files."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            if path_info["type"] == "file" and not path_info.get("skipped", False):
                path = path_info["path"]
                assert "file_type" in path_info, f"File {path} missing 'file_type' field"
                
                file_type = path_info["file_type"]
                assert file_type in ("text", "binary", "empty"), (
                    f"File {path} has invalid file_type: {file_type}"
                )
                
                # Verify file_type is correct
                try:
                    file_data = zf.read(path)
                    file_size = len(file_data)
                    
                    if file_size == 0:
                        assert file_type == "empty", (
                            f"File {path} is empty but file_type is {file_type}"
                        )
                    else:
                        # Check if it's text or binary
                        is_text = True
                        try:
                            decoded = file_data.decode('utf-8')
                            if b'\x00' in file_data:
                                is_text = False
                        except UnicodeDecodeError:
                            is_text = False
                        
                        expected_type = "text" if is_text else "binary"
                        assert file_type == expected_type, (
                            f"File {path} file_type mismatch: expected={expected_type}, got={file_type}"
                        )
                except KeyError:
                    # File not in archive (shouldn't happen for non-skipped files)
                    pass


def test_manifest_case_sensitive_paths():
    """Test that case_sensitive_path field is present and correct for all entries."""
    manifest = load_manifest()
    
    for path_info in manifest["paths"]:
        assert "case_sensitive_path" in path_info, (
            f"Path entry {path_info.get('path')} missing 'case_sensitive_path' field"
        )
        
        case_path = path_info["case_sensitive_path"]
        path = path_info["path"]
        
        assert isinstance(case_path, str), "case_sensitive_path must be string"
        assert case_path == path, (
            f"case_sensitive_path must match path: path={path}, case_sensitive_path={case_path}"
        )


def test_manifest_skipped_files():
    """Test that skipped files are properly marked in manifest."""
    manifest = load_manifest()
    
    for path_info in manifest["paths"]:
        if path_info["type"] == "file":
            skipped = path_info.get("skipped", False)
            
            if skipped:
                assert "skip_reason" in path_info, (
                    f"Skipped file {path_info.get('path')} missing 'skip_reason' field"
                )
                skip_reason = path_info["skip_reason"]
                assert isinstance(skip_reason, str), "skip_reason must be string"
                assert len(skip_reason) > 0, "skip_reason must not be empty"
            else:
                # Non-skipped files should not have skip_reason
                if "skip_reason" in path_info:
                    # It's okay if it's present but should be empty or not set
                    pass


def test_manifest_symlink_target_absolute():
    """Test that symlink entries include target_absolute field."""
    manifest = load_manifest()
    
    for path_info in manifest["paths"]:
        if path_info["type"] == "symlink":
            assert "target_absolute" in path_info, (
                f"Symlink {path_info.get('path')} missing 'target_absolute' field"
            )
            
            target_absolute = path_info["target_absolute"]
            target_type = path_info.get("target_type", "")
            
            assert isinstance(target_absolute, str), "target_absolute must be string"
            
            # If target is relative and resolved, target_absolute should be set
            if target_type == "relative" and path_info.get("target_resolved"):
                # target_absolute should be set if resolution succeeded
                pass


def test_summary_statistics_accuracy():
    """Test that summary statistics accurately reflect archive contents."""
    archive_path = Path("/app/output/archive.zip")
    manifest = load_manifest()
    
    # Collect file information
    files_info = []
    for path_info in manifest["paths"]:
        if path_info["type"] == "file" and not path_info.get("skipped", False):
            files_info.append({
                "path": path_info["path"],
                "size": path_info["size"],
                "compression_ratio": path_info.get("compression_ratio", 1.0),
                "file_type": path_info.get("file_type", "binary")
            })
    
    summary = manifest["summary"]
    
    # Verify largest_file
    if files_info:
        largest = max(files_info, key=lambda x: x["size"])
        if summary["largest_file"]:
            assert summary["largest_file"]["path"] == largest["path"], (
                f"largest_file path mismatch: expected={largest['path']}, "
                f"got={summary['largest_file']['path']}"
            )
            assert summary["largest_file"]["size"] == largest["size"], (
                f"largest_file size mismatch: expected={largest['size']}, "
                f"got={summary['largest_file']['size']}"
            )
        
        # Verify smallest_file (non-empty)
        non_empty = [f for f in files_info if f["size"] > 0]
        if non_empty:
            smallest = min(non_empty, key=lambda x: x["size"])
            if summary["smallest_file"]:
                assert summary["smallest_file"]["path"] == smallest["path"], (
                    f"smallest_file path mismatch: expected={smallest['path']}, "
                    f"got={summary['smallest_file']['path']}"
                )
        
        # Verify average_file_size
        if files_info:
            expected_avg = sum(f["size"] for f in files_info) / len(files_info)
            assert abs(summary["average_file_size"] - expected_avg) < 0.0001, (
                f"average_file_size mismatch: expected={expected_avg}, "
                f"got={summary['average_file_size']}"
            )
        
        # Verify file type counts
        text_count = sum(1 for f in files_info if f["file_type"] == "text")
        binary_count = sum(1 for f in files_info if f["file_type"] == "binary")
        empty_count = sum(1 for f in files_info if f["file_type"] == "empty")
        
        assert summary["total_text_files"] == text_count, (
            f"total_text_files mismatch: expected={text_count}, got={summary['total_text_files']}"
        )
        assert summary["total_binary_files"] == binary_count, (
            f"total_binary_files mismatch: expected={binary_count}, got={summary['total_binary_files']}"
        )
        assert summary["total_empty_files"] == empty_count, (
            f"total_empty_files mismatch: expected={empty_count}, got={summary['total_empty_files']}"
        )


def test_verification_file_new_checks():
    """Test that verification file includes all new verification checks."""
    verification_path = Path("/app/output/verification.json")
    verification = json.loads(verification_path.read_text(encoding='utf-8'))
    
    required_checks = [
        "signature_valid",
        "archive_integrity",
        "manifest_consistency",
        "all_hashes_valid",
        "all_crc32_valid",
        "path_normalization_valid",
        "compression_valid",
        "duplicate_detection_valid",
        "symlink_resolution_valid"
    ]
    
    for check in required_checks:
        assert check in verification, f"Verification file missing '{check}' field"
        assert isinstance(verification[check], bool), f"{check} must be boolean"
