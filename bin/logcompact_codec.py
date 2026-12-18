# Copyright 2026 zmour
# SPDX-License-Identifier: Apache-2.0
"""Decoder for bodies written by the OpenTelemetry logcompact processor.

Format (v1):
  encoded event   "@lc1|<id>|<v1>|...|<vN>"
  dictionary      "@lc1d|<id>|<s0>|...|<sN>"   (template = "<s0>|...|<sN>")
  escaped raw     "@lc1!" + original body
Fields are separated by unescaped "|"; escapes are \\\\, \\|, \\n and \\r.
"""

MARKER_ENCODED = "@lc1|"
MARKER_DICTIONARY = "@lc1d|"
MARKER_ESCAPED = "@lc1!"

DECODED = "decoded"
ESCAPED = "escaped"
MISSING_TEMPLATE = "missing_template"
INVALID = "invalid"
NOT_ENCODED = "not_encoded"

_ESCAPES = {"\\": "\\", "|": "|", "n": "\n", "r": "\r"}


def split_unescape(s):
    """Split s on unescaped '|' and unescape each field; None if malformed."""
    fields, cur, i, n = [], [], 0, len(s)
    while i < n:
        c = s[i]
        if c == "|":
            fields.append("".join(cur))
            cur = []
        elif c == "\\":
            if i + 1 >= n or s[i + 1] not in _ESCAPES:
                return None
            cur.append(_ESCAPES[s[i + 1]])
            i += 1
        else:
            cur.append(c)
        i += 1
    fields.append("".join(cur))
    return fields


def encoded_id(raw):
    """Template ID of an encoded event body, or None."""
    if not raw.startswith(MARKER_ENCODED):
        return None
    rest = raw[len(MARKER_ENCODED):]
    tid = rest.split("|", 1)[0]
    return tid or None


def parse_dictionary(raw):
    """(id, template) from a dictionary body, or None."""
    if not raw.startswith(MARKER_DICTIONARY):
        return None
    tid, sep, template = raw[len(MARKER_DICTIONARY):].partition("|")
    if not tid or not sep:
        return None
    return tid, template


def decode_event(raw, template):
    """Original body of an encoded event, or None if it does not fit template."""
    fields = split_unescape(raw[len(MARKER_ENCODED):])
    segments = split_unescape(template)
    if fields is None or segments is None or len(fields) != len(segments):
        return None
    values = fields[1:]
    out = []
    for i, seg in enumerate(segments):
        out.append(seg)
        if i < len(values):
            out.append(values[i])
    return "".join(out)


def decode(raw, lookup):
    """Return (body, status). lookup(id) returns the template or None."""
    if raw.startswith(MARKER_ESCAPED):
        return raw[len(MARKER_ESCAPED):], ESCAPED
    if not raw.startswith(MARKER_ENCODED):
        return raw, NOT_ENCODED
    tid = encoded_id(raw)
    if tid is None:
        return raw, INVALID
    template = lookup(tid)
    if template is None:
        return raw, MISSING_TEMPLATE
    body = decode_event(raw, template)
    if body is None:
        return raw, INVALID
    return body, DECODED
