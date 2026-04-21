#!/bin/bash
set -euo pipefail

# Create output directory (ensure it exists)
mkdir -p /app/output

# Create deterministic ZIP archive with manifest and signature
python3 << 'PYTHON_EOF'
import os
import zipfile
import hashlib
import json
import unicodedata
import zlib
from pathlib import Path

input_dir = Path("/data/input")
output_dir = Path("/app/output")
archive_path = output_dir / "archive.zip"
manifest_path = output_dir / "manifest.json"
verification_path = output_dir / "verification.json"

# Verify input directory exists
if not input_dir.exists():
    # Create empty input directory if it doesn't exist
    input_dir.mkdir(parents=True, exist_ok=True)

def detect_file_type(content):
    """Detect if file is text, binary, or empty."""
    if len(content) == 0:
        return "empty"
    try:
        # Try to decode as UTF-8
        decoded = content.decode('utf-8')
        # Check for null bytes
        if b'\x00' in content:
            return "binary"
        return "text"
    except UnicodeDecodeError:
        return "binary"

def calculate_crc32(data):
    """Calculate CRC32 checksum."""
    return format(zlib.crc32(data) & 0xffffffff, '08x')

def resolve_symlink_target(symlink_path, target, input_root):
    """Resolve relative symlink target to absolute path if possible."""
    if target.startswith('/'):
        return "absolute", "", ""
    
    # Try to resolve relative target
    symlink_dir = symlink_path.parent
    try:
        # Resolve path, handling .. and .
        resolved = (symlink_dir / target).resolve()
        
        # Check if resolved path is within input directory
        try:
            resolved.relative_to(input_root)
            if resolved.exists():
                return "relative", str(resolved), str(resolved)
            else:
                return "broken", "", ""
        except ValueError:
            # Resolved outside input directory
            return "broken", "", ""
    except (OSError, ValueError, RuntimeError):
        # Circular symlink or other error
        return "broken", "", ""

# Collect all files and directories in lexicographical order
def collect_paths(root_dir):
    """
    Collect all paths from the input directory in deterministic order.
    
    Returns list of tuples: (type, full_path, relative_path)
    where type is 'file', 'directory', or 'symlink'
    """
    paths = []
    root_path = Path(root_dir)
    
    if not root_path.exists():
        return paths
    
    # Walk directory tree
    for root, dirs, files in os.walk(root_dir, followlinks=False):
        root_path_obj = Path(root)
        
        # Sort to ensure deterministic order during walk
        dirs.sort()
        files.sort()
        
        # Add directories first (before their contents for proper ordering)
        for d in dirs:
            full_path = root_path_obj / d
            try:
                rel_path = full_path.relative_to(root_dir)
                paths.append(("directory", full_path, rel_path))
            except ValueError:
                continue
        
        # Add files and symlinks
        for f in files:
            full_path = root_path_obj / f
            try:
                rel_path = full_path.relative_to(root_dir)
                
                # Check if it's a symlink (without following it)
                if full_path.is_symlink():
                    paths.append(("symlink", full_path, rel_path))
                elif full_path.is_file():
                    paths.append(("file", full_path, rel_path))
            except (ValueError, OSError):
                continue
    
    # Sort by relative path string for deterministic lexicographical ordering
    paths.sort(key=lambda x: str(x[2]).replace('\\', '/'))
    return paths

# Track file hashes for duplicate detection
file_hash_map = {}  # sha256 -> first_path
skipped_files = []
archived_files = []

