#!/usr/bin/env python3
"""
Interactive CTF Submission Tool for CSOH.org

Adds a new CTF challenge card to ctfs.html with:
- Interactive prompts for all required information
- Automatic URL safety validation
- HTML generation matching the ctfs.html card format
- Optional preview image generation
- Git branch creation and commit

Everything typed at a prompt is escaped before it goes into the card, so a
name or description holding "<", "&" or a quote stays text. A name that holds
a CI-skip marker is refused, because the name becomes the commit subject.

A contributor runs it by hand; no workflow does. It needs a clean git working
tree. What it changes:
- ctfs.html: the card is added after the last card of the section picked at
  the prompt, and the page's JSON-LD ItemList (the structured data search
  engines read) gains a ListItem and a higher numberOfItems.
- With the contributor's yes, generate_preview.py captures a preview image
  into img/previews/ and records it in preview-mapping.json.
- It creates a branch named add-ctf-<name> and commits ctfs.html alone. A
  preview captured here is left uncommitted; the housekeeping workflow
  (site-update-deploy.yml) captures a missing preview after the merge.

What it leaves to you:
- The card's id. `stamp_card_ids.py --check` is a pull request gate and
  fails on a card without one, so run `python3 tools/stamp_card_ids.py` and
  commit the result before opening the pull request.
- The "Find a CTF by Cloud and Setup" table at the top of ctfs.html, which
  links to each card by that id.
- A check for a card that already links the same URL.

The URL check is check_url_safety.py's static rules. The URL is not requested.

Usage:
    python3 tools/submit_ctf.py
    python3 tools/submit_ctf.py --self-test    # planted cases; prompts for nothing, runs no git
"""

import contextlib
import html
import io
import sys
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from check_url_safety import URLSafetyChecker
from commit_markers import ci_skip_problem
from jsonld_safe import json_for_script

# Section IDs in ctfs.html. Each maps to a section heading on the page. The
# page has two more card sections that are not offered here (the monthly
# Wiz championship and reverse engineering); add a card there by hand.
SECTIONS = {
    '1': ('aws-ctfs', 'AWS CTFs'),
    '2': ('azure-ctfs', 'Azure CTFs'),
    '3': ('gcp-ctfs', 'GCP CTFs'),
    '4': ('kubernetes-ctfs', 'Kubernetes CTFs'),
    '5': ('multi-cloud-ctfs', 'Multi-Cloud CTFs'),
    '6': ('specialty-ctfs', 'AI, Secrets, and CI/CD CTFs'),
    '7': ('wiz-standalone', 'Standalone Wiz CTFs (always-available)'),
}

# Tags grouped for selection
CLOUD_TAGS = ['AWS', 'Azure', 'GCP', 'Kubernetes', 'Multi-Cloud']
FOCUS_TAGS = [
    'IAM', 'Containers', 'Serverless', 'Recon', 'Incident Response',
    'Reverse Engineering', 'IaC', 'Secrets Management', 'CI/CD', 'AI/ML',
    'Cloud Security',
]

def print_header(text):
    print(f"\n{'='*70}\n  {text}\n{'='*70}\n")

def print_section(text):
    print(f"\n{'-'*70}\n  {text}\n{'-'*70}\n")

def get_input(prompt, required=True):
    while True:
        value = input(f"{prompt}: ").strip()
        if not value and required:
            print("❌ This field is required.\n")
            continue
        return value

def select_from_list(prompt, options):
    print(f"\n{prompt}")
    for key, (_, label) in options.items():
        print(f"  {key}. {label}")
    while True:
        sel = input("\n  Your selection: ").strip()
        if sel in options:
            return options[sel]
        print(f"  ❌ Invalid selection. Choose from {', '.join(options.keys())}\n")

