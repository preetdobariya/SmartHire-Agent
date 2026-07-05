# AI Resume Agent - Data Architecture

## Overview

The data architecture has been restructured into two separate vaults:

1. **candidates.json** - Candidate credentials and account information
2. **resumes.json** - Resume content vault (indexed by file hash)

This separation provides:
- ✓ Efficient credential management
- ✓ Prevents duplicate OCR processing (by file hash)
- ✓ Clean separation of concerns
- ✓ Scalable architecture

---

## File Structures

### candidates.json
**Purpose:** Store candidate credentials linked to their job descriptions and resumes

```json
{
  "_schema": {
    "description": "Candidate vault - stores login credentials and links to JD and resume"
  },
  "email@example.com": {
    "password_hash": "$2b$12$...",       // Bcrypt hashed password
    "jd": "Job description full text...", // Candidate's target JD
    "resume_hash": "abc123def456...",     // SHA256 hash linking to resumes.json
    "created_at": "2026-03-26T18:12:46"   // ISO timestamp
  }
}
```

**Key Features:**
- Email is the primary key
- `password_hash` stores bcrypt-hashed passwords (for authentication)
- `jd` stores the full job description for each candidate
- `resume_hash` links to the resume content stored in resumes.json vault
- `resume_hash` can be `null` if no resume is linked yet

### resumes.json
**Purpose:** Permanent vault for resume content. Use file hash as key to prevent duplicate OCR.

```json
{
  "_schema": {
    "description": "Resume vault - indexed by file hash to prevent duplicate OCR"
  },
  "a1b2c3d4e5f6...": {                   // SHA256 hash of PDF file
    "text": "Full extracted text from OCR...",
    "filename": "john_doe_resume.pdf",
    "created_at": "2026-03-26T18:20:00",
    "file_size": 245678,                 // Bytes
    "page_count": 3                      // Number of pages
  }
}
```

**Key Features:**
- File SHA256 hash is the primary key (prevents processing same file twice)
- `text` contains the full OCR-extracted text
- `filename` preserves original filename for reference
- `file_size` and `page_count` store metadata
- Query by hash to retrieve cached resume instantly

---

## Module: data_manager.py

Central module for all data operations.

### Candidate Functions

```python
from data_manager import (
    get_candidate,           # Get candidate by email
    add_candidate,           # Create/update candidate
    update_candidate_resume, # Link resume hash to candidate
    delete_candidate,        # Remove candidate
    load_candidates,         # Load all candidates
)
```

**Example:**
```python
# Get a candidate
candidate = get_candidate("user@example.com")
# Returns: {"password_hash": "...", "jd": "...", "resume_hash": "...", "created_at": "..."}

# Create new candidate
add_candidate(
    email="user@example.com",
    password_hash="$2b$12$...",
    jd="Job description text",
    resume_hash=None
)

# Link a resume to a candidate
update_candidate_resume("user@example.com", "file_hash_abc123")
```

### Resume Vault Functions

```python
from data_manager import (
    get_resume_by_hash,      # Get resume by file hash
    add_resume,              # Add resume to vault
    resume_exists,           # Check if hash already processed
    delete_resume,           # Remove resume from vault
    load_resumes,            # Load all resumes
)
```

**Example:**
```python
from cache import get_file_hash

# Check if we've already extracted this file
file_hash = get_file_hash("resume.pdf")
if resume_exists(file_hash):
    print("Already in vault, skipping OCR")
    resume_data = get_resume_by_hash(file_hash)
else:
    print("New file, processing...")
    text = ocr_function("resume.pdf")
    add_resume(file_hash, text, filename="resume.pdf", file_size=12345)
```

### Migration Functions

```python
from data_manager import (
    migrate_from_passwords_json,  # Migrate old passwords.json
    migrate_from_ocr_cache,       # Migrate old ocr_cache.json
)
```

---

## Updated Modules

### password.py
**Changes:**
- Now uses `data_manager` for storage
- `PASSWORD_FILE` changed from "passwords.json" to "candidates.json"
- `"hashed"` key changed to `"password_hash"`
- All functions updated to use new schema

**Backwards Compatible Functions:**
- `create_password_for_email(email, jd=None)` - Returns dict with `password_hash`
- `authenticate_user(email, password)` - Works with new structure
- `load_passwords()` - Wraps `load_candidates()`
- `get_jd_for_candidate(email)` - Works with new structure

### cache.py
**Changes:**
- Now uses `data_manager.add_resume()` to store OCR results
- `extract_text_with_cache()` automatically stores in vault
- File hash now used to prevent duplicate OCR
- Legacy `load_cache()` and `save_cache()` still work for backwards compatibility

**Key Improvement:**
```python
# Old: Only in-memory cache
text = extract_text_with_cache(file_path, ocr_function)

# New: Automatically stored in resumes.json vault
# Next time same file is processed:
# - File hash is calculated
# - Vault is checked
# - If found, returns cached text immediately (no OCR!)
```

