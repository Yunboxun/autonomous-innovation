![Autonomous Innovation — an agent skill with 72 methods. Turn a hunch into a testable hypothesis.](assets/cover.png)

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> &nbsp; · &nbsp;
  <a href="#worked-example">Worked example</a> &nbsp; · &nbsp;
  <a href="#method-library">Method library</a> &nbsp; · &nbsp;
  <a href="SKILL.md">Skill instructions</a> &nbsp; · &nbsp;
  <a href="README.zh-CN.md">简体中文</a>
</p>

**Autonomous Innovation** helps an AI agent compare competing explanations, design a small experiment, and tell you what evidence would change its recommendation.

Start with a question like *“Why do short chats stall when someone submits a long prompt?”* Get a test plan that separates the cost of a long context from the cost of sharing a busy server.

## Quick start

Clone the repository into a directory named `autonomous-innovation`.

```sh
git clone https://github.com/Yunboxun/autonomous-innovation.git
cd autonomous-innovation
```

**With an [Agent Skills](https://agentskills.io/specification) client**, place the whole folder in a skill directory your client supports. Keep [SKILL.md](SKILL.md), [references/](references/) and [scripts/](scripts/) together. Skill discovery and invocation vary by client.

**With a file-reading assistant**, open the cloned folder and paste this prompt. The assistant can work directly from the method cards without running Python.

```text
Read SKILL.md and use autonomous-innovation.
Short chats stall when a long prompt arrives. We have a fixed GPU budget
and cannot change the model. Compare two possible causes, then design
one experiment that could distinguish them. Plan only.
```

**In a terminal**, use the optional offline planner with Python 3.9+ and the standard library.

```sh
python3 scripts/explore.py --lang en --pool M15 M23 M26 T05 T23 --tags efficiency reliability --budget 3
```

The planner returns method IDs and actions. The agent applies them to the question. Run experiments only with permission.

## Worked example

**The decision** &nbsp; Should we change how the server schedules incoming prompts or investigate the cost of reading a long context?

First, separate two lengths that are easy to confuse. One belongs to the chat we measure. The other belongs to a new request arriving while that chat is generating tokens.

| Method | Change one thing | Evidence that would shift the decision |
| --- | --- | --- |
| **M15** · Scaling analysis | Vary the measured chat’s context length on an otherwise idle server. | If token intervals rise with context length even in isolation, profile attention and cache traffic. |
| **M23** · Anomaly analysis | Keep the measured chat fixed. Introduce a long prompt at a known time. | If stalls cluster around the new prompt’s prefill, investigate how the scheduler shares compute. |
| **M26** · Competing hypotheses | Cross short and long contexts with and without a new arrival. | If both matter, measure how much the arrival penalty changes with context length before choosing a fix. |

**First experiment** &nbsp; Repeat the four conditions in randomized order. Fix the model, hardware, sampling settings and output length. Record the longest gap between tokens for each chat alongside average time per output token (TPOT). Check that the client streams individual tokens before interpreting the gaps.

**What would change the recommendation?** If the server shows smooth token timing while the client stalls, inspect buffering before changing the model. This is an illustrative test plan. No speedup has been measured.

## Method library

| Collection | Methods | A question to ask |
| --- | ---: | --- |
| [Scientific and design methods](references/methods.en.json) | 32 | **M11** · Which assumption could we change to make two explanations predict different outcomes? |
| [TRIZ inventive principles](references/triz.en.json) | 40 | **T10** · Which work can move earlier, and how much of it might go unused? |

The planner groups the cards into seven families to encourage different approaches. You can chain methods by feeding the result of one into the next. For example, use **M15** to find the load at which a slowdown begins, then **M30** to look for a case that breaks that pattern.

## Planner reference

<details>
<summary><strong>Rank candidates, extend a path, or enumerate combinations</strong></summary>

```sh
# Find a few ways to reduce cost without sacrificing reliability
python3 scripts/explore.py --tags cost reliability --budget 4

# Keep M15 as the first step and rank two possible continuations
python3 scripts/explore.py --lang en --prefix M15 --pool M30 M23 --budget 2

# Enumerate ordered pairs in pages and produce machine-readable output
python3 scripts/explore.py --lang en --all --pool M15 M23 M30 --steps 2 --limit 3 --format json
```

| Option | Behavior |
| --- | --- |
| `--lang en` or `--lang zh` | Select English or Chinese output. English tags select English automatically. Untagged calls keep the original Chinese default. |
| `--tags` | Choose from `efficiency`, `cost`, `tradeoff`, `reliability`, `discovery`, `experience`, `structure`, `resources`. A ranked path must match at least one requested tag in its new steps. |
| `--pool` and `--prefix` | Restrict future choices and keep an ordered starting sequence. A method can appear only once per path. |
| `--budget` and `--seed` | Rank up to 72 paths. Defaults are 8 suggestions and seed 42. Every fourth pick favors paths without conclusive outcomes. |
| `--all` | Enumerate in catalog or pool order. Tags annotate the result without filtering it. |
| `--steps` | Append one or two steps when ranking, up to three when enumerating. Maximum total length is three. |
| `--limit` and `--offset` | Read up to 72 paths per page. Resume with the returned `next_offset` and the same pool, order, prefix and step count. |

A full three-step traversal contains **357,840** ordered paths. In JSON, `total` counts the space before filtering, `paths` holds this batch, and `methods` maps IDs to cards. A null `next_offset` marks the final page or a ranked result. Enumerating paths does not test them.

</details>

<details>
<summary><strong>Reuse evidence and run the tests</strong></summary>

[Feedback records](references/feedback.en.txt) are optional. Keep private history outside the repository. The planner reads user-approved JSONL and counts outcomes for the same context and ordered path. It never updates model weights or writes history.

```sh
python3 -B -m unittest discover -s tests -v
```

</details>

The TRIZ cards follow the numbering of the [40 inventive principles](https://www.triz40.com/aff_Principles_TRIZ.php). The action prompts and seven families are specific to this project.
