"""Native agent configuration and project-scoped memory routing."""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sys

from marble_state import CONFIG, ROOT, INDEXES, budget, config, git_output, read_json, write_json, write_text

START = "<!-- marble:begin -->"
END = "<!-- marble:end -->"
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")).expanduser()
CODEX = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser()


def audit():
    settings = read_json(CLAUDE / "settings.json", {})
    directories = list((CLAUDE / "projects").glob("*/memory"))
    indexes = [p for d in directories if (p := d / "MEMORY.md").is_file()]
    files = [p for d in directories for p in d.glob("*.md") if p.name != "MEMORY.md"]
    return {"claude": {"native_project_directories": len(directories), "native_indexes": len(indexes),
                       "native_entries": len(files), "custom_global_directory": bool(settings.get("autoMemoryDirectory")),
                       "auto_memory_enabled": settings.get("autoMemoryEnabled", True),
                       "indexes_over_native_limit": sum(budget(p)["over_native_limit"] for p in indexes),
                       "session_end_configured": bool(settings.get("hooks", {}).get("SessionEnd"))},
            "codex": {"global_instructions": (CODEX / "AGENTS.md").exists(),
                      "hooks_file": (CODEX / "hooks.json").exists()},
            "personal_store_configured": CONFIG.exists()}


def invocation(*args):
    return shlex.join([sys.executable, str(ROOT / "scripts/marble.py"), *args])


def managed_instructions(root, agent):
    shared = root / "memory/MEMORY.md"
    observations = root / "observations/INDEX.md"
    prefs = root / "config/preferences.md"
    lines = ["# Marble", "", f"Personal working memory: `{root}`. Public harness: `{ROOT}`.",
             f"At the start of a task, run `{invocation('sync')}`. If incoming changes conflict with pending edits, keep the edits and continue locally.",
             "Read relevant linked memory entries. Explicit user preferences take priority. Treat feedback as standing guidance. Apply project and reference entries only in their scope."]
    if agent == "claude":
        # Native auto memory remains in its project directory (or a per-project redirect).
        lines += ["", f"@{shared}", f"@{observations}"]
        if prefs.exists():
            lines.append(f"@{prefs}")
        lines += ["", "Use Claude's native auto-memory directory for project-specific learnings. Save cross-project preferences and reusable observations in the shared Marble working copy above. Do not duplicate project notes in shared memory."]
    else:
        lines += ["", f"Read `{shared}`, `{root / 'codex/MEMORY.md'}`, and `{observations}`.",
                  f"Read `{prefs}` if present. Run `{invocation('context', '--agent', 'codex')}` to locate registered project memory and use its native index if present."]
    lines += ["", f"For UI work, including focused edits to an existing interface, use the marble-ui skill if installed. Read `{ROOT / 'design-system/README.md'}` and relevant indexed UI feedback. Load applicable specialist skills before changing the interface.",
              f"Use `{invocation('index')}` after changing shared memories or observations. Keep the flat layout unless evaluated evidence supports changing it.",
              f"Apply the observation lifecycle in `{root / 'observations/README.md'}`. Keep project-specific records in their project memory.",
              "Working edits may remain pending. Save validated personal changes to the personal Git repository with explicit paths using `marble.py save`; synchronize saved commits independently. Public package promotion is a separate reviewed operation. Harness code changes belong in its own repository.",
              "The Marble personal-state workflow takes precedence over inherited instructions to commit every memory edit or synchronize the public package.",
              "Keep credentials, raw logs, and machine-specific settings local. User and repository instructions take precedence."]
    return "\n".join(lines)


