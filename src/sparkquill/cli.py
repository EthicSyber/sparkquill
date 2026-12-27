"""The ``sparkquill`` command.

    sparkquill init FOLDER [options]      start a site of your own, with or without the content
    sparkquill validate [PATH ...]        check deck files or folders (default: decks/)
    sparkquill check                      validate decks + the web app, write nothing
    sparkquill build [--out DIR]          build the site into _site/
    sparkquill serve [--port N]           serve _site/ locally (builds first)
    sparkquill play DECK [options]        take a quiz in the terminal
    sparkquill generate TOPIC [options]   play new subnetting, routing, number or algebra questions
    sparkquill math "LINE"                work out a line of math, with the steps
    sparkquill info DECK                  counts by type, difficulty and category
    sparkquill labs                       list the Terminal Labs
    sparkquill lab LAB [--no-timer]       play a Terminal Lab in this terminal
    sparkquill achievements [SET]         what finishing tracks, labs and exams unlocks
    sparkquill exams [EXAM]               exam topics, and the questions and labs for each
    sparkquill profile [--reset]          your XP, rank, streak and badges
    sparkquill profile --export FILE      back up your profile (--import FILE merges one back)
    sparkquill academy [TRACK]            list the Academy tracks, or one track's lessons
    sparkquill new ID --title T           start a new deck file from the template
    sparkquill share DECK_OR_LAB          a link that holds the whole deck or lab
    sparkquill import-link LINK           save what is in such a link
    sparkquill import-csv FILE [options]  CSV -> deck
    sparkquill export-csv DECK [-o FILE]  deck -> CSV
    sparkquill schema                     print the deck JSON Schema

Exit codes: 0 ok, 1 problems found, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .errors import BuildError, DeckLoadError, ErrorCode, ImportExportError, InvalidArgumentError, SparkQuillError
from .files import load_deck, load_decks_dir, read_json, save_deck, write_text_atomic
from .gamify import record_lab, record_quiz
from .models import Deck
from .share import DEFAULT_SITE
from .tui import Console


def _console() -> Console:
    return Console(sys.stdout)


def _err(err: SparkQuillError) -> int:
    c = Console(sys.stderr)
    c.line(f"✗ {err.code.value}: {err.message}", "red")
    for issue in getattr(err, "issues", [])[:50]:
        c.line(f"    {issue['path']}: {issue['message']}", "muted")
    for problem in err.details.get("problems", []):
        c.line(f"    {problem}", "muted")
    if err.hint:
        c.line(f"  > {err.hint}", "amber")
    return 1


def bundled_decks_dir() -> Path | None:
    """The decks shipped with the package (or the repository's decks/ in an editable install)."""
    shipped = Path(__file__).resolve().parent / "data" / "decks"
    if shipped.is_dir():
        return shipped
    repo = Path(__file__).resolve().parents[2] / "decks"
    return repo if repo.is_dir() else None


def _decks_dirs() -> list[Path]:
    """Where deck ids are looked up: ./decks/ first, then the built-in decks."""
    dirs = [Path("decks")] if Path("decks").is_dir() else []
    bundled = bundled_decks_dir()
    if bundled and all(bundled.resolve() != d.resolve() for d in dirs):
        dirs.append(bundled)
    return dirs


def bundled_labs_dir() -> Path | None:
    """The Terminal Labs shipped with the package (or the repository's labs/)."""
    shipped = Path(__file__).resolve().parent / "data" / "labs"
    if shipped.is_dir():
        return shipped
    repo = Path(__file__).resolve().parents[2] / "labs"
    return repo if repo.is_dir() else None


def _labs_dirs() -> list[Path]:
    dirs = [Path("labs")] if Path("labs").is_dir() else []
    bundled = bundled_labs_dir()
    if bundled and all(bundled.resolve() != d.resolve() for d in dirs):
        dirs.append(bundled)
    return dirs


def bundled_exams_dir() -> Path | None:
    """The exam topics shipped with the package (or the repository's exams/)."""
    shipped = Path(__file__).resolve().parent / "data" / "exams"
    if shipped.is_dir():
        return shipped
    repo = Path(__file__).resolve().parents[2] / "exams"
    return repo if repo.is_dir() else None


def _exams_dir() -> Path | None:
    """The project's own exams/ with its own decks, else the built-in ones: a topic only fits the decks it came with."""
    return Path("exams") if Path("exams").is_dir() and Path("decks").is_dir() else bundled_exams_dir()


def _achievement_sets() -> list[dict]:
    """The project's own achievements/ with its own decks, else the ones shipped with the package (or the repository's)."""
    from .achievements import load_achievements_dir
    here = Path(__file__).resolve()
    own = [Path("achievements")] if Path("decks").is_dir() else []
    folders = [*own, here.parent / "data" / "achievements", here.parents[2] / "achievements"]
    return next((load_achievements_dir(f) for f in folders if f.is_dir()), [])


def _load_exam(exam_id: str) -> dict:
    from .exams import load_exam
    folder = _exams_dir()
    path = folder / f"{exam_id}.json" if folder and exam_id.replace("-", "").isalnum() else None
    if path is None or not path.is_file():
        raise DeckLoadError(f'There are no topics for an exam called "{exam_id}".', code=ErrorCode.DECK_NOT_FOUND,
                            hint="List the exams with: sparkquill exams")
    return load_exam(path)


def _exam_deck(arg: str) -> Deck | None:
    """The deck behind ``topic:<exam>/<topic>`` or ``exam:<exam>``, or None for anything else."""
    from .exams import EXAM_PREFIX, TOPIC_PREFIX, exam_deck, exam_topics, topic_deck
    if not arg.startswith((EXAM_PREFIX, TOPIC_PREFIX)):
        return None
    exam_id, _, topic = arg.split(":", 1)[1].partition("/")
    exam = _load_exam(exam_id)
    folder = Path("decks") if _exams_dir() == Path("exams") else bundled_decks_dir()
    decks = {d: load_deck(folder / f"{d}.json") for d in {d for t in exam_topics(exam) for d in t["questions"]}} if folder else {}
    return topic_deck(exam, topic, decks) if arg.startswith(TOPIC_PREFIX) else exam_deck(exam, decks)


def _resolve_lab(arg: str) -> Path:
    """A lab path, or a lab id looked up in ./labs/ and then the built-in labs."""
    p = Path(arg)
    if p.is_file():
        return p
    for folder in _labs_dirs():
        candidate = folder / f"{arg}.json"
        if candidate.exists():
            return candidate
    raise DeckLoadError(f"No lab file or lab id {arg!r}.", code=ErrorCode.LAB_NOT_FOUND,
                        hint="Pass a path to a lab .json file, or a lab id from `sparkquill labs`.")


def _resolve_deck(arg: str) -> Path:
    """A deck path, or a deck id looked up in ./decks/ and then the built-in decks."""
    p = Path(arg)
    if p.exists():
        return p
    for folder in _decks_dirs():
        candidate = folder / f"{arg}.json"
        if candidate.exists():
            return candidate
    raise DeckLoadError(f"No deck file or deck id {arg!r}.", code=ErrorCode.DECK_NOT_FOUND,
                        hint="Pass a path to a .json file, or a deck id from `sparkquill list`.")


def cmd_list(args: argparse.Namespace) -> int:
    from .tags import has_tag
    seen: dict[str, tuple[Deck, str]] = {}
    for folder in _decks_dirs():
        report = load_decks_dir(folder)
        where = "built-in" if folder == bundled_decks_dir() else str(folder)
        for _, deck in report.decks:
            seen.setdefault(deck.id, (deck, where))
    wanted = [t.lower() for t in args.tag or []]
    seen = {k: v for k, v in seen.items() if all(has_tag(v[0].tags, t) for t in wanted)}
    if args.json:
        print(json.dumps([{"id": k, "title": d.title, "questions": len(d), "tags": list(d.tags), "source": w}
                          for k, (d, w) in seen.items()], indent=2))
        return 0
    c = _console()
    if not seen:
        c.line("No decks have " + ("that tag." if len(wanted) == 1 else "all those tags.") if wanted else "No decks found.", "amber")
        if not wanted:
            c.line("Start a site with an example deck: sparkquill init FOLDER", "muted")
        return 1
    width = max(len(k) for k in seen)
    for deck_id, (deck, where) in sorted(seen.items(), key=lambda kv: kv[0]):
        c.line(f"  {c.paint(deck_id.ljust(width), 'cyan')}  {len(deck):>4} q  {deck.title}" + ("" if where == "built-in" else f"  ({where})"))
    c.line(f"Play one with: sparkquill play {next(iter(sorted(seen)))}", "muted")
    return 0


def _out_path(given: str | None, default: Path, force: bool) -> Path:
    out = Path(given) if given else default
    if out.exists() and not force:
        raise SparkQuillError(f"{out} already exists.", code=ErrorCode.EXPORT_FAILED,
                              hint="Use --force to overwrite it.")
    return out


# --- commands ---------------------------------------------------------------

def _is_lab_file(path: Path) -> bool:
    try:
        return read_json(path).get("schema") == "sparkquill.lab/1"
    except (SparkQuillError, AttributeError):
        return False


def cmd_validate(args: argparse.Namespace) -> int:
    from .labs import load_lab, load_labs_dir
    c = _console()
    targets = [Path(p) for p in args.paths] or [Path("decks"), *([Path("labs")] if Path("labs").is_dir() else [])]
    failed = 0
    results = []
    for target in targets:
        if target.is_dir() and target.name == "labs":
            lab_report = load_labs_dir(target)
            for path, lab in lab_report.labs:
                results.append({"file": str(path), "ok": True, "objectives": len(lab["objectives"])})
                c.line(f"✓ {path}  lab, {len(lab['objectives'])} objectives", "lime")
            for path, err in lab_report.errors:
                failed += 1
                results.append({"file": str(path), "ok": False, "error": err.to_dict()})
                c.line(f"✗ {path}", "red")
                for issue in getattr(err, "issues", [])[:20]:
                    c.line(f"    {issue['path']}: {issue['message']}", "muted")
        elif target.is_file() and _is_lab_file(target):
            try:
                lab = load_lab(target)
                results.append({"file": str(target), "ok": True, "objectives": len(lab["objectives"])})
                c.line(f"✓ {target}  lab, {len(lab['objectives'])} objectives", "lime")
            except SparkQuillError as err:
                failed += 1
                results.append({"file": str(target), "ok": False, "error": err.to_dict()})
                _err(err)
        elif target.is_dir():
            report = load_decks_dir(target)
            for path, deck in report.decks:
                results.append({"file": str(path), "ok": True, "questions": len(deck)})
                c.line(f"✓ {path}  {len(deck)} questions", "lime")
            for path, err in report.errors:
                failed += 1
                results.append({"file": str(path), "ok": False, "error": err.to_dict()})
                c.line(f"✗ {path}", "red")
                c.line(f"    {err.code.value}: {err.message}", "muted")
                for issue in getattr(err, "issues", [])[:20]:
                    c.line(f"    {issue['path']}: {issue['message']}", "muted")
                if err.hint:
                    c.line(f"    > {err.hint}", "amber")
        else:
            try:
                deck = load_deck(target)
                results.append({"file": str(target), "ok": True, "questions": len(deck)})
                c.line(f"✓ {target}  {len(deck)} questions", "lime")
            except SparkQuillError as err:
                failed += 1
                results.append({"file": str(target), "ok": False, "error": err.to_dict()})
                _err(err)
    if args.json:
        print(json.dumps({"ok": not failed, "results": results}, indent=2))
    return 1 if failed else 0


def cmd_check(args: argparse.Namespace) -> int:
    from .build import Project, check_labs, check_project
    project = Project.find(args.root)
    problems, decks = check_project(project)
    labs = check_labs(project)[1]
    c = _console()
    if problems:
        c.line(f"✗ {len(problems)} problem(s):", "red")
        for p in problems:
            c.line(f"    {p}", "muted")
        return 1
    from .academy import load_academy
    lessons = sum(1 for _ in load_academy(project.academy).academy.pages())
    c.line(f"✓ {len(decks)} decks, {sum(len(d) for d in decks)} questions, {len(labs)} labs, "
           f"{lessons} Academy pages, web app OK", "lime")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    from .build import Project, build
    report = build(Project.find(args.root), args.out)
    _console().line(f"✓ built {report.out}  ({report.decks} decks, {report.questions} questions, "
                    f"{report.labs} labs, {report.lessons} Academy pages, {report.files} files)", "lime")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import functools
    import http.server
    from .build import Project, build
    report = build(Project.find(args.root), args.out)
    root = report.out

    class Handler(http.server.SimpleHTTPRequestHandler):
        def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
            page = root / "404.html"
            if code == 404 and page.exists():
                body = page.read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                super().send_error(code, message, explain)

        def end_headers(self) -> None:
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, fmt: str, *a: object) -> None:  # quieter
            if not args.quiet:
                super().log_message(fmt, *a)

    handler = functools.partial(Handler, directory=str(root))
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as httpd:
        _console().line(f"⚡ SparkQuill on http://localhost:{args.port}  (Ctrl+C to stop)", "cyan")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def cmd_play(args: argparse.Namespace) -> int:
    deck = _exam_deck(args.deck) or load_deck(_resolve_deck(args.deck))
    options = dict(limit=args.limit, difficulty=args.difficulty, category=args.category,
                   shuffle_questions=not args.no_shuffle, shuffle_choices=not args.no_shuffle,
                   seed=args.seed, timed=not args.no_timer, lessons=not args.no_lessons, mock=args.mock)
    return _play(deck, options, args)


