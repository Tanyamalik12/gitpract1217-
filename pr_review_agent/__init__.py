"""
PR Review Agent
===============
A comprehensive code review subagent for automated PR scanning.

Usage:
    from pr_review_agent import PRCodeScanner
    
    scanner = PRCodeScanner(".")
    issues = scanner.scan_all()
    print(scanner.generate_report())
"""

from .pr_scanner import PRCodeScanner, Issue, Severity

__version__ = "1.0.0"
__all__ = ["PRCodeScanner", "Issue", "Severity"]
