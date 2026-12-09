"""Audit full prompt lengths with a selected model's local tokenizer."""

import argparse
from pathlib import Path
import subprocess

from .runner.runner import file_sha256, load_json, render_prompt, sha256_text, write_json_once


def audit(tasks, config, count_tokens, tolerance):
    rows = []
    matched = True
    for task in tasks:
        arms = {}
        for condition in ("O", "R", "H", "V", "B"):
            prompt = render_prompt(task, config, condition)
            count = count_tokens(prompt)
            if type(count) is not int or count < 1:
                raise ValueError("the counter must return one positive integer")
            arms[condition] = {"tokens": count, "prompt_sha256": sha256_text(prompt)}
        differences = {condition: arms[condition]["tokens"] - arms["R"]["tokens"] for condition in ("B", "H", "V")}
        row_matched = all(abs(gap) <= tolerance for gap in differences.values())
        matched = matched and row_matched
        rows.append({"task_id": task["id"], "arms": arms, "differences": differences, "matched": row_matched})
    if not rows:
        raise ValueError("audit needs at least one task")
    return {"tolerance_tokens": tolerance, "matched": matched, "tasks": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--tokenizer-id", required=True,
                        help="identify the exact tokenizer, chat template and fixed wrapper")
    parser.add_argument("--tolerance", type=int, default=8)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER,
                        help="after --, local executable and args; reads prompt on stdin, prints count")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command or args.tolerance < 0:
        parser.error("provide a local tokenizer command and a non-negative tolerance")

    def count(prompt):
        result = subprocess.run(command, input=prompt.encode("utf-8"), capture_output=True, timeout=30, check=True)
        return int(result.stdout.strip())

    try:
        config = load_json(args.config)
        report = audit(load_json(args.tasks)["tasks"], config, count, args.tolerance)
        report.update(config_sha256=file_sha256(args.config), tasks_sha256=file_sha256(args.tasks),
                      tokenizer_id=args.tokenizer_id)
        write_json_once(args.output, report)
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        # A tokenizer could echo confidential prompt contents. Keep its output out of errors.
        parser.exit(2, f"token audit failed ({type(error).__name__})\n")
    return 0 if report["matched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
