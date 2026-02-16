"""Log retention auditor for PCI DSS compliance."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List


@dataclass
class Violation:
    """Represents a log retention violation."""

    file_path: Path
    age_days: int
    retention_days: int

    @property
    def exceeds_by_days(self) -> int:
        """Number of days the file exceeds retention period."""
        return self.age_days - self.retention_days


@dataclass
class AuditResult:
    """Result of a log retention audit."""

    violations: List[Violation]
    total_files: int

    @property
    def compliant_files(self) -> int:
        """Number of files within retention period."""
        return self.total_files - len(self.violations)

    @property
    def violation_count(self) -> int:
        """Number of violations found."""
        return len(self.violations)


class LogRetentionAuditor:
    """Auditor for log retention compliance (PCI DSS requirement)."""

    DEFAULT_RETENTION_DAYS = 90

    def __init__(self, retention_days: int = DEFAULT_RETENTION_DAYS):
        """Initialize auditor with retention period in days."""
        self.retention_days = retention_days

    def calculate_file_age(self, file_path: Path) -> int:
        """Calculate age of file in days based on modification time."""
        mtime = file_path.stat().st_mtime
        age_seconds = datetime.now().timestamp() - mtime
        return int(age_seconds / (24 * 60 * 60))

    def scan_directory(self, directory: Path, recursive: bool = False) -> List[Path]:
        """Scan directory for .log files."""
        log_files = []

        if recursive:
            pattern = "**/*.log"
        else:
            pattern = "*.log"

        for file_path in directory.glob(pattern):
            if file_path.is_file():
                log_files.append(file_path)

        return sorted(log_files)

    def audit(self, log_directory: Path) -> AuditResult:
        """Audit log files in directory for retention compliance."""
        log_files = self.scan_directory(log_directory)
        violations = []

        for file_path in log_files:
            age_days = self.calculate_file_age(file_path)
            if age_days > self.retention_days:
                violations.append(
                    Violation(
                        file_path=file_path, age_days=age_days, retention_days=self.retention_days
                    )
                )

        return AuditResult(violations=violations, total_files=len(log_files))