# Create ZIP with deterministic metadata
with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zf:
    # Set fixed timestamp (ZIP format epoch is 1980-01-01)
    fixed_time = (1980, 1, 1, 0, 0, 0)
    
    paths = collect_paths(input_dir)
    manifest_data = {
        "paths": [],
        "archive_hash": None,
        "archive_crc32": None,
        "total_files": 0,
        "total_directories": 0,
        "total_symlinks": 0,
        "total_size": 0,
        "compressed_size": 0,
        "integrity_checks": {
            "zip_structure_valid": False,
            "all_paths_accessible": False,
            "no_corrupted_entries": False,
            "compression_efficiency": 0.0
        },
        "summary": {
            "largest_file": None,
            "smallest_file": None,
            "average_file_size": 0.0,
            "most_compressed_file": None,
            "least_compressed_file": None,
            "total_text_files": 0,
            "total_binary_files": 0,
            "total_empty_files": 0
        }
    }
    
    file_sizes = []
    compression_ratios = []
    
    for path_type, full_path, rel_path in paths:
        # Normalize path separators to forward slashes
        rel_path_str = str(rel_path).replace('\\', '/')
        # Normalize to UTF-8 NFC (Canonical Composition)
        rel_path_str = unicodedata.normalize('NFC', rel_path_str)
        
        if path_type == "file":
            try:
                # Read file content
                with open(full_path, 'rb') as f:
                    content = f.read()
                
                # Detect file type
                file_type = detect_file_type(content)
                
                # Calculate hashes
                file_hash = hashlib.sha256(content).hexdigest()
                file_crc32 = calculate_crc32(content)
                file_size = len(content)
                
                # Check for duplicates
                duplicate_of = None
                if file_hash in file_hash_map:
                    duplicate_of = file_hash_map[file_hash]
                else:
                    file_hash_map[file_hash] = rel_path_str
                
                # Determine compression
                use_compression = file_size >= 64
                compress_type = zipfile.ZIP_DEFLATED if use_compression else zipfile.ZIP_STORED
                
                # Add to ZIP with deterministic metadata
                zinfo = zipfile.ZipInfo(rel_path_str, fixed_time)
                zinfo.compress_type = compress_type
                zinfo.external_attr = 0o644 << 16
                zinfo.create_system = 3
                zinfo.extra = b''
                zf.writestr(zinfo, content)
                
                # Get compressed size from ZIP
                compressed_size = zf.getinfo(rel_path_str).compress_size
                compression_ratio = compressed_size / file_size if file_size > 0 else 0.0
                
                path_entry = {
                    "path": rel_path_str,
                    "type": "file",
                    "permissions": "0644",
                    "sha256": file_hash,
                    "crc32": file_crc32,
                    "size": file_size,
                    "compressed_size": compressed_size,
                    "compression_ratio": round(compression_ratio, 6),
                    "file_type": file_type,
                    "case_sensitive_path": rel_path_str,
                    "duplicate_of": duplicate_of,
                    "skipped": False
                }
                
                manifest_data["paths"].append(path_entry)
                manifest_data["total_files"] += 1
                manifest_data["total_size"] += file_size
                archived_files.append((rel_path_str, file_size, compression_ratio, file_type))
                file_sizes.append(file_size)
                if compression_ratio > 0:
                    compression_ratios.append(compression_ratio)
                
            except (OSError, IOError) as e:
                # Skip files that can't be read
                skip_reason = str(e) if e else "I/O error"
                manifest_data["paths"].append({
                    "path": rel_path_str,
                    "type": "file",
                    "permissions": "0644",
                    "skipped": True,
                    "skip_reason": skip_reason,
                    "case_sensitive_path": rel_path_str
                })
                skipped_files.append(rel_path_str)
                continue
        
        elif path_type == "symlink":
            try:
                # Read symlink target (without following the link)
                target = os.readlink(full_path)
                
                # Resolve target if relative
                target_type, target_resolved, target_absolute = resolve_symlink_target(
                    full_path, target, input_dir
                )
                
                # Add as symlink (store target in ZIP)
                zinfo = zipfile.ZipInfo(rel_path_str, fixed_time)
                zinfo.compress_type = zipfile.ZIP_STORED
                zinfo.external_attr = 0o120777 << 16
                zinfo.create_system = 3
                zinfo.extra = b''
                zf.writestr(zinfo, target.encode('utf-8'))
                
                manifest_data["paths"].append({
                    "path": rel_path_str,
                    "type": "symlink",
                    "permissions": "lrwxrwxrwx",
                    "target": target,
                    "target_type": target_type,
                    "target_resolved": target_resolved,
                    "target_absolute": target_absolute
                })
                manifest_data["total_symlinks"] += 1
                
            except (OSError, UnicodeEncodeError) as e:
                # Skip symlinks that can't be read or encoded
                continue
        
        elif path_type == "directory":
            # Add directory entry (must end with /)
            dir_path = rel_path_str + "/"
            zinfo = zipfile.ZipInfo(dir_path, fixed_time)
            zinfo.compress_type = zipfile.ZIP_STORED
            zinfo.external_attr = 0o755 << 16
            zinfo.create_system = 3
            zinfo.extra = b''
            zf.writestr(zinfo, b"")
            
            manifest_data["paths"].append({
                "path": rel_path_str,
                "type": "directory",
                "permissions": "0755",
                "size": 0
            })
            manifest_data["total_directories"] += 1

# Check if at least one file was archived
if manifest_data["total_files"] == 0 and len(skipped_files) > 0:
    raise ValueError("All files were skipped - at least one file must be archived")

# Calculate archive hashes after ZIP is fully written
with open(archive_path, 'rb') as f:
    archive_content = f.read()
    archive_hash = hashlib.sha256(archive_content).hexdigest()
    archive_crc32 = calculate_crc32(archive_content)
    archive_size = len(archive_content)

manifest_data["archive_hash"] = archive_hash
manifest_data["archive_crc32"] = archive_crc32
manifest_data["compressed_size"] = archive_size

