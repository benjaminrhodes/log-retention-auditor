# Log Retention Auditor

Log Retention Auditor scans a directory of log files and reports every `.log` file whose last modification time is older than a retention period. The default period is 90 days.

## Why it matters

Application and access logs pile up on disk. Many teams set a maximum age for those files so storage, privacy, and audit reviews stay manageable. This tool is a local, read-only check: it finds `.log` files that have aged past the configured window and exits with a non-zero status when it finds any.

The check uses each file's filesystem modification time. File contents are left unread.

## What it checks

Given a directory path, the auditor:

1. Finds files in that directory whose names end in `.log`.
2. Computes each file's age in whole days from its modification time.
3. Flags a file when that age is greater than the retention period.

A file whose age equals the retention period counts as still within the window.

The command-line help describes this as a PCI DSS-oriented retention check. The implemented behavior is the file-age comparison above.

## Requirements

- Python 3.9 or newer
- Git

The project has no runtime dependencies. The development extras install `pytest`, `pytest-cov`, and `ruff`.

## Install from a clone

Install from a local clone of this repository:

```bash
git clone https://github.com/benjaminrhodes/log-retention-auditor.git
cd log-retention-auditor
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]"
```

On Windows, activate the virtual environment with `.venv\Scripts\activate`.

Run the CLI from the repository root:

```bash
python -m src.cli /path/to/logs
```

## Usage

The CLI requires a path to a log directory.

```bash
python -m src.cli --help
```

Accepted arguments:

| Argument | Description |
| --- | --- |
| `path` | Directory to audit (required) |
| `--retention-days N` | Maximum age in days (default: `90`) |
| `--verbose`, `-v` | Print file counts and each violation |
| `--recursive`, `-r` | Accepted by the parser; see [Limitations](#limitations) |
| `-h`, `--help` | Show help |

### Example

Create a sample directory with one current log and one log last modified 100 days ago:

```bash
mkdir -p /tmp/sample-logs
printf 'service started\n' > /tmp/sample-logs/app.log
printf 'GET /health 200\n' > /tmp/sample-logs/access.log
python3 - <<'PY'
import os, time
from pathlib import Path
path = Path("/tmp/sample-logs/access.log")
old = time.time() - 100 * 24 * 60 * 60
os.utime(path, (old, old))
PY

python -m src.cli --verbose --retention-days 90 /tmp/sample-logs
```

Sample output from that command:

```
Total log files: 2
Compliant files: 1
Violations: 1

Violations found:
  access.log: 100 days old (exceeds by 10 days)
WARNING: 1 log(s) exceed retention period
```

The process exits with status `1` because a violation was found. The exact age can differ by a day depending on when the sample is created.

Without `--verbose`, the same directory prints:

```
WARNING: 1 log(s) exceed retention period
```

When every scanned `.log` file is within the retention period, the CLI prints:

```
All logs within retention period
```

and exits with status `0`.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Every scanned `.log` file is within the retention period |
| `1` | One or more scanned files are older than the retention period |
| `2` | The path is missing, the path is not a directory, or required arguments were omitted |

## Testing

From the repository root, after installing the development extras:

```bash
python3 -m pytest tests/ -v
```

## Limitations

- Only files ending in `.log` are scanned. Other names, including rotated files such as `app.log.1`, are skipped.
- The default scan covers the given directory only. Nested directories are skipped.
- `--recursive` / `-r` is accepted on the command line, and the auditor library can scan recursively, but the CLI currently leaves that flag unused. Nested `.log` files are omitted even when `--recursive` is set.
- Age is based on filesystem modification time (`mtime`), truncated to whole days. Timestamps inside the log files are ignored.
- The tool reports files that are older than the retention period. It leaves deletion, rotation, compression, and archival to the operator.
- An empty directory, or a directory with no `.log` files, is reported as within the retention period.
- After `pip install -e .`, run `python -m src.cli` from the repository root. The `log-retention-auditor` console script is declared in `pyproject.toml`, and the installed entry point currently fails to import `src.cli`.
- This project is a local file-age checker for `.log` files.

## License

MIT
