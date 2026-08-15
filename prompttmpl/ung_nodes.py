"""UNG node adapters for prompttmpl: pure, JSON-port wrappers over the public API."""

from __future__ import annotations

from typing import Any, Dict, Optional

from .render import render
from .template import Template

_TAGS = ["license.mit", "runtime.python", "dependency-free"]


def ung_render(
    template: str,
    variables: Optional[Dict[str, Any]] = None,
    partials: Optional[Dict[str, str]] = None,
    strict: bool = False,
) -> Dict[str, str]:
    """Render a prompt template ({name}, defaults, sections, loops, partials) with variables."""
    return {
        "text": render(template, variables or {}, strict=strict, partials=partials or {})
    }


def ung_variables(template: str) -> Dict[str, Any]:
    """List the variable names a prompt template references."""
    return {"variables": sorted(Template(template).variables())}


def ung_validate(
    template: str, variables: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Report required template variables that are missing or None from the given vars."""
    missing = Template(template).validate(variables or {})
    return {"missing": list(missing), "valid": not missing}


def _port(name: str, type_id: str, description: str) -> Dict[str, str]:
    return {"name": name, "type_id": type_id, "description": description}


def _param(name, value_type, default, required=False, choices=None):
    spec = {"name": name, "value_type": value_type, "default": default, "required": required}
    if choices is not None:
        spec["choices"] = choices
    return spec


def _node(fn, action, capability, summary, inputs, outputs, parameters=()):
    return {
        "fn": fn,
        "id": "amarel.prompttmpl." + action,
        "capabilities": [capability],
        "summary": summary,
        "inputs": list(inputs),
        "outputs": list(outputs),
        "parameters": list(parameters),
        "effects": [],
        "determinism": "deterministic",
        "idempotency": "idempotent",
        "tags": list(_TAGS),
    }


_TEXT = "amarel.types.text"
_JSON = "amarel.types.json-value"

NODES = [
    _node(
        ung_render,
        "render-template",
        "prompt.render-template",
        "Render a prompt template (placeholders, defaults, conditionals, loops, partials).",
        [_port("template", _TEXT, "Template text using {name} syntax."),
         _port("variables", _JSON, "Mapping of variable name to value."),
         _port("partials", _JSON, "Mapping of partial name to template text for {>name}.")],
        [_port("text", _TEXT, "The rendered prompt.")],
        [_param("strict", "boolean", False, choices=[True, False])],
    ),
    _node(
        ung_variables,
        "list-variables",
        "prompt.list-variables",
        "List the variable names referenced by a prompt template.",
        [_port("template", _TEXT, "Template text using {name} syntax.")],
        [_port("variables", _JSON, "Sorted list of referenced variable names.")],
    ),
    _node(
        ung_validate,
        "validate-variables",
        "prompt.validate-variables",
        "Report required template variables that are absent or None in the given mapping.",
        [_port("template", _TEXT, "Template text using {name} syntax."),
         _port("variables", _JSON, "Mapping of variable name to value.")],
        [_port("missing", _JSON, "Sorted names of required variables still missing."),
         _port("valid", _JSON, "True when nothing required is missing.")],
    ),
]
