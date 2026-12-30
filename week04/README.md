# 第 4 周 · 阶段一结业项目

截止：2026-12-29 23:59（北京时间）

## 要交什么

待办清单服务，要求见[课程页](https://minrit.github.io/trainee-2027/)「阶段一验收」：

- 用 Python 写，数据存 SQLite
- `GET /todos`、`POST /todos`、`GET /todos?q=关键词`
- 这个文件夹里的 README 要写清楚从零开始怎么跑起来，并附 curl 调用示例
- 至少 5 次能看懂在改什么的提交

## 我的说明

Tickly 是一个待办清单服务，可以在网页上新增、编辑、搜索和勾选待办。后端用 Python 标准库提供 HTTP 接口，SQLite 在本机保存标题、卡片颜色和完成状态，重启服务后仍可查看。

[从零启动](#从零启动) · [前端功能演示](#前端功能演示) · [用 curl 验证接口](#用-curl-验证接口) · [验证数据持久化](#验证数据持久化)

## 从零启动

网页和接口由同一个 Python 服务提供，无需安装 Node.js 或单独启动前端。

### 1. 检查当前终端的环境

服务需要 Python 3.9 或更高版本，且能导入标准库里的 `sqlite3`。Git 用于克隆仓库，curl 用于验证接口。已有源码时可以直接检查 Python 并启动服务。

在 macOS 或 Linux 的终端执行以下命令。Windows 用户请打开 WSL 中的 Linux 终端，在同一发行版里完成检查、启动和接口测试。

```bash
git --version
python3 --version
python3 -c 'import sqlite3; print(sqlite3.sqlite_version)'
curl --version
```

![终端显示 Git、Python 3.12.4、SQLite 3.45.3 和 curl 的版本](demo_images/image01.png)

检查第二条命令输出的 Python 版本是否达到 3.9，第三条应打印 SQLite 的版本号。两者有各自的版本编号。四条命令都成功且 Python 版本符合要求，就可以跳到第 2 步。

### 缺少工具时如何安装

**WSL 和 Ubuntu / Debian**　WSL 提供运行 Linux 的环境，预装工具取决于所选发行版和镜像。即使 Windows 已经安装 Python，也要在 WSL 终端里检查。在 Ubuntu 或 Debian 中缺少工具时运行以下命令。

```bash
sudo apt update
sudo apt install -y git python3 curl
```

**其他 Linux 发行版**　预装内容和包管理器随发行版而异。以 Fedora 为例，可以运行 `sudo dnf install git python3 curl`。

**macOS**　系统通常带有 curl。首次运行 Git 或 Python 命令时，系统可能会提示安装 Apple 命令行工具，可按提示安装，也可以执行 `xcode-select --install`。如果缺少 Python 或版本偏低，可从 [Python 官网](https://www.python.org/downloads/macos/) 下载安装包，安装后重新打开终端。

安装后重新运行上面的四条检查命令。如果发行版提供的 Python 版本偏低，可使用较新的发行版或已安装的新版解释器，例如把后续命令里的 `python3` 换成 `python3.12`。如果导入 `sqlite3` 报错，请检查当前使用的 Python 安装是否包含 SQLite 支持。项目通过 Python 模块操作数据库，无需单独安装 SQLite 命令行工具或第三方 Python 包。

### 2. 获取代码

第一次使用时，打开终端并克隆仓库。已有本地仓库时，直接进入仓库根目录。

```bash
git clone https://github.com/ZSA-3/trainee-homework.git
cd trainee-homework
```

### 3. 启动服务

在仓库根目录启动服务，保持这个终端打开。

```bash
python3 week04/app.py
```

![待办服务启动成功，监听本机 8000 端口](demo_images/image02.png)

看到「待办服务已启动」后，打开 [网页清单](http://127.0.0.1:8000/) 或 [JSON 接口](http://127.0.0.1:8000/todos)。首次启动会自动创建数据库，空清单的 JSON 为 `[]`。按 `Ctrl+C` 停止服务。

如果默认端口 8000 已被占用，可以运行 `python3 week04/app.py --port 8080`，再打开 [8080 端口的清单](http://127.0.0.1:8080/)。下面的网页截图使用 8080 端口，curl 示例使用默认端口 8000。运行命令时请使用启动服务时选择的端口。

## 前端功能演示

### 1. 打开「我的清单」

页面分为「待办事项」和「已完成」两组，标题旁的数字表示各组的事项数量。演示开始时已有「复习 SQL」和「材料整理」两条待办。首次使用时清单为空，可以先按[第 5 步](#5-新增待办事项)添加这两条记录。

![清单首页显示两条待办「复习 SQL」和「材料整理」，已完成数量为 0](demo_images/frontend01.png)

### 2. 勾选完成

点击「复习 SQL」卡片左下角的圆圈，卡片移到「已完成」，标题加上删除线。此时两组各有 1 条记录。再次点击勾选框，事项会回到「待办事项」。

![勾选后，「材料整理」仍在待办区，「复习 SQL」移到已完成区](demo_images/frontend02.png)

### 3. 编辑待办事项

点击「材料整理」卡片右上角的「…」，打开「编辑待办」窗口。这里可以修改标题、选择卡片颜色，也可以点击垃圾桶图标并确认删除。

![编辑待办窗口显示原标题「材料整理」、五种颜色以及取消和保存按钮](demo_images/frontend03.png)

### 4. 保存并查看修改结果

将标题改为「材料整理02」，保留紫色，点击「保存」。原卡片显示新标题，两组的数量保持不变。

![保存后，紫色卡片的标题更新为「材料整理02」](demo_images/frontend04.png)

### 5. 新增待办事项

在「写下新的待办事项…」输入框中填写「去健身」，选择绿色，点击「添加待办」或按回车。新增的绿色卡片出现在「材料整理02」旁边，待办数量从 1 增至 2。

![新增绿色卡片「去健身」后，清单中有 2 条待办和 1 条已完成事项](demo_images/frontend05.png)

### 6. 搜索到匹配的事项

在右上角的搜索框中输入「复习」，页面会同时筛选两组。此时「待办事项」中没有匹配项，「已完成」中仍能找到「复习 SQL」。也可以用快捷键聚焦搜索框，Mac 用 `⌘ K`，Windows 和 Linux 用 `Ctrl K`。

![搜索「复习」后，待办区匹配 0 条，已完成区匹配 1 条「复习 SQL」](demo_images/frontend06.png)

### 7. 搜索无匹配结果

把关键词换成「买牛奶」，两组的匹配数量都变为 0，并分别显示无匹配提示。点击搜索框右侧的「×」清空关键词，即可恢复完整清单。

![搜索「买牛奶」后，待办和已完成两组均显示无匹配结果](demo_images/frontend07.png)

网页搜索只筛选当前页面已加载的记录。若在另一个窗口或终端修改了数据，刷新网页即可读取最新记录。点击页面右上角的月亮图标可以切换深色模式，点击「待办事项」右侧的图标可以切换卡片和列表视图。

## 用 curl 验证接口

以下截图来自一轮独立的接口测试，从空数据库开始，按顺序只新增「复习 SQL」和「材料整理」。如果已经跟着网页演示操作过，实际编号和查询结果会随现有数据变化。`-i` 会同时显示 HTTP 状态码和响应头。

### 1. 新增两条待办

```bash
curl -i http://127.0.0.1:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title":"复习 SQL"}'

curl -i http://127.0.0.1:8000/todos \
  -H 'Content-Type: application/json' \
  -d '{"title":"材料整理"}'
```

`-d` 让 curl 发送 POST 请求。每次成功返回 `201 Created` 和新增的对象，例如第一次会得到 `{"id": 1, "title": "复习 SQL"}`。标题会去掉首尾空白。重复提交相同标题会创建不同的记录。

![新增“复习 SQL”返回 201，编号为 1](demo_images/image03.png)

![新增“材料整理”返回 201，编号为 2](demo_images/image04.png)

### 2. 查看全部待办

```bash
curl -i http://127.0.0.1:8000/todos
```

![重启前查询全部待办，返回 200 和两条记录](demo_images/image05.png)

返回 `200 OK`，结果按编号升序排列。

```json
[
  {"id": 1, "title": "复习 SQL"},
  {"id": 2, "title": "材料整理"}
]
```

### 3. 按标题搜索

```bash
curl -i -G http://127.0.0.1:8000/todos --data-urlencode 'q=复习'
```

![搜索“复习”返回 200，仅匹配编号为 1 的“复习 SQL”](demo_images/image06.png)

`-G` 表示使用 GET 查询，`--data-urlencode` 会对中文参数进行 URL 编码。返回 `200 OK` 和 `[{"id": 1, "title": "复习 SQL"}]`。只要标题中包含关键词就会匹配，英文字母 A–Z 忽略大小写。

### 4. 验证错误处理

**标题只有空格，返回 `400 Bad Request`**

```bash
curl -i http://127.0.0.1:8000/todos \
  -H 'Content-Type: application/json' -d '{"title":"   "}'
```

![空白标题被拒绝，返回 400 和标题校验提示](demo_images/image07.png)

**传入空关键词，返回 `400 Bad Request`**

```bash
curl -i 'http://127.0.0.1:8000/todos?q='
```

![空关键词被拒绝，返回 400 和非空参数提示](demo_images/image08.png)

**搜索“去健身”没有匹配项，返回 `404 Not Found`**

这轮接口测试中尚未添加「去健身」。如果已在网页中添加了这条待办，可以把下方命令中的关键词换成清单里没有的内容，例如「买牛奶」，验证相同的 404 响应。

```bash
curl -i -G http://127.0.0.1:8000/todos --data-urlencode 'q=去健身'
```

![搜索“去健身”返回 404，提示没有匹配的待办](demo_images/image09.png)

错误响应包含 `error` 字段，例如 `{"error": "没有匹配的待办"}`。新增时要求请求体是 UTF-8 JSON 对象，大小不超过 64 KiB，`title` 必须是非空字符串。搜索时只接受一个非空的 `q`。

## 验证数据持久化

1. 在运行服务的终端按 `Ctrl+C`，再执行 `python3 week04/app.py`。
2. 在另一个终端重新执行 `curl -i http://127.0.0.1:8000/todos`。
3. 对比重启前后的列表，两条待办的编号和标题应当一致。

![服务日志显示按 Ctrl+C 停止服务，重新启动后查询成功](demo_images/image10.png)

重启后再次查询，编号 1 的“复习 SQL”和编号 2 的“材料整理”都与[重启前的查询结果](demo_images/image05.png)一致。

![重启后查询返回 200，两条待办的编号和标题均与重启前一致](demo_images/image11.png)

数据库文件固定在 `week04/todos.db`。原表 `todos` 保留两列，`id` 是 SQLite 自动分配的整数主键，`title` 是非空文本。网页新增的 `todo_details` 表按待办编号保存颜色和完成状态。旧记录通过 LEFT JOIN 一起读取，默认未完成。启动时仅在表不存在时建表，写入时提交事务。[week04/.gitignore](.gitignore) 会忽略本地数据库及其临时文件。

网页版使用 `GET /api/todos` 和 `POST /api/todos` 查询和新增，返回值比原接口多出 `color` 和 `completed`。通过 `PATCH /api/todos/{id}` 更新标题、颜色或完成状态，例如请求体 `{"completed": true}` 表示完成，传入 `false` 可以撤销。`DELETE /api/todos/{id}` 删除对应记录。原有 `/todos` 系列接口保持以上示例中的格式。

## 代码结构

- [app.py](app.py) 处理请求、校验输入并返回 JSON。
- [database.py](database.py) 负责建表、写入和查询，使用 SQL 参数绑定传递标题和关键词。
- [static](static/) 包含网页、样式、交互脚本和 SVG 插画。