---

## Migration from Old Structure

### Automatic Migration

Run the setup utility to migrate existing data:

```bash
python setup.py --migrate
```

This will:
1. Read all entries from `passwords.json`
2. Convert `"hashed"` → `"password_hash"`
3. Save to `candidates.json`
4. Read all texts from `ocr_cache.json`
5. Store with metadata in `resumes.json`

### Manual Migration

If needed, you can use the migration functions:

```python
from data_manager import migrate_from_passwords_json, migrate_from_ocr_cache

result1 = migrate_from_passwords_json()
print(result1)  # {"status": "success", "migrated_count": 7}

result2 = migrate_from_ocr_cache()
print(result2)  # {"status": "success", "migrated_count": 12}
```

---

## Usage Workflow

### 1. Candidate Registration & Password Creation

```python
from password import create_password_for_email, hash_password

# Create password for new candidate
result = create_password_for_email(
    email="user@example.com",
    jd="Job description..."
)

# Returns:
# {
#     "email": "user@example.com",
#     "password": "Generated_P@ssw0rd",
#     "password_hash": "$2b$12$...",
#     "created_at": "2026-03-27T10:30:00",
#     "jd": "Job description..."
# }
```

### 2. Resume Processing & Storage

```python
from cache import get_file_hash, extract_text_with_cache
from data_manager import update_candidate_resume

# Process resume with automatic caching
text = extract_text_with_cache("resume.pdf", ocr_function)

# Link resume to candidate
file_hash = get_file_hash("resume.pdf")
update_candidate_resume("user@example.com", file_hash)
```

### 3. Resume Retrieval (From Cache)

```python
from cache import get_file_hash
from data_manager import get_resume_by_hash

# Get resume for candidate
candidate = get_candidate("user@example.com")
if candidate["resume_hash"]:
    resume_data = get_resume_by_hash(candidate["resume_hash"])
    text = resume_data["text"]
```

### 4. Authentication

```python
from password import authenticate_user

if authenticate_user("user@example.com", "password"):
    print("Login successful!")
else:
    print("Invalid credentials")
```

---

## Data Schema Validation

### candidates.json Requirements

Each candidate entry **MUST** have:
- ✓ `password_hash` (string, bcrypt format)
- ✓ `jd` (string, can be empty)
- ✓ `resume_hash` (string or null)
- ✓ `created_at` (ISO format timestamp)

### resumes.json Requirements

Each resume entry **MUST** have:
- ✓ `text` (string, OCR extracted content)
- ✓ `filename` (string, original filename)
- ✓ `created_at` (ISO format timestamp)
- ✓ `file_size` (integer, bytes)
- ✓ `page_count` (integer, can be 0 if unknown)

---

## Setup & Testing

### Check Current Status

```bash
python setup.py --status
```

Output:
```
Data Files Status Report
=======================
New Structure (Recommended):
  ✓ candidates.json: EXISTS (7 candidates, 15,234 bytes)
  ✓ resumes.json: EXISTS (12 resumes, 45,678 bytes)

Legacy Files (Can be archived):
  ✗ passwords.json: NOT FOUND
  ✗ ocr_cache.json: NOT FOUND
```

### Run Full Setup

```bash
python setup.py --all
```

Shows status, schema, and usage examples.

---

## Archives & Cleanup

After successful migration, you can archive old files:

```bash
# Backup old files
mv passwords.json passwords.json.backup.2026-03-27
mv ocr_cache.json ocr_cache.json.backup.2026-03-27

# Or delete if confident
rm passwords.json ocr_cache.json
```

---

## Benefits of New Structure

| Aspect | Old | New |
|--------|-----|-----|
| **Credential Storage** | Mixed with data | Clean separation in candidates.json |
| **Resume Caching** | Simple dict (ocr_cache.json) | Structured vault with metadata |
| **Duplicate OCR** | Possible (no tracking) | Prevented (file hash key) |
| **Scalability** | Limited | Better organized |
| **Metadata** | None | Filename, size, pagecount tracked |
| **Resume Linking** | Manual | Automated via resume_hash |
| **Data Integrity** | Basic | Schema validation in place |

---

## Troubleshooting

### Import Errors

If you get `ModuleNotFoundError: No module named 'data_manager'`:
- Make sure `data_manager.py` is in the same directory as your code
- Update imports in your files

### Migration Errors

If migration fails:
1. Check file permissions on `passwords.json` and `ocr_cache.json`
2. Verify JSON format is valid
3. Run with verbose output for debugging

### Data Inconsistencies

If a candidate has `resume_hash` but resume doesn't exist in vault:
1. The resume file was deleted but reference remains
2. Reprocess the resume to recreate it in vault
3. Or set `resume_hash` to `null` to clear the reference

---

## API Reference

See `data_manager.py` for complete docstrings of all functions.

---

**Last Updated:** 2026-03-27
