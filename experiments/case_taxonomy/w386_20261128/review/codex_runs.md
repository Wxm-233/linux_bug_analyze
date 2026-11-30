# Codex 盲审的三次调用（gpt-6.1-sol max，新会话）

| 次 | 提示 | 结果 |
|---|---|---|
| 1 | 把提示正文当成 `-Prompt` 传入（脚本要的是文件路径） | 脚本报错，**没有调用模型**；日志 `call_run1.log` |
| 2 | `codex_prompt.md` | 有回答，但 Codex 在回答末尾自己声明“本次误读了已有判定文件，不能计作独立盲审”（脚本的工作目录固定是仓库，它读到了 `review/claude_verdicts.json`）。回答存为 `codex_answers_run2_not_independent.md`，**不计作盲审** |
| 3 | `codex_prompt_run2.md`：加一句“不读仓库里任何文件”；运行期间把我的判定和修订 1 临时移出仓库（移回后 SHA 核对通过） | 被 OpenAI 的内容过滤拦下（“flagged for possible cybersecurity risk”），没有回答；日志里看到它仍去读了 i386 的 `.config`。`call_run3.log` |

没有第 4 次：去掉回归簇后，4 个新簇都属于 `ioremap` 一个接口族，不论 Codex 怎么判，都达不到 G4“至少 2 个接口族”的扩大条件，结论不受影响。额度 69%。
