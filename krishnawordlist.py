#!/usr/bin/env python3
import itertools
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import time

TEN_CRORE = 100_000_000
DEFAULT_CHUNK_SIZE = 2_500_000
DEFAULT_FLUSH_SIZE = 50_000
PREVIEW_LIMIT = 10_000

COMMON_SUFFIXES = ["", "1", "123", "1234", "2024", "2025", "2026", "2027", "2028", "01", "99"]
LEET_MAP = str.maketrans({
    "a": "@",
    "e": "3",
    "i": "1",
    "o": "0",
    "s": "$",
    "t": "7",
})

USE_COLOR = sys.stdout.isatty()
RED = "\033[91m" if USE_COLOR else ""
GREEN = "\033[92m" if USE_COLOR else ""
YELLOW = "\033[93m" if USE_COLOR else ""
CYAN = "\033[96m" if USE_COLOR else ""
BOLD = "\033[1m" if USE_COLOR else ""
RESET = "\033[0m" if USE_COLOR else ""

BANNER = (
    f"\n{RED}"
    "  _  ______   __        _____  ____  ____  _     ___ ____ _____\n"
    " | |/ / ___|  \\ \\      / / _ \\|  _ \\|  _ \\| |   |_ _/ ___|_   _|\n"
    " | ' / |       \\ \\ /\\ / / | | | |_) | | | | |    | |\\___ \\ | |\n"
    f" | . \\ |___     \\ V  V /| |_| |  _ <| |_| | |___ | | ___) || |{RESET}\n"
    f"{GREEN} |_|\\_\\____|     \\_/\\_/  \\___/|_| \\_\\____/|_____|___|____/ |_|{RESET}\n\n"
    f"       {BOLD}=[ kc wordlist v1.2-kcwg ]{RESET}\n"
    f"{CYAN}+ -- --=[ engine: streaming + chunk-split + rockyou fusion ]{RESET}\n"
    f"{CYAN}+ -- --=[ min floor: 100,000,000 (10 crore) passwords/combos ]{RESET}\n"
    f"{CYAN}+ -- --=[ safe viewer: chunked files + instant preview      ]{RESET}\n"
)


def clear_terminal():
    os.system("cls" if platform.system() == "Windows" else "clear")


def parse_csv(raw, fallback):
    items = [part.strip() for part in raw.split(",") if part.strip()]
    return items if items else list(fallback)


def term_variants(term):
    base = term.strip()
    if not base:
        return []
    return list({
        base,
        base.lower(),
        base.upper(),
        base.capitalize(),
        base.lower().translate(LEET_MAP),
    })


def build_seeds(keywords, numbers, symbols):
    seen = set()
    seeds = []

    def add(val):
        if val and val not in seen and len(seen) < 250_000:
            seen.add(val)
            seeds.append(val)

    expanded = []
    for kw in keywords:
        expanded.extend(term_variants(kw))

    nums = list(dict.fromkeys(numbers + COMMON_SUFFIXES))
    syms = [""] + [s for s in symbols if s]

    for kw in expanded:
        add(kw)
        for num in nums:
            add(f"{kw}{num}")
            add(f"{num}{kw}")
            for sym in syms:
                add(f"{kw}{num}{sym}")
                add(f"{kw}{sym}{num}")
                add(f"{sym}{kw}{num}")

    for first, second in itertools.permutations(expanded[:12], 2):
        add(f"{first}{second}")
        for sym in syms[:4]:
            if sym:
                add(f"{first}{sym}{second}")
        for num in nums[:6]:
            add(f"{first}{second}{num}")

    return seeds


def iter_rockyou(path):
    with path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            word = line.rstrip("\r\n")
            if word:
                yield word


def open_safe(target):
    if not target.exists():
        print(f"{RED}[-] File not found:{RESET} {target}")
        return
    mb = target.stat().st_size / (1024 * 1024)
    if mb > 150:
        print(f"{YELLOW}[!] {target.name} is {mb:.1f} MB; preview or smaller chunks open faster.{RESET}")
    sys_name = platform.system()
    try:
        if sys_name == "Windows":
            os.startfile(str(target))
        elif sys_name == "Darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        print(f"{GREEN}[+] Opened:{RESET} {target}")
    except Exception as exc:
        print(f"{RED}[-] Open failed:{RESET} {exc}")