def cmd_generate(args: argparse.Namespace) -> int:
    from .generate import KINDS, TOPICS, generate_deck
    c = _console()
    if not args.topic:
        width = max(len(t.id) for t in TOPICS)
        for t in TOPICS:
            c.line(f"  {c.paint(t.id.ljust(width), 'cyan')}  {t.about}")
            c.line(f"  {' ' * width}  {', '.join(dict.fromkeys(k.category for k in KINDS.values() if k.topic == t.id))}", "muted")
        c.line(f"Play one with: sparkquill generate {TOPICS[0].id}", "muted")
        return 0
    deck = generate_deck(args.topic, args.count, difficulty=args.difficulty, category=args.category,
                         style=args.answers, seed=args.seed)
    if args.output:
        out = _out_path(args.output, Path(args.output), args.force)
        save_deck(deck, out)
        c.line(f"✓ wrote {out}  {len(deck)} questions", "lime")
        return 0
    return _play(deck, dict(shuffle_questions=False, shuffle_choices=False), args)


def cmd_math(args: argparse.Namespace) -> int:
    from .mathkit import TOOLS, run as work_out
    c = _console()
    if args.line is None:
        if args.json:
            print(json.dumps([{"call": t.call, "topic": t.topic, "about": t.about, "example": t.example} for t in TOOLS], indent=2))
            return 0
        for topic in dict.fromkeys(t.topic for t in TOOLS):
            c.line(topic, "cyan")
            for t in (t for t in TOOLS if t.topic == topic):
                c.line(f"  {t.call.ljust(34)} {t.about}")
        c.line('Try one: sparkquill math "solve(2x + 3 = 11)"', "muted")
        return 0
    result = work_out(args.line).to_dict()
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    for step in result.get("steps", []):
        c.line(f"  {step['say']}", "muted")
        if "text" in step:
            c.line(f"    {step['text']}")
    c.line(result["text"], "lime")
    if "decimal" in result:
        c.line(f"≈ {result['decimal']}")
    if "note" in result:
        c.line(result["note"], "amber")
    if "table" in result:
        rows = [result["table"]["head"], *result["table"]["rows"]]
        widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
        for row in rows:
            c.line("  " + "  ".join(cell.rjust(w) for cell, w in zip(row, widths)))
    return 0


