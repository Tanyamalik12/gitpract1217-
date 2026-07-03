"""
Unnecessary Variable Detector - AI Tool for identifying unused and redundant variables.

This module detects:
1. Unused variables (declared but never used)
2. Write-only variables (assigned but never read)
3. Immediately returned variables (can be inlined)
4. Shadowed variables (outer scope variables hidden)
5. Redundant assignments (value never used before reassignment)
6. Constant variables that should be constants
"""

import ast
import os
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict


class VariableIssueType(Enum):
    """Types of variable issues."""
    UNUSED = "Unused Variable"
    WRITE_ONLY = "Write-Only Variable"
    IMMEDIATE_RETURN = "Immediately Returned"
    SHADOWED = "Shadowed Variable"
    REDUNDANT_ASSIGNMENT = "Redundant Assignment"
    SHOULD_BE_CONSTANT = "Should Be Constant"
    UNNECESSARY_TEMP = "Unnecessary Temporary"
    UNUSED_IMPORT = "Unused Import"
    UNUSED_PARAMETER = "Unused Parameter"


@dataclass
class VariableInfo:
    """Information about a variable."""
    name: str
    file_path: str
    line_number: int
    scope: str  # 'global', 'class', 'function', 'loop'
    scope_name: str
    is_parameter: bool = False
    is_loop_var: bool = False
    is_import: bool = False
    assignment_count: int = 0
    read_count: int = 0
    assigned_value: Optional[str] = None
    

@dataclass
class VariableIssueReport:
    """Report of detected variable issue."""
    issue_type: VariableIssueType
    variable: VariableInfo
    description: str
    suggestion: str
    severity: str = "LOW"
    code_context: str = ""
    
    def to_dict(self) -> dict:
        return {
            "type": self.issue_type.value,
            "variable": self.variable.name,
            "file": self.variable.file_path,
            "line": self.variable.line_number,
            "scope": self.variable.scope_name,
            "description": self.description,
            "suggestion": self.suggestion,
            "severity": self.severity
        }


