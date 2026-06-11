"""
Database management module for ShellPulse.
Handles SQLite database creation, schema management, and data operations.
"""

import sqlite3
import os
import time
from typing import List, Dict, Optional, Tuple


class Database:
    """SQLite database manager for command history storage."""

    SCHEMA_VERSION = 1

    def __init__(self, db_path: Optional[str] = None):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file. Defaults to ~/.shellpulse/history.db
        """
        if db_path is None:
            home = os.path.expanduser("~")
            db_dir = os.path.join(home, ".shellpulse")
            os.makedirs(db_dir, exist_ok=True)
            db_path = os.path.join(db_dir, "history.db")

        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()

        # Metadata table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        # Command history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT NOT NULL,
                cwd TEXT,
                shell TEXT,
                exit_code INTEGER DEFAULT 0,
                duration REAL DEFAULT 0,
                timestamp REAL NOT NULL,
                session_id TEXT,
                hostname TEXT,
                UNIQUE(command, timestamp)
            )
        """)

        # Create indexes for common queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_commands_timestamp
            ON commands(timestamp DESC)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_commands_command
            ON commands(command)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_commands_shell
            ON commands(shell)
        """)

        # Aliases table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS aliases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alias TEXT NOT NULL UNIQUE,
                command TEXT NOT NULL,
                hits INTEGER DEFAULT 0,
                created_at REAL NOT NULL
            )
        """)

        # Set schema version
        cursor.execute("""
            INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)
        """, (str(self.SCHEMA_VERSION),))

        self.conn.commit()

    def insert_command(
        self,
        command: str,
        cwd: Optional[str] = None,
        shell: Optional[str] = None,
        exit_code: int = 0,
        duration: float = 0,
        timestamp: Optional[float] = None,
        session_id: Optional[str] = None,
        hostname: Optional[str] = None,
    ) -> int:
        """Insert a command record into the database.

        Args:
            command: The shell command string
            cwd: Current working directory when command was run
            shell: Shell type (bash/zsh/fish)
            exit_code: Command exit code
            duration: Command execution duration in seconds
            timestamp: Unix timestamp (defaults to now)
            session_id: Terminal session identifier
            hostname: Machine hostname

        Returns:
            The inserted row ID
        """
        if timestamp is None:
            timestamp = time.time()

        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO commands (command, cwd, shell, exit_code, duration, timestamp, session_id, hostname)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (command, cwd, shell, exit_code, duration, timestamp, session_id, hostname))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # Duplicate entry, skip
            return -1

    def insert_commands_bulk(self, commands: List[Dict]) -> int:
        """Bulk insert multiple command records.

        Args:
            commands: List of command dictionaries

        Returns:
            Number of successfully inserted records
        """
        cursor = self.conn.cursor()
        count = 0
        for cmd in commands:
            try:
                cursor.execute("""
                    INSERT INTO commands (command, cwd, shell, exit_code, duration, timestamp, session_id, hostname)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    cmd.get("command", ""),
                    cmd.get("cwd"),
                    cmd.get("shell"),
                    cmd.get("exit_code", 0),
                    cmd.get("duration", 0),
                    cmd.get("timestamp", time.time()),
                    cmd.get("session_id"),
                    cmd.get("hostname"),
                ))
                count += 1
            except sqlite3.IntegrityError:
                continue
        self.conn.commit()
        return count

    def search_commands(
        self,
        query: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        shell: Optional[str] = None,
        since: Optional[float] = None,
        until: Optional[float] = None,
        cwd: Optional[str] = None,
        exit_code: Optional[int] = None,
    ) -> List[Dict]:
        """Search command history with various filters.

        Args:
            query: Search query (fuzzy match on command text)
            limit: Maximum number of results
            offset: Offset for pagination
            shell: Filter by shell type
            since: Only include commands after this timestamp
            until: Only include commands before this timestamp
            cwd: Filter by working directory
            exit_code: Filter by exit code

        Returns:
            List of command dictionaries
        """
        conditions = []
        params = []

        if query:
            conditions.append("command LIKE ?")
            params.append(f"%{query}%")

        if shell:
            conditions.append("shell = ?")
            params.append(shell)

        if since:
            conditions.append("timestamp >= ?")
            params.append(since)

        if until:
            conditions.append("timestamp <= ?")
            params.append(until)

        if cwd:
            conditions.append("cwd LIKE ?")
            params.append(f"%{cwd}%")

        if exit_code is not None:
            conditions.append("exit_code = ?")
            params.append(exit_code)

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        cursor = self.conn.cursor()
        cursor.execute(f"""
            SELECT * FROM commands
            WHERE {where_clause}
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        """, params + [limit, offset])

        return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> Dict:
        """Get overall statistics about command history.

        Returns:
            Dictionary containing various statistics
        """
        cursor = self.conn.cursor()

        # Total commands
        cursor.execute("SELECT COUNT(*) as count FROM commands")
        total = cursor.fetchone()["count"]

        # Unique commands
        cursor.execute("SELECT COUNT(DISTINCT command) as count FROM commands")
        unique = cursor.fetchone()["count"]

        # Shell distribution
        cursor.execute("""
            SELECT shell, COUNT(*) as count FROM commands
            GROUP BY shell ORDER BY count DESC
        """)
        shell_dist = {row["shell"] or "unknown": row["count"] for row in cursor.fetchall()}

        # Average duration
        cursor.execute("SELECT AVG(duration) as avg FROM commands WHERE duration > 0")
        avg_duration = cursor.fetchone()["avg"] or 0

        # Most used commands (top 20 base commands)
        cursor.execute("""
            SELECT command, COUNT(*) as count FROM commands
            GROUP BY command ORDER BY count DESC LIMIT 20
        """)
        top_commands = [{"command": row["command"], "count": row["count"]} for row in cursor.fetchall()]

        # Commands by hour of day
        cursor.execute("""
            SELECT CAST(strftime('%H', datetime(timestamp, 'unixepoch', 'localtime')) AS INTEGER) as hour,
                   COUNT(*) as count
            FROM commands
            GROUP BY hour ORDER BY hour
        """)
        hourly = {row["hour"]: row["count"] for row in cursor.fetchall()}

        # Failed commands (exit_code != 0)
        cursor.execute("SELECT COUNT(*) as count FROM commands WHERE exit_code != 0")
        failed = cursor.fetchone()["count"]

        # Longest commands (by duration)
        cursor.execute("""
            SELECT command, duration FROM commands
            WHERE duration > 0 ORDER BY duration DESC LIMIT 10
        """)
        longest = [{"command": row["command"], "duration": row["duration"]} for row in cursor.fetchall()]

        # Date range
        cursor.execute("SELECT MIN(timestamp) as earliest, MAX(timestamp) as latest FROM commands")
        range_row = cursor.fetchone()

        return {
            "total_commands": total,
            "unique_commands": unique,
            "shell_distribution": shell_dist,
            "average_duration": round(avg_duration, 2),
            "top_commands": top_commands,
            "hourly_distribution": hourly,
            "failed_commands": failed,
            "longest_commands": longest,
            "date_range": {
                "earliest": range_row["earliest"],
                "latest": range_row["latest"],
            } if range_row["earliest"] else None,
        }

    def get_command_frequency(self, limit: int = 50) -> List[Dict]:
        """Get command frequency analysis.

        Args:
            limit: Maximum number of results

        Returns:
            List of {command, count, avg_duration, fail_rate} dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT
                command,
                COUNT(*) as count,
                AVG(duration) as avg_duration,
                SUM(CASE WHEN exit_code != 0 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as fail_rate
            FROM commands
            GROUP BY command
            ORDER BY count DESC
            LIMIT ?
        """, (limit,))

        return [
            {
                "command": row["command"],
                "count": row["count"],
                "avg_duration": round(row["avg_duration"] or 0, 2),
                "fail_rate": round(row["fail_rate"] or 0, 3),
            }
            for row in cursor.fetchall()
        ]

    def get_pattern_analysis(self) -> Dict:
        """Analyze command usage patterns.

        Returns:
            Dictionary with pattern analysis results
        """
        cursor = self.conn.cursor()

        # Extract base commands (first word)
        cursor.execute("""
            SELECT
                CASE
                    WHEN instr(command, ' ') > 0 THEN substr(command, 1, instr(command, ' ') - 1)
                    ELSE command
                END as base_cmd,
                COUNT(*) as count
            FROM commands
            GROUP BY base_cmd
            ORDER BY count DESC
            LIMIT 30
        """)
        base_commands = [{"command": row["base_cmd"], "count": row["count"]} for row in cursor.fetchall()]

        # Common command chains (pairs of consecutive commands)
        cursor.execute("""
            SELECT
                a.command as cmd1,
                b.command as cmd2,
                COUNT(*) as count
            FROM commands a
            JOIN commands b ON b.timestamp > a.timestamp AND b.timestamp - a.timestamp < 60
            WHERE a.id < b.id
            GROUP BY cmd1, cmd2
            HAVING count > 2
            ORDER BY count DESC
            LIMIT 20
        """)
        chains = [{"cmd1": row["cmd1"], "cmd2": row["cmd2"], "count": row["count"]} for row in cursor.fetchall()]

        # Working directory frequency
        cursor.execute("""
            SELECT cwd, COUNT(*) as count FROM commands
            WHERE cwd IS NOT NULL
            GROUP BY cwd ORDER BY count DESC LIMIT 15
        """)
        cwd_freq = [{"cwd": row["cwd"], "count": row["count"]} for row in cursor.fetchall()]

        return {
            "base_commands": base_commands,
            "common_chains": chains,
            "cwd_frequency": cwd_freq,
        }

    def suggest_aliases(self, min_count: int = 5) -> List[Dict]:
        """Suggest shell aliases based on frequently used long commands.

        Args:
            min_count: Minimum usage count to consider

        Returns:
            List of suggested alias dictionaries
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT command, COUNT(*) as count
            FROM commands
            WHERE LENGTH(command) > 20
            GROUP BY command
            HAVING count >= ?
            ORDER BY count DESC, LENGTH(command) DESC
            LIMIT 20
        """, (min_count,))

        suggestions = []
        for row in cursor.fetchall():
            cmd = row["command"]
            count = row["count"]
            # Generate alias suggestion
            alias = self._generate_alias(cmd)
            if alias:
                suggestions.append({
                    "command": cmd,
                    "alias": alias,
                    "count": count,
                    "savings": (len(cmd) - len(alias)) * count,
                })

        return sorted(suggestions, key=lambda x: x["savings"], reverse=True)

    def _generate_alias(self, command: str) -> Optional[str]:
        """Generate a short alias for a command.

        Args:
            command: The full command string

        Returns:
            A suggested alias string or None
        """
        parts = command.split()
        if not parts:
            return None

        base = os.path.basename(parts[0])
        # Take first 2 chars of base command
        prefix = base[:3].lower()

        # Add significant flags/options
        flags = []
        for part in parts[1:]:
            if part.startswith("--"):
                flag = part[2:5]
                if flag.isalpha():
                    flags.append(flag)
            elif part.startswith("-") and len(part) == 2 and part[1].isalpha():
                flags.append(part[1])

        alias = prefix + "".join(flags[:2])
        return alias if len(alias) >= 2 else None

    def export_data(
        self,
        format: str = "json",
        since: Optional[float] = None,
        until: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> str:
        """Export command history data.

        Args:
            format: Export format (json/csv/markdown)
            since: Start timestamp filter
            until: End timestamp filter
            limit: Maximum records to export

        Returns:
            Formatted string with exported data
        """
        conditions = []
        params = []

        if since:
            conditions.append("timestamp >= ?")
            params.append(since)
        if until:
            conditions.append("timestamp <= ?")
            params.append(until)

        where = " AND ".join(conditions) if conditions else "1=1"
        limit_clause = f"LIMIT {limit}" if limit else ""

        cursor = self.conn.cursor()
        cursor.execute(f"""
            SELECT command, cwd, shell, exit_code, duration, timestamp
            FROM commands WHERE {where}
            ORDER BY timestamp DESC {limit_clause}
        """, params)

        rows = cursor.fetchall()

        if format == "json":
            import json
            data = []
            for row in rows:
                data.append({
                    "command": row["command"],
                    "cwd": row["cwd"],
                    "shell": row["shell"],
                    "exit_code": row["exit_code"],
                    "duration": row["duration"],
                    "timestamp": row["timestamp"],
                })
            return json.dumps(data, indent=2, ensure_ascii=False)

        elif format == "csv":
            import io
            output = io.StringIO()
            output.write("command,cwd,shell,exit_code,duration,timestamp\n")
            for row in rows:
                cmd = row["command"].replace('"', '""')
                cwd = (row["cwd"] or "").replace('"', '""')
                output.write(f'"{cmd}","{cwd}","{row["shell"]}",{row["exit_code"]},{row["duration"]},{row["timestamp"]}\n')
            return output.getvalue()

        elif format == "markdown":
            lines = ["| Command | Shell | Exit Code | Duration | Time |", "|---------|-------|-----------|----------|------|"]
            for row in rows[:50]:
                import datetime
                ts = datetime.datetime.fromtimestamp(row["timestamp"]).strftime("%Y-%m-%d %H:%M")
                cmd = row["command"][:60] + ("..." if len(row["command"]) > 60 else "")
                lines.append(f"| `{cmd}` | {row['shell'] or '-'} | {row['exit_code']} | {row['duration']:.1f}s | {ts} |")
            return "\n".join(lines)

        return ""

    def get_command_count(self) -> int:
        """Get total number of commands in database."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM commands")
        return cursor.fetchone()["count"]

    def close(self):
        """Close database connection."""
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
