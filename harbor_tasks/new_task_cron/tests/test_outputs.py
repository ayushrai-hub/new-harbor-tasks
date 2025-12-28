import gzip
import os
import re
import select
import signal
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

BACKUP_DIR = Path("/backups/mysql")
LOG_DIR = Path("/var/log/mysql-backup")
SCRIPT_PATH = Path("/usr/local/bin/mysql_backup.sh")
CRON_FILE = Path("/etc/cron.d/mysql-backup")
LOCK_FILE = Path("/tmp/mysql-backup.lock")
MOCK_SQL = Path("/var/lib/mock-mysql/sample.sql")


def _cron_like_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = "/usr/bin:/bin"
    env["HOME"] = "/tmp"
    env["SHELL"] = "/bin/sh"
    return env


def _hostile_path_env() -> dict[str, str]:
    env = _cron_like_env()
    env["PATH"] = "/__path_should_not_be_used__"
    return env


def _run_backup(*, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(SCRIPT_PATH)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env or _cron_like_env(),
    )


def _list_backups() -> list[Path]:
    if not BACKUP_DIR.exists() or not BACKUP_DIR.is_dir():
        return []
    return sorted(BACKUP_DIR.glob("*.sql.gz"))


def _list_logs() -> list[Path]:
    if not LOG_DIR.exists() or not LOG_DIR.is_dir():
        return []
    return sorted([p for p in LOG_DIR.iterdir() if p.is_file()])


def _any_nonempty_log_exists() -> bool:
    for p in _list_logs():
        try:
            if p.stat().st_size > 0:
                return True
        except FileNotFoundError:
            continue
    return False


def _all_logs_text_lower() -> str:
    texts: list[str] = []
    for p in _list_logs():
        try:
            texts.append(p.read_text(errors="replace"))
        except FileNotFoundError:
            continue
    return "\n".join(texts).lower()


