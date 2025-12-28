# System Setup Documentation

## Fresh Machine → Working System

### Overview

This document provides step-by-step instructions for setting up the Snorkel Terminal-Bench Tasks system from scratch on a new machine. The setup process includes installing dependencies, configuring the environment, and verifying the installation.

## Prerequisites

### System Requirements 

**Operating System**: One of the following supported OS:
- **Linux**: Ubuntu 20.04+ (primary development platform)
- **macOS**: macOS 12.0+ (tested and supported)  
- **Windows**: Windows 10+ with WSL2 (experimental, not officially supported)

**Hardware Requirements**:
- **RAM**: Minimum 4GB, Recommended 8GB+
- **Disk Space**: Minimum 2GB free space for dependencies and Docker images
- **CPU**: Multi-core processor recommended for parallel validation

**Network Requirements**:
- Internet connection for package downloads
- Access to GitHub for repository cloning
- Docker Hub access for base image pulls

### Software Dependencies

**Required Software**:
1. **Git** (version 2.0+)
2. **Docker** (latest stable version)
3. **Python** (3.12-3.13 range)
4. **UV Package Manager**

## Step-by-Step Installation

### Step 1: Install Git

**Ubuntu/Debian**:
```bash
sudo apt update
sudo apt install git
```

**macOS** (using Homebrew):
```bash
brew install git
```

**Verification**:
```bash
git --version
# Should output: git version 2.x.x
```

### Step 2: Install Docker

**Ubuntu/Debian**:
```bash
# Install Docker Engine
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker
```

**macOS**:
```bash
# Install Docker Desktop from official website
# https://www.docker.com/products/docker-desktop/
```

**Verification**:
```bash
docker --version
docker run hello-world
```

**Important**: Log out and back in after adding to docker group for changes to take effect.

### Step 3: Install Python

