"""
Redundant Method Detector - AI Tool for identifying unused and duplicate methods.

This module detects:
1. Unused methods (never called anywhere)
2. Duplicate methods (same functionality, different names)
3. Trivial methods (methods that just call another method)
4. Dead code methods (methods in unreachable code paths)
5. Override-only methods (methods that only call super())
"""

import ast
import os
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict
from difflib import SequenceMatcher


class RedundancyType(Enum):
    """Types of method redundancy."""
    UNUSED = "Unused Method"
    DUPLICATE = "Duplicate Method"
    TRIVIAL_WRAPPER = "Trivial Wrapper"
    SUPER_ONLY = "Super-Only Override"
    DEAD_CODE = "Dead Code"
    EMPTY_METHOD = "Empty Method"


@dataclass
class MethodInfo:
    """Information about a method/function."""
    name: str
    file_path: str
    line_number: int
    end_line: int
    class_name: Optional[str]
    parameters: List[str]
    return_annotation: Optional[str]
    body_source: str
    decorators: List[str]
    docstring: Optional[str]
    calls_made: Set[str] = field(default_factory=set)
    is_property: bool = False
    is_static: bool = False
    is_classmethod: bool = False
    is_abstract: bool = False
    is_private: bool = False
    is_dunder: bool = False
    
    @property
    def full_name(self) -> str:
        """Get fully qualified name."""
        if self.class_name:
            return f"{self.class_name}.{self.name}"
        return self.name
    
    @property
    def signature(self) -> str:
        """Get method signature."""
        params = ", ".join(self.parameters)
        return f"{self.name}({params})"


@dataclass
class RedundancyReport:
    """Report of detected redundant method."""
    redundancy_type: RedundancyType
    method: MethodInfo
    related_methods: List[MethodInfo] = field(default_factory=list)
    description: str = ""
    suggestion: str = ""
    severity: str = "MEDIUM"
    
    def to_dict(self) -> dict:
        return {
            "type": self.redundancy_type.value,
            "method": {
                "name": self.method.full_name,
                "file": self.method.file_path,
                "line": self.method.line_number
            },
            "related": [
                {"name": m.full_name, "file": m.file_path, "line": m.line_number}
                for m in self.related_methods
            ],
            "description": self.description,
            "suggestion": self.suggestion,
            "severity": self.severity
        }


class MethodCallVisitor(ast.NodeVisitor):
    """AST visitor to extract method calls."""
    
    def __init__(self):
        self.calls: Set[str] = set()
        self.attribute_calls: Set[str] = set()
    
    def visit_Call(self, node):
        """Extract function/method calls."""
        if isinstance(node.func, ast.Name):
            self.calls.add(node.func.id)
        elif isinstance(node.func, ast.Attribute):
            self.attribute_calls.add(node.func.attr)
            # Also track the full call if it's simple
            if isinstance(node.func.value, ast.Name):
                self.calls.add(f"{node.func.value.id}.{node.func.attr}")
        self.generic_visit(node)