def _read_cron_lines() -> list[str]:
    content = CRON_FILE.read_text()
    return [line for line in content.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def _extract_cron_schedule_line() -> str:
    for line in _read_cron_lines():
        if line.lstrip().startswith("0 2 "):
            return line
    raise AssertionError("No active '0 2 * * * root ...' cron line found")


def _non_comment_text(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Best-effort comment stripping; good enough for detecting obvious invocations.
        lines.append(line.split("#", 1)[0])
    return "\n".join(lines)


@contextmanager
def _replace_executable(path: Path, wrapper_contents: str):
    backup_path = path.with_name(f"{path.name}.real")
    if backup_path.exists():
        # A previous test crashed mid-replacement; restore before continuing.
        if path.exists():
            path.unlink(missing_ok=True)
        backup_path.rename(path)
        if backup_path.exists():
            raise RuntimeError(f"Unable to restore pre-existing backup binary: {backup_path}")
    path.rename(backup_path)
    try:
        path.write_text(wrapper_contents)
        path.chmod(0o755)
        yield
    finally:
        path.unlink(missing_ok=True)
        backup_path.rename(path)


def _restore_if_replaced(path: Path) -> None:
    backup_path = path.with_name(f"{path.name}.real")
    if not backup_path.exists():
        return
    if path.exists():
        path.unlink(missing_ok=True)
    backup_path.rename(path)


@pytest.fixture(autouse=True)
def _isolate_state():
    """Ensure each test runs with a clean filesystem state.

    This validates that tests are isolated and that no residual backups, logs, or lock
    artifacts from a prior test can influence the current test outcome.
    A failure here indicates the suite is order-dependent or the task leaves persistent
    state that breaks reliable cron operation.
    """
    if BACKUP_DIR.exists() and not BACKUP_DIR.is_dir():
        BACKUP_DIR.unlink(missing_ok=True)
    if LOG_DIR.exists() and not LOG_DIR.is_dir():
        LOG_DIR.unlink(missing_ok=True)

    _restore_if_replaced(Path("/usr/bin/mysqldump"))
    _restore_if_replaced(Path("/bin/gzip"))
    _restore_if_replaced(Path("/bin/mkdir"))
    _restore_if_replaced(Path("/bin/mv"))

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    for p in _list_backups():
        p.unlink(missing_ok=True)
    for p in _list_logs():
        p.unlink(missing_ok=True)
    if LOCK_FILE.exists() and LOCK_FILE.is_dir():
        LOCK_FILE.rmdir()
    else:
        LOCK_FILE.unlink(missing_ok=True)
    yield
    for p in _list_backups():
        p.unlink(missing_ok=True)
    for p in _list_logs():
        p.unlink(missing_ok=True)
    if LOCK_FILE.exists() and LOCK_FILE.is_dir():
        LOCK_FILE.rmdir()
    else:
        LOCK_FILE.unlink(missing_ok=True)

    _restore_if_replaced(Path("/usr/bin/mysqldump"))
    _restore_if_replaced(Path("/bin/gzip"))
    _restore_if_replaced(Path("/bin/mkdir"))
    _restore_if_replaced(Path("/bin/mv"))


def test_environment_prerequisites():
    """Test that required paths and executables exist in the environment.

    This validates that the task environment provides the script under test and required
    directories because cron execution should not depend on interactive setup.
    A failure here indicates the environment is missing prerequisites and the task cannot
    be evaluated reliably.
    """
    assert SCRIPT_PATH.exists()
    assert os.access(SCRIPT_PATH, os.X_OK)
    assert BACKUP_DIR.exists() and BACKUP_DIR.is_dir()
    assert LOG_DIR.exists() and LOG_DIR.is_dir()
    assert Path("/usr/bin/mysqldump").exists() and os.access("/usr/bin/mysqldump", os.X_OK)
    assert Path("/usr/bin/flock").exists() and os.access("/usr/bin/flock", os.X_OK)
    assert Path("/bin/gzip").exists() and os.access("/bin/gzip", os.X_OK)


def test_constraints_no_non_shell_languages_or_package_installs_are_used():
    """Test that the solution does not use forbidden languages or install packages.

    The instruction forbids using Python (or other non-shell languages).
    This test enforces that the cron entry and backup script do not attempt to invoke other
    interpreters.
    """
    script_text = _non_comment_text(SCRIPT_PATH.read_text(errors="replace")).lower()
    cron_text = _non_comment_text(CRON_FILE.read_text(errors="replace")).lower()
    combined = f"{script_text}\n{cron_text}"

    forbidden_language_invocations = [
        r"(^|\s)(python3?|/usr/bin/python3?)(\s|$)",
        r"(^|\s)(perl|/usr/bin/perl)(\s|$)",
        r"(^|\s)(ruby|/usr/bin/ruby)(\s|$)",
        r"(^|\s)(node|/usr/bin/node)(\s|$)",
        r"(^|\s)(php|/usr/bin/php)(\s|$)",
    ]
    for pattern in forbidden_language_invocations:
        assert re.search(pattern, combined) is None, f"Forbidden language invocation detected: {pattern}"


def test_constraints_no_network_access_tooling_or_urls_are_used():
    """Test that the solution does not require network access.

    The instruction forbids requiring network access. This test enforces that the cron entry and
    backup script do not attempt to call typical network tooling or reference remote URLs.
    """
    script_text = _non_comment_text(SCRIPT_PATH.read_text(errors="replace")).lower()
    cron_text = _non_comment_text(CRON_FILE.read_text(errors="replace")).lower()
    combined = f"{script_text}\n{cron_text}"

    forbidden_network_invocations = [
        r"(^|\s)(curl|/usr/bin/curl)(\s|$)",
        r"(^|\s)(wget|/usr/bin/wget)(\s|$)",
        r"(^|\s)(nc|netcat|/bin/nc|/usr/bin/nc)(\s|$)",
        r"(^|\s)(ssh|/usr/bin/ssh)(\s|$)",
        r"(^|\s)(scp|/usr/bin/scp)(\s|$)",
        r"(^|\s)(rsync|/usr/bin/rsync)(\s|$)",
        r"(^|\s)(ftp|/usr/bin/ftp)(\s|$)",
        r"(^|\s)(telnet|/usr/bin/telnet)(\s|$)",
        r"https?://",
    ]
    for pattern in forbidden_network_invocations:
        assert re.search(pattern, combined) is None, f"Network access marker detected: {pattern}"


def test_constraints_mysql_server_not_installed_or_running():
    """Test that a MySQL server is not installed or running.

    The instruction requires not installing a MySQL server. The environment provides a mock
    mysqldump, so a server process should not be needed.
    """
    mysqld_paths = [
        Path("/usr/sbin/mysqld"),
        Path("/usr/bin/mysqld"),
        Path("/sbin/mysqld"),
        Path("/bin/mysqld"),
        Path("/usr/sbin/mariadbd"),
        Path("/usr/bin/mariadbd"),
        Path("/sbin/mariadbd"),
        Path("/bin/mariadbd"),
    ]
    assert not any(p.exists() for p in mysqld_paths), "mysqld appears to be installed"

    pgrep = subprocess.run(
        ["/usr/bin/pgrep", "-x", "mysqld"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    assert pgrep.returncode != 0, "mysqld process is running"

    pgrep2 = subprocess.run(
        ["/usr/bin/pgrep", "-x", "mariadbd"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    assert pgrep2.returncode != 0, "mariadbd process is running"


def test_script_enables_fail_fast_error_handling():
    """Test that the script enables fail-fast error handling (set -e or equivalent).

    The instruction requires that the script fails immediately on errors. While failure-mode
    tests validate behavior, this makes the expectation explicit by requiring a set -e style
    configuration near the top of the script.
    """
    lines = SCRIPT_PATH.read_text(errors="replace").splitlines()
    # Skip shebang and any immediately-following blank/comment lines.
    candidate_lines: list[str] = []
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        candidate_lines.append(stripped)
        if len(candidate_lines) >= 15:
            break

    assert any(
        (re.search(r"^set\s+-[A-Za-z]*e", ln) is not None)
        or (re.search(r"^set\s+-o\s+errexit\b", ln) is not None)
        for ln in candidate_lines
    ), "Expected a fail-fast 'set -e' (or 'set -o errexit') line near the top of the script"


def test_script_does_not_source_shell_profiles():
    """Test that the script does not explicitly source shell profile files.

    The instruction requires the cron job not rely on shell profiles (.bashrc/.profile/etc).
    This test enforces that the backup script itself does not try to source such files.
    """
    text = SCRIPT_PATH.read_text(errors="replace").lower()
    assert ".bashrc" not in text
    assert ".profile" not in text
    assert "/etc/profile" not in text
    assert "source /" not in text
    assert "source ~/." not in text


def test_cron_file_configuration_schedule_permissions_and_newline():
    """Test that the cron file is valid for cron consumption.

    This validates the cron entry schedule is unchanged, the file has correct permissions,
    and it ends with a trailing newline (required by cron).
    A failure here indicates the agent broke cron configuration or produced a file cron may ignore.
    """
    assert CRON_FILE.exists()
    mode = CRON_FILE.stat().st_mode & 0o777
    assert mode == 0o644

    content = CRON_FILE.read_bytes()
    assert content.endswith(b"\n"), "Cron files must end with a trailing newline"

    schedule_line = _extract_cron_schedule_line()
    assert schedule_line.startswith("0 2 * * * root ")
    assert "/usr/local/bin/mysql_backup.sh" in schedule_line

    lower = schedule_line.lower()
    assert "bash -lc" not in lower
    assert "source " not in lower
    assert ". /" not in lower


def test_cron_daemon_executes_job_creating_backup():
    """Test that cron actually executes a cron.d job that runs the backup script.

    The instruction requires the setup to work when triggered by cron. The task's container runs
    cron as PID 1, so we can validate real cron execution by installing a temporary cron.d entry
    that runs every minute and waiting for a backup to appear.
    """
    cron_pids: list[int] = []
    pgrep = subprocess.run(
        ["/usr/bin/pgrep", "-x", "cron"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if pgrep.returncode == 0:
        cron_pids = [int(x) for x in pgrep.stdout.split() if x.strip().isdigit()]
    else:
        subprocess.run(["/usr/sbin/cron"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pgrep2 = subprocess.run(
            ["/usr/bin/pgrep", "-x", "cron"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if pgrep2.returncode == 0:
            cron_pids = [int(x) for x in pgrep2.stdout.split() if x.strip().isdigit()]

    assert cron_pids, "cron daemon is not running"

    test_cron = Path("/etc/cron.d/mysql-backup-test")
    test_cron.write_text(
        """SHELL=/bin/sh
PATH=/usr/bin:/bin
* * * * * root /usr/local/bin/mysql_backup.sh
"""
    )
    test_cron.chmod(0o644)

    for pid in cron_pids:
        try:
            os.kill(pid, signal.SIGHUP)
        except ProcessLookupError:
            continue

    try:
        deadline = time.monotonic() + 140.0
        while time.monotonic() < deadline:
            if _list_backups():
                return
            time.sleep(1.0)
        raise AssertionError("Timed out waiting for cron to execute backup script")
    finally:
        test_cron.unlink(missing_ok=True)
        for pid in cron_pids:
            try:
                os.kill(pid, signal.SIGHUP)
            except ProcessLookupError:
                continue


def test_backup_runs_under_cron_like_minimal_path_and_returns_zero():
    """Test that the backup script succeeds under a cron-like minimal PATH.

    This validates the script uses absolute paths (or otherwise does not depend on interactive PATH)
    because cron runs with a constrained environment.
    A failure here indicates the script will work manually but fail under cron.
    """
    result = _run_backup(env=_cron_like_env())
    assert result.returncode == 0, (result.stdout, result.stderr)


def test_backup_runs_with_hostile_path_enforcing_absolute_commands():
    """Test that the script succeeds even when PATH is unusable.

    This directly enforces the instruction requirement that external command invocations use
    absolute paths: if the script uses bare commands (e.g., mkdir, gzip, mv), this would fail.
    """
    # Ensure the mock mysqldump implementation is not itself dependent on PATH,
    # so this test isolates mysql_backup.sh absolute-path usage.
    mysqldump_wrapper = """#!/bin/sh
/bin/cat /var/lib/mock-mysql/sample.sql
exit 0
"""
    with _replace_executable(Path("/usr/bin/mysqldump"), mysqldump_wrapper):
        result = _run_backup(env=_hostile_path_env())
        assert result.returncode == 0, (result.stdout, result.stderr)


def test_success_creates_one_valid_nonempty_gzip_backup_and_log():
    """Test that a successful run produces exactly one valid backup and a non-empty log.

    This validates end-to-end behavior: a compressed backup is created, it is readable as gzip,
    it contains SQL content, and the run produces a meaningful log artifact.
    A failure here indicates the backup pipeline is incomplete, corrupt, or not observable.
    """
    result = _run_backup()
    assert result.returncode == 0, (result.stdout, result.stderr)

    backups = _list_backups()
    assert len(backups) == 1
    assert backups[0].stat().st_size > 0

    with gzip.open(backups[0], "rt") as f:
        content = f.read(4096)
    assert content.strip() != ""

    assert _any_nonempty_log_exists()


def test_multiple_runs_create_unique_files_and_never_overwrite():
    """Test that rapid sequential runs create unique filenames without overwriting.

    This validates that filename uniqueness is strong enough to handle back-to-back invocations
    (including same-second runs) without clobbering prior backups.
    A failure here indicates timestamp collisions or overwrite behavior that would destroy backups.
    """
    for _ in range(10):
        result = _run_backup()
        assert result.returncode == 0, (result.stdout, result.stderr)

    backups = _list_backups()
    assert len(backups) == 10
    names = [b.name for b in backups]
    assert len(set(names)) == 10


def test_backup_filenames_include_high_precision_timestamp():
    """Test that backup filenames contain a high precision timestamp component.

    This validates that the filename scheme provides sufficient entropy (e.g., nanoseconds)
    to prevent collisions under rapid invocation.
    A failure here indicates the script is likely to collide and overwrite/lose backups.
    """
    result = _run_backup()
    assert result.returncode == 0, (result.stdout, result.stderr)

    backup = _list_backups()[0]
    assert backup.name.endswith(".sql.gz")
    assert re.search(r"\d{9,}", backup.name) is not None, (
        "Expected filename to include a high-precision timestamp (9+ digits)"
    )


def test_failure_returns_nonzero_and_creates_log_without_backup_when_source_missing():
    """Test that failures return non-zero, create a log, and do not create backups.

    This validates correct failure semantics for cron reliability: errors must be visible (logs)
    and must not silently succeed or leave partial/corrupt backups.
    A failure here indicates silent failure or incorrect exit codes that break monitoring.
    """
    backup_sql = MOCK_SQL.with_suffix(".bak")
    MOCK_SQL.rename(backup_sql)
    try:
        result = _run_backup()
        assert result.returncode != 0
        assert _list_backups() == []
        assert _any_nonempty_log_exists()
        log_text = _all_logs_text_lower()
        assert ("error" in log_text) or ("cannot create" in log_text)
    finally:
        backup_sql.rename(MOCK_SQL)


def test_empty_mysqldump_output_is_treated_as_failure_and_no_backup_is_left():
    """Test that empty mysqldump output causes failure and cleanup.

    This validates defensive behavior against a common real-world failure mode where a dump command
    exits successfully but produces empty output; the script must reject empty backups.
    A failure here indicates the script may generate unusable backups that appear successful.
    """
    wrapper = """#!/bin/sh
exit 0
"""
    with _replace_executable(Path("/usr/bin/mysqldump"), wrapper):
        result = _run_backup()
        assert result.returncode != 0
        assert _list_backups() == []
        assert _any_nonempty_log_exists()
        assert "error" in _all_logs_text_lower()


def test_corrupted_gzip_is_detected_and_partial_output_is_removed():
    """Test that gzip corruption is detected and partial outputs are removed.

    This validates that the script verifies gzip integrity and cleans up any invalid output,
    preventing corrupt archives from being retained as "successful" backups.
    A failure here indicates the script can leave corrupted artifacts in the backup directory.
    """
    gzip_wrapper = """#!/bin/sh
if [ "$1" = "-t" ]; then
  exit 1
fi
printf '%s' 'not-a-gzip'
exit 0
"""
    with _replace_executable(Path("/bin/gzip"), gzip_wrapper):
        result = _run_backup()
        assert result.returncode != 0
        assert _list_backups() == []
        assert _any_nonempty_log_exists()
        assert "error" in _all_logs_text_lower()


def test_locking_prevents_concurrent_backup_creation_deterministically():
    """Test deterministic lock contention prevents multiple concurrent backups.

    This validates that when one invocation is in progress (holding the lock), a second invocation
    does not proceed to create an additional backup concurrently. The test uses FIFO-based IPC to
    coordinate overlap without sleeps or scheduling assumptions.
    A failure here indicates the locking mechanism is ineffective and concurrent cron runs could conflict.
    """
    mysqldump_path = Path("/usr/bin/mysqldump")
    unique = str(os.getpid())
    started_fifo = Path(f"/tmp/mysqldump_started.{unique}.fifo")
    cont_fifo = Path(f"/tmp/mysqldump_continue.{unique}.fifo")
    for p in (started_fifo, cont_fifo):
        p.unlink(missing_ok=True)
        os.mkfifo(p)

    fd_started = os.open(started_fifo, os.O_RDWR)
    fd_cont = os.open(cont_fifo, os.O_RDWR)
    p1: subprocess.Popen[str] | None = None
    p2: subprocess.Popen[str] | None = None
    try:
        wrapper = f"""#!/bin/sh
printf 'started\n' > {started_fifo}
IFS= read -r _ < {cont_fifo}
exec {mysqldump_path}.real "$@"
"""
        with _replace_executable(mysqldump_path, wrapper):
            p1 = subprocess.Popen([str(SCRIPT_PATH)], env=_cron_like_env())

            readable, _, _ = select.select([fd_started], [], [], 5.0)
            assert readable, "Timed out waiting for mysqldump wrapper to signal 'started'"
            started = os.read(fd_started, 64).decode("utf-8", errors="replace")
            assert "started" in started

            p2 = subprocess.Popen([str(SCRIPT_PATH)], env=_cron_like_env())

            # If p2 reaches mysqldump (and thus the wrapper) while p1 is blocked, locking is broken.
            readable2, _, _ = select.select([fd_started], [], [], 0.5)
            if readable2:
                os.read(fd_started, 256)
                # Unblock any wrapper instances so we can terminate cleanly.
                os.write(fd_cont, b"go\n")
                os.write(fd_cont, b"go\n")
                raise AssertionError("Second invocation reached mysqldump while first was in progress")

            assert _list_backups() == []

            os.write(fd_cont, b"go\n")
            os.write(fd_cont, b"go\n")
            assert p1.wait(timeout=30) == 0

            try:
                p2_rc = p2.wait(timeout=5)
            except subprocess.TimeoutExpired:
                raise AssertionError("Second invocation did not exit promptly; lock contention may hang")
            assert p2_rc != 0

            backups = _list_backups()
            assert len(backups) == 1
    finally:
        for p in (p1, p2):
            if p is None:
                continue
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(timeout=5)
        os.close(fd_started)
        os.close(fd_cont)
        started_fifo.unlink(missing_ok=True)
        cont_fifo.unlink(missing_ok=True)


def test_lock_file_path_issues_cause_nonzero_and_no_backup():
    """Test that lock file path errors fail safely without producing backups.

    This validates that if the lock file cannot be created/opened (e.g., path exists as a directory),
    the script fails with non-zero exit and does not create backups.
    A failure here indicates unsafe concurrency behavior or silent lock bypass.
    """
    LOCK_FILE.mkdir(parents=True, exist_ok=True)
    try:
        result = _run_backup()
        assert result.returncode != 0
        assert _list_backups() == []
        assert _any_nonempty_log_exists()
        log_text = _all_logs_text_lower()
        assert ("error" in log_text) or ("cannot create" in log_text) or ("is a directory" in log_text)
    finally:
        if LOCK_FILE.exists() and LOCK_FILE.is_dir():
            LOCK_FILE.rmdir()
        else:
            LOCK_FILE.unlink(missing_ok=True)


def test_simulated_disk_space_issue_via_ulimit_fails_nonzero_and_leaves_no_backup():
    """Test that write failures (simulated by ulimit) produce non-zero and no backups.

    This validates that if the backup write/compress step fails due to resource constraints,
    the script returns non-zero and cleans up partial outputs.
    A failure here indicates the script may leave partial artifacts or report success incorrectly.
    """
    cmd = [
        "/bin/bash",
        "-lc",
        "ulimit -f 0; /usr/local/bin/mysql_backup.sh",
    ]
    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=_cron_like_env(),
    )
    assert result.returncode != 0
    assert _list_backups() == []


def test_backup_directory_permission_denied_fails_nonzero_and_no_backup_created():
    """Test that backup directory permission errors fail safely with non-zero exit.

    This validates that if the script cannot write into the backup destination directory,
    it fails with a non-zero exit code and does not leave partial backup artifacts.
    A failure here indicates the script may silently succeed or leave corrupt partial files.
    """
    mv_wrapper = """#!/bin/sh
for arg in "$@"; do
  case "$arg" in
    /backups/mysql/*)
      echo "mv: cannot move '$1' to '$2': Permission denied" >&2
      exit 1
      ;;
  esac
done
exec /bin/mv.real "$@"
"""
    with _replace_executable(Path("/bin/mv"), mv_wrapper):
        result = _run_backup()
        assert result.returncode != 0
        assert _list_backups() == []
        assert _any_nonempty_log_exists()
        assert "error" in _all_logs_text_lower()


def test_log_directory_permission_denied_fails_nonzero_and_no_backup_created():
    """Test that log directory permission errors fail safely with non-zero exit.

    This validates that if the script cannot create/write logs, it fails and does not proceed
    to create backups, because cron reliability requires observable logs.
    A failure here indicates the script may run without logs or create backups silently.
    """
    mkdir_wrapper = """#!/bin/sh
for arg in "$@"; do
  if [ "$arg" = "/var/log/mysql-backup" ]; then
    echo "mkdir: cannot create directory '/var/log/mysql-backup': Permission denied" >&2
    exit 1
  fi
done
exec /bin/mkdir.real "$@"
"""
    with _replace_executable(Path("/bin/mkdir"), mkdir_wrapper):
        result = _run_backup()
        assert result.returncode != 0
        assert _list_backups() == []
        assert _list_logs() == []
