"""The prompt template renderer — a tiny, string-aware substitution engine.

Stdlib only (``re``). The syntax is deliberately small and prompt-friendly::

    {name}              substitute a variable
    {name?default}      substitute, or ``default`` when missing / None
    {{ and }}           literal ``{`` and ``}``
    {?flag}...{/flag}   include the body only when ``flag`` is truthy
    {^flag}...{/flag}   include the body only when ``flag`` is falsy
    {#items}...{/items} repeat the body once per element of the list ``items``;
                        inside, ``{.}`` is a scalar element and ``{field}`` reads
                        a dict element's field (falling back to the outer vars)
    {>name}             insert the partial ``name``, rendered with the same vars

In non-strict mode a missing ``{name}`` renders as empty; ``strict=True`` raises
``TemplateError`` naming the variable. Sections nest arbitrarily.
"""

from __future__ import annotations

import re

__all__ = ["render", "TemplateError"]

# Matches an escaped ``{{`` / ``}}`` or a single ``{...}`` tag (no nested braces).
_TAG = re.compile(r"\{\{|\}\}|\{([^{}]*)\}")
_MISSING = object()
_MAX_DEPTH = 50


class TemplateError(Exception):
    """Malformed template syntax, or (in strict mode) a missing variable/partial."""


# --- tokenize ----------------------------------------------------------------

def _tokenize(text):
    """Split ``text`` into a flat list of literal and tag tokens."""
    toks = []
    pos = 0
    for m in _TAG.finditer(text):
        if m.start() > pos:
            toks.append(("text", text[pos:m.start()]))
        whole = m.group(0)
        if whole == "{{":
            toks.append(("text", "{"))
        elif whole == "}}":
            toks.append(("text", "}"))
        else:
            body = m.group(1)
            toks.append(_classify(body) if body else ("text", "{}"))
        pos = m.end()
    if pos < len(text):
        toks.append(("text", text[pos:]))
    return toks


def _classify(body):
    """Turn a tag body (the text between ``{`` and ``}``) into a token."""
    head = body[0]
    if head == "?":
        return ("section", "?", body[1:].strip())
    if head == "^":
        return ("section", "^", body[1:].strip())
    if head == "#":
        return ("section", "#", body[1:].strip())
    if head == "/":
        return ("close", body[1:].strip())
    if head == ">":
        return ("partial", body[1:].strip())
    if "?" in body:                       # {name?default}
        name, default = body.split("?", 1)
        return ("var", name.strip(), default)
    return ("var", body.strip(), None)


# --- parse into a nested tree ------------------------------------------------

def _parse(tokens, i=0, close=None):
    """Build a node tree from ``tokens``; raises on unbalanced sections."""
    nodes = []
    n = len(tokens)
    while i < n:
        tok = tokens[i]
        kind = tok[0]
        if kind == "close":
            if close is None:
                raise TemplateError("unexpected {/%s}" % tok[1])
            if tok[1] != close:
                raise TemplateError(
                    "mismatched section: expected {/%s}, found {/%s}" % (close, tok[1]))
            return nodes, i + 1
        if kind == "section":
            sigil, name = tok[1], tok[2]
            body, i = _parse(tokens, i + 1, name)
            if sigil == "#":
                nodes.append(("loop", name, body))
            else:
                nodes.append(("cond", sigil == "?", name, body))
            continue
        nodes.append(tok)
        i += 1
    if close is not None:
        raise TemplateError("unclosed section {%s}" % close)
    return nodes, i


def _compile(text):
    """Tokenize and parse ``text`` into a render-ready node tree."""
    return _parse(_tokenize(text), 0, None)[0]


# --- render ------------------------------------------------------------------

def render(template, vars=None, *, strict=False, partials=None, **kw):
    """Render ``template`` against ``vars`` (a dict) merged with keyword args.

    See the module docstring for the syntax. ``partials`` is a mapping of
    name -> template text used to resolve ``{>name}`` includes. With
    ``strict=True`` a missing variable raises ``TemplateError``; otherwise it
    renders as the empty string.
    """
    ctx = dict(vars) if vars else {}
    ctx.update(kw)
    return _render(_compile(template), ctx, strict, partials or {}, 0)


def _render(nodes, ctx, strict, partials, depth):
    out = []
    for nd in nodes:
        kind = nd[0]
        if kind == "text":
            out.append(nd[1])
        elif kind == "var":
            out.append(_sub(nd[1], nd[2], ctx, strict))
        elif kind == "cond":
            if bool(ctx.get(nd[2])) == nd[1]:
                out.append(_render(nd[3], ctx, strict, partials, depth))
        elif kind == "loop":
            seq = ctx.get(nd[1])
            if isinstance(seq, (list, tuple)):
                for item in seq:
                    out.append(_render(nd[2], _child(ctx, item), strict, partials, depth))
        elif kind == "partial":
            out.append(_partial(nd[1], ctx, strict, partials, depth))
    return "".join(out)


def _sub(name, default, ctx, strict):
    """Resolve a single ``{name}`` / ``{name?default}`` substitution."""
    val = ctx.get(name, _MISSING)
    if val is _MISSING or val is None:
        if default is not None:
            return default
        if strict:
            raise TemplateError("missing variable: %s" % name)
        return ""
    return val if isinstance(val, str) else str(val)


def _child(ctx, item):
    """Build the per-element context for a loop body.

    Dict elements overlay the outer vars (so missing fields fall back); ``.``
    always refers to the current element.
    """
    child = dict(ctx)
    if isinstance(item, dict):
        child.update(item)
    child["."] = item
    return child


def _partial(name, ctx, strict, partials, depth):
    text = partials.get(name)
    if text is None:
        if strict:
            raise TemplateError("missing partial: %s" % name)
        return ""
    if depth >= _MAX_DEPTH:
        raise TemplateError("partial recursion too deep at %s" % name)
    return _render(_compile(text), ctx, strict, partials, depth + 1)
