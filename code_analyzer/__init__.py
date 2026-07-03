"""
Code Analyzer - AI-powered tools for code quality analysis.

This package provides three specialized analyzers:
1. DuplicateCodeDetector - Identifies code clones and duplications
2. RedundantMethodDetector - Finds unused and duplicate methods
3. UnnecessaryVariableDetector - Detects unused variables and imports

Plus a unified interface:
- UnifiedCodeAnalyzer - Combines all analyzers into one tool

Usage:
    from code_analyzer import UnifiedCodeAnalyzer
    
    analyzer = UnifiedCodeAnalyzer()
    result = analyzer.analyze("path/to/code")
    print(analyzer.generate_report())
"""

from .duplicate_detector import (
    DuplicateCodeDetector,
    DuplicateReport,
    CloneType,
    CodeBlock
)

from .redundant_method_detector import (
    RedundantMethodDetector,
    RedundancyReport,
    RedundancyType,
    MethodInfo
)

from .unnecessary_variable_detector import (
    UnnecessaryVariableDetector,
    VariableIssueReport,
    VariableIssueType,
    VariableInfo
)

from .unified_analyzer import (
    UnifiedCodeAnalyzer,
    AnalysisResult
)

__all__ = [
    # Duplicate Detection
    "DuplicateCodeDetector",
    "DuplicateReport", 
    "CloneType",
    "CodeBlock",
    
    # Redundant Method Detection
    "RedundantMethodDetector",
    "RedundancyReport",
    "RedundancyType",
    "MethodInfo",
    
    # Variable Analysis
    "UnnecessaryVariableDetector",
    "VariableIssueReport",
    "VariableIssueType",
    "VariableInfo",
    
    # Unified Analyzer
    "UnifiedCodeAnalyzer",
    "AnalysisResult"
]

__version__ = "1.0.0"
__author__ = "AI Code Analyzer"