def select_tags():
    """Interactive tag selection - CTF-tuned."""
    print("\n📋 Select relevant tags (CTF tag is added automatically)\n")
    print("  Cloud / Platform:")
    for i, t in enumerate(CLOUD_TAGS, 1):
        print(f"    {i}. {t}")
    print("\n  Focus Area:")
    for i, t in enumerate(FOCUS_TAGS, len(CLOUD_TAGS) + 1):
        print(f"    {i}. {t}")

    all_tags = CLOUD_TAGS + FOCUS_TAGS
    print("\n  Enter tag numbers separated by commas (e.g., 1,7). Recommended: 1-3.")
    while True:
        sel = input("  Your selection: ").strip()
        if not sel:
            print("  ❌ Please select at least one tag.\n")
            continue
        try:
            idxs = [int(s.strip()) - 1 for s in sel.split(',')]
            chosen = [all_tags[i] for i in idxs if 0 <= i < len(all_tags)]
            if chosen:
                # CTF tag is always first
                return ['CTF'] + chosen
            print("  ❌ No valid tags selected.\n")
        except (ValueError, IndexError):
            print("  ❌ Invalid input. Use numbers separated by commas.\n")

def validate_url(url):
    if not url.startswith(('http://', 'https://')):
        return False, {'errors': ['URL must start with http:// or https://']}
    checker = URLSafetyChecker()
    result = checker.check_url(url)
    return result['safe'], result

def generate_image_filename(url):
    """Match generate_preview.py's filename convention."""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    domain = parsed.netloc.replace('www.', '')
    path = parsed.path.strip('/').replace('/', '-')
    filename = f"{domain}-{path}" if path else domain
    filename = filename.lower()
    filename = ''.join(c if c.isalnum() or c in ['-', '_'] else '-' for c in filename)
    return filename[:100] + '.jpg'

def esc(text):
    """Typed text made safe as HTML text or inside a double-quoted attribute."""
    return html.escape(text, quote=True)


def create_ctf_card_html(name, url, description, tags, tooltip):
    """Generate the card HTML matching ctfs.html card format.

    Every value comes from a prompt and is written through esc(), the same
    rule submit_resource.py applies, so none of them can add markup.
    """
    # CTF tag first (with special ctf class), other tags plain
    tag_html_parts = []
    for t in tags:
        if t == 'CTF':
            tag_html_parts.append('<span class="tag ctf">CTF</span>')
        elif t == 'AI/ML':
            tag_html_parts.append('<span class="tag ai-security">AI/ML</span>')
        else:
            tag_html_parts.append(f'<span class="tag">{esc(t)}</span>')
    tags_html = '\n                            '.join(tag_html_parts)

    tooltip_attr = f'\n                        data-tooltip="{esc(tooltip)}"' if tooltip else ''

    img_filename = generate_image_filename(url)

    # No onerror= attribute. The site's Content Security Policy is
    # script-src 'self', which makes a browser drop every inline handler.
    # submit_resource.py documents the same choice.
    return f'''<a href="{esc(url)}" class="card-link" target="_blank" rel="noopener noreferrer">
                    <div class="resource-card"{tooltip_attr}>
                        <img src="img/previews/{img_filename}" alt="{esc(name)} preview" class="resource-preview" loading="lazy" decoding="async">
                        <h3>{esc(name)}</h3>
                        <p>{esc(description)}</p>
                        <div class="resource-tags">
                            {tags_html}
                        </div>
                    </div>
                </a>'''

def insert_card_into_section(html_content, section_id, card_html):
    """Insert a new card before the closing </div> of the section's resource-grid."""
    # Locate the section by id
    section_start_pattern = rf'<section[^>]+id="{re.escape(section_id)}"[^>]*>'
    section_match = re.search(section_start_pattern, html_content)
    if not section_match:
        return None, f'Section id "{section_id}" not found in ctfs.html'

    section_start = section_match.start()
    # Find the closing </section>
    section_end_match = re.search(r'</section>', html_content[section_start:])
    if not section_end_match:
        return None, 'Closing </section> not found'
    section_end = section_start + section_end_match.start()

    section_html = html_content[section_start:section_end]
    # Find the last </a> (last card in the resource-grid) inside the section
    last_a = section_html.rfind('</a>')
    if last_a == -1:
        return None, 'No existing card found in section - cannot determine insertion point'

    insertion_point = section_start + last_a + len('</a>')
    new_html = (html_content[:insertion_point]
                + card_html
                + html_content[insertion_point:])
    return new_html, None


