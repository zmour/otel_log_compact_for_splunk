# OTel Log Compact for Splunk

Search-time decoding of logs encoded by the OpenTelemetry
[`logcompact` processor](https://github.com/zmour/otel-logcompact-processor).
The processor sends the constant part of each log line once, in a dictionary
record, and only the variable values with each event. This app keeps the
dictionary in a KV Store collection and restores every original event, byte
for byte, with the `logcompact` search command.

Version 1.0.0 · Splunk Enterprise and Splunk Cloud · Apache-2.0

## What the app contains

| Item | Name | Purpose |
|---|---|---|
| Index | `logcompact_dict` | Dictionary records (`indexes.conf`) |
| KV Store collection and lookup | `logcompact_templates` | One entry per template: `_key` = template ID |
| Scheduled search (every 5 minutes) | `LogCompact - Sync dictionary to KV Store` | Copies the last 15 minutes of dictionary records into the KV Store |
| Scheduled search (daily, 03:17) | `LogCompact - Rebuild KV Store from index` | Rebuilds the whole collection from every dictionary record in the index |
| Streaming command | `logcompact` | Restores `_raw` |
| Macro | `logcompact_search(1)` | Keyword search that also finds words present only in a template |
| Macro | `logcompact_dict_index` | `index=logcompact_dict`; change it if you use another index |
| Dashboard | `OTel Log Compact - Overview` | Gain, encoding rate, missing templates |

No setup is needed.

## Sending data

Route dictionary records to `logcompact_dict` and events to any index with
the Collector routing connector:

```yaml
connectors:
  routing:
    default_pipelines: [logs/events]
    table:
      - condition: log.attributes["logcompact.record_type"] == "dictionary"
        pipelines: [logs/dictionary]

exporters:
  splunk_hec/events:
    endpoint: https://splunk.example.test:8088/services/collector
    token: ${env:HEC_TOKEN}
    index: main
  splunk_hec/dictionary:
    endpoint: https://splunk.example.test:8088/services/collector
    token: ${env:HEC_TOKEN}
    index: logcompact_dict

service:
  pipelines:
    logs/in:
      receivers: [filelog]
      processors: [drain, logcompact]
      exporters: [routing]
    logs/events:
      receivers: [routing]
      processors: [batch]
      exporters: [splunk_hec/events]
    logs/dictionary:
      receivers: [routing]
      processors: [batch]
      exporters: [splunk_hec/dictionary]
```

The HEC token must be allowed to write to `logcompact_dict`.

## Searching

```
index=main | logcompact
index=main `logcompact_search(declined)` | logcompact | search declined
```

`logcompact` adds:

| Field | Values |
|---|---|
| `logcompact_status` | `decoded`, `escaped` (raw log that started with the marker), `not_encoded`, `missing_template` (event left unchanged), `invalid` |
| `logcompact_template_id` | Template ID of an encoded event |
| `logcompact_encoded_bytes` | Size of the stored event, in bytes |
| `logcompact_original_bytes` | Size of the original event, in bytes (empty when the template is missing or the event is invalid) |

An event whose template is not yet in the KV Store keeps its encoded `_raw`
and gets `logcompact_status=missing_template`. New templates reach the KV
Store within 5 minutes (sync schedule); run the rebuild search at any time to
repopulate the collection from the index.

## Tested

| Check | Result |
|---|---|
| Decoder unit tests (`python -m unittest discover -s tests`), with the processor's shared vectors | 7 tests OK |
| AppInspect 4.4.1, `--mode precert`, default and `cloud` tags | 0 error, 0 failure, 3 warnings ([details](docs/appinspect-results.txt)) |
| End to end with Splunk Enterprise 10.6 ([lab](https://github.com/zmour/otel-logcompact-processor/tree/main/lab)) | 100,000 events, SHA-256 of every decoded event equal to the raw copy; same result after emptying the KV Store and running the rebuild search |
| `logcompact_search(declined)`, word only in a template | 1,998 events found, same as the raw copy (6 without the macro) |
| Dashboard queries on the lab | All 5 run without error; gain panel 28.6 %, equal to the license-usage measurement |

Measured volume gain (license usage, dictionary included): 41.1 % on
application logs, 49.5 % on JSON, 29.4 % on syslog, 24.1 % on Windows Security
text, 0.0 % on high-cardinality text; details in the
[processor repository](https://github.com/zmour/otel-logcompact-processor#measured-results).

## Before you use it for security data

`_raw` stays encoded in the index until `| logcompact` runs. Anything that reads
`_raw` before that command sees the encoded text: search-time field extractions,
CIM mappings, accelerated data models and Enterprise Security correlation
searches. This has not been tested with Enterprise Security. Prefer high-volume
logs that no detection depends on, and keep detection sources unencoded.

## Notes

- Python command for Python 3.9 and 3.13 (`python.required = 3.9,3.13`). It bundles the Splunk SDK for Python 2.1.1 (Apache-2.0) in `lib/`; AppInspect warns that 3.x exists, but 3.x requires Python 3.13.
- On Splunk Cloud, create the `logcompact_dict` index from the UI if it is not created at install time.

## Build

```sh
python tools/package.py                    # dist/otel_log_compact_for_splunk-1.0.0.tgz
pip install -r tools/requirements.txt && python tools/make_icons.py   # regenerate the icons
```

`tools/` and `tests/` are not part of the package.
[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs the tests, the packaging
and AppInspect.

## License

Apache-2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
