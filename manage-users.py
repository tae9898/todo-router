#!/usr/bin/env python3
"""사용자 관리 CLI - Telegram Notion Todo Router 다중 사용자 관리"""
import sqlite3
import sys
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.db")


def get_conn():
    return sqlite3.connect(DB_PATH)


def cmd_add(args):
    if len(args) != 4:
        print("사용법: python3 manage-users.py add <chat_id> <이름> <notion_api_key> <notion_db_id>")
        sys.exit(1)
    chat_id, name, notion_key, notion_db = args
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO users (chat_id, display_name, notion_api_key, notion_database_id, approved) VALUES (?, ?, ?, ?, 1)",
            (chat_id, name, notion_key, notion_db),
        )
        conn.commit()
        print(f"✅ 사용자 추가됨: {name} ({chat_id})")
    except sqlite3.IntegrityError:
        print(f"❌ 이미 존재하는 chat_id: {chat_id}")
        sys.exit(1)
    finally:
        conn.close()


def cmd_list(_args):
    conn = get_conn()
    rows = conn.execute("SELECT chat_id, display_name, approved, created_at FROM users").fetchall()
    conn.close()
    if not rows:
        print("등록된 사용자가 없습니다.")
        return
    print(f"{'chat_id':<15} {'이름':<10} {'승인':<5} {'등록일'}")
    print("-" * 50)
    for row in rows:
        approved = "✅" if row[2] else "❌"
        print(f"{row[0]:<15} {row[1]:<10} {approved:<5} {row[3]}")


def cmd_remove(args):
    if len(args) != 1:
        print("사용법: python3 manage-users.py remove <chat_id>")
        sys.exit(1)
    chat_id = args[0]
    conn = get_conn()
    cur = conn.execute("DELETE FROM users WHERE chat_id = ?", (chat_id,))
    conn.commit()
    if cur.rowcount > 0:
        print(f"✅ 사용자 삭제됨: {chat_id}")
    else:
        print(f"❌ 사용자를 찾을 수 없음: {chat_id}")
    conn.close()


def main():
    if len(sys.argv) < 2:
        print("사용법: python3 manage-users.py <add|list|remove> [args...]")
        print()
        print("  add <chat_id> <이름> <notion_api_key> <notion_db_id>  사용자 등록")
        print("  list                                                  전체 사용자 목록")
        print("  remove <chat_id>                                      사용자 삭제")
        sys.exit(1)

    cmd = sys.argv[1]
    args = sys.argv[2:]

    if cmd == "add":
        cmd_add(args)
    elif cmd == "list":
        cmd_list(args)
    elif cmd == "remove":
        cmd_remove(args)
    else:
        print(f"알 수 없는 명령: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
