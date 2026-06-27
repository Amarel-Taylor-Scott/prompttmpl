"""prompttmpl — a tiny, dependency-free prompt template engine.

Named placeholders with defaults, conditional sections, loops, and
partials/includes, plus required-variable validation and a file-backed
registry. Stdlib only — not Jinja, no dependencies.

    from prompttmpl import render, Template, Registry

    render("Hi {name}, {greeting?hello}!", {"name": "Ada"})
    # 'Hi Ada, hello!'
"""

from __future__ import annotations

from .registry import Registry
from .render import TemplateError, render
from .template import Template

__all__ = ["render", "Template", "Registry", "TemplateError"]
__version__ = "0.1.0"
