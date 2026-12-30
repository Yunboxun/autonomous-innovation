"""Plan research paths using goals and prior evidence. Runs offline and reads history only."""
import argparse
import json
import math
import random
from collections import Counter, defaultdict
from itertools import islice, permutations
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[1] / "references"
TAGS = "效率 成本 冲突 可靠性 发现 体验 结构 资源".split()

EN_TAGS = dict(zip(TAGS, (
    "efficiency", "cost", "tradeoff", "reliability",
    "discovery", "experience", "structure", "resources",
)))
TAG_ALIASES = {en: zh for zh, en in EN_TAGS.items()}
EN_FAMILIES = {
    "建模与假设": "Models and assumptions",
    "类比与反转": "Analogy and reversal",
    "结构与接口": "Structure and interfaces",
    "资源与替代": "Resources and substitution",
    "时空与调节": "Time, space and control",
    "观测与验证": "Observation and testing",
    "材料与环境": "Materials and environment",
}

# Diversify early choices by the primary mechanism behind each method.
FAMILIES = {
    "建模与假设": "M01 M09 M10 M11 M15 M19 M22 M26 M27",
    "类比与反转": "M02 M03 M04 M12 M21 T13 T22",
    "结构与接口": "M05 M06 M18 M25 M29 T01 T04 T05 T06 T07 T14 T17 T24 T40",
    "资源与替代": "M07 M08 M17 T02 T03 T08 T12 T25 T27 T28 T33 T34",
    "时空与调节": "M13 M14 M16 M20 M24 T09 T10 T11 T15 T16 T18 T19 T20 T21 T23 T35",
    "观测与验证": "M23 M28 M30 M31 M32 T26 T32",
    "材料与环境": "T29 T30 T31 T36 T37 T38 T39",
}


def catalog():
    family = {}
    for name, codes in FAMILIES.items():
        for code in codes.split():
            if code in family:
                raise ValueError(f"{code} appears in multiple families")
            family[code] = name
    methods = {}
    for filename, group, size in (("methods", "M", 32), ("triz", "T", 40)):
        items = json.loads((LIBRARY / (filename + ".json")).read_text(encoding="utf-8"))
        if [m["id"] for m in items] != [f"{group}{n:02}" for n in range(1, size + 1)]:
            raise ValueError(f"{filename} has missing or unordered method IDs")
        for m in items:
            if (not all(isinstance(m[k], str) and m[k].strip() for k in ("name", "action"))
                    or not isinstance(m["tags"], list) or not m["tags"]
                    or set(m["tags"]).difference(TAGS)
                    or len(m["tags"]) != len(set(m["tags"]))):
                raise ValueError(f'{m["id"]} has invalid metadata')
            methods[m["id"]] = {**m, "family": family[m["id"]]}
    if set(family) != set(methods):
        raise ValueError("Family assignments and catalog IDs differ")
    return methods


def valid_path(ids, methods):
    return (isinstance(ids, list) and 1 <= len(ids) <= 3
            and all(isinstance(i, str) and i in methods for i in ids)
            and len(set(ids)) == len(ids))


def read_history(filename, context, methods):
    """Count independent cases per ordered path in one comparable context."""
    stats = defaultdict(Counter)
    seen = set()
    if filename is None:
        return stats
    with filename.open(encoding="utf-8") as source:
        for n, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                raise ValueError(f"Invalid JSON on history line {n}") from None
            if (not isinstance(entry, dict)
                    or not valid_path(entry.get("path"), methods)
                    or not all(isinstance(entry.get(k), str) and entry[k].strip()
                               for k in ("case", "context", "evidence"))
                    or entry.get("outcome") not in ("pass", "fail", "inconclusive")):
                raise ValueError(f"Invalid fields, path, evidence or outcome on history line {n}")
            path = tuple(entry["path"])
            key = (entry["context"], entry["case"], path)
            if key in seen:
                raise ValueError(f"Duplicate case and path on history line {n}")
            seen.add(key)
            if context == entry["context"] and entry["outcome"] != "inconclusive":
                stats[path][entry["outcome"]] += 1
    return stats


def ranked(paths, methods, args):
    """Rank by relevance and evidence, reserving every fourth pick for exploration."""
    rng = random.Random(args.seed)
    pool = []
    for row in paths:
        if args.tags and not row["matched_tags"]:
            continue
        added = row["ids"][len(args.prefix):]
        families = {methods[i]["family"] for i in added}
        ok, bad = row["history"]["pass"], row["history"]["fail"]
        score = len(row["matched_tags"]) + (ok - bad) / (ok + bad + 2)
        pool.append((families, added, score, ok + bad, rng.random(), row))

    seen, uses = set(), Counter()
    for rank in range(1, min(args.budget, len(pool)) + 1):
        explore = rank % 4 == 0

        def priority(candidate):
            families, ids, score, trials, tie, _ = candidate
            new = len(families - seen)
            overlap = sum(uses[i] for i in ids)
            if explore:
                return (not trials, new, -overlap, score, tie)
            return (rank <= 3 and new > 0, score, new, -overlap, tie)

        best = max(range(len(pool)), key=lambda index: priority(pool[index]))
        families, ids, _, _, _, row = pool.pop(best)
        seen.update(families)
        uses.update(ids)
        row["kind"] = "探索" if explore else "匹配"
        yield row


