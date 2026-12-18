#!/usr/bin/env python
# Copyright 2026 zmour
# SPDX-License-Identifier: Apache-2.0
"""logcompact: streaming command that restores the original _raw of events
encoded by the OpenTelemetry logcompact processor.

Adds logcompact_status (decoded, escaped, missing_template, invalid,
not_encoded), logcompact_template_id, logcompact_original_bytes and
logcompact_encoded_bytes (bytes as stored; original bytes are empty when the
template is missing). Events whose template is missing are left intact.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from splunklib.searchcommands import Configuration, StreamingCommand, dispatch  # noqa: E402

import logcompact_codec as codec  # noqa: E402

COLLECTION = "logcompact_templates"
BATCH = 500
QUERY_CHUNK = 100


@Configuration(local=True)
class LogCompactCommand(StreamingCommand):
    """Restores _raw from the logcompact_templates KV Store collection."""

    def _init_state(self):
        self._templates = {}
        self._missing = set()

    def _fetch(self, ids):
        ids = [i for i in ids if i not in self._templates and i not in self._missing]
        if not ids:
            return
        data = self.service.kvstore[COLLECTION].data
        for start in range(0, len(ids), QUERY_CHUNK):
            chunk = ids[start:start + QUERY_CHUNK]
            query = json.dumps({"$or": [{"_key": i} for i in chunk]})
            for row in data.query(query=query, fields="_key,template"):
                self._templates[row["_key"]] = row.get("template", "")
        for i in ids:
            if i not in self._templates:
                self._missing.add(i)

    def _emit(self, batch):
        self._fetch({codec.encoded_id(r.get("_raw", "")) for r in batch} - {None})
        for record in batch:
            raw = record.get("_raw", "")
            body, status = codec.decode(raw, self._templates.get)
            # Every record carries every field: splunklib takes the output
            # columns of a chunk from its first record.
            sent = len(raw.encode("utf-8"))
            known = status in (codec.DECODED, codec.ESCAPED, codec.NOT_ENCODED)
            record["logcompact_status"] = status
            record["logcompact_template_id"] = codec.encoded_id(raw) or ""
            record["logcompact_original_bytes"] = len(body.encode("utf-8")) if known else ""
            record["logcompact_encoded_bytes"] = sent
            record["_raw"] = body
            yield record

    def stream(self, records):
        if not hasattr(self, "_templates"):
            self._init_state()
        batch = []
        for record in records:
            batch.append(record)
            if len(batch) >= BATCH:
                yield from self._emit(batch)
                batch = []
        if batch:
            yield from self._emit(batch)


dispatch(LogCompactCommand, sys.argv, sys.stdin, sys.stdout, __name__)
