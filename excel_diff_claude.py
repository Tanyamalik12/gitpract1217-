import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import sys
from pathlib import Path
import os
from anthropic import Anthropic

def compare_excel_files_with_claude(file1_path, file2_path, output_path, use_claude=False):
    """
    Compare two Excel files and create a diff output with color coding.
    Optionally uses Claude API for intelligent analysis.
    
    Args:
        file1_path: Path to the first Excel file (original)
        file2_path: Path to the second Excel file (new)
        output_path: Path to save the diff output Excel file
        use_claude: Whether to use Claude API for analysis
    """
    
    # Read Excel files
    print(f"Reading {file1_path}...")
    df1 = pd.read_excel(file1_path)
    print(f"Reading {file2_path}...")
    df2 = pd.read_excel(file2_path)
    
    print(f"File 1 shape: {df1.shape}")
    print(f"File 2 shape: {df2.shape}")
    
    # Create output workbook with multiple sheets
    output_wb = openpyxl.Workbook()
    output_wb.remove(output_wb.active)
    
    # Define colors and styles
    green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Sheet 1: Deleted rows (in File 1 but not in File 2)
    print("\nFinding deleted rows...")
    ws_deleted = output_wb.create_sheet("Deletions", 0)
    deleted_rows = df1[~df1.index.isin(df2.index)]
    
    if len(deleted_rows) > 0:
        # Write headers
        for col_idx, col_name in enumerate(df1.columns, 1):
            cell = ws_deleted.cell(row=1, column=col_idx, value=col_name)
            cell.fill = header_fill
            cell.font = header_font
            cell.border = border
        
        # Write deleted data
        for row_idx, (_, row_data) in enumerate(deleted_rows.iterrows(), 2):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_deleted.cell(row=row_idx, column=col_idx, value=value)
                cell.fill = red_fill
                cell.border = border
        
        # Adjust column width
        for col_idx in range(1, len(df1.columns) + 1):
            ws_deleted.column_dimensions[get_column_letter(col_idx)].width = 20
        
        print(f"Found {len(deleted_rows)} deleted rows")
    else:
        ws_deleted.append(["No deletions found"])
    
    # Sheet 2: Added rows (in File 2 but not in File 1)
    print("Finding added rows...")
    ws_added = output_wb.create_sheet("Additions", 1)
    added_rows = df2[~df2.index.isin(df1.index)]
    
    if len(added_rows) > 0:
        # Write headers
        for col_idx, col_name in enumerate(df2.columns, 1):
            cell = ws_added.cell(row=1, column=col_idx, value=col_name)
            cell.fill = header_fill
            cell.font = header_font
            cell.border = border
        
        # Write added data
        for row_idx, (_, row_data) in enumerate(added_rows.iterrows(), 2):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_added.cell(row=row_idx, column=col_idx, value=value)
                cell.fill = green_fill
                cell.border = border
        
        # Adjust column width
        for col_idx in range(1, len(df2.columns) + 1):
            ws_added.column_dimensions[get_column_letter(col_idx)].width = 20
        
        print(f"Found {len(added_rows)} added rows")
    else:
        ws_added.append(["No additions found"])
    
    # Sheet 3: Modified rows (content changes in common rows)
    print("Finding modified rows...")
    ws_modified = output_wb.create_sheet("Modifications", 2)
    
    # Get common indices
    common_indices = df1.index.intersection(df2.index)
    modifications = []
    
    if len(common_indices) > 0:
        for idx in common_indices:
            row1 = df1.loc[idx]
            row2 = df2.loc[idx]
            
            if not row1.equals(row2):
                modifications.append({
                    'index': idx,
                    'row1': row1,
                    'row2': row2
                })
        
        if modifications:
            # Write headers
            headers = ['Row Index', 'Column', 'Old Value', 'New Value']
            for col_idx, col_name in enumerate(headers, 1):
                cell = ws_modified.cell(row=1, column=col_idx, value=col_name)
                cell.fill = header_fill
                cell.font = header_font
                cell.border = border
            
            # Write modifications
            row_idx = 2
            for mod in modifications:
                for col_name in df1.columns:
                    if mod['row1'][col_name] != mod['row2'][col_name]:
                        old_val = mod['row1'][col_name]
                        new_val = mod['row2'][col_name]
                        
                        # Index
                        cell = ws_modified.cell(row=row_idx, column=1, value=mod['index'])
                        cell.border = border
                        
                        # Column name
                        cell = ws_modified.cell(row=row_idx, column=2, value=col_name)
                        cell.border = border
                        
                        # Old value (red)
                        cell = ws_modified.cell(row=row_idx, column=3, value=old_val)
                        cell.fill = red_fill
                        cell.border = border
                        
                        # New value (green)
                        cell = ws_modified.cell(row=row_idx, column=4, value=new_val)
                        cell.fill = green_fill
                        cell.border = border
                        
                        row_idx += 1
            
            # Adjust column width
            for col_idx in range(1, 5):
                ws_modified.column_dimensions[get_column_letter(col_idx)].width = 25
            
            print(f"Found {len(modifications)} modified rows")
        else:
            ws_modified.append(["No modifications found"])
    else:
        ws_modified.append(["No common rows found"])
    
    # Sheet 4: Summary
    print("Creating summary...")
    ws_summary = output_wb.create_sheet("Summary", 3)
    summary_data = [
        ["Excel File Comparison Report"],
        [],
        ["File 1 (Original)", file1_path],
        ["File 2 (New)", file2_path],
        [],
        ["Statistics"],
        ["Total rows in File 1", len(df1)],
        ["Total rows in File 2", len(df2)],
        ["Deleted rows", len(deleted_rows)],
        ["Added rows", len(added_rows)],
        ["Modified rows", len(modifications)],
    ]
    
    # Add Claude insights if enabled
    if use_claude:
        print("\n🤖 Generating Claude AI insights...")
        insights = get_claude_insights(file1_path, file2_path, df1, df2, deleted_rows, added_rows, modifications)
        summary_data.extend([
            [],
            ["Claude AI Analysis"],
            ["Insights", insights]
        ])
    
    for row_idx, row_data in enumerate(summary_data, 1):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws_summary.cell(row=row_idx, column=col_idx, value=value)
            if row_idx == 1:
                cell.font = Font(bold=True, size=14)
            elif row_idx in [6, 13]:
                cell.font = Font(bold=True)
            cell.border = border
            if col_idx == 2 and isinstance(value, str) and len(value) > 50:
                cell.alignment = Alignment(wrap_text=True)
    
    ws_summary.column_dimensions['A'].width = 25
    ws_summary.column_dimensions['B'].width = 70
    
    # Save output file
    output_wb.save(output_path)
    print(f"\n✓ Diff output saved to: {output_path}")
    print("\nColor coding:")
    print("  🟢 GREEN = Additions/New values")
    print("  🔴 RED = Deletions/Old values")