def update_ctf_itemlist(html_content, url, name):
    """Keep the ctfs.html JSON-LD ItemList in sync with the cards.

    Appends a ListItem (position = current count + 1) for the new CTF and bumps
    numberOfItems, so the structured-data count never drifts from the page.
    Returns (new_html, None) when the list was updated. When the ItemList or
    its numberOfItems cannot be found it returns (the html unchanged, a
    message), and the caller asks for the list to be updated by hand.
    """
    m = re.search(r'"@type":\s*"ItemList".*?"itemListElement":\s*\[(.*?)\n(\s*)\]',
                  html_content, re.DOTALL)
    if not m:
        return html_content, "ItemList not found in ctfs.html"
    block, inner, indent = m.group(0), m.group(1), m.group(2)
    num_m = re.search(r'"numberOfItems":\s*(\d+)', block)
    if not num_m:
        return html_content, "numberOfItems not found in the ItemList"
    new_pos = int(num_m.group(1)) + 1
    new_item = (
        '    {\n'
        '      "@type": "ListItem",\n'
        f'      "position": {new_pos},\n'
        f'      "url": {json_for_script(url)},\n'
        f'      "name": {json_for_script(name)}\n'
        '    }'
    )
    new_block = block.replace(inner + "\n" + indent + "]",
                              inner + ",\n" + new_item + "\n" + indent + "]")
    new_block = re.sub(r'"numberOfItems":\s*\d+', f'"numberOfItems": {new_pos}',
                       new_block, count=1)
    return html_content.replace(block, new_block), None


def git_command(args, capture_output=True):
    try:
        result = subprocess.run(['git'] + args, capture_output=capture_output,
                                text=True, check=True)
        return True, result.stdout.strip() if capture_output else ''
    except subprocess.CalledProcessError as e:
        return False, e.stderr if capture_output else str(e)

def check_git_status():
    success, output = git_command(['status', '--porcelain'])
    if not success:
        return False, 'Not in a git repository'
    if output:
        return False, 'Working directory has uncommitted changes. Commit or stash first.'
    return True, ''

def create_branch_and_commit(name):
    # The name becomes the commit subject. See commit_markers.py.
    problem = ci_skip_problem(name)
    if problem:
        return False, problem
    branch = 'add-ctf-' + re.sub(r'[^a-z0-9]+', '-', name.lower())[:40]
    print(f"\n📝 Creating git branch: {branch}")
    success, out = git_command(['checkout', '-b', branch])
    if not success:
        return False, f"Failed to create branch: {out}"
    success, out = git_command(['add', 'ctfs.html'])
    if not success:
        return False, f"Failed to stage: {out}"
    success, out = git_command(['commit', '-m', f'Add {name} to CTFs'])
    if not success:
        return False, f"Failed to commit: {out}"
    return True, branch

