import pandas as pd
from datetime import datetime

# Create Sample Excel 1 (Original)
data1 = {
    'ID': [1, 2, 3, 4, 5],
    'Name': ['Alice Johnson', 'Bob Smith', 'Carol White', 'David Brown', 'Eve Davis'],
    'Department': ['HR', 'IT', 'Finance', 'IT', 'Sales'],
    'Salary': [50000, 75000, 65000, 80000, 55000],
    'Hire_Date': ['2020-01-15', '2019-03-22', '2021-05-10', '2018-11-30', '2022-02-14'],
    'Status': ['Active', 'Active', 'Active', 'Active', 'Active']
}

df1 = pd.DataFrame(data1)
df1.to_excel('sample_file_1.xlsx', index=False, sheet_name='Employees')
print("✓ Created sample_file_1.xlsx (Original file with 5 employees)")

# Create Sample Excel 2 (Modified)
# Modifications: 
# - Row 1 (Alice): Salary changed from 50000 to 52000, Status changed
# - Row 2 (Bob): Salary changed from 75000 to 78000
# - Row 3 (Carol): Deleted
# - Row 4 (David): Keep same
# - Row 5 (Eve): Deleted
# - New rows added: 6 and 7

data2 = {
    'ID': [1, 2, 4, 6, 7],
    'Name': ['Alice Johnson', 'Bob Smith', 'David Brown', 'Frank Miller', 'Grace Wilson'],
    'Department': ['HR', 'IT', 'IT', 'Marketing', 'Finance'],
    'Salary': [52000, 78000, 80000, 70000, 68000],
    'Hire_Date': ['2020-01-15', '2019-03-22', '2018-11-30', '2023-01-05', '2023-06-12'],
    'Status': ['Active', 'Active', 'Active', 'Active', 'Active']
}

df2 = pd.DataFrame(data2)
df2.to_excel('sample_file_2.xlsx', index=False, sheet_name='Employees')
print("✓ Created sample_file_2.xlsx (Modified file)")

print("\n📊 Differences Summary:")
print("  • Row 1 (Alice): Salary changed 50000 → 52000")
print("  • Row 2 (Bob): Salary changed 75000 → 78000")
print("  • Row 3 (Carol): DELETED (ID 3)")
print("  • Row 5 (Eve): DELETED (ID 5)")
print("  • Frank Miller (ID 6): ADDED")
print("  • Grace Wilson (ID 7): ADDED")
print("\n✅ Ready to test!")
print("\nRun the comparison with:")
print("  python excel_diff.py sample_file_1.xlsx sample_file_2.xlsx comparison_result.xlsx")
print("\nOr with Claude AI:")
print("  python excel_diff_claude.py sample_file_1.xlsx sample_file_2.xlsx comparison_result.xlsx --claude")