def get_claude_insights(file1, file2, df1, df2, deleted_rows, added_rows, modifications):
    """
    Get intelligent insights from Claude API about the changes.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return "Claude API key not set. Set ANTHROPIC_API_KEY environment variable to enable AI insights."
    
    try:
        client = Anthropic()
        
        # Prepare summary for Claude
        summary = f"""
Analyze these Excel file changes:

File 1 ({file1}): {len(df1)} rows, Columns: {', '.join(df1.columns.tolist()[:5])}...
File 2 ({file2}): {len(df2)} rows, Columns: {', '.join(df2.columns.tolist()[:5])}...

Changes:
- Deleted rows: {len(deleted_rows)}
- Added rows: {len(added_rows)}
- Modified rows: {len(modifications)}

Deleted sample (first 2):
{deleted_rows.head(2).to_string() if len(deleted_rows) > 0 else "None"}

Added sample (first 2):
{added_rows.head(2).to_string() if len(added_rows) > 0 else "None"}

Modified sample (first 3):
{str(modifications[:3]) if modifications else "None"}

Provide a brief analysis (2-3 sentences) of what changed and any patterns you notice.
"""
        
        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=300,
            messages=[
                {"role": "user", "content": summary}
            ]
        )
        
        return message.content[0].text
    except Exception as e:
        return f"Error getting Claude insights: {str(e)}"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python excel_diff_claude.py <file1> <file2> [output_file] [--claude]")
        print("\nExample:")
        print("  python excel_diff_claude.py original.xlsx new.xlsx diff_output.xlsx")
        print("  python excel_diff_claude.py original.xlsx new.xlsx diff_output.xlsx --claude")
        print("\nOptions:")
        print("  --claude: Enable Claude API analysis (requires ANTHROPIC_API_KEY)")
        sys.exit(1)
    
    file1 = sys.argv[1]
    file2 = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else "excel_diff_output.xlsx"
    use_claude = '--claude' in sys.argv
    
    # Validate input files exist
    if not Path(file1).exists():
        print(f"Error: File '{file1}' not found")
        sys.exit(1)
    if not Path(file2).exists():
        print(f"Error: File '{file2}' not found")
        sys.exit(1)
    
    compare_excel_files_with_claude(file1, file2, output, use_claude)