def plan(args, methods, stats):
    prefix = tuple(args.prefix)
    pool = [i for i in (args.pool or methods) if i not in prefix]
    if len(pool) < args.steps:
        raise ValueError("Expand the pool or reduce the number of steps")
    total = math.perm(len(pool), args.steps)
    tails = permutations(pool, args.steps)
    offset = args.offset or 0
    resume = None
    if args.all:
        if offset >= total:
            raise ValueError(f"--offset must be below {total}")
        end = min(total, offset + (args.limit or 72))
        tails = islice(tails, offset, end)
        resume = end if end < total else None

    def describe(tail):
        ids = prefix + tail
        tags = set().union(*(methods[i]["tags"] for i in tail))
        counts = stats.get(ids, {})
        return {
            "ids": list(ids),
            "kind": "遍历",
            "matched_tags": [tag for tag in TAGS if tag in args.tags and tag in tags],
            "history": {k: counts.get(k, 0) for k in ("pass", "fail")},
        }

    rows = map(describe, tails)
    paths = list(rows if args.all else ranked(rows, methods, args))
    selected = dict.fromkeys(i for row in paths for i in row["ids"])
    return {
        "mode": "all" if args.all else "ranked",
        "total": total, "offset": offset, "next_offset": resume,
        "paths": paths, "methods": {i: methods[i] for i in selected},
    }


def english_output(result):
    """Localize after selection so language never changes scoring or page order."""
    titles = {"匹配": "match", "探索": "explore", "遍历": "enumerate"}
    for row in result["paths"]:
        row["kind"] = titles[row["kind"]]
        row["matched_tags"] = [EN_TAGS[t] for t in row["matched_tags"]]
    for prefix, filename in (("M", "methods.en.json"), ("T", "triz.en.json")):
        selected = [i for i in result["methods"] if i.startswith(prefix)]
        if not selected:
            continue
        words = json.loads((LIBRARY / filename).read_text(encoding="utf-8"))
        for i in selected:
            method = result["methods"][i]
            method.update(name=words[i]["name"], action=words[i]["action"],
                          family=EN_FAMILIES[method["family"]],
                          tags=[EN_TAGS[t] for t in method["tags"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lang", choices=("en", "zh"), help="Output language (English tags select en, otherwise zh)")
    parser.add_argument("--tags", nargs="+", choices=[*TAG_ALIASES, *TAGS], default=[],
                        metavar="TAG", help="Match any tag in English or Chinese. " + ", ".join(TAG_ALIASES))
    parser.add_argument("--pool", nargs="+", help="Restrict new steps to these method IDs")
    parser.add_argument("--prefix", nargs="+", default=[], help="Keep these IDs as the first steps")
    parser.add_argument("--steps", type=int, choices=(1, 2, 3), default=1, help="Number of steps to append")
    limit = parser.add_mutually_exclusive_group()
    limit.add_argument("--budget", type=int, default=8, help="Max suggestions (default 8, up to 72)")
    limit.add_argument("--all", action="store_true", help="Enumerate in pool order, using tags only as annotations")
    parser.add_argument("--offset", type=int, help="Zero-based start for --all")
    parser.add_argument("--limit", type=int, help="Page size for --all (default and maximum 72)")
    parser.add_argument("--seed", type=int, default=42, help="Seed for breaking ties")
    parser.add_argument("--history", type=Path, help="Verified history in JSONL")
    parser.add_argument("--context", help="Count outcomes only from this exact context")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    if args.lang is None:
        args.lang = "en" if any(t in TAG_ALIASES for t in args.tags) else "zh"
    args.tags = [TAG_ALIASES.get(t, t) for t in args.tags]
    if args.steps == 3 and not args.all:
        parser.error("For three steps, use --all or fix step one with --prefix and append two")
    if not args.all and (args.limit is not None or args.offset is not None):
        parser.error("--offset and --limit require --all")
    if args.offset is not None and args.offset < 0:
        parser.error("--offset must be nonnegative")
    if not 1 <= args.budget <= 72 or (args.limit is not None and not 1 <= args.limit <= 72):
        parser.error("--budget and --limit must be in 1..72")
    if ((args.history is None) != (args.context is None)
            or (args.context is not None and not args.context.strip())):
        parser.error("Use --history with a nonempty --context")
    try:
        methods = catalog()
        if args.pool and (set(args.pool).difference(methods)
                          or len(set(args.pool)) != len(args.pool)):
            raise ValueError("Unknown or duplicate method in --pool")
        if args.prefix and (not valid_path(args.prefix, methods)
                            or len(args.prefix) + args.steps > 3):
            raise ValueError("Use distinct, known prefix IDs and at most three steps in total")
        stats = read_history(args.history, args.context, methods)
        result = plan(args, methods, stats)
        if args.lang == "en":
            english_output(result)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.error(str(error))

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False))
        return
    en = args.lang == "en"
    if not result["paths"]:
        print("No matches. Expand --pool or adjust --tags." if en else
              "没有命中目标的新增步骤，请扩大 --pool 或调整 --tags。")
        return
    for row in result["paths"]:
        c = row["history"]
        tags = (", " if en else "、").join(row["matched_tags"]) or "—"
        summary = (f'Pass {c["pass"]} Fail {c["fail"]} | Tags {tags}' if en else
                   f'历史通过 {c["pass"]} 未通过 {c["fail"]} | 命中 {tags}')
        print(f'{" → ".join(row["ids"])} | {row["kind"]} | {summary}')
    if args.all:
        start = result["offset"]
        label = "Showing" if en else "本页"
        print(f'{label} {start + 1}–{start + len(result["paths"])} / {result["total"]}')
        if result["next_offset"] is not None:
            hint = "Continue with" if en else "其余参数不变，下一页用"
            print(f'{hint} --offset {result["next_offset"]}')
    print("Actions to try (unverified)" if en else "操作提示（候选路径尚待执行）")
    for i, m in result["methods"].items():
        print(f'{i} {m["name"]} · {m["family"]} · {m["action"]}')


if __name__ == "__main__":
    main()
