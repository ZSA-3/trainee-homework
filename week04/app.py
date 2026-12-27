import json
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

import database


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


def read_title(headers, stream):
    if headers.get_content_type() != "application/json":
        raise ValueError("请使用 application/json 提交待办")

    try:
        length = int(headers.get("Content-Length", "0"))
    except ValueError:
        raise ValueError("Content-Length 必须是整数") from None
    if not 0 < length <= 65536:
        raise ValueError("请求体不能为空，且不能超过 64 KiB")

    data = json.loads(stream.read(length).decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("请提交 JSON 对象")
    title = data.get("title")
    if not isinstance(title, str) or not title.strip() or "\x00" in title:
        raise ValueError("title 必须是非空字符串，且不能包含空字符")
    return title.strip()


class TodoHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/todos":
            self.send_json(404, {"error": "接口不存在"})
            return

        try:
            keyword = read_keyword(url.query)
            todos = database.list_todos(keyword)
        except UnicodeError:
            self.send_json(400, {"error": "请使用 UTF-8 编码"})
            return
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        except sqlite3.Error:
            self.send_json(500, {"error": "读取待办失败"})
            return
        if keyword is not None and not todos:
            self.send_json(404, {"error": "没有匹配的待办"})
            return
        self.send_json(200, todos)

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/todos":
            self.send_json(404, {"error": "接口不存在"})
            return
        if url.query:
            self.send_json(400, {"error": "新增待办请将数据放在请求体里"})
            return

        try:
            title = read_title(self.headers, self.rfile)
            todo = database.add_todo(title)
        except (json.JSONDecodeError, UnicodeError, RecursionError):
            self.send_json(400, {"error": "请提交有效的 UTF-8 JSON"})
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except sqlite3.Error:
            self.send_json(500, {"error": "保存待办失败"})
        else:
            self.send_json(201, todo)


if __name__ == "__main__":
    database.init_db()
    with ThreadingHTTPServer(("127.0.0.1", 8000), TodoHandler) as server:
        print("待办服务已启动 http://127.0.0.1:8000/todos ，按 Ctrl+C 停止")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