**Option A: System Python** (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv
```

**Option B: Python.org** (All platforms)
```bash
# Download from https://www.python.org/downloads/
# Install Python 3.12 or 3.13

# Verify installation
python3 --version
# Should output: Python 3.12.x or Python 3.13.x
```

**Option C: pyenv** (Advanced users)
```bash
# Install pyenv
curl https://pyenv.run | bash

# Install Python 3.12
pyenv install 3.12.0
pyenv global 3.12.0

# Verify installation
python --version
```

### Step 4: Install UV Package Manager

**Recommended Installation**:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Alternative Installation Methods**:

**Using pip**:
```bash
pip install uv
```

**Using Homebrew** (macOS):
```bash
brew install uv
```

**Verification**:
```bash
uv --version
# Should output: uv x.x.x
```

**Post-Installation Setup**:
```bash
# Add UV to PATH if not automatically added
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc

# Verify UV is accessible
uv --version
```

### Step 5: Clone Repository

```bash
# Clone the repository
git clone git@github.com:snorkel-ai/snorkel-tb-tasks.git
cd snorkel-tb-tasks

# Verify directory structure
ls -la
# Should show: src/, docs/, tasks/, template-task/, etc.
```

### Step 6: Install Project Dependencies

```bash
# Install project dependencies using UV
uv sync

# Alternative: Install only runtime dependencies
uv sync --no-dev

# Verify installation
uv pip list | grep -E "(typer|terminal-bench|harbor)"
```

**Expected Output**:
```
typer        x.x.x
terminal-bench 0.2.18
harbor      x.x.x
```

### Step 7: Verify Installation

**Test CLI Access**:
```bash
# Test main CLI
uv run snorkel-tb-tasks --help

# Test shorthand CLI
uv run stb --help

# Expected output: Typer help text with available commands
```

**Test Task Creation Command**:
```bash
# Test task creation help
uv run stb tasks create --help

# Expected output: Help text for task creation command
```

**Test Template Validation**:
```bash
# Verify template directory exists
ls -la template-task/

# Expected output:
# Dockerfile  docker-compose.yaml  run-tests.sh  solution.sh  solution.yaml  tests/
```

## Common Setup Failures and Fixes

### Installation Issues

#### Issue: UV Installation Fails
**Symptoms**: `curl: command not found` or network errors
**Solution**:
```bash
# Install curl first
sudo apt install curl  # Ubuntu/Debian
brew install curl      # macOS

# Retry UV installation
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### Issue: Python Version Not Supported
**Symptoms**: "Python version not supported" errors
**Solution**:
```bash
# Check current Python version
python3 --version

# Install supported Python version
# For Ubuntu/Debian
sudo apt update
sudo apt install python3.12 python3.12-venv

# For macOS with Homebrew
brew install python@3.12

# Set as default
update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.12 1
```

#### Issue: Docker Permission Denied
**Symptoms**: "Cannot connect to the Docker daemon" 
**Solution**:
```bash
# Check if user is in docker group
groups $USER

# Add user to docker group
sudo usermod -aG docker $USER

# Log out and back in, or use
newgrp docker

# Verify Docker access
docker run hello-world
```

#### Issue: Repository Clone Fails
**Symptoms**: "Permission denied (publickey)" or network errors
**Solution**:
```bash
# Check SSH keys
ls -la ~/.ssh/

# Generate SSH key if missing
ssh-keygen -t ed25519 -C "your-email@example.com"

# Add SSH key to GitHub
cat ~/.ssh/id_ed25519.pub
# Copy output and add to GitHub Settings > SSH and GPG keys

# Test SSH connection
ssh -T git@github.com

# Retry repository clone
git clone git@github.com:snorkel-ai/snorkel-tb-tasks.git
```

### Runtime Issues

#### Issue: CLI Commands Not Found
**Symptoms**: "command not found" for stb or snorkel-tb-tasks
**Solution**:
```bash
# Verify UV environment is active
uv run python -c "import snorkel_tb_tasks; print('OK')"

# Reinstall dependencies
uv sync --reinstall

# Test direct module execution
python -m snorkel_tb_tasks.main --help
```

#### Issue: Template Directory Missing
**Symptoms**: "Template directory does not exist" error
**Solution**:
```bash
# Verify template-task directory exists
ls -la template-task/

# Check directory permissions
ls -ld template-task/

# If missing, re-clone repository
git pull origin main
```

#### Issue: Harbor Migration Fails
**Symptoms**: "Error creating task in Harbor" during task creation
**Solution**:
```bash
# Check Harbor dependency
uv run python -c "import harbor; print('OK')"

# Verify network connectivity
curl -I https://github.com/laude-institute/harbor.git

# Manual task creation (skip Harbor migration)
# Use interactive wizard and handle migration separately
```

### Permission Issues

#### Issue: Insufficient File Permissions
**Symptoms**: "Permission denied" during file operations
**Solution**:
```bash
# Fix ownership of project directory
sudo chown -R $USER:$USER /path/to/snorkel-tb-tasks

# Fix directory permissions
chmod -R 755 /path/to/snorkel-tb-tasks

# Check specific file permissions
ls -la tasks/
```

#### Issue: Wizard Config Directory Access
**Symptoms**: "Cannot create wizard configuration" 
**Solution**:
```bash
# Create config directory manually
mkdir -p ~/.cache/terminal-bench

# Fix permissions
chmod 755 ~/.cache/terminal-bench

# Verify access
touch ~/.cache/terminal-bench/test.txt
rm ~/.cache/terminal-bench/test.txt
```

## Environment Configuration

### UV Environment Setup

**Project Environment**:
```bash
# Activate project environment
source .venv/bin/activate

# Install additional dependencies if needed
uv add package-name

# Deactivate when done
deactivate
```

**Global UV Setup**:
```bash
# Set UV to use Python 3.12 by default
echo 'export UV_PYTHON=3.12' >> ~/.bashrc

# Configure UV cache directory
echo 'export UV_CACHE_DIR=~/.cache/uv' >> ~/.bashrc
source ~/.bashrc
```

### Docker Configuration

**Docker Daemon**:
```bash
# Start Docker daemon (Ubuntu/Debian)
sudo systemctl start docker
sudo systemctl enable docker

# Check Docker status
sudo systemctl status docker

# Restart if needed
sudo systemctl restart docker
```

**Docker Permissions**:
```bash
# Verify docker group membership
getent group docker

# Add user to docker group (if not already done)
sudo usermod -aG docker $USER

# Apply group changes (requires new login)
newgrp docker
```

### Git Configuration

**Basic Git Setup**:
```bash
# Configure user information
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# Set default branch name
git config --global init.defaultBranch main

# Configure line ending handling
git config --global core.autocrlf input  # macOS/Linux
git config --global core.autocrlf true   # Windows
```

**SSH Configuration** (if using SSH for Git):
```bash
# Create SSH config file
mkdir -p ~/.ssh
touch ~/.ssh/config

# Add GitHub SSH configuration
echo "Host github.com" >> ~/.ssh/config
echo "    HostName github.com" >> ~/.ssh/config
echo "    User git" >> ~/.ssh/config
echo "    IdentityFile ~/.ssh/id_ed25519" >> ~/.ssh/config

# Set proper permissions
chmod 600 ~/.ssh/config
chmod 600 ~/.ssh/id_ed25519
```

## Verification Steps After Setup

### Basic Functionality Tests

**Test 1: CLI Access**
```bash
# Test main CLI entry points
uv run snorkel-tb-tasks --help
uv run stb --help

# Expected: No errors, help text displayed
```

**Test 2: Task Creation Help**
```bash
# Test task creation command access
uv run stb tasks create --help

# Expected: Detailed help for task creation parameters
```

**Test 3: Template Directory**
```bash
# Verify template structure
ls -la template-task/
find template-task/ -type f

# Expected: All template files present
```

**Test 4: Dependencies**
```bash
# Check key dependencies
uv run python -c "import typer, terminal_bench, harbor; print('All dependencies OK')"

# Expected: No import errors
```

**Test 5: Create Test Task** (Optional)
```bash
# Create a simple test task
uv run stb tasks create test-task \
    --instruction "Create a test file" \
    --category "software-engineering" \
    --difficulty "easy"

# Expected: Task created successfully
```

### Integration Tests

**Test 6: Validation Scripts**
```bash
# Run field validation
./scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml

# Expected: No validation errors
```

**Test 7: Harbor Migration** (if applicable)
```bash
# Test Harbor integration
uv run python -c "
from harbor.cli.tasks import migrate
print('Harbor migration available')
"

# Expected: No import errors
```

**Test 8: Docker Integration**
```bash
# Test Docker access from within project context
docker run --rm python:3.13 echo "Docker integration OK"

# Expected: Command executes successfully
```

### Performance Verification

**Test 9: Task Creation Speed**
```bash
# Time a simple task creation
time uv run stb tasks create quick-test \
    --instruction "Quick test task" \
    --category "software-engineering" \
    --difficulty "easy"

# Expected: Completes within reasonable time (< 30 seconds)
```

**Test 10: Validation Speed**
```bash
# Time validation of existing tasks
time ./scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml

# Expected: Fast execution (< 5 seconds)
```

## Troubleshooting Guide

### Installation Problems

**Problem**: UV installation succeeds but command not found
**Solution**:
```bash
# Check if UV was installed to ~/.local/bin
ls -la ~/.local/bin/uv

# Add to PATH if missing
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc

# Verify installation
which uv
uv --version
```

**Problem**: Python packages install but imports fail
**Solution**:
```bash
# Check UV environment
uv run python -c "import sys; print(sys.path)"

# Reinstall dependencies
uv sync --reinstall

# Verify package installation
uv pip list
```

**Problem**: Git repository clone fails with network error
**Solution**:
```bash
# Test network connectivity
curl -I https://github.com

# Try HTTPS instead of SSH
git clone https://github.com/snorkel-ai/snorkel-tb-tasks.git

# Or use GitHub CLI
gh repo clone snorkel-ai/snorkel-tb-tasks
```

### Runtime Problems

**Problem**: Task creation wizard fails to start
**Solution**:
```bash
# Check wizard configuration directory
ls -la ~/.cache/terminal-bench/

# Create directory if missing
mkdir -p ~/.cache/terminal-bench

# Check template directory
ls -la template-task/

# Run with verbose output
uv run stb tasks create --help
```

**Problem**: Harbor migration fails but local task created
**Solution**:
```bash
# Check Harbor installation
uv run python -c "import harbor; print(harbor.__version__)"

# Verify task was created locally
ls -la tasks/

# Manual migration
uv run python -c "
from harbor.cli.tasks import migrate
from pathlib import Path
migrate(input_path=Path('tasks/test'), output_path=Path('harbor_tasks'))
"
```

**Problem**: Validation scripts fail with permission errors
**Solution**:
```bash
# Make scripts executable
chmod +x scripts_bash/*.sh

# Check script permissions
ls -la scripts_bash/

# Run with explicit interpreter
bash scripts_bash/validate-task-fields.sh tasks/hello-world/task.yaml
```

### Environment-Specific Issues

**macOS Issues**:
```bash
# Install missing dependencies via Homebrew
brew install git docker

# Handle macOS permissions
sudo xattr -dr com.apple.quarantine /Applications/Docker.app

# Configure Python for macOS
export PATH="/usr/local/opt/python/libexec/bin:$PATH"
```

**Ubuntu/Debian Issues**:
```bash
# Install system dependencies
sudo apt update
sudo apt install build-essential python3-dev python3-pip

# Handle Docker installation
sudo apt install docker.io docker-compose
sudo systemctl start docker

# Add user to groups
sudo usermod -aG docker $USER
sudo usermod -aG sudo $USER
```

**WSL2/Windows Issues**:
```bash
# Install dependencies in WSL2
sudo apt update
sudo apt install git python3 python3-pip curl

# Configure Windows Docker Desktop for WSL2
# Enable WSL integration in Docker Desktop settings

# Test Docker from WSL2
docker run hello-world
```

## Next Steps

After successful installation and verification:

1. **Read the Annotated Task Guide**: Review `annotated_tasks/vim-golf/README.md` for detailed examples
2. **Create Your First Task**: Use the interactive wizard to create a test task
3. **Explore the Documentation**: Read the complete documentation set in `/docs/`
4. **Review the Examples**: Study existing tasks in `tasks/`, `harbor_tasks/`, and `annotated_tasks/`
5. **Set Up Development Environment**: Configure your preferred editor/IDE for Python development

For advanced usage and development, refer to:
- `docs/architecture.md` - System architecture details
- `docs/workflow.md` - Complete workflow documentation  
- `docs/commands.md` - CLI command reference
- `docs/testing.md` - Testing and validation procedures

This setup guide ensures a smooth installation and configuration process, with comprehensive troubleshooting support for common issues.
