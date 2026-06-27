"""Offline tests for prompttmpl — pure stdlib, no network."""

import io
import os
import sys
import tempfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prompttmpl import Registry, Template, TemplateError, render  # noqa: E402
from prompttmpl import cli  # noqa: E402


def test_substitute_and_default():
    assert render("Hello {name}!", {"name": "Ada"}) == "Hello Ada!"
    assert render("Hi {name?there}!", {}) == "Hi there!"
    assert render("Hi {name?there}!", {"name": "Bo"}) == "Hi Bo!"
    assert render("v={x?0}", {"x": None}) == "v=0"          # None falls to default
    assert render("n={n}", {"n": 3}) == "n=3"               # non-str stringified


def test_kwargs_merge():
    assert render("{a}-{b}", {"a": "1"}, b="2") == "1-2"
    assert render("{a}", {"a": "x"}, a="override") == "override"


def test_literal_braces():
    assert render("{{literal}} {x}", {"x": "v"}) == "{literal} v"
    assert render("a {{ b }} c", {}) == "a { b } c"
    assert render("a { b {x}", {"x": "v"}) == "a { b v"     # unmatched { stays literal
    assert render("json {{\"k\": {v}}}", {"v": "1"}) == 'json {"k": 1}'


def test_strict_vs_nonstrict():
    assert render("Hi {name}", {}) == "Hi "                 # non-strict → empty
    try:
        render("Hi {name}", {}, strict=True)
        assert False, "expected TemplateError"
    except TemplateError as e:
        assert "name" in str(e)                             # error names the variable
    assert render("Hi {name?x}", {}, strict=True) == "Hi x"  # default satisfies strict


def test_conditional_truthy_falsy():
    tmpl = "{?vip}GOLD{/vip}{^vip}plain{/vip}"
    assert render(tmpl, {"vip": True}) == "GOLD"
    assert render(tmpl, {"vip": False}) == "plain"
    assert render(tmpl, {}) == "plain"                      # missing → falsy
    assert render("{?items}has{/items}", {"items": []}) == ""   # empty list → falsy


def test_loop_scalars():
    assert render("{#xs}[{.}]{/xs}", {"xs": ["a", "b", "c"]}) == "[a][b][c]"
    assert render("{#xs}x{/xs}", {}) == ""                  # missing list → nothing
    assert render("{#xs}x{/xs}", {"xs": []}) == ""          # empty list → nothing


def test_loop_dicts_with_fallback():
    out = render("{#rows}{name}={val} {/rows}",
                 {"rows": [{"name": "a", "val": 1}, {"name": "b", "val": 2}]})
    assert out == "a=1 b=2 "
    # a field absent on the element falls back to the outer vars
    out2 = render("{#rows}{tag}:{name} {/rows}",
                  {"tag": "T", "rows": [{"name": "x"}, {"name": "y"}]})
    assert out2 == "T:x T:y "


def test_partial():
    out = render("{>greeting} {name}", {"name": "Sam"},
                 partials={"greeting": "Hello, {name}!"})
    assert out == "Hello, Sam! Sam"
    assert render("[{>nope}]", {}) == "[]"                  # missing partial → empty


def test_nested_loop_in_conditional():
    tmpl = "{?show}items:{#items} {.}{/items}{/show}"
    assert render(tmpl, {"show": True, "items": [1, 2]}) == "items: 1 2"
    assert render(tmpl, {"show": False, "items": [1, 2]}) == ""
    # conditional nested inside a loop, too
    rows = [{"name": "a", "hot": True}, {"name": "b", "hot": False}]
    assert render("{#rows}{name}{?hot}!{/hot} {/rows}", {"rows": rows}) == "a! b "


def test_template_variables_and_validate():
    t = Template("Hi {name}, {greeting?hello} {?vip}g{/vip} {#items}{.}{/items}")
    assert t.variables() == {"name", "greeting", "vip", "items"}
    assert t.validate({"name": "x"}) == []                  # only 'name' is required
    assert t.validate({}) == ["name"]
    assert t.validate({"name": None}) == ["name"]           # None counts as missing


def test_registry_cross_partial():
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "sig.txt"), "w") as f:
        f.write("Best,\n{sender}")
    with open(os.path.join(d, "email.md"), "w") as f:
        f.write("Hi {name},\n\n{body}\n\n{>sig}")
    reg = Registry(d)
    assert reg.names() == ["email", "sig"]
    out = reg.render("email", {"name": "Lee", "body": "Thanks!", "sender": "Ada"})
    assert out == "Hi Lee,\n\nThanks!\n\nBest,\nAda"
    assert "name" in reg.get("email").variables()


def test_cli_render_and_vars():
    d = tempfile.mkdtemp()
    fp = os.path.join(d, "p.txt")
    with open(fp, "w") as f:
        f.write("Hi {name}! {greeting?hello}")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli.main(["render", fp, "--var", "name=Ada"])
    assert rc == 0 and buf.getvalue() == "Hi Ada! hello"
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli.main(["vars", fp])
    assert rc == 0 and set(buf.getvalue().split()) == {"name", "greeting"}


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print("\n%d passed" % len(fns))
