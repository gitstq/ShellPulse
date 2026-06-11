"""
Analysis engine for ShellPulse.
Provides intelligent analysis of command history data.
"""

import os
import re
import time
from typing import List, Dict, Optional, Tuple
from collections import Counter


class AnalysisEngine:
    """Intelligent command history analysis engine."""

    def __init__(self, db):
        """Initialize with a Database instance.

        Args:
            db: Database instance
        """
        self.db = db

    def get_efficiency_score(self) -> Dict:
        """Calculate overall terminal efficiency score.

        Returns:
            Dictionary with efficiency metrics and score
        """
        stats = self.db.get_stats()
        total = stats["total_commands"]

        if total == 0:
            return {"score": 0, "grade": "N/A", "details": {}}

        # Factor 1: Command diversity (unique/total ratio)
        diversity = stats["unique_commands"] / total
        diversity_score = min(diversity * 2, 1.0)  # 50% unique = perfect

        # Factor 2: Success rate
        failed = stats["failed_commands"]
        success_rate = 1 - (failed / total) if total > 0 else 1.0
        success_score = success_rate

        # Factor 3: Speed (average duration, lower is better)
        avg_dur = stats["average_duration"]
        speed_score = max(0, 1.0 - avg_dur / 30.0)  # 30s avg = 0 score

        # Factor 4: Alias optimization potential
        alias_suggestions = self.db.suggest_aliases(min_count=3)
        alias_score = max(0, 1.0 - len(alias_suggestions) / 10.0)

        # Weighted overall score
        overall = (
            diversity_score * 0.2 +
            success_score * 0.3 +
            speed_score * 0.2 +
            alias_score * 0.3
        )

        # Grade
        if overall >= 0.9:
            grade = "S"
        elif overall >= 0.8:
            grade = "A"
        elif overall >= 0.65:
            grade = "B"
        elif overall >= 0.5:
            grade = "C"
        else:
            grade = "D"

        return {
            "score": round(overall * 100, 1),
            "grade": grade,
            "details": {
                "diversity": {
                    "score": round(diversity_score * 100, 1),
                    "unique_ratio": round(diversity * 100, 1),
                    "unique_commands": stats["unique_commands"],
                    "total_commands": total,
                },
                "success_rate": {
                    "score": round(success_score * 100, 1),
                    "rate": round(success_rate * 100, 1),
                    "failed_commands": failed,
                },
                "speed": {
                    "score": round(speed_score * 100, 1),
                    "avg_duration": avg_dur,
                },
                "optimization": {
                    "score": round(alias_score * 100, 1),
                    "alias_suggestions": len(alias_suggestions),
                },
            },
        }

    def get_optimization_suggestions(self) -> List[Dict]:
        """Generate actionable optimization suggestions.

        Returns:
            List of suggestion dictionaries with category, message, and impact
        """
        suggestions = []
        stats = self.db.get_stats()
        patterns = self.db.get_pattern_analysis()
        total = stats["total_commands"]

        if total == 0:
            return suggestions

        # 1. Alias suggestions
        alias_suggestions = self.db.suggest_aliases(min_count=3)
        for alias in alias_suggestions[:5]:
            suggestions.append({
                "category": "alias",
                "icon": "🔗",
                "message": f"Add alias: alias {alias['alias']}='{alias['command']}'",
                "impact": f"Save {alias['savings']} keystrokes",
                "priority": "high" if alias["count"] > 10 else "medium",
            })

        # 2. Failed command patterns
        failed_commands = self.db.search_commands(exit_code=1, limit=20)
        failed_base = Counter()
        for cmd in failed_commands:
            base = cmd["command"].split()[0] if cmd["command"] else "unknown"
            failed_base[base] += 1

        for cmd, count in failed_base.most_common(3):
            if count > 3:
                suggestions.append({
                    "category": "error",
                    "icon": "⚠️",
                    "message": f"Command '{cmd}' fails frequently ({count} times)",
                    "impact": "Check syntax or add error handling",
                    "priority": "high",
                })

        # 3. Repetitive command chains
        chains = patterns.get("common_chains", [])
        for chain in chains[:3]:
            if chain["count"] > 5:
                cmd1_base = chain["cmd1"].split()[0]
                cmd2_base = chain["cmd2"].split()[0]
                suggestions.append({
                    "category": "chain",
                    "icon": "⛓️",
                    "message": f"You often run '{cmd1_base}' then '{cmd2_base}' ({chain['count']} times)",
                    "impact": "Consider combining into a script or alias",
                    "priority": "medium",
                })

        # 4. Long-running commands
        longest = stats.get("longest_commands", [])
        for item in longest[:3]:
            if item["duration"] > 60:
                suggestions.append({
                    "category": "performance",
                    "icon": "🐌",
                    "message": f"'{item['command'][:50]}' takes {item['duration']:.0f}s on average",
                    "impact": "Consider caching results or optimizing",
                    "priority": "low",
                })

        # 5. Working directory context
        cwd_freq = patterns.get("cwd_frequency", [])
        if len(cwd_freq) > 5:
            suggestions.append({
                "category": "navigation",
                "icon": "📁",
                "message": f"You work in {len(cwd_freq)} different directories frequently",
                "impact": "Consider using z/autojump or CDPATH for faster navigation",
                "priority": "medium",
            })

        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda x: priority_order.get(x["priority"], 3))

        return suggestions

    def get_command_insights(self, command: str) -> Dict:
        """Get detailed insights about a specific command.

        Args:
            command: The command to analyze

        Returns:
            Dictionary with command insights
        """
        results = self.db.search_commands(query=command, limit=1000)

        if not results:
            return {"found": False, "message": f"No history found for '{command}'"}

        total_uses = len(results)
        successes = sum(1 for r in results if r["exit_code"] == 0)
        durations = [r["duration"] for r in results if r["duration"] > 0]
        avg_duration = sum(durations) / len(durations) if durations else 0

        # Extract variations
        variations = Counter()
        for r in results:
            variations[r["command"]] += 1

        # Time pattern
        hours = []
        for r in results:
            import datetime
            dt = datetime.datetime.fromtimestamp(r["timestamp"])
            hours.append(dt.hour)

        hour_counter = Counter(hours)
        peak_hour = hour_counter.most_common(1)[0][0] if hour_counter else 0

        return {
            "found": True,
            "command": command,
            "total_uses": total_uses,
            "success_rate": round(successes / total_uses * 100, 1) if total_uses > 0 else 0,
            "avg_duration": round(avg_duration, 2),
            "variations": dict(variations.most_common(5)),
            "peak_hour": peak_hour,
            "first_used": min(r["timestamp"] for r in results),
            "last_used": max(r["timestamp"] for r in results),
        }

    def generate_report(self) -> Dict:
        """Generate a comprehensive analysis report.

        Returns:
            Dictionary with full analysis report
        """
        stats = self.db.get_stats()
        efficiency = self.get_efficiency_score()
        suggestions = self.get_optimization_suggestions()
        patterns = self.db.get_pattern_analysis()
        frequency = self.db.get_command_frequency(limit=20)

        return {
            "generated_at": time.time(),
            "summary": {
                "total_commands": stats["total_commands"],
                "unique_commands": stats["unique_commands"],
                "efficiency_score": efficiency["score"],
                "efficiency_grade": efficiency["grade"],
            },
            "efficiency": efficiency,
            "statistics": stats,
            "patterns": patterns,
            "frequency": frequency,
            "suggestions": suggestions,
        }

    def find_similar_commands(self, command: str, limit: int = 10) -> List[Dict]:
        """Find commands similar to the given command using fuzzy matching.

        Args:
            command: The reference command
            limit: Maximum results

        Returns:
            List of similar commands with similarity scores
        """
        all_commands = self.db.get_command_frequency(limit=500)
        results = []

        for cmd_info in all_commands:
            similarity = self._calculate_similarity(command, cmd_info["command"])
            if similarity > 0.3:
                results.append({
                    "command": cmd_info["command"],
                    "count": cmd_info["count"],
                    "similarity": round(similarity, 3),
                })

        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:limit]

    def _calculate_similarity(self, s1: str, s2: str) -> float:
        """Calculate similarity between two strings using multiple methods.

        Args:
            s1: First string
            s2: Second string

        Returns:
            Similarity score between 0 and 1
        """
        # Simple word overlap similarity
        words1 = set(s1.lower().split())
        words2 = set(s2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        jaccard = len(intersection) / len(union) if union else 0

        # Prefix similarity
        prefix_len = 0
        min_len = min(len(s1), len(s2))
        for i in range(min_len):
            if s1[i] == s2[i]:
                prefix_len += 1
            else:
                break
        prefix_sim = prefix_len / min_len if min_len > 0 else 0

        # Base command match
        base1 = s1.split()[0] if s1 else ""
        base2 = s2.split()[0] if s2 else ""
        base_match = 0.3 if base1 == base2 else 0

        return max(jaccard, prefix_sim) + base_match
