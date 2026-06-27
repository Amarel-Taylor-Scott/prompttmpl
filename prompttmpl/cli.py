"""``prompttmpl`` CLI — render prompt templates from the shell.

    prompttmpl render prompt.txt --var name=Ada --var tone=formal
    prompttmpl render prompt.txt --json vars.json --strict
    prompttmpl vars prompt.txt          # list the variables a template references
"""

from __future__ import annotations

import argparse
import json
import sys

from .render import TemplateError, render
from .template import Template


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _parse_vars(pairs):
    out = {}
    for p in pairs:
        if "=" not in p:
            raise ValueError("bad --var %r (expected K=V)" % p)
        k, v = p.split("=", 1)
        out[k.strip()] = v
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="prompttmpl",
        description="Render prompt templates (stdlib only).",
    )
    sub = p.add_subparsers(dest="cmd")

    pr = sub.add_parser("render", help="render a template file")
    pr.add_argument("file")
    pr.add_argument("--var", action="append", default=[], metavar="K=V",
                    help="set a variable (repeatable)")
    pr.add_argument("--json", dest="json_file", metavar="FILE",
                    help="load variables from a JSON file")
    pr.add_argument("--strict", action="store_true",
                    help="raise on any missing variable")

    pv = sub.add_parser("vars", help="list the variables a template references")
    pv.add_argument("file")

    a = p.parse_args(argv)
    if not a.cmd:
        p.print_help()
        return 1

    try:
        if a.cmd == "render":
            variables = {}
            if a.json_file:
                variables.update(json.loads(_read(a.json_file)))
            variables.update(_parse_vars(a.var))
            sys.stdout.write(render(_read(a.file), variables, strict=a.strict))
        else:  # vars
            for name in sorted(Template(_read(a.file)).variables()):
                print(name)
    except (TemplateError, ValueError, OSError) as e:  # CLI boundary
        sys.stderr.write("prompttmpl: %s\n" % e)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