class KCWordlistCLI:
    def __init__(self):
        self.rockyou = Path("rockyou.txt")
        self.out_dir = Path("kc_wordlist_10cr")
        self.min_count = TEN_CRORE
        self.chunk_size = DEFAULT_CHUNK_SIZE
        self.keywords = ["admin", "user", "pass", "login"]
        self.numbers = ["2025", "2026", "123", "007"]
        self.symbols = ["!", "@", "#", "$", "_", "."]
        self.parts = []
        self.preview = None

    def wizard(self):
        print(f"\n{CYAN}[*] kc wordlist Details Wizard (Min: {TEN_CRORE:,} / 10 Crore){RESET}")
        self.keywords = parse_csv(input("Keywords / names / tags (comma-separated): "), self.keywords)
        self.numbers = parse_csv(input("Years / PINs / numbers (comma-separated): "), self.numbers)
        self.symbols = parse_csv(input("Symbols (comma-separated, e.g. !,@,#,$): "), self.symbols)
        print(f"{GREEN}[+] Saved custom details.{RESET}")

    def show_options(self):
        print("\nCurrent kc wordlist Options:")
        print(f"  rockyou    -> {self.rockyou}")
        print(f"  out_dir    -> {self.out_dir}")
        print(f"  min_count  -> {max(TEN_CRORE, self.min_count):,}")
        print(f"  chunk_size -> {self.chunk_size:,}")
        print(f"  keywords   -> {', '.join(self.keywords)}")
        print(f"  numbers    -> {', '.join(self.numbers)}")
        print(f"  symbols    -> {', '.join(self.symbols)}\n")

    def set_opt(self, key, val):
        key = key.lower()
        if key == "rockyou":
            self.rockyou = Path(val)
        elif key in ("out_dir", "output"):
            self.out_dir = Path(val)
        elif key in ("min_count", "limit"):
            self.min_count = max(TEN_CRORE, int(val))
        elif key == "chunk_size":
            self.chunk_size = max(10_000, int(val))
        elif key == "keywords":
            self.keywords = parse_csv(val, self.keywords)
        elif key == "numbers":
            self.numbers = parse_csv(val, self.numbers)
        elif key == "symbols":
            self.symbols = parse_csv(val, self.symbols)
        else:
            print(f"{RED}[-] Unknown option:{RESET} {key}")
            return
        print(f"{GREEN}[+] {key}{RESET} => {val}")

    def generate(self):
        target = max(TEN_CRORE, self.min_count)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        preview_path = self.out_dir / "preview_top_10000.txt"
        if preview_path.exists():
            preview_path.unlink()

        seeds = build_seeds(self.keywords, self.numbers, self.symbols) or ["pass", "user", "admin", "2026"]
        has_ry = self.rockyou.exists()

        written = 0
        part_no = 0
        part_lines = 0
        buf = []
        prev_buf = []
        prev_written = 0
        part_files = []
        fh = None
        t0 = time.monotonic()

        def next_part():
            nonlocal part_no, part_lines, fh
            if fh is not None:
                fh.close()
            part_no += 1
            part_lines = 0
            p = self.out_dir / f"kcwg_part_{part_no:04d}.txt"
            part_files.append(p)
            fh = p.open("w", encoding="utf-8", buffering=1024 * 1024)

        def flush():
            nonlocal buf, part_lines, prev_buf, prev_written
            if buf and fh is not None:
                fh.write("\n".join(buf) + "\n")
                part_lines += len(buf)
                buf = []
            if prev_buf and prev_written < PREVIEW_LIMIT:
                take = min(len(prev_buf), PREVIEW_LIMIT - prev_written)
                with preview_path.open("a", encoding="utf-8") as pfh:
                    pfh.write("\n".join(prev_buf[:take]) + "\n")
                prev_written += take
                prev_buf = []

        def emit(word):
            nonlocal written
            if written >= target:
                return False
            if fh is None or part_lines + len(buf) >= self.chunk_size:
                flush()
                next_part()
            buf.append(word)
            if prev_written + len(prev_buf) < PREVIEW_LIMIT:
                prev_buf.append(word)
            written += 1
            if len(buf) >= DEFAULT_FLUSH_SIZE:
                flush()
                if written % 5_000_000 == 0:
                    rate = int(written / max(time.monotonic() - t0, 0.001))
                    print(f"    [+] {written:,} / {target:,} ({rate:,} lines/sec) | Parts: {part_no}")
            return True

        print(f"\n{CYAN}[*] Generating minimum {target:,} entries into {self.out_dir}...{RESET}")
        try:
            next_part()
            for s in seeds:
                if not emit(s):
                    break
            if written < target and has_ry:
                for w in iter_rockyou(self.rockyou):
                    if not emit(w):
                        break
                    for s in seeds[:2000]:
                        if not emit(f"{w}{s}") or not emit(f"{s}{w}"):
                            break
                    if written >= target:
                        break
            pass_num = 1
            while written < target:
                if has_ry:
                    for w in iter_rockyou(self.rockyou):
                        for s in seeds[:500]:
                            if not emit(f"{w}{s}{pass_num}"):
                                break
                        if written >= target:
                            break
                else:
                    for a, b in itertools.product(seeds[:500], repeat=2):
                        if not emit(f"{a}{b}{pass_num}"):
                            break
                pass_num += 1
            flush()
        finally:
            if fh is not None:
                fh.close()

        self.parts = part_files
        self.preview = preview_path
        print(f"{GREEN}[✓] Wrote {written:,} lines across {len(part_files)} file(s).{RESET}")
        print(f"    Preview: {preview_path}")

    def handle_open(self, args):
        if not args or args[0].lower() == "preview":
            if self.preview and self.preview.exists():
                open_safe(self.preview)
            else:
                print(f"{YELLOW}[!] Run 'generate' first.{RESET}")
            return
        if args[0].lower() == "part":
            idx = int(args[1]) if len(args) > 1 else 1
            if 1 <= idx <= len(self.parts):
                open_safe(self.parts[idx - 1])
            else:
                print(f"{RED}[-] Valid parts: 1..{len(self.parts)}{RESET}")
            return
        open_safe(Path(args[0]))


