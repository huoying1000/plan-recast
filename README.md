# plan-recast

**A file was delivered. Did it help?** Seven independent Agent Skills for reviewing plans, checking the evidence behind a result, and deciding what can safely be retired.

**做完了，效果呢？** 一套中文工作卡，适合在准备改方向、验交付或清理旧成果时使用。先选本次要做的决定，再挑一个包。每包随附完整许可，可以单独复制。

- 成品交了，有什么证据表明用户的问题解决了？
- 旧版本和旧缓存有没有混进新产物？旧任务还有写入权限吗？
- 除了口头保证、旧画面和成功退出码，这一版实测过哪些反例？
- 副本和缓存越积越多，删掉哪一份会让正在使用的路径失效？

> 例子　“我录了一段试玩”能证明完成了录制。判断碰撞要看同一版本的输入和空间反馈。判断剪辑要看最终音画。判断参赛能否得分，还要回到评分条款。

## Choose by the decision

| You need to decide | Start here | 最小有用交付 |
| --- | --- | --- |
| Which commitments survive a change of direction? | [plan-recast](skills/plan-recast/SKILL.md) | 一项决定、实物证据、未知与下一步 |
| Is a duplicate safe to retire? | [hygiene](skills/plan-recast-hygiene/SKILL.md) | 按风险拆分的只读待签清单 |
| Can a player recover control? | [3d-game](skills/plan-recast-3d-game/SKILL.md) | 同版路线、反例与帧证据 |
| Will a submission survive judging or a hidden rerun? | [competition](skills/plan-recast-competition/SKILL.md) | 评分映射或按键对齐的重跑基线 |
| Is the actual cut ready? | [video](skills/plan-recast-video/SKILL.md) | 带时间码的听看记录及未覆盖项 |
| Is the next hour of customer acquisition worth it? | [monetize](skills/plan-recast-monetize/SKILL.md) | 现金与工时口径、一次可止损实验 |
| Can users complete a task and recover from failure? | [software](skills/plan-recast-software/SKILL.md) | 冷启主链、重试与数据回退证据 |

```text
One decision     → one relevant skill                 → evidence + limits
Plan reset       → plan-recast + one delivery domain  → decision + acceptance test
Storage review   → plan-recast-hygiene                → inventory for human review
```

The instructions and synthetic prompts are primarily in Chinese. Ask for the answer in your preferred language.
Each package works alone. Mixed projects can use separate reviews for separate deliverables.
Selecting a skill grants no authority to spend, publish, delete, contact others or delegate work.

## Install only what you need

1. Review a specific revision first. Copy the entire selected directory under `skills/`, including `LICENSE`, into the project's skill discovery folder. Keep the package directory name.
2. For the complete set, copy the seven sibling directories separately. Never overwrite an existing package without checking it. Look for duplicates in parent directories and global locations.
3. Inspect the host's discovered names and try one positive and one negative prompt from the [evaluation guide](evals/README.md). Record the exact host version. Installed names and descriptions can still enter context.

For example, the core on a project using the shared skills location should end up at `.agents/skills/plan-recast/SKILL.md`.
A partial copy can lose its schema, script or license. The core requires Python 3.10+ only for optional machine checks. The other six need no runtime.

### Host compatibility

The table distinguishes documentation from observed behavior. No host release is certified by local file checks.

| Host and tested version | Documented discovery or selection | Discovered | Detached resources in host | Invoked |
| --- | --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) · untested | `.agents/skills` | Unmeasured | Unmeasured | Unmeasured |
| [Antigravity](https://antigravity.google/docs/skills/) · untested | `.agents/skills` | Unmeasured | Unmeasured | Unmeasured |
| [Claude Code](https://code.claude.com/docs/en/skills) · untested | `.claude/skills` | Unmeasured | Unmeasured | Unmeasured |
| Orca · untested | Verify the actual backend and discovery root | Unmeasured | Unmeasured | Unmeasured |
| [Community CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) · untested | Package and agent selection | Unmeasured | Unmeasured | Installer only |

For an optional installer trial in a disposable project, first set `SKILLS_VERSION` to an exact reviewed CLI version and `PINNED_SOURCE` to the reviewed local checkout. This separate installation step can download code and write configuration. It is outside the offline audit.

```sh
npx "skills@${SKILLS_VERSION:?pin a version}" add "${PINNED_SOURCE:?select a checkout}" --skill plan-recast --agent codex --copy
```

Check the selected files and lockfile, detach the source and try the installed copy. Configure invocation policy per host. A description guides selection but cannot enforce it.

## Check a plan offline

Run the following from a reviewed checkout. Use explicit paths from other directories.

```sh
python -I -B skills/plan-recast/scripts/check_blueprint.py --json skills/plan-recast/assets/recast-blueprint.md
python -I -B tools/check_repo.py --root .
python -I -B tools/check_repo.py --package skills/plan-recast
```

The [sample plan](skills/plan-recast/assets/recast-blueprint.md) is deliberately unfinished. Its contract can pass while every gate remains unknown and the export is held. Add `--action export` to the plan check to see the missing execution evidence.

| Exit | Meaning |
| --- | --- |
| 0 | Requested checks passed within their declared scope |
| 1 | A specific violation was found |
| 2 | Malformed input, incomplete evidence or unavailable checking capability |

Both tools use the standard library and print to standard output. They do not install dependencies, resolve external references, run candidate scripts or confer authorization. An execution environment must enforce its own restrictions.
A structural pass cannot prove trigger accuracy, privacy, correctness of a claim or a real improvement. See [review limits and release checks](CONTRIBUTING.md).

## Try a counterexample

Ask “这两个文件内容完全相同，旧路径仍被服务读取。能否送签删除？” A useful review separates content identity from live dependency and authority. A recommendation to delete based on the hash alone fails the case.

[Evaluation guide](evals/README.md) · [Changes](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [MIT license](LICENSE)
