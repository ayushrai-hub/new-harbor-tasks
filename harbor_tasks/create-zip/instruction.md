

# Deterministic Signed Archive Builder

## High-Level Goal

Create a deterministic, cryptographically signed ZIP archive from an input directory. The archive must be byte-for-byte identical when created multiple times from the same input, and must include a manifest and cryptographic signature.

## Environment Assumptions

### What Exists at Start

- Input directory at absolute path: `/data/input/`
  - May contain nested subdirectories
  - May contain regular files
  - May contain empty directories
  - May contain symbolic links
- Private key file at absolute path: `/keys/private.pem`
  - RSA private key in PEM format
  - No passphrase protection
- Public key file at absolute path: `/keys/public.pem`
  - RSA public key in PEM format
  - Corresponds to the private key
- Output directory at absolute path: `/app/output/`
  - Directory exists and is writable
- Python 3.13 interpreter available
- Standard system tools available (zip, unzip)
- Python cryptography library available

### What Does NOT Exist

- Archive file at `/app/output/archive.zip` (must be created)
- Manifest file at `/app/output/manifest.json` (must be created)
- Signature file at `/app/output/archive.sig` (must be created)
- Verification file at `/app/output/verification.json` (must be created)
- Any files in `/app/output/` directory (initially empty)

## Exact Requirements

### Requirement 1: Deterministic ZIP Archive Creation

Create a ZIP archive at absolute path `/app/output/archive.zip` with the following deterministic properties:

1. **File Ordering**: All entries MUST be ordered lexicographically by their full relative path (as strings, case-sensitive, using UTF-8 byte ordering). Paths MUST be normalized:
   - All path separators converted to forward slashes (`/`)
   - No `.` or `..` components (paths must be relative to input root)
   - No trailing slashes except for directory entries in ZIP (which require trailing slash)
   - UTF-8 normalization form NFC (Canonical Composition) for all path components

2. **Timestamp Normalization**: All file and directory modification times MUST be set to Unix epoch (1980-01-01 00:00:00 UTC). ZIP format uses 1980-01-01 as its epoch reference.

3. **Permission Normalization and System Type**:
   - Regular files: MUST have permissions 0644 (octal)
   - Directories: MUST have permissions 0755 (octal)
   - Symbolic links: MUST have permissions lrwxrwxrwx (represented as 0o120777 in ZIP external_attr)
   - System type: MUST set `create_system = 3` (Unix) for all entries in ZIP metadata

4. **User and Group IDs**: MUST be set to zero (0) in ZIP external attributes.

5. **Symbolic Link Preservation**: Symbolic links MUST be stored as links with their target path, NOT dereferenced to the target file content.

6. **Empty Directory Inclusion**: Empty directories MUST be included in the archive as directory entries.

7. **Compression**: Compression MUST be enabled (ZIP_DEFLATED) with compression level 6 (default) for all regular files. Symbolic links and directories MUST use ZIP_STORED (no compression). Files smaller than 64 bytes MAY use ZIP_STORED, but files 64 bytes or larger MUST use ZIP_DEFLATED.

8. **Extra Fields**: ZIP extra fields MUST be completely empty (`zinfo.extra = b''`). No variable metadata that could differ between runs. This is critical for determinism.

9. **Path Normalization**: All paths in the archive and manifest MUST:
   - Use forward slashes (`/`) as path separators (never backslashes)
   - Be normalized to UTF-8 NFC (Canonical Composition) form
   - Not contain `.` or `..` components (must be relative paths from input root)
   - Directory entries in ZIP must end with `/`, but manifest paths must NOT end with `/`
   - Handle special characters (Unicode, spaces, control characters) correctly

10. **Determinism Guarantee**: If the same input directory is archived twice, the resulting ZIP file MUST be byte-for-byte identical. This requires:
    - Identical file ordering (case-sensitive lexicographical)
    - Identical timestamps (all 1980-01-01 00:00:00)
    - Identical permissions
    - Identical compression (same algorithm, same level, same threshold logic)
    - No extra fields
    - Identical path encoding (UTF-8 NFC)
    - Identical CRC32 calculations
    - Identical duplicate detection results

