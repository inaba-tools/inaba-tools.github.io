#!/usr/bin/env python3
"""Convert Adblock Plus filter lists into Safari Content Blocker JSON files."""

from __future__ import annotations

import datetime
import json
import re
import sys
import urllib.parse
from collections import defaultdict
from pathlib import Path

MAX_RULES = 150_000
CSS_BATCH_SIZE = 50

RESOURCE_MAP = {
    "script": "script",
    "image": "image",
    "stylesheet": "style-sheet",
    "font": "font",
    "media": "media",
    "popup": "popup",
    "subdocument": "document",  # ページ本体ではなく中の枠だけ（split_frames で load-context を付ける）
    "xmlhttprequest": "raw",
    "websocket": "raw",
    "other": "raw",
    "ping": "ping",
}

# 種類の指定が無いルールの対象。ページ本体と新しい窓は、指定が無い限り止めない
ALL_SAFARI_RESOURCE_TYPES = [
    "document",
    "image",
    "style-sheet",
    "script",
    "font",
    "raw",
    "svg-document",
    "media",
    "ping",
]

EXTENDED_HIDING_SEPARATORS = (
    "#?#",
    "#@?#",
    "#$#",
    "#@$#",
    "#%#",
    "#@%#",
    "##^",
    "##+js",
    "##script:inject",
)

EXTENDED_CSS_MARKERS = (
    ":has-text(",
    ":-abp-",
    ":matches-",
    ":upward(",
    ":xpath(",
    ":nth-ancestor(",
    ":remove(",
    ":style(",
    ":watch-attr(",
    ":min-text-length(",
    ":if(",
    ":if-not(",
)

HOSTNAME_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def normalize_blocker_domain(raw: str) -> str | None:
    d = raw.strip().lower()
    if not d or "*" in d:
        return None
    if not d.isascii():
        try:
            d = d.encode("idna").decode("ascii").lower()
        except UnicodeError:
            return None
    if len(d) > 253 or "." not in d:
        return None
    labels = d.split(".")
    if len(labels) < 2:
        return None
    for label in labels:
        if not HOSTNAME_LABEL_RE.match(label):
            return None
    return "*" + d


def is_valid_css_selector(selector: str) -> bool:
    sel = selector.strip()
    if not sel or "\n" in sel or "\r" in sel:
        return False
    if sel[0] in ",>+~" or sel[-1] == ",":
        return False

    low = sel.lower()
    for marker in EXTENDED_CSS_MARKERS:
        if marker in low:
            return False

    # :has() の中の :has() は使えない
    has_depths: list[int] = []
    depth = 0
    for i, ch in enumerate(low):
        if ch == "(":
            depth += 1
            if low[:i].endswith(":has"):
                if has_depths:
                    return False
                has_depths.append(depth)
        elif ch == ")":
            if has_depths and has_depths[-1] == depth:
                has_depths.pop()
            depth -= 1

    # Check balanced quotes, parentheses, brackets, and reject declaration blocks `{...}`.
    in_quote: str | None = None
    escaped = False
    parens = 0
    brackets = 0

    for ch in sel:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if in_quote is not None:
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"'):
            in_quote = ch
        elif ch in ("{", "}"):
            return False
        elif ch == "(":
            parens += 1
        elif ch == ")":
            parens -= 1
            if parens < 0:
                return False
        elif ch == "[":
            brackets += 1
        elif ch == "]":
            brackets -= 1
            if brackets < 0:
                return False

    return not escaped and in_quote is None and parens == 0 and brackets == 0


def find_hiding_rule(line: str) -> tuple[str, str, bool] | None:
    """Return (domains_part, selector, is_exception) or None if not a hiding rule."""
    for sep in EXTENDED_HIDING_SEPARATORS:
        if sep in line:
            return None

    idx_exc = line.find("#@#")
    idx_hide = line.find("##")
    if idx_exc == -1 and idx_hide == -1:
        return None

    if idx_exc != -1 and (idx_hide == -1 or idx_exc < idx_hide):
        return line[:idx_exc], line[idx_exc + 3 :], True
    return line[:idx_hide], line[idx_hide + 2 :], False


