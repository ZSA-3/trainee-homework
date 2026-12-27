import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import database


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
            todos = database.list_todos()
        except sqlite3.Error:
            self.send_json(500, {"error": "读取待办失败"})
            return
        self.send_json(200, todos)


if __name__ == "__main__":
    database.init_db()
    with ThreadingHTTPServer(("127.0.0.1", 8000), TodoHandler) as server:
        print("待办服务已启动 http://127.0.0.1:8000/todos ，按 Ctrl+C 停止")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