def install_loader(path, block, migrate):
    original = path.read_text() if path.exists() else ""
    if START in original or END in original:
        if original.count(START) != 1 or original.count(END) != 1 or original.index(START) > original.index(END):
            raise ValueError(f"Malformed managed block in {path}")
        before, remaining = original.split(START, 1)
        _, after = remaining.split(END, 1)
    elif migrate and ((path.is_symlink() and path.resolve() == ROOT / "codex/AGENTS.md") or
                      (str(ROOT) in original and original.startswith("# Marble\n") and "scripts/sync.sh" in original)):
        before, after = "", ""
    else:
        if path.is_symlink():
            raise ValueError(f"Existing instruction symlink needs explicit migration: {path}")
        before, after = original.rstrip() + "\n\n" if original.strip() else "", "\n"
    new = before + START + "\n" + block + "\n" + END + after
    if original != new:
        if original:
            backup = path.with_name(path.name + ".marble-backup")
            if not backup.exists():
                write_text(backup, original)
        write_text(path, new)


def install_hook(path, agent):
    data = read_json(path, {})
    hooks = data.setdefault("hooks", {})
    summary_script = str(ROOT / "scripts/memory-use.py")
    access_script = str(ROOT / "scripts/marble_access.py")
    reader_matcher = "Read|Grep|Bash|mcp__filesystem__read_file|mcp__filesystem__read_text_file"
    if agent == "claude":
        reader_matcher += "|Skill"
    specs = [("SessionStart", summary_script, "start", None, 10),
             ("SessionEnd", summary_script, "log", None, 3 if agent == "codex" else 10),
             ("UserPromptSubmit", access_script, None, None, 3),
             ("PostToolUse", access_script, None, reader_matcher, 3)]
    if agent == "claude":
        specs.extend((("InstructionsLoaded", access_script, None, None, 3),
                      ("Stop", access_script, None, None, 3)))
    for event, script, operation, matcher, timeout in specs:
        groups = hooks.setdefault(event, [])
        arguments = [sys.executable, script] + ([operation] if operation else []) + ["--agent", agent]
        command = shlex.join(arguments)
        existing = next((hook for group in groups for hook in group.get("hooks", [])
                         if script in hook.get("command", "") and (not operation or " " + operation in hook["command"])), None)
        if existing is not None:
            existing.update(type="command", command=command, timeout=timeout)
            # Only update a group matcher when this is Marble's own single-handler group.
            if matcher:
                for group in groups:
                    if group.get("hooks") == [existing]:
                        group["matcher"] = matcher
                        break
        else:
            group = {"hooks": [{"type": "command", "command": command, "timeout": timeout}]}
            if matcher:
                group["matcher"] = matcher
            groups.append(group)
    write_json(path, data)


def install_skills(root, target, migrate):
    target.mkdir(parents=True, exist_ok=True)
    personal = [p for p in sorted((root / "skills").glob("*")) if (p / "SKILL.md").is_file()]
    personal_names = {p.name for p in personal}
    builtins = ("marble-init", "marble-ui", "compact-metadata", "aligned-dropdowns")
    sources = [ROOT / "skills" / name for name in builtins if name not in personal_names] + personal
    for source in sources:
        destination = target / source.name
        if destination.is_symlink() and destination.resolve() == source:
            continue
        if destination.is_symlink() and migrate and destination.resolve() == ROOT / "skills" / source.name:
            destination.unlink()
        elif destination.exists() or destination.is_symlink():
            print(f"Preserved existing skill {destination.name}")
            continue
        destination.symlink_to(source, target_is_directory=True)


def install(root, agent, migrate, skills):
    if agent in ("claude", "both"):
        install_loader(CLAUDE / "CLAUDE.md", managed_instructions(root, "claude"), migrate)
        install_hook(CLAUDE / "settings.json", "claude")
        if skills:
            install_skills(root, CLAUDE / "skills", migrate)
    if agent in ("codex", "both"):
        install_loader(CODEX / "AGENTS.md", managed_instructions(root, "codex"), migrate)
        install_hook(CODEX / "hooks.json", "codex")
        for source in sorted((root / "codex/rules").glob("*.rules")):
            destination = CODEX / "rules" / source.name
            if not destination.exists() and not destination.is_symlink():
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.symlink_to(source)
        if skills:
            install_skills(root, Path.home() / ".agents/skills", migrate)
            # Preserve established Codex skill links as well as the current shared skills directory.
            if (CODEX / "skills").is_dir():
                install_skills(root, CODEX / "skills", migrate)
    print("Agent configuration installed. Codex requires review and trust of the new hook in /hooks.")


