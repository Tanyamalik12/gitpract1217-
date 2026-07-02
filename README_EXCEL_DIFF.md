# Excel File Comparison Tool

This tool compares two Excel files and generates a detailed diff report with color-coded differences.

## Features

- **Deletions Sheet (RED)**: Rows that exist in File 1 but not in File 2
- **Additions Sheet (GREEN)**: Rows that exist in File 2 but not in File 1
- **Modifications Sheet**: Cell-level changes between files with old values (RED) and new values (GREEN)
- **Summary Sheet**: Statistics and overview of all changes

## Installation

1. Install required packages:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage
```bash
python excel_diff.py original.xlsx new.xlsx diff_output.xlsx
```

### Arguments
- `original.xlsx` - First Excel file (original/base file)
- `new.xlsx` - Second Excel file (new/modified file)
- `diff_output.xlsx` - Output file with color-coded differences (optional, defaults to `excel_diff_output.xlsx`)

### Example
```bash
python excel_diff.py employees_old.xlsx employees_new.xlsx comparison.xlsx
```

## Output Format

The output Excel file contains 4 sheets:

### 1. Deletions (Red)
Shows all rows that were deleted (present in File 1 but not in File 2)

### 2. Additions (Green)
Shows all rows that were added (present in File 2 but not in File 1)

### 3. Modifications
Shows cell-level changes:
- **Column 1**: Row Index
- **Column 2**: Column Name that changed
- **Column 3**: Old Value (RED background)
- **Column 4**: New Value (GREEN background)

### 4. Summary
Overview statistics including:
- Total rows in each file
- Number of deletions
- Number of additions
- Number of modifications

## Color Coding

- 🟢 **GREEN (#C6EFCE)**: Additions or new values
- 🔴 **RED (#FFC7CE)**: Deletions or old values

## Notes

- The tool compares entire rows by index
- If row indices match, it performs cell-level comparison
- Works with .xlsx and .xls files
- Preserves all data types from the original files
