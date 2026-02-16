"""Tests for log retention auditor."""

import os
import tempfile
import time
from pathlib import Path
from datetime import datetime, timedelta

import pytest

from src.auditor import LogRetentionAuditor, AuditResult


class TestLogRetentionAuditor:
    """Tests for LogRetentionAuditor."""

    def test_auditor_initialization_with_default_retention(self):
        """Test auditor initializes with default retention period."""
        auditor = LogRetentionAuditor()
        assert auditor.retention_days == 90

    def test_auditor_initialization_with_custom_retention(self):
        """Test auditor initializes with custom retention period."""
        auditor = LogRetentionAuditor(retention_days=30)
        assert auditor.retention_days == 30

    def test_calculate_file_age(self):
        """Test file age calculation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "test.log"
            test_file.write_text("test")

            auditor = LogRetentionAuditor()
            age_days = auditor.calculate_file_age(test_file)

            assert age_days == 0

    def test_calculate_file_age_with_old_file(self):
        """Test file age calculation for old file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "test.log"
            test_file.write_text("test")
            old_time = time.time() - (5 * 24 * 60 * 60)
            os.utime(test_file, (old_time, old_time))

            auditor = LogRetentionAuditor()
            age_days = auditor.calculate_file_age(test_file)

            assert 4 <= age_days <= 6

    def test_scan_directory_finds_log_files(self):
        """Test scanning finds log files in directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            (log_dir / "app.log").write_text("log content")
            (log_dir / "access.log").write_text("log content")
            (log_dir / "readme.txt").write_text("text")

            auditor = LogRetentionAuditor()
            log_files = auditor.scan_directory(log_dir)

            assert len(log_files) == 2
            assert all(f.suffix == ".log" for f in log_files)

    def test_scan_directory_returns_empty_for_empty_dir(self):
        """Test scanning empty directory returns empty list."""
        with tempfile.TemporaryDirectory() as tmpdir:
            auditor = LogRetentionAuditor()
            log_files = auditor.scan_directory(Path(tmpdir))

            assert log_files == []

    def test_scan_directory_non_recursive(self):
        """Test scanning is non-recursive by default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            subdir = log_dir / "subdir"
            subdir.mkdir()
            (log_dir / "app.log").write_text("log")
            (subdir / "nested.log").write_text("log")

            auditor = LogRetentionAuditor()
            log_files = auditor.scan_directory(log_dir)

            assert len(log_files) == 1
            assert log_files[0].name == "app.log"

    def test_scan_directory_recursive(self):
        """Test scanning with recursive option."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            subdir = log_dir / "subdir"
            subdir.mkdir()
            (log_dir / "app.log").write_text("log")
            (subdir / "nested.log").write_text("log")

            auditor = LogRetentionAuditor()
            log_files = auditor.scan_directory(log_dir, recursive=True)

            assert len(log_files) == 2

    def test_audit_flags_old_logs(self):
        """Test audit flags logs exceeding retention period."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            old_file = log_dir / "old.log"
            old_file.write_text("old log")
            old_time = time.time() - (100 * 24 * 60 * 60)
            os.utime(old_file, (old_time, old_time))

            recent_file = log_dir / "recent.log"
            recent_file.write_text("recent log")

            auditor = LogRetentionAuditor(retention_days=30)
            result = auditor.audit(log_dir)

            assert len(result.violations) == 1
            assert result.violations[0].file_path == old_file
            assert result.violations[0].age_days >= 99

    def test_audit_no_violations_when_all_fresh(self):
        """Test audit returns no violations when all logs are fresh."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            (log_dir / "app.log").write_text("log")

            auditor = LogRetentionAuditor(retention_days=30)
            result = auditor.audit(log_dir)

            assert result.violations == []
            assert result.total_files == 1

    def test_audit_result_summary(self):
        """Test audit result summary information."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            (log_dir / "app.log").write_text("log")

            auditor = LogRetentionAuditor(retention_days=30)
            result = auditor.audit(log_dir)

            assert result.total_files == 1
            assert result.compliant_files == 1
            assert result.violation_count == 0


class TestViolation:
    """Tests for Violation data class."""

    def test_violation_creation(self):
        """Test Violation can be created with required fields."""
        from src.auditor import Violation
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "test.log"
            test_file.write_text("test")

            violation = Violation(file_path=test_file, age_days=100, retention_days=30)

            assert violation.file_path == test_file
            assert violation.age_days == 100
            assert violation.retention_days == 30
            assert violation.exceeds_by_days == 70