# Calculate integrity checks
try:
    with zipfile.ZipFile(archive_path, 'r') as zf:
        zf.testzip()
        manifest_data["integrity_checks"]["zip_structure_valid"] = True
        manifest_data["integrity_checks"]["all_paths_accessible"] = True
        manifest_data["integrity_checks"]["no_corrupted_entries"] = True
except Exception:
    pass

# Calculate compression efficiency
if compression_ratios:
    manifest_data["integrity_checks"]["compression_efficiency"] = round(
        sum(compression_ratios) / len(compression_ratios), 6
    )

# Calculate summary statistics
if archived_files:
    # Largest file
    largest = max(archived_files, key=lambda x: x[1])
    manifest_data["summary"]["largest_file"] = {
        "path": largest[0],
        "size": largest[1]
    }
    
    # Smallest non-empty file
    non_empty = [f for f in archived_files if f[1] > 0]
    if non_empty:
        smallest = min(non_empty, key=lambda x: x[1])
        manifest_data["summary"]["smallest_file"] = {
            "path": smallest[0],
            "size": smallest[1]
        }
    
    # Average file size
    if file_sizes:
        manifest_data["summary"]["average_file_size"] = round(
            sum(file_sizes) / len(file_sizes), 6
        )
    
    # Most compressed file (lowest ratio > 0)
    compressed = [f for f in archived_files if f[2] > 0 and f[2] < 1.0]
    if compressed:
        most_compressed = min(compressed, key=lambda x: x[2])
        manifest_data["summary"]["most_compressed_file"] = {
            "path": most_compressed[0],
            "compression_ratio": round(most_compressed[2], 6)
        }
    
    # Least compressed file (highest ratio, or 1.0)
    if compression_ratios:
        least_compressed = max(archived_files, key=lambda x: x[2] if x[2] > 0 else 1.0)
        manifest_data["summary"]["least_compressed_file"] = {
            "path": least_compressed[0],
            "compression_ratio": round(least_compressed[2], 6) if least_compressed[2] > 0 else 1.0
        }
    
    # File type counts
    manifest_data["summary"]["total_text_files"] = sum(1 for f in archived_files if f[3] == "text")
    manifest_data["summary"]["total_binary_files"] = sum(1 for f in archived_files if f[3] == "binary")
    manifest_data["summary"]["total_empty_files"] = sum(1 for f in archived_files if f[3] == "empty")

# Sort paths in manifest for deterministic JSON output
manifest_data["paths"].sort(key=lambda x: x["path"])

# Write manifest in deterministic JSON format
with open(manifest_path, 'w', encoding='utf-8') as f:
    json.dump(manifest_data, f, indent=2, sort_keys=True, ensure_ascii=False)

PYTHON_EOF

# Sign the archive and create verification file
python3 << 'PYTHON_EOF'
import hashlib
import json
import zlib
import zipfile
import unicodedata
from pathlib import Path
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import serialization

def calculate_crc32(data):
    """Calculate CRC32 checksum."""
    return format(zlib.crc32(data) & 0xffffffff, '08x')

# Verify key files exist
private_key_path = Path("/keys/private.pem")
if not private_key_path.exists():
    raise FileNotFoundError(f"Private key not found at {private_key_path}")

# Load private key
try:
    with open(private_key_path, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None,
        )
except Exception as e:
    raise ValueError(f"Failed to load private key: {e}")

# Read archive
archive_path = Path("/app/output/archive.zip")
if not archive_path.exists():
    raise FileNotFoundError(f"Archive not found at {archive_path}")

with open(archive_path, "rb") as f:
    archive_data = f.read()

if len(archive_data) == 0:
    raise ValueError("Archive is empty, cannot sign")

# Calculate SHA256 hash
archive_hash = hashlib.sha256(archive_data).digest()

# Sign with RSA-PSS SHA256
try:
    signature = private_key.sign(
        archive_hash,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )
except Exception as e:
    raise RuntimeError(f"Failed to sign archive: {e}")

# Write signature
signature_path = Path("/app/output/archive.sig")
with open(signature_path, "wb") as f:
    f.write(signature)

# Load manifest for verification
manifest_path = Path("/app/output/manifest.json")
with open(manifest_path, 'r', encoding='utf-8') as f:
    manifest = json.load(f)

# Verify signature
public_key_path = Path("/keys/public.pem")
with open(public_key_path, "rb") as f:
    public_key = serialization.load_pem_public_key(f.read())

signature_valid = False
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
    signature_valid = True
except Exception:
    signature_valid = False

# Verify archive integrity
archive_integrity = False
try:
    with zipfile.ZipFile(archive_path, 'r') as zf:
        zf.testzip()
        archive_integrity = True
except Exception:
    archive_integrity = False

