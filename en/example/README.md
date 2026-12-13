# Practice: Qafilah Delivery

Qafilah Delivery is a made-up small delivery company in Riyadh. All people, companies and numbers here are invented for practice.

You play the operations manager. The files in this folder are filled-in versions of the blank ones, plus some data to work with.

| File | What it is |
|---|---|
| `USER.md`, `names.md`, `perspectives.md` | Filled-in examples |
| `data/deliveries.csv` | Two weeks of deliveries, 15 to 28 November 2026 |
| `meeting-transcript.md` | A rough transcript with names written wrongly |

## What the columns mean

| Column | Meaning |
|---|---|
| `date`, `hub`, `shift` | Day, delivery station, morning or evening |
| `orders` | Orders to deliver |
| `delivered` | Orders delivered |
| `on_time` | Delivered orders that arrived on time |
| `cod_due_sar` | Cash on delivery that should be collected, in riyals |
| `cod_collected_sar` | Cash on delivery recorded as collected, in riyals |

## Exercise 1: the same request, with and without context

In a new chat, say:

> Write a report on the week of 22 to 28 November 2026 from example/data/deliveries.csv. Do not read any other file.

Then start another new chat and say:

> Write the weekly report for 22 to 28 November 2026 from example/data/deliveries.csv. Use USER.md, names.md and perspectives.md in the example folder, and follow skills/weekly-report.md.

Compare the two. Which one could you send to your manager?

## Exercise 2: fix the names

> Turn example/meeting-transcript.md into meeting notes. Follow skills/meeting-notes.md and use the names in example/names.md.

When you finish, check your results with the answers folder on the project page.