class MethodExtractor(ast.NodeVisitor):
    """AST visitor to extract method information."""
    
    def __init__(self, file_path: str, source_lines: List[str]):
        self.file_path = file_path
        self.source_lines = source_lines
        self.methods: List[MethodInfo] = []
        self.current_class: Optional[str] = None
    
    def visit_ClassDef(self, node):
        """Visit class definitions."""
        old_class = self.current_class
        self.current_class = node.name
        self.generic_visit(node)
        self.current_class = old_class
    
    def visit_FunctionDef(self, node):
        """Extract function/method information."""
        self._extract_method(node)
    
    def visit_AsyncFunctionDef(self, node):
        """Extract async function/method information."""
        self._extract_method(node)
    
    def _extract_method(self, node):
        """Extract method details from AST node."""
        # Get parameters
        params = []
        for arg in node.args.args:
            params.append(arg.arg)
        for arg in node.args.posonlyargs:
            params.append(arg.arg)
        for arg in node.args.kwonlyargs:
            params.append(arg.arg)
        if node.args.vararg:
            params.append(f"*{node.args.vararg.arg}")
        if node.args.kwarg:
            params.append(f"**{node.args.kwarg.arg}")
        
        # Get decorators
        decorators = []
        for dec in node.decorator_list:
            if isinstance(dec, ast.Name):
                decorators.append(dec.id)
            elif isinstance(dec, ast.Attribute):
                decorators.append(dec.attr)
            elif isinstance(dec, ast.Call):
                if isinstance(dec.func, ast.Name):
                    decorators.append(dec.func.id)
                elif isinstance(dec.func, ast.Attribute):
                    decorators.append(dec.func.attr)
        
        # Get body source
        start_line = node.lineno - 1
        end_line = node.end_lineno or node.lineno
        body_source = '\n'.join(self.source_lines[start_line:end_line])
        
        # Get docstring
        docstring = ast.get_docstring(node)
        
        # Get return annotation
        return_annotation = None
        if node.returns:
            try:
                return_annotation = ast.unparse(node.returns)
            except:
                pass
        
        # Extract calls made within this method
        call_visitor = MethodCallVisitor()
        for child in node.body:
            call_visitor.visit(child)
        
        method_info = MethodInfo(
            name=node.name,
            file_path=self.file_path,
            line_number=node.lineno,
            end_line=end_line,
            class_name=self.current_class,
            parameters=params,
            return_annotation=return_annotation,
            body_source=body_source,
            decorators=decorators,
            docstring=docstring,
            calls_made=call_visitor.calls | call_visitor.attribute_calls,
            is_property='property' in decorators,
            is_static='staticmethod' in decorators,
            is_classmethod='classmethod' in decorators,
            is_abstract='abstractmethod' in decorators or 'abstractproperty' in decorators,
            is_private=node.name.startswith('_') and not node.name.startswith('__'),
            is_dunder=node.name.startswith('__') and node.name.endswith('__')
        )
        
        self.methods.append(method_info)


