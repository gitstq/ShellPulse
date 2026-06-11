"""
History import module for ShellPulse.
Supports importing command history from bash, zsh, and fish shells.
"""

import os
import re
import time
from typing import List, Dict, Optional


class HistoryImporter:
    """Import shell command history from various shell types."""

    # Shell history file locations
    HISTORY_FILES = {
        "bash": [
            "~/.bash_history",
            "~/.local/share/bash/history",
            "~/.bash_sessions/history",
        ],
        "zsh": [
            "~/.zsh_history",
            "~/.zhistory",
            "~/.histfile",
        ],
        "fish": [
            "~/.local/share/fish/fish_history",
        ],
    }

    # Patterns for parsing different history formats
    BASH_PATTERN = re.compile(r"^(\d+)?\*?\s*(.+)$")
    ZSH_PATTERN = re.compile(
        r"^:\s*(\d+):\d+;(.+)$"
    )
    FISH_CMD_PATTERN = re.compile(r"^\s*-\s+cmd:\s*(.+)$")
    FISH_PATH_PATTERN = re.compile(r"^\s*path:\s*(.+)$")
    FISH_TIME_PATTERN = re.compile(r"^\s*when:\s*(\d+)$")

    def __init__(self):
        self.stats = {
            "bash": 0,
            "zsh": 0,
            "fish": 0,
            "skipped": 0,
            "errors": 0,
        }

    def detect_shells(self) -> Dict[str, Optional[str]]:
        """Detect available shell history files.

        Returns:
            Dictionary mapping shell type to history file path (or None if not found)
        """
        result = {}
        for shell, paths in self.HISTORY_FILES.items():
            for path in paths:
                expanded = os.path.expanduser(path)
                if os.path.isfile(expanded):
                    result[shell] = expanded
                    break
            else:
                result[shell] = None
        return result

    def import_all(self) -> List[Dict]:
        """Import history from all detected shells.

        Returns:
            List of parsed command dictionaries
        """
        commands = []
        detected = self.detect_shells()

        for shell, path in detected.items():
            if path:
                try:
                    imported = self.import_shell(shell, path)
                    commands.extend(imported)
                    self.stats[shell] = len(imported)
                except Exception as e:
                    self.stats["errors"] += 1

        return commands

    def import_shell(self, shell: str, file_path: str) -> List[Dict]:
        """Import history from a specific shell.

        Args:
            shell: Shell type (bash/zsh/fish)
            file_path: Path to history file

        Returns:
            List of parsed command dictionaries
        """
        if not os.path.isfile(file_path):
            return []

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        if shell == "bash":
            return self._parse_bash(content)
        elif shell == "zsh":
            return self._parse_zsh(content)
        elif shell == "fish":
            return self._parse_fish(content)

        return []

    def _parse_bash(self, content: str) -> List[Dict]:
        """Parse bash history format.

        Supports both plain text and extended format with timestamps.
        In HISTTIMEFORMAT mode, timestamps appear on separate lines before commands.
        """
        commands = []
        lines = content.strip().split("\n")

        # Detect if using HISTTIMEFORMAT (timestamps on separate lines)
        pending_timestamp = None

        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Check if this line is a standalone timestamp
            if re.match(r"^\d{9,10}$", line):
                pending_timestamp = float(line)
                continue

            # Skip multi-line command markers
            if line == "":
                continue

            match = self.BASH_PATTERN.match(line)
            if match:
                timestamp_str, command = match.groups()
                if timestamp_str:
                    try:
                        timestamp = float(timestamp_str)
                    except ValueError:
                        timestamp = pending_timestamp or 0
                else:
                    timestamp = pending_timestamp or 0
                pending_timestamp = None

                if command and len(command.strip()) > 0:
                    commands.append({
                        "command": command.strip(),
                        "shell": "bash",
                        "timestamp": timestamp if timestamp > 0 else None,
                    })

        return commands

    def _parse_zsh(self, content: str) -> List[Dict]:
        """Parse zsh extended history format.

        Format: : timestamp:duration;command
        """
        commands = []
        lines = content.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Handle multi-line commands (continuation lines start with spaces)
            if line.startswith(" ") and commands:
                commands[-1]["command"] += "\n" + line.strip()
                continue

            match = self.ZSH_PATTERN.match(line)
            if match:
                timestamp_str, command = match.groups()
                try:
                    timestamp = float(timestamp_str)
                except ValueError:
                    timestamp = 0

                if command.strip():
                    commands.append({
                        "command": command.strip(),
                        "shell": "zsh",
                        "timestamp": timestamp if timestamp > 0 else None,
                    })

        return commands

    def _parse_fish(self, content: str) -> List[Dict]:
        """Parse fish shell history format (YAML-like).

        Format:
          - cmd: command
            when: timestamp
        """
        commands = []
        # Normalize: ensure entries start with newline separator
        normalized = "\n" + content.strip()
        entries = normalized.split("\n- cmd:")

        for entry in entries[1:]:  # Skip first empty split
            # First line is the command
            first_line = entry.split("\n")[0].strip()
            command = first_line.strip()
            if not command:
                continue

            # Extract timestamp from remaining lines
            timestamp = None
            cwd = None
            for line in entry.split("\n")[1:]:
                line = line.strip()
                if line.startswith("when:"):
                    try:
                        timestamp = float(line.split(":", 1)[1].strip())
                    except ValueError:
                        pass
                elif line.startswith("path:"):
                    cwd = line.split(":", 1)[1].strip()

            commands.append({
                "command": command,
                "shell": "fish",
                "timestamp": timestamp,
                "cwd": cwd,
            })

        return commands

    def get_import_stats(self) -> Dict:
        """Get statistics from the last import operation.

        Returns:
            Dictionary with import statistics
        """
        return self.stats.copy()
