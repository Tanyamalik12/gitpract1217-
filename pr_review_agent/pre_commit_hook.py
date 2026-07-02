#!/usr/bin/env python3
"""
Pre-commit Hook for PR Review Agent
====================================
Run this as a pre-commit or pre-push hook to catch issues before they reach PR.

Installation:
    1. Copy this file to .git/hooks/pre-commit (or pre-push)
    2. Make it executable: chmod +x .git/hooks/pre-commit
    
Or use with pre-commit framework:
    Add to .pre-commit-config.yaml
"""

import subprocess
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pr_scanner import PRCodeScanner, Severity


def get_staged_files():
    """Get list of staged Python files."""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        return []
    
    files = result.stdout.strip().split("\n")
    return [f for f in files if f.strip()]


def main():
    """Main entry point for pre-commit hook."""
    print("🔍 Running PR Code Review Scanner (pre-commit)...")
    print("-" * 50)
    
    # Get staged files
    staged_files = get_staged_files()
    
    if not staged_files:
        print("✅ No files staged for commit.")
        return 0
    
    print(f"📁 Scanning {len(staged_files)} staged files...")
    
    # Run scanner
    scanner = PRCodeScanner(".")
    scanner.scan_all(staged_files)
    
    # Filter to only show critical and high issues for pre-commit
    blocking_issues = [i for i in scanner.issues 
                      if i.severity in [Severity.CRITICAL, Severity.HIGH]]
    
    if blocking_issues:
        print("\n" + "=" * 50)
        print("⚠️  BLOCKING ISSUES FOUND!")
        print("=" * 50)
        
        for issue in blocking_issues:
            emoji = "🔴" if issue.severity == Severity.CRITICAL else "🟠"
            print(f"\n{emoji} [{issue.severity.value}] {issue.file_path}:{issue.line_number}")
            print(f"   {issue.message}")
            if issue.suggestion:
                print(f"   💡 {issue.suggestion}")
        
        print("\n" + "-" * 50)
        print("❌ Commit blocked due to critical/high severity issues.")
        print("   Fix the issues above or use --no-verify to skip.")
        return 1
    
    # Show warnings for medium/low issues
    warning_issues = [i for i in scanner.issues 
                     if i.severity in [Severity.MEDIUM, Severity.LOW]]
    
    if warning_issues:
        print(f"\n⚠️  {len(warning_issues)} minor issues found (not blocking):")
        for issue in warning_issues[:5]:  # Show first 5
            print(f"   🟡 {issue.file_path}:{issue.line_number} - {issue.message}")
        if len(warning_issues) > 5:
            print(f"   ... and {len(warning_issues) - 5} more")
    
    print("\n✅ No blocking issues. Proceeding with commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