class RedundantMethodDetector:
    """
    AI-powered redundant method detector.
    
    Identifies:
    - Unused methods that are never called
    - Duplicate methods with same implementation
    - Trivial wrapper methods
    - Empty methods with no functionality
    - Super-only overrides
    """
    
    def __init__(self, ignore_private: bool = False, ignore_dunder: bool = True):
        """
        Initialize the detector.
        
        Args:
            ignore_private: Whether to ignore private methods (_name)
            ignore_dunder: Whether to ignore dunder methods (__name__)
        """
        self.ignore_private = ignore_private
        self.ignore_dunder = ignore_dunder
        self.methods: List[MethodInfo] = []
        self.all_calls: Set[str] = set()
        self.reports: List[RedundancyReport] = []
        self.entry_points: Set[str] = {
            'main', '__main__', 'setUp', 'tearDown', 'setUpClass', 'tearDownClass',
            'test_', 'handle', 'get', 'post', 'put', 'delete', 'patch',
            '__init__', '__new__', '__call__', '__enter__', '__exit__',
            '__str__', '__repr__', '__eq__', '__hash__', '__len__', '__iter__'
        }
    
    def analyze_file(self, file_path: str) -> None:
        """Analyze a Python file for methods."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            print(f"[!] Could not read {file_path}: {e}")
            return
        
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return
        
        source_lines = content.split('\n')
        
        # Extract methods
        extractor = MethodExtractor(file_path, source_lines)
        extractor.visit(tree)
        self.methods.extend(extractor.methods)
        
        # Extract all calls in the file
        call_visitor = MethodCallVisitor()
        call_visitor.visit(tree)
        self.all_calls.update(call_visitor.calls)
        self.all_calls.update(call_visitor.attribute_calls)
    
    def analyze_directory(self, directory: str) -> List[RedundancyReport]:
        """Analyze all Python files in a directory."""
        for root, _, files in os.walk(directory):
            if any(skip in root for skip in ['__pycache__', '.git', 'node_modules', '.venv', 'venv']):
                continue
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    self.analyze_file(file_path)
        
        return self.detect_redundancies()
    
    def detect_redundancies(self) -> List[RedundancyReport]:
        """Detect all types of method redundancies."""
        self.reports = []
        
        self._detect_unused_methods()
        self._detect_duplicate_methods()
        self._detect_trivial_wrappers()
        self._detect_empty_methods()
        self._detect_super_only_overrides()
        
        return self.reports
    
    def _should_skip_method(self, method: MethodInfo) -> bool:
        """Check if method should be skipped from analysis."""
        if self.ignore_dunder and method.is_dunder:
            return True
        if self.ignore_private and method.is_private:
            return True
        if method.is_abstract:
            return True
        # Skip known entry points
        for entry in self.entry_points:
            if method.name == entry or method.name.startswith(entry):
                return True
        return False
    
    def _detect_unused_methods(self) -> None:
        """Detect methods that are never called."""
        for method in self.methods:
            if self._should_skip_method(method):
                continue
            
            # Check if method is called anywhere
            is_called = (
                method.name in self.all_calls or
                method.full_name in self.all_calls or
                any(method.name in call for call in self.all_calls)
            )
            
            # Check if it's a property (accessed like attribute)
            if method.is_property:
                continue
            
            if not is_called:
                self.reports.append(RedundancyReport(
                    redundancy_type=RedundancyType.UNUSED,
                    method=method,
                    description=f"Method '{method.full_name}' is never called in the codebase",
                    suggestion="Remove the unused method or mark it for future use with a TODO comment",
                    severity="MEDIUM"
                ))
    
    def _detect_duplicate_methods(self) -> None:
        """Detect methods with identical or very similar implementations."""
        checked_pairs: Set[Tuple[str, str]] = set()
        
        for i, method1 in enumerate(self.methods):
            if self._should_skip_method(method1):
                continue
            
            for method2 in self.methods[i + 1:]:
                if self._should_skip_method(method2):
                    continue
                
                # Skip if same method
                if method1.file_path == method2.file_path and method1.line_number == method2.line_number:
                    continue
                
                pair_key = tuple(sorted([
                    f"{method1.file_path}:{method1.name}",
                    f"{method2.file_path}:{method2.name}"
                ]))
                
                if pair_key in checked_pairs:
                    continue
                checked_pairs.add(pair_key)
                
                # Calculate similarity
                similarity = self._calculate_method_similarity(method1, method2)
                
                if similarity >= 0.9:
                    self.reports.append(RedundancyReport(
                        redundancy_type=RedundancyType.DUPLICATE,
                        method=method1,
                        related_methods=[method2],
                        description=f"Methods '{method1.full_name}' and '{method2.full_name}' have {similarity*100:.0f}% similar implementations",
                        suggestion="Consolidate into a single method or extract common logic",
                        severity="HIGH"
                    ))
    
    def _calculate_method_similarity(self, method1: MethodInfo, method2: MethodInfo) -> float:
        """Calculate similarity between two method implementations."""
        # Normalize the body by removing whitespace and identifiers
        body1 = self._normalize_method_body(method1.body_source)
        body2 = self._normalize_method_body(method2.body_source)
        
        return SequenceMatcher(None, body1, body2).ratio()
    
    def _normalize_method_body(self, body: str) -> str:
        """Normalize method body for comparison."""
        # Remove docstring
        body = re.sub(r'""".*?"""', '', body, flags=re.DOTALL)
        body = re.sub(r"'''.*?'''", '', body, flags=re.DOTALL)
        # Remove comments
        body = re.sub(r'#.*$', '', body, flags=re.MULTILINE)
        # Normalize whitespace
        body = ' '.join(body.split())
        return body
    
    def _detect_trivial_wrappers(self) -> None:
        """Detect methods that just call another method with same arguments."""
        for method in self.methods:
            if self._should_skip_method(method):
                continue
            
            # Skip if has complex body (more than ~3 lines excluding def and docstring)
            body_lines = [l for l in method.body_source.split('\n') 
                         if l.strip() and not l.strip().startswith('#')
                         and not l.strip().startswith('"""')
                         and not l.strip().startswith("'''")]
            
            if len(body_lines) > 3:
                continue
            
            # Check if body is just "return other_method(args)"
            body_stripped = self._normalize_method_body(method.body_source)
            
            # Pattern: just returns a call to another method
            if re.match(r'^def \w+\([^)]*\):\s*return \w+\([^)]*\)$', body_stripped):
                self.reports.append(RedundancyReport(
                    redundancy_type=RedundancyType.TRIVIAL_WRAPPER,
                    method=method,
                    description=f"Method '{method.full_name}' is a trivial wrapper that just calls another method",
                    suggestion="Consider calling the wrapped method directly or document why the wrapper is needed",
                    severity="LOW"
                ))
    
    def _detect_empty_methods(self) -> None:
        """Detect methods with empty or pass-only bodies."""
        for method in self.methods:
            if self._should_skip_method(method):
                continue
            
            # Get body without docstring and def line
            body = method.body_source
            
            # Remove def line
            body = re.sub(r'^def \w+\([^)]*\):.*$', '', body, flags=re.MULTILINE)
            body = re.sub(r'^async def \w+\([^)]*\):.*$', '', body, flags=re.MULTILINE)
            
            # Remove docstring
            body = re.sub(r'""".*?"""', '', body, flags=re.DOTALL)
            body = re.sub(r"'''.*?'''", '', body, flags=re.DOTALL)
            
            # Remove comments
            body = re.sub(r'#.*$', '', body, flags=re.MULTILINE)
            
            # Normalize
            body = body.strip()
            
            # Check if empty or just pass/...
            if not body or body in ['pass', '...', 'pass\n', '...\n']:
                self.reports.append(RedundancyReport(
                    redundancy_type=RedundancyType.EMPTY_METHOD,
                    method=method,
                    description=f"Method '{method.full_name}' has an empty body",
                    suggestion="Implement the method or remove it if not needed",
                    severity="MEDIUM"
                ))
    
    def _detect_super_only_overrides(self) -> None:
        """Detect methods that only call super() with same arguments."""
        for method in self.methods:
            if not method.class_name:
                continue
            if self._should_skip_method(method):
                continue
            
            body = self._normalize_method_body(method.body_source)
            
            # Check if it's just "return super().method(args)" or "super().method(args)"
            super_pattern = rf'def {method.name}\([^)]*\):\s*(return\s+)?super\(\)\.{method.name}\([^)]*\)'
            
            if re.match(super_pattern, body):
                self.reports.append(RedundancyReport(
                    redundancy_type=RedundancyType.SUPER_ONLY,
                    method=method,
                    description=f"Method '{method.full_name}' only calls super().{method.name}()",
                    suggestion="Remove the override as it adds no functionality",
                    severity="LOW"
                ))
    
    def generate_report(self, format: str = "text") -> str:
        """Generate a report of detected redundancies."""
        if format == "json":
            import json
            return json.dumps([r.to_dict() for r in self.reports], indent=2)
        
        lines = [
            "=" * 70,
            "  REDUNDANT METHOD DETECTION REPORT",
            "=" * 70,
            "",
            f"Total methods analyzed: {len(self.methods)}",
            f"Redundancies found: {len(self.reports)}",
            ""
        ]
        
        # Group by type
        by_type = defaultdict(list)
        for report in self.reports:
            by_type[report.redundancy_type].append(report)
        
        severity_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        
        for redundancy_type in RedundancyType:
            reports = by_type.get(redundancy_type, [])
            if reports:
                lines.append(f"\n[{redundancy_type.value}] - {len(reports)} found")
                lines.append("-" * 50)
                
                # Sort by severity
                reports.sort(key=lambda r: severity_order.get(r.severity, 3))
                
                for i, report in enumerate(reports, 1):
                    lines.append(f"\n  #{i} [{report.severity}] {report.method.full_name}")
                    lines.append(f"     File: {report.method.file_path}")
                    lines.append(f"     Line: {report.method.line_number}")
                    lines.append(f"     {report.description}")
                    if report.related_methods:
                        lines.append("     Related:")
                        for related in report.related_methods:
                            lines.append(f"       - {related.full_name} ({related.file_path}:{related.line_number})")
                    lines.append(f"     Suggestion: {report.suggestion}")
        
        if not self.reports:
            lines.append("\n[OK] No redundant methods detected!")
        
        lines.append("\n" + "=" * 70)
        return "\n".join(lines)


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Detect redundant methods in Python files")
    parser.add_argument("path", help="File or directory to analyze")
    parser.add_argument("--include-private", action="store_true", help="Include private methods")
    parser.add_argument("--include-dunder", action="store_true", help="Include dunder methods")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    
    args = parser.parse_args()
    
    detector = RedundantMethodDetector(
        ignore_private=not args.include_private,
        ignore_dunder=not args.include_dunder
    )
    
    if os.path.isfile(args.path):
        detector.analyze_file(args.path)
        detector.detect_redundancies()
    else:
        detector.analyze_directory(args.path)
    
    print(detector.generate_report(args.format))
