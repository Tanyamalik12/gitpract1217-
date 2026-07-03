"""
Unified Code Analyzer - AI-powered tool combining all code analysis capabilities.

This module provides a single interface to:
1. Detect duplicate code (code clones)
2. Find redundant methods
3. Identify unnecessary variables

Usage:
    python unified_analyzer.py <path> [options]
"""

import os
import json
import argparse
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from collections import defaultdict

# Support both package import and direct execution
try:
    try:
        from .duplicate_detector import DuplicateCodeDetector, DuplicateReport
        from .redundant_method_detector import RedundantMethodDetector, RedundancyReport
        from .unnecessary_variable_detector import UnnecessaryVariableDetector, VariableIssueReport
    except ImportError:
        from duplicate_detector import DuplicateCodeDetector, DuplicateReport
        from redundant_method_detector import RedundantMethodDetector, RedundancyReport
        from unnecessary_variable_detector import UnnecessaryVariableDetector, VariableIssueReport
except ImportError:
    from duplicate_detector import DuplicateCodeDetector, DuplicateReport
    from redundant_method_detector import RedundantMethodDetector, RedundancyReport
    from unnecessary_variable_detector import UnnecessaryVariableDetector, VariableIssueReport


@dataclass
class AnalysisResult:
    """Complete analysis result from all detectors."""
    path: str
    timestamp: str
    files_analyzed: int
    duplicates: List[DuplicateReport] = field(default_factory=list)
    redundant_methods: List[RedundancyReport] = field(default_factory=list)
    variable_issues: List[VariableIssueReport] = field(default_factory=list)
    
    @property
    def total_issues(self) -> int:
        return len(self.duplicates) + len(self.redundant_methods) + len(self.variable_issues)
    
    @property
    def summary(self) -> Dict[str, int]:
        return {
            "duplicates": len(self.duplicates),
            "redundant_methods": len(self.redundant_methods),
            "variable_issues": len(self.variable_issues),
            "total": self.total_issues
        }
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "timestamp": self.timestamp,
            "files_analyzed": self.files_analyzed,
            "summary": self.summary,
            "duplicates": [d.to_dict() for d in self.duplicates],
            "redundant_methods": [r.to_dict() for r in self.redundant_methods],
            "variable_issues": [v.to_dict() for v in self.variable_issues]
        }


