"""Tests for ShellPulse database module."""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from shellpulse.database import Database


def test_database_creation():
    """Test database and table creation."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = Database(db_path)
        count = db.get_command_count()
        assert count == 0, "New database should be empty"
        db.close()
        print("  ✓ Database creation test passed")
    finally:
        os.unlink(db_path)


def test_insert_and_search():
    """Test command insertion and search."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = Database(db_path)

        # Insert test commands
        db.insert_command("ls -la", shell="bash", exit_code=0, duration=0.1)
        db.insert_command("git status", shell="bash", exit_code=0, duration=0.5)
        db.insert_command("python app.py", shell="zsh", exit_code=1, duration=2.0)

        assert db.get_command_count() == 3, "Should have 3 commands"

        # Test search
        results = db.search_commands(query="git")
        assert len(results) == 1, "Should find 1 git command"
        assert results[0]["command"] == "git status"

        # Test shell filter
        results = db.search_commands(shell="zsh")
        assert len(results) == 1, "Should find 1 zsh command"

        db.close()
        print("  ✓ Insert and search test passed")
    finally:
        os.unlink(db_path)


def test_stats():
    """Test statistics generation."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = Database(db_path)

        # Insert multiple commands
        for i in range(10):
            db.insert_command(f"cmd_{i % 3}", shell="bash", exit_code=i % 5, duration=i * 0.1)

        stats = db.get_stats()
        assert stats["total_commands"] == 10
        assert stats["unique_commands"] == 3
        assert "bash" in stats["shell_distribution"]

        db.close()
        print("  ✓ Statistics test passed")
    finally:
        os.unlink(db_path)


def test_export():
    """Test data export."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = Database(db_path)
        db.insert_command("echo hello", shell="bash")
        db.insert_command("pwd", shell="zsh")

        # JSON export
        json_output = db.export_data(format="json")
        assert "echo hello" in json_output

        # CSV export
        csv_output = db.export_data(format="csv")
        assert "echo hello" in csv_output

        # Markdown export
        md_output = db.export_data(format="markdown")
        assert "echo hello" in md_output

        db.close()
        print("  ✓ Export test passed")
    finally:
        os.unlink(db_path)


def test_alias_suggestion():
    """Test alias suggestion generation."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = Database(db_path)

        # Insert a long command multiple times
        long_cmd = "docker compose -f docker-compose.prod.yml up --build --detach"
        for _ in range(5):
            db.insert_command(long_cmd, shell="bash")

        aliases = db.suggest_aliases(min_count=3)
        assert len(aliases) > 0, "Should suggest at least one alias"

        db.close()
        print("  ✓ Alias suggestion test passed")
    finally:
        os.unlink(db_path)


if __name__ == "__main__":
    print("Running ShellPulse Database Tests...")
    print()
    test_database_creation()
    test_insert_and_search()
    test_stats()
    test_export()
    test_alias_suggestion()
    print()
    print("All tests passed! ✓")
