"""Tests for CLI."""

import tempfile
import os
import time
from pathlib import Path
from unittest.mock import patch
import pytest

from src.cli import main, build_parser


class TestCLIArgs:
    """Test CLI argument parsing."""

    def test_default_retention_days(self):
        """Test default retention is 90 days."""
        parser = build_parser()
        args = parser.parse_args(["/some/path"])
        assert args.retention_days == 90

    def test_custom_retention_days(self):
        """Test custom retention days argument."""
        parser = build_parser()
        args = parser.parse_args(["--retention-days", "30", "/some/path"])
        assert args.retention_days == 30

    def test_recursive_flag(self):
        """Test recursive scanning flag."""
        parser = build_parser()
        args = parser.parse_args(["--recursive", "/some/path"])
        assert args.recursive is True

    def test_verbose_flag(self):
        """Test verbose output flag."""
        parser = build_parser()
        args = parser.parse_args(["--verbose", "/some/path"])
        assert args.verbose is True


class TestCLI:
    """Test CLI main function."""

    def test_main_returns_zero_on_success(self):
        """Test main returns 0 on successful audit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "app.log").write_text("log")

            with patch("sys.argv", ["cli", tmpdir]):
                result = main()

            assert result == 0

    def test_main_returns_one_on_violations(self):
        """Test main returns 1 when violations found."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "old.log"
            log_file.write_text("old log")
            old_time = time.time() - (100 * 24 * 60 * 60)
            os.utime(log_file, (old_time, old_time))

            with patch("sys.argv", ["cli", "--retention-days", "30", tmpdir]):
                result = main()

            assert result == 1

    def test_main_returns_two_on_invalid_path(self):
        """Test main returns 2 when path doesn't exist."""
        with patch("sys.argv", ["cli", "/nonexistent/path"]):
            result = main()

        assert result == 2

    def test_main_verbose_output(self):
        """Test verbose output shows file details."""
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "app.log").write_text("log")

            with patch("sys.argv", ["cli", "--verbose", tmpdir]):
                result = main()

            assert result == 0
