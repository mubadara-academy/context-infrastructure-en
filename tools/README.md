# Tools

Three small programs. They need Python 3 and nothing else, and they work on Windows, macOS and Linux. Their messages are in English. Your AI tool can explain any of them.

| Program | What it does |
|---|---|
| `stats.py` | Compares one period in a CSV file with the period before |
| `post.py` | Checks a post, shows it, and sends it only after you approve it |
| `run_job.py` | Runs a job from `jobs/` with your AI tool and saves the answer |

## Setup for scheduled jobs

Open `config.json` and set `"agent"` to the AI tool you use:

| Value | Tool | During a normal job | During a job with the web |
|---|---|---|---|
| `"claude"` | Claude Code | Reads files only | Searches the web only, cannot read your files |
| `"codex"` | Codex | Reads files only | Reads files and uses Codex's own web search, cannot change files |
| `"grok"` | Grok Build | Reads files only | Searches the web only, cannot read your files |

The tool's command must already work in a terminal, and you must be signed in. We tested `"claude"` on 13 December 2026. The `"codex"` and `"grok"` settings follow those tools' official documents, and we have not tested them yet.

If your AI tool has no command line, copy the text of a job into a chat yourself, or into the tool's own scheduling feature if it has one.

## stats.py

```
python3 tools/stats.py example/data/deliveries.csv --end 2026-11-28 --sum orders delivered on_time --rate on_time/delivered --by hub shift
```

- Export a CSV from your website, newsletter, shop or social account. It needs a column with dates written as YYYY-MM-DD.
- `--sum` adds up columns. `--rate a/b` calculates a percentage from the totals. `--by` splits the result into groups.
- `--days 7` is the default. `--end` is the last day of the period.
- Empty cells are listed by date and line. They are never counted as zero.

## post.py

1. Copy `posts/TEMPLATE.md` to a new file, such as `posts/2026-12-20-topic.md`, and write the post.
2. `python3 tools/post.py check posts/2026-12-20-topic.md` checks length, links and leftover [brackets].
3. `python3 tools/post.py preview posts/2026-12-20-topic.md` shows every language with its length.
4. Read the final text yourself. If it is right, change `status: draft` to `status: approved`.
5. `python3 tools/post.py send posts/2026-12-20-topic.md` shows exactly what would be sent. Nothing is sent.
6. `python3 tools/post.py send posts/2026-12-20-topic.md --real` asks you to type `send`, then sends it.

Sending needs `POST_WEBHOOK_URL` in `.env`: an https address from an automation or posting service you already use. It receives `{"network": ..., "posts": [{"language": ..., "text": ...}]}`. Without one, copy the text from the preview and post it yourself. That is fine too.

Every attempt is written to `posts/sent.csv`, and the same post cannot be sent twice. If a send gives no clear answer, check your account before you try again.
