"""
Main CLI entry point for ShellPulse.
"""

import argparse
import json
import os
import sys
import time
import datetime

# Add src to path for direct execution
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "src"))

from shellpulse.database import Database
from shellpulse.importer import HistoryImporter
from shellpulse.analyzer import AnalysisEngine
from shellpulse.display import (
    print_header, print_section, print_kv, print_bar_chart,
    print_table, print_progress, print_command_list, print_score_card,
    bold, dim, red, green, yellow, blue, cyan, magenta,
    bright_cyan, bright_green, bright_yellow, bright_red, style,
)
from shellpulse import __version__


def cmd_import(args):
    """Handle 'import' command."""
    db = Database(args.db)
    importer = HistoryImporter()

    detected = importer.detect_shells()

    print_header("ShellPulse Import", "Importing shell command history")

    print_section("Detected Shell Histories")
    for shell, path in detected.items():
        if path:
            print(f"  {green('✓')} {bold(shell):<8} {dim(path)}")
        else:
            print(f"  {red('✗')} {bold(shell):<8} {dim('not found')}")

    if args.dry_run:
        print()
        print(yellow("  Dry run mode - no data will be imported."))
        print(dim("  Remove --dry-run to perform actual import."))
        db.close()
        return

    print()
    print_section("Importing Commands")

    commands = importer.import_all()
    stats = importer.get_import_stats()

    if commands:
        count = db.insert_commands_bulk(commands)
        print(f"  {bright_green(f'✓ Successfully imported {count} commands')}")
    else:
        print(yellow("  No commands found to import."))

    print()
    print_section("Import Statistics")
    for shell, count in stats.items():
        if count > 0:
            print(f"  {shell:<12} {count:>6} commands")
        else:
            print(f"  {shell:<12} {dim('0'):>6} commands")

    total = db.get_command_count()
    print()
    print(f"  {bold('Total in database:')} {bright_cyan(str(total))} commands")

    db.close()


def cmd_search(args):
    """Handle 'search' command."""
    db = Database(args.db)

    # Parse time filters
    since = None
    until = None
    if args.since:
        since = _parse_time(args.since)
    if args.until:
        until = _parse_time(args.until)

    results = db.search_commands(
        query=args.query,
        limit=args.limit,
        offset=args.offset,
        shell=args.shell,
        since=since,
        until=until,
        cwd=args.cwd,
        exit_code=args.exit_code,
    )

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        print_header("ShellPulse Search", f"Query: {args.query or 'all'}")
        if results:
            print_command_list(results, max_display=args.limit)
            print()
            print(dim(f"  Showing {len(results)} results (use --limit to change)"))
        else:
            print(yellow("  No matching commands found."))

    db.close()


def cmd_stats(args):
    """Handle 'stats' command."""
    db = Database(args.db)
    stats = db.get_stats()

    if args.json:
        print(json.dumps(stats, indent=2, ensure_ascii=False, default=str))
        db.close()
        return

    print_header("ShellPulse Statistics", "Command History Analysis")

    # Overview
    print_section("Overview")
    print_kv("Total Commands", bright_cyan(str(stats["total_commands"])))
    print_kv("Unique Commands", bright_cyan(str(stats["unique_commands"])))
    print_kv("Failed Commands", red(str(stats["failed_commands"])))
    print_kv("Average Duration", f"{stats['average_duration']}s")

    # Date range
    if stats.get("date_range") and stats["date_range"]["earliest"]:
        earliest = datetime.datetime.fromtimestamp(stats["date_range"]["earliest"])
        latest = datetime.datetime.fromtimestamp(stats["date_range"]["latest"])
        print_kv("Date Range", f"{earliest.strftime('%Y-%m-%d')} to {latest.strftime('%Y-%m-%d')}")

    # Shell distribution
    print_section("Shell Distribution")
    shell_data = [
        {"label": k, "value": v}
        for k, v in stats["shell_distribution"].items()
    ]
    print_bar_chart(shell_data)

    # Top commands
    print_section("Top 10 Commands")
    top = stats["top_commands"][:10]
    rows = [[c["command"][:35], str(c["count"])] for c in top]
    print_table(["Command", "Count"], rows)

    # Hourly distribution
    print_section("Activity by Hour")
    hourly = stats.get("hourly_distribution", {})
    hour_data = [{"label": f"{h:02d}:00", "value": hourly.get(h, 0)} for h in range(24)]
    print_bar_chart(hour_data, max_width=25)

    db.close()


