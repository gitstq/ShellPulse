"""Tests for ShellPulse importer module."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from shellpulse.importer import HistoryImporter


def test_parse_bash_plain():
    """Test parsing plain bash history."""
    importer = HistoryImporter()
    content = """ls -la
cd /home/user
git status
echo "hello world"
"""
    commands = importer._parse_bash(content)
    assert len(commands) == 4
    assert commands[0]["command"] == "ls -la"
    assert commands[0]["shell"] == "bash"
    print("  ✓ Bash plain format test passed")


def test_parse_bash_timestamped():
    """Test parsing bash history with timestamps."""
    importer = HistoryImporter()
    content = """1700000000
ls -la
1700000100
git status
"""
    commands = importer._parse_bash(content)
    assert len(commands) == 2
    assert commands[0]["timestamp"] == 1700000000
    print("  ✓ Bash timestamped format test passed")


def test_parse_zsh():
    """Test parsing zsh extended history."""
    importer = HistoryImporter()
    content = """: 1700000000:0;ls -la
: 1700000100:0;git status
: 1700000200:0;cd /home/user
"""
    commands = importer._parse_zsh(content)
    assert len(commands) == 3
    assert commands[0]["command"] == "ls -la"
    assert commands[0]["shell"] == "zsh"
    assert commands[0]["timestamp"] == 1700000000
    print("  ✓ Zsh format test passed")


def test_parse_fish():
    """Test parsing fish history."""
    importer = HistoryImporter()
    content = """- cmd: ls -la
  when: 1700000000
- cmd: git status
  when: 1700000100
  path: /home/user
"""
    commands = importer._parse_fish(content)
    assert len(commands) == 2
    assert commands[0]["command"] == "ls -la"
    assert commands[0]["shell"] == "fish"
    assert commands[1]["cwd"] == "/home/user"
    print("  ✓ Fish format test passed")


def test_empty_input():
    """Test handling empty input."""
    importer = HistoryImporter()
    assert len(importer._parse_bash("")) == 0
    assert len(importer._parse_zsh("")) == 0
    assert len(importer._parse_fish("")) == 0
    print("  ✓ Empty input test passed")


def test_skip_comments():
    """Test that comments are skipped."""
    importer = HistoryImporter()
    content = """# This is a comment
ls -la
# Another comment
git status
"""
    commands = importer._parse_bash(content)
    assert len(commands) == 2
    print("  ✓ Comment skipping test passed")


if __name__ == "__main__":
    print("Running ShellPulse Importer Tests...")
    print()
    test_parse_bash_plain()
    test_parse_bash_timestamped()
    test_parse_zsh()
    test_parse_fish()
    test_empty_input()
    test_skip_comments()
    print()
    print("All importer tests passed! ✓")