def main():
    print_header("🎯 CSOH CTF Submission Tool")
    print("Adds a new CTF challenge card to ctfs.html.\n")

    # Git pre-check
    ok, msg = check_git_status()
    if not ok:
        print(f"❌ {msg}")
        return 1
    print("✅ Git repository is clean\n")

    # Step 1: Name
    print_section("Step 1: CTF Name")
    while True:
        name = get_input("CTF name (e.g., 'flAWS', 'EntraGoat')")
        problem = ci_skip_problem(name)
        if not problem:
            break
        print(f"❌ {problem}\n")

    # Step 2: URL + safety check
    print_section("Step 2: URL")
    while True:
        url = get_input("Challenge URL (must start with http:// or https://)")
        print("\n🔒 Validating URL...")
        safe, result = validate_url(url)
        if not safe or result.get('errors'):
            print("❌ URL validation failed:")
            for e in result.get('errors', []):
                print(f"   • {e}")
            if input("\nTry a different URL? (y/n): ").strip().lower() != 'y':
                print("\n⛔ Cannot proceed with unsafe URL.")
                return 1
            continue
        if result.get('warnings'):
            print("⚠️  Warnings:")
            for w in result['warnings']:
                print(f"   • {w}")
            if input("\nProceed anyway? (y/n): ").strip().lower() != 'y':
                continue
        print("✅ URL is safe")
        break

    # Step 3: Description
    print_section("Step 3: Short Description")
    print("1 sentence shown below the title. Example: 'AWS IAM privilege escalation - 31 attack paths via Terraform.'")
    description = get_input("Description")

    # Step 4: Tooltip (extended)
    print_section("Step 4: Tooltip Description (Optional)")
    print("2-3 sentences shown on hover. What's unique, who benefits, prerequisites.")
    print("(Press Enter to skip.)")
    tooltip = get_input("Tooltip", required=False)

    # Step 5: Section
    print_section("Step 5: Section Placement")
    section_id, section_label = select_from_list("Which section should this CTF go in?", SECTIONS)

    # Step 6: Tags
    print_section("Step 6: Tags")
    tags = select_tags()

    # Review
    print_section("📋 Review")
    print(f"Name:        {name}")
    print(f"URL:         {url}")
    print(f"Section:     {section_label}")
    print(f"Tags:        {', '.join(tags)}")
    print(f"Description: {description}")
    print(f"Tooltip:     {tooltip if tooltip else '(none)'}")
    if input("\n✅ Looks correct? (y/n): ").strip().lower() != 'y':
        print("\n⛔ Cancelled.")
        return 0

    # Optional preview generation
    if input("\n🖼️  Generate preview image locally? (y/n, default=y): ").strip().lower() in ('', 'y', 'yes'):
        print_section("🖼️  Generating Preview")
        print("This may take 10-30 seconds...")
        try:
            sys.path.insert(0, str(Path(__file__).parent))
            from generate_preview import generate_preview
            ok, path, msg = generate_preview(url)
            print(f"{'✅' if ok else '⚠️ '} {msg}")
            if ok:
                print(f"   Preview: {path}")
            else:
                print("   Preview will be auto-generated by GitHub Actions.")
        except Exception as e:
            print(f"⚠️  Preview generation skipped: {e}")
            print("   Preview will be auto-generated by GitHub Actions.")
    else:
        print("\n⏭️  Skipping local preview generation.")

    # Generate HTML + insert
    print_section("Generating HTML")
    card_html = create_ctf_card_html(name, url, description, tags, tooltip)
    print("Generated card:\n")
    print(card_html)

    workspace_root = Path(__file__).parent.parent
    ctfs_file = workspace_root / 'ctfs.html'
    if not ctfs_file.exists():
        print(f"\n❌ ctfs.html not found at {ctfs_file}")
        return 1

    content = ctfs_file.read_text(encoding='utf-8')
    new_content, err = insert_card_into_section(content, section_id, card_html)
    if err:
        print(f"\n❌ {err}")
        print("\nYou can paste the card manually at the end of the relevant section.")
        return 1

    new_content, ld_err = update_ctf_itemlist(new_content, url, name)
    if ld_err:
        print(f"\n⚠️  {ld_err} - add a ListItem and bump numberOfItems in "
              f"the ctfs.html JSON-LD by hand.")

    ctfs_file.write_text(new_content, encoding='utf-8')
    print(f"\n✅ Updated {ctfs_file.name}")

    # Git branch + commit
    print_section("Creating Git Branch")
    ok, branch = create_branch_and_commit(name)
    if not ok:
        print(f"❌ {branch}")
        print("You'll need to commit manually.")
        return 1
    print(f"✅ Committed on branch: {branch}")

    print_section("Next Steps")
    print(f"1. Push:\n   git push origin {branch}")
    print("2. Open a PR:")
    print("   https://github.com/CloudSecurityOfficeHours/csoh.org/pulls")

    if input("\nPush now? (y/n): ").strip().lower() == 'y':
        ok, out = git_command(['push', '-u', 'origin', branch])
        if ok:
            print(f"✅ Pushed.\n\n   https://github.com/CloudSecurityOfficeHours/csoh.org/compare/{branch}?expand=1")
        else:
            print(f"❌ Push failed: {out}")

    print_header("✨ Submission Complete - thanks!")
    return 0