def cmd_analyze(args):
    """Handle 'analyze' command."""
    db = Database(args.db)
    engine = AnalysisEngine(db)

    if args.json:
        report = engine.generate_report()
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
        db.close()
        return

    print_header("ShellPulse Analysis", "Intelligent Terminal Efficiency Report")

    # Efficiency score
    print_section("Efficiency Score")
    efficiency = engine.get_efficiency_score()
    print_score_card(efficiency)

    # Optimization suggestions
    print_section("Optimization Suggestions")
    suggestions = engine.get_optimization_suggestions()
    if suggestions:
        for i, sug in enumerate(suggestions, 1):
            priority_colors = {
                "high": bright_red,
                "medium": bright_yellow,
                "low": dim,
            }
            p_color = priority_colors.get(sug["priority"], lambda x: x)
            priority_text = sug["priority"].upper()
            print(f"  {sug['icon']} {sug['message']}")
            print(f"    {dim(sug['impact'])} {p_color(f'[{priority_text}]')}")
    else:
        print(green("  ✓ Your terminal usage looks optimized!"))

    # Command patterns
    print_section("Command Patterns")
    patterns = engine.db.get_pattern_analysis()

    print(f"\n  {bold('Top Base Commands:')}")
    base_cmds = patterns.get("base_commands", [])[:10]
    rows = [[c["command"][:25], str(c["count"])] for c in base_cmds]
    print_table(["Command", "Count"], rows)

    # Common chains
    chains = patterns.get("common_chains", [])
    if chains:
        print(f"\n  {bold('Common Command Chains:')}")
        for chain in chains[:5]:
            c1 = chain["cmd1"].split()[0] if chain["cmd1"] else "?"
            c2 = chain["cmd2"].split()[0] if chain["cmd2"] else "?"
            count_str = f'{chain["count"]:>3}x'
            print(f"    {dim(count_str)} {cyan(c1)} → {cyan(c2)}")

    # Alias suggestions
    aliases = db.suggest_aliases(min_count=3)
    if aliases:
        print_section("Alias Suggestions")
        rows = []
        for a in aliases[:8]:
            rows.append([a["alias"], a["command"][:40], str(a["count"]), str(a["savings"])])
        print_table(["Alias", "Command", "Uses", "Keystrokes Saved"], rows)

    db.close()


def cmd_alias(args):
    """Handle 'alias' command."""
    db = Database(args.db)

    min_count = args.min_count
    aliases = db.suggest_aliases(min_count=min_count)

    if args.json:
        print(json.dumps(aliases, indent=2, ensure_ascii=False))
        db.close()
        return

    print_header("ShellPulse Alias Suggestions", f"Min usage: {min_count}")

    if aliases:
        rows = []
        for a in aliases:
            rows.append([
                a["alias"],
                a["command"][:45],
                str(a["count"]),
                str(a["savings"]),
            ])
        print_table(["Alias", "Command", "Uses", "Keys Saved"], rows)

        print()
        print_section("Export as Shell Commands")
        for a in aliases[:10]:
            alias_line = 'alias ' + a["alias"] + '=' + json.dumps(a["command"])
            print(f"  {green(alias_line)}")

        if args.export:
            print()
            print_section(f"Export to {args.export}")
            print(yellow(f"  Add the following to your {args.export}:"))
            print()
            for a in aliases[:10]:
                alias_line = 'alias ' + a["alias"] + '=' + json.dumps(a["command"])
                print(f"  {alias_line}")
    else:
        print(yellow("  No alias suggestions found."))
        print(dim("  Try lowering --min-count threshold."))

    db.close()


def cmd_export(args):
    """Handle 'export' command."""
    db = Database(args.db)

    since = _parse_time(args.since) if args.since else None
    until = _parse_time(args.until) if args.until else None

    output = db.export_data(
        format=args.format,
        since=since,
        until=until,
        limit=args.limit,
    )

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"  {green(f'✓ Exported to {args.output}')}")
    else:
        print(output)

    db.close()


def cmd_insight(args):
    """Handle 'insight' command."""
    db = Database(args.db)
    engine = AnalysisEngine(db)

    insight = engine.get_command_insights(args.command)

    if args.json:
        print(json.dumps(insight, indent=2, ensure_ascii=False, default=str))
        db.close()
        return

    if not insight["found"]:
        print(yellow(f"  No history found for '{args.command}'"))
        db.close()
        return

    print_header("ShellPulse Command Insight", f"Command: {args.command}")

    print_section("Usage Statistics")
    print_kv("Total Uses", bright_cyan(str(insight["total_uses"])))
    print_kv("Success Rate", green(f'{insight["success_rate"]}%'))
    print_kv("Avg Duration", f'{insight["avg_duration"]}s')
    print_kv("Peak Hour", f'{insight["peak_hour"]:02d}:00')

    first = datetime.datetime.fromtimestamp(insight["first_used"])
    last = datetime.datetime.fromtimestamp(insight["last_used"])
    print_kv("First Used", first.strftime("%Y-%m-%d %H:%M"))
    print_kv("Last Used", last.strftime("%Y-%m-%d %H:%M"))

    if insight.get("variations"):
        print_section("Command Variations")
        rows = [[cmd[:40], str(count)] for cmd, count in insight["variations"].items()]
        print_table(["Variation", "Count"], rows)

    # Similar commands
    similar = engine.find_similar_commands(args.command, limit=5)
    if similar:
        print_section("Similar Commands")
        for s in similar:
            sim_pct = f'{s["similarity"]:.0%}'
            cmd_text = s["command"][:60]
            count_text = f'({s["count"]}x)'
            print(f"  {dim(sim_pct)} {cmd_text} {dim(count_text)}")

    db.close()