def help_menu():
    print(
        "\nCommands:\n"
        "  wizard               Enter keywords, numbers, and symbols\n"
        "  options              View current settings\n"
        "  set <opt> <val>      Change rockyou, out_dir, min_count, chunk_size, keywords, numbers, symbols\n"
        "  generate / run       Generate at least 100,000,000 passwords/combos in chunks\n"
        "  open [preview|part N] Open preview_top_10000.txt or chunk N safely\n"
        "  clear / cls          Clear screen\n"
        "  help                 Show help\n"
        "  exit / quit          Exit\n"
    )


def main():
    print(BANNER)
    cli = KCWordlistCLI()
    print(f"{YELLOW}[*] Type 'wizard', 'options', or 'generate'.{RESET}\n")
    while True:
        try:
            line = input(f"{BOLD}{RED}kcwg{RESET} > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if not line:
            continue
        try:
            parts = shlex.split(line)
        except ValueError as exc:
            print(f"{RED}[-] Parse error:{RESET} {exc}")
            continue
        cmd = parts[0].lower()
        rest = parts[1:]
        if cmd in ("exit", "quit"):
            break
        if cmd in ("clear", "cls"):
            clear_terminal()
            print(BANNER)
        elif cmd == "help":
            help_menu()
        elif cmd == "wizard":
            cli.wizard()
        elif cmd == "options":
            cli.show_options()
        elif cmd == "set" and len(rest) >= 2:
            try:
                cli.set_opt(rest[0], " ".join(rest[1:]))
            except ValueError:
                print(f"{RED}[-] Invalid number value.{RESET}")
        elif cmd in ("generate", "run"):
            cli.generate()
        elif cmd == "open":
            try:
                cli.handle_open(rest)
            except ValueError:
                print(f"{RED}[-] Part number must be an integer.{RESET}")
        else:
            print(f"{RED}[-] Unknown command '{cmd}'. Type 'help'.{RESET}")


if __name__ == "__main__":
    main()