def _play(deck, options: dict, args: argparse.Namespace) -> int:
    from .engine import QuizSession, exam_pace
    from .tui import play
    session = QuizSession.create(deck, **options)
    if args.exam is not None:
        minutes = session.exam_minutes or exam_pace(session.total) if args.exam is True else args.exam
        session = QuizSession.create(deck, **options, exam_minutes=minutes)
    percent = play(deck, session)
    if percent >= 0 and not args.no_xp:
        r = session.results()
        _award(lambda profile, today: record_quiz(profile, r.score, r.total, today))
    return 0


def _award(record) -> None:
    """Add a run to the profile file and show what it earned. A broken profile only warns."""
    from datetime import date
    from .achievements import reached_in_terminal
    from .gamify import load_profile, record_achievements, save_profile
    from .tui import show_achievements, show_award
    c = _console()
    try:
        today = date.today().isoformat()
        profile, award = record(load_profile(), today)
        sets = _achievement_sets()
        profile, unlocked = record_achievements(profile, reached_in_terminal(sets, profile), today)
        save_profile(profile)
    except SparkQuillError as err:
        Console(sys.stderr).line(f"! XP not saved: {err.message} {err.hint or ''}".rstrip(), "amber")
        return
    c.line()
    show_award(award, console=c)
    show_achievements(sets, unlocked, console=c)


