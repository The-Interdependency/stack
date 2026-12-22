"""Run the frozen qualification, or check a Python program against separate source examples."""

import argparse
import json
from pathlib import Path
import sys
import tempfile

from .runner import check_sources, qualify
from .program_runner import check_program_sources, qualify_programs
from .substrate import Substrate


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("qualify", "check", "qualify-program", "check-program"):
        command = commands.add_parser(name)
        for dep in ("uchc", "ucns", "edcm"):
            command.add_argument("--" + dep, type=Path, required=True)
        command.add_argument("--output", type=Path, help="create a new JSON file; default: stdout")
        if name == "qualify":
            command.add_argument("--skill-lib", type=Path, required=True)
            command.add_argument("--rule-scorer", type=Path, help="also qualify the exact skill-lib #160 checkout")
        elif name == "qualify-program":
            command.add_argument("--rule-scorer", type=Path, required=True)
        else:
            command.add_argument("--contract", type=Path, required=True)
            command.add_argument("--program", type=Path, required=True)
            if name == "check-program":
                command.add_argument("--execution", choices=("interpreted", "native-geometry"),
                                     default="interpreted", help="explicit execution construction; no fallback")
    args = parser.parse_args(argv)
    if args.output is not None and args.output.exists():
        parser.error("output already exists")
    try:
        if getattr(args, "execution", "interpreted") == "native-geometry":
            from .native_geometry.substrate import NativeSubstrate
            engine = NativeSubstrate(args.uchc, args.ucns, args.edcm)
        else:
            engine = Substrate(args.uchc, args.ucns, args.edcm)
        if args.action == "qualify":
            report = qualify(engine, args.skill_lib, args.rule_scorer)
            code = 0
        elif args.action == "qualify-program":
            with tempfile.TemporaryDirectory() as work:
                report = qualify_programs(engine, args.rule_scorer, Path(work))
            code = 0
        else:
            with tempfile.TemporaryDirectory() as work:
                check = check_program_sources if args.action == "check-program" else check_sources
                report = check(engine, args.contract, args.program, Path(work))
            code = {"PASS": 0, "FAIL": 1}.get(report["standing"], 2)
    except Exception as error:
        report = {"standing": "ERROR", "exception": type(error).__name__, "reason": str(error)}
        code = 2
    payload = json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False) + "\n"
    if args.output is not None:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
        print(report["standing"], file=sys.stderr)
    else:
        sys.stdout.write(payload)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