class _CardReader(HTMLParser):
    """Reads a card back the way a browser would: its tags, attributes and text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.attrs = {}
        self.text = {}
        self._open = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.setdefault(tag, dict(attrs))
        self._open.append(tag)

    def handle_endtag(self, tag):
        if self._open and self._open[-1] == tag:
            self._open.pop()

    def handle_data(self, data):
        if self._open:
            self.text[self._open[-1]] = self.text.get(self._open[-1], '') + data


def self_test():
    """Planted cases both ways. Prompts for nothing and runs no git command."""
    failed = 0

    def check(ok, what):
        nonlocal failed
        failed += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {what}")

    # A card built from ordinary values is byte for byte the documented format.
    plain = create_ctf_card_html('EntraGoat', 'https://example.com/entragoat', 'A vulnerable Entra ID lab.',
                                 ['CTF', 'Azure', 'AI/ML'], 'Five scenarios, each with a flag.')
    expected = '''<a href="https://example.com/entragoat" class="card-link" target="_blank" rel="noopener noreferrer">
                    <div class="resource-card"
                        data-tooltip="Five scenarios, each with a flag.">
                        <img src="img/previews/example-com-entragoat.jpg" alt="EntraGoat preview" class="resource-preview" loading="lazy" decoding="async">
                        <h3>EntraGoat</h3>
                        <p>A vulnerable Entra ID lab.</p>
                        <div class="resource-tags">
                            <span class="tag ctf">CTF</span>
                            <span class="tag">Azure</span>
                            <span class="tag ai-security">AI/ML</span>
                        </div>
                    </div>
                </a>'''
    check(plain == expected, "control: ordinary values give the card format unchanged")
    check('data-tooltip' not in create_ctf_card_html('X', 'https://example.com/x', 'd', ['CTF'], ''),
          "control: no tooltip, no data-tooltip attribute")

    # Values that would add markup if written as typed.
    close_script = '</' + 'script>'
    name = 'Goat <img src=x onerror=alert(1)> & "friends"'
    url = 'https://example.com/ctf?a=1&b=2"><script src=//example.org/x.js>' + close_script
    description = "Break out: </p></div></a><script>alert('x')" + close_script + " <b>bold</b>"
    tooltip = 'Says "hello" & <i>leans</i> on \'quotes\' ' + close_script
    card = create_ctf_card_html(name, url, description, ['CTF', 'AWS'], tooltip)
    reader = _CardReader()
    reader.feed(card)
    check(reader.tags == ['a', 'div', 'img', 'h3', 'p', 'div', 'span', 'span'],
          f"hostile values add no element to the card ({reader.tags})")
    check(reader.attrs['a'].get('href') == url, "the link is the URL as typed, read back from the attribute")
    check(reader.attrs['a'].get('class') == 'card-link' and reader.attrs['a'].get('rel') == 'noopener noreferrer',
          "the link keeps its own class and rel (the URL did not close the attribute)")
    check(reader.attrs['div'].get('data-tooltip') == tooltip, "the tooltip is the text as typed")
    check(reader.attrs['img'].get('alt') == name + ' preview', "the image alt text is the name as typed")
    check(reader.text.get('h3') == name, "the heading is the name as typed")
    check(reader.text.get('p') == description, "the description is the text as typed")
    check('<script' not in card and not any('onerror' in attrs for attrs in reader.attrs.values()),
          "no script element or event-handler attribute is written")

    # The commit subject. git is stubbed: nothing here touches the repository.
    calls = []

    def stub(args, capture_output=True):
        calls.append(args)
        return False, 'stubbed'

    module = globals()
    real = module['git_command']
    module['git_command'] = stub
    try:
        for marked in ('flAWS [skip ci]', 'Goat [CI SKIP]', '[no ci] Goat', 'Goat [skip actions]', 'Goat [actions skip]'):
            calls.clear()
            ok, message = create_branch_and_commit(marked)
            check(not ok and 'skip' in message.lower() and not calls,
                  f"a name holding a CI-skip marker is refused before any git command: {marked}")
        calls.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            ok, message = create_branch_and_commit('CI/CD Goat [beta]')
        check(calls == [['checkout', '-b', 'add-ctf-ci-cd-goat-beta-']] and message == 'Failed to create branch: stubbed',
              "control: an ordinary name goes on to create its branch")
    finally:
        module['git_command'] = real

    print("self-test:", "FAILED" if failed else "all cases handled")
    return 1 if failed else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        sys.exit(self_test())
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⛔ Cancelled by user")
        sys.exit(1)