def parse_domain_list(domains_part: str) -> tuple[list[str], list[str]] | None:
    if not domains_part:
        return [], []
    if_domains: list[str] = []
    unless_domains: list[str] = []
    for raw in domains_part.split(","):
        item = raw.strip()
        if not item:
            return None
        if item.startswith("~"):
            norm = normalize_blocker_domain(item[1:])
            if norm is None:
                return None
            unless_domains.append(norm)
        else:
            norm = normalize_blocker_domain(item)
            if norm is None:
                return None
            if_domains.append(norm)
    if if_domains and unless_domains:
        return None
    return if_domains, unless_domains


def is_abp_regex_rule(body: str) -> bool:
    """Detect raw /regex/ rules (with optional $options) that ABP supports."""
    if not body.startswith("/"):
        return False
    escaped = False
    for i in range(1, len(body)):
        ch = body[i]
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == "/":
            return i == len(body) - 1 or body[i + 1] == "$"
    return False


def encode_pattern_ascii(pattern: str, domain_anchor: bool) -> str | None:
    if pattern.isascii():
        return pattern
    if domain_anchor:
        # Split host prefix from path/query at first delimiter.
        split_at = len(pattern)
        for i, ch in enumerate(pattern):
            if ch in "/?:^*":
                split_at = i
                break
        host_part = pattern[:split_at]
        rest = pattern[split_at:]
        if not host_part.isascii():
            try:
                host_part = host_part.encode("idna").decode("ascii")
            except UnicodeError:
                return None
        pattern = host_part + rest
    if pattern.isascii():
        return pattern
    return urllib.parse.quote(pattern, safe="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!$&'()*+,;=%^")


def abp_pattern_to_regex(pattern: str) -> str | None:
    if not pattern:
        return ".*"

    end_anchor = False
    if pattern.endswith("|"):
        end_anchor = True
        pattern = pattern[:-1]

    domain_anchor = False
    start_anchor = False
    if pattern.startswith("||"):
        domain_anchor = True
        pattern = pattern[2:]
    elif pattern.startswith("|"):
        start_anchor = True
        pattern = pattern[1:]

    if not pattern:
        return None

    # Disallow Safari-unsupported regex metacharacters or raw escapes.
    if any(ch in pattern for ch in ("|", "{", "}", "\\")):
        return None

    ascii_pat = encode_pattern_ascii(pattern, domain_anchor)
    if ascii_pat is None or not ascii_pat.isascii():
        return None

    # Collapse repeated wildcards so we don't emit redundant .*.* sequences.
    ascii_pat = re.sub(r"\*+", "*", ascii_pat)

    if ascii_pat == "*" and not domain_anchor and not start_anchor and not end_anchor:
        return ".*"

    out: list[str] = []
    has_end_dollar = False
    last_idx = len(ascii_pat) - 1
    for i, ch in enumerate(ascii_pat):
        if ch == "*":
            out.append(".*")
        elif ch == "^":
            if i == last_idx:
                if end_anchor:
                    out.append("[/:?=&]?")
                else:
                    out.append("([/:?=&].*)?$")
                    has_end_dollar = True
            else:
                out.append("[/:?=&]")
        elif ch in ".+?[]()$^":
            out.append("\\" + ch)
        else:
            out.append(ch)

    body_regex = "".join(out)
    if domain_anchor:
        regex = "^[^:]+:(//)?([^/]+\\.)?" + body_regex
    elif start_anchor:
        regex = "^" + body_regex
    else:
        regex = body_regex

    if end_anchor and not has_end_dollar:
        regex += "$"

    if not regex or len(regex) > 2048:
        return None
    if not all(32 <= ord(c) <= 126 for c in regex):
        return None
    return regex


