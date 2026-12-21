#!/usr/bin/env python3
"""A terminal dashboard for Windows and Unix-like systems, on Python 3.10+."""
from __future__ import annotations

import argparse
import asyncio
import base64
import builtins
import codecs
import getpass
import hashlib
import json
import keyword
import ntpath
import os
import platform
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import psutil
from prompt_toolkit.application import Application
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.enums import EditingMode
from prompt_toolkit.completion import Completer, Completion, CompleteEvent
from prompt_toolkit.document import Document
from prompt_toolkit.history import FileHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.bindings.named_commands import get_by_name
from prompt_toolkit.key_binding.vi_state import InputMode
from prompt_toolkit.layout import (
    ConditionalContainer, Dimension, FormattedTextControl, HSplit, Layout,
    VSplit, Window,
)
from prompt_toolkit.layout.menus import CompletionsMenu
from prompt_toolkit.layout.containers import Float, FloatContainer
from prompt_toolkit.filters import Always, Condition
from prompt_toolkit.lexers import Lexer
from prompt_toolkit.mouse_events import MouseButton, MouseEventType
from prompt_toolkit.search import SearchDirection, SearchState, accept_search, start_search, stop_search
from prompt_toolkit.selection import SelectionType
from prompt_toolkit.styles import DynamicStyle, Style
from prompt_toolkit.utils import get_cwidth
from prompt_toolkit.widgets import SearchToolbar, TextArea
from prompt_toolkit.application import run_in_terminal


OUTPUT_LIMIT = 90_000
SIMILARITY_BYTES = 64 * 1024
SIMILARITY_FILES = 32
ESCAPES = re.compile(r"\x1b(?:\][^\x07\x1b]*(?:\x07|\x1b\\)|\[[0-?]*[ -/]*[@-~]|[@-_])")
TOKEN = re.compile(r"""(?:[^\s|;&'"\\]+|\\.|'(?:[^']*)'?|"(?:[^"\\]|\\.)*"?)+$""")
BUILTINS = ("cd", "pwd", "ls", "help", "exit", "py", "node", "nodejs", ":back", ":emoji", ":help",
            ":keys", ":native", ":queue", ":session", ":shell", ":symbols", ":theme", ":tty", ":widget")
QUEUE_USAGE = "Use :queue {always|success|failure} -- COMMAND [ --else ALTERNATIVE]."
REPL_ALIASES = {"py": "py", "node": "node", "nodejs": "node"}
SESSION_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
EMOJI_DATA = """\
😀	Grinning face	Smileys
😃	Grinning face with big eyes	Smileys
😄	Grinning face with smiling eyes	Smileys
😁	Beaming face	Smileys
😂	Face with tears of joy	Smileys
🤣	Rolling on the floor laughing	Smileys
🙂	Slightly smiling face	Smileys
🙃	Upside-down face	Smileys
😉	Winking face	Smileys
😊	Smiling face with smiling eyes	Smileys
😍	Smiling face with heart-eyes	Smileys
🥰	Smiling face with hearts	Smileys
😎	Smiling face with sunglasses	Smileys
🤔	Thinking face	Smileys
🤯	Exploding head	Smileys
😴	Sleeping face	Smileys
😭	Loudly crying face	Smileys
😅	Grinning face with sweat	Smileys
😐	Neutral face	Smileys
🫠	Melting face	Smileys
🥳	Partying face	Smileys
🤖	Robot	Smileys
💀	Skull	Smileys
👍	Thumbs up	People
👍🏽	Thumbs up medium skin tone	People
👎	Thumbs down	People
👏	Clapping hands	People
🙌	Raising hands	People
🙏	Folded hands	People
🤝	Handshake	People
👋	Waving hand	People
💪	Flexed biceps	People
✌️	Victory hand	People
🤞	Crossed fingers	People
👩‍💻	Woman technologist	People
👨‍💻	Man technologist	People
🧑‍💻	Technologist	People
👨‍👩‍👧‍👦	Family man woman girl boy	People
🐶	Dog face	Animals & nature
🐱	Cat face	Animals & nature
🐧	Penguin	Animals & nature
🦊	Fox	Animals & nature
🦉	Owl	Animals & nature
🐝	Honeybee	Animals & nature
🦋	Butterfly	Animals & nature
🌱	Seedling	Animals & nature
🌲	Evergreen tree	Animals & nature
🌻	Sunflower	Animals & nature
🌈	Rainbow	Animals & nature
☀️	Sun	Animals & nature
🌙	Crescent moon	Animals & nature
⭐	Star	Animals & nature
🔥	Fire	Animals & nature
💧	Droplet	Animals & nature
❄️	Snowflake	Animals & nature
☕	Hot beverage	Food & drink
🍕	Pizza	Food & drink
🍔	Hamburger	Food & drink
🥐	Croissant	Food & drink
🍎	Red apple	Food & drink
🍌	Banana	Food & drink
🍰	Shortcake	Food & drink
🎂	Birthday cake	Food & drink
🚀	Rocket	Travel & places
✈️	Airplane	Travel & places
🚗	Automobile	Travel & places
🚆	Train	Travel & places
🚲	Bicycle	Travel & places
🏠	House	Travel & places
🌍	Globe showing Europe Africa	Travel & places
🗺️	World map	Travel & places
⏰	Alarm clock	Travel & places
🎉	Party popper	Activities
🎯	Direct hit	Activities
🎮	Video game	Activities
⚽	Soccer ball	Activities
🏀	Basketball	Activities
🏆	Trophy	Activities
🎸	Guitar	Activities
🎵	Musical note	Activities
🎨	Artist palette	Activities
💻	Laptop	Objects
⌨️	Keyboard	Objects
🖥️	Desktop computer	Objects
📱	Mobile phone	Objects
📁	File folder	Objects
📂	Open file folder	Objects
📄	Page facing up	Objects
📝	Memo	Objects
📌	Pushpin	Objects
📎	Paperclip	Objects
🔗	Link	Objects
🔍	Magnifying glass tilted left	Objects
🔒	Locked	Objects
🔑	Key	Objects
💡	Light bulb	Objects
🔧	Wrench	Objects
🛠️	Hammer and wrench	Objects
🧪	Test tube	Objects
🧰	Toolbox	Objects
📦	Package	Objects
📊	Bar chart	Objects
📈	Chart increasing	Objects
📉	Chart decreasing	Objects
💾	Floppy disk	Objects
💬	Speech balloon	Objects
⚙️	Gear	Objects
🗑️	Wastebasket	Objects
❤️	Red heart	Symbols
💙	Blue heart	Symbols
✨	Sparkles	Symbols
✅	Check mark button	Symbols
❌	Cross mark	Symbols
⚠️	Warning	Symbols
❗	Red exclamation mark	Symbols
❓	Red question mark	Symbols
🚫	Prohibited	Symbols
♻️	Recycling symbol	Symbols
♾️	Infinity	Symbols
➡️	Right arrow	Symbols
⬅️	Left arrow	Symbols
⬆️	Up arrow	Symbols
⬇️	Down arrow	Symbols
▶️	Play button	Symbols
⏸️	Pause button	Symbols
⏹️	Stop button	Symbols
1️⃣	Keycap 1	Symbols
🏳️‍🌈	Rainbow flag	Flags
🏴‍☠️	Pirate flag	Flags
🇮🇹	Flag Italy	Flags
🇪🇺	Flag European Union	Flags
🇬🇧	Flag United Kingdom	Flags
🇺🇸	Flag United States	Flags
🇫🇷	Flag France	Flags
🇩🇪	Flag Germany	Flags
🇪🇸	Flag Spain	Flags
🇯🇵	Flag Japan	Flags
"""
FAVORITE_SYMBOLS = "→←↑↓↔✓✗★☆•…—–§¶©®™€£¥°µΩπλ∞±×÷≈≠≤≥√∑∫⌘⏎⌫⚠❤😀👍🚀📁"
SYMBOL_RANGES = (
    (0xA1, 0xFF), (0x370, 0x3FF), (0x2000, 0x206F), (0x20A0, 0x20CF),
    (0x2100, 0x214F), (0x2190, 0x22FF), (0x2300, 0x23FF), (0x2500, 0x27BF),
    (0x1F300, 0x1F64F), (0x1F680, 0x1F6FF), (0x1F900, 0x1F9FF),
)
POSIX_SHELLS = ("bash", "zsh", "fish", "ksh", "mksh", "dash", "ash", "sh", "tcsh", "csh", "yash", "nu", "pwsh")
WINDOWS_SHELLS = ("pwsh", "powershell", "cmd", "nu", "bash")
WINDOWS_WORD = re.compile(r"""(?:[^\s|;&<>'"]+|'(?:[^']|'')*'|"(?:""|[^"])*")+""")
WINDOWS_TOKEN = re.compile(r"""(?:[^\s|;&<>'"]+|'(?:[^']|'')*'?|"(?:""|[^"])*"?)+$""")
TERMINAL_PROGRAMS = {
    "nano", "rnano", "pico", "micro", "vi", "vim", "nvim", "view", "emacs", "emacsclient",
    "hx", "helix", "kak", "joe", "jed", "mg", "mcedit",
    "less", "more", "most", "man", "htop", "btop", "top", "atop", "nmon",
}
EDIT_KEYS = (
    ("Start of line", "beginning-of-line", ("home", "c-a"), False),
    ("End of line", "end-of-line", ("end", "c-e"), False),
    ("Previous word", "backward-word", ("c-left", "escape b", "escape left"), False),
    ("Next word", "forward-word", ("c-right", "escape f", "escape right"), False),
    ("Delete to start of line", "unix-line-discard", ("c-u",), True),
    ("Delete to end of line", "kill-line", ("c-k",), True),
    ("Delete previous word", "unix-word-rubout", ("c-w",), True),
    ("Delete next word", "kill-word", ("escape d",), True),
    ("Transpose characters", "transpose-chars", ("c-t",), True),
    ("Paste from Workbench clipboard", "yank", ("c-y", "s-insert"), True),
)


@dataclass(frozen=True)
class Action:
    group: str
    title: str
    callback: Callable[[], None]
    keys: tuple[str, ...] = ()
    context: str = "global"

    @property
    def key_label(self) -> str:
        names = {"escape": "Alt", "c-_": "Ctrl+_", "s-tab": "Shift+Tab",
                 "up": "↑", "down": "↓", "left": "←", "right": "→"}
        formatted = []
        for chord in self.keys:
            parts = [names.get(key, key.replace("c-", "Ctrl+").replace("s-", "Shift+").title())
                     for key in chord.split()]
            formatted.append("+".join(parts) if parts[0] == "Alt" else " ".join(parts))
        return " / ".join(formatted)
OUTPUT_MARKS = re.compile(
    r"(?P<match>\[= 100%:[^\]]*\]|\b\d+(?:\.\d+)?%)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
)
FEATURE_HELP = """
⌨ PROMPT
  ← / → move one character. Shift+movement selects in Emacs mode.
  Backspace / Delete erase characters. Enter runs the command or accepts a completion.
  ↑ / ↓ browse commands matching the text before the cursor.
  At the end of the line, → accepts a displayed history suggestion.
  During completion ↑ / ↓ move in the list. Esc dismisses it.
  Ctrl+D deletes forward with text present and exits with an empty prompt.
  Vi mode: Esc enters navigation, i/a insert, h/l move, x deletes,
  u undoes, and v starts selection. Use the palette to return to Emacs mode.
  Editor uses VISUAL or EDITOR, or an available editor. It returns text for review.
  Copy, cut and paste use the Workbench clipboard. OS paste is handled by the terminal.

🖱 PALETTE AND PANES
  Click the action bar or open the palette. Type to filter, use ↑ / ↓ or the
  wheel to browse, Page Up/Down to page, Enter or click to choose, and Esc
  or Close to dismiss. Mouse drag selects text in the prompt or output.
  Click a folder to enter or a file to insert its quoted path.
  Files: ↑ / ↓ select, Enter opens, Backspace goes to parent, Esc returns.
  Widgets: ↑ / ↓ switch, Delete removes the selected widget, Esc returns.
  The wheel scrolls files, widget logs and output. --no-mouse disables capture.
  Output search: Enter accepts the match, Esc cancels; the palette offers
  controls to find the next/previous match and jump to the beginning/end.
  On macOS, use Fn/Globe with media keys for F1–F12 and Fn+Delete for forward Delete.
  Alt shortcuts require a terminal that sends Meta, or press Esc then the key.

🛠 WORKBENCH COMMANDS
  help / :help / F1        Show this reference. :keys / F7 opens the palette.
  :symbols / F11           Open the character map. Filter by name, symbol, or U+ code.
  :emoji / Ctrl+G          Open the emoji table. Search by name, category, glyph, or U+ code.
  :shell [NAME]            List detected shells or switch to one on PATH.
  :tty [COMMAND]           Open the selected native shell or run a foreground command.
  :native COMMAND          Run without Workbench's cd/pwd/ls interception.
  :queue always -- COMMAND
  :queue success -- COMMAND [ --else ALTERNATIVE]
  :queue failure -- COMMAND [ --else ALTERNATIVE]
  :queue / :queue list / :queue clear   View or clear waiting commands.
  cd [DIRECTORY] / cd -    Change or return to the previous dashboard directory.
  pwd                      Show the dashboard directory.
  ls [-alh] [DIRECTORY]    Mark exact duplicates.
  ls --similar[=PERCENT]   Compare small files by content (default cutoff: 80).
  :widget add live NAME -- COMMAND
  :widget add every SECONDS NAME -- COMMAND
  :widget list / :widget remove NAME
  py / node / nodejs       Enter a persistent interpreter prompt; type code directly.
  :py / :node              Switch interpreters from either prompt.
  :back / Ctrl+D           Return from the interpreter to the shell, keeping its state.
  :clear                   Reset the active interpreter. py clear and node clear
                           reset their respective sessions from either prompt.
  :theme / Alt+T           Choose a color theme.
  :theme NAME_OR_PATH      Apply a preset or a local VS Code JSON/JSONC theme file.
  :session add NAME -- COMMAND   Configure a persistent external program prefix.
  :session update NAME -- COMMAND   Replace its startup command and keep its key binding.
  :session bind NAME Alt+1       Bind an external prefix to Alt+1 through Alt+9.
  :session unbind NAME / :session list / :session remove NAME
  NAME INPUT / NAME clear   Send a line to the program or reset it.
  exit                     Quit and stop active widgets.

  nano, micro, Vim, and other recognized terminal apps open directly.
  Use :tty COMMAND for other programs that need terminal input or a full screen.
  Use :tty without a command for persistent shell state and native shortcuts.
  Widgets keep the directory and shell they were created with.
  F4 AI completion sends the input line and shell/OS context to your configured
  endpoint. Choose a suggestion to insert it; run it separately after review.
  Use --help for startup options, including --shell and --edit-mode.
  Other options: --list-shells, --no-mouse, --state-dir, --theme, --ai-url,
  --ai-model, --ai-timeout. Authentication uses TERMINAL_AI_KEY.
"""