class UnifiedCodeAnalyzer:
    """
    Unified AI-powered code analyzer.
    
    Combines multiple analysis tools to provide comprehensive
    code quality insights:
    - Duplicate code detection
    - Redundant method identification
    - Unnecessary variable detection
    
    Features:
    - Configurable analysis depth
    - Multiple output formats (text, JSON, HTML)
    - Severity-based filtering
    - File/directory analysis
    """
    
    def __init__(
        self,
        min_duplicate_lines: int = 5,
        similarity_threshold: float = 0.8,
        ignore_private_methods: bool = False,
        ignore_dunder_methods: bool = True
    ):
        """
        Initialize the unified analyzer.
        
        Args:
            min_duplicate_lines: Minimum lines for duplicate detection
            similarity_threshold: Threshold for near-duplicate detection
            ignore_private_methods: Whether to ignore _private methods
            ignore_dunder_methods: Whether to ignore __dunder__ methods
        """
        self.duplicate_detector = DuplicateCodeDetector(
            min_lines=min_duplicate_lines,
            similarity_threshold=similarity_threshold
        )
        
        self.method_detector = RedundantMethodDetector(
            ignore_private=ignore_private_methods,
            ignore_dunder=ignore_dunder_methods
        )
        
        self.variable_detector = UnnecessaryVariableDetector()
        
        self.result: Optional[AnalysisResult] = None
    
    def analyze(self, path: str) -> AnalysisResult:
        """
        Perform complete analysis on a file or directory.
        
        Args:
            path: File or directory path to analyze
            
        Returns:
            AnalysisResult with all detected issues
        """
        timestamp = datetime.now().isoformat()
        
        if os.path.isfile(path):
            # Single file analysis
            self.duplicate_detector.analyze_file(path)
            self.method_detector.analyze_file(path)
            self.variable_detector.analyze_file(path)
            files_analyzed = 1
        else:
            # Directory analysis
            self.duplicate_detector.analyze_directory(path)
            self.method_detector.analyze_directory(path)
            self.variable_detector.analyze_directory(path)
            files_analyzed = self.variable_detector.files_analyzed
        
        # Collect results
        duplicates = self.duplicate_detector.detect_duplicates() if os.path.isfile(path) else self.duplicate_detector.duplicates
        redundant_methods = self.method_detector.detect_redundancies() if os.path.isfile(path) else self.method_detector.reports
        variable_issues = self.variable_detector.reports
        
        self.result = AnalysisResult(
            path=path,
            timestamp=timestamp,
            files_analyzed=files_analyzed,
            duplicates=duplicates,
            redundant_methods=redundant_methods,
            variable_issues=variable_issues
        )
        
        return self.result
    
    def generate_report(self, format: str = "text") -> str:
        """
        Generate a comprehensive report.
        
        Args:
            format: Output format - 'text', 'json', or 'html'
            
        Returns:
            Formatted report string
        """
        if not self.result:
            return "No analysis has been run. Call analyze() first."
        
        if format == "json":
            return json.dumps(self.result.to_dict(), indent=2)
        elif format == "html":
            return self._generate_html_report()
        else:
            return self._generate_text_report()
    
    def _generate_text_report(self) -> str:
        """Generate text format report."""
        lines = [
            "",
            "=" * 80,
            "    UNIFIED CODE ANALYSIS REPORT",
            "    AI-Powered Code Quality Analysis",
            "=" * 80,
            "",
            f"  Path Analyzed: {self.result.path}",
            f"  Timestamp: {self.result.timestamp}",
            f"  Files Analyzed: {self.result.files_analyzed}",
            "",
            "-" * 80,
            "  SUMMARY",
            "-" * 80,
            f"  [DUP] Duplicate Code Issues:     {len(self.result.duplicates)}",
            f"  [RED] Redundant Methods:         {len(self.result.redundant_methods)}",
            f"  [VAR] Variable Issues:           {len(self.result.variable_issues)}",
            f"  " + "-" * 40,
            f"  TOTAL ISSUES:                    {self.result.total_issues}",
            ""
        ]
        
        # Health Score
        health_score = self._calculate_health_score()
        health_bar = self._generate_health_bar(health_score)
        lines.extend([
            "-" * 80,
            "  CODE HEALTH SCORE",
            "-" * 80,
            f"  {health_bar} {health_score}/100",
            f"  {self._get_health_message(health_score)}",
            ""
        ])
        
        # Duplicate Code Section
        if self.result.duplicates:
            lines.extend([
                "-" * 80,
                "  [DUP] DUPLICATE CODE DETECTED",
                "-" * 80
            ])
            for i, dup in enumerate(self.result.duplicates[:10], 1):
                lines.append(f"\n  {i}. {dup.clone_type.value} ({dup.similarity*100:.0f}% similar)")
                lines.append(f"     {dup.description}")
                for block in dup.blocks:
                    lines.append(f"       - {block.file_path}:{block.start_line}-{block.end_line}")
                lines.append(f"     -> {dup.suggestion}")
            
            if len(self.result.duplicates) > 10:
                lines.append(f"\n  ... and {len(self.result.duplicates) - 10} more duplicate issues")
        
        # Redundant Methods Section
        if self.result.redundant_methods:
            lines.extend([
                "",
                "-" * 80,
                "  [RED] REDUNDANT METHODS DETECTED",
                "-" * 80
            ])
            for i, report in enumerate(self.result.redundant_methods[:10], 1):
                lines.append(f"\n  {i}. [{report.severity}] {report.redundancy_type.value}")
                lines.append(f"     Method: {report.method.full_name}")
                lines.append(f"     Location: {report.method.file_path}:{report.method.line_number}")
                lines.append(f"     {report.description}")
                lines.append(f"     -> {report.suggestion}")
            
            if len(self.result.redundant_methods) > 10:
                lines.append(f"\n  ... and {len(self.result.redundant_methods) - 10} more method issues")
        
        # Variable Issues Section
        if self.result.variable_issues:
            lines.extend([
                "",
                "-" * 80,
                "  [VAR] VARIABLE ISSUES DETECTED",
                "-" * 80
            ])
            
            # Group by type
            by_type = defaultdict(list)
            for issue in self.result.variable_issues:
                by_type[issue.issue_type.value].append(issue)
            
            for issue_type, issues in by_type.items():
                lines.append(f"\n  {issue_type}: {len(issues)} issues")
                for issue in issues[:5]:
                    lines.append(f"    - {issue.variable.name} at {issue.variable.file_path}:{issue.variable.line_number}")
                if len(issues) > 5:
                    lines.append(f"    ... and {len(issues) - 5} more")
        
        # Recommendations
        lines.extend([
            "",
            "-" * 80,
            "  RECOMMENDATIONS",
            "-" * 80
        ])
        
        recommendations = self._generate_recommendations()
        for i, rec in enumerate(recommendations, 1):
            lines.append(f"  {i}. {rec}")
        
        lines.extend([
            "",
            "=" * 80,
            "  Report generated by Unified Code Analyzer",
            "=" * 80,
            ""
        ])
        
        return "\n".join(lines)
    
    def _generate_html_report(self) -> str:
        """Generate HTML format report."""
        health_score = self._calculate_health_score()
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Code Analysis Report</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; }}
        .summary {{ display: flex; gap: 20px; flex-wrap: wrap; }}
        .card {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; min-width: 200px; }}
        .card.duplicate {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }}
        .card.method {{ background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); }}
        .card.variable {{ background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); }}
        .card h3 {{ margin: 0; font-size: 14px; opacity: 0.9; }}
        .card .count {{ font-size: 36px; font-weight: bold; }}
        .health-score {{ text-align: center; padding: 20px; background: #ecf0f1; border-radius: 8px; margin: 20px 0; }}
        .health-bar {{ height: 20px; background: #ddd; border-radius: 10px; overflow: hidden; }}
        .health-fill {{ height: 100%; background: {'#27ae60' if health_score >= 80 else '#f39c12' if health_score >= 60 else '#e74c3c'}; width: {health_score}%; }}
        .issue {{ background: #fff; border-left: 4px solid #3498db; padding: 15px; margin: 10px 0; border-radius: 0 4px 4px 0; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .issue.high {{ border-left-color: #e74c3c; }}
        .issue.medium {{ border-left-color: #f39c12; }}
        .issue.low {{ border-left-color: #27ae60; }}
        .severity {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }}
        .severity.high {{ background: #e74c3c; color: white; }}
        .severity.medium {{ background: #f39c12; color: white; }}
        .severity.low {{ background: #27ae60; color: white; }}
        code {{ background: #f8f9fa; padding: 2px 6px; border-radius: 3px; font-family: monospace; }}
        .file-path {{ color: #7f8c8d; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Code Analysis Report</h1>
        <p><strong>Path:</strong> {self.result.path}</p>
        <p><strong>Analyzed:</strong> {self.result.timestamp}</p>
        <p><strong>Files:</strong> {self.result.files_analyzed}</p>
        
        <div class="health-score">
            <h3>Code Health Score: {health_score}/100</h3>
            <div class="health-bar"><div class="health-fill"></div></div>
            <p>{self._get_health_message(health_score)}</p>
        </div>
        
        <div class="summary">
            <div class="card duplicate">
                <h3>Duplicate Code</h3>
                <div class="count">{len(self.result.duplicates)}</div>
            </div>
            <div class="card method">
                <h3>Redundant Methods</h3>
                <div class="count">{len(self.result.redundant_methods)}</div>
            </div>
            <div class="card variable">
                <h3>Variable Issues</h3>
                <div class="count">{len(self.result.variable_issues)}</div>
            </div>
        </div>
"""
        
        # Add issues sections
        if self.result.duplicates:
            html += "<h2>Duplicate Code</h2>"
            for dup in self.result.duplicates[:15]:
                html += f"""
                <div class="issue medium">
                    <strong>{dup.clone_type.value}</strong> - {dup.similarity*100:.0f}% similar<br>
                    {dup.description}<br>
                    <span class="file-path">Locations: {', '.join(f'{b.file_path}:{b.start_line}' for b in dup.blocks)}</span><br>
                    <em>Suggestion: {dup.suggestion}</em>
                </div>
"""
        
        if self.result.redundant_methods:
            html += "<h2>Redundant Methods</h2>"
            for report in self.result.redundant_methods[:15]:
                sev_class = report.severity.lower()
                html += f"""
                <div class="issue {sev_class}">
                    <span class="severity {sev_class}">{report.severity}</span>
                    <strong>{report.redundancy_type.value}</strong>: <code>{report.method.full_name}</code><br>
                    <span class="file-path">{report.method.file_path}:{report.method.line_number}</span><br>
                    {report.description}<br>
                    <em>Suggestion: {report.suggestion}</em>
                </div>
"""
        
        if self.result.variable_issues:
            html += "<h2>Variable Issues</h2>"
            for issue in self.result.variable_issues[:15]:
                sev_class = issue.severity.lower()
                html += f"""
                <div class="issue {sev_class}">
                    <span class="severity {sev_class}">{issue.severity}</span>
                    <strong>{issue.issue_type.value}</strong>: <code>{issue.variable.name}</code><br>
                    <span class="file-path">{issue.variable.file_path}:{issue.variable.line_number}</span><br>
                    {issue.description}<br>
                    <em>Suggestion: {issue.suggestion}</em>
                </div>
"""
        
        html += """
    </div>
</body>
</html>
"""
        return html
    
    def _calculate_health_score(self) -> int:
        """Calculate overall code health score (0-100)."""
        if not self.result:
            return 100
        
        # Start with 100 and deduct based on issues
        score = 100
        
        # Duplicate code is a major issue
        score -= len(self.result.duplicates) * 5
        
        # Redundant methods
        for report in self.result.redundant_methods:
            if report.severity == "HIGH":
                score -= 3
            elif report.severity == "MEDIUM":
                score -= 2
            else:
                score -= 1
        
        # Variable issues are usually minor
        score -= len(self.result.variable_issues) * 0.5
        
        # Normalize to 0-100
        return max(0, min(100, int(score)))
    
    def _generate_health_bar(self, score: int) -> str:
        """Generate ASCII health bar."""
        filled = score // 5
        empty = 20 - filled
        
        if score >= 80:
            char = "#"
        elif score >= 60:
            char = "="
        else:
            char = "-"
        
        return f"[{char * filled}{'.' * empty}]"
    
    def _get_health_message(self, score: int) -> str:
        """Get health message based on score."""
        if score >= 90:
            return "Excellent! Your code is well-structured and clean."
        elif score >= 80:
            return "Good! Minor improvements possible."
        elif score >= 70:
            return "Fair. Consider addressing the identified issues."
        elif score >= 60:
            return "Needs attention. Several code quality issues detected."
        else:
            return "Critical! Significant refactoring recommended."
    
    def _generate_recommendations(self) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        if self.result.duplicates:
            recommendations.append(
                f"Extract {len(self.result.duplicates)} duplicate code sections into shared functions/modules"
            )
        
        unused_methods = [r for r in self.result.redundant_methods 
                        if r.redundancy_type.value == "Unused Method"]
        if unused_methods:
            recommendations.append(
                f"Remove or document {len(unused_methods)} unused methods"
            )
        
        unused_vars = [v for v in self.result.variable_issues 
                      if v.issue_type.value in ["Unused Variable", "Unused Import"]]
        if unused_vars:
            recommendations.append(
                f"Clean up {len(unused_vars)} unused variables and imports"
            )
        
        if not recommendations:
            recommendations.append("No critical issues found. Keep up the good work!")
        
        return recommendations


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Unified Code Analyzer - Detect duplicates, redundant methods, and unnecessary variables"
    )
    parser.add_argument("path", help="File or directory to analyze")
    parser.add_argument(
        "--format", "-f",
        choices=["text", "json", "html"],
        default="text",
        help="Output format"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file (default: stdout)"
    )
    parser.add_argument(
        "--min-lines",
        type=int,
        default=5,
        help="Minimum lines for duplicate detection"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.8,
        help="Similarity threshold for near-duplicates"
    )
    parser.add_argument(
        "--include-private",
        action="store_true",
        help="Include private methods in analysis"
    )
    
    args = parser.parse_args()
    
    analyzer = UnifiedCodeAnalyzer(
        min_duplicate_lines=args.min_lines,
        similarity_threshold=args.threshold,
        ignore_private_methods=not args.include_private
    )
    
    print(f"[*] Analyzing {args.path}...")
    analyzer.analyze(args.path)
    
    report = analyzer.generate_report(args.format)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"[+] Report saved to {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
