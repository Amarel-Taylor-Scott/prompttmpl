"""``Registry`` — load a directory of prompt files as named templates.

Every ``*.txt`` / ``*.md`` / ``*.prompt`` file becomes a template keyed by its
filename stem, and the whole set is wired up as partials so any template can
``{>include}`` any other::

    reg = Registry("prompts/")
    reg.render("welcome", {"name": "Ada"})
"""

from __future__ import annotations

import os

from .template import Template

__all__ = ["Registry"]

_EXTS = (".txt", ".md", ".prompt")


class Registry:
    """A file-backed collection of prompt templates."""

    def __init__(self, dirpath):
        self.dirpath = dirpath
        self._texts: dict[str, str] = {}
        self._load()

    def _load(self):
        for fn in sorted(os.listdir(self.dirpath)):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in _EXTS:
                with open(os.path.join(self.dirpath, fn), encoding="utf-8") as f:
                    self._texts[stem] = f.read()

    def names(self) -> list[str]:
        """Sorted names of the loaded templates."""
        return sorted(self._texts)

    def __contains__(self, name):
        return name in self._texts

    def get(self, name) -> Template:
        """Return the named template, with the whole registry available as partials."""
        if name not in self._texts:
            raise KeyError(name)
        return Template(self._texts[name], partials=self._texts)

    def render(self, name, vars=None, **kw) -> str:
        """Render the named template against ``vars`` (and any keyword args)."""
        return self.get(name).render(vars, **kw)
