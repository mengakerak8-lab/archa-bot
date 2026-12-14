import json
import os
import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = os.getenv("DB_PATH", "archa.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                display_name TEXT DEFAULT '',
                tree_theme TEXT DEFAULT 'tungi',
                region TEXT DEFAULT 'Toshkent shahri',
                points INTEGER DEFAULT 0,
                sound_enabled INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_quizzes (
                user_id INTEGER PRIMARY KEY,
                questions_json TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS friend_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                player_id INTEGER NOT NULL,
                player_name TEXT NOT NULL,
                player_nick TEXT DEFAULT '',
                score INTEGER NOT NULL,
                answers_json TEXT NOT NULL,
                ornament_color TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (owner_id, player_id)
            );

            CREATE TABLE IF NOT EXISTS letters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                to_user_id INTEGER NOT NULL,
                from_user_id INTEGER NOT NULL,
                from_name TEXT NOT NULL,
                message TEXT NOT NULL,
                is_anonymous INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Safe migration if upgrading from v1 db
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(friend_attempts)").fetchall()]
        if "player_nick" not in cols:
            conn.execute("ALTER TABLE friend_attempts ADD COLUMN player_nick TEXT DEFAULT ''")
        conn.commit()


def upsert_user(user_id: int, username: str = "", first_name: str = "") -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO users (user_id, username, first_name, display_name) VALUES (?, ?, ?, ?)",
                (user_id, username or "", first_name or "", first_name or "Do'st"),
            )
        else:
            conn.execute(
                "UPDATE users SET username = ?, first_name = ? WHERE user_id = ?",
                (username if username is not None else row["username"], first_name or row["first_name"], user_id),
            )
        conn.commit()
        return dict(conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone())


def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_quiz(user_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT questions_json FROM user_quizzes WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return []
        try:
            return json.loads(row["questions_json"])
        except Exception:
            return []


def save_user_quiz(user_id: int, display_name: str, questions: List[Dict[str, Any]]) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET display_name = ? WHERE user_id = ?",
            (display_name.strip()[:32] or "Do'st", user_id),
        )
        conn.execute(
            """
            INSERT INTO user_quizzes (user_id, questions_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                questions_json = excluded.questions_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, json.dumps(questions, ensure_ascii=False)),
        )
        # Recalculate existing friend attempt scores if question answers changed
        attempts = conn.execute(
            "SELECT id, answers_json FROM friend_attempts WHERE owner_id = ?",
            (user_id,),
        ).fetchall()
        for att in attempts:
            try:
                p_ans = json.loads(att["answers_json"])
                new_score = sum(
                    1
                    for i, q in enumerate(questions)
                    if i < len(p_ans) and int(p_ans[i]) == int(q["correct_idx"])
                )
                conn.execute("UPDATE friend_attempts SET score = ? WHERE id = ?", (new_score, att["id"]))
            except Exception:
                pass
        conn.commit()


def update_user_settings(
    user_id: int,
    display_name: Optional[str] = None,
    tree_theme: Optional[str] = None,
    region: Optional[str] = None,
    sound_enabled: Optional[bool] = None,
) -> None:
    with get_conn() as conn:
        if display_name is not None:
            conn.execute(
                "UPDATE users SET display_name = ? WHERE user_id = ?",
                (display_name.strip()[:32] or "Do'st", user_id),
            )
        if tree_theme is not None:
            conn.execute("UPDATE users SET tree_theme = ? WHERE user_id = ?", (tree_theme, user_id))
        if region is not None:
            conn.execute("UPDATE users SET region = ? WHERE user_id = ?", (region, user_id))
        if sound_enabled is not None:
            conn.execute(
                "UPDATE users SET sound_enabled = ? WHERE user_id = ?",
                (1 if sound_enabled else 0, user_id),
            )
        conn.commit()


def add_points(user_id: int, delta: int) -> int:
    with get_conn() as conn:
        conn.execute("UPDATE users SET points = MAX(0, points + ?) WHERE user_id = ?", (delta, user_id))
        conn.commit()
        row = conn.execute("SELECT points FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return row["points"] if row else 0


def reset_tree(user_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM user_quizzes WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM friend_attempts WHERE owner_id = ?", (user_id,))
        conn.commit()


def save_friend_attempt(
    owner_id: int,
    player_id: int,
    player_name: str,
    player_nick: str,
    player_answers: List[int],
    ornament_color: str,
) -> Dict[str, Any]:
    owner_questions = get_user_quiz(owner_id)
    score = sum(
        1
        for idx, q in enumerate(owner_questions)
        if idx < len(player_answers) and int(q["correct_idx"]) == int(player_answers[idx])
    )
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO friend_attempts (owner_id, player_id, player_name, player_nick, score, answers_json, ornament_color)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(owner_id, player_id) DO UPDATE SET
                player_name = excluded.player_name,
                player_nick = excluded.player_nick,
                score = excluded.score,
                answers_json = excluded.answers_json,
                ornament_color = excluded.ornament_color,
                created_at = CURRENT_TIMESTAMP
            """,
            (owner_id, player_id, player_name, player_nick, score, json.dumps(player_answers), ornament_color),
        )
        conn.execute("UPDATE users SET points = points + 10 WHERE user_id = ?", (owner_id,))
        conn.execute("UPDATE users SET points = points + ? WHERE user_id = ?", (score * 2 + 5, player_id))
        conn.commit()
    return {"score": score, "total": len(owner_questions)}


def get_tree_ornaments(owner_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT player_id, player_name, player_nick, score, ornament_color, created_at
            FROM friend_attempts
            WHERE owner_id = ?
            ORDER BY score DESC, created_at ASC
            """,
            (owner_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_played_trees(player_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT f.owner_id, u.display_name AS owner_name, f.score,
                   (SELECT COUNT(*) FROM friend_attempts fa WHERE fa.owner_id = f.owner_id) AS total_friends
            FROM friend_attempts f
            JOIN users u ON u.user_id = f.owner_id
            WHERE f.player_id = ?
            ORDER BY f.created_at DESC
            """,
            (player_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def add_letter(to_user_id: int, from_user_id: int, from_name: str, message: str, is_anonymous: bool) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO letters (to_user_id, from_user_id, from_name, message, is_anonymous)
            VALUES (?, ?, ?, ?, ?)
            """,
            (to_user_id, from_user_id, from_name, message.strip()[:500], 1 if is_anonymous else 0),
        )
        conn.commit()


def get_letters(user_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, from_name, message, is_anonymous, created_at
            FROM letters
            WHERE to_user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "sender": "Sirli do'st" if r["is_anonymous"] else r["from_name"],
                "message": r["message"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]


def get_region_leaderboard() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT u.region,
                   COUNT(DISTINCT u.user_id) + COALESCE(SUM(
                       (SELECT COUNT(*) FROM friend_attempts f WHERE f.owner_id = u.user_id)
                   ), 0) AS lights
            FROM users u
            GROUP BY u.region
            ORDER BY lights DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_top_trees() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT u.user_id, u.display_name, u.region,
                   COUNT(f.id) AS friends_count
            FROM users u
            LEFT JOIN friend_attempts f ON f.owner_id = u.user_id
            GROUP BY u.user_id
            HAVING friends_count > 0
            ORDER BY friends_count DESC
            LIMIT 50
            """
        ).fetchall()
        return [dict(r) for r in rows]