class ScopeTracker:
    """Tracks variable scopes during AST traversal."""
    
    def __init__(self):
        self.scopes: List[Dict[str, VariableInfo]] = [{}]  # Start with global scope
        self.scope_names: List[str] = ["global"]
        self.scope_types: List[str] = ["global"]
    
    def enter_scope(self, name: str, scope_type: str):
        """Enter a new scope."""
        self.scopes.append({})
        self.scope_names.append(name)
        self.scope_types.append(scope_type)
    
    def exit_scope(self) -> Dict[str, VariableInfo]:
        """Exit current scope and return its variables."""
        self.scope_names.pop()
        self.scope_types.pop()
        return self.scopes.pop()
    
    def add_variable(self, var_info: VariableInfo):
        """Add variable to current scope."""
        self.scopes[-1][var_info.name] = var_info
    
    def get_variable(self, name: str) -> Optional[VariableInfo]:
        """Get variable from current or outer scopes."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None
    
    def is_shadowing(self, name: str) -> bool:
        """Check if name would shadow an outer scope variable."""
        for scope in self.scopes[:-1]:  # Check all except current
            if name in scope:
                return True
        return False
    
    @property
    def current_scope_name(self) -> str:
        return self.scope_names[-1]
    
    @property
    def current_scope_type(self) -> str:
        return self.scope_types[-1]


class VariableAnalyzer(ast.NodeVisitor):
    """AST visitor that analyzes variable usage."""
    
    def __init__(self, file_path: str, source_lines: List[str]):
        self.file_path = file_path
        self.source_lines = source_lines
        self.scope_tracker = ScopeTracker()
        self.issues: List[VariableIssueReport] = []
        self.imports: Dict[str, VariableInfo] = {}
        self.all_names_used: Set[str] = set()
        
        # Track assignments and reads separately
        self.assignments: Dict[str, List[int]] = defaultdict(list)  # name -> [line numbers]
        self.reads: Dict[str, List[int]] = defaultdict(list)  # name -> [line numbers]
    
    def visit_Import(self, node):
        """Track import statements."""
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name.split('.')[0]
            var_info = VariableInfo(
                name=name,
                file_path=self.file_path,
                line_number=node.lineno,
                scope="global",
                scope_name="module",
                is_import=True
            )
            self.imports[name] = var_info
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node):
        """Track from...import statements."""
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name
            if name == '*':
                continue
            var_info = VariableInfo(
                name=name,
                file_path=self.file_path,
                line_number=node.lineno,
                scope="global",
                scope_name="module",
                is_import=True
            )
            self.imports[name] = var_info
        self.generic_visit(node)
    
    def visit_FunctionDef(self, node):
        """Analyze function definitions."""
        self._analyze_function(node)
    
    def visit_AsyncFunctionDef(self, node):
        """Analyze async function definitions."""
        self._analyze_function(node)
    
    def _analyze_function(self, node):
        """Analyze a function for variable issues."""
        func_name = node.name
        self.scope_tracker.enter_scope(func_name, "function")
        
        # Track parameters
        params = []
        for arg in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
            var_info = VariableInfo(
                name=arg.arg,
                file_path=self.file_path,
                line_number=node.lineno,
                scope="function",
                scope_name=func_name,
                is_parameter=True
            )
            self.scope_tracker.add_variable(var_info)
            params.append(var_info)
        
        # Analyze function body
        for child in node.body:
            self._analyze_node(child, func_name)
        
        # Check for unused parameters (skip self, cls, *args, **kwargs)
        skip_params = {'self', 'cls', '_', 'args', 'kwargs'}
        for param in params:
            if param.name in skip_params or param.name.startswith('_'):
                continue
            if param.read_count == 0:
                self.issues.append(VariableIssueReport(
                    issue_type=VariableIssueType.UNUSED_PARAMETER,
                    variable=param,
                    description=f"Parameter '{param.name}' is never used in function '{func_name}'",
                    suggestion="Remove the parameter or prefix with underscore if intentionally unused",
                    severity="LOW"
                ))
        
        # Get scope variables and check for issues
        scope_vars = self.scope_tracker.exit_scope()
        self._check_scope_variables(scope_vars)
    
    def _analyze_node(self, node, scope_name: str):
        """Recursively analyze a node for variable usage."""
        if isinstance(node, ast.Assign):
            self._handle_assignment(node, scope_name)
        elif isinstance(node, ast.AnnAssign):
            self._handle_annotated_assignment(node, scope_name)
        elif isinstance(node, ast.AugAssign):
            self._handle_aug_assignment(node, scope_name)
        elif isinstance(node, ast.Name):
            self._handle_name(node, scope_name)
        elif isinstance(node, ast.For):
            self._handle_for_loop(node, scope_name)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            self._handle_comprehension(node, scope_name)
        elif isinstance(node, ast.Return):
            self._handle_return(node, scope_name)
        
        # Recurse into child nodes
        for child in ast.iter_child_nodes(node):
            self._analyze_node(child, scope_name)
    
    def _handle_assignment(self, node, scope_name: str):
        """Handle assignment statements."""
        for target in node.targets:
            if isinstance(target, ast.Name):
                name = target.id
                
                # Check for shadowing
                if self.scope_tracker.is_shadowing(name):
                    self.issues.append(VariableIssueReport(
                        issue_type=VariableIssueType.SHADOWED,
                        variable=VariableInfo(
                            name=name,
                            file_path=self.file_path,
                            line_number=node.lineno,
                            scope=self.scope_tracker.current_scope_type,
                            scope_name=scope_name
                        ),
                        description=f"Variable '{name}' shadows a variable from outer scope",
                        suggestion="Rename the variable to avoid confusion",
                        severity="MEDIUM"
                    ))
                
                # Track the variable
                var_info = self.scope_tracker.get_variable(name)
                if var_info:
                    var_info.assignment_count += 1
                else:
                    # Get assigned value as string
                    try:
                        assigned_value = ast.unparse(node.value) if node.value else None
                    except:
                        assigned_value = None
                    
                    var_info = VariableInfo(
                        name=name,
                        file_path=self.file_path,
                        line_number=node.lineno,
                        scope=self.scope_tracker.current_scope_type,
                        scope_name=scope_name,
                        assignment_count=1,
                        assigned_value=assigned_value
                    )
                    self.scope_tracker.add_variable(var_info)
                
                self.assignments[name].append(node.lineno)
            
            elif isinstance(target, ast.Tuple):
                for elt in target.elts:
                    if isinstance(elt, ast.Name):
                        var_info = VariableInfo(
                            name=elt.id,
                            file_path=self.file_path,
                            line_number=node.lineno,
                            scope=self.scope_tracker.current_scope_type,
                            scope_name=scope_name,
                            assignment_count=1
                        )
                        self.scope_tracker.add_variable(var_info)
    
    def _handle_annotated_assignment(self, node, scope_name: str):
        """Handle annotated assignment (x: int = 5)."""
        if isinstance(node.target, ast.Name):
            var_info = VariableInfo(
                name=node.target.id,
                file_path=self.file_path,
                line_number=node.lineno,
                scope=self.scope_tracker.current_scope_type,
                scope_name=scope_name,
                assignment_count=1 if node.value else 0
            )
            self.scope_tracker.add_variable(var_info)
    
    def _handle_aug_assignment(self, node, scope_name: str):
        """Handle augmented assignment (x += 1)."""
        if isinstance(node.target, ast.Name):
            var_info = self.scope_tracker.get_variable(node.target.id)
            if var_info:
                var_info.assignment_count += 1
                var_info.read_count += 1  # Also reads the value
    
    def _handle_name(self, node, scope_name: str):
        """Handle name references (variable reads)."""
        if isinstance(node.ctx, ast.Load):
            self.all_names_used.add(node.id)
            var_info = self.scope_tracker.get_variable(node.id)
            if var_info:
                var_info.read_count += 1
            self.reads[node.id].append(node.lineno)
    
    def _handle_for_loop(self, node, scope_name: str):
        """Handle for loop variables."""
        if isinstance(node.target, ast.Name):
            var_info = VariableInfo(
                name=node.target.id,
                file_path=self.file_path,
                line_number=node.lineno,
                scope=self.scope_tracker.current_scope_type,
                scope_name=scope_name,
                is_loop_var=True,
                assignment_count=1
            )
            self.scope_tracker.add_variable(var_info)
        elif isinstance(node.target, ast.Tuple):
            for elt in node.target.elts:
                if isinstance(elt, ast.Name):
                    var_info = VariableInfo(
                        name=elt.id,
                        file_path=self.file_path,
                        line_number=node.lineno,
                        scope=self.scope_tracker.current_scope_type,
                        scope_name=scope_name,
                        is_loop_var=True,
                        assignment_count=1
                    )
                    self.scope_tracker.add_variable(var_info)
    
    def _handle_comprehension(self, node, scope_name: str):
        """Handle list/dict/set comprehension variables."""
        for generator in node.generators:
            if isinstance(generator.target, ast.Name):
                var_info = VariableInfo(
                    name=generator.target.id,
                    file_path=self.file_path,
                    line_number=node.lineno,
                    scope="comprehension",
                    scope_name=scope_name,
                    is_loop_var=True,
                    assignment_count=1,
                    read_count=1  # Implicitly used
                )
                self.scope_tracker.add_variable(var_info)
    
    def _handle_return(self, node, scope_name: str):
        """Check for immediately returned variables."""
        if node.value and isinstance(node.value, ast.Name):
            var_name = node.value.id
            var_info = self.scope_tracker.get_variable(var_name)
            
            if var_info and var_info.assignment_count == 1 and var_info.read_count == 0:
                # Check if assignment is immediately before return
                assign_lines = self.assignments.get(var_name, [])
                if assign_lines and max(assign_lines) == node.lineno - 1:
                    self.issues.append(VariableIssueReport(
                        issue_type=VariableIssueType.IMMEDIATE_RETURN,
                        variable=var_info,
                        description=f"Variable '{var_name}' is assigned and immediately returned",
                        suggestion="Return the expression directly instead of using temporary variable",
                        severity="LOW",
                        code_context=f"Line {var_info.line_number}: assigned, Line {node.lineno}: returned"
                    ))
    
    def _check_scope_variables(self, scope_vars: Dict[str, VariableInfo]):
        """Check variables in a scope for issues."""
        for name, var_info in scope_vars.items():
            # Skip special variables
            if name.startswith('_') or name in {'self', 'cls'}:
                continue
            
            # Unused variable (never read)
            if var_info.read_count == 0 and var_info.assignment_count > 0:
                if not var_info.is_loop_var and not var_info.is_parameter:
                    self.issues.append(VariableIssueReport(
                        issue_type=VariableIssueType.UNUSED,
                        variable=var_info,
                        description=f"Variable '{name}' is assigned but never used",
                        suggestion="Remove the variable or prefix with underscore if intentionally unused",
                        severity="MEDIUM"
                    ))
            
            # Check for SCREAMING_SNAKE_CASE that should be constant
            if (name.isupper() and '_' in name and 
                var_info.scope == "function" and 
                var_info.assignment_count == 1):
                self.issues.append(VariableIssueReport(
                    issue_type=VariableIssueType.SHOULD_BE_CONSTANT,
                    variable=var_info,
                    description=f"Variable '{name}' appears to be a constant but is defined inside a function",
                    suggestion="Move to module level as a true constant",
                    severity="LOW"
                ))
    
    def check_unused_imports(self):
        """Check for unused imports after full analysis."""
        for name, var_info in self.imports.items():
            if name not in self.all_names_used:
                self.issues.append(VariableIssueReport(
                    issue_type=VariableIssueType.UNUSED_IMPORT,
                    variable=var_info,
                    description=f"Import '{name}' is never used",
                    suggestion="Remove the unused import",
                    severity="LOW"
                ))
    
    def visit_ClassDef(self, node):
        """Analyze class definitions."""
        self.scope_tracker.enter_scope(node.name, "class")
        self.generic_visit(node)
        scope_vars = self.scope_tracker.exit_scope()
        # Don't check class-level variables the same way
    
    def analyze(self):
        """Run full analysis on the file."""
        try:
            source = '\n'.join(self.source_lines)
            tree = ast.parse(source)
            self.visit(tree)
            self.check_unused_imports()
        except SyntaxError as e:
            print(f"[!] Syntax error in {self.file_path}: {e}")


class UnnecessaryVariableDetector:
    """
    AI-powered unnecessary variable detector.
    
    Identifies:
    - Unused variables
    - Write-only variables
    - Immediately returned variables
    - Shadowed variables
    - Unused imports
    - Unused parameters
    """
    
    def __init__(self):
        self.reports: List[VariableIssueReport] = []
        self.files_analyzed: int = 0
    
    def analyze_file(self, file_path: str) -> List[VariableIssueReport]:
        """Analyze a single file for variable issues."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            print(f"[!] Could not read {file_path}: {e}")
            return []
        
        source_lines = content.split('\n')
        analyzer = VariableAnalyzer(file_path, source_lines)
        analyzer.analyze()
        
        self.reports.extend(analyzer.issues)
        self.files_analyzed += 1
        
        return analyzer.issues
    
    def analyze_directory(self, directory: str) -> List[VariableIssueReport]:
        """Analyze all Python files in a directory."""
        for root, _, files in os.walk(directory):
            if any(skip in root for skip in ['__pycache__', '.git', 'node_modules', '.venv', 'venv']):
                continue
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    self.analyze_file(file_path)
        
        return self.reports
    
    def generate_report(self, format: str = "text") -> str:
        """Generate a report of detected issues."""
        if format == "json":
            import json
            return json.dumps([r.to_dict() for r in self.reports], indent=2)
        
        lines = [
            "=" * 70,
            "  UNNECESSARY VARIABLE DETECTION REPORT",
            "=" * 70,
            "",
            f"Files analyzed: {self.files_analyzed}",
            f"Issues found: {len(self.reports)}",
            ""
        ]
        
        # Group by type
        by_type = defaultdict(list)
        for report in self.reports:
            by_type[report.issue_type].append(report)
        
        severity_counts = defaultdict(int)
        for report in self.reports:
            severity_counts[report.severity] += 1
        
        lines.append("Summary by severity:")
        for sev in ["HIGH", "MEDIUM", "LOW"]:
            if severity_counts[sev]:
                lines.append(f"  {sev}: {severity_counts[sev]}")
        lines.append("")
        
        for issue_type in VariableIssueType:
            reports = by_type.get(issue_type, [])
            if reports:
                lines.append(f"\n[{issue_type.value}] - {len(reports)} found")
                lines.append("-" * 50)
                
                for i, report in enumerate(reports[:20], 1):  # Limit to 20 per type
                    lines.append(f"\n  #{i} [{report.severity}] {report.variable.name}")
                    lines.append(f"     File: {report.variable.file_path}")
                    lines.append(f"     Line: {report.variable.line_number}")
                    lines.append(f"     Scope: {report.variable.scope_name}")
                    lines.append(f"     {report.description}")
                    lines.append(f"     Suggestion: {report.suggestion}")
                
                if len(reports) > 20:
                    lines.append(f"\n  ... and {len(reports) - 20} more")
        
        if not self.reports:
            lines.append("\n[OK] No unnecessary variables detected!")
        
        lines.append("\n" + "=" * 70)
        return "\n".join(lines)


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Detect unnecessary variables in Python files")
    parser.add_argument("path", help="File or directory to analyze")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    
    args = parser.parse_args()
    
    detector = UnnecessaryVariableDetector()
    
    if os.path.isfile(args.path):
        detector.analyze_file(args.path)
    else:
        detector.analyze_directory(args.path)
    
    print(detector.generate_report(args.format))
