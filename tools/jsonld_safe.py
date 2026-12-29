#!/usr/bin/env python3
"""JSON that is safe to write inside <script type="application/ld+json">.

That element is a JSON-LD block: structured data in the page that describes
it to search engines.

json.dumps() makes valid JSON. That is not the same as text an HTML parser
will leave alone. Inside a script element the parser still reacts to three
sequences, and all three start with "<":

  - "</script" ends the element, so the rest of the JSON becomes page markup.
  - "<!--" opens a comment state, and a later "<script" inside it makes the
    parser skip the next "</script>". The block then runs on to some later
    closing tag and swallows the page in between, while the JSON itself still
    parses, so a JSON-only check passes.

Writing every "<" as the JSON escape \\u003c removes all three. A JSON reader
decodes it back to "<", so the structured data is unchanged; only the HTML
parser stops seeing anything it can act on. Text that holds no "<" comes out
byte for byte as json.dumps() wrote it, so existing blocks do not churn.

Every tool under tools/ that writes a JSON-LD block uses this, so the rule is
in one place. Text that reaches JSON-LD has usually been un-escaped from the
page first (a card title, a recap heading), which is why "it was escaped in
the HTML" does not make it safe here.

Usage:
    from jsonld_safe import json_for_script, script_safe
    python3 tools/jsonld_safe.py --self-test

This module is imported, not run: started without --self-test it prints this
text and exits 2. The self-test also sends a hostile title through each
writer's own function (_writer_outputs), so a new writer under tools/ needs a
row there. The `self-tests` job in lint.yml runs it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def script_safe(json_source: str) -> str:
    """JSON text with every "<" written as the escape \\u003c.

    Only correct for JSON text: "<" can occur there only inside a string,
    where \\u003c means the same thing.
    """
    return json_source.replace("<", "\\u003c")


def json_for_script(value, **dumps_kwargs) -> str:
    """json.dumps(value, **dumps_kwargs), made safe for a script element."""
    return script_safe(json.dumps(value, **dumps_kwargs))


def self_test() -> int:
    """Planted cases both ways: hostile text is neutralised, plain text is untouched."""
    failed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    close_tag = "</" + "script>"
    hostile = [
        ("a closing script tag", "Scanner " + close_tag + "<a href='https://example.invalid/'>x</a>"),
        ("a comment opener then a script tag", "Why <!-- and <" + "script> still bite"),
        ("a bare less-than", "errorCode <> 'AccessDenied'"),
    ]
    for label, text in hostile:
        out = json_for_script(text)
        check("<" not in out, f"{label}: no '<' reaches the page")
        check(json.loads(out) == text, f"{label}: a JSON reader gets the original text back")

    nested = {"@type": "ItemList", "itemListElement": [{"name": "a <b> c", "url": "https://example.invalid/?a=1&b=2"}]}
    out = json_for_script(nested, indent=2, ensure_ascii=False)
    check("<" not in out and json.loads(out) == nested, "nested values are covered, keyword arguments pass through")

    plain = ["CloudGoat", "Q&A: what \"least privilege\" means > theory", "caf" + chr(0xE9) + " " + chr(0x2019) + "quoted" + chr(0x2019), "a/b\\c"]
    for text in plain:
        check(json_for_script(text) == json.dumps(text), f"control: {text!r} is written exactly as json.dumps writes it")
        check(json_for_script(text, ensure_ascii=False) == json.dumps(text, ensure_ascii=False),
              f"control: {text!r} unchanged with ensure_ascii=False")

    # Every writer under tools/ has to route its text through this module, so
    # the same hostile title goes through each one's own writing function.
    title = "Why <" + "!-- and <" + "script> still bite " + close_tag
    for writer, source in _writer_outputs(title):
        blocks = _LDJSON.findall(source)
        ok = bool(blocks) and all("<" not in b for b in blocks)
        try:
            carried = any(title in json.dumps(json.loads(b), ensure_ascii=False) for b in blocks)
        except json.JSONDecodeError:
            carried = False
        check(ok and carried, f"{writer}: writes the title with no '<' in its JSON-LD, and it reads back intact")

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


_LDJSON = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL)


def _writer_outputs(title: str) -> list[tuple[str, str]]:
    """(writer, the HTML it produces for `title`) for each JSON-LD writer under tools/.

    Imported here, not at the top: these modules import this one.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import add_meeting
    import check_faq_jsonld_parity
    import register_kill_chain
    import submit_ctf
    import sync_counts
    import update_presentations_schema

    def wrap(json_source: str) -> str:
        return f'<script type="application/ld+json">{json_source}</script>'

    escaped = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    card = (f'<a href="https://example.invalid/tool" class="card-link"><div class="resource-card">'
            f"<h3>{escaped}</h3><p>d</p></div></a>")
    stub = wrap('{"@type": "ItemList"}')
    reading_card = (f'<div class="resource-card"><h3><a href="https://example.invalid/read">{escaped}</a></h3></div>')
    category = next(iter(sync_counts.CATEGORY_META))
    category_card = f'<a id="card-x" href="https://example.invalid/tool"><div class="resource-card"><h3>{escaped}</h3></div></a>'
    ctf_page = wrap('{"@type": "ItemList", "numberOfItems": 1, "itemListElement": [\n'
                    '    {"@type": "ListItem", "position": 1, "url": "https://example.invalid/a", "name": "A"}\n  ]}')
    meeting = {"date": "2000-01-07", "recap": title, "topics": [(title, "body")], "tags": []}
    return [
        ("add_meeting.render_full_page", add_meeting.render_full_page(meeting, title, "", "")),
        ("sync_counts._resource_itemlist_block",
         sync_counts._resource_itemlist_block(sync_counts.unique_resources(card))),
        ("sync_counts.rebuild_reading_list", sync_counts.rebuild_reading_list(stub + reading_card)),
        ("sync_counts.rebuild_category_page", sync_counts.rebuild_category_page(category, stub + category_card)),
        ("register_kill_chain.itemlist_json",
         wrap(register_kill_chain.itemlist_json([register_kill_chain.Chain("x", "2026", title)], {"@type": "ItemList"}))),
        ("submit_ctf.update_ctf_itemlist", submit_ctf.update_ctf_itemlist(ctf_page, "https://example.invalid/b", title)[0]),
        ("update_presentations_schema.render_block",
         update_presentations_schema.render_block([{"@type": "VideoObject", "name": title}])),
        ("check_faq_jsonld_parity.json_text", wrap(check_faq_jsonld_parity.json_text([{"name": title}], "", 0))),
    ]


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    print(__doc__)
    sys.exit(2)
