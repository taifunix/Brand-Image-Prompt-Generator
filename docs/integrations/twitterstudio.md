# TwitterStudio Integration Contract

## MVP

The file adapters simulate the future database boundary:

| Future production field | MVP equivalent |
| --- | --- |
| `final_post` | `input/post.txt` |
| `global_brand_id` | `--brand` |
| optional project identifier | `--project` |
| Decision Card field | `output/decision-card.md` |
| run/audit records | `runs/<run_id>/` |

## Production direction

`MySQLPostSource` will read the approved `final_post` and identifiers. A
`MySQLDecisionSink` will store the validated Decision Card and run metadata.
The existing n8n workflow may append the Decision Card field to the message it
sends to the Telegram operator. It remains responsible for all transport and
publication behavior.

No database credentials, schema names, hostnames, or SQL queries are committed
until the TwitterStudio database contract is intentionally supplied.
