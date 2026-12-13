# 工具

三个小程序，只需要 Python 3，不用安装别的东西，Windows、macOS、Linux 都能用。程序里的提示是英文的，可以让 AI 工具帮你解释。

| 程序 | 做什么 |
|---|---|
| `stats.py` | 把 CSV 文件里的一段时间和前一段时间对比 |
| `post.py` | 检查帖子、预览，只有你同意后才发送 |
| `run_job.py` | 用你的 AI 工具运行 `jobs/` 里的任务，并保存回答 |

## 定时任务的设置

打开 `config.json`，把 `"agent"` 设成你用的 AI 工具：

| 填写 | 工具 | 普通任务 | 需要上网的任务 |
|---|---|---|---|
| `"claude"` | Claude Code | 只能读文件 | 只能上网搜索，读不到你的文件 |
| `"codex"` | Codex | 只能读文件 | 能读文件，并用 Codex 自带的搜索，不能改文件 |
| `"grok"` | Grok Build | 只能读文件 | 只能上网搜索，读不到你的文件 |

这个工具的命令要能在终端里直接用，并且已经登录。`"claude"` 我们在 2026 年 12 月 13 日测试过；`"codex"` 和 `"grok"` 的设置按这两个工具的官方文档写成，我们还没有实测。

如果你的 AI 工具没有命令行，可以把任务的文字手动贴进对话；如果工具自带定时功能，也可以贴到那里。

## stats.py

```
python3 tools/stats.py example/data/deliveries.csv --end 2026-11-28 --sum orders delivered on_time --rate on_time/delivered --by hub shift
```

- 从你的网站、简报、网店或社交账号导出 CSV。里面要有一列日期，写成 YYYY-MM-DD。
- `--sum` 把几列加总。`--rate a/b` 用总数算百分比。`--by` 按分组拆开。
- 默认 `--days 7`。`--end` 是这段时间的最后一天。
- 空着的格子会按日期和行号列出来，绝不当成零。

## post.py

1. 把 `posts/TEMPLATE.md` 复制成新文件，比如 `posts/2026-12-20-主题.md`，写好帖子。
2. `python3 tools/post.py check posts/2026-12-20-主题.md` 检查长度、链接和没换掉的 [方括号]。
3. `python3 tools/post.py preview posts/2026-12-20-主题.md` 显示每种语言的内容和长度。
4. 自己读一遍最终文字。没问题就把 `status: draft` 改成 `status: approved`。
5. `python3 tools/post.py send posts/2026-12-20-主题.md` 显示将要发送的内容，什么也不会发出去。
6. `python3 tools/post.py send posts/2026-12-20-主题.md --real` 要你输入 `send` 之后才发送。

发送需要在 `.env` 里填 `POST_WEBHOOK_URL`：你已经在用的自动化或发帖服务给的 https 地址。它会收到 `{"network": ..., "posts": [{"language": ..., "text": ...}]}`。没有也没关系，从预览里复制文字，自己去发就行。

每次尝试都会记在 `posts/sent.csv`，同一个帖子不能发两次。如果发送后没有明确的结果，先去账号里看一眼，再决定要不要重试。
