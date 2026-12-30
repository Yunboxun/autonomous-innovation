![Autonomous Innovation 自主创新](assets/cover.png)

[English](README.md) · **简体中文** · [技能说明](SKILL.md) · [方法库](references/methods.json)

# 自主创新

一套让 AI 助手从多个角度提出方案、设计对照并根据结果修正判断的 [Skill](SKILL.md)。适用于技术研究、产品设计和工程优化。内置 32 种通用方法、40 条 TRIZ 发明原理和一个只依赖 Python 标准库的路径规划工具。

> 一个好起点是问「什么观测会让我放弃这个方案？」。本技能要求每个候选方案都给出能检验它的证据，并区分推测、模拟和实测。

## 安装与使用

克隆仓库后，把完整的 `autonomous-innovation` 目录放到客户端支持的技能目录中。保留目录名和内部结构，避免覆盖已有的本地修改。

```sh
git clone https://github.com/Yunboxun/autonomous-innovation.git
cd autonomous-innovation
```

使用支持 [Agent Skills](https://agentskills.io/specification) 的客户端时，按客户端的方式加载此技能。也可以在能读取文件的助手中打开仓库，直接让它按 [SKILL.md](SKILL.md) 执行并用中文回答。无需 Python 也能直接查阅方法库。

> 使用 autonomous-innovation，研究如何降低大模型输出每个 token 的平均耗时 TPOT。在模型质量和硬件预算不变的条件下，比较三种机制。先给能区分瓶颈的最小实验，不修改服务配置。

## 从问题到实验

假设只知道生成变慢，暂时没有测量记录。以下是示例研究计划，所有候选都待验证。

| 假说与方法 | 先做的对照 | 什么结果会降低该方向的优先级 |
| --- | --- | --- |
| M15 尺度变换。历史上下文读取拖慢解码 | 同一并发与输出长度下改变输入长度，记录 TPOT 和注意力耗时 | 长短输入的注意力耗时和 TPOT 差异都在测量波动内 |
| M23 异常分析。长请求到达干扰了正在解码的请求 | 比较稳定解码与混合负载，核对输出停顿和预填充的时间线 | 异常间隔与预填充没有稳定关联 |
| T23 反馈。固定投机长度带来过多无效验证 | 仅在已启用投机解码的服务上，对比固定长度和按近期接受率调节长度 | 接受率改善，但每个有效 token 的总耗时没有降低 |

固定模型、硬件、精度、采样与计时边界，每次只改一个因素。按请求计算 `TPOT = (最后一个输出时间 - 首个输出时间) / (输出 token 数 - 1)`，只纳入输出数至少为 2 的请求。比较 P50、P95，同时检查首个 token 延迟、吞吐和任务质量。如果流式接口合并输出块，不能用块数代替 token 数。

## 单独运行规划工具

在仓库根目录使用 Python 3.9 或更高版本。加上 `--lang zh` 或 `--lang en` 选择输出语言。英文标签默认返回英文，未指定标签时保留原来的中文输出。脚本离线运行，仅输出方法、操作提示和历史计数。助手负责将方法用于实际问题，实验须另行授权。

```sh
# 按目标推荐，前三个位置尽可能覆盖不同机制
python3 scripts/explore.py --pool M01 M15 M17 M23 M26 M31 T05 T10 T15 T23 --tags 效率 资源 可靠性 --budget 6

# 以尺度变换为前缀，在同一问题上选择后续方法
python3 scripts/explore.py --prefix M15 --pool M17 M31 T05 T15 --tags 效率 资源 --budget 2

# 按顺序列出三个方法的两两排列，首批展示 3 条
python3 scripts/explore.py --all --pool M01 M15 M31 --steps 2 --limit 3

# 保持池和步数不变，读取第二页并输出 JSON
python3 scripts/explore.py --all --pool M01 M15 M31 --steps 2 --limit 3 --offset 3 --format json
```

- **推荐**　可选任意目标标签（效率、成本、冲突、可靠性、发现、体验、结构、资源）。指定后每条路径的新增步骤合计至少匹配一个。候选不足就少推荐。`--budget` 默认 8，上限 72。每第四个位置优先探索未验证的路径。用 `--seed` 固定平局顺序。
- **遍历**　`--all` 保持方法库或指定池的顺序，标签只作提示。页大小默认 72。全库追加 1、2、3 步分别有 72、5,112、357,840 条无重复编号的有序路径。路径包含前缀时总长仍不超过 3，三步推荐请先固定第一步。分页只列候选。
- **JSON**　`total` 是筛选前的路径空间大小，`paths` 是本次结果，通过 `ids` 在 `methods` 中查阅动作。`next_offset` 是下一页起点，末页和推荐模式返回 `null`。
- **反馈**　仅在明确允许时读取外部 JSONL。参阅[记录约定与排序规则](references/feedback.txt)。不要将真实实验记录放在公开仓库。脚本不保存记录，不训练模型，匹配分数不能代表成功概率。

## 维护

[通用方法](references/methods.json) · [TRIZ 原理](references/triz.json) · [规划脚本](scripts/explore.py) · [回归测试](tests/test_explore.py)

```sh
python3 -B -m unittest discover -s tests -v
```

TRIZ 的原理编号与含义可对照 [TRIZ 40 原理表](https://www.triz40.com/aff_Principles_TRIZ.php)。方法的中文操作提示和用于分散探索的七类分组为本项目的实现。
