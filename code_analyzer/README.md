# Code Analyzer - AI-Powered Code Quality Tools

A comprehensive suite of AI-powered tools for detecting code quality issues including duplicate code, redundant methods, and unnecessary variables.

## Features

### 1. Duplicate Code Detector
Identifies code clones using multiple detection strategies:

| Clone Type | Description | Detection Method |
|------------|-------------|------------------|
| **Type 1** | Exact clones (identical code) | Hash-based matching |
| **Type 2** | Renamed clones (same structure, different names) | AST normalization |
| **Type 3** | Near clones (similar with modifications) | Token similarity |
| **Type 4** | Semantic clones (different code, same function) | Behavioral analysis |

### 2. Redundant Method Detector
Finds methods that can be removed or refactored:

- **Unused Methods** - Never called anywhere in codebase
- **Duplicate Methods** - Same implementation, different names
- **Trivial Wrappers** - Methods that just call another method
- **Empty Methods** - Methods with no implementation
- **Super-Only Overrides** - Overrides that only call `super()`

### 3. Unnecessary Variable Detector
Identifies problematic variable usage:

- **Unused Variables** - Declared but never used
- **Write-Only Variables** - Assigned but never read
- **Immediately Returned** - Variables that can be inlined
- **Shadowed Variables** - Variables hiding outer scope
- **Unused Imports** - Imported modules never used
- **Unused Parameters** - Function parameters never used

## Installation

```bash
# No external dependencies required for basic usage
# The tools use Python's built-in ast module

# For the complete feature set:
pip install -r requirements.txt
```

## Quick Start

### Command Line Usage

```powershell
# Analyze a directory with all tools
python -m code_analyzer.unified_analyzer ./src

# Generate JSON report
python -m code_analyzer.unified_analyzer ./src --format json

# Generate HTML report and save to file
python -m code_analyzer.unified_analyzer ./src --format html --output report.html

# Individual tools
python -m code_analyzer.duplicate_detector ./src
python -m code_analyzer.redundant_method_detector ./src
python -m code_analyzer.unnecessary_variable_detector ./src
```

### Python API Usage

```python
from code_analyzer import UnifiedCodeAnalyzer

# Create analyzer with custom settings
analyzer = UnifiedCodeAnalyzer(
    min_duplicate_lines=5,      # Minimum lines for duplicate detection
    similarity_threshold=0.8,   # 80% similarity threshold
    ignore_private_methods=True # Skip _private methods
)

# Analyze a directory
result = analyzer.analyze("./my_project")

# Get summary
print(f"Total issues: {result.total_issues}")
print(f"Duplicates: {len(result.duplicates)}")
print(f"Redundant methods: {len(result.redundant_methods)}")
print(f"Variable issues: {len(result.variable_issues)}")

# Generate reports
text_report = analyzer.generate_report("text")
json_report = analyzer.generate_report("json")
html_report = analyzer.generate_report("html")
```

### Using Individual Detectors

```python
from code_analyzer import DuplicateCodeDetector

# Duplicate detection
detector = DuplicateCodeDetector(min_lines=5, similarity_threshold=0.8)
duplicates = detector.analyze_directory("./src")
print(detector.generate_report())
```

```python
from code_analyzer import RedundantMethodDetector

# Redundant method detection
detector = RedundantMethodDetector(ignore_private=True)
detector.analyze_directory("./src")
print(detector.generate_report())
```

```python
from code_analyzer import UnnecessaryVariableDetector

# Variable analysis
detector = UnnecessaryVariableDetector()
detector.analyze_directory("./src")
print(detector.generate_report())
```

## Configuration Options

### Unified Analyzer

| Option | Default | Description |
|--------|---------|-------------|
| `min_duplicate_lines` | 5 | Minimum lines for a code block to be considered |
| `similarity_threshold` | 0.8 | Threshold (0-1) for near-duplicate detection |
| `ignore_private_methods` | False | Skip methods starting with `_` |
| `ignore_dunder_methods` | True | Skip methods like `__init__`, `__str__` |

### CLI Options

```
usage: unified_analyzer.py [-h] [--format {text,json,html}] [--output OUTPUT]
                           [--min-lines MIN_LINES] [--threshold THRESHOLD]
                           [--include-private]
                           path

positional arguments:
  path                  File or directory to analyze

options:
  -h, --help            show this help message and exit
  --format, -f          Output format: text, json, or html
  --output, -o          Save report to file
  --min-lines           Minimum lines for duplicate detection
  --threshold           Similarity threshold for near-duplicates
  --include-private     Include private methods in analysis
```

