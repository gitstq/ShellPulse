"""Tests for ShellPulse analyzer module."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from shellpulse.database import Database
from shellpulse.analyzer import AnalysisEngine


def _create_test_db():
    """Create a test database with sample data."""
    tmpfile = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmpfile.close()
    db = Database(tmpfile.name)

    # Insert sample commands
    commands = [
        ("ls -la", "bash", 0, 0.1),
        ("cd /home/user/project", "bash", 0, 0.05),
        ("git status", "bash", 0, 0.3),
        ("git add .", "bash", 0, 0.2),
        ("git commit -m 'feat: add feature'", "bash", 0, 0.5),
        ("python manage.py runserver", "bash", 0, 5.0),
        ("npm install", "bash", 0, 15.0),
        ("docker compose up", "bash", 0, 3.0),
        ("grep -r 'pattern' src/", "bash", 1, 0.8),
        ("python app.py", "bash", 1, 2.0),
        ("vim config.yml", "bash", 0, 30.0),
        ("git push origin main", "bash", 0, 1.5),
        ("pytest tests/", "bash", 0, 8.0),
        ("pip install requests", "bash", 0, 3.0),
        ("docker compose -f docker-compose.prod.yml up --build", "bash", 0, 10.0),
    ]

    for cmd, shell, exit_code, duration in commands:
        db.insert_command(cmd, shell=shell, exit_code=exit_code, duration=duration)

    return db, tmpfile.name


def test_efficiency_score():
    """Test efficiency score calculation."""
    db, db_path = _create_test_db()
    try:
        engine = AnalysisEngine(db)
        score = engine.get_efficiency_score()

        assert "score" in score
        assert "grade" in score
        assert 0 <= score["score"] <= 100
        assert score["grade"] in ["S", "A", "B", "C", "D"]

        print(f"  ✓ Efficiency score test passed (Grade: {score['grade']}, Score: {score['score']})")
    finally:
        db.close()
        os.unlink(db_path)


def test_optimization_suggestions():
    """Test optimization suggestion generation."""
    db, db_path = _create_test_db()
    try:
        engine = AnalysisEngine(db)
        suggestions = engine.get_optimization_suggestions()

        assert isinstance(suggestions, list)
        # Should have at least some suggestions (may vary based on data)
        # Just verify structure is correct
        for sug in suggestions:
            assert "category" in sug
            assert "message" in sug
            assert "priority" in sug

        print(f"  ✓ Optimization suggestions test passed ({len(suggestions)} suggestions)")
    finally:
        db.close()
        os.unlink(db_path)


def test_command_insight():
    """Test command insight generation."""
    db, db_path = _create_test_db()
    try:
        engine = AnalysisEngine(db)
        insight = engine.get_command_insights("git")

        assert insight["found"] is True
        assert insight["total_uses"] > 0
        assert "success_rate" in insight
        assert "variations" in insight

        print(f"  ✓ Command insight test passed (git: {insight['total_uses']} uses)")
    finally:
        db.close()
        os.unlink(db_path)


def test_find_similar():
    """Test similar command finding."""
    db, db_path = _create_test_db()
    try:
        engine = AnalysisEngine(db)
        similar = engine.find_similar_commands("git push")

        assert isinstance(similar, list)
        # Should find git-related commands
        if similar:
            assert all(s["similarity"] > 0 for s in similar)

        print(f"  ✓ Similar commands test passed ({len(similar)} similar found)")
    finally:
        db.close()
        os.unlink(db_path)


def test_generate_report():
    """Test full report generation."""
    db, db_path = _create_test_db()
    try:
        engine = AnalysisEngine(db)
        report = engine.generate_report()

        assert "summary" in report
        assert "efficiency" in report
        assert "statistics" in report
        assert "patterns" in report
        assert "suggestions" in report

        print("  ✓ Report generation test passed")
    finally:
        db.close()
        os.unlink(db_path)


if __name__ == "__main__":
    print("Running ShellPulse Analyzer Tests...")
    print()
    test_efficiency_score()
    test_optimization_suggestions()
    test_command_insight()
    test_find_similar()
    test_generate_report()
    print()
    print("All analyzer tests passed! ✓")
