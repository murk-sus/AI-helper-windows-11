from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from rich.console import Console

    console = Console()

    def cprint(message: str) -> None:
        console.print(message)

    def cinput(prompt: str) -> str:
        return console.input(prompt)
except ImportError:

    def cprint(message: str) -> None:
        clean = re.sub(r"\[/?[a-zA-Z0-9_ ]*\]", "", message)
        print(clean)

    def cinput(prompt: str) -> str:
        clean = re.sub(r"\[/?[a-zA-Z0-9_ ]*\]", "", prompt)
        return input(clean)


I18N = {
    "ru": {
        "welcome": "Добро пожаловать в AI Helper Terminal!",
        "first_setup": "Первый запуск: давайте настроим ассистента.",
        "ask_name": "Ваше имя",
        "ask_style": "Как ассистент должен общаться? (дружелюбно/формально/коротко)",
        "ask_tasks": "Какие задачи приоритетны? (через запятую)",
        "ask_auto_safe": "Авто-разрешать безопасные действия (открытие файлов/папок)? [y/N]",
        "saved": "Настройки сохранены.",
        "prompt": "Введите команду (или 'help', 'exit')",
        "unknown": "Не понял команду. Попробуйте 'help'.",
        "confirm": "Подтвердить действие: {action}? [y/N]",
        "denied": "Операция отменена пользователем.",
        "done": "Готово.",
        "help": (
            "Команды:\n"
            "  открой папку <path>\n"
            "  открой файл <path>\n"
            "  запусти программу <path|exe>\n"
            "  запиши в файл <path> :: <text>\n"
            "  выполни команду <shell_cmd>\n"
            "  setup (перенастройка)"
        ),
        "lang_choice": "Выберите язык / Choose language (ru/en)",
        "log_error": "Ошибка",
    },
    "en": {
        "welcome": "Welcome to AI Helper Terminal!",
        "first_setup": "First launch: let's configure your assistant.",
        "ask_name": "Your name",
        "ask_style": "How should the assistant communicate? (friendly/formal/short)",
        "ask_tasks": "Priority tasks? (comma-separated)",
        "ask_auto_safe": "Auto-allow safe actions (open files/folders)? [y/N]",
        "saved": "Settings saved.",
        "prompt": "Enter command (or 'help', 'exit')",
        "unknown": "I didn't understand. Try 'help'.",
        "confirm": "Confirm action: {action}? [y/N]",
        "denied": "Operation cancelled by user.",
        "done": "Done.",
        "help": (
            "Commands:\n"
            "  open folder <path>\n"
            "  open file <path>\n"
            "  run program <path|exe>\n"
            "  write file <path> :: <text>\n"
            "  run command <shell_cmd>\n"
            "  setup (reconfigure)"
        ),
        "lang_choice": "Choose language / Выберите язык (en/ru)",
        "log_error": "Error",
    },
}


@dataclass
class Config:
    language: str
    user_name: str
    communication_style: str
    priority_tasks: list[str]
    auto_allow_safe_actions: bool


def config_dir() -> Path:
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "AIHelperTerminal"
    return Path.home() / ".ai_helper_terminal"


def config_path() -> Path:
    return config_dir() / "config.json"


def log_path() -> Path:
    return config_dir() / "assistant.log"


def ensure_dirs() -> None:
    config_dir().mkdir(parents=True, exist_ok=True)


def t(cfg: Config, key: str) -> str:
    return I18N.get(cfg.language, I18N["en"]).get(key, key)


def ask(text: str) -> str:
    return cinput(f"[bold cyan]{text}[/] > " ).strip()


def yes_no(text: str) -> bool:
    ans = ask(text).lower()
    return ans in {"y", "yes", "д", "да"}


