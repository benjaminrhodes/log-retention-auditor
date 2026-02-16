"""CLI interface for log retention auditor."""

import argparse
import sys
from pathlib import Path

from src.auditor import LogRetentionAuditor


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser."""
    parser = argparse.ArgumentParser(
        description="Audit log retention compliance (PCI DSS requirement)"
    )
    parser.add_argument("path", type=Path, help="Path to log directory to audit")
    parser.add_argument(
        "--retention-days", type=int, default=90, help="Retention period in days (default: 90)"
    )
    parser.add_argument(
        "--recursive", "-r", action="store_true", help="Recursively scan subdirectories"
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed output")
    return parser


def main() -> int:
    """Main CLI entry point."""
    parser = build_parser()
    args = parser.parse_args()

    if not args.path.exists():
        print(f"Error: Path does not exist: {args.path}", file=sys.stderr)
        return 2

    if not args.path.is_dir():
        print(f"Error: Path is not a directory: {args.path}", file=sys.stderr)
        return 2

    auditor = LogRetentionAuditor(retention_days=args.retention_days)
    result = auditor.audit(args.path)

    if args.verbose:
        print(f"Total log files: {result.total_files}")
        print(f"Compliant files: {result.compliant_files}")
        print(f"Violations: {result.violation_count}")

        if result.violations:
            print("\nViolations found:")
            for v in result.violations:
                print(
                    f"  {v.file_path.name}: {v.age_days} days old "
                    f"(exceeds by {v.exceeds_by_days} days)"
                )

    if result.violation_count > 0:
        print(f"WARNING: {result.violation_count} log(s) exceed retention period")
        return 1

    print("All logs within retention period")
    return 0


if __name__ == "__main__":
    sys.exit(main())
