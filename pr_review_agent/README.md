# 🔍 PR Code Review Subagent

An intelligent code review agent that automatically scans your code during PR creation and identifies potential issues.

## Features

### Security Scanning
- 🔐 Hardcoded secrets/credentials detection
- 💉 SQL injection vulnerability detection
- 🖥️ Command injection risks
- 🔓 Insecure deserialization
- 🔑 Weak cryptography usage
- 🐛 Debug mode detection

### Code Quality Analysis
- 📏 Line length checks
- 📝 TODO/FIXME tracking
- 💬 Commented code detection
- 🔢 Magic number identification
- 📚 Missing docstrings

### Bug Pattern Detection
- ❌ None comparison issues
- 🔄 Mutable default arguments
- ⚠️ Bare exception handling
- ✅ Assert misuse for validation
- ♾️ Infinite loop detection

### Performance Analysis
- 🐢 Inefficient string concatenation
- 🔁 Nested loop complexity
- 💾 Memory-heavy file operations
- 🌐 Global variable usage
- 📦 Import placement issues

### Python-Specific (AST-based)
- 📊 Cyclomatic complexity calculation
- 🗑️ Unused import detection
- 📝 Function argument count
- ❗ Syntax error detection

## Installation

### Option 1: Direct Usage

```bash
cd pr_review_agent
python pr_scanner.py --path /path/to/repo
```

### Option 2: Pre-commit Hook

```bash
# Copy to git hooks
cp pr_review_agent/pre_commit_hook.py .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

### Option 3: GitHub Actions

The workflow file `.github/workflows/pr-review.yml` is already configured. It will:
1. Run on every PR to main/master/develop
2. Scan changed files
3. Post review comments directly on the PR
4. Upload detailed reports as artifacts

## Usage

### Command Line

```bash
# Scan all files
python pr_scanner.py --all

# Scan specific files
python pr_scanner.py --files src/main.py src/utils.py

# Output as JSON
python pr_scanner.py --all --format json

# Scan specific directory
python pr_scanner.py --path /path/to/project --all
```

### Python API

```python
from pr_review_agent import PRCodeScanner, Severity

# Initialize scanner
scanner = PRCodeScanner("/path/to/repo")

# Scan all files
issues = scanner.scan_all()

# Or scan specific files
issues = scanner.scan_all(["src/main.py", "src/utils.py"])

# Generate report
print(scanner.generate_report())

# Get JSON report
json_report = scanner.generate_report("json")

# Filter by severity
critical_issues = [i for i in issues if i.severity == Severity.CRITICAL]
```

### Pre-commit Integration

Add to your `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: pr-review-scan
        name: PR Code Review Scan
        entry: python pr_review_agent/pre_commit_hook.py
        language: python
        types: [python]
        pass_filenames: false
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GITHUB_TOKEN` | GitHub API token for posting comments | For GitHub integration |
| `GITHUB_REPOSITORY` | Repository in `owner/repo` format | Auto-set in Actions |
| `GITHUB_PR_NUMBER` | Pull request number | Auto-set in Actions |

### Severity Levels

| Level | Description | Action |
|-------|-------------|--------|
| 🔴 CRITICAL | Security vulnerabilities, syntax errors | Block merge |
| 🟠 HIGH | Major bugs, security concerns | Block merge |
| 🟡 MEDIUM | Code quality issues, performance | Review recommended |
| 🔵 LOW | Minor issues, style concerns | Optional fix |
| ⚪ INFO | Informational notes | No action required |

## Example Output

```
============================================================
🔍 PR CODE REVIEW REPORT
============================================================

📊 SUMMARY:
  🔴 CRITICAL: 1
  🟠 HIGH: 2
  🟡 MEDIUM: 3
  🔵 LOW: 5

  Total Issues: 11

------------------------------------------------------------

📋 DETAILED FINDINGS:

📁 src/database.py
----------------------------------------

  🔴 [CRITICAL] Line 45
     Category: Security
     Issue: Potential SQL injection vulnerability
     💡 Suggestion: Use parameterized queries with placeholders
     Code: cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")

  🟠 [HIGH] Line 12
     Category: Security
     Issue: Potential hardcoded secret/credential detected
     💡 Suggestion: Use environment variables or a secrets manager instead
     Code: API_KEY = "sk-1234567890abcdef"

============================================================

⚠️  RECOMMENDATION: Fix CRITICAL and HIGH severity issues before merging!
```

## Extending the Scanner

### Add Custom Rules

```python
from pr_review_agent import PRCodeScanner, Issue, Severity

class CustomScanner(PRCodeScanner):
    def _scan_custom_rules(self, file_path, content, lines):
        """Add your custom scanning rules."""
        for line_num, line in enumerate(lines, 1):
            if "my_deprecated_function" in line:
                self.issues.append(Issue(
                    file_path=file_path,
                    line_number=line_num,
                    severity=Severity.MEDIUM,
                    category="Deprecation",
                    message="Using deprecated function",
                    suggestion="Use new_function() instead"
                ))
    
    def scan_all(self, files=None):
        # Run parent scan
        super().scan_all(files)
        # Run custom rules
        for file in files or self._get_all_code_files():
            with open(file) as f:
                content = f.read()
                self._scan_custom_rules(file, content, content.split('\n'))
        return self.issues
```

## Integration with CI/CD

### Jenkins

```groovy
pipeline {
    agent any
    stages {
        stage('Code Review') {
            steps {
                sh 'python pr_review_agent/pr_scanner.py --all'
            }
        }
    }
}
```

### GitLab CI

```yaml
code-review:
  script:
    - python pr_review_agent/pr_scanner.py --all --format json > review.json
  artifacts:
    reports:
      codequality: review.json
```

### Azure DevOps

```yaml
- task: PythonScript@0
  inputs:
    scriptSource: 'filePath'
    scriptPath: 'pr_review_agent/pr_scanner.py'
    arguments: '--all'
```

## License

MIT License - Feel free to use and modify as needed.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Run the scanner on your changes (eat your own dog food!)
4. Submit a PR

---

Made with ❤️ for better code quality
