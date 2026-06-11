"""
Terminal UI module for ShellPulse.
Provides colored output and interactive display using only standard library.
"""

import os
import sys
import time
from typing import Dict, List, Optional


class Colors:
    """ANSI color codes for terminal output."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    GRAY = "\033[90m"

    # Bright foreground colors
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"

    # Background colors
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_BLUE = "\033[44m"

    @staticmethod
    def disable():
        """Disable all colors (for non-TTY environments)."""
        for attr in dir(Colors):
            if attr.isupper():
                setattr(Colors, attr, "")

    @staticmethod
    def enabled() -> bool:
        """Check if colors should be enabled."""
        return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


# Auto-disable colors if not a TTY
if not Colors.enabled():
    Colors.disable()


def style(text: str, *styles: str) -> str:
    """Apply ANSI styles to text.

    Args:
        text: The text to style
        *styles: Style strings from Colors class

    Returns:
        Styled text string
    """
    return "".join(styles) + text + Colors.RESET


def bold(text: str) -> str:
    return style(text, Colors.BOLD)

def dim(text: str) -> str:
    return style(text, Colors.DIM)

def red(text: str) -> str:
    return style(text, Colors.RED)

def green(text: str) -> str:
    return style(text, Colors.GREEN)

def yellow(text: str) -> str:
    return style(text, Colors.YELLOW)

def blue(text: str) -> str:
    return style(text, Colors.BLUE)

def cyan(text: str) -> str:
    return style(text, Colors.CYAN)

def magenta(text: str) -> str:
    return style(text, Colors.MAGENTA)

def bright_cyan(text: str) -> str:
    return style(text, Colors.BRIGHT_CYAN)

def bright_green(text: str) -> str:
    return style(text, Colors.BRIGHT_GREEN)

def bright_yellow(text: str) -> str:
    return style(text, Colors.BRIGHT_YELLOW)

def bright_red(text: str) -> str:
    return style(text, Colors.BRIGHT_RED)


def print_header(title: str, subtitle: str = ""):
    """Print a styled header.

    Args:
        title: Main title
        subtitle: Optional subtitle
    """
    width = 60
    print()
    print(bright_cyan("━" * width))
    print(bold(bright_cyan(f"  {title}")))
    if subtitle:
        print(dim(f"  {subtitle}"))
    print(bright_cyan("━" * width))
    print()


def print_section(title: str):
    """Print a section header.

    Args:
        title: Section title
    """
    print()
    print(bold(blue(f"  ▸ {title}")))
    print(dim("  " + "─" * 50))


def print_kv(key: str, value: str, indent: int = 4):
    """Print a key-value pair.

    Args:
        key: Key name
        value: Value string
        indent: Indentation spaces
    """
    prefix = " " * indent
    print(f"{prefix}{dim(key + ':')} {value}")


def print_bar_chart(data: List[Dict], max_width: int = 40, color_func=None):
    """Print a horizontal bar chart.

    Args:
        data: List of {label, value} dictionaries
        max_width: Maximum bar width in characters
        color_func: Optional function to determine bar color
    """
    if not data:
        return

    max_val = max(d["value"] for d in data)
    label_width = max(len(str(d["label"])) for d in data)

    for item in data:
        label = str(item["label"])
        value = item["value"]
        bar_len = int((value / max_val) * max_width) if max_val > 0 else 0
        bar = "█" * bar_len

        if color_func:
            bar = color_func(bar)
        else:
            bar = bright_cyan(bar)

        print(f"  {label:>{label_width}}  {bar} {dim(str(value))}")


def print_table(headers: List[str], rows: List[List[str]], max_col_width: int = 40):
    """Print a formatted table.

    Args:
        headers: Column headers
        rows: Table rows
        max_col_width: Maximum column width
    """
    if not rows:
        return

    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = min(max(col_widths[i], len(str(cell))), max_col_width)

    # Print header
    header_line = " | ".join(
        bold(blue(h.ljust(col_widths[i])))
        for i, h in enumerate(headers)
    )
    print(f"  {header_line}")
    print(f"  {'-+-'.join('-' * w for w in col_widths)}")

    # Print rows
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            text = str(cell)
            if len(text) > max_col_width:
                text = text[:max_col_width - 3] + "..."
            cells.append(text.ljust(col_widths[i]))
        print(f"  {' | '.join(cells)}")


def print_progress(current: int, total: int, prefix: str = ""):
    """Print a progress bar.

    Args:
        current: Current progress
        total: Total items
        prefix: Optional prefix text
    """
    percent = current / total if total > 0 else 0
    bar_width = 30
    filled = int(bar_width * percent)
    bar = "█" * filled + "░" * (bar_width - filled)

    sys.stdout.write(f"\r  {prefix} {bright_cyan(bar)} {dim(f'{percent:.0%}')} ")
    sys.stdout.flush()

    if current == total:
        print()


def print_command_list(commands: List[Dict], show_index: bool = True, max_display: int = 50):
    """Print a list of commands with formatting.

    Args:
        commands: List of command dictionaries
        show_index: Whether to show index numbers
        max_display: Maximum commands to display
    """
    import datetime

    for i, cmd in enumerate(commands[:max_display]):
        idx = f"{dim(f'{i + 1:>3}')} " if show_index else ""
        cmd_text = cmd["command"]
        # Truncate long commands
        if len(cmd_text) > 70:
            cmd_text = cmd_text[:67] + "..."

        # Color based on exit code
        if cmd.get("exit_code", 0) != 0:
            cmd_color = bright_red(cmd_text)
        else:
            cmd_color = cmd_text

        # Timestamp
        if cmd.get("timestamp"):
            ts = datetime.datetime.fromtimestamp(cmd["timestamp"]).strftime("%m-%d %H:%M")
            time_str = dim(f" [{ts}]")
        else:
            time_str = ""

        # Duration
        dur_str = ""
        if cmd.get("duration", 0) > 0:
            dur = cmd["duration"]
            if dur > 60:
                dur_str = dim(f" ({dur:.0f}s)")
            else:
                dur_str = dim(f" ({dur:.1f}s)")

        print(f"  {idx}{cmd_color}{time_str}{dur_str}")


def print_score_card(score_data: Dict):
    """Print an efficiency score card.

    Args:
        score_data: Score dictionary from AnalysisEngine
    """
    score = score_data["score"]
    grade = score_data["grade"]

    # Grade colors
    grade_colors = {
        "S": bright_yellow,
        "A": bright_green,
        "B": green,
        "C": yellow,
        "D": red,
    }
    grade_color = grade_colors.get(grade, lambda x: x)

    print(f"  {bold('Efficiency Score:')} {grade_color(bold(f'{grade} ({score}/100)'))}")

    # Score bar
    bar_width = 30
    filled = int(bar_width * score / 100)
    bar = bright_green("█" * filled) + dim("░" * (bar_width - filled))
    print(f"  {bar}")

    # Detail scores
    details = score_data.get("details", {})
    for key, detail in details.items():
        label = key.replace("_", " ").title()
        s = detail.get("score", 0)
        color = bright_green if s >= 80 else (yellow if s >= 60 else red)
        print(f"    {dim(f'{label}:')} {color(f'{s}%')}")

