# kc wordlist (`krishnawordlist.py`)

An interactive Metasploit-style CLI (`kcwg >`) in Python that enforces a **minimum of 10 crore (`100,000,000`)** generated passwords and combinations by default (`TEN_CRORE = 100_000_000`), combining interactive user details with a base wordlist such as `rockyou.txt` and writing output into easily openable chunk files.

## Disclaimer

Use this code strictly on systems, lab environments, or accounts where you have explicit written authorization to test password strength or perform authorized security testing. Unauthorized access or testing is illegal and unethical.

## Features

* **Locked 10-Crore Minimum (`100,000,000`):** Defaults `min_count` to `100,000,000` (10 crore) and floors lower `min_count` / `limit` values at `100,000,000` (`max(TEN_CRORE, self.min_count)`).
* **Interactive `wizard` & `set` Commands:** Prompts for comma-separated keywords/names/tags, years/PINs/numbers, and symbols, expanding keywords across original casing, lowercase, uppercase, capitalized, and common leetspeak (`@`, `3`, `1`, `0`, `$`, `7`).
* **`rockyou.txt` Streaming + Multi-Pass Loop:** Streams `rockyou.txt` line-by-line (ignoring encoding errors), pairs entries with generated seeds, and runs numbered passes (`pass_num`) when needed so the `100,000,000` minimum is always met.
* **Chunked Files + Instant Preview + Safe `open`:** Writes output into numbered chunk files (`kcwg_part_0001.txt`, `kcwg_part_0002.txt`, …) of `DEFAULT_CHUNK_SIZE = 2_500_000` lines inside `kc_wordlist_10cr`, saves a `10,000`-line `preview_top_10000.txt` file (`PREVIEW_LIMIT = 10_000`), and provides `open preview` / `open part N` so huge wordlists do not freeze standard editors.
* **Screen Control:** Supports `clear` and `cls` directly inside the `kcwg >` prompt.

## Requirements

* **Python:** Python 3.8+ (uses standard library modules only: `itertools`, `os`, `pathlib`, `platform`, `shlex`, `subprocess`, `sys`, `time`).
* **Base Wordlist:** Optional `rockyou.txt` (if absent, generation still proceeds using context seeds and combination passes up to `100,000,000`).
* **Disk Space:** Budget roughly **0.9 GB to 1.4+ GB** across chunk files for `100,000,000` lines depending on average password length and line endings, plus extra free space on the target drive.

## Usage

### Start the CLI

```bash
python3 krishnawordlist.py
