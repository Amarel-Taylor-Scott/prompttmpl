# prompttmpl

> A tiny, dependency-free **prompt** template engine — **stdlib only, not
> Jinja.** Named placeholders with defaults, conditional sections, loops, and
> partials/includes, plus required-variable validation and a file-backed
> registry.

```python
from prompttmpl import render

render("Hi {name}, {greeting?hello}!", {"name": "Ada"})
# 'Hi Ada, hello!'

render(
    "You are a {role}.\n{?rules}Rules:\n{#rules}- {.}\n{/rules}{/rules}",
    {"role": "concise assistant", "rules": ["be terse", "cite sources"]},
)
# 'You are a concise assistant.\nRules:\n- be terse\n- cite sources\n'
```

No dependencies. No model call. Just `re` and `os` and a small render loop —
purpose-built for assembling LLM prompts, where Jinja is overkill and its `{{ }}`
fights with the braces in your examples.

## Syntax

| Tag | Meaning |
|---|---|
| `{name}` | substitute a variable |
| `{name?default}` | substitute, or `default` when the variable is missing / `None` |
| `{{` and `}}` | literal `{` and `}` |
| `{?flag}…{/flag}` | include the body only when `flag` is **truthy** |
| `{^flag}…{/flag}` | include the body only when `flag` is **falsy** |
| `{#items}…{/items}` | repeat the body once per element of the list `items` |
| `{.}` | inside a loop: the current scalar element |
| `{field}` | inside a loop: a dict element's field (falls back to outer vars) |
| `{>name}` | insert the partial `name`, rendered with the same vars |

Sections nest arbitrarily (loops in conditionals, conditionals in loops, …). An
unmatched single `{` or `}` is left as literal text, so example JSON in a prompt
mostly survives untouched — escape with `{{`/`}}` when it doesn't.

### Strict vs. lenient

```python
render("Hi {name}", {})                 # 'Hi '      — missing → empty
render("Hi {name}", {}, strict=True)    # TemplateError: missing variable: name
```

`strict=True` raises (naming the variable) for any `{name}` with no default. A
default always satisfies strict mode.

## Reusable templates & validation

```python
from prompttmpl import Template

t = Template("Subject: {subject}\n\nDear {name?customer},\n{body}")
t.variables()            # {'subject', 'name', 'body'}
t.validate({"name": "Lee"})   # ['body', 'subject']  — required & still missing
t.render({"subject": "Hi", "body": "Thanks!"})  # name defaults to 'customer'
```

`.variables()` reports referenced names (loop/section names included, loop-body
fields excluded as element-scoped). `.validate(vars)` returns the sorted
required names — `{name}` with no default — that are absent or `None`.

## Partials & the file registry

Point a `Registry` at a directory of `*.txt` / `*.md` / `*.prompt` files. Each
becomes a template keyed by its filename stem, and every template can `{>include}`
any other:

```python
from prompttmpl import Registry

reg = Registry("prompts/")          # loads welcome.txt, signature.md, …
reg.names()                          # ['signature', 'welcome', …]
reg.render("welcome", {"name": "Ada"})   # {>signature} resolves automatically
```

## CLI

```bash
prompttmpl render prompt.txt --var name=Ada --var tone=formal
prompttmpl render prompt.txt --json vars.json --strict
prompttmpl vars prompt.txt          # list the variables a template references
```

`render` writes the result to stdout with no trailing newline (the template owns
its whitespace). `--json` loads a vars file; repeated `--var K=V` override it.

## Layout

```
prompttmpl/
  render.py     tokenize → parse → render; the {…} syntax lives here
  template.py   Template: compile once, .render / .variables / .validate
  registry.py   Registry: a directory of prompt files as named templates
  cli.py        the `prompttmpl` command
```

MIT. Stdlib only — no dependencies, no network, no API keys.
