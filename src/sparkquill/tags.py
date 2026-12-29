"""What the tags of decks, labs and Academy pages mean.

Tags are plain words in the files. This table sorts the known ones into three groups, so the site
can show and filter them by what they say:

- ``area``: the subject, such as routing or incident response. Every area belongs to a family.
- ``system``: what the content is aimed at, such as Cisco IOS or Windows.
- ``exam``: the certification it helps with.

A tag that isn't here is a ``topic``, shown as ``#tag``. That is never an error, so people can tag
their own decks as they like. ``web/assets/js/core/tags.js`` is generated from this file by
``scripts/make_fixtures.py``.
"""
from __future__ import annotations

from typing import Iterable

#: The order the groups are shown in.
GROUPS = ("area", "system", "exam", "topic")

#: Family id -> (name, {area tag: label}). The family's own id works as a tag too.
AREAS: dict[str, tuple[str, dict[str, str]]] = {
    "networking": ("Networking", {
        "network-basics": "Network basics", "addressing": "IP addressing", "switching": "Switching",
        "routing": "Routing", "network-services": "NAT, DHCP and DNS", "network-security": "Network security",
        "device-management": "Device management", "troubleshooting": "Troubleshooting",
    }),
    "cybersecurity": ("Cybersecurity", {
        "pentest": "Penetration testing", "blue-team": "Security operations", "incident-response": "Incident response",
        "threat-hunting": "Threat hunting", "forensics": "Forensics", "hardening": "Hardening",
        "secure-coding": "Secure coding", "ai-security": "AI security", "governance": "Governance and risk",
    }),
    "command-line": ("Command line", {
        "administration": "Administration", "scripting": "Scripting", "scheduled-tasks": "Scheduled tasks",
    }),
    "programming": ("Programming", {
        "python": "Python", "csharp": "C#", "rust": "Rust", "java": "Java", "c": "C", "cpp": "C++", "go": "Go", "javascript": "JavaScript",
        "web": "Web development", "games": "Games", "assembly": "Assembly", "compilers": "Compilers",
    }),
    "databases": ("Databases", {"sql": "SQL", "nosql": "NoSQL", "kql": "KQL"}),
    "math": ("Math", {"arithmetic": "Arithmetic", "algebra": "Algebra", "geometry": "Geometry", "algebra-2": "Algebra 2", "trigonometry": "Trigonometry", "precalculus": "Precalculus", "calculus": "Calculus", "multivariable-calculus": "Calculus with several variables", "numerical-methods": "Numerical methods", "abstract-algebra": "Abstract algebra", "real-analysis": "Real analysis", "statistics": "Statistics", "linear-algebra": "Linear algebra", "discrete-math": "Discrete math"}),
}

SYSTEMS: dict[str, str] = {
    "cisco-ios": "Cisco IOS", "linux": "Linux", "windows": "Windows", "macos": "macOS",
    "active-directory": "Active Directory", "web-apps": "Web apps", "cloud": "Cloud", "mobile": "Mobile",
    "iot": "IoT", "ai-systems": "AI systems",
}

#: Exam tag -> (short name, full name with the version the content follows).
EXAMS: dict[str, tuple[str, str]] = {
    "ccna": ("CCNA", "Cisco CCNA (200-301)"),
    "ccnp": ("CCNP", "Cisco CCNP"),
    "security-plus": ("Security+", "CompTIA Security+ (SY0-801)"),
    "cysa-plus": ("CySA+", "CompTIA CySA+ (CS0-004)"),
    "pentest-plus": ("PenTest+", "CompTIA PenTest+ (PT0-003)"),
    "secai-plus": ("SecAI+", "CompTIA SecAI+ (CY0-001)"),
    "ejpt": ("eJPT", "INE eJPT"),
    "ceh": ("CEH", "EC-Council CEH (312-50, v13)"),
    "oscp": ("OSCP+", "OffSec OSCP+ (PEN-200)"),
    "cpent": ("CPENT", "EC-Council CPENT (v2)"),
}


def _table() -> dict[str, dict[str, str]]:
    table: dict[str, dict[str, str]] = {}
    for family, (name, areas) in AREAS.items():
        table[family] = {"group": "area", "label": name, "family": family}
        table.update({t: {"group": "area", "label": label, "family": family} for t, label in areas.items()})
    table.update({t: {"group": "system", "label": label} for t, label in SYSTEMS.items()})
    table.update({t: {"group": "exam", "label": short, "full": full} for t, (short, full) in EXAMS.items()})
    return table


#: Every known tag: ``{"group", "label"}``, plus ``family`` for an area and ``full`` for an exam.
TAGS = _table()
_ORDER = {t: i for i, t in enumerate(TAGS)}


def describe_tag(tag: str) -> dict[str, str]:
    """The group and label of a tag. An unknown tag is a topic labelled ``#tag``."""
    return TAGS.get(tag) or {"group": "topic", "label": f"#{tag}"}


def sort_tags(tags: Iterable[str]) -> list[str]:
    """Areas, then systems, then exams, each in the order of the table, then topics as they came.

    The name of a family is left out when a more exact area of it is there too: "Routing" says more
    than "Networking".
    """
    tags = list(dict.fromkeys(tags))
    exact = {TAGS[t]["family"] for t in tags if t in TAGS and "family" in TAGS[t] and t not in AREAS}
    known = sorted((t for t in tags if t in TAGS and t not in exact), key=_ORDER.__getitem__)
    return known + [t for t in tags if t not in TAGS]


def has_tag(tags: Iterable[str], wanted: str) -> bool:
    """Whether something tagged ``tags`` belongs under ``wanted``. A family takes in all its areas."""
    tags = list(tags)
    return wanted in tags or (wanted in AREAS and any(TAGS.get(t, {}).get("family") == wanted for t in tags))


def exam_names(tags: Iterable[str]) -> list[str]:
    """The full names of the exams in ``tags``."""
    return [TAGS[t]["full"] for t in sort_tags(tags) if describe_tag(t)["group"] == "exam"]


__all__ = ["AREAS", "EXAMS", "GROUPS", "SYSTEMS", "TAGS", "describe_tag", "exam_names", "has_tag", "sort_tags"]
