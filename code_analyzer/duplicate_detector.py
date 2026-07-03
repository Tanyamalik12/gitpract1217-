"""
Duplicate Code Detector - AI Tool for identifying code clones and duplications.

This module uses multiple techniques to detect duplicate code:
1. Exact match detection (hash-based)
2. Near-duplicate detection (similarity-based)
3. Structural clone detection (AST-based)
4. Semantic clone detection (functionality-based)
"""

import ast
import hashlib
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Set, Tuple, Optional
from collections import defaultdict
from difflib import SequenceMatcher
import os


class CloneType(Enum):
    """Types of code clones based on similarity level."""
    TYPE_1 = "Exact Clone"          # Identical code (ignoring whitespace/comments)
    TYPE_2 = "Renamed Clone"        # Same structure, different identifiers
    TYPE_3 = "Near Clone"           # Similar code with modifications
    TYPE_4 = "Semantic Clone"       # Different code, same functionality


@dataclass
class CodeBlock:
    """Represents a block of code for comparison."""
    file_path: str
    start_line: int
    end_line: int
    code: str
    normalized_code: str = ""
    ast_hash: str = ""
    tokens: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        self.normalized_code = self._normalize_code()
        self.tokens = self._tokenize()
    
    def _normalize_code(self) -> str:
        """Normalize code by removing whitespace and comments."""
        lines = []
        for line in self.code.split('\n'):
            # Remove comments
            line = re.sub(r'#.*$', '', line)
            # Normalize whitespace
            line = ' '.join(line.split())
            if line:
                lines.append(line)
        return '\n'.join(lines)
    
    def _tokenize(self) -> List[str]:
        """Tokenize code for comparison."""
        # Simple tokenization - split on whitespace and punctuation
        tokens = re.findall(r'\w+|[^\w\s]', self.normalized_code)
        return tokens

    def get_hash(self) -> str:
        """Get hash of normalized code."""
        return hashlib.md5(self.normalized_code.encode()).hexdigest()


@dataclass
class DuplicateReport:
    """Report of detected duplicate code."""
    clone_type: CloneType
    similarity: float
    blocks: List[CodeBlock]
    description: str
    suggestion: str
    
    def to_dict(self) -> dict:
        return {
            "clone_type": self.clone_type.value,
            "similarity": round(self.similarity * 100, 2),
            "locations": [
                {
                    "file": b.file_path,
                    "start_line": b.start_line,
                    "end_line": b.end_line,
                    "lines": b.end_line - b.start_line + 1
                }
                for b in self.blocks
            ],
            "description": self.description,
            "suggestion": self.suggestion
        }


class ASTNormalizer(ast.NodeTransformer):
    """Normalizes AST by replacing identifiers with generic names."""
    
    def __init__(self):
        self.var_counter = 0
        self.func_counter = 0
        self.var_map = {}
        self.func_map = {}
    
    def visit_Name(self, node):
        """Replace variable names with generic names."""
        if node.id not in self.var_map:
            self.var_map[node.id] = f"VAR_{self.var_counter}"
            self.var_counter += 1
        node.id = self.var_map[node.id]
        return node
    
    def visit_FunctionDef(self, node):
        """Replace function names with generic names."""
        if node.name not in self.func_map:
            self.func_map[node.name] = f"FUNC_{self.func_counter}"
            self.func_counter += 1
        node.name = self.func_map[node.name]
        self.generic_visit(node)
        return node
    
    def visit_arg(self, node):
        """Replace argument names with generic names."""
        if node.arg not in self.var_map:
            self.var_map[node.arg] = f"VAR_{self.var_counter}"
            self.var_counter += 1
        node.arg = self.var_map[node.arg]
        return node