@lru_cache(maxsize=32)
def find_emoji(query: str):
    tokens = query.casefold().strip().strip(":").replace("_", " ").replace("-", " ").split()
    matches = []
    for row in EMOJI_DATA.splitlines():
        glyph, name, category = row.split("\t")
        codes = " ".join(f"U+{ord(char):04X}" for char in glyph)
        searchable = f"{glyph} {name} {category} {codes}".casefold().replace("-", " ")
        if all(token in searchable for token in tokens):
            matches.append((glyph, name, category))
    return tuple(matches)


@lru_cache(maxsize=1)
def symbol_catalog():
    chars = dict.fromkeys(FAVORITE_SYMBOLS)
    for first, last in SYMBOL_RANGES:
        chars.update(dict.fromkeys(chr(point) for point in range(first, last + 1)))
    return tuple((char, name) for char in chars
                 if char.isprintable() and (name := unicodedata.name(char, "")))


@lru_cache(maxsize=32)
def find_symbols(query: str):
    query = query.strip()
    exact = []
    hex_code = re.fullmatch(r"(?:U\+|0x)([0-9A-Fa-f]{1,6})", query, re.IGNORECASE)
    if hex_code:
        try:
            char = chr(int(hex_code[1], 16))
            if char.isprintable():
                exact.append((char, unicodedata.name(char, "UNICODE CHARACTER")))
        except ValueError:
            pass
        return tuple(exact)
    if query:
        try:
            char = unicodedata.lookup(query.upper())
            if len(char) == 1 and char.isprintable():
                exact.append((char, unicodedata.name(char, "UNICODE CHARACTER")))
        except KeyError:
            pass
    tokens = query.casefold().split()
    return tuple(dict.fromkeys([
        *exact,
        *((char, name) for char, name in symbol_catalog()
          if all(token in f"{char} U+{ord(char):04X} {name}".casefold() for token in tokens)),
    ]))


def output_fragments(line: str):
    if line.startswith(("🚀 ", "🔎 ", "✨ ")):
        return [("class:output-command", line)]
    if line.startswith(("🛑 ", "⚠ ", "❌ ")):
        return [("class:error", line)]
    if line.startswith(("✅ ", "📭 ")):
        return [("class:output-success", line)]
    fragments = []
    start = 0
    for mark in OUTPUT_MARKS.finditer(line):
        fragments.append(("", line[start:mark.start()]))
        fragments.append((f"class:output-{mark.lastgroup}", mark[0]))
        start = mark.end()
    fragments.append(("", line[start:]))
    return fragments


class OutputLexer(Lexer):
    def lex_document(self, document):
        lines = document.lines
        return lambda index: output_fragments(lines[index]) if 0 <= index < len(lines) else []


class ScrollControl(FormattedTextControl):
    def __init__(self, content, scroll):
        super().__init__(content, focusable=True)
        self.scroll = scroll

    def mouse_handler(self, event):
        if event.event_type in (MouseEventType.SCROLL_UP, MouseEventType.SCROLL_DOWN):
            self.scroll(-1 if event.event_type == MouseEventType.SCROLL_UP else 1)
            return None
        return super().mouse_handler(event)


def clean(text: str, multiline: bool = True) -> str:
    allowed = "\n\t" if multiline else ""
    return "".join(char for char in ESCAPES.sub("", text)
                   if char.isprintable() or char in allowed)


def size_text(size: int, human: bool = True) -> str:
    if not human:
        return str(size)
    scaled = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
        if scaled < 1024 or unit == "PiB":
            return f"{scaled:.0f} {unit}" if unit == "B" else f"{scaled:.1f} {unit}"
        scaled /= 1024
    raise AssertionError("unreachable")


def working_path(cwd: Path, value: str) -> Path:
    return cwd / os.path.expandvars(os.path.expanduser(value))


@dataclass(frozen=True)
class Shell:
    executable: str

    @property
    def name(self) -> str:
        return Path(self.executable).stem.lower()

    @property
    def powershell(self) -> bool:
        return self.name in ("pwsh", "powershell")

    def argv(self, command: str | None = None) -> list[str]:
        if self.powershell:
            if command is None:
                return [self.executable, "-NoLogo"]
            script = (
                "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
                "$OutputEncoding = [Console]::OutputEncoding; "
                f"{command}\n"
                "if (-not $?) { if ($LASTEXITCODE) { exit $LASTEXITCODE }; exit 1 }"
            )
            encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
            return [self.executable, "-NoLogo", "-NonInteractive", "-EncodedCommand", encoded]
        if command is not None:
            return [self.executable, "-c", command]
        return [self.executable] if self.name in ("cmd", "nu") else [self.executable, "-i"]

    def foreground(self, command: str, cwd: Path):
        options = {"cwd": cwd, "env": self.environment()}
        if self.name == "cmd" and command:
            return subprocess.call(command, shell=True, executable=self.executable, **options)
        if self.powershell and command:
            encoded = base64.b64encode(command.encode("utf-16-le")).decode("ascii")
            return subprocess.call([self.executable, "-NoLogo", "-EncodedCommand", encoded], **options)
        return subprocess.call(self.argv(command or None), **options)

    def environment(self):
        env = os.environ.copy()
        if os.name == "posix":
            env["SHELL"] = self.executable
        return env

    def quote(self, path: str) -> str:
        if self.powershell:
            return "'" + path.replace("'", "''") + "'"
        if self.name == "cmd":
            return '"' + path + '"'
        return shlex.quote(path)


def available_shells() -> list[Shell]:
    candidates = WINDOWS_SHELLS if os.name == "nt" else POSIX_SHELLS
    found = {}
    for candidate in (os.environ.get("SHELL", ""), *candidates):
        if candidate and (executable := shutil.which(candidate)):
            shell = Shell(os.path.abspath(executable))
            found.setdefault(shell.name, shell)
    return list(found.values())


def choose_shell(requested: str | None = None) -> Shell:
    if requested:
        if executable := shutil.which(os.path.expanduser(requested)):
            return Shell(os.path.abspath(executable))
        raise ValueError(f"Shell executable not found: {requested}")
    shells = available_shells()
    if not shells:
        raise ValueError("No compatible shell was found. Pass --shell with an executable path.")
    return shells[0]


@dataclass(frozen=True)
class Entry:
    path: Path
    info: os.stat_result
    directory: bool
    symlink: bool


def entries(root: Path, hidden: bool) -> list[Entry]:
    from stat import S_ISDIR

    found = []
    with os.scandir(root) as listing:
        for item in listing:
            if not hidden and item.name.startswith("."):
                continue
            try:
                info = item.stat(follow_symlinks=False)
                symlink = item.is_symlink()
                directory = item.is_dir() if symlink else S_ISDIR(info.st_mode)
            except OSError:
                continue
            found.append(Entry(Path(item.path), info, directory, symlink))
    return sorted(found, key=lambda item: (not item.directory, item.path.name.casefold(), item.path.name))


def signature(path: Path) -> bytes:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.digest()


def grams(path: Path) -> set[bytes]:
    with path.open("rb") as source:
        data = source.read(SIMILARITY_BYTES + 1)
    if len(data) > SIMILARITY_BYTES:
        raise ValueError("file exceeded the similarity size limit")
    if len(data) < 4:
        return {data}
    return {data[index:index + 4] for index in range(len(data) - 3)}


def enhanced_ls(cwd: Path, args: list[str]) -> tuple[str, int] | None:
    from stat import S_ISREG, filemode

    parser = argparse.ArgumentParser(prog="ls", add_help=False, exit_on_error=False)
    parser.add_argument("-a", "--all", action="store_true")
    parser.add_argument("-l", action="store_true")
    parser.add_argument("-h", "--human-readable", action="store_true")
    # Bare --similar has no argument so a following directory remains unambiguous.
    parser.add_argument("--similar", nargs="?", const=80.0, type=float)
    parser.add_argument("--help", action="store_true")
    parser.add_argument("directory", nargs="?", default=".")
    split = args.index("--") if "--" in args else len(args)
    similarity_requested = any(arg == "--similar" or arg.startswith("--similar=") for arg in args[:split])
    try:
        normalized = [arg if arg != "--similar" else "--similar=80" for arg in args[:split]]
        options, unknown = parser.parse_known_args(normalized + args[split:])
        if unknown:
            if not similarity_requested:
                return None
            raise ValueError(f"unsupported arguments: {' '.join(unknown)}")
        if options.help:
            return ("Usage: ls [-alh] [--similar[=PERCENT]] [DIRECTORY]\n"
                    "Use ':native ls' or ':native dir' to call the selected shell's listing command.\n", 0)
        if options.similar is not None and not 0 <= options.similar <= 100:
            raise ValueError("--similar must be from 0 to 100")
        listed = entries(working_path(cwd, options.directory), options.all)
    except NotADirectoryError as error:
        if not similarity_requested:
            return None
        return f"ls: {error}\n", 2
    except (OSError, ValueError, argparse.ArgumentError) as error:
        return f"ls: {error}\n", 2

    sizes: dict[int, list[Entry]] = {}
    for entry in listed:
        if S_ISREG(entry.info.st_mode):
            sizes.setdefault(entry.info.st_size, []).append(entry)
    groups: dict[tuple[int, bytes], list[Path]] = {}
    warnings = []
    for group in sizes.values():
        if len(group) < 2:
            continue
        for entry in group:
            try:
                groups.setdefault((entry.info.st_size, signature(entry.path)), []).append(entry.path)
            except OSError as error:
                warnings.append(str(error))
    duplicates = {}
    for identical in groups.values():
        if len(identical) > 1:
            for path in identical:
                duplicates[path] = identical

    output = []
    def name(path: Path) -> str:
        return clean(shlex.quote(path.name), multiline=False)

    for entry in listed:
        prefix = ("🔗 " if entry.symlink else "📁 " if entry.directory else "📄 ")
        if options.l:
            modified = datetime.fromtimestamp(entry.info.st_mtime).strftime("%Y-%m-%d %H:%M")
            prefix = (
                f"{filemode(entry.info.st_mode)}  "
                f"{size_text(entry.info.st_size, options.human_readable):>12}  {modified}  "
                + prefix
            )
        note = ""
        if entry.path in duplicates:
            peers = ", ".join(name(path) for path in duplicates[entry.path] if path != entry.path)
            note = f"  [= 100%: {peers}]"
        output.append(prefix + name(entry.path) + ("/" if entry.directory else "") + note)
    if not output:
        output.append("📭 (empty directory)")

    if options.similar is not None:
        candidates = [entry for entry in listed if S_ISREG(entry.info.st_mode)
                      and entry.info.st_size <= SIMILARITY_BYTES]
        output.append(f"\n🔎 Content similarity ≥ {options.similar:g}%")
        compared: list[tuple[Path, set[bytes]]] = []
        matches: list[tuple[float, Path, Path]] = []
        for entry in candidates[:SIMILARITY_FILES]:
            try:
                current = grams(entry.path)
            except (OSError, ValueError) as error:
                warnings.append(f"{entry.path}: {error}")
                continue
            for other, previous in compared:
                if other in duplicates.get(entry.path, ()):
                    continue
                score = 200 * len(current & previous) / (len(current) + len(previous))
                if score >= options.similar:
                    matches.append((score, other, entry.path))
            compared.append((entry.path, current))
        output.extend(f"  {score:5.1f}%  {name(left)} ↔ {name(right)}"
                      for score, left, right in sorted(matches, key=lambda pair: -pair[0]))
        if not matches:
            output.append("  No additional matches.")
        excluded = sum(len(group) for group in sizes.values()) - len(compared)
        output.append(f"  Compared {len(compared)} files, skipped {excluded} "
                      f"(up to {SIMILARITY_FILES} files, {size_text(SIMILARITY_BYTES)} each).")
    output.extend(f"ls: {warning}" for warning in warnings)
    return clean("\n".join(output)) + "\n", int(bool(warnings))