## Output Examples

### Text Report
```
================================================================================
    UNIFIED CODE ANALYSIS REPORT
    AI-Powered Code Quality Analysis
================================================================================

  Path Analyzed: ./my_project
  Files Analyzed: 45

--------------------------------------------------------------------------------
  SUMMARY
--------------------------------------------------------------------------------
  [DUP] Duplicate Code Issues:     3
  [RED] Redundant Methods:         7
  [VAR] Variable Issues:           12
  ----------------------------------------
  TOTAL ISSUES:                    22

--------------------------------------------------------------------------------
  CODE HEALTH SCORE
--------------------------------------------------------------------------------
  [################....] 78/100
  Fair. Consider addressing the identified issues.
```

### JSON Report
```json
{
  "path": "./my_project",
  "timestamp": "2024-01-15T10:30:00",
  "files_analyzed": 45,
  "summary": {
    "duplicates": 3,
    "redundant_methods": 7,
    "variable_issues": 12,
    "total": 22
  },
  "duplicates": [...],
  "redundant_methods": [...],
  "variable_issues": [...]
}
```

### HTML Report
Generates a beautiful, interactive HTML report with:
- Health score visualization
- Severity-based color coding
- Detailed issue cards
- Code location links

## Integration with CI/CD

### GitHub Actions

```yaml
name: Code Quality Check

on: [push, pull_request]

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      
      - name: Run Code Analyzer
        run: |
          python -m code_analyzer.unified_analyzer . --format json --output report.json
      
      - name: Check for critical issues
        run: |
          python -c "
          import json
          with open('report.json') as f:
              data = json.load(f)
          if data['summary']['total'] > 50:
              print('Too many code quality issues!')
              exit(1)
          "
```

### Pre-commit Hook

```bash
#!/bin/bash
# .git/hooks/pre-commit

echo "Running code quality analysis..."
python -m code_analyzer.unified_analyzer . --format text

if [ $? -ne 0 ]; then
    echo "Code quality check failed!"
    exit 1
fi
```

## Understanding Results

### Severity Levels

| Level | Meaning | Action |
|-------|---------|--------|
| **HIGH** | Critical issues affecting maintainability | Fix immediately |
| **MEDIUM** | Important issues to address | Fix before merge |
| **LOW** | Minor improvements | Fix when convenient |

### Health Score

| Score | Rating | Meaning |
|-------|--------|---------|
| 90-100 | Excellent | Clean, well-structured code |
| 80-89 | Good | Minor improvements possible |
| 70-79 | Fair | Several issues to address |
| 60-69 | Needs Work | Significant refactoring needed |
| <60 | Critical | Major code quality problems |

## How It Works

### Duplicate Detection Algorithm
1. **Parse** source files into AST
2. **Extract** code blocks (functions, methods, logical blocks)
3. **Normalize** code (remove whitespace, comments)
4. **Hash** normalized code for exact matches
5. **Tokenize** and compare for near-matches
6. **Normalize AST** for structural comparison
7. **Report** grouped duplicates with suggestions

### Redundant Method Detection
1. **Extract** all method definitions via AST
2. **Track** all method calls across codebase
3. **Compare** method bodies for similarity
4. **Identify** patterns (wrapper, empty, super-only)
5. **Report** with refactoring suggestions

### Variable Analysis
1. **Build** scope tree from AST
2. **Track** variable assignments and reads
3. **Identify** variables with no reads
4. **Detect** shadowing and redundant assignments
5. **Report** with cleanup suggestions

## Best Practices

1. **Run regularly** - Integrate into CI/CD pipeline
2. **Set thresholds** - Adjust settings for your project
3. **Prioritize** - Focus on HIGH severity issues first
4. **Review suggestions** - Some findings may be intentional
5. **Track trends** - Monitor health score over time

## Limitations

- Currently supports **Python** files only
- May report false positives for:
  - Test fixtures
  - Protocol/interface methods
  - Framework-required methods
- Large codebases may require increased timeout

## Contributing

Contributions welcome! Areas for improvement:
- Support for additional languages (JavaScript, TypeScript, Java)
- Machine learning-based semantic clone detection
- IDE integrations
- Performance optimizations

## License

MIT License - Feel free to use and modify.