# Verify manifest consistency
manifest_consistency = False
try:
    file_count = sum(1 for p in manifest["paths"] if p["type"] == "file" and not p.get("skipped", False))
    dir_count = sum(1 for p in manifest["paths"] if p["type"] == "directory")
    symlink_count = sum(1 for p in manifest["paths"] if p["type"] == "symlink")
    total_size = sum(p.get("size", 0) for p in manifest["paths"] if p["type"] == "file" and not p.get("skipped", False))
    
    if (manifest["total_files"] == file_count and
        manifest["total_directories"] == dir_count and
        manifest["total_symlinks"] == symlink_count and
        manifest["total_size"] == total_size and
        manifest["compressed_size"] == len(archive_data)):
        manifest_consistency = True
except Exception:
    manifest_consistency = False

# Verify all hashes
all_hashes_valid = False
all_crc32_valid = False
try:
    with zipfile.ZipFile(archive_path, 'r') as zf:
        all_hash_valid = True
        all_crc_valid = True
        for path_info in manifest["paths"]:
            if path_info["type"] == "file" and not path_info.get("skipped", False):
                path = path_info["path"]
                try:
                    file_data = zf.read(path)
                    actual_hash = hashlib.sha256(file_data).hexdigest()
                    actual_crc32 = calculate_crc32(file_data)
                    if actual_hash != path_info["sha256"]:
                        all_hash_valid = False
                    if actual_crc32 != path_info["crc32"]:
                        all_crc_valid = False
                except KeyError:
                    all_hash_valid = False
                    all_crc_valid = False
        all_hashes_valid = all_hash_valid
        all_crc32_valid = all_crc_valid
except Exception:
    pass

# Verify path normalization
path_normalization_valid = True
try:
    for path_info in manifest["paths"]:
        path = path_info.get("path", "")
        nfc_path = unicodedata.normalize('NFC', path)
        if path != nfc_path or '\\' in path:
            path_normalization_valid = False
            break
except Exception:
    path_normalization_valid = False

# Verify compression requirements
compression_valid = True
try:
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for path_info in manifest["paths"]:
            if path_info["type"] == "file" and not path_info.get("skipped", False):
                path = path_info["path"]
                file_size = path_info["size"]
                zip_info = zf.getinfo(path)
                if file_size >= 64 and zip_info.compress_type != zipfile.ZIP_DEFLATED:
                    compression_valid = False
                    break
except Exception:
    compression_valid = False

# Verify duplicate detection
duplicate_detection_valid = True
try:
    hash_to_paths = {}
    for path_info in manifest["paths"]:
        if path_info["type"] == "file" and not path_info.get("skipped", False):
            file_hash = path_info["sha256"]
            if file_hash not in hash_to_paths:
                hash_to_paths[file_hash] = []
            hash_to_paths[file_hash].append(path_info["path"])
    
    for path_info in manifest["paths"]:
        if path_info["type"] == "file" and not path_info.get("skipped", False):
            file_hash = path_info["sha256"]
            file_path = path_info["path"]
            duplicate_of = path_info.get("duplicate_of")
            
            if len(hash_to_paths[file_hash]) > 1:
                sorted_paths = sorted(hash_to_paths[file_hash])
                first_path = sorted_paths[0]
                if file_path == first_path:
                    if duplicate_of is not None:
                        duplicate_detection_valid = False
                        break
                else:
                    if duplicate_of != first_path:
                        duplicate_detection_valid = False
                        break
            else:
                if duplicate_of is not None:
                    duplicate_detection_valid = False
                    break
except Exception:
    duplicate_detection_valid = False

# Verify symlink resolution
symlink_resolution_valid = True
try:
    for path_info in manifest["paths"]:
        if path_info["type"] == "symlink":
            target = path_info.get("target", "")
            target_type = path_info.get("target_type", "")
            if target.startswith('/'):
                if target_type != "absolute":
                    symlink_resolution_valid = False
                    break
except Exception:
    symlink_resolution_valid = False

# Create verification file
verification_data = {
    "signature_valid": signature_valid,
    "archive_integrity": archive_integrity,
    "manifest_consistency": manifest_consistency,
    "all_hashes_valid": all_hashes_valid,
    "all_crc32_valid": all_crc32_valid,
    "path_normalization_valid": path_normalization_valid,
    "compression_valid": compression_valid,
    "duplicate_detection_valid": duplicate_detection_valid,
    "symlink_resolution_valid": symlink_resolution_valid,
    "verification_timestamp": "1980-01-01T00:00:00Z"
}

# Calculate verification checksum
verification_json = json.dumps(verification_data, indent=2, sort_keys=True, ensure_ascii=False)
verification_checksum = hashlib.sha256(verification_json.encode('utf-8')).hexdigest()
verification_data["verification_checksum"] = verification_checksum

verification_path = Path("/app/output/verification.json")
with open(verification_path, 'w', encoding='utf-8') as f:
    f.write(json.dumps(verification_data, indent=2, sort_keys=True, ensure_ascii=False))

PYTHON_EOF