@dataclass(frozen=True)
class AIConfig:
    base_url: str
    model: str
    key: str
    timeout: float

    def suggestions(self, prefix: str, shell: Shell, interpreter=None) -> list[str]:
        endpoint = self.base_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        system = {"Darwin": "macOS", "Windows": "Windows"}.get(platform.system(), platform.system())
        shell_context = f"{shell.name} on {system}. "
        if system in ("macOS", "FreeBSD", "OpenBSD", "NetBSD"):
            shell_context += "Prefer the system's BSD-style utilities over GNU-only flags. "
        elif system == "Windows":
            shell_context += "Prefer native Windows commands and the selected shell's syntax. "
        context = (f"Complete a line for the {'Python' if interpreter == 'py' else 'Node.js'} REPL on {system}. "
                   "Return executable code without a shell or interpreter prefix. "
                   if interpreter else f"Complete a command line for {shell_context}")
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": (
                    context +
                    "Return three candidate full command lines as a JSON array of strings, "
                    "without Markdown or explanations. The input may be natural language "
                    "or a partial command. Prefer read-only commands unless the user explicitly "
                    "asks to change state. For a partial command, preserve its intent."
                )},
                {"role": "user", "content": prefix},
            ],
            "temperature": 0.1,
        }
        request = Request(endpoint, json.dumps(payload).encode(), headers, method="POST")
        with urlopen(request, timeout=self.timeout) as response:
            result = json.loads(response.read(256 * 1024 + 1))
        content = result["choices"][0]["message"]["content"].strip()
        if content.startswith("```"):
            content = "\n".join(content.splitlines()[1:-1])
        values = json.loads(content)
        if not isinstance(values, list):
            raise ValueError("expected a JSON array of commands")
        seen = set()
        commands = []
        for value in values:
            if not isinstance(value, str) or not value.strip() or len(value) > 1500:
                continue
            value = value.strip()
            if value != prefix and value not in seen and all(char.isprintable() for char in value):
                commands.append(value)
                seen.add(value)
            if len(commands) == 3:
                break
        return commands


class ShellCompleter(Completer):
    def __init__(self, workbench: Workbench):
        self.workbench = workbench
        self.commands = sorted(set((*BUILTINS, *self.executables())))

    @staticmethod
    def executables():
        extensions = {suffix.lower() for suffix in os.environ.get("PATHEXT", ".EXE;.COM;.BAT;.CMD").split(";")}
        for directory in os.get_exec_path():
            try:
                with os.scandir(directory or ".") as listing:
                    for entry in listing:
                        if not entry.is_file():
                            continue
                        if os.name == "nt" and Path(entry.name).suffix.lower() in extensions:
                            yield Path(entry.name).stem
                        elif os.name != "nt" and os.access(entry.path, os.X_OK):
                            yield entry.name
            except OSError:
                continue

    def get_completions(self, document: Document, complete_event: CompleteEvent):
        line = document.text_before_cursor
        if not document.text_after_cursor:
            for suggestion in self.workbench.suggestions.get(line, ()):
                yield Completion(suggestion, start_position=-len(line), display_meta="AI · review")
        mode = self.workbench.interpreter_mode
        if mode and not line.startswith(":"):
            word = (re.search(r"[\w$]+$", line) or [""])[0]
            names = (sorted(set(keyword.kwlist) | set(dir(builtins))) if mode == "py" else
                     "async await Boolean Buffer class console const Date export false function import "
                     "JSON let Math new null Number Object process Promise require return String true "
                     "undefined var".split())
            for name in names:
                if name.startswith(word) and name != word and not name.startswith("_"):
                    yield Completion(name, start_position=-len(word), display_meta=mode)
            return
        windows = os.name == "nt"
        match = (WINDOWS_TOKEN if windows else TOKEN).search(line)
        token = match[0] if match else ""
        try:
            prefix = token.strip("'\042") if windows else shlex.split(token)[0] if token else ""
        except (ValueError, IndexError):
            prefix = token.lstrip("'\042")
        before = line[:len(line) - len(token)].rstrip()
        command_position = not before or before.endswith(("|", ";", "&"))
        if command_position and "/" not in prefix and (not windows or "\\" not in prefix):
            shell_commands = {
                "cmd": ("dir", "copy", "move", "type", "echo", "set", "where", "cls"),
                "pwsh": ("Get-ChildItem", "Get-Command", "Get-Content", "Get-Help", "Get-Process", "Select-String", "Where-Object"),
                "powershell": ("Get-ChildItem", "Get-Command", "Get-Content", "Get-Help", "Get-Process", "Select-String", "Where-Object"),
            }
            candidates = dict.fromkeys((*shell_commands.get(self.workbench.shell.name, ()),
                                        *self.workbench.session_configs, *self.commands))
            for command in candidates:
                if os.path.normcase(command).startswith(os.path.normcase(prefix)) and command != prefix:
                    yield Completion(command, start_position=-len(token), display_meta="command")
        if before == ":shell":
            for shell in available_shells():
                if shell.name.startswith(prefix) and shell.name != prefix:
                    yield Completion(shell.name, start_position=-len(token), display_meta="shell")
            return
        if before == "ls" and prefix.startswith("-"):
            for flag in ("-a", "-l", "-h", "--all", "--human-readable", "--similar", "--help"):
                if flag.startswith(prefix) and flag != prefix:
                    yield Completion(flag, start_position=-len(token), display_meta="ls option")
            return
        if before == ":widget":
            for action in ("add", "list", "remove"):
                if action.startswith(prefix) and action != prefix:
                    yield Completion(action, start_position=-len(token), display_meta="widget action")
        if before == ":widget add":
            for mode in ("live", "every"):
                if mode.startswith(prefix) and mode != prefix:
                    yield Completion(mode, start_position=-len(token), display_meta="widget mode")
        if before == ":queue":
            for action in ("always", "success", "failure", "list", "clear"):
                if action.startswith(prefix) and action != prefix:
                    yield Completion(action, start_position=-len(token), display_meta="queue action")
            return

        if windows:
            prefix = prefix.replace("\\", "/")
        _, _, fragment = prefix.rpartition("/")
        leading = prefix[:len(prefix) - len(fragment)]
        root = working_path(self.workbench.cwd, leading or ".")
        try:
            items = entries(root, hidden=fragment.startswith("."))
        except OSError:
            return
        for item in items:
            if not os.path.normcase(item.path.name).startswith(os.path.normcase(fragment)) or (before == "cd" and not item.directory):
                continue
            value = leading + item.path.name + ("/" if item.directory else "")
            if leading.startswith(("~", "$")) and value != shlex.quote(value):
                expanded = str(working_path(self.workbench.cwd, value))
                value = expanded + ("/" if item.directory else "")
            yield Completion(
                self.workbench.shell.quote(value), start_position=-len(token),
                display=clean(item.path.name) + ("/" if item.directory else ""),
                display_meta="directory" if item.directory else "file",
            )


@dataclass
class Widget:
    name: str
    command: str
    cwd: Path
    shell: Shell
    interval: float | None = None
    status: str = "starting"
    text: str = ""
    task: asyncio.Task | None = field(default=None, repr=False)

    def append(self, text: str) -> None:
        self.text = (self.text + text)[-OUTPUT_LIMIT:]


@dataclass(frozen=True)
class SessionConfig:
    command: str
    key: str = "-"


@dataclass
class RunningSession:
    process: asyncio.subprocess.Process
    output_task: asyncio.Task
    encoding: str


@dataclass(frozen=True)
class QueuedCommand:
    condition: str
    command: str
    alternative: str
    shell: Shell
    cwd: Path

    def select(self, status: int) -> str:
        if self.condition == "always" or (self.condition == "success") == (status == 0):
            return self.command
        return self.alternative


async def terminate(process: asyncio.subprocess.Process) -> None:
    if os.name == "nt":
        def terminate_tree():
            try:
                parent = psutil.Process(process.pid)
                children = parent.children(recursive=True) if process.returncode is None else []
                for child in reversed(children):
                    try:
                        child.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        await asyncio.to_thread(terminate_tree)
        try:
            process.kill()
        except ProcessLookupError:
            pass
        await process.wait()
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    await asyncio.sleep(0.35)
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    await process.wait()


WORKBENCH_STYLE = Style.from_dict({
    "header": "bg:#112231 #cce4f7", "machine": "bold #8edafb",
    "last": "#9eb2c7", "sidebar": "bg:#142437 #c0d0e0",
    "sidebar-title": "bold bg:#244058 #e4f2ff", "selected": "bg:#325674 #ffffff",
    "folder": "#8edafb", "prompt": "bold #8cf2bd", "status": "#e9c07c",
    "footer": "bg:#20374c #e0edf7", "error": "bold #ff9eaa",
    "button": "bold bg:#2a4564 #e3f1ff", "button-run": "bold bg:#175546 #adffda",
    "button-ai": "bold bg:#4b356e #efc9ff", "button-stop": "bold bg:#622c45 #ffd0d9",
    "clock": "bold #f6d380", "memory": "#c5a6ff", "disk": "#86dfbc",
    "output": "#dde8f5", "output-command": "bold #77deff",
    "output-success": "bold #8febad", "output-match": "bold #ffdc80",
    "output-number": "#a9c5ff", "file": "#e0e9fa",
    "palette": "bg:#1b2c47 #e3f1ff",
    "completion-menu.completion": "bg:#293952 #e1edff",
    "completion-menu.completion.current": "bg:#7858aa #ffffff",
    "completion-menu.meta.completion": "bg:#293952 #c8b7fd",
    "completion-menu.meta.completion.current": "bg:#7858aa #ffffff",
})


THEME_ROLES = ("background", "foreground", "panel", "header", "selection", "selected",
               "accent", "success", "warning", "error", "muted", "purple")
THEME_PRESETS = {
    "Workbench": "17273c dde8f5 142437 112231 325674 ffffff 77deff 8febad f6d380 ff9eaa 9eb2c7 c5a6ff",
    "Dark+": "1e1e1e d4d4d4 252526 333333 094771 ffffff 4fc1ff 6a9955 dcdcaa f48771 969696 c586c0",
    "Light+": "ffffff 242424 f3f3f3 e6e6e6 cce5ff 1f1f1f 005fb8 007c3e 825100 b5200d 616161 7a3e9d",
    "Monokai": "272822 f8f8f2 30312a 3e3d32 49483e f8f8f2 66d9ef a6e22e e6db74 f92672 a59f85 ae81ff",
    "Darcula": "2b2b2b a9b7c6 313335 3c3f41 214283 ffffff 6897bb 6a8759 ffc66d ff6b68 9499a2 9876aa",
    "Dracula": "282a36 f8f8f2 21222c 343746 44475a f8f8f2 8be9fd 50fa7b f1fa8c ff5555 b4b9d1 bd93f9",
    "One Dark": "282c34 abb2bf 21252b 333842 3e4451 ffffff 61afef 98c379 e5c07b e06c75 8b93a3 c678dd",
    "Solarized Dark": "002b36 93a1a1 073642 0f414d 175160 fdf6e3 268bd2 859900 b58900 dc322f 839496 6c71c4",
}


def preset_key(text: str):
    return re.sub(r"[\s_-]+", "", text).casefold()


def theme_object(path: Path, seen=()):
    path = path.resolve()
    if path in seen or len(seen) >= 16:
        raise ValueError(f"Recursive theme include: {path}")
    if path.stat().st_size > 2_000_000:
        raise ValueError("Theme file exceeds 2 MB.")
    text = path.read_text(encoding="utf-8-sig")
    strings = r'"(?:\\.|[^"\\])*"'
    text = re.sub(strings + r"|//[^\r\n]*|/\*[\s\S]*?\*/",
                  lambda match: match[0] if match[0].startswith('"') else " ", text)
    text = re.sub(strings + r"|,(?=\s*[}\]])",
                  lambda match: match[0] if match[0].startswith('"') else "", text)
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("The VS Code theme must be a JSON object.")
    inherited = {}
    if isinstance(data.get("include"), str):
        inherited = theme_object(path.parent / data["include"], (*seen, path))
    colors = data.get("colors", {})
    if not isinstance(colors, dict):
        raise ValueError("The VS Code theme's colors field must be an object.")
    return {**inherited, **data, "colors": {**inherited.get("colors", {}), **colors}}


def theme_color(value, background):
    if not isinstance(value, str) or not re.fullmatch(r"#[\da-fA-F]{3,4}|#[\da-fA-F]{6}|#[\da-fA-F]{8}", value):
        return None
    digits = value[1:]
    if len(digits) in (3, 4):
        digits = "".join(char * 2 for char in digits)
    if len(digits) == 8:
        alpha = int(digits[6:], 16)
        digits = "".join(f"{(int(digits[i:i + 2], 16) * alpha + int(background[i:i + 2], 16) * (255 - alpha) + 127) // 255:02x}"
                         for i in (0, 2, 4))
    return digits


