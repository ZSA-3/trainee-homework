import argparse
import json
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import database


STATIC = Path(__file__).resolve().with_name("static")
FILES = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/board.js": ("board.js", "text/javascript"),
    "/art.svg": ("art.svg", "image/svg+xml"),
    "/logo.svg": ("logo.svg", "image/svg+xml"),
}


def read_keyword(query):
    if not query:
        return None
    if re.search(r"%(?![0-9a-fA-F]{2})", query):
        raise ValueError("无效的 URL 编码")
    params = parse_qsl(query, keep_blank_values=True, errors="strict")
    if len(params) != 1:
        raise ValueError("只支持一个 q 参数")
    name, value = params[0]
    keyword = value.strip()
    if name != "q" or not keyword or "\x00" in keyword:
        raise ValueError("请提供非空的 q 参数")
    return keyword


def read_json(headers, stream):
    if headers.get_content_type() != "application/json":
        raise ValueError("请使用 application/json 提交待办")
    try:
        length = int(headers.get("Content-Length", "0"))
    except ValueError:
        raise ValueError("Content-Length 必须是整数") from None
    if not 0 < length <= 65536:
        raise ValueError("请求体不能为空，且不能超过 64 KiB")
    try:
        data = json.loads(stream.read(length).decode("utf-8"))
    except (json.JSONDecodeError, UnicodeError, RecursionError):
        raise ValueError("请提交有效的 UTF-8 JSON") from None
    if not isinstance(data, dict):
        raise ValueError("请提交 JSON 对象")
    return data


def validate(data):
    if not data or data.keys() - {"title", "color", "completed"}:
        raise ValueError("请检查待办字段")
    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not title.strip() or "\x00" in title:
            raise ValueError("title 必须是非空字符串，且不能包含空字符")
        data["title"] = title.strip()
        data["title"].encode("utf-8")
    if "completed" in data and not isinstance(data["completed"], bool):
        raise ValueError("completed 必须为布尔值")
    if "color" in data and data["color"] not in database.COLORS:
        raise ValueError("不支持这个颜色")


class TodoHandler(BaseHTTPRequestHandler):
    def send_body(self, status, mime, body):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_body(status, "application/json", body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in FILES:
            name, mime = FILES[url.path]
            try:
                content = (STATIC / name).read_bytes()
            except OSError:
                return self.send_json(404, {"error": "页面文件不存在"})
            return self.send_body(200, mime, content)
        if url.path not in ("/todos", "/api/todos"):
            return self.send_json(404, {"error": "接口不存在"})
        try:
            keyword = read_keyword(url.query)
            todos = database.list_todos(keyword, board=url.path == "/api/todos")
        except UnicodeError:
            return self.send_json(400, {"error": "请使用 UTF-8 编码"})
        except ValueError as error:
            return self.send_json(400, {"error": str(error)})
        except sqlite3.Error:
            return self.send_json(500, {"error": "读取待办失败"})
        if keyword is not None and not todos:
            return self.send_json(404, {"error": "没有匹配的待办"})
        self.send_json(200, todos)

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path not in ("/todos", "/api/todos"):
            return self.send_json(404, {"error": "接口不存在"})
        if url.query:
            return self.send_json(400, {"error": "新增待办请将数据放在请求体里"})
        try:
            data = read_json(self.headers, self.rfile)
            fields = {"title": data.get("title")}
            if url.path == "/api/todos":
                fields["color"] = data.get("color", database.COLORS[0])
            validate(fields)
            todo = database.add_todo(**fields)
        except UnicodeError:
            self.send_json(400, {"error": "请使用有效的 UTF-8 字符"})
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except sqlite3.Error:
            self.send_json(500, {"error": "保存待办失败"})
        else:
            self.send_json(201, todo)

    def do_PATCH(self):
        self.change_todo()

    def do_DELETE(self):
        self.change_todo()

    def change_todo(self):
        match = re.fullmatch(r"/api/todos/([1-9][0-9]{0,18})", self.path)
        if not match or int(match[1]) > 2**63 - 1:
            return self.send_json(404, {"error": "接口不存在"})
        todo_id = int(match[1])
        try:
            if self.command == "DELETE":
                result = {"id": todo_id} if database.delete_todo(todo_id) else None
            else:
                changes = read_json(self.headers, self.rfile)
                validate(changes)
                result = database.update_todo(todo_id, changes)
        except UnicodeError:
            return self.send_json(400, {"error": "请使用有效的 UTF-8 字符"})
        except ValueError as error:
            return self.send_json(400, {"error": str(error)})
        except sqlite3.Error:
            return self.send_json(500, {"error": "更新失败，请重试"})
        if result is None:
            return self.send_json(404, {"error": "待办不存在，请刷新页面"})
        self.send_json(200, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), TodoHandler) as server:
        database.init_db()
        print(f"待办服务已启动 http://127.0.0.1:{server.server_port}/ ，按 Ctrl+C 停止")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
