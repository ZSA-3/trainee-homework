import json
import sys

if len(sys.argv) != 2:
    sys.exit("用法：python3 count_departments.py <通讯录.json>")

try:
    with open(sys.argv[1], encoding="utf-8") as file:
        contacts = json.load(file)
except (OSError, ValueError) as error:
    sys.exit(f"无法读取通讯录：{error}")

counts = {}
for contact in contacts:
    department = contact["department"]
    counts[department] = counts.get(department, 0) + 1

for department, count in counts.items():
    print(f"{department}：{count} 人")
