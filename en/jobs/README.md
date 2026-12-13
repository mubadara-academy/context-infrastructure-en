# Scheduled jobs

Each file here is a request that can run on its own, for example every evening. `tools/run_job.py` sends it to your AI tool and saves the answer in `notes/jobs/<job>/<date>.md`. The AI can only read during a job. It cannot change, send or delete anything.

| Job | How often | What it does | Uses the web |
|---|---|---|---|
| `daily-review.md` | Every day | Sums up what was finished, decided and left open today | No |
| `weekly-rules.md` | Every week | Suggests up to three lasting rules, for you to approve | No |
| `workspace-check.md` | Every week | Finds missing files, blank templates and conflicting rules | No |
| `news-brief.md` | Every day | Finds up to five news items on your topics, with sources | Yes |
| `newsletter-draft.md` | Every week | Turns the week's news into a draft for your readers | No |

Before you use `news-brief.md` and `newsletter-draft.md`, replace the text in [brackets].

## Try a job once

```
python3 tools/run_job.py daily-review --dry-run
python3 tools/run_job.py daily-review
```

## Run it on a timetable

Do it after the job works by hand. Ask your AI tool:

> Set up `tools/run_job.py daily-review` to run every day at 18:00 on this computer. Use the full path of python3 and of my AI tool. Show me exactly what you will add, and wait for my yes.

- The computer must be on and awake at that time.
- Each run uses your AI plan or credit.
- `python3 tools/run_job.py --status` shows when each job last worked. A job that failed or is late is marked.
- To stop, ask your AI tool to remove the same entry.

## Accept a weekly suggestion

Open the newest file in `notes/jobs/weekly-rules/`, put an x in the boxes you agree with, like `- [x]`, then ask:

> Apply the ticked suggestions in notes/jobs/weekly-rules/<date>.md. Show me each change before you save it.

## Add a job

Copy one of these files and change the text. The lines between the two `---` lines are settings: `every_days` says how often it should run, and `web: yes` lets it search the web.