def cmd_achievements(args: argparse.Namespace) -> int:
    from .achievements import TIERS
    from .gamify import load_profile
    c = _console()
    sets = _achievement_sets()
    if args.set:
        sets = [s for s in sets if s["id"] == args.set]
        if not sets:
            raise InvalidArgumentError(f'There is no set of achievements called "{args.set}".', hint="List them with: sparkquill achievements")
    if args.json:
        print(json.dumps(sets, indent=2, ensure_ascii=False))
        return 0
    unlocked = load_profile()["achievements"]
    if not args.set:
        width = max((len(s["id"]) for s in sets), default=0)
        for s in sets:
            have = sum(f"{s['id']}/{a['id']}" in unlocked for a in s["achievements"])
            c.line(f"  {c.paint(s['id'].ljust(width), 'cyan')}  {have:>2}/{len(s['achievements']):<2} unlocked  {s['title']}")
        c.line(f"See one set with: sparkquill achievements {next((s['id'] for s in sets if s['id'] == 'linux-labs'), sets[0]['id'])}"
               if sets else "No achievements found.", "muted")
        return 0
    c.line(sets[0]["title"], "bold", "cyan")
    for a in sets[0]["achievements"]:
        day = unlocked.get(f"{args.set}/{a['id']}")
        c.line(f"  {'★' if day else '☆'} {a['name']}  ({TIERS[a['tier']][0]}, {TIERS[a['tier']][1]} XP)" + (f"  {day}" if day else ""), "lime" if day else "muted")
        c.wrap(a["about"], "    ", "muted")
    c.line("What each one takes: https://ethicsyber.github.io/sparkquill/achievements.html", "muted")
    return 0


def cmd_exams(args: argparse.Namespace) -> int:
    from .exams import exam_topics, load_exams_dir
    from .tags import EXAMS
    c = _console()
    if args.exam:
        exam = _load_exam(args.exam)
        if args.json:
            print(json.dumps(exam, indent=2, ensure_ascii=False))
            return 0
        c.line(f"{EXAMS[exam['id']][0]} {exam['version']}", "bold", "cyan")
        width = max(len(t["id"]) for t in exam_topics(exam))
        for domain in exam["domains"]:
            c.line(f"{domain['title']}" + (f"  {domain['weight']}%" if "weight" in domain else ""), "magenta")
            for t in domain["topics"]:
                questions, labs = sum(map(len, t["questions"].values())), len(t.get("labs", []))
                c.line(f"  {c.paint(t['id'].ljust(width), 'cyan')}  {questions:>3} q  {labs} lab{'s' if labs != 1 else ' '}  {t['title']}")
        c.line(f"Play a topic with: sparkquill play topic:{exam['id']}/{exam_topics(exam)[0]['id']}", "muted")
        c.line(f"Play them all with: sparkquill play exam:{exam['id']}" + (" --mock" if "mock" in exam else ""), "muted")
        return 0
    folder = _exams_dir()
    exams = load_exams_dir(folder) if folder else []
    if args.json:
        print(json.dumps([{"id": e["id"], "title": EXAMS[e["id"]][1], "version": e["version"], "topics": len(exam_topics(e))} for e in exams], indent=2))
        return 0
    if not exams:
        c.line("No exam topics found.", "amber")
        return 1
    width = max(len(e["id"]) for e in exams)
    for e in exams:
        c.line(f"  {c.paint(e['id'].ljust(width), 'cyan')}  {len(exam_topics(e)):>3} topics  {EXAMS[e['id']][0]} {e['version']}")
    c.line(f"See the topics of one with: sparkquill exams {exams[0]['id']}", "muted")
    return 0


def cmd_labs(args: argparse.Namespace) -> int:
    from .labs import load_labs_dir
    from .tags import has_tag
    from .tui import PLATFORM_LABEL, SHELL_LABEL
    seen: dict[str, dict] = {}
    for folder in _labs_dirs():
        for _, lab in load_labs_dir(folder).labs:
            seen.setdefault(lab["id"], lab)
    wanted = [t.lower() for t in args.tag or []]
    seen = {k: v for k, v in seen.items() if all(has_tag(v.get("tags", []), t) for t in wanted)}
    if args.json:
        print(json.dumps([{"id": k, "title": v["title"], "platform": v["platform"], "shell": v["shell"],
                           "objectives": len(v["objectives"]), "timeLimit": v.get("timeLimit", 0), "tags": v.get("tags", [])}
                          for k, v in seen.items()], indent=2))
        return 0
    c = _console()
    if not seen:
        c.line("No labs have " + ("that tag." if len(wanted) == 1 else "all those tags.") if wanted else "No labs found.", "amber")
        return 1
    width = max(len(k) for k in seen)
    for lab_id, lab in sorted(seen.items(), key=lambda kv: (kv[1]["platform"], kv[1]["shell"], kv[0])):
        where = f"{PLATFORM_LABEL[lab['platform']]}/{SHELL_LABEL[lab['shell']]}"
        c.line(f"  {c.paint(lab_id.ljust(width), 'cyan')}  {where:<22} {len(lab['objectives']):>2} tasks  {lab['title']}")
    c.line(f"Play one with: sparkquill lab {next(iter(sorted(seen)))}", "muted")
    return 0


