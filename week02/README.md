# 第 2 周 · Python 入门

## 我的说明

`contacts.json` 是一份示例通讯录。它是一个 JSON 列表，每条记录用 `name` 表示姓名，用 `department` 表示部门。脚本读取这份列表，用字典记录各部门的人数，每读到一条记录就给对应部门加 1。

在仓库根目录运行：

```bash
python3 week02/count_departments.py week02/contacts.json
```

运行输出：

```text
市场部：3 人
技术部：3 人
人事部：1 人
```