def parse_options(opts_str: str) -> dict | None:
    load_type: str | None = None
    case_sensitive = False
    if_domains: list[str] = []
    unless_domains: list[str] = []
    pos_types: set[str] = set()
    neg_types: set[str] = set()

    for raw in opts_str.split(",") if opts_str else []:
        opt = raw.strip()
        if not opt:
            return None
        low = opt.lower()

        if low == "third-party":
            if load_type == "first-party":
                return None
            load_type = "third-party"
        elif low == "~third-party":
            if load_type == "third-party":
                return None
            load_type = "first-party"
        elif low == "match-case":
            case_sensitive = True
        elif low == "~match-case":
            case_sensitive = False
        elif low.startswith("domain="):
            domain_val = opt[7:]
            if not domain_val:
                return None
            for d in domain_val.split("|"):
                if not d:
                    return None
                if d.startswith("~"):
                    norm = normalize_blocker_domain(d[1:])
                    if norm is None:
                        return None
                    unless_domains.append(norm)
                else:
                    norm = normalize_blocker_domain(d)
                    if norm is None:
                        return None
                    if_domains.append(norm)
        elif low.startswith("~") and low[1:] in RESOURCE_MAP:
            neg_types.add(RESOURCE_MAP[low[1:]])
        elif low in RESOURCE_MAP:
            pos_types.add(RESOURCE_MAP[low])
        else:
            # Unknown or unsupported option (csp, redirect, removeparam, replace, generichide, etc.)
            return None

    if if_domains and unless_domains:
        return None

    if pos_types:
        resolved = sorted(pos_types - neg_types)
        if not resolved:
            return None
        resource_types = resolved
    else:
        resolved = [t for t in ALL_SAFARI_RESOURCE_TYPES if t not in neg_types]
        if not resolved:
            return None
        resource_types = resolved

    parsed: dict = {}
    if load_type:
        parsed["load-type"] = [load_type]
    if case_sensitive:
        parsed["url-filter-is-case-sensitive"] = True
    if if_domains:
        parsed["if-domain"] = sorted(set(if_domains))
    elif unless_domains:
        parsed["unless-domain"] = sorted(set(unless_domains))
    parsed["resource-type"] = resource_types
    return parsed


def split_frames(rule: dict) -> list[dict]:
    """document は中の枠だけに効かせ、ページ本体は止めない。"""
    types = rule["trigger"].get("resource-type", [])
    # 他社の物だけを止めるルールは、ページ本体には当たらないので分けない（数が倍になると読み込みが遅い）
    if "document" not in types or rule["trigger"].get("load-type") == ["third-party"]:
        return [rule]
    frame = {"trigger": {**rule["trigger"], "resource-type": ["document"], "load-context": ["child-frame"]}, "action": rule["action"]}
    rest = [t for t in types if t != "document"]
    if not rest:
        return [frame]
    return [{"trigger": {**rule["trigger"], "resource-type": rest}, "action": rule["action"]}, frame]