def write_log(cfg: Config, message: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_path().open("a", encoding="utf-8") as f:
        f.write(f"[{stamp}] {message}\n")


def setup_wizard() -> Config:
    lang = ask(I18N["en"]["lang_choice"]).lower()
    if lang not in {"ru", "en"}:
        lang = "ru"

    d = I18N[lang]
    cprint(f"[green]{d['first_setup']}[/green]")

    user_name = ask(d["ask_name"]) or "User"
    communication_style = ask(d["ask_style"]) or ("friendly" if lang == "en" else "дружелюбно")
    tasks = ask(d["ask_tasks"])
    priority_tasks = [x.strip() for x in tasks.split(",") if x.strip()]
    auto_safe = yes_no(d["ask_auto_safe"])

    cfg = Config(
        language=lang,
        user_name=user_name,
        communication_style=communication_style,
        priority_tasks=priority_tasks,
        auto_allow_safe_actions=auto_safe,
    )
    save_config(cfg)
    cprint(f"[green]{d['saved']}[/green]")
    return cfg


def save_config(cfg: Config) -> None:
    ensure_dirs()
    config_path().write_text(
        json.dumps(cfg.__dict__, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_config() -> Optional[Config]:
    p = config_path()
    if not p.exists():
        return None
    raw = json.loads(p.read_text(encoding="utf-8"))
    return Config(**raw)


def should_confirm(cfg: Config, action_type: str, action_desc: str) -> bool:
    safe_actions = {"open_folder", "open_file"}
    if action_type in safe_actions and cfg.auto_allow_safe_actions:
        return True
    return yes_no(t(cfg, "confirm").format(action=action_desc))


def open_folder(path: str) -> None:
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", path], check=False)
    else:
        subprocess.run(["xdg-open", path], check=False)


def open_file(path: str) -> None:
    open_folder(path)


def run_program(target: str) -> None:
    if os.name == "nt":
        os.startfile(target)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(shlex.split(target))


def write_file(path: str, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(text + "\n")


def run_shell(command: str) -> None:
    subprocess.run(command, shell=True, check=False)


def parse_command(cmd: str) -> tuple[str, tuple[str, ...]]:
    cmd = cmd.strip()

    patterns = [
        (r"^(?:open folder|открой папку)\s+(.+)$", "open_folder"),
        (r"^(?:open file|открой файл)\s+(.+)$", "open_file"),
        (r"^(?:run program|запусти программу|включи программу)\s+(.+)$", "run_program"),
        (r"^(?:write file|запиши в файл)\s+(.+?)\s*::\s*(.+)$", "write_file"),
        (r"^(?:run command|выполни команду)\s+(.+)$", "run_shell"),
    ]

    for pattern, action in patterns:
        match = re.match(pattern, cmd, flags=re.IGNORECASE)
        if match:
            return action, tuple(g.strip() for g in match.groups())

    return "unknown", ()


def handle_command(cfg: Config, cmd: str) -> bool:
    low = cmd.lower().strip()
    if low in {"exit", "quit", "выход"}:
        return False
    if low == "help":
        cprint(t(cfg, "help"))
        return True
    if low == "setup":
        new_cfg = setup_wizard()
        cfg.language = new_cfg.language
        cfg.user_name = new_cfg.user_name
        cfg.communication_style = new_cfg.communication_style
        cfg.priority_tasks = new_cfg.priority_tasks
        cfg.auto_allow_safe_actions = new_cfg.auto_allow_safe_actions
        return True

    action, args = parse_command(cmd)

    try:
        if action == "open_folder":
            desc = f"open folder {args[0]}"
            if should_confirm(cfg, action, desc):
                open_folder(args[0])
                cprint(f"[green]{t(cfg, 'done')}[/green]")
                write_log(cfg, desc)
            else:
                cprint(f"[yellow]{t(cfg, 'denied')}[/yellow]")

        elif action == "open_file":
            desc = f"open file {args[0]}"
            if should_confirm(cfg, action, desc):
                open_file(args[0])
                cprint(f"[green]{t(cfg, 'done')}[/green]")
                write_log(cfg, desc)
            else:
                cprint(f"[yellow]{t(cfg, 'denied')}[/yellow]")

        elif action == "run_program":
            desc = f"run program {args[0]}"
            if should_confirm(cfg, action, desc):
                run_program(args[0])
                cprint(f"[green]{t(cfg, 'done')}[/green]")
                write_log(cfg, desc)
            else:
                cprint(f"[yellow]{t(cfg, 'denied')}[/yellow]")

        elif action == "write_file":
            desc = f"write to file {args[0]}"
            if should_confirm(cfg, action, desc):
                write_file(args[0], args[1])
                cprint(f"[green]{t(cfg, 'done')}[/green]")
                write_log(cfg, desc)
            else:
                cprint(f"[yellow]{t(cfg, 'denied')}[/yellow]")

        elif action == "run_shell":
            desc = f"run command {args[0]}"
            if should_confirm(cfg, action, desc):
                run_shell(args[0])
                cprint(f"[green]{t(cfg, 'done')}[/green]")
                write_log(cfg, desc)
            else:
                cprint(f"[yellow]{t(cfg, 'denied')}[/yellow]")
        else:
            cprint(f"[yellow]{t(cfg, 'unknown')}[/yellow]")
    except Exception as exc:
        error_msg = f"{t(cfg, 'log_error')}: {exc}"
        cprint(f"[red]{error_msg}[/red]")
        write_log(cfg, error_msg)

    return True


def main() -> None:
    ensure_dirs()
    cfg = load_config()
    if cfg is None:
        cfg = setup_wizard()

    cprint(f"[bold green]{t(cfg, 'welcome')}[/bold green]")

    while True:
        cmd = ask(t(cfg, "prompt"))
        if not cmd:
            continue
        if not handle_command(cfg, cmd):
            break


if __name__ == "__main__":
    main()