def cmd_lab(args: argparse.Namespace) -> int:
    from .labs import LabSession, load_lab
    from .tui import run_lab
    lab = load_lab(_resolve_lab(args.lab))
    result = run_lab(LabSession.create(lab, timed=not args.no_timer))
    if result["commands"] and not args.no_xp:
        _award(lambda profile, today: record_lab(profile, lab, result, result["seconds"], today))
    return 0


def cmd_academy(args: argparse.Namespace) -> int:
    from .academy import load_academy
    from .build import Project
    from .errors import LessonValidationError
    project = Project.find(args.root)
    report = load_academy(project.academy)
    academy = report.academy
    c = _console()
    for problem in report.problems:
        Console(sys.stderr).line(f"! {problem}", "amber")
    if args.track and academy.shelf(args.track) is not None:
        shelf = academy.shelf(args.track)
        if args.json:
            print(json.dumps({"id": shelf.id, "title": shelf.title, "pages": [
                {"key": p.key, "title": p.title, "group": p.group, "url": p.path} for p in shelf.pages]}, indent=2))
            return 0
        c.line(f"{shelf.title}  ({shelf.id})", "bold", "cyan")
        c.wrap(shelf.summary, "", "muted")
        group = None
        for p in shelf.pages:
            if p.group != group:
                group = p.group
                if group:
                    c.line(group, "magenta")
            c.line(f"  {p.title}")
        c.line(f"{len(shelf.pages)} pages · read them on the site: academy/{shelf.id}/index.html", "muted")
        return 1 if report.errors else 0
    if args.track:
        track = next((t for t in academy.tracks if t.id == args.track), None)
        if track is None:
            known = ", ".join([*(t.id for t in academy.tracks), *(s.id for s in academy.shelves)]) or "none"
            raise LessonValidationError(f"No Academy track {args.track!r}.",
                                        [{"path": "track", "message": f"known tracks and shelves: {known}"}],
                                        hint="Run sparkquill academy to list the tracks.")
        if args.json:
            print(json.dumps({"id": track.id, "title": track.title, "lessons": [
                {"key": p.key, "title": p.title, "group": p.group, "outline": p.outline, "url": p.path}
                for p in track.lessons]}, indent=2))
            return 0
        c.line(f"{track.title}  ({track.id})", "bold", "cyan")
        c.wrap(track.summary, "", "muted")
        group = None
        for p in track.lessons:
            if p.group != group:
                group = p.group
                if group:
                    c.line(group, "magenta")
            c.line(f"  {p.title}" + (c.paint("  outline", "amber") if p.outline else ""))
        c.line(f"{track.written} of {len(track.lessons)} lessons written · read them on the site: "
               f"academy/{track.id}/index.html", "muted")
        return 1 if report.errors else 0
    if args.json:
        print(json.dumps([{"id": t.id, "title": t.title, "school": t.school, "lessons": len(t.lessons),
                           "written": t.written} for t in academy.tracks], indent=2))
        return 1 if report.errors else 0
    if not academy.tracks:
        c.line("No Academy tracks found.", "amber")
        return 1
    width = max(len(t.id) for t in academy.tracks)
    school = None
    for t in academy.tracks:
        if t.school != school:
            school = t.school
            c.line(school, "magenta")
        c.line(f"  {c.paint(t.id.ljust(width), 'cyan')}  {t.written:>2}/{len(t.lessons):<2} written  {t.title}")
    shelves = " · ".join(f"{s.title}: {len(s.pages)} pages ({s.id})" for s in academy.shelves)
    c.line(f"Docs: {len(academy.docs)} pages" + (f" · {shelves}" if shelves else ""), "muted")
    c.line(f"List one track with: sparkquill academy {academy.tracks[0].id}", "muted")
    return 1 if report.errors else 0