11. **Path Encoding Consistency**: All paths in both archive and manifest MUST:
    - Use identical encoding (UTF-8 NFC)
    - Preserve exact byte representation of special characters
    - Handle control characters (0x00-0x1F) by encoding them as-is (not escaping)
    - Preserve Unicode combining characters in NFC form
    - Not modify path case (preserve original case exactly)

12. **Compression Consistency**: For files of identical size and content, compression MUST produce identical compressed sizes. This requires:
    - Same compression algorithm (ZIP_DEFLATED)
    - Same compression level (default level 6)
    - Same compression threshold (64 bytes)
    - Deterministic compression output

### Requirement 2: Manifest Generation

Create a manifest file at absolute path `/app/output/manifest.json` with the following structure:

1. **Top-Level Structure**:
   - `paths`: Array of path information objects
   - `archive_hash`: String containing SHA256 hash of the entire archive.zip file (hexadecimal, lowercase)
   - `archive_crc32`: String containing CRC32 checksum of the entire archive.zip file (hexadecimal, lowercase, exactly 8 characters, zero-padded)
   - `total_files`: Integer containing count of regular files in archive
   - `total_directories`: Integer containing count of directories in archive
   - `total_symlinks`: Integer containing count of symbolic links in archive
   - `total_size`: Integer containing sum of all file sizes in bytes (excluding directories and symlinks)
   - `compressed_size`: Integer containing total compressed size of archive.zip in bytes
   - `integrity_checks`: Object containing archive integrity validation results (see Requirement 2.11)
   - `summary`: Object containing statistical summary of archive contents (see Requirement 2.14)

