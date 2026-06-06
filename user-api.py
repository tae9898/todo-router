#!/usr/bin/env python3
"""사용자 조회 API 서버 - Telegram Notion Todo Router 다중 사용자 지원"""
import json
import sqlite3
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.db")
PORT = 9999


class UserAPIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/lookup":
            params = parse_qs(parsed.query)
            chat_id = params.get("chat_id", [""])[0]
            if not chat_id:
                self.send_json({"error": "chat_id required"}, 400)
                return

            conn = sqlite3.connect(DB_PATH)
            row = conn.execute(
                "SELECT chat_id, display_name, notion_api_key, notion_database_id, approved FROM users WHERE chat_id=?",
                (chat_id,),
            ).fetchone()
            conn.close()

            if row and row[4] == 1:
                self.send_json({
                    "userStatus": "approved",
                    "chat_id": row[0],
                    "display_name": row[1],
                    "notion_api_key": row[2],
                    "notion_database_id": row[3],
                })
            else:
                self.send_json({"userStatus": "unknown"})

        elif parsed.path == "/health":
            self.send_json({"status": "ok"})
        else:
            self.send_json({"error": "not found"}, 404)

    def send_json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass  # suppress request logs


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", PORT), UserAPIHandler)
    print(f"User API listening on http://127.0.0.1:{PORT}")
    server.serve_forever()