def theme_selection(value: str, folder: Path) -> str:
    for name in THEME_PRESETS:
        if preset_key(name) == preset_key(value):
            return name
    return str(folder / Path(value).expanduser())


def load_theme(value: str, folder: Path):
    for name, palette in THEME_PRESETS.items():
        if preset_key(name) == preset_key(value):
            if name == "Workbench":
                return name, WORKBENCH_STYLE
            return name, build_theme_style(dict(zip(THEME_ROLES, palette.split())))
    path = folder / Path(value).expanduser()
    data = theme_object(path)
    name = data.get("name")
    colors = data["colors"]
    default = "Light+" if data.get("type") in ("light", "hcLight") else "Dark+"
    palette = dict(zip(THEME_ROLES, THEME_PRESETS[default].split()))
    sources = {
        "background": ("terminal.background", "editor.background"),
        "foreground": ("terminal.foreground", "editor.foreground", "foreground"),
        "panel": ("sideBar.background", "panel.background"),
        "header": ("titleBar.activeBackground", "statusBar.background"),
        "selection": ("list.activeSelectionBackground", "editor.selectionBackground"),
        "selected": ("list.activeSelectionForeground", "editor.selectionForeground"),
        "accent": ("terminal.ansiCyan", "textLink.foreground", "focusBorder"),
        "success": ("terminal.ansiGreen", "gitDecoration.addedResourceForeground"),
        "warning": ("terminal.ansiYellow", "editorWarning.foreground"),
        "error": ("errorForeground", "terminal.ansiRed"),
        "muted": ("descriptionForeground", "terminal.ansiBrightBlack"),
        "purple": ("terminal.ansiMagenta",),
    }
    for role, keys in sources.items():
        for key in keys:
            if color := theme_color(colors.get(key), palette["background"]):
                palette[role] = color
                break
    return (name if isinstance(name, str) and name else path.stem), build_theme_style(palette)


def build_theme_style(palette):
    def fg(role):
        return "#" + palette[role]

    def duo(foreground, background):
        return f"bg:{fg(background)} {fg(foreground)}"

    return Style.from_dict({
        "": duo("foreground", "background"),
        "header": duo("foreground", "header"),
        "machine": "bold " + fg("accent"), "last": fg("muted"),
        "sidebar": duo("foreground", "panel"), "sidebar-title": "bold " + duo("foreground", "header"),
        "selected": "bold " + duo("selected", "selection"),
        "folder": fg("accent"), "prompt": "bold " + fg("success"), "status": fg("warning"),
        "footer": duo("foreground", "header"), "error": "bold " + fg("error"),
        "button": "bold " + duo("foreground", "panel"), "button-run": "bold " + duo("success", "panel"),
        "button-ai": "bold " + duo("purple", "panel"), "button-stop": "bold " + duo("error", "panel"),
        "clock": "bold " + fg("warning"), "memory": fg("purple"), "disk": fg("success"),
        "output": duo("foreground", "background"), "output-command": "bold " + fg("accent"),
        "output-success": "bold " + fg("success"), "output-match": "bold " + fg("warning"),
        "output-number": fg("purple"), "file": fg("foreground"),
        "palette": duo("foreground", "panel"),
        "completion-menu.completion": duo("foreground", "panel"),
        "completion-menu.completion.current": duo("selected", "selection"),
        "completion-menu.meta.completion": duo("purple", "panel"),
        "completion-menu.meta.completion.current": duo("selected", "selection"),
    })


async def start_captured(cwd: Path, *, shell=None, command=None, argv=None,
                         stdin=asyncio.subprocess.DEVNULL):
    env = shell.environment() if shell is not None else os.environ.copy()
    env.update(PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    options = dict(
        cwd=cwd, stdin=stdin,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        env=env,
    )
    if os.name != "nt":
        options["start_new_session"] = True
    encoding = "utf-8"
    if shell is not None and shell.name == "cmd":
        import ctypes

        code_page = ctypes.windll.kernel32.GetConsoleOutputCP()
        encoding = f"cp{code_page}" if code_page else "oem"
        process = await asyncio.create_subprocess_shell(command, executable=shell.executable, **options)
    else:
        process = await asyncio.create_subprocess_exec(*(argv if argv is not None else shell.argv(command)), **options)
    return process, encoding


async def relay_output(process, encoding, receive):
    decoder = codecs.getincrementaldecoder(encoding)(errors="replace")
    pending = ""
    try:
        while chunk := await process.stdout.read(4096):
            pending += decoder.decode(chunk)
            # Buffer a possible partial terminal escape so it cannot affect the UI.
            last_escape = pending.rfind("\x1b")
            if last_escape != -1 and ESCAPES.match(pending, last_escape) is None:
                if len(pending) - last_escape < 1024:
                    receive(clean(pending[:last_escape].replace("\r\n", "\n").replace("\r", "\n")))
                    pending = pending[last_escape:]
                    continue
            receive(clean(pending.replace("\r\n", "\n").replace("\r", "\n")))
            pending = ""
        receive(clean(pending + decoder.decode(b"", final=True)))
        return await process.wait()
    except asyncio.CancelledError:
        if process.returncode is None or os.name != "nt":
            await asyncio.gather(terminate(process), process.communicate())
        raise


async def stream(command: str, cwd: Path, receive: Callable[[str], None], shell: Shell) -> int:
    startup = asyncio.create_task(start_captured(cwd, shell=shell, command=command))
    try:
        process, encoding = await asyncio.shield(startup)
    except asyncio.CancelledError:
        try:
            process, encoding = await startup
        except OSError:
            pass
        else:
            # Drain the pipes while waiting for the interrupted process to exit.
            await asyncio.gather(terminate(process), process.communicate())
        raise
    return await relay_output(process, encoding, receive)


def write_state(path: Path, contents: str):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False,
                                     encoding="utf-8", newline="\n") as temp:
        temp_path = Path(temp.name)
        try:
            temp.write(contents)
            temp.close()
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def validate_session_command(command: str):
    if re.fullmatch(r"bc(?:\.exe)?(?:\s+--?[A-Za-z][-A-Za-z]*)*\s+(?:-e|--expression)", command.strip()):
        raise ValueError("bc needs an expression after -e. Use bc -q to read session input from stdin.")


