"""
PR Code Review Subagent
=======================
A subagent that scans code during PR creation and identifies potential issues.

Features:
- Security vulnerability detection
- Code quality checks
- Bug pattern detection
- Performance issue identification
- Best practices validation
"""

import re
import os
import ast
import sys
import json
import subprocess
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum


class Severity(Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


@dataclass
class Issue:
    """Represents a detected issue in the code."""
    file_path: str
    line_number: int
    severity: Severity
    category: str
    message: str
    suggestion: str = ""
    code_snippet: str = ""

    def to_dict(self) -> dict:
        return {
            "file": self.file_path,
            "line": self.line_number,
            "severity": self.severity.value,
            "category": self.category,
            "message": self.message,
            "suggestion": self.suggestion,
            "code_snippet": self.code_snippet
        }


class PRCodeScanner:
    """Main scanner class that orchestrates all code analysis."""

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.issues: List[Issue] = []
        self.file_extensions = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cs", ".go", ".rb"}

    def get_changed_files(self) -> List[str]:
        """Get list of changed files in the current PR/branch."""
        try:
            # Get files changed compared to main/master branch
            result = subprocess.run(
                ["git", "diff", "--name-only", "HEAD~1"],
                capture_output=True,
                text=True,
                cwd=self.repo_path
            )
            if result.returncode == 0:
                files = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]
                return [f for f in files if Path(f).suffix in self.file_extensions]
        except Exception:
            pass
        
        # Fallback: scan all code files in repo
        return self._get_all_code_files()

    def _get_all_code_files(self) -> List[str]:
        """Get all code files in the repository."""
        code_files = []
        exclude_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", ".env", "build", "dist"}
        
        for root, dirs, files in os.walk(self.repo_path):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            for file in files:
                if Path(file).suffix in self.file_extensions:
                    code_files.append(os.path.join(root, file))
        return code_files

    def scan_all(self, files: Optional[List[str]] = None) -> List[Issue]:
        """Run all scanners on the specified files."""
        if files is None:
            files = self.get_changed_files()

        for file_path in files:
            if not os.path.exists(file_path):
                continue
            
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    lines = content.split("\n")
            except Exception as e:
                self.issues.append(Issue(
                    file_path=file_path,
                    line_number=0,
                    severity=Severity.INFO,
                    category="File Error",
                    message=f"Could not read file: {str(e)}"
                ))
                continue

            # Run all scanners
            self._scan_security(file_path, content, lines)
            self._scan_code_quality(file_path, content, lines)
            self._scan_bugs(file_path, content, lines)
            self._scan_performance(file_path, content, lines)
            self._scan_best_practices(file_path, content, lines)
            
            # Python-specific checks
            if file_path.endswith(".py"):
                self._scan_python_specific(file_path, content, lines)

        return self.issues

    def _scan_security(self, file_path: str, content: str, lines: List[str]):
        """Scan for security vulnerabilities."""
        
        security_patterns = [
            # Hardcoded secrets
            (r'(?i)(password|passwd|pwd|secret|api_key|apikey|token|auth)\s*[=:]\s*["\'][^"\']{4,}["\']',
             "Potential hardcoded secret/credential detected",
             "Use environment variables or a secrets manager instead"),
            
            # SQL Injection
            (r'(?i)(execute|query|cursor\.execute)\s*\(\s*["\'].*%s|format\s*\(|f["\'].*{',
             "Potential SQL injection vulnerability",
             "Use parameterized queries with placeholders"),
            
            # Command Injection
            (r'(?i)(os\.system|subprocess\.call|subprocess\.run|eval|exec)\s*\(',
             "Potential command injection or dangerous function usage",
             "Validate and sanitize all inputs, avoid eval/exec if possible"),
            
            # Insecure deserialization
            (r'(?i)(pickle\.loads?|yaml\.load\s*\([^,]*\)|marshal\.loads?)',
             "Insecure deserialization detected",
             "Use safe alternatives like yaml.safe_load() or json"),
            
            # Hardcoded IPs/URLs
            (r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
             "Hardcoded IP address detected",
             "Use configuration files or environment variables"),
            
            # Debug mode in production
            (r'(?i)debug\s*[=:]\s*true|DEBUG\s*=\s*True',
             "Debug mode appears to be enabled",
             "Ensure debug mode is disabled in production"),
            
            # Weak cryptography
            (r'(?i)(md5|sha1)\s*\(|hashlib\.(md5|sha1)',
             "Weak cryptographic algorithm detected",
             "Use SHA-256 or stronger hashing algorithms"),
        ]

        for line_num, line in enumerate(lines, 1):
            for pattern, message, suggestion in security_patterns:
                if re.search(pattern, line):
                    self.issues.append(Issue(
                        file_path=file_path,
                        line_number=line_num,
                        severity=Severity.HIGH,
                        category="Security",
                        message=message,
                        suggestion=suggestion,
                        code_snippet=line.strip()[:100]
                    ))

    def _scan_code_quality(self, file_path: str, content: str, lines: List[str]):
        """Scan for code quality issues."""
        
        # Check for very long lines
        for line_num, line in enumerate(lines, 1):
            if len(line) > 120:
                self.issues.append(Issue(
                    file_path=file_path,
                    line_number=line_num,
                    severity=Severity.LOW,
                    category="Code Quality",
                    message=f"Line too long ({len(line)} characters)",
                    suggestion="Break long lines for better readability (max 120 chars recommended)"
                ))

        # Check for TODO/FIXME comments
        todo_pattern = r'(?i)#\s*(TODO|FIXME|HACK|XXX|BUG)[\s:]+'
        for line_num, line in enumerate(lines, 1):
            match = re.search(todo_pattern, line)
            if match:
                self.issues.append(Issue(
                    file_path=file_path,
                    line_number=line_num,
                    severity=Severity.INFO,
                    category="Code Quality",
                    message=f"{match.group(1).upper()} comment found",
                    suggestion="Address or create a ticket for this item before merging",
                    code_snippet=line.strip()[:100]
                ))

        # Check for commented out code blocks
        commented_code_pattern = r'^\s*#\s*(if|for|while|def|class|import|from|return|try|except)\s'
        for line_num, line in enumerate(lines, 1):
            if re.search(commented_code_pattern, line):
                self.issues.append(Issue(
                    file_path=file_path,
                    line_number=line_num,
                    severity=Severity.LOW,
                    category="Code Quality",
                    message="Commented out code detected",
                    suggestion="Remove commented code or use version control to track changes",
                    code_snippet=line.strip()[:100]
                ))

        # Check for magic numbers
        magic_number_pattern = r'(?<!["\'\w])(?<!\.)\b([2-9]|\d{2,})\b(?!["\'\w])'
        skip_patterns = ['0', '1', '-1', 'line', 'range', 'enumerate']
        for line_num, line in enumerate(lines, 1):
            # Skip comments and strings
            if line.strip().startswith('#') or 'import' in line:
                continue
            matches = re.findall(magic_number_pattern, line)
            for match in matches:
                if int(match) > 10 and not any(skip in line for skip in skip_patterns):
                    self.issues.append(Issue(
                        file_path=file_path,
                        line_number=line_num,
                        severity=Severity.LOW,
                        category="Code Quality",
                        message=f"Magic number '{match}' detected",
                        suggestion="Consider using a named constant for clarity",
                        code_snippet=line.strip()[:100]
                    ))
                    break

    def _scan_bugs(self, file_path: str, content: str, lines: List[str]):
        """Scan for common bug patterns."""
        
        bug_patterns = [
            # Comparison with None using == instead of is
            (r'(?<![!=])== None|None ==(?![=])',
             "Comparison with None using '=='",
             "Use 'is None' or 'is not None' for None comparisons"),
            
            # Mutable default arguments
            (r'def\s+\w+\s*\([^)]*=\s*(\[\]|\{\}|\set\(\))',
             "Mutable default argument detected",
             "Use None as default and initialize inside the function"),
            
            # Catching bare exceptions
            (r'except\s*:',
             "Bare except clause catches all exceptions including KeyboardInterrupt",
             "Specify the exception type(s) to catch"),
            
            # Using assert for data validation
            (r'assert\s+(?!.*test)',
             "Using assert for data validation",
             "Use proper validation with if statements and raise exceptions"),
            
            # String concatenation in loops (potential performance issue)
            (r'for\s+.*:\s*\n\s+\w+\s*\+=\s*["\']|for\s+.*:\s*\n\s+\w+\s*=\s*\w+\s*\+\s*["\']',
             "String concatenation in loop detected",
             "Use list and join() for better performance"),
            
            # Potential infinite loop
            (r'while\s+True\s*:|while\s+1\s*:',
             "Potential infinite loop detected",
             "Ensure there's a break condition in the loop"),
        ]

        for line_num, line in enumerate(lines, 1):
            for pattern, message, suggestion in bug_patterns:
                if re.search(pattern, line):
                    self.issues.append(Issue(
                        file_path=file_path,
                        line_number=line_num,
                        severity=Severity.MEDIUM,
                        category="Bug Pattern",
                        message=message,
                        suggestion=suggestion,
                        code_snippet=line.strip()[:100]
                    ))

    def _scan_performance(self, file_path: str, content: str, lines: List[str]):
        """Scan for performance issues."""
        
        perf_patterns = [
            # Using + for string concatenation in loops
            (r'for\s+\w+\s+in\s+.*:\s*\n.*\+=\s*str\(',
             "Inefficient string concatenation in loop",
             "Use list.append() and ''.join() for better performance"),
            
            # Nested loops with large operations
            (r'for\s+.*:\s*\n\s+for\s+.*:\s*\n\s+for\s+',
             "Triple nested loop detected",
             "Consider optimizing algorithm to reduce time complexity"),
            
            # Reading entire file into memory
            (r'\.read\(\)|\.readlines\(\)',
             "Reading entire file into memory",
             "Consider using iteration or chunked reading for large files"),
            
            # Global variable usage
            (r'\bglobal\s+\w+',
             "Global variable usage detected",
             "Consider using function parameters or class attributes instead"),
            
            # Import inside function
            (r'def\s+\w+\s*\([^)]*\)\s*:\s*\n\s+import\s+',
             "Import inside function",
             "Move imports to the top of the file unless lazy loading is intentional"),
        ]

        for line_num, line in enumerate(lines, 1):
            for pattern, message, suggestion in perf_patterns:
                if re.search(pattern, content[sum(len(l)+1 for l in lines[:line_num-1]):]):
                    if re.search(pattern.split(r'\n')[0] if r'\n' in pattern else pattern, line):
                        self.issues.append(Issue(
                            file_path=file_path,
                            line_number=line_num,
                            severity=Severity.MEDIUM,
                            category="Performance",
                            message=message,
                            suggestion=suggestion,
                            code_snippet=line.strip()[:100]
                        ))

    def _scan_best_practices(self, file_path: str, content: str, lines: List[str]):
        """Scan for best practice violations."""
        
        # Check for missing docstrings in functions/classes
        func_pattern = r'^\s*(def|class)\s+(\w+)'
        for line_num, line in enumerate(lines, 1):
            match = re.search(func_pattern, line)
            if match:
                # Check if next non-empty line is a docstring
                for next_line in lines[line_num:line_num+3]:
                    if next_line.strip():
                        if not (next_line.strip().startswith('"""') or 
                                next_line.strip().startswith("'''")):
                            self.issues.append(Issue(
                                file_path=file_path,
                                line_number=line_num,
                                severity=Severity.LOW,
                                category="Best Practices",
                                message=f"Missing docstring for {match.group(1)} '{match.group(2)}'",
                                suggestion="Add a docstring describing the purpose and parameters"
                            ))
                        break

        # Check for print statements (should use logging)
        print_pattern = r'\bprint\s*\('
        for line_num, line in enumerate(lines, 1):
            if re.search(print_pattern, line) and 'test' not in file_path.lower():
                self.issues.append(Issue(
                    file_path=file_path,
                    line_number=line_num,
                    severity=Severity.LOW,
                    category="Best Practices",
                    message="Print statement found",
                    suggestion="Consider using logging module instead of print for production code",
                    code_snippet=line.strip()[:100]
                ))

    def _scan_python_specific(self, file_path: str, content: str, lines: List[str]):
        """Python-specific code analysis using AST."""
        try:
            tree = ast.parse(content)
            
            # Check for unused imports (basic check)
            imports = set()
            used_names = set()
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.asname or alias.name)
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name != '*':
                            imports.add(alias.asname or alias.name)
                elif isinstance(node, ast.Name):
                    used_names.add(node.id)
            
            # Check for potentially unused imports
            for imp in imports:
                if imp.split('.')[0] not in used_names and imp not in used_names:
                    self.issues.append(Issue(
                        file_path=file_path,
                        line_number=1,
                        severity=Severity.LOW,
                        category="Code Quality",
                        message=f"Potentially unused import: '{imp}'",
                        suggestion="Remove unused imports to keep code clean"
                    ))

            # Check function complexity
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    complexity = self._calculate_complexity(node)
                    if complexity > 10:
                        self.issues.append(Issue(
                            file_path=file_path,
                            line_number=node.lineno,
                            severity=Severity.MEDIUM,
                            category="Code Quality",
                            message=f"Function '{node.name}' has high cyclomatic complexity ({complexity})",
                            suggestion="Consider breaking down into smaller functions"
                        ))
                    
                    # Check for too many arguments
                    arg_count = len(node.args.args) + len(node.args.kwonlyargs)
                    if arg_count > 5:
                        self.issues.append(Issue(
                            file_path=file_path,
                            line_number=node.lineno,
                            severity=Severity.LOW,
                            category="Code Quality",
                            message=f"Function '{node.name}' has too many arguments ({arg_count})",
                            suggestion="Consider using a configuration object or dataclass"
                        ))

        except SyntaxError as e:
            self.issues.append(Issue(
                file_path=file_path,
                line_number=e.lineno or 0,
                severity=Severity.CRITICAL,
                category="Syntax Error",
                message=f"Python syntax error: {e.msg}",
                suggestion="Fix the syntax error before committing"
            ))

    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity of a function."""
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler,
                                  ast.With, ast.Assert, ast.comprehension)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity

    def generate_report(self, format: str = "text", use_emoji: bool = True) -> str:
        """Generate a report of all found issues."""
        # Emoji mappings (with fallbacks)
        if use_emoji:
            ICONS = {
                "title": "[SCAN]", "summary": "[STATS]", "findings": "[DETAILS]",
                "file": "[FILE]", "tip": "[TIP]", "warn": "[!]", "ok": "[OK]",
                "CRITICAL": "[!!!]", "HIGH": "[!!]", "MEDIUM": "[!]", 
                "LOW": "[i]", "INFO": "[-]"
            }
        else:
            ICONS = {
                "title": "[SCAN]", "summary": "[STATS]", "findings": "[DETAILS]",
                "file": "[FILE]", "tip": "[TIP]", "warn": "[!]", "ok": "[OK]",
                "CRITICAL": "[!!!]", "HIGH": "[!!]", "MEDIUM": "[!]", 
                "LOW": "[i]", "INFO": "[-]"
            }
        
        if not self.issues:
            return f"{ICONS['ok']} No issues found! Code looks good."

        # Sort by severity
        severity_order = {Severity.CRITICAL: 0, Severity.HIGH: 1, 
                         Severity.MEDIUM: 2, Severity.LOW: 3, Severity.INFO: 4}
        sorted_issues = sorted(self.issues, key=lambda x: severity_order[x.severity])

        if format == "json":
            return json.dumps([issue.to_dict() for issue in sorted_issues], indent=2)
        
        # Text format
        report = []
        report.append("=" * 60)
        report.append(f"{ICONS['title']} PR CODE REVIEW REPORT")
        report.append("=" * 60)
        
        # Summary
        summary = {}
        for issue in sorted_issues:
            summary[issue.severity.value] = summary.get(issue.severity.value, 0) + 1
        
        report.append(f"\n{ICONS['summary']} SUMMARY:")
        for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
            if sev in summary:
                report.append(f"  {ICONS[sev]} {sev}: {summary[sev]}")
        
        report.append(f"\n  Total Issues: {len(sorted_issues)}")
        report.append("\n" + "-" * 60)
        
        # Detailed issues
        report.append(f"\n{ICONS['findings']} DETAILED FINDINGS:\n")
        
        current_file = None
        for issue in sorted_issues:
            if issue.file_path != current_file:
                current_file = issue.file_path
                report.append(f"\n{ICONS['file']} {current_file}")
                report.append("-" * 40)
            
            report.append(f"\n  {ICONS[issue.severity.value]} [{issue.severity.value}] Line {issue.line_number}")
            report.append(f"     Category: {issue.category}")
            report.append(f"     Issue: {issue.message}")
            if issue.suggestion:
                report.append(f"     {ICONS['tip']} Suggestion: {issue.suggestion}")
            if issue.code_snippet:
                report.append(f"     Code: {issue.code_snippet}")
        
        report.append("\n" + "=" * 60)
        
        # Recommendations
        if summary.get("CRITICAL", 0) > 0 or summary.get("HIGH", 0) > 0:
            report.append(f"\n{ICONS['warn']} RECOMMENDATION: Fix CRITICAL and HIGH severity issues before merging!")
        else:
            report.append(f"\n{ICONS['ok']} No critical issues found. Review LOW/MEDIUM items as time permits.")
        
        return "\n".join(report)


def main():
    """Main entry point for the PR scanner."""
    import argparse
    import io
    
    # Fix encoding for Windows console
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    
    parser = argparse.ArgumentParser(description="PR Code Review Scanner")
    parser.add_argument("--path", "-p", default=".", help="Repository path to scan")
    parser.add_argument("--format", "-f", choices=["text", "json"], default="text",
                       help="Output format")
    parser.add_argument("--files", "-F", nargs="*", help="Specific files to scan")
    parser.add_argument("--all", "-a", action="store_true", 
                       help="Scan all files, not just changed ones")
    parser.add_argument("--no-emoji", action="store_true",
                       help="Disable emoji output (for terminals that don't support it)")
    
    args = parser.parse_args()
    
    scanner = PRCodeScanner(args.path)
    
    if args.files:
        files = args.files
    elif args.all:
        files = scanner._get_all_code_files()
    else:
        files = None  # Will use git diff
    
    scanner.scan_all(files)
    report = scanner.generate_report(args.format, use_emoji=not args.no_emoji)
    print(report)
    
    # Exit with error code if critical/high issues found
    critical_high = sum(1 for i in scanner.issues 
                       if i.severity in [Severity.CRITICAL, Severity.HIGH])
    sys.exit(1 if critical_high > 0 else 0)


if __name__ == "__main__":
    main()