def cmd_profile(args: argparse.Namespace) -> int:
    from .gamify import (check_backup, export_backup, load_profile, merge_profiles, new_profile, profile_path,
                         save_profile)
    from .tui import show_profile
    if args.export:
        out = Path(args.export)
        write_text_atomic(out, json.dumps(export_backup(load_profile()), indent=2) + "\n")
        _console().line(f"Backed up your profile to {out}", "green")
        return 0
    if args.restore:
        src = Path(args.restore)
        try:
            raw = json.loads(src.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as err:
            raise ImportExportError(f"{src} is not a readable JSON file.", details={"path": str(src)}) from err
        before = load_profile()
        after = merge_profiles(before, check_backup(raw))
        save_profile(after)
        _console().line(f"Restored from {src}: +{after['xp'] - before['xp']} XP, "
                        f"{len(after['badges']) - len(before['badges'])} new badges.", "green")
        _console().line("Notes, run history, flags and memory cards in the file are only kept on the website: restore it there to get them.", "muted")
        return 0
    if args.reset:
        save_profile(new_profile())
        _console().line(f"Profile reset: {profile_path()}", "amber")
        return 0
    profile = load_profile()
    if args.json:
        print(json.dumps(profile, indent=2))
        return 0
    show_profile(profile, console=_console())
    _console().line(f"Saved in {profile_path()}", "muted")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    from .engine import mock_plan
    from .tags import describe_tag, sort_tags
    deck = _exam_deck(args.deck) or load_deck(_resolve_deck(args.deck))
    stats = deck.stats()
    if args.json:
        print(json.dumps({"id": deck.id, "title": deck.title, "tags": list(deck.tags), **stats}, indent=2))
        return 0
    c = _console()
    c.line(f"{deck.title}  ({deck.id})", "bold", "cyan")
    if deck.description:
        c.wrap(deck.description, "", "muted")
    for label, group in (("Area", "area"), ("System", "system"), ("Exam", "exam"), ("Topics", "topic")):
        names = [t.get("full", t["label"]) for t in map(describe_tag, sort_tags(deck.tags)) if t["group"] == group]
        if names:
            c.line(f"{label}: {', '.join(names)}")
    c.line(f"{stats['questions']} questions · {stats['with_exhibit']} with exhibits · "
           f"{stats['with_explanation']} with explanations")
    for label, key in (("Types", "types"), ("Difficulty", "difficulties"), ("Categories", "categories")):
        c.line(label, "magenta")
        for name, n in stats[key].items():
            c.line(f"  {n:>4}  {name}")
    plan = mock_plan(deck)
    if plan and deck.exam:
        c.line("Mock exam", "magenta")
        c.line(f"  {plan.questions} questions in {plan.minutes} minutes: sparkquill play {deck.id} --mock")
        for name, weight in deck.exam.domains:
            c.line(f"  {weight:>3}%  {name}")
    return 0


TEMPLATE_QUESTIONS = [
    {"id": "q1", "type": "multiple-choice", "prompt": "Replace this with your first question.",
     "choices": [{"id": "A", "text": "Correct answer"}, {"id": "B", "text": "Wrong answer"},
                 {"id": "C", "text": "Another wrong answer"}],
     "answer": "A", "category": "General", "difficulty": "entry",
     "explanation": "Say why the answer is right."},
]


def cmd_new(args: argparse.Namespace) -> int:
    from .schema import DECK_SCHEMA, slugify
    deck_id = slugify(args.id)
    out = _out_path(args.output, Path("decks") / f"{deck_id}.json", args.force)
    data = {"schema": DECK_SCHEMA, "id": deck_id, "title": args.title or deck_id.replace("-", " ").title(),
            "description": "", "tags": [], "questions": TEMPLATE_QUESTIONS}
    data = {k: v for k, v in data.items() if v not in ("", [])}
    save_deck(data, out)
    _console().line(f"✓ wrote {out}. Edit it, then run: sparkquill validate {out}", "lime")
    return 0


def _deck_or_lab(arg: str) -> Deck | dict:
    """A deck or lab by path, or by id: decks first, then labs."""
    from .labs import load_lab
    path = Path(arg)
    if path.is_file():
        return load_lab(path) if _is_lab_file(path) else load_deck(path)
    try:
        return load_deck(_resolve_deck(arg))
    except DeckLoadError as err:
        if err.code is not ErrorCode.DECK_NOT_FOUND:
            raise
    try:
        return load_lab(_resolve_lab(arg))
    except DeckLoadError as err:
        if err.code is not ErrorCode.LAB_NOT_FOUND:
            raise
        raise DeckLoadError(f"No deck or lab file or id {arg!r}.", code=ErrorCode.DECK_NOT_FOUND,
                            hint="Pass a path to a .json file, or an id from `sparkquill list` or `sparkquill labs`.") from err


def cmd_share(args: argparse.Namespace) -> int:
    from .share import share_link
    # Only the link goes to stdout, so it can be piped: sparkquill share my-deck | pbcopy
    item = _deck_or_lab(args.name)
    print(share_link(item, args.site))
    Console(sys.stderr).line(f"The whole {'deck' if isinstance(item, Deck) else 'lab'} is in the link, answers included.", "muted")
    return 0


def cmd_import_link(args: argparse.Namespace) -> int:
    from .share import read_link
    item = read_link(args.link)
    if isinstance(item, Deck):
        out = _out_path(args.output, Path("decks") / f"{item.id}.json", args.force)
        save_deck(item, out)
        _console().line(f"✓ wrote {out}  {len(item)} questions", "lime")
    else:
        from .labs import dumps_lab
        out = _out_path(args.output, Path("labs") / f"{item['id']}.json", args.force)
        write_text_atomic(out, dumps_lab(item))
        _console().line(f"✓ wrote {out}  lab, {len(item['objectives'])} objectives", "lime")
    return 0


def cmd_import_csv(args: argparse.Namespace) -> int:
    from .csvio import deck_from_csv
    deck = deck_from_csv(args.file, title=args.title, deck_id=args.id, description=args.description or "",
                         tags=args.tag or [])
    out = _out_path(args.output, Path("decks") / f"{deck.id}.json", args.force)
    save_deck(deck, out)
    _console().line(f"✓ {args.file} -> {out}  {len(deck)} questions", "lime")
    return 0


def cmd_export_csv(args: argparse.Namespace) -> int:
    from .csvio import save_csv
    deck = load_deck(_resolve_deck(args.deck))
    out = _out_path(args.output, Path(f"{deck.id}.csv"), args.force)
    save_csv(deck, out)
    _console().line(f"✓ {deck.id} -> {out}", "lime")
    return 0


def cmd_schema(args: argparse.Namespace) -> int:
    from .build import Project
    try:
        path = Project.find(".").schema
        sys.stdout.write(path.read_text(encoding="utf-8"))
    except BuildError:
        from importlib import resources
        sys.stdout.write(resources.files("sparkquill").joinpath("data/deck.schema.json").read_text(encoding="utf-8"))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    from .starter import create_site
    site = create_site(args.folder, name=args.name, repository=args.repo, data=False if args.no_data else None)
    c = _console()
    c.line(f"✓ {site.name} is ready in {site.folder}", "lime")
    c.line("It has all of SparkQuill's decks, labs and lessons." if site.data
           else "It has one example deck, lab and track to build on.", "muted")
    c.line(f'See it with: cd "{args.folder}" && sparkquill serve', "muted")
    return 0


def _version_text() -> str:
    from .starter import CORE_PACKAGE, installed_twice, package_name
    text = f"sparkquill {__version__}" + (" (sparkquill-core: without content)" if package_name() == CORE_PACKAGE else "")
    if installed_twice():
        text += "\nsparkquill and sparkquill-core are both installed and share their files. To keep one, uninstall both and install that one."
    return text


class _Version(argparse.Action):
    def __call__(self, parser, *_: object) -> None:
        print(_version_text())
        parser.exit()


# --- parser -----------------------------------------------------------------

def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sparkquill", description="Build, check and play SparkQuill quiz decks.",
                                epilog="Full reference: https://github.com/EthicSyber/sparkquill/blob/main/docs/PYTHON.md")
    p.add_argument("--version", action=_Version, nargs=0, help="show the version and exit")
    sub = p.add_subparsers(dest="command", required=True, metavar="COMMAND")

    s = sub.add_parser("init", help="start a site of your own from SparkQuill's code")
    s.add_argument("folder", help="a new or empty folder")
    s.add_argument("--name", help="the name on every page (default: from the folder)")
    s.add_argument("--no-data", action="store_true", help="leave out SparkQuill's decks, labs and lessons; start with one example of each")
    s.add_argument("--repo", metavar="OWNER/NAME", help="the site's own GitHub repository, for the links to it")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("validate", help="check deck and lab files or folders")
    s.add_argument("paths", nargs="*", help="deck or lab files, or folders (default: decks/ and labs/)")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_validate)

    s = sub.add_parser("check", help="validate decks and the web app without writing")
    s.add_argument("--root", default=".", help="project folder (default: here)")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("build", help="build the site into _site/")
    s.add_argument("--root", default=".", help="project folder (default: here)")
    s.add_argument("--out", help="output folder (default: _site/)")
    s.set_defaults(fn=cmd_build)

    s = sub.add_parser("serve", help="build, then serve the site locally")
    s.add_argument("--root", default=".", help="project folder (default: here)")
    s.add_argument("--out", help="output folder (default: _site/)")
    s.add_argument("--port", type=int, default=8080, help="port on 127.0.0.1 (default: 8080)")
    s.add_argument("--quiet", action="store_true", help="don't log requests")
    s.set_defaults(fn=cmd_serve)

    s = sub.add_parser("achievements", help="list the sets of achievements, or one set with what you have unlocked")
    s.add_argument("set", nargs="?", help="a set id, e.g. linux-labs or kql-hunting")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_achievements)

    s = sub.add_parser("exams", help="list the exams, or the topics of one with their questions and labs")
    s.add_argument("exam", nargs="?", help="an exam tag, e.g. ccna")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_exams)

    s = sub.add_parser("play", help="take a quiz in the terminal")
    s.add_argument("deck", help="deck file or deck id, or topic:EXAM/TOPIC or exam:EXAM (see `sparkquill exams`)")
    s.add_argument("--limit", type=int, help="ask at most this many questions")
    s.add_argument("--difficulty", choices=["entry", "intermediate", "advanced", "expert"],
                   help="only questions of this difficulty")
    s.add_argument("--category", help="only questions in this category (see `sparkquill info`)")
    s.add_argument("--seed", type=int, help="same seed, same order")
    s.add_argument("--no-shuffle", action="store_true", help="keep the deck's question and choice order")
    s.add_argument("--exam", type=int, nargs="?", const=True, metavar="MINUTES",
                   help="one clock for the whole run and no marking until the end (default: 72 seconds a question)")
    s.add_argument("--mock", action="store_true",
                   help="a mock exam: questions shared out by domain and timed like the real one (cert decks)")
    s.add_argument("--no-timer", action="store_true", help="ignore question time limits")
    s.add_argument("--no-lessons", action="store_true", help="skip lesson briefings")
    s.add_argument("--no-xp", action="store_true", help="don't add this run to your profile")
    s.set_defaults(fn=cmd_play)

    s = sub.add_parser("generate", help="play or save new questions: subnetting, wildcard masks, number bases, routing, math")
    s.add_argument("topic", nargs="?", help="such as subnetting or equations (leave out to list them)")
    s.add_argument("--count", type=int, default=20, help="how many questions (default: 20)")
    s.add_argument("--difficulty", choices=["entry", "intermediate", "advanced", "expert"],
                   help="only questions of this difficulty")
    s.add_argument("--category", help="only questions in this category")
    s.add_argument("--answers", choices=["mixed", "typed", "choice"], default="mixed",
                   help="how you answer (default: some typed, some multiple choice)")
    s.add_argument("--seed", type=int, help="same seed, same questions")
    s.add_argument("--exam", type=int, nargs="?", const=True, metavar="MINUTES",
                   help="one clock for the whole run and no marking until the end (default: 72 seconds a question)")
    s.add_argument("--no-xp", action="store_true", help="don't add this run to your profile")
    s.add_argument("-o", "--output", help="write the questions to this deck file instead of playing them")
    s.add_argument("--force", action="store_true", help="overwrite an existing file")
    s.set_defaults(fn=cmd_generate)

    s = sub.add_parser("math", help="work out a line of math: an expression, an equation or a tool")
    s.add_argument("line", nargs="?", help='such as "2x + 3 = 11" or "diff(x^2 * sin(x))" (leave out to list the tools)')
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_math)

    s = sub.add_parser("labs", help="list the Terminal Labs")
    s.add_argument("--tag", action="append", help="only labs with this tag, e.g. switching, linux or ccna (repeat to narrow it down)")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_labs)

    s = sub.add_parser("lab", help="play a Terminal Lab (simulated shell) in this terminal")
    s.add_argument("lab", help="lab file or lab id")
    s.add_argument("--no-timer", action="store_true", help="ignore the lab's time limit")
    s.add_argument("--no-xp", action="store_true", help="don't add this run to your profile")
    s.set_defaults(fn=cmd_lab)

    s = sub.add_parser("profile", help="show your XP, rank, streak and badges")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.add_argument("--reset", action="store_true", help="start again from zero")
    s.add_argument("--export", metavar="FILE", help="back up your profile to a file the website can restore too")
    s.add_argument("--import", dest="restore", metavar="FILE",
                   help="merge a backup (from the website or --export) into your profile; nothing is lost")
    s.set_defaults(fn=cmd_profile)

    s = sub.add_parser("academy", help="list the Academy tracks and shelves, or one track or shelf")
    s.add_argument("track", nargs="?", help="a track or reference shelf id, e.g. sentinel or reference")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.add_argument("--root", default=".", help="the repository (default: here)")
    s.set_defaults(fn=cmd_academy)

    s = sub.add_parser("list", help="list the decks you can play")
    s.add_argument("--tag", action="append", help="only decks with this tag, e.g. routing, linux or ccna (repeat to narrow it down)")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("info", help="show what a deck contains")
    s.add_argument("deck", help="deck file or deck id")
    s.add_argument("--json", action="store_true", help="machine-readable output")
    s.set_defaults(fn=cmd_info)

    s = sub.add_parser("new", help="start a new deck from the template")
    s.add_argument("id", help="deck id (made into a slug)")
    s.add_argument("--title", help="deck title (default: from the id)")
    s.add_argument("-o", "--output", help="default: decks/<id>.json")
    s.add_argument("--force", action="store_true", help="overwrite an existing file")
    s.set_defaults(fn=cmd_new)

    s = sub.add_parser("share", help="print a link that holds a whole deck or lab")
    s.add_argument("name", metavar="deck_or_lab", help="deck or lab file, or its id")
    s.add_argument("--site", default=DEFAULT_SITE, help="the SparkQuill site that opens it (default: %(default)s)")
    s.set_defaults(fn=cmd_share)

    s = sub.add_parser("import-link", help="save the deck or lab in a share link")
    s.add_argument("link", help="the link, in quotes")
    s.add_argument("-o", "--output", help="default: decks/<id>.json or labs/<id>.json")
    s.add_argument("--force", action="store_true", help="overwrite an existing file")
    s.set_defaults(fn=cmd_import_link)

    s = sub.add_parser("import-csv", help="turn a CSV into a deck")
    s.add_argument("file", help="the file to read")
    s.add_argument("--title", help="deck title (default: from the file name)")
    s.add_argument("--id", help="deck id (default: from the title)")
    s.add_argument("--description", help="deck description")
    s.add_argument("--tag", action="append", help="repeat for several tags")
    s.add_argument("-o", "--output", help="default: decks/<id>.json")
    s.add_argument("--force", action="store_true", help="overwrite an existing file")
    s.set_defaults(fn=cmd_import_csv)

    s = sub.add_parser("export-csv", help="write a deck as CSV")
    s.add_argument("deck", help="deck file or deck id")
    s.add_argument("-o", "--output", help="default: <id>.csv")
    s.add_argument("--force", action="store_true", help="overwrite an existing file")
    s.set_defaults(fn=cmd_export_csv)

    s = sub.add_parser("schema", help="print the deck JSON Schema")
    s.set_defaults(fn=cmd_schema)
    return p


def run(argv: Sequence[str] | None = None) -> int:
    parser = make_parser()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["math"]:  # a line of math may start with a minus sign
        options = [a for a in argv[1:] if a in ("--json", "--help", "-h")]
        line = [a for a in argv[1:] if a not in options and a != "--"]
        argv = ["math", *options, *(["--", *line] if line else [])]
    args = parser.parse_args(argv)
    try:
        code = int(args.fn(args) or 0)
        sys.stdout.flush()
        return code
    except SparkQuillError as err:
        return _err(err)
    except BrokenPipeError:  # `sparkquill math ... | head`: nobody reads the rest
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 141
    except KeyboardInterrupt:
        return 130