class DuplicateCodeDetector:
    """
    AI-powered duplicate code detector.
    
    Uses multiple strategies to identify code duplications:
    - Hash-based exact matching
    - Token-based similarity
    - AST-based structural comparison
    - Semantic analysis for functional duplicates
    """
    
    def __init__(
        self,
        min_lines: int = 5,
        similarity_threshold: float = 0.8,
        min_tokens: int = 20
    ):
        """
        Initialize the duplicate detector.
        
        Args:
            min_lines: Minimum lines for a block to be considered
            similarity_threshold: Threshold for considering blocks as duplicates
            min_tokens: Minimum tokens for comparison
        """
        self.min_lines = min_lines
        self.similarity_threshold = similarity_threshold
        self.min_tokens = min_tokens
        self.code_blocks: List[CodeBlock] = []
        self.duplicates: List[DuplicateReport] = []
    
    def analyze_file(self, file_path: str) -> None:
        """Extract code blocks from a file."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            print(f"[!] Could not read {file_path}: {e}")
            return
        
        # Extract function and class blocks
        self._extract_function_blocks(file_path, content)
        
        # Extract logical blocks (consecutive lines)
        self._extract_logical_blocks(file_path, content)
    
    def _extract_function_blocks(self, file_path: str, content: str) -> None:
        """Extract function and method definitions as blocks."""
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return
        
        lines = content.split('\n')
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start_line = node.lineno
                end_line = node.end_lineno or start_line
                
                if end_line - start_line + 1 >= self.min_lines:
                    code = '\n'.join(lines[start_line - 1:end_line])
                    block = CodeBlock(
                        file_path=file_path,
                        start_line=start_line,
                        end_line=end_line,
                        code=code
                    )
                    # Calculate AST hash for structural comparison
                    block.ast_hash = self._get_ast_hash(code)
                    self.code_blocks.append(block)
    
    def _extract_logical_blocks(self, file_path: str, content: str) -> None:
        """Extract consecutive code blocks using sliding window."""
        lines = content.split('\n')
        
        # Use sliding window to create blocks
        window_sizes = [5, 10, 15, 20]  # Different block sizes
        
        for window_size in window_sizes:
            if len(lines) < window_size:
                continue
                
            for i in range(len(lines) - window_size + 1):
                block_lines = lines[i:i + window_size]
                code = '\n'.join(block_lines)
                
                # Skip if mostly empty or comments
                non_empty = [l for l in block_lines if l.strip() and not l.strip().startswith('#')]
                if len(non_empty) < self.min_lines:
                    continue
                
                block = CodeBlock(
                    file_path=file_path,
                    start_line=i + 1,
                    end_line=i + window_size,
                    code=code
                )
                
                if len(block.tokens) >= self.min_tokens:
                    self.code_blocks.append(block)
    
    def _get_ast_hash(self, code: str) -> str:
        """Get normalized AST hash for structural comparison."""
        try:
            tree = ast.parse(code)
            normalizer = ASTNormalizer()
            normalized_tree = normalizer.visit(tree)
            # Convert AST to string representation
            ast_str = ast.dump(normalized_tree)
            return hashlib.md5(ast_str.encode()).hexdigest()
        except SyntaxError:
            return ""
    
    def _calculate_similarity(self, block1: CodeBlock, block2: CodeBlock) -> float:
        """Calculate similarity between two code blocks."""
        # Token-based similarity using SequenceMatcher
        matcher = SequenceMatcher(None, block1.tokens, block2.tokens)
        return matcher.ratio()
    
    def _calculate_structural_similarity(self, block1: CodeBlock, block2: CodeBlock) -> float:
        """Calculate structural similarity using normalized AST."""
        if block1.ast_hash and block2.ast_hash:
            if block1.ast_hash == block2.ast_hash:
                return 1.0
        
        # Fall back to token comparison with normalization
        return self._calculate_similarity(block1, block2)
    
    def detect_duplicates(self) -> List[DuplicateReport]:
        """Detect all types of duplicates among collected code blocks."""
        self.duplicates = []
        
        # Group blocks by hash for Type 1 (exact) clones
        hash_groups = defaultdict(list)
        for block in self.code_blocks:
            block_hash = block.get_hash()
            hash_groups[block_hash].append(block)
        
        # Report Type 1 clones
        for blocks in hash_groups.values():
            if len(blocks) > 1:
                # Filter out overlapping blocks in same file
                unique_blocks = self._filter_overlapping(blocks)
                if len(unique_blocks) > 1:
                    self.duplicates.append(DuplicateReport(
                        clone_type=CloneType.TYPE_1,
                        similarity=1.0,
                        blocks=unique_blocks,
                        description="Exact duplicate code found",
                        suggestion="Extract into a shared function or module"
                    ))
        
        # Check for Type 2 and Type 3 clones using pairwise comparison
        checked_pairs: Set[Tuple[str, str]] = set()
        
        for i, block1 in enumerate(self.code_blocks):
            for j, block2 in enumerate(self.code_blocks[i + 1:], i + 1):
                # Skip if same file and overlapping
                if block1.file_path == block2.file_path:
                    if self._blocks_overlap(block1, block2):
                        continue
                
                # Create unique pair key
                pair_key = tuple(sorted([
                    f"{block1.file_path}:{block1.start_line}",
                    f"{block2.file_path}:{block2.start_line}"
                ]))
                
                if pair_key in checked_pairs:
                    continue
                checked_pairs.add(pair_key)
                
                # Check structural similarity (Type 2)
                struct_sim = self._calculate_structural_similarity(block1, block2)
                if struct_sim >= 0.95 and struct_sim < 1.0:
                    self.duplicates.append(DuplicateReport(
                        clone_type=CloneType.TYPE_2,
                        similarity=struct_sim,
                        blocks=[block1, block2],
                        description="Structurally identical code with renamed identifiers",
                        suggestion="Parameterize differences and extract common function"
                    ))
                    continue
                
                # Check token similarity (Type 3)
                token_sim = self._calculate_similarity(block1, block2)
                if token_sim >= self.similarity_threshold:
                    self.duplicates.append(DuplicateReport(
                        clone_type=CloneType.TYPE_3,
                        similarity=token_sim,
                        blocks=[block1, block2],
                        description="Near-duplicate code with minor modifications",
                        suggestion="Refactor to eliminate duplication using abstraction"
                    ))
        
        return self.duplicates
    
    def _filter_overlapping(self, blocks: List[CodeBlock]) -> List[CodeBlock]:
        """Filter out overlapping blocks from the same file."""
        result = []
        sorted_blocks = sorted(blocks, key=lambda b: (b.file_path, b.start_line))
        
        for block in sorted_blocks:
            is_overlap = False
            for existing in result:
                if existing.file_path == block.file_path:
                    if self._blocks_overlap(existing, block):
                        is_overlap = True
                        break
            if not is_overlap:
                result.append(block)
        
        return result
    
    def _blocks_overlap(self, block1: CodeBlock, block2: CodeBlock) -> bool:
        """Check if two blocks overlap."""
        if block1.file_path != block2.file_path:
            return False
        return not (block1.end_line < block2.start_line or block2.end_line < block1.start_line)
    
    def analyze_directory(self, directory: str, extensions: List[str] = None) -> List[DuplicateReport]:
        """Analyze all files in a directory for duplicates."""
        if extensions is None:
            extensions = ['.py']
        
        for root, _, files in os.walk(directory):
            # Skip common non-source directories
            if any(skip in root for skip in ['__pycache__', '.git', 'node_modules', '.venv', 'venv']):
                continue
            
            for file in files:
                if any(file.endswith(ext) for ext in extensions):
                    file_path = os.path.join(root, file)
                    self.analyze_file(file_path)
        
        return self.detect_duplicates()
    
    def generate_report(self, format: str = "text") -> str:
        """Generate a report of detected duplicates."""
        if format == "json":
            import json
            return json.dumps([d.to_dict() for d in self.duplicates], indent=2)
        
        # Text format
        lines = [
            "=" * 70,
            "  DUPLICATE CODE DETECTION REPORT",
            "=" * 70,
            "",
            f"Total blocks analyzed: {len(self.code_blocks)}",
            f"Duplicates found: {len(self.duplicates)}",
            ""
        ]
        
        # Group by clone type
        by_type = defaultdict(list)
        for dup in self.duplicates:
            by_type[dup.clone_type].append(dup)
        
        for clone_type in CloneType:
            dups = by_type.get(clone_type, [])
            if dups:
                lines.append(f"\n[{clone_type.value}] - {len(dups)} found")
                lines.append("-" * 50)
                
                for i, dup in enumerate(dups, 1):
                    lines.append(f"\n  #{i} Similarity: {dup.similarity * 100:.1f}%")
                    lines.append(f"     {dup.description}")
                    lines.append("     Locations:")
                    for block in dup.blocks:
                        lines.append(f"       - {block.file_path}")
                        lines.append(f"         Lines {block.start_line}-{block.end_line}")
                    lines.append(f"     Suggestion: {dup.suggestion}")
        
        if not self.duplicates:
            lines.append("\n[OK] No significant code duplication detected!")
        
        lines.append("\n" + "=" * 70)
        return "\n".join(lines)


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Detect duplicate code in Python files")
    parser.add_argument("path", help="File or directory to analyze")
    parser.add_argument("--min-lines", type=int, default=5, help="Minimum lines for a block")
    parser.add_argument("--threshold", type=float, default=0.8, help="Similarity threshold")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    
    args = parser.parse_args()
    
    detector = DuplicateCodeDetector(
        min_lines=args.min_lines,
        similarity_threshold=args.threshold
    )
    
    if os.path.isfile(args.path):
        detector.analyze_file(args.path)
        detector.detect_duplicates()
    else:
        detector.analyze_directory(args.path)
    
    print(detector.generate_report(args.format))
