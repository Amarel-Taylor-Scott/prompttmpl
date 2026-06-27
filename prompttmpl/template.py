"""``Template`` — a compiled, reusable prompt template.

Compile once, render many times, and introspect which variables a template
needs::

    t = Template("Hi {name}, {greeting?hello}!")
    t.render({"name": "Ada"})       # 'Hi Ada, hello!'
    t.variables()                   # {'name', 'greeting'}
    t.validate({})                  # ['name']  (required, not provided)
"""

from __future__ import annotations

from .render import TemplateError, _compile, _render

__all__ = ["Template", "TemplateError"]


class Template:
    """A parsed prompt template. Construction validates the syntax eagerly."""

    def __init__(self, text, *, partials=None):
        self.text = text
        self.partials = dict(partials) if partials else {}
        self.ast = _compile(text)          # eager parse → syntax errors surface now

    def render(self, vars=None, *, strict=False, **kw):
        """Render against ``vars`` merged with keyword args. See ``prompttmpl.render``."""
        ctx = dict(vars) if vars else {}
        ctx.update(kw)
        return _render(self.ast, ctx, strict, self.partials, 0)

    def variables(self) -> set[str]:
        """The set of variable names this template references (excluding ``.``).

        Descends into conditionals (same scope) and includes section/loop names;
        it does not descend into loop bodies, whose fields are element-scoped.
        """
        found: set[str] = set()

        def walk(nodes):
            for nd in nodes:
                kind = nd[0]
                if kind == "var":
                    if nd[1] != ".":
                        found.add(nd[1])
                elif kind == "cond":
                    found.add(nd[2])
                    walk(nd[3])
                elif kind == "loop":
                    found.add(nd[1])

        walk(self.ast)
        return found

    def validate(self, vars) -> list[str]:
        """Return the sorted names of *required* variables missing from ``vars``.

        A variable is required if referenced as ``{name}`` with no default;
        defaults, conditionals, loops and ``.`` are never required.
        """
        provided = vars or {}
        return [n for n in sorted(self._required())
                if n not in provided or provided.get(n) is None]

    def _required(self) -> set[str]:
        found: set[str] = set()

        def walk(nodes):
            for nd in nodes:
                kind = nd[0]
                if kind == "var" and nd[1] != "." and nd[2] is None:
                    found.add(nd[1])
                elif kind == "cond":
                    walk(nd[3])

        walk(self.ast)
        return found