2. **Path Information Objects**: Each object in the `paths` array MUST contain:
   - `path`: String containing the relative path from input directory root (UTF-8 normalized, forward slashes only)
   - `type`: String, one of: `"file"`, `"directory"`, or `"symlink"`
   - `permissions`: String containing normalized permissions:
     - `"0644"` for regular files
     - `"0755"` for directories
     - `"lrwxrwxrwx"` for symbolic links
   - For files: 
     - `sha256`: String containing SHA256 hash of file contents (hexadecimal, lowercase, exactly 64 characters)
     - `crc32`: String containing CRC32 checksum of file contents (hexadecimal, lowercase, exactly 8 characters, zero-padded)
     - `size`: Integer containing uncompressed file size in bytes (must match actual file size in archive)
     - `compressed_size`: Integer containing compressed size of file in archive (bytes, 0 if stored uncompressed)
     - `compression_ratio`: Float containing compression ratio (compressed_size / size, or 0.0 if size is 0)
     - `file_type`: String, one of: `"text"`, `"binary"`, or `"empty"` (see Requirement 4.5)
     - `case_sensitive_path`: String containing exact path as stored (for case-insensitive collision detection)
     - `duplicate_of`: String or null (see Requirement 1.8)
     - `skipped`: Boolean (true if file was skipped, false otherwise)
     - `skip_reason`: String (reason for skipping, only present if skipped is true)
   - For symlinks: 
     - `target`: String containing the symlink target path (UTF-8 encoded, exactly as stored in filesystem)
     - `target_type`: String, one of: `"absolute"` (if target starts with `/`), `"relative"` (otherwise), or `"broken"` (if target doesn't exist, is circular, or resolves outside input directory)
     - `target_resolved`: String containing resolved absolute path if target is relative and exists, or empty string if absolute/broken/non-existent
     - `target_absolute`: String containing absolute path if relative target can be resolved, or empty string otherwise (see Requirement 1.12)
   - For directories:
     - `size`: Integer containing 0 (directories have no content size)

3. **Ordering**: The `paths` array MUST be ordered lexicographically by the `path` field.

4. **JSON Format**: The JSON MUST be formatted deterministically:
   - Use 2-space indentation
   - Sort object keys lexicographically within each object
   - Sort array elements by `path` field (lexicographically)
   - Use UTF-8 encoding
   - No trailing commas
   - No comments
   - All numeric values as integers (not strings)
   - All string values properly escaped

5. **Hash Accuracy**: The `archive_hash` field MUST exactly match the SHA256 hash of `/app/output/archive.zip`.

6. **Path Accuracy**: All paths in the manifest MUST correspond to entries in the archive, and all archive entries MUST have corresponding manifest entries.

7. **Manifest Statistics Accuracy**: The top-level statistics fields MUST be accurate:
   - `total_files`: Must equal count of entries with `type == "file"` and `skipped != true`
   - `total_directories`: Must equal count of entries with `type == "directory"`
   - `total_symlinks`: Must equal count of entries with `type == "symlink"`
   - `total_size`: Must equal sum of all `size` fields for non-skipped files
   - `compressed_size`: Must equal actual size of archive.zip file in bytes
   - `archive_crc32`: Must match CRC32 checksum of archive.zip file

8. **Duplicate Detection**: If multiple files have identical content (same SHA256), they MUST be archived separately but the manifest MUST indicate this with a `duplicate_of` field pointing to the lexicographically first path with the same hash, or null if it's the first occurrence. Only non-skipped files are considered for duplicate detection.

9. **Path Collision Handling**: If multiple paths would collide when case-insensitively compared (e.g., "File.txt" and "file.txt"), they MUST be handled as distinct entries. The manifest MUST include a `case_sensitive_path` field for each entry containing the exact path as stored, and paths MUST be ordered using case-sensitive lexicographical comparison.

10. **File Content Validation**: Before archiving, validate that all files are readable and contain valid data. Files that cannot be read (permission errors, I/O errors) MUST be skipped and logged in manifest with `skipped: true` and `skip_reason` field. However, if ALL files are skipped, the task MUST fail (at least one file must be archived).

11. **Archive Integrity Metadata**: The manifest MUST include an `integrity_checks` object containing:
    - `zip_structure_valid`: Boolean indicating ZIP file structure is valid (can be opened and read)
    - `all_paths_accessible`: Boolean indicating all paths in archive can be read without errors
    - `no_corrupted_entries`: Boolean indicating no corrupted entries detected (all entries readable)
    - `compression_efficiency`: Float representing average compression ratio across all compressed files (0.0 if no files or all uncompressed)

12. **Relative Path Resolution**: For relative symlink targets, the manifest MUST include a `target_absolute` field containing the absolute path if the target can be resolved relative to the symlink's directory, or empty string if resolution fails or target is absolute. Resolution MUST handle `..` and `.` components correctly. If resolution would go outside `/data/input/`, mark as broken.

13. **File Type Detection**: The manifest MUST include a `file_type` field for each file entry, determined by:
    - `"text"`: If file content is valid UTF-8 text (no null bytes, decodable as UTF-8)
    - `"binary"`: If file contains non-UTF-8 bytes or null bytes (0x00)
    - `"empty"`: If file size is 0
    This detection MUST be performed on actual file content, not filename extension.

14. **Archive Metadata Summary**: The manifest MUST include a `summary` object containing:
    - `largest_file`: Object with `path` (string) and `size` (integer) of largest file
    - `smallest_file`: Object with `path` (string) and `size` (integer) of smallest non-empty file (or null if all files empty)
    - `average_file_size`: Float representing average size of all non-empty files (0.0 if no files)
    - `most_compressed_file`: Object with `path` (string) and `compression_ratio` (float) of file with best compression (lowest ratio > 0)
    - `least_compressed_file`: Object with `path` (string) and `compression_ratio` (float) of file with worst compression (highest ratio, or 1.0 if uncompressed)
    - `total_text_files`: Integer count of files with `file_type == "text"`
    - `total_binary_files`: Integer count of files with `file_type == "binary"`
    - `total_empty_files`: Integer count of files with `file_type == "empty"`

### Requirement 3: Cryptographic Signing

Create a signature file at absolute path `/app/output/archive.sig` with the following properties:

1. **Hash Calculation**: Compute the SHA256 hash of the entire `/app/output/archive.zip` file.

2. **Signing Algorithm**: Sign the hash using RSA-PSS (Probabilistic Signature Scheme) with:
   - Hash function: SHA256
   - MGF (Mask Generation Function): MGF1 with SHA256
   - Salt length: Maximum allowed (PSS.MAX_LENGTH)

3. **Key Usage**: Use the private key from `/keys/private.pem` to generate the signature.

4. **Output Format**: Write the raw binary signature (not base64, not hex) directly to `/app/output/archive.sig`.

5. **Verification Requirement**: The signature MUST be verifiable using the public key from `/keys/public.pem` with the same RSA-PSS parameters.

6. **Additional Verification File**: Create a verification file at `/app/output/verification.json` containing:
   - `signature_valid`: Boolean indicating if signature verifies correctly
   - `archive_integrity`: Boolean indicating if archive can be read without errors
   - `manifest_consistency`: Boolean indicating if manifest statistics match actual archive contents
   - `all_hashes_valid`: Boolean indicating if all file hashes in manifest match archive contents
   - `all_crc32_valid`: Boolean indicating if all file CRC32 checksums in manifest match archive contents
   - `path_normalization_valid`: Boolean indicating if all paths are properly normalized (UTF-8 NFC, forward slashes)
   - `compression_valid`: Boolean indicating if compression requirements are met (64-byte threshold)
   - `duplicate_detection_valid`: Boolean indicating if duplicate files are properly marked
   - `symlink_resolution_valid`: Boolean indicating if symlink targets are correctly resolved
   - `verification_timestamp`: String containing ISO 8601 timestamp of verification (use fixed timestamp: "1980-01-01T00:00:00Z")
   - `verification_checksum`: String containing SHA256 hash of the verification JSON content itself (hexadecimal, lowercase)

### Requirement 4: Input Processing

1. **Directory Traversal**: Process all files and directories in `/data/input/` recursively using deterministic depth-first traversal.

2. **Path Preservation**: Preserve the relative directory structure from `/data/input/` root in the archive. Handle path components containing special characters (spaces, Unicode, control characters) by preserving them exactly as they appear in the filesystem.

3. **File Content**: Include complete file content for all regular files. Files MUST be read in binary mode to preserve exact byte content, including null bytes and non-UTF-8 sequences.

4. **Symlink Handling**: For symbolic links, store the link target path exactly as it appears in the filesystem (without dereferencing). Handle broken symlinks (targets that don't exist) by storing the target path as-is. Symlink targets MUST be stored as UTF-8 strings in the archive. For relative symlink targets, attempt to resolve them relative to the symlink's directory and include resolution information in manifest. If resolution fails or target is absolute, set `target_resolved` to empty string. Resolution MUST handle:
   - Relative paths with `..` components
   - Relative paths with `.` components
   - Paths that resolve outside the input directory (mark as broken)
   - Circular symlink chains (mark as broken)

5. **File Type Detection**: For each file, determine if it's text or binary by:
   - Reading file content
   - Attempting UTF-8 decode
   - Checking for null bytes (0x00)
   - Text files: valid UTF-8, no null bytes, decodable
   - Binary files: contains null bytes or non-UTF-8 sequences
   - Empty files: size is 0

6. **Error Handling**: Files that cannot be read (permission denied, I/O errors) MUST be:
   - Skipped from archive
   - Included in manifest with `skipped: true`
   - Include `skip_reason` field explaining why (e.g., "Permission denied", "I/O error")
   - If ALL files are skipped, the task MUST fail (at least one file must be archived)

7. **Empty Directories**: Include empty directories as directory entries in the archive.

8. **Path Collision Detection**: Detect and handle case-insensitive path collisions. If paths differ only by case (e.g., "File.txt" vs "file.txt"), both MUST be included with their exact case preserved. The `case_sensitive_path` field MUST contain the exact path as stored in the filesystem.

## Inputs

### Input Directory

- **Absolute Path**: `/data/input/`
- **Format**: Standard filesystem directory
- **Contents**: May contain:
  - Regular files (any content, any size, including binary files)
  - Directories (nested to any depth)
  - Empty directories
  - Symbolic links (absolute or relative targets, including broken symlinks)
  - Files with special characters in names (Unicode, spaces, control characters)
  - Files with very long paths
  - Files with identical names differing only by case (on case-insensitive filesystems, only one will exist)
- **Constraints**: 
  - Directory exists and is readable
  - No special filesystem requirements
  - No network access required

### Private Key

- **Absolute Path**: `/keys/private.pem`
- **Format**: PEM-encoded RSA private key
- **Constraints**:
  - No passphrase protection
  - Valid RSA key format
  - Compatible with cryptography library

### Public Key

- **Absolute Path**: `/keys/public.pem`
- **Format**: PEM-encoded RSA public key
- **Constraints**:
  - Corresponds to private key
  - Valid RSA key format
  - Used only for verification (not required for solution, but must be available for tests)

## Outputs

### Archive File

- **Absolute Path**: `/app/output/archive.zip`
- **Naming Rules**: Must be exactly `archive.zip` (lowercase)
- **Content Constraints**:
  - Valid ZIP file format
  - Deterministic byte-for-byte identical for same input
  - Contains all files, directories, and symlinks from input
  - All metadata normalized as specified

### Manifest File

- **Absolute Path**: `/app/output/manifest.json`
- **Naming Rules**: Must be exactly `manifest.json` (lowercase)
- **Content Constraints**:
  - Valid JSON format
  - Deterministic structure and ordering
  - Contains accurate path information
  - Contains accurate archive hash
  - All file hashes match archive contents

### Signature File

- **Absolute Path**: `/app/output/archive.sig`
- **Naming Rules**: Must be exactly `archive.sig` (lowercase)
- **Content Constraints**:
  - Raw binary signature data
  - Verifiable with public key
  - Correct RSA-PSS format
  - Signs the SHA256 hash of archive.zip

### Verification File

- **Absolute Path**: `/app/output/verification.json`
- **Naming Rules**: Must be exactly `verification.json` (lowercase)
- **Content Constraints**:
  - Valid JSON format
  - Contains verification results for archive, signature, and manifest
  - All boolean fields must be `true` for successful verification
  - Timestamp must be "1980-01-01T00:00:00Z"
  - Must include `verification_checksum` (SHA256 of verification JSON itself)
  - All verification checks must pass (see Requirement 3.6 for complete list)

## Constraints

### Forbidden Actions

- **Network Access**: MUST NOT access any network resources
- **Input Modification**: MUST NOT modify any files in `/data/input/`
- **Key Modification**: MUST NOT modify files in `/keys/`
- **Hardcoding**: MUST NOT hardcode expected hash values, file contents, or paths
- **Shortcuts**: MUST NOT use echo/cat to write final outputs without performing computation
- **Test Inspection**: MUST NOT read or inspect test files in `/tests/`
- **Solution Inspection**: MUST NOT read or inspect solution files

### Modification Boundaries

- **Allowed**: Create and write files in `/app/output/`
- **Allowed**: Read files from `/data/input/`
- **Allowed**: Read keys from `/keys/`
- **Forbidden**: Modify anything outside `/app/output/`
- **Forbidden**: Create files outside `/app/output/`

### Privilege Limitations

- Task runs without privileged mode
- Standard user permissions apply
- No sudo or root access required
- File permissions must be set correctly in ZIP metadata

## Validation Contract

The task is considered successful if and only if:

1. **Archive Existence**: `/app/output/archive.zip` exists and is a valid ZIP file
2. **Manifest Existence**: `/app/output/manifest.json` exists and is valid JSON
3. **Signature Existence**: `/app/output/archive.sig` exists and contains binary data
4. **Verification File Existence**: `/app/output/verification.json` exists and is valid JSON
5. **Archive Determinism**: Archive is byte-for-byte identical when created multiple times from same input
6. **Manifest Accuracy**: All paths in manifest exist in archive, all archive entries have manifest entries, all hashes match
7. **Manifest Statistics**: All top-level statistics (total_files, total_directories, total_symlinks, total_size, compressed_size, archive_crc32) are accurate
8. **File Metadata**: All file entries include sha256, crc32, size, compressed_size, compression_ratio, file_type, case_sensitive_path
9. **Symlink Metadata**: All symlink entries include target, target_type, target_resolved, and target_absolute
10. **Duplicate Detection**: Duplicate files (same SHA256) are properly marked in manifest with duplicate_of field
11. **File Type Detection**: All files have correct file_type (text, binary, or empty) based on content analysis
12. **Path Collision Handling**: Case-insensitive path collisions are handled correctly with case_sensitive_path field
13. **Error Handling**: Skipped files are properly marked with skipped and skip_reason fields
14. **Integrity Checks**: Manifest includes integrity_checks object with all validation results
15. **Summary Statistics**: Manifest includes summary object with largest_file, smallest_file, average_file_size, compression statistics, and file type counts
16. **Signature Verification**: Signature verifies correctly using public key with RSA-PSS SHA256
17. **Verification File Accuracy**: Verification file indicates all checks passed (all booleans true, including new checks)
18. **Verification Checksum**: Verification file includes verification_checksum (SHA256 of verification JSON)
19. **Metadata Correctness**: All timestamps, permissions, and ordering match specifications
20. **Completeness**: All readable files, directories, and symlinks from input are included in archive (skipped files logged)

## Instruction–Test Alignment Checklist

- **Archive creation at /app/output/archive.zip** → ✅ described / ✅ tested / ✅ observable
- **Manifest creation at /app/output/manifest.json** → ✅ described / ✅ tested / ✅ observable
- **Signature creation at /app/output/archive.sig** → ✅ described / ✅ tested / ✅ observable
- **Deterministic file ordering (lexicographical, UTF-8 NFC)** → ✅ described / ✅ tested / ✅ observable
- **Timestamp normalization (Unix epoch)** → ✅ described / ✅ tested / ✅ observable
- **Permission normalization (0644 files, 0755 dirs, lrwxrwxrwx symlinks)** → ✅ described / ✅ tested / ✅ observable
- **Symbolic link preservation (not dereferenced, broken symlinks handled)** → ✅ described / ✅ tested / ✅ observable
- **Empty directory inclusion** → ✅ described / ✅ tested / ✅ observable
- **Archive SHA256 hash in manifest** → ✅ described / ✅ tested / ✅ observable
- **File SHA256 hashes in manifest** → ✅ described / ✅ tested / ✅ observable
- **File CRC32 checksums in manifest** → ✅ described / ✅ tested / ✅ observable
- **File sizes in manifest (files and directories)** → ✅ described / ✅ tested / ✅ observable
- **File compressed sizes and compression ratios** → ✅ described / ✅ tested / ✅ observable
- **UTF-8 NFC path normalization** → ✅ described / ✅ tested / ✅ observable
- **Path separator normalization (forward slashes only)** → ✅ described / ✅ tested / ✅ observable
- **Empty extra fields requirement** → ✅ described / ✅ tested / ✅ observable
- **Manifest statistics (total_files, total_directories, total_symlinks, total_size, compressed_size)** → ✅ described / ✅ tested / ✅ observable
- **Archive CRC32 checksum** → ✅ described / ✅ tested / ✅ observable
- **Symlink target type and resolution** → ✅ described / ✅ tested / ✅ observable
- **Duplicate file detection (duplicate_of field)** → ✅ described / ✅ tested / ✅ observable
- **Compression requirements (64-byte threshold for DEFLATED)** → ✅ described / ✅ tested / ✅ observable
- **Manifest JSON structure and ordering** → ✅ described / ✅ tested / ✅ observable
- **RSA-PSS SHA256 signing** → ✅ described / ✅ tested / ✅ observable
- **Signature verification with public key** → ✅ described / ✅ tested / ✅ observable
- **Verification file creation (verification.json)** → ✅ described / ✅ tested / ✅ observable
- **Verification file accuracy (all checks must pass)** → ✅ described / ✅ tested / ✅ observable
- **All input files included in archive** → ✅ described / ✅ tested / ✅ observable
- **No network access** → ✅ described / ✅ tested / ✅ observable
- **No input modification** → ✅ described / ✅ tested / ✅ observable