def convert_list(*source_paths: Path) -> tuple[list[dict], int]:
    lines: list[str] = []
    for path in source_paths:
        lines += path.read_text(encoding="utf-8").splitlines()

    block_rules: list[dict] = []
    ignore_rules: list[dict] = []
    generic_selectors: list[str] = []
    domain_hiding: list[tuple[tuple[str, ...], tuple[str, ...], str]] = []
    global_hiding_exceptions: set[str] = set()
    domain_hiding_exceptions: dict[str, set[str]] = defaultdict(set)

    skipped = 0

    if True:
        for raw_line in lines:
            line = raw_line.strip()
            if not line or line.startswith("!") or line.startswith("["):
                continue

            if not line.startswith(("@@", "|")):
                # Extended hiding syntaxes (#?#, #$#, #%#, ##^, ##+js, etc.)
                if any(sep in line for sep in EXTENDED_HIDING_SEPARATORS):
                    skipped += 1
                    continue

                hiding = find_hiding_rule(line)
                if hiding is not None:
                    domains_part, selector, is_exc = hiding
                    selector = selector.strip()
                    if not is_valid_css_selector(selector):
                        skipped += 1
                        continue
                    parsed_domains = parse_domain_list(domains_part)
                    if parsed_domains is None:
                        skipped += 1
                        continue
                    if_doms, unless_doms = parsed_domains
                    if is_exc:
                        if not if_doms and not unless_doms:
                            global_hiding_exceptions.add(selector)
                        elif if_doms and not unless_doms:
                            domain_hiding_exceptions[selector].update(if_doms)
                        else:
                            skipped += 1
                    else:
                        if not if_doms and not unless_doms:
                            generic_selectors.append(selector)
                        else:
                            domain_hiding.append((tuple(sorted(set(if_doms))), tuple(sorted(set(unless_doms))), selector))
                    continue

            is_exception = line.startswith("@@")
            body = line[2:] if is_exception else line
            if not body:
                skipped += 1
                continue

            if is_abp_regex_rule(body):
                skipped += 1
                continue

            if "$" in body:
                pattern, opts_str = body.split("$", 1)
            else:
                pattern, opts_str = body, ""

            # @@||site^$document：そのサイトでは何も消さない
            page = re.fullmatch(r"\|\|([a-z0-9.-]+)\^", pattern)
            if is_exception and opts_str == "document" and page:
                ignore_rules.append({"trigger": {"url-filter": ".*", "if-domain": ["*" + page[1]]}, "action": {"type": "ignore-previous-rules"}})
                continue

            opts = parse_options(opts_str)
            if opts is None:
                skipped += 1
                continue

            url_filter = abp_pattern_to_regex(pattern)
            if url_filter is None:
                skipped += 1
                continue

            # ||広告会社.com^ だけのルールは「他社のサイトに出た時」に絞り、1本で済ませる（直接開いた時は止めない）
            if not is_exception and not opts_str and re.fullmatch(r"\|\|[a-z0-9-]+\.[a-z]+\^", pattern):
                opts = {"load-type": ["third-party"]}

            trigger: dict = {"url-filter": url_filter}
            trigger.update(opts)
            action = {"type": "ignore-previous-rules" if is_exception else "block"}
            rule = {"trigger": trigger, "action": action}

            (ignore_rules if is_exception else block_rules).extend(split_frames(rule))

    # Group css-display-none rules by (if-domain, unless-domain) and batch up to 50 selectors.
    grouped_css: dict[tuple[tuple[str, ...], tuple[str, ...]], list[str]] = defaultdict(list)

    for sel in generic_selectors:
        if sel in global_hiding_exceptions:
            continue
        unless_doms = tuple(sorted(domain_hiding_exceptions.get(sel, set())))
        grouped_css[((), unless_doms)].append(sel)

    for if_doms, unless_doms, sel in domain_hiding:
        if if_doms:
            exc = domain_hiding_exceptions.get(sel, set())
            remaining = tuple(d for d in if_doms if d not in exc)
            if not remaining:
                continue
            grouped_css[(remaining, ())].append(sel)
        else:
            grouped_css[((), unless_doms)].append(sel)

    css_rules: list[dict] = []
    for (if_doms, unless_doms), selectors in grouped_css.items():
        deduped = list(dict.fromkeys(selectors))
        for i in range(0, len(deduped), CSS_BATCH_SIZE):
            batch = deduped[i : i + CSS_BATCH_SIZE]
            trigger: dict = {"url-filter": ".*"}
            if if_doms:
                trigger["if-domain"] = list(if_doms)
            elif unless_doms:
                trigger["unless-domain"] = list(unless_doms)
            css_rules.append(
                {
                    "trigger": trigger,
                    "action": {
                        "type": "css-display-none",
                        "selector": ", ".join(batch),
                    },
                }
            )

    def dedupe(items: list[dict]) -> list[dict]:
        seen: set[str] = set()
        out: list[dict] = []
        for item in items:
            key = json.dumps(item, sort_keys=True, separators=(",", ":"))
            if key not in seen:
                seen.add(key)
                out.append(item)
        return out

    # Required order: block -> css-display-none -> ignore-previous-rules
    rules = dedupe(block_rules) + css_rules + dedupe(ignore_rules)

    if not rules:
        raise RuntimeError(f"No rules generated from {source_paths}")
    if len(rules) > MAX_RULES:
        raise RuntimeError(f"Rule count {len(rules)} exceeds Safari limit {MAX_RULES} for {source_paths}")

    return rules, skipped


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    jobs = [
        # 日本の分は EasyList と混ぜる（別の拡張にすると、EasyList の「止めない例外」が効かずサイトが崩れる）
        ("ads", (root / "_lists" / "easylist.txt", root / "tools" / "japan.txt"), root / "BlockAds" / "rules.json"),
        ("track", (root / "_lists" / "easyprivacy.txt",), root / "BlockTrack" / "rules.json"),
    ]

    info: dict[str, int | str] = {}
    for key, src, dst in jobs:
        rules, skipped = convert_list(*src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(rules, ensure_ascii=True, separators=(",", ":")), encoding="utf-8")
        info[key] = len(rules)
        print(f"{key}: {len(rules)} rules (skipped {skipped}) -> {dst.relative_to(root)}")

    info["date"] = datetime.date.today().isoformat()
    info["version"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    info_path = root / "App" / "rules_info.json"
    info_path.parent.mkdir(parents=True, exist_ok=True)
    info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"info: {info} -> {info_path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