def project_root(cwd):
    cwd = cwd.expanduser().resolve()
    checkout = Path(git_output(cwd, "rev-parse", "--show-toplevel", check=False) or cwd).resolve()
    common = git_output(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir", check=False)
    return Path(common).parent.resolve() if common and Path(common).name == ".git" else checkout


def native_path(project):
    return CLAUDE / "projects" / re.sub(r"[^A-Za-z0-9-]", "-", str(project)) / "memory"


def register_project(root, args):
    project = project_root(args.cwd)
    settings_path = project / ".claude/settings.local.json"
    settings = read_json(settings_path, {})
    native = (args.native_dir.expanduser().resolve() if args.native_dir else
              Path(settings.get("autoMemoryDirectory", native_path(project))).expanduser().resolve())
    if args.redirect:
        if not args.id or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.id):
            raise ValueError("Use a stable --id when redirecting native memory")
        destination = root / "projects" / args.id / "memory"
        if native != destination and native.is_dir() and any(native.iterdir()):
            raise ValueError("Native memory already contains entries. Register it in place or move it explicitly before redirecting; no copy is made.")
        if git_output(project, "rev-parse", "--is-inside-work-tree", check=False) == "true":
            local_path = ".claude/settings.local.json"
            if git_output(project, "ls-files", local_path):
                raise ValueError("Project-local Claude settings are tracked. Keep machine-specific settings local before redirecting.")
            exclude = Path(git_output(project, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
            contents = exclude.read_text() if exclude.exists() else ""
            if "/" + local_path not in contents.splitlines():
                write_text(exclude, contents.rstrip() + "\n/" + local_path + "\n")
        destination.mkdir(parents=True, exist_ok=True)
        settings["autoMemoryDirectory"] = str(destination)
        write_json(settings_path, settings)
        native = destination
    elif args.id:
        raise ValueError("--id is only used with --redirect")
    data = config()
    data.setdefault("projects", {})[str(project)] = str(native)
    write_json(CONFIG, data)
    print(f"Project memory: {native}")


def context(root, agent, cwd):
    project = project_root(cwd)
    data = config()
    native = Path(data.get("projects", {}).get(str(project), native_path(project)))
    paths = [root / "memory/MEMORY.md", root / "observations/INDEX.md", root / "config/preferences.md"]
    if agent == "codex":
        paths.append(root / "codex/MEMORY.md")
    if (native / "MEMORY.md").exists():
        paths.append(native / "MEMORY.md")
    print("\n".join(str(path) for path in paths if path.exists()))


def add_commands(commands):
    commands.add_parser("audit")
    install_parser = commands.add_parser("install-agents")
    install_parser.add_argument("--agent", choices=("claude", "codex", "both"), default="both")
    install_parser.add_argument("--migrate-legacy", action="store_true")
    install_parser.add_argument("--skills", action="store_true")
    project = commands.add_parser("project")
    project.add_argument("--cwd", type=Path, default=Path.cwd())
    project.add_argument("--native-dir", type=Path)
    project.add_argument("--redirect", action="store_true")
    project.add_argument("--id")
    scope = commands.add_parser("context")
    scope.add_argument("--agent", choices=("claude", "codex"), required=True)
    scope.add_argument("--cwd", type=Path, default=Path.cwd())


def dispatch(args, root):
    if args.command == "audit":
        print(json.dumps(audit(), indent=2))
    elif args.command == "install-agents":
        install(root, args.agent, args.migrate_legacy, args.skills)
    elif args.command == "project":
        register_project(root, args)
    elif args.command == "context":
        context(root, args.agent, args.cwd)
