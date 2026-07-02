"""
GitHub Integration for PR Review Agent
======================================
Integrates the PR scanner with GitHub Actions and PR workflows.
"""

import os
import json
import requests
from typing import Optional, List, Dict
from pr_scanner import PRCodeScanner, Issue, Severity


class GitHubPRReviewer:
    """Handles GitHub-specific PR review operations."""
    
    def __init__(self):
        self.github_token = os.environ.get("GITHUB_TOKEN")
        self.repo = os.environ.get("GITHUB_REPOSITORY")
        self.pr_number = os.environ.get("GITHUB_PR_NUMBER") or self._get_pr_number()
        self.api_base = "https://api.github.com"
        
    def _get_pr_number(self) -> Optional[str]:
        """Extract PR number from GITHUB_REF."""
        github_ref = os.environ.get("GITHUB_REF", "")
        if "/pull/" in github_ref:
            return github_ref.split("/pull/")[1].split("/")[0]
        return None

    def _make_request(self, method: str, endpoint: str, data: dict = None) -> dict:
        """Make authenticated request to GitHub API."""
        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json"
        }
        url = f"{self.api_base}{endpoint}"
        
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=data)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        response.raise_for_status()
        return response.json() if response.content else {}

    def get_changed_files(self) -> List[str]:
        """Get list of files changed in the PR."""
        if not self.pr_number or not self.repo:
            return []
        
        try:
            files = self._make_request(
                "GET", 
                f"/repos/{self.repo}/pulls/{self.pr_number}/files"
            )
            return [f["filename"] for f in files]
        except Exception as e:
            print(f"Warning: Could not fetch changed files: {e}")
            return []

    def post_review_comment(self, issues: List[Issue]):
        """Post review comments on the PR."""
        if not self.github_token or not self.repo or not self.pr_number:
            print("Missing GitHub configuration. Cannot post review comments.")
            return

        # Create a summary comment
        summary = self._create_summary_comment(issues)
        
        try:
            self._make_request(
                "POST",
                f"/repos/{self.repo}/issues/{self.pr_number}/comments",
                {"body": summary}
            )
            print("✅ Posted review summary to PR")
        except Exception as e:
            print(f"❌ Failed to post comment: {e}")

        # Post inline comments for high-severity issues
        high_severity_issues = [i for i in issues 
                               if i.severity in [Severity.CRITICAL, Severity.HIGH]]
        
        if high_severity_issues:
            self._post_inline_comments(high_severity_issues)

    def _create_summary_comment(self, issues: List[Issue]) -> str:
        """Create a markdown summary comment."""
        if not issues:
            return """## 🤖 PR Code Review - Automated Scan

✅ **No issues detected!**

The automated code scanner did not find any potential issues in this PR.
"""
        
        # Count by severity
        severity_counts = {}
        for issue in issues:
            severity_counts[issue.severity.value] = severity_counts.get(issue.severity.value, 0) + 1
        
        # Build markdown
        md = ["## 🤖 PR Code Review - Automated Scan\n"]
        
        # Summary table
        md.append("### 📊 Summary\n")
        md.append("| Severity | Count |")
        md.append("|----------|-------|")
        
        severity_emojis = {
            "CRITICAL": "🔴 Critical",
            "HIGH": "🟠 High",
            "MEDIUM": "🟡 Medium",
            "LOW": "🔵 Low",
            "INFO": "⚪ Info"
        }
        
        for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]:
            if sev in severity_counts:
                md.append(f"| {severity_emojis[sev]} | {severity_counts[sev]} |")
        
        md.append(f"\n**Total Issues: {len(issues)}**\n")
        
        # Detailed findings (grouped by file)
        md.append("### 📋 Findings\n")
        md.append("<details>")
        md.append("<summary>Click to expand detailed findings</summary>\n")
        
        issues_by_file: Dict[str, List[Issue]] = {}
        for issue in issues:
            if issue.file_path not in issues_by_file:
                issues_by_file[issue.file_path] = []
            issues_by_file[issue.file_path].append(issue)
        
        for file_path, file_issues in issues_by_file.items():
            md.append(f"\n#### 📁 `{file_path}`\n")
            for issue in file_issues:
                emoji = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡",
                        "LOW": "🔵", "INFO": "⚪"}[issue.severity.value]
                md.append(f"- {emoji} **Line {issue.line_number}** [{issue.category}]")
                md.append(f"  - {issue.message}")
                if issue.suggestion:
                    md.append(f"  - 💡 *{issue.suggestion}*")
        
        md.append("\n</details>\n")
        
        # Recommendation
        if severity_counts.get("CRITICAL", 0) > 0:
            md.append("\n> ⛔ **CRITICAL issues found!** Please fix before merging.")
        elif severity_counts.get("HIGH", 0) > 0:
            md.append("\n> ⚠️ **HIGH severity issues found.** Please review before merging.")
        else:
            md.append("\n> ℹ️ Only minor issues found. Consider addressing them when convenient.")
        
        return "\n".join(md)

    def _post_inline_comments(self, issues: List[Issue]):
        """Post inline comments on specific lines."""
        if not self.github_token or not self.repo or not self.pr_number:
            return

        # Get the latest commit SHA
        try:
            pr_info = self._make_request(
                "GET",
                f"/repos/{self.repo}/pulls/{self.pr_number}"
            )
            commit_sha = pr_info.get("head", {}).get("sha")
            
            if not commit_sha:
                return

            comments = []
            for issue in issues[:10]:  # Limit to 10 inline comments
                emoji = "🔴" if issue.severity == Severity.CRITICAL else "🟠"
                body = f"{emoji} **{issue.severity.value}**: {issue.message}"
                if issue.suggestion:
                    body += f"\n\n💡 Suggestion: {issue.suggestion}"
                
                comments.append({
                    "path": issue.file_path,
                    "line": issue.line_number,
                    "body": body
                })

            # Create a review with comments
            review_data = {
                "commit_id": commit_sha,
                "body": "Automated code review findings",
                "event": "COMMENT",
                "comments": comments
            }

            self._make_request(
                "POST",
                f"/repos/{self.repo}/pulls/{self.pr_number}/reviews",
                review_data
            )
            print(f"✅ Posted {len(comments)} inline review comments")
            
        except Exception as e:
            print(f"Warning: Could not post inline comments: {e}")


def run_github_pr_review():
    """Run the PR review in GitHub Actions context."""
    print("🔍 Starting PR Code Review...")
    
    # Initialize scanner
    scanner = PRCodeScanner(".")
    
    # Get changed files from GitHub
    gh_reviewer = GitHubPRReviewer()
    changed_files = gh_reviewer.get_changed_files()
    
    if changed_files:
        print(f"📁 Scanning {len(changed_files)} changed files...")
        scanner.scan_all(changed_files)
    else:
        print("📁 Scanning all code files (couldn't determine changed files)...")
        scanner.scan_all()
    
    # Generate and print report
    report = scanner.generate_report("text")
    print(report)
    
    # Post to GitHub if configured
    if os.environ.get("GITHUB_TOKEN"):
        gh_reviewer.post_review_comment(scanner.issues)
    
    # Return exit code
    critical_high = sum(1 for i in scanner.issues 
                       if i.severity in [Severity.CRITICAL, Severity.HIGH])
    return 1 if critical_high > 0 else 0


if __name__ == "__main__":
    import sys
    sys.exit(run_github_pr_review())