class Workbench:
    def __init__(self, ai: AIConfig | None, state: Path, mouse: bool = True,
                 shell: Shell | None = None, edit_mode: str | None = None, theme: str | None = None):
        self.cwd = Path.cwd()
        state = state.absolute()
        self.preferences = state / "preferences"
        self.message = ""
        if theme is None:
            try:
                self.theme_name, self.theme_style = load_theme(self.read_preference("theme") or "Workbench", self.cwd)
            except (OSError, ValueError) as error:
                self.message = f"Could not restore theme: {clean(str(error), False)}"
                self.theme_name, self.theme_style = load_theme("Workbench", self.cwd)
        else:
            self.theme_name, self.theme_style = load_theme(theme, self.cwd)
        if shell is None:
            try:
                shell = choose_shell(self.read_preference("shell"))
            except ValueError as error:
                self.message = f"Could not restore shell: {clean(str(error), False)}"
                shell = choose_shell()
        self.interpreter_mode = None
        self.previous_cwd = self.cwd
        self.ai = ai
        self.shell = shell
        self.suggestions: dict[str, list[str]] = {}
        self.ai_task: asyncio.Task | None = None
        self.command_task: asyncio.Task[int] | None = None
        self.command_queue: deque[QueuedCommand] = deque()
        self.interrupting = False
        self.exit_when_idle = False
        self.paused_exit_status: int | None = None
        self.command = ""
        self.last = "—"
        self.last_status = ""
        self.files: list[Entry] = []
        self.show_hidden = self.read_preference("show-hidden") == "true"
        self.show_sidebar = self.read_preference("sidebar") != "false"
        self.file_index = 0
        self.widget_index = 0
        self.widget_scroll = 0
        self.widgets: dict[str, Widget] = {}
        self.closing = False
        self.hostname = socket.gethostname()
        self.user = getpass.getuser()
        self.machine = platform.uname()
        if sys.platform == "darwin":
            version = platform.mac_ver()[0]
            self.os_name = f"macOS {version}" if version else "macOS"
        elif sys.platform.startswith("linux"):
            try:
                self.os_name = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
            except OSError:
                self.os_name = "Linux"
        else:
            self.os_name = platform.system()
        self.resource_cache: tuple[int, list[tuple[str, str]]] = (-1, [])
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.session_file = state / "sessions.tsv"
        self.session_configs = self.load_session_configs()
        self.sessions: dict[str, RunningSession] = {}
        history_path = state / "history"
        history_path.touch(mode=0o600, exist_ok=True)
        self.output_search = SearchToolbar(ignore_case=True)
        self.output = TextArea(text="✨ Terminal Workbench · Open Help for shortcuts\n", read_only=True,
                               lexer=OutputLexer(), style="class:output", focus_on_click=True,
                               scrollbar=True, wrap_lines=True, focusable=True, search_field=self.output_search)
        self.input = TextArea(
            height=1, multiline=False, wrap_lines=False, history=FileHistory(str(history_path)),
            completer=ShellCompleter(self), complete_while_typing=False,
            accept_handler=self.submit, prompt=self.prompt, focus_on_click=True,
            auto_suggest=AutoSuggestFromHistory(),
        )
        self.input.buffer.enable_history_search = Always()
        self.palette_mode = ""
        self.palette_index = 0
        self.palette_query = TextArea(height=1, multiline=False, prompt="🔎 Filter: ", focus_on_click=True)
        self.palette_query.buffer.on_text_changed += self.reset_palette_index
        self.palette_control = ScrollControl(self.palette_content, self.move_palette)
        self.file_control = ScrollControl(self.file_panel, self.move_file)
        self.widget_control = ScrollControl(self.widget_panel, self.scroll_widget)
        self.reload_files()
        self.file_window = Window(self.file_control, height=Dimension(min=4, preferred=14), wrap_lines=False)
        self.widget_window = Window(self.widget_control, height=Dimension(min=5, preferred=12), wrap_lines=False)
        sidebar = HSplit([
            Window(FormattedTextControl(self.file_actions), height=1, style="class:sidebar-title"),
            self.file_window,
            Window(FormattedTextControl(self.widget_actions), height=1, style="class:sidebar-title"),
            self.widget_window,
        ], width=Dimension(min=26, preferred=34, max=40), style="class:sidebar")
        body = VSplit([
            HSplit([
                self.output,
                self.output_search,
                Window(FormattedTextControl(self.status), height=1, style="class:status"),
                self.input,
            ], width=Dimension(min=24)),
            ConditionalContainer(sidebar, filter=Condition(lambda: self.show_sidebar)),
        ])
        root = FloatContainer(
            HSplit([
                Window(FormattedTextControl(self.header), height=3, style="class:header"),
                body,
                Window(FormattedTextControl(self.footer), height=2, style="class:footer"),
            ]),
            [
                Float(xcursor=True, bottom=3, content=CompletionsMenu(max_height=10)),
                Float(top=3, bottom=3, left=2, right=2, transparent=False, content=ConditionalContainer(
                    HSplit([
                        Window(FormattedTextControl(self.palette_title), height=1, style="class:sidebar-title"),
                        ConditionalContainer(self.palette_query, filter=Condition(lambda: self.palette_mode != "exit")),
                        Window(self.palette_control, wrap_lines=False),
                    ], style="class:palette", modal=True),
                    filter=Condition(lambda: bool(self.palette_mode)),
                )),
            ],
        )
        self.app = Application(
            layout=Layout(root, focused_element=self.input), key_bindings=self.bindings(),
            full_screen=True, mouse_support=mouse, refresh_interval=1,
            editing_mode=EditingMode.VI if (edit_mode or self.read_preference("edit-mode")) == "vi"
            else EditingMode.EMACS,
            style=DynamicStyle(lambda: self.theme_style),
        )

    def machine_stats(self):
        second = int(time.monotonic())
        if self.resource_cache[0] == second:
            return self.resource_cache[1]
        parts = [("class:machine", f"⚡ {os.cpu_count() or '?'} CPUs")]
        try:
            load = "/".join(f"{value:.2f}" for value in os.getloadavg())
            parts.append(("class:machine", f"📈 load {load}"))
        except (AttributeError, OSError):
            pass
        try:
            memory = psutil.virtual_memory()
            parts.append(("class:memory", f"🧠 RAM {size_text(memory.total - memory.available)}/{size_text(memory.total)}"))
        except (OSError, psutil.Error):
            pass
        try:
            seconds = max(0, int(time.time() - psutil.boot_time()))
            days, remaining = divmod(seconds, 86400)
            hours, remaining = divmod(remaining, 3600)
            parts.append(("class:clock", f"⏱ up {days}d {hours}h {remaining // 60}m"))
        except (OSError, psutil.Error):
            pass
        try:
            usage = shutil.disk_usage(self.cwd)
            parts.append(("class:disk", f"💾 disk {size_text(usage.free)} free"))
        except OSError:
            pass
        self.resource_cache = second, parts
        return self.resource_cache[1]

    def header(self):
        now = datetime.now().astimezone().strftime("%a %Y-%m-%d %H:%M:%S %Z")
        host = clean(f"{self.user}@{self.hostname}  ·  {self.os_name}  ·  {self.machine.release}  {self.machine.machine}")
        rows = [("class:clock", f"  🕒 {now}  "), ("class:machine", f"💻 {host}\n"), ("", "  ")]
        for style, text in self.machine_stats():
            rows.extend(((style, text), ("", "  ")))
        rows.extend([
            ("class:folder", f"📂 {clean(str(self.cwd), False)}\n"),
            ("class:last", f"  🐚 {self.shell.name}  ·  📜 Last: {clean(self.last, False)} {self.last_status}"),
        ])
        return rows

    def prompt(self):
        if self.interpreter_mode:
            label = "🐍 Python" if self.interpreter_mode == "py" else "🟢 Node.js"
            return [("class:memory", f"{label} "), ("class:prompt", "❯ ")]
        directory = "~" if self.cwd == Path.home() else self.cwd.name or str(self.cwd)
        parts = [
            ("class:machine", f"👤 {clean(self.user, False)}"),
            ("class:memory", f"💻 {clean(self.hostname.split('.')[0], False)}"),
            ("class:folder", f"📂 {clean(directory, False)}"),
            ("class:clock", f"🐚 {clean(self.shell.name, False)}"),
        ]
        budget = max(0, self.app.output.get_size().columns - 22)
        while len(parts) > 2 and sum(get_cwidth(text) + 3 for _, text in parts) > budget:
            parts.pop(1 if len(parts) == 4 else 0)
        fragments = []
        for style, text in parts:
            if fragments:
                fragments.append(("class:last", " · "))
            while get_cwidth(text) > max(8, budget // len(parts) - 3):
                text = text[:-2] + "…"
            fragments.append((style, text))
        return [*fragments, ("class:prompt", " $ ")]

    def footer(self):
        if self.palette_mode == "exit":
            return [("class:footer", " ↑ / ↓ Choose · Enter Confirm · Esc Keep working")]
        if self.app.layout.is_searching:
            return [
                self.button("🔎 Keep match", accept_search, "button-run"),
                self.button("× Cancel search", stop_search, "button-stop"),
                ("", "\n Type a search term or use Enter / Esc."),
            ]
        return [
            self.button("▶ Run", self.run_input, "button-run"),
            self.button("✨ AI", self.start_ai, "button-ai"),
            self.button("⇥ Complete", self.complete_input),
            self.button("↑ Older", lambda: self.browse_history(-1)),
            self.button("↓ Newer", lambda: self.browse_history(1)),
            self.button("■ Stop", self.interrupt, "button-stop"),
            self.button("🧹 Clear", self.clear_output),
            self.button("😀 Emoji", self.open_emoji),
            ("", "\n"),
            self.button("☰ Actions", self.open_palette),
            self.button("? Help", self.show_help),
            self.button("Ω Symbols", self.open_symbols),
            self.button("📁 Sidebar", self.toggle_sidebar),
            self.button("+ Live", lambda: self.widget_template(False), "button-run"),
            self.button("+ Repeat", lambda: self.widget_template(True), "button-run"),
            self.button("↩ Shell", self.leave_interpreter) if self.interpreter_mode
            else self.button("🖥 Shell", lambda: self.open_palette("shells")),
            self.button("× Exit", self.exit_app, "button-stop"),
        ]

    @staticmethod
    def button(label, action, style="button"):
        def click(event):
            if event.event_type == MouseEventType.MOUSE_UP and event.button == MouseButton.LEFT:
                action()
                return None
            return NotImplemented

        return f"class:{style}", f" {label} ", click

    def show_help(self, *, from_start=True):
        sections = {}
        for action in self.actions():
            shortcut = action.key_label or "Click in Actions"
            sections.setdefault(action.group, []).append(f"  {shortcut:<32} {action.title}")
        shortcuts = "\n\n".join(f"{group.upper()}\n" + "\n".join(lines) for group, lines in sections.items())
        help_text = "\n✨ Terminal Workbench controls\n\n" + shortcuts + "\n" + FEATURE_HELP
        self.append(help_text)
        self.app.layout.focus(self.output)
        if from_start:
            self.output.buffer.cursor_position = max(0, len(self.output.text) - len(help_text))

    def actions(self):
        controls = [
            Action("Workbench", "Open action palette", self.open_palette, ("f7",)),
            Action("Workbench", "Show full help", self.show_help, ("f1",)),
            Action("Workbench", "Run input or accept selected completion", self.run_input, context="menu"),
            Action("Workbench", "Interrupt command or clear input", self.interrupt, ("c-c",)),
            Action("Workbench", "Exit Workbench", self.exit_app, context="menu"),
            Action("Completion", "Open / move forward in completion list", self.complete_input, ("tab", "c-space"), "prompt"),
            Action("Completion", "Move backward in completion list", self.previous_completion, ("s-tab",), "prompt"),
            Action("Completion", "Request AI completion", self.start_ai, ("f4",)),
            Action("Edit", "Open character map", self.open_symbols, ("f11",)),
            Action("Edit", "Open emoji table", self.open_emoji, ("c-g",)),
            Action("Workbench", "Choose color theme", lambda: self.open_palette("themes"), ("escape t",)),
            Action("Sessions", "Enter Python prompt", lambda: self.fill_input(":py"), context="menu"),
            Action("Sessions", "Enter Node.js prompt", lambda: self.fill_input(":node"), context="menu"),
            Action("Sessions", "Return to shell prompt", self.leave_interpreter, context="menu"),
            Action("Sessions", "Configure external program", lambda: self.fill_input(":session add "), context="menu"),
            Action("History", "Search history by substring", lambda: self.open_palette("history"), ("f8", "c-r")),
            Action("History", "Accept displayed history suggestion", self.accept_history_suggestion, context="menu"),
            Action("History", "Recall last command for editing", self.recall_last_command, context="menu"),
            Action("History", "Insert last argument from history", self.insert_last_argument, ("escape .",), "prompt"),
            Action("History", "Older matching command (↑ also works)", lambda: self.history_or_complete(-1), ("c-p",), "prompt"),
            Action("History", "Newer matching command (↓ also works)", lambda: self.history_or_complete(1), ("c-n",), "prompt"),
            Action("Shell", "Choose installed shell", lambda: self.open_palette("shells"), ("f9",)),
            Action("Shell", "Open native interactive shell", self.open_native_shell, ("f12",)),
            Action("Shell", "Use Emacs editing mode", lambda: self.set_editing_mode(EditingMode.EMACS), context="menu"),
            Action("Shell", "Use Vi editing mode", lambda: self.set_editing_mode(EditingMode.VI), context="menu"),
            Action("Files", "Focus file explorer", lambda: self.focus_side(self.file_control), ("f2",)),
            Action("Files", "Toggle hidden files", self.toggle_hidden, ("f5",)),
            Action("Files", "Toggle sidebar", self.toggle_sidebar, ("f6",)),
            Action("Files", "Reload current folder", self.reload_files, context="menu"),
            Action("Files", "Go to parent folder", lambda: self.change_directory(self.cwd.parent), context="menu"),
            Action("Files", "Go to home folder", lambda: self.change_directory(Path.home()), context="menu"),
            Action("Files", "Go to previous folder", lambda: self.change_directory(self.previous_cwd), context="menu"),
            Action("Files", "Type a directory to open", lambda: self.fill_input("cd "), context="menu"),
            Action("Widgets", "Focus widgets", lambda: self.focus_side(self.widget_control), ("f3",)),
            Action("Widgets", "Insert live widget template", lambda: self.widget_template(False), context="menu"),
            Action("Widgets", "Insert interval widget template", lambda: self.widget_template(True), context="menu"),
            Action("Widgets", "Select previous widget", lambda: self.move_widget(-1), context="menu"),
            Action("Widgets", "Select next widget", lambda: self.move_widget(1), context="menu"),
            Action("Widgets", "Stop and remove selected widget", self.stop_widget, context="menu"),
            Action("Output", "Clear output", self.clear_output, ("c-l",)),
            Action("Output", "Search output", self.find_output, ("f10",)),
            Action("Output", "Find previous output match", lambda: self.find_output_match(True), context="menu"),
            Action("Output", "Find next output match", lambda: self.find_output_match(False), context="menu"),
            Action("Output", "Jump to first output line", lambda: self.jump_output(False), context="menu"),
            Action("Output", "Jump to newest output", lambda: self.jump_output(True), context="menu"),
        ]
        controls.extend(
            Action("Edit", title, lambda name=name, changes=changes: self.edit_command(name, changes), keys, "prompt")
            for title, name, keys, changes in EDIT_KEYS
        )
        controls.extend([
            Action("Edit", "Select entire input", self.select_input, context="menu"),
            Action("Edit", "Delete character before the cursor", lambda: self.delete_character(True), context="menu"),
            Action("Edit", "Delete character after the cursor", lambda: self.delete_character(False), context="menu"),
            Action("Edit", "Copy highlighted text", lambda: self.clipboard_action(False), ("c-insert",)),
            Action("Edit", "Cut highlighted input", lambda: self.clipboard_action(True), ("s-delete",), "prompt"),
            Action("Edit", "Undo last input edit", self.undo_input, ("c-_",), "prompt"),
            Action("Edit", "Redo last undone input edit", self.redo_input, ("escape r",), "prompt"),
            Action("Edit", "Edit input in external editor", self.edit_externally, ("c-x c-e", "escape e"), "prompt"),
        ])
        controls.extend(
            Action("Sessions", f"{name} ({'Alt+' + config.key if config.key != '-' else 'prefix'})",
                   lambda name=name: self.fill_input(f"{name} "), context="menu")
            for name, config in sorted(self.session_configs.items())
        )
        return controls

    def reset_palette_index(self, buffer):
        self.palette_index = 0

    def open_palette(self, mode="actions"):
        self.input.buffer.cancel_completion()
        self.palette_mode = mode
        self.palette_query.buffer.reset()
        self.palette_index = 0
        self.app.vi_state.input_mode = InputMode.INSERT
        self.app.layout.focus(self.palette_control if mode == "exit" else self.palette_query)

    def close_palette(self, *, resume_exit=True):
        exiting = self.palette_mode == "exit"
        self.palette_mode = ""
        self.app.layout.focus(self.input)
        if exiting and resume_exit:
            self.resolve_exit("stay")

    def open_symbols(self):
        self.open_palette("symbols")

    def open_emoji(self):
        self.open_palette("emoji")

    def read_preference(self, name):
        try:
            return (self.preferences / name).read_bytes().decode("utf-8")
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as error:
            self.message = f"Could not read {name} preference: {clean(str(error), False)}"
            return None

    def save_preference(self, name, value):
        try:
            self.preferences.mkdir(mode=0o700, parents=True, exist_ok=True)
            write_state(self.preferences / name, value)
        except (OSError, ValueError) as error:
            self.message = f"Could not save {name} preference: {clean(str(error), False)}"
            return False
        return True

    def apply_theme(self, theme):
        selection = theme_selection(theme, self.cwd)
        name, style = load_theme(selection, self.cwd)
        if not self.save_preference("theme", selection):
            return
        self.theme_name, self.theme_style = name, style
        self.message = f"Theme: {clean(self.theme_name, False)}"
        self.app.invalidate()

    def insert_symbol(self, symbol):
        buffer = self.input.buffer
        buffer.save_to_undo_stack()
        if buffer.selection_state:
            buffer.cut_selection()
        buffer.insert_text(symbol)

    def palette_title(self):
        title = {"actions": "Actions and shortcuts", "shells": "Installed shells", "history": "Command history",
                 "symbols": "Character map · Name, symbol, or U+ code",
                 "emoji": "Emoji table · Name, category, glyph, or U+ code",
                 "themes": f"Color themes · {clean(self.theme_name, False)}"}
        if self.palette_mode == "exit":
            state = "Command running" if self.command_task is not None else "No command running"
            title["exit"] = f"Exit Workbench? {state} · {len(self.command_queue)} waiting"
        return [
            ("class:sidebar-title", f"  ⌨ {title.get(self.palette_mode, '')}  "),
            self.button("× Close", self.close_palette, "button-stop"),
        ]

    def palette_results(self):
        if self.palette_mode == "exit":
            choices = [("Keep working", "stay")]
            if self.command_queue:
                choices.append(("Wait for current command, discard queue, and exit", "current"))
            choices.append(("Finish pending work and exit", "finish"))
            choices.append(("Exit now, stop current command, and discard queue", "now"))
            return [(label, lambda action=action: self.resolve_exit(action)) for label, action in choices]
        if self.palette_mode == "emoji":
            return [
                (f"{glyph}{' ' * max(1, 10 - get_cwidth(glyph))}│ {name:<33} │ {category}",
                 lambda glyph=glyph: self.insert_symbol(glyph))
                for glyph, name, category in find_emoji(self.palette_query.text)
            ]
        if self.palette_mode == "symbols":
            return [
                (f"{'◌' if unicodedata.combining(char) else ''}{char}  U+{ord(char):04X}  {name}",
                 lambda char=char: self.insert_symbol(char))
                for char, name in find_symbols(self.palette_query.text)
            ]
        if self.palette_mode == "history":
            items = [
                (line, lambda line=line: self.replace_input(line))
                for line in dict.fromkeys(reversed(self.input.buffer.history.get_strings()))
            ]
        elif self.palette_mode == "shells":
            items = [
                (f"{shell.name}   {shell.executable}", lambda shell=shell: self.switch_shell(shell))
                for shell in available_shells()
            ]
        elif self.palette_mode == "themes":
            items = [(name, lambda name=name: self.apply_theme(name)) for name in THEME_PRESETS]
        else:
            items = [
                (f"{item.group} · {item.title}  {item.key_label}", item.callback)
                for item in self.actions() if item.callback != self.open_palette
            ]
        tokens = self.palette_query.text.casefold().split()
        return [(label, callback) for label, callback in items
                if all(token in label.casefold() for token in tokens)]

    def palette_content(self):
        results = self.palette_results()
        emoji_table = self.palette_mode == "emoji"
        fragments = [("class:sidebar-title", f" {'Emoji':<10}│ {'Name':<33} │ Category\n")] if emoji_table else []
        if not results:
            return [*fragments, ("", "  No matches")]
        count = self.palette_page()
        start = min(max(0, self.palette_index - count // 2), max(0, len(results) - count))
        for index, (label, callback) in enumerate(results[start:start + count], start):
            style = "selected" if index == self.palette_index else "palette"
            # Emoji rows come from the built-in catalog and retain their joiners.
            text = label if emoji_table else clean(label, False)
            fragments.extend((self.button(text, lambda fn=callback: self.choose_action(fn), style),
                              ("", "\n")))
        return fragments

    def palette_page(self):
        header_rows = int(self.palette_mode == "emoji")
        return max(1, self.app.output.get_size().rows - 8 - header_rows)

    def move_palette(self, delta):
        self.palette_index = max(0, min(len(self.palette_results()) - 1, self.palette_index + delta))

    def choose_action(self, callback=None):
        if callback is None:
            results = self.palette_results()
            if not results:
                return
            callback = results[min(self.palette_index, len(results) - 1)][1]
        self.close_palette(resume_exit=False)
        callback()

    def focus_side(self, control):
        self.show_sidebar = True
        self.app.layout.focus(control)

    def switch_shell(self, shell):
        if not self.save_preference("shell", str(Path(shell.executable).absolute())):
            return
        self.shell = shell
        self.suggestions.clear()
        self.message = f"Shell: {shell.executable}"
        self.app.layout.focus(self.input)

    def open_native_shell(self):
        if self.command_task is not None:
            self.message = "Stop the current command before opening a shell."
            return
        self.app.layout.focus(self.input)
        self.start_command(":tty")

    def set_editing_mode(self, mode):
        if not self.save_preference("edit-mode", mode.value.lower()):
            return
        self.app.editing_mode = mode
        self.app.vi_state.input_mode = InputMode.INSERT
        self.app.layout.focus(self.input)
        self.message = f"Editing mode: {mode.value}"

    def replace_input(self, value):
        self.app.layout.focus(self.input)
        self.input.buffer.cancel_completion()
        self.input.buffer.set_document(Document(value, len(value)))

    def edit_command(self, name, changes):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        buffer.cancel_completion()
        if changes:
            buffer.save_to_undo_stack()
        event = SimpleNamespace(current_buffer=buffer, app=self.app, arg=1, is_repeat=False)
        get_by_name(name).handler(event)

    def select_input(self):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        buffer.cursor_position = 0
        buffer.start_selection(SelectionType.CHARACTERS)
        buffer.cursor_position = len(buffer.text)

    def clipboard_action(self, cut):
        target = self.input.buffer
        if not cut and not target.selection_state and self.output.buffer.selection_state:
            target = self.output.buffer
        if not target.selection_state:
            self.message = "Select text before copying or cutting."
            return
        if cut:
            target.save_to_undo_stack()
        data = target.cut_selection() if cut else target.copy_selection()
        self.app.clipboard.set_data(data)
        self.message = "Cut to Workbench clipboard." if cut else "Copied to Workbench clipboard."

    def undo_input(self):
        self.app.layout.focus(self.input)
        self.input.buffer.undo()

    def redo_input(self):
        self.app.layout.focus(self.input)
        self.input.buffer.redo()

    def edit_externally(self):
        self.app.layout.focus(self.input)
        self.input.buffer.open_in_editor()

    def find_output(self):
        start_search(self.output.control)

    def find_output_match(self, backward):
        self.app.layout.focus(self.output)
        state = self.output.control.search_state
        if not state.text:
            self.find_output()
            return
        direction = SearchDirection.BACKWARD if backward else SearchDirection.FORWARD
        self.output.buffer.apply_search(SearchState(state.text, direction=direction, ignore_case=True),
                                        include_current_position=False)

    def jump_output(self, tail):
        self.app.layout.focus(self.output)
        self.output.buffer.cursor_position = len(self.output.text) if tail else 0

    def previous_completion(self):
        if self.input.buffer.complete_state:
            self.input.buffer.complete_previous()
        else:
            self.complete_input()

    def history_or_complete(self, direction):
        self.app.layout.focus(self.input)
        if self.input.buffer.complete_state:
            if direction < 0:
                self.input.buffer.complete_previous()
            else:
                self.input.buffer.complete_next()
        else:
            self.browse_history(direction)

    def accept_history_suggestion(self):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        suggestion = buffer.suggestion
        if suggestion and buffer.document.is_cursor_at_the_end:
            buffer.save_to_undo_stack()
            buffer.insert_text(suggestion.text)

    def recall_last_command(self):
        history = self.input.buffer.history.get_strings()
        if history:
            self.replace_input(history[-1])

    def insert_last_argument(self):
        history = self.input.buffer.history.get_strings()
        if not history:
            return
        command = history[-1]
        try:
            words = ([match[0] for match in WINDOWS_WORD.finditer(command)] if os.name == "nt"
                     else shlex.split(command, posix=False))
        except ValueError:
            self.message = "The last command has an incomplete quote."
            return
        if len(words) < 2:
            self.message = "The last command has no argument to insert."
            return
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        buffer.cancel_completion()
        before = buffer.document.text_before_cursor
        buffer.save_to_undo_stack()
        buffer.insert_text((" " if before and not before[-1].isspace() else "") + words[-1])

    def delete_character(self, backward):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        buffer.save_to_undo_stack()
        if backward:
            buffer.delete_before_cursor()
        else:
            buffer.delete()

    def fill_input(self, value):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        buffer.cancel_completion()
        if buffer.text.strip():
            self.message = "Clear or run the current input before inserting a template."
            return
        buffer.set_document(Document(value, len(value)))

    def widget_template(self, repeat):
        base = "disk" if repeat else "clock"
        name = base
        number = 2
        while name in self.widgets:
            name = f"{base}-{number}"
            number += 1
        if self.shell.powershell:
            program = "Get-PSDrive -PSProvider FileSystem" if repeat else "while ($true) { Get-Date; Start-Sleep 1 }"
        elif self.shell.name == "cmd":
            program = "dir" if repeat else "ping -t 127.0.0.1"
        elif repeat:
            program = "df -h ."
        elif self.shell.name in ("fish", "tcsh", "csh", "nu"):
            program = "ping -t 127.0.0.1" if os.name == "nt" else "ping 127.0.0.1"
        else:
            program = "while true; do date; sleep 1; done"
        schedule = "every 5" if repeat else "live"
        self.fill_input(f":widget add {schedule} {name} -- {program}")

    def run_input(self):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        if buffer.complete_state is not None:
            self.accept_completion()
        else:
            buffer.validate_and_handle()

    def complete_input(self):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        if buffer.complete_state:
            buffer.complete_next()
        else:
            buffer.start_completion(select_first=False)

    def accept_completion(self):
        buffer = self.input.buffer
        candidate = buffer.complete_state.current_completion
        buffer.cancel_completion()
        if candidate is not None:
            buffer.apply_completion(candidate)

    def browse_history(self, direction):
        self.app.layout.focus(self.input)
        buffer = self.input.buffer
        buffer.cancel_completion()
        if direction < 0:
            buffer.history_backward()
        else:
            buffer.history_forward()

    def start_ai(self):
        self.app.layout.focus(self.input)
        if self.ai_task and not self.ai_task.done():
            self.ai_task.cancel()
        self.ai_task = self.app.create_background_task(self.request_ai())

    def toggle_sidebar(self):
        visible = not self.show_sidebar
        if self.save_preference("sidebar", "true" if visible else "false"):
            self.show_sidebar = visible
            self.app.layout.focus(self.input)

    def toggle_hidden(self):
        hidden = not self.show_hidden
        if self.save_preference("show-hidden", "true" if hidden else "false"):
            self.show_hidden = hidden
            self.reload_files()

    def clear_output(self):
        self.output.buffer.set_document(Document(), bypass_readonly=True)

    def interrupt(self):
        if self.command_task is not None:
            if not self.interrupting:
                self.interrupting = self.command_task.cancel()
        else:
            self.input.buffer.reset()
            self.app.layout.focus(self.input)

    def exit_app(self):
        if self.palette_mode == "exit":
            return
        if self.command_task is not None or self.command_queue:
            self.open_palette("exit")
        else:
            self.app.create_background_task(self.shutdown())

    def resolve_exit(self, action):
        self.exit_when_idle = action != "stay"
        if action in ("now", "current"):
            self.command_queue.clear()
        result, self.paused_exit_status = self.paused_exit_status, None
        if action == "now":
            self.app.create_background_task(self.shutdown())
        elif result is not None:
            self.advance_queue(result)
        elif self.exit_when_idle and self.command_task is None:
            self.app.create_background_task(self.shutdown())
        else:
            self.message = "Workbench will exit after pending work finishes." if self.exit_when_idle else ""

    def status(self):
        status = "💬 " + self.message if self.message else (
            "⚙ Running: " + clean(self.command, False) if self.command else ""
        )
        return f"[{len(self.command_queue)} queued] {status}" if self.command_queue else status

    def append(self, text: str) -> None:
        if text:
            buffer = self.output.buffer
            combined = buffer.text + text
            updated = combined[-OUTPUT_LIMIT:]
            cursor = len(updated) if buffer.document.is_cursor_at_the_end else max(
                0, buffer.cursor_position - (len(combined) - len(updated)),
            )
            buffer.set_document(Document(updated, cursor), bypass_readonly=True)
            self.app.invalidate()

    def reload_files(self):
        try:
            self.files = entries(self.cwd, self.show_hidden)
        except OSError as error:
            self.files = []
            self.message = clean(str(error), False)
        self.file_index = 0

    def change_directory(self, target: Path) -> bool:
        try:
            target = target.resolve(strict=True)
            if not target.is_dir():
                raise NotADirectoryError(str(target))
            if not os.access(target, os.X_OK):
                raise PermissionError(f"Cannot enter {target}")
        except (OSError, RuntimeError) as error:
            self.message = clean(str(error), False)
            return False
        old = self.cwd
        self.cwd = target
        self.previous_cwd = old
        self.resource_cache = -1, []
        self.message = ""
        self.reload_files()
        return True

    def visible_file_count(self):
        info = self.file_window.render_info
        return max(1, info.window_height - 1) if info else 8

    def file_actions(self):
        return [
            ("class:sidebar-title", " 📂 Files "),
            self.button("↑ Parent", lambda: self.change_directory(self.cwd.parent)),
            self.button("🙈 Hide" if self.show_hidden else "👁 Hidden", self.toggle_hidden),
            self.button("↻", self.reload_files),
        ]

    def move_file(self, direction):
        self.app.layout.focus(self.file_control)
        self.file_index = min(max(0, len(self.files) - 1), max(0, self.file_index + direction))

    def open_entry(self, index):
        if not 0 <= index < len(self.files):
            return
        self.file_index = index
        entry = self.files[index]
        if entry.directory:
            self.app.layout.focus(self.file_control)
            self.change_directory(entry.path)
            return
        buffer = self.input.buffer
        buffer.cancel_completion()
        prefix = buffer.document.text_before_cursor
        separator = " " if prefix and not prefix[-1].isspace() else ""
        buffer.insert_text(separator + self.shell.quote(str(entry.path)))
        self.app.layout.focus(self.input)

    def file_panel(self):
        count = self.visible_file_count()
        start = max(0, self.file_index - count + 1)
        row = [("class:folder", f"  {clean(str(self.cwd), False)}\n")]
        visible = self.files[start:start + count]
        if not visible:
            row.append(("", "  📭 (empty)"))
        for index, entry in enumerate(visible, start):
            selected = index == self.file_index
            marker = "› " if selected else "  "
            label = clean(entry.path.name, False) + ("/" if entry.directory else "")
            icon = "🔗" if entry.symlink else "📁" if entry.directory else "📄"
            style = "selected" if selected else "folder" if entry.directory else "file"
            row.extend((self.button(f"{marker}{icon} {label}", lambda i=index: self.open_entry(i), style), ("", "\n")))
        return row

    def widget_actions(self):
        return [
            ("class:sidebar-title", " 📡 Widgets "),
            self.button("‹ Prev", lambda: self.move_widget(-1)),
            self.button("Next ›", lambda: self.move_widget(1)),
            self.button("× Stop", self.stop_widget, "button-stop"),
        ]

    def move_widget(self, direction):
        self.app.layout.focus(self.widget_control)
        self.widget_index = min(max(0, len(self.widgets) - 1), max(0, self.widget_index + direction))
        self.widget_scroll = 0

    def stop_widget(self):
        if self.widgets:
            name = list(self.widgets)[self.widget_index]
            self.app.create_background_task(self.remove_widget(name))

    def widget_lines(self):
        info = self.widget_window.render_info
        return max(1, info.window_height - 2) if info else 5

    def scroll_widget(self, direction):
        if self.widgets:
            self.app.layout.focus(self.widget_control)
            widget = list(self.widgets.values())[self.widget_index]
            last_offset = max(0, len(widget.text.splitlines()) - self.widget_lines())
            self.widget_scroll = min(last_offset, max(0, self.widget_scroll - 3 * direction))

    def widget_panel(self):
        widgets = list(self.widgets.values())
        if not widgets:
            return "  📭 No widgets yet\n  Choose + Live or + Repeat below"
        index = min(self.widget_index, len(widgets) - 1)
        widget = widgets[index]
        icon = "🟢" if widget.status == "running" else "⏱" if widget.interval else "📌"
        rows = [("class:selected", f"  {icon} {index + 1}/{len(widgets)}  {clean(widget.name)} · {widget.status}\n"),
                ("class:folder", f"  ❯ {clean(widget.command, False)}\n")]
        lines = widget.text.splitlines()
        count = self.widget_lines()
        end = len(lines) - min(self.widget_scroll, max(0, len(lines) - count))
        for line in lines[max(0, end - count):end]:
            rows.extend([("", "  "), *output_fragments(line), ("", "\n")])
        return rows

    def submit(self, buffer):
        command = buffer.text if self.interpreter_mode else buffer.text.lstrip()
        if not command and not self.interpreter_mode:
            return False
        parts = command.split(maxsplit=1)
        if parts and parts[0] == ":queue":
            return not self.manage_queue(parts[1].strip() if len(parts) == 2 else "")
        if not self.interpreter_mode and command.rstrip() == "exit":
            self.exit_app()
            return False
        if self.closing or self.exit_when_idle:
            self.message = "Exit is pending. Open Exit to change your choice."
            return True
        if self.command_task is not None:
            self.message = "A command is running. Use :queue always -- COMMAND to run it next."
            return True
        self.start_command(command)
        return False

    def manage_queue(self, argument: str) -> bool:
        if argument in ("", "list"):
            self.message = ""
            if not self.command_queue:
                self.append("\nNo commands waiting.\n")
            for index, entry in enumerate(self.command_queue, 1):
                alternative = f" --else {entry.alternative}" if entry.alternative else ""
                self.append(clean(f"\n{index}. [{entry.condition}] {entry.command}{alternative}\n"))
            return True
        if argument == "clear":
            self.message = f"Cleared {len(self.command_queue)} waiting command(s)."
            self.command_queue.clear()
            return True
        if self.exit_when_idle:
            self.message = "Exit is pending. Open Exit to change your choice."
            return False
        condition, separator, script = argument.partition(" -- ")
        alternative = ""
        if condition != "always":
            script, alternative_separator, alternative = script.partition(" --else ")
            if alternative_separator and not alternative.strip():
                self.message = QUEUE_USAGE
                return False
        if not separator or condition not in ("always", "success", "failure") or not script.strip():
            self.message = QUEUE_USAGE
            return False
        if self.command_task is None or self.command_task.done():
            self.message = "Start a command before adding to the queue."
            return False
        self.command_queue.append(QueuedCommand(condition, script.strip(), alternative.strip(), self.shell, self.cwd))
        self.message = "Added to the command queue."
        return True

    def start_command(self, command: str, queued: QueuedCommand | None = None):
        self.message = ""
        self.command = command
        prompt = f"{clean(str(queued.cwd if queued else self.cwd), False)} $"
        if queued is None and self.interpreter_mode:
            prompt = self.interpreter_mode
        self.append(f"\n🚀 {prompt} {clean(command, False)}\n")
        self.command_task = self.app.create_background_task(self.execute(command, queued))
        self.command_task.add_done_callback(self.command_finished)

    def command_finished(self, task: asyncio.Task[int]):
        self.command_task = None
        self.interrupting = False
        if self.closing:
            return
        if task.cancelled():
            self.command = ""
            self.append("\n🛑 Interrupted.\n")
            result = 130
        elif task.exception() is not None:
            self.command_queue.clear()
            return  # The application reports unexpected exceptions.
        else:
            result = task.result()
        if self.palette_mode == "exit":
            self.paused_exit_status = result
            self.app.invalidate()
        else:
            self.advance_queue(result)

    def advance_queue(self, result: int):
        while self.command_queue:
            entry = self.command_queue.popleft()
            command = entry.select(result)
            if command:
                self.start_command(command, entry)
                break
            self.append(f"\nSkipped ({entry.condition}, exit {result}): {clean(entry.command, False)}\n")
        if self.command_task is None and self.exit_when_idle:
            self.app.create_background_task(self.shutdown())
        self.app.invalidate()

    async def execute(self, command: str, queued: QueuedCommand | None = None) -> int:
        self.output.buffer.cursor_position = len(self.output.text)
        started = time.monotonic()
        result = 0
        try:
            if queued is not None:
                result = await stream(command, queued.cwd, self.append, queued.shell)
                return result
            trimmed = command.strip()
            parts = trimmed.split(maxsplit=1)
            verb = parts[0] if parts else ""
            argument = parts[1] if len(parts) == 2 else ""
            if trimmed == ":back":
                self.leave_interpreter()
                return result
            if trimmed in (":py", ":node") or (not self.interpreter_mode and trimmed in REPL_ALIASES):
                interpreter = REPL_ALIASES[trimmed.lstrip(":")]
                await self.send_session(interpreter, None)
                self.interpreter_mode = interpreter
                self.suggestions.clear()
                self.message = f"{interpreter} prompt · :back returns to the shell"
                return result
            if (verb in REPL_ALIASES and argument == "clear") or (trimmed == ":clear" and self.interpreter_mode):
                await self.send_session(REPL_ALIASES.get(verb, self.interpreter_mode), "clear")
                return result
            if verb == ":theme":
                if argument:
                    self.apply_theme(argument.strip("'\042"))
                else:
                    self.open_palette("themes")
                return result
            if self.interpreter_mode and verb not in {
                ":help", ":keys", ":symbols", ":emoji", ":native", ":tty", ":session", ":shell", ":widget"
            }:
                # Preserve indentation and blank lines, including a literal expression named clear.
                await self.send_session(self.interpreter_mode, command, allow_reset=False)
                return result
            if verb in REPL_ALIASES:
                raise ValueError(f"Enter {verb} by itself, then type code at its prompt.")
            raw = re.match(r"(\S+)[ \t]?(.*)", command, re.DOTALL)
            name, payload = raw.groups()
            if name in self.session_configs:
                await self.send_session(name, payload)
                return result
            command = command.strip()
            command_parts = command.split(maxsplit=1)
            verb = command_parts[0]
            argument = command_parts[1] if len(command_parts) == 2 else ""
            if verb == ":native":
                if argument:
                    result = await self.run_shell_command(argument)
                else:
                    self.append("Usage: :native COMMAND\n")
                    result = 2
                return result
            if verb == ":tty":
                result = await self.run_shell_command(argument, tty=True)
                return result
            if verb == ":session":
                await self.configure_session(argument)
                return result
            words, simple = self.command_words(command)
            if not words:
                result = await self.run_shell_command(command)
            elif words[0] == "cd" and simple:
                arguments = words[1:]
                if arguments[:1] in (["--"], ["/d"], ["/D"]):
                    arguments = arguments[1:]
                if len(arguments) > 1:
                    self.append("cd: expected one directory\n")
                    result = 2
                else:
                    target = arguments[0] if arguments else "~"
                    destination = self.previous_cwd if target == "-" else working_path(self.cwd, target)
                    result = 0 if self.change_directory(destination) else 1
                    if result:
                        self.append(f"cd: {self.message}\n")
            elif words[0] == "pwd" and len(words) == 1 and simple:
                self.append(clean(str(self.cwd)) + "\n")
            elif words[0] == "ls" and simple:
                listing = await asyncio.to_thread(enhanced_ls, self.cwd, words[1:])
                if listing is None:
                    result = await stream(command, self.cwd, self.append, self.shell)
                else:
                    text, result = listing
                    self.append(text)
            elif command in ("help", ":help"):
                self.show_help(from_start=False)
            elif command == ":keys":
                self.open_palette()
            elif command == ":symbols":
                self.open_symbols()
            elif command == ":emoji":
                self.open_emoji()
            elif verb == ":shell":
                if argument:
                    self.switch_shell(choose_shell(argument.strip("'\042")))
                else:
                    self.open_palette("shells")
            elif words[0] == ":widget":
                result = await self.manage_widget(command, words)
            else:
                result = await self.run_shell_command(command)
        except asyncio.CancelledError:
            result = 130
            self.append("\n🛑 Interrupted.\n")
        except (OSError, ValueError) as error:
            self.append(f"\n❌ {clean(str(error))}\n")
            result = 1
        finally:
            if result and result != 130:
                self.append(f"\n⚠ Command exited with status {result}.\n")
            self.last = command
            self.last_status = f"  [{result} · {time.monotonic() - started:.2f}s]"
            self.command = ""
            self.app.invalidate()
        return result

    def load_session_configs(self):
        try:
            rows = self.session_file.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return {}
        configs = {}
        for row in rows:
            fields = row.split("\t", 2)
            if len(fields) != 3:
                continue
            name, key, command = fields
            if (SESSION_NAME.fullmatch(name) and name not in BUILTINS
                    and key in "-123456789" and len(key) == 1 and command.strip()):
                configs[name] = SessionConfig(command, key)
        return configs

    def save_session_configs(self, configs):
        contents = "".join(f"{name}\t{config.key}\t{config.command}\n" for name, config in sorted(configs.items()))
        write_state(self.session_file, contents)
        self.session_configs = configs

    async def configure_session(self, argument):
        configs = self.session_configs.copy()
        if argument in ("", "list"):
            self.append("\n".join(f"{name}  {'Alt+' + config.key if config.key != '-' else 'prefix'}  {config.command}"
                                  for name, config in sorted(configs.items())) + "\n" if configs else "No external sessions configured.\n")
            return
        definition = re.fullmatch(r"(add|update)\s+([A-Za-z][A-Za-z0-9_-]*)\s+--\s+([^\r\n]+)", argument)
        words = argument.split()
        if definition:
            action, name, command = definition.groups()
            if action == "add" and (name in BUILTINS or name in configs):
                raise ValueError(f"Shortcut already in use: {name}. Use :session update NAME -- COMMAND to edit a shortcut.")
            if action == "update" and name not in configs:
                raise ValueError(f"Unknown external session: {name}")
            validate_session_command(command)
            key = configs[name].key if action == "update" else "-"
            configs[name] = SessionConfig(command, key)
        elif len(words) >= 2 and words[0] in ("bind", "unbind", "remove"):
            action, name, *params = words
            if name not in configs:
                raise ValueError(f"Unknown external session: {name}")
            config = configs[name]
            if action == "bind" and len(params) == 1 and (chord := re.fullmatch(r"alt\+([1-9])", params[0].lower())):
                key = chord[1]
                if any(other != name and entry.key == key for other, entry in configs.items()):
                    raise ValueError(f"Alt+{key} is already assigned.")
                configs[name] = SessionConfig(config.command, key)
            elif action == "unbind" and not params:
                configs[name] = SessionConfig(config.command)
            elif action == "remove" and not params:
                del configs[name]
            else:
                raise ValueError("Use :session bind NAME Alt+1, :session unbind NAME, or :session remove NAME.")
        else:
            raise ValueError("Use :session add NAME -- COMMAND, :session list, or see Help.")
        self.save_session_configs(configs)
        if words[0] in ("update", "remove"):
            await self.stop_session(name)
        self.append(f"✅ Updated session shortcut {name}.\n")

    def session_shortcut(self, key):
        for name, config in self.session_configs.items():
            if config.key == key:
                self.fill_input(f"{name} ")
                return

    async def stop_session(self, name):
        session = self.sessions.pop(name, None)
        if session is not None:
            session.process.stdin.close()
            if session.process.returncode is None:
                await terminate(session.process)
            try:
                await asyncio.wait_for(asyncio.gather(session.output_task, return_exceptions=True), timeout=1)
            except asyncio.TimeoutError:
                pass

    def leave_interpreter(self):
        self.interpreter_mode = None
        self.suggestions.clear()
        self.message = ""
        self.app.layout.focus(self.input)

    async def send_session(self, name, payload, *, allow_reset=True):
        if allow_reset and payload == "clear":
            await self.stop_session(name)
            self.append(f"✅ Cleared {name} context.\n")
            return
        session = self.sessions.get(name)
        if session is None or session.process.returncode is not None:
            await self.stop_session(name)
            if name == "py":
                spec = ["python3", "-q", "-u", "-i"]
                if os.name == "nt" and shutil.which("py"):
                    spec = ["py", "-3", "-q", "-u", "-i"]
                elif not shutil.which("python3"):
                    spec[0] = sys.executable
                process, encoding = await start_captured(self.cwd, argv=spec, stdin=asyncio.subprocess.PIPE)
            elif name == "node":
                executable = shutil.which("node") or shutil.which("nodejs")
                if executable is None:
                    raise ValueError("Node.js is not on PATH.")
                process, encoding = await start_captured(self.cwd, argv=[executable, "-i"],
                                                         stdin=asyncio.subprocess.PIPE)
            else:
                startup = self.session_configs[name].command
                try:
                    validate_session_command(startup)
                except ValueError as error:
                    raise ValueError(f"{error} Run :session update {name} -- bc -q.") from error
                process, encoding = await start_captured(self.cwd, shell=self.shell,
                                                         command=startup,
                                                         stdin=asyncio.subprocess.PIPE)
            self.append(f"📡 Started {name} session.\n")
            output_task = self.app.create_background_task(relay_output(process, encoding, self.append))
            session = self.sessions[name] = RunningSession(process, output_task, encoding)
        if payload is None:
            return
        try:
            session.process.stdin.write((payload + "\n").encode(session.encoding, errors="replace"))
            await session.process.stdin.drain()
        except (BrokenPipeError, ConnectionResetError) as error:
            await self.stop_session(name)
            raise ValueError(f"{name} exited. Enter another command to start a new session.") from error

    async def run_shell_command(self, command: str, *, tty: bool = False) -> int:
        shell, cwd = self.shell, self.cwd
        if tty or self.needs_terminal(command):
            return await run_in_terminal(lambda: shell.foreground(command, cwd), in_executor=True)
        return await stream(command, cwd, self.append, shell)

    def needs_terminal(self, command: str) -> bool:
        if self.shell.powershell and re.match(r"&\s", command):
            # PowerShell uses & to invoke a quoted executable path.
            command = command[1:].lstrip()
        words, simple = self.command_words(command)
        if not simple:
            return False
        while words and (words[0] in ("command", "exec", "env", "sudo", "doas", "--")
                         or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])):
            words = words[1:]
        if not words:
            return False
        program = ntpath.basename(words[0]).lower().removesuffix(".exe")
        flags = words[1:words.index("--", 1)] if "--" in words[1:] else words[1:]
        if set(flags).intersection(("--help", "--version", "-version", "-V", "-h")):
            return False
        if program in ("top", "atop") and set(flags).intersection(("-b", "--batch-mode")):
            return False
        if program == "top" and sys.platform == "darwin" and "-l" in flags:
            return False
        if program in ("emacs", "emacsclient") and set(flags).intersection(("--batch", "--script", "--eval")):
            return False
        return program in TERMINAL_PROGRAMS

    @staticmethod
    def command_words(command: str) -> tuple[list[str], bool]:
        if os.name == "nt" and not command.startswith(":"):
            words = [match[0].strip("'\042") for match in WINDOWS_WORD.finditer(command)]
            return words, not WINDOWS_WORD.sub("", command).strip()
        try:
            words = shlex.split(command)
            # Pipelines, redirections, and compound commands retain captured output by default.
            lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            lexer.commenters = ""
            simple = "\n" not in command and not any(
                word and all(char in "();<>|&" for char in word) for word in lexer
            )
        except ValueError:
            return [], False
        return words, simple

    async def widget_loop(self, widget: Widget):
        try:
            while True:
                widget.status = "running"
                widget.text = ""
                code = await stream(widget.command, widget.cwd, widget.append, widget.shell)
                when = datetime.now().strftime("%H:%M:%S")
                widget.status = f"exit {code} at {when}"
                self.app.invalidate()
                if widget.interval is None:
                    return
                await asyncio.sleep(widget.interval)
        except OSError as error:
            widget.status = "error"
            widget.append(clean(str(error)))
            self.app.invalidate()

    async def remove_widget(self, name: str):
        widget = self.widgets.pop(name, None)
        if widget is None:
            return False
        self.widget_index = min(self.widget_index, max(0, len(self.widgets) - 1))
        self.widget_scroll = 0
        self.app.invalidate()
        if widget.task and not widget.task.done():
            widget.task.cancel()
            await asyncio.gather(widget.task, return_exceptions=True)
        return True

    async def manage_widget(self, command: str, words: list[str]) -> int:
        try:
            if words[1:] == ["list"]:
                self.append("".join(f"{w.name}: {w.status} · {w.command}\n"
                                    for w in self.widgets.values()) or "No widgets.\n")
                return 0
            if len(words) == 3 and words[1] == "remove":
                if not await self.remove_widget(words[2]):
                    raise ValueError(f"No widget named {words[2]}")
                return 0
            parts = re.fullmatch(r":widget\s+([^\n]*?)\s+--\s+(.+)", command, re.DOTALL)
            if not parts:
                raise ValueError("Use :widget add live NAME -- COMMAND or :widget add every SECONDS NAME -- COMMAND")
            tokens = shlex.split(parts[1])
            interval = None
            if len(tokens) == 3 and tokens[:2] == ["add", "live"]:
                name = tokens[2]
            elif len(tokens) == 4 and tokens[:2] == ["add", "every"]:
                interval = float(tokens[2])
                if not 0.1 <= interval < float("inf"):
                    raise ValueError("Interval must be a finite number of at least 0.1 seconds")
                name = tokens[3]
            else:
                raise ValueError("Expected 'add live NAME' or 'add every SECONDS NAME'")
            if not name or name in self.widgets:
                raise ValueError("Widget names must be nonempty and unique")
            widget = Widget(name, parts[2], self.cwd, self.shell, interval)
            self.widgets[name] = widget
            self.widget_index = len(self.widgets) - 1
            self.widget_scroll = 0
            widget.task = self.app.create_background_task(self.widget_loop(widget))
            self.append(f"✅ Added widget {name}.\n")
            return 0
        except ValueError as error:
            self.append(f"{clean(str(error))}\n")
            return 2

    async def request_ai(self):
        if self.ai is None:
            self.message = "Configure TERMINAL_AI_URL and TERMINAL_AI_MODEL to enable AI completion."
            self.app.invalidate()
            return
        buffer = self.input.buffer
        text = buffer.text
        if buffer.cursor_position != len(text):
            self.message = "Move to the end of the command before asking AI."
            self.app.invalidate()
            return
        if not text.strip():
            self.message = "Type a partial command or describe a task, then press F4."
            self.app.invalidate()
            return
        self.message = "Requesting AI completions…"
        self.app.invalidate()
        try:
            shell = self.shell
            mode = self.interpreter_mode
            suggestions = await asyncio.to_thread(self.ai.suggestions, text, shell, mode)
            if buffer.text != text or buffer.cursor_position != len(text) or self.shell != shell or self.interpreter_mode != mode:
                self.message = "Input changed. Press F4 to request new completions."
                return
            self.suggestions = {text: suggestions}
            self.message = "AI candidates are inserted for review. Enter runs the edited command."
            if not suggestions:
                self.message = "The model returned no usable candidates."
            buffer.cancel_completion()
            buffer.start_completion(select_first=False)
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as error:
            self.message = f"AI request failed: {clean(str(error), False)}"
        finally:
            self.app.invalidate()

    async def shutdown(self):
        if self.closing:
            return
        self.closing = True
        self.command_queue.clear()
        tasks = [widget.task for widget in self.widgets.values()]
        tasks.extend((self.command_task, self.ai_task))
        pending = [task for task in tasks if task and not task.done()]
        for task in pending:
            if task is not self.command_task or not self.interrupting:
                task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        await asyncio.gather(*(self.stop_session(name) for name in tuple(self.sessions)), return_exceptions=True)
        self.app.exit()

    def bindings(self):
        keys = KeyBindings()
        in_input = Condition(lambda: self.app.layout.has_focus(self.input))
        in_files = Condition(lambda: self.app.layout.has_focus(self.file_control))
        in_widgets = Condition(lambda: self.app.layout.has_focus(self.widget_control))
        in_palette = Condition(lambda: bool(self.palette_mode))
        normal = ~in_palette
        for action in self.actions():
            active = normal & in_input if action.context == "prompt" else normal
            for chord in action.keys:
                keys.add(*chord.split(), filter=active, eager=chord == "c-c",
                         save_before=lambda event: False)(lambda event, fn=action.callback: fn())
        for digit in "123456789":
            assigned = Condition(lambda digit=digit: any(
                config.key == digit for config in self.session_configs.values()
            ))
            keys.add("escape", digit, filter=normal & assigned)(
                lambda event, digit=digit: self.session_shortcut(digit)
            )

        @keys.add("up", filter=in_palette, eager=True)
        def palette_up(event):
            self.move_palette(-1)

        @keys.add("down", filter=in_palette, eager=True)
        def palette_down(event):
            self.move_palette(1)

        @keys.add("pageup", filter=in_palette, eager=True)
        def palette_page_up(event):
            self.move_palette(-self.palette_page())

        @keys.add("pagedown", filter=in_palette, eager=True)
        def palette_page_down(event):
            self.move_palette(self.palette_page())

        @keys.add("enter", filter=in_palette, eager=True)
        def palette_enter(event):
            self.choose_action()

        @keys.add("escape", filter=in_palette, eager=True)
        @keys.add("c-c", filter=in_palette, eager=True)
        @keys.add("f7", filter=in_palette)
        def palette_close(event):
            self.close_palette()

        @keys.add("enter", filter=in_input & Condition(lambda: self.input.buffer.complete_state is not None), eager=True)
        def accept_completion(event):
            self.accept_completion()

        @keys.add("escape", filter=in_files | in_widgets | Condition(lambda: self.app.layout.has_focus(self.output)))
        @keys.add("s-tab", filter=in_files | in_widgets)
        def return_to_prompt(event):
            event.app.layout.focus(self.input)

        @keys.add("escape", filter=in_input & Condition(lambda: self.input.buffer.complete_state is not None))
        def dismiss_completion(event):
            self.input.buffer.cancel_completion()

        @keys.add("up", filter=in_files)
        def previous_file(event):
            self.move_file(-1)

        @keys.add("down", filter=in_files)
        def next_file(event):
            self.move_file(1)

        @keys.add("backspace", filter=in_files)
        def parent(event):
            self.change_directory(self.cwd.parent)

        @keys.add("enter", filter=in_files)
        def open_entry(event):
            self.open_entry(self.file_index)

        @keys.add("up", filter=in_widgets)
        def previous_widget(event):
            self.move_widget(-1)

        @keys.add("down", filter=in_widgets)
        def next_widget(event):
            self.move_widget(1)

        @keys.add("delete", filter=in_widgets)
        def delete_widget(event):
            self.stop_widget()

        @keys.add("c-d", filter=in_input & Condition(lambda: not self.input.text))
        def quit_app(event):
            if self.interpreter_mode:
                self.leave_interpreter()
            else:
                self.exit_app()

        return keys


def main():
    parser = argparse.ArgumentParser(description="Terminal dashboard for Windows and Unix-like systems",
                                     epilog="Open F1 or type :help inside the app for commands and shortcuts.")
    parser.add_argument("--shell", default=os.environ.get("TERMINAL_WORKBENCH_SHELL"),
                        help="Shell name or executable path. Uses the saved choice or $SHELL by default")
    parser.add_argument("--edit-mode", choices=("emacs", "vi"),
                        help="Initial prompt editing mode")
    parser.add_argument("--theme", help="Color preset or local VS Code theme JSON/JSONC file")
    parser.add_argument("--list-shells", action="store_true", help="List detected shells and exit")
    parser.add_argument("--ai-url", default=os.environ.get("TERMINAL_AI_URL", ""),
                        help="Base URL of an OpenAI-compatible API, including /v1")
    parser.add_argument("--ai-model", default=os.environ.get("TERMINAL_AI_MODEL", ""),
                        help="Model name on the configured server")
    parser.add_argument("--ai-timeout", type=float, default=15, help="AI HTTP timeout in seconds")
    parser.add_argument("--no-mouse", action="store_true", help="Leave mouse events with the terminal emulator")
    default_state = (Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
                     if os.name == "nt" else Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")))
    parser.add_argument("--state-dir", type=Path,
                        default=default_state / "terminal-workbench",
                        help="Directory for preferences, command history and session shortcuts")
    args = parser.parse_args()
    if args.list_shells:
        for shell in available_shells():
            print(f"{shell.name}\t{shell.executable}")
        return
    if os.name not in ("posix", "nt") or not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.exit(2, "Terminal Workbench requires an interactive Windows or Unix-like terminal.\n")
    try:
        shell = choose_shell(args.shell) if args.shell else None
    except ValueError as error:
        parser.error(str(error))
    if bool(args.ai_url) != bool(args.ai_model):
        parser.error("Provide both an AI URL and a model to enable AI completion")
    if not 0 < args.ai_timeout < float("inf"):
        parser.error("--ai-timeout must be a positive finite number")
    ai = None
    if args.ai_url:
        endpoint = urlparse(args.ai_url)
        if endpoint.scheme not in ("http", "https") or not endpoint.hostname or endpoint.query or endpoint.fragment:
            parser.error("--ai-url must be an HTTP(S) base URL without a query or fragment")
        ai = AIConfig(args.ai_url, args.ai_model, os.environ.get("TERMINAL_AI_KEY", ""), args.ai_timeout)
    try:
        app = Workbench(ai, args.state_dir, mouse=not args.no_mouse, shell=shell,
                        edit_mode=args.edit_mode, theme=args.theme)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    app.app.run()


if __name__ == "__main__":
    main()