def cmd_version(args):
    """Handle 'version' command."""
    print(f"ShellPulse v{__version__}")
    print(f"  Lightweight Terminal Command History Intelligent Analysis Engine")


def _parse_time(time_str: str) -> float:
    """Parse time string to Unix timestamp.

    Supports:
    - '1h', '2d', '7d' (relative)
    - '2024-01-01' (absolute date)
    - Unix timestamp (numeric)
    """
    now = time.time()

    # Relative time
    match = __import__("re").match(r"^(\d+)([smhdw])$", time_str)
    if match:
        value = int(match.group(1))
        unit = match.group(2)
        multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
        return now - (value * multipliers[unit])

    # Absolute date
    try:
        dt = datetime.datetime.strptime(time_str, "%Y-%m-%d")
        return dt.timestamp()
    except ValueError:
        pass

    # Unix timestamp
    try:
        return float(time_str)
    except ValueError:
        pass

    print(red(f"  Invalid time format: {time_str}"))
    print(dim("  Supported: '1h', '2d', '7d', '2024-01-01', or Unix timestamp"))
    sys.exit(1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="shellpulse",
        description="ShellPulse - Lightweight Terminal Command History Intelligent Analysis Engine",
        epilog="Examples:\n"
               "  shellpulse import              Import shell history\n"
               "  shellpulse search 'git'         Search for git commands\n"
               "  shellpulse stats               Show statistics\n"
               "  shellpulse analyze             Full analysis\n"
               "  shellpulse alias               Get alias suggestions\n"
               "  shellpulse insight 'npm'        Command insights\n"
               "  shellpulse export --format csv  Export history",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-V", "--version", action="store_true", help="Show version")
    parser.add_argument("--db", type=str, default=None, help="Custom database path")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Import command
    p_import = subparsers.add_parser("import", help="Import shell command history")
    p_import.add_argument("--dry-run", action="store_true", help="Preview without importing")
    p_import.add_argument("--shell", type=str, choices=["bash", "zsh", "fish"], help="Import specific shell only")

    # Search command
    p_search = subparsers.add_parser("search", help="Search command history")
    p_search.add_argument("query", nargs="?", default=None, help="Search query")
    p_search.add_argument("--limit", "-n", type=int, default=50, help="Max results (default: 50)")
    p_search.add_argument("--offset", type=int, default=0, help="Offset for pagination")
    p_search.add_argument("--shell", type=str, help="Filter by shell")
    p_search.add_argument("--since", type=str, help="Time filter (e.g., '7d', '2024-01-01')")
    p_search.add_argument("--until", type=str, help="Time filter end")
    p_search.add_argument("--cwd", type=str, help="Filter by directory")
    p_search.add_argument("--exit-code", type=int, help="Filter by exit code")
    p_search.add_argument("--json", action="store_true", help="JSON output")

    # Stats command
    p_stats = subparsers.add_parser("stats", help="Show command statistics")
    p_stats.add_argument("--json", action="store_true", help="JSON output")

    # Analyze command
    p_analyze = subparsers.add_parser("analyze", help="Full intelligent analysis")
    p_analyze.add_argument("--json", action="store_true", help="JSON output")

    # Alias command
    p_alias = subparsers.add_parser("alias", help="Suggest shell aliases")
    p_alias.add_argument("--min-count", type=int, default=5, help="Min usage count (default: 5)")
    p_alias.add_argument("--export", type=str, help="Export to file (.bashrc/.zshrc)")
    p_alias.add_argument("--json", action="store_true", help="JSON output")

    # Export command
    p_export = subparsers.add_parser("export", help="Export command history")
    p_export.add_argument("--format", "-f", type=str, default="json", choices=["json", "csv", "markdown"], help="Export format")
    p_export.add_argument("--output", "-o", type=str, help="Output file path")
    p_export.add_argument("--since", type=str, help="Time filter start")
    p_export.add_argument("--until", type=str, help="Time filter end")
    p_export.add_argument("--limit", type=int, default=None, help="Max records")

    # Insight command
    p_insight = subparsers.add_parser("insight", help="Get command insights")
    p_insight.add_argument("command", help="Command to analyze")
    p_insight.add_argument("--json", action="store_true", help="JSON output")

    # Version command
    subparsers.add_parser("version", help="Show version info")

    args = parser.parse_args()

    # Handle --no-color
    if args.no_color:
        from shellpulse.display import Colors
        Colors.disable()

    # Handle --version
    if args.version:
        cmd_version(args)
        return

    # Route to command handler
    commands_map = {
        "import": cmd_import,
        "search": cmd_search,
        "stats": cmd_stats,
        "analyze": cmd_analyze,
        "alias": cmd_alias,
        "export": cmd_export,
        "insight": cmd_insight,
        "version": cmd_version,
    }

    handler = commands_map.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
