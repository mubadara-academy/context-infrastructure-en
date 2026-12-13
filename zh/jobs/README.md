# 定时任务

这里每个文件都是一段可以自动运行的要求，比如每天晚上跑一次。`tools/run_job.py` 把它交给你的 AI 工具，并把回答存到 `notes/jobs/<任务名>/<日期>.md`。任务运行时 AI 只能读，不能修改、发送或删除任何东西。

| 任务 | 多久一次 | 做什么 | 要不要上网 |
|---|---|---|---|
| `daily-review.md` | 每天 | 总结今天完成了什么、定了什么、还剩什么 | 不用 |
| `weekly-rules.md` | 每周 | 提出最多三条长期规则，等你同意 | 不用 |
| `workspace-check.md` | 每周 | 找出缺失的文件、没填的模板、互相矛盾的规则 | 不用 |
| `news-brief.md` | 每天 | 按你的主题找最多五条新闻，附来源 | 要 |
| `newsletter-draft.md` | 每周 | 把一周的新闻写成给读者的简报草稿 | 不用 |

用 `news-brief.md` 和 `newsletter-draft.md` 之前，先把 [方括号] 里的内容换成你自己的。

## 先手动跑一次

```
python3 tools/run_job.py daily-review --dry-run
python3 tools/run_job.py daily-review
```

## 按时间表自动运行

手动跑通之后再做。对你的 AI 工具说：

> 把 `tools/run_job.py daily-review` 设成在这台电脑上每天 18:00 运行。用 python3 和我的 AI 工具的完整路径。先把要添加的内容原样给我看，等我同意。

- 到时间时电脑要开着、没有睡眠。
- 每次运行都会用掉你的 AI 套餐额度或费用。
- `python3 tools/run_job.py --status` 显示每个任务上一次成功是什么时候，失败或超时没跑的会标出来。
- 要停掉时，让 AI 工具删除同一条设置。

## 采纳每周建议

打开 `notes/jobs/weekly-rules/` 里最新的文件，在同意的方框里写上 x，变成 `- [x]`，然后说：

> 把 notes/jobs/weekly-rules/<日期>.md 里打勾的建议改进去。每处改动保存前先给我看。

## 增加任务

复制一个文件改文字即可。两条 `---` 之间是设置：`every_days` 表示多少天运行一次，`web: yes` 表示可以上网搜索。
