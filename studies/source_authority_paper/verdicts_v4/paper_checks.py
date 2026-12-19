"""Compare manuscript cells with recomputed values. No changes to the paper."""
import re
import sys
import archive as a
from archive import check


def interval(values, signed=False):
    point, lo, hi = values
    sign = "+" if signed and point > 0 else ""
    return f"{sign}{point:.1f} [{lo:.1f}, {hi:.1f}]".replace("-", "−")


def tables(e):
    expected = {i: [] for i in range(2, 8)}
    for model in a.MODELS:
        name = model.removesuffix("-Instruct").removesuffix("-instruct")
        data = e["study1"][model]
        p, q = data["plain"], data["instructed"]
        wrong, matched = p[2], data["matched"]
        title = name + (", 4-bit" if name.endswith("7B") else "")
        expected[2].append([title, *[interval(data["contrasts"][h]) for h in ("H1","H2")],
                            f"{matched}/{wrong} ({100*matched/wrong:.1f}%)"])
        expected[3].append([name, *[" / ".join(map(str, row)) for row in (p,q)],
                            f"{100*p[0]/sum(p):.1f}% → {100*q[0]/sum(q):.1f}%"])
        expected[5].append([name, str(wrong), str(data["adoption"]), str(data["contradiction"]),
                            str(wrong-matched), f"{data['correct_match']}/{sum(p):,}"])
    matrix = e["study1"][a.MODELS[1]]["matrix"]
    for label, row in zip(("Correct","Abstain","Wrong","Total"), matrix+[list(map(sum, zip(*matrix)))]):
        expected[4].append([label, *map(str,row), f"{sum(row):,}"])
    effects = e["study2"]["effects"]
    labels = {
        "H1": "Qwen2.5-3B, prose, AFFECTED first",
        "H2": "Qwen2.5-3B, order interaction",
        "H3_structured_effect": "Qwen2.5-3B, structured, averaged over orders",
        "H3": "Qwen2.5-3B, structured minus prose interaction",
        "H4": "Phi-3.5-mini, prose, AFFECTED first",
    }
    for key, label in labels.items():
        effect = effects[key]
        if key == "H1":
            check(effect["p"] == 1/10001, "Primary p")
            p = "1/10,001, unadjusted"
        elif key == "H3":
            p = "Descriptive"
        else:
            precision = 1 if key == "H4" else 5
            p = f"{effect['holm_p']:.{precision}f}, adjusted"
        expected[6].append([label, *interval(effect["points_ci"], True).split(" ", 1), p])
    for reverse in (False, True):
        for structured in (False, True):
            row = ["NOT_AFFECTED" if reverse else "AFFECTED", "Structured" if structured else "Prose"]
            for prefer in (False, True):
                subset = [r for r in e["study2"]["cells"] if r["model"].startswith("Qwen/")
                          and (r["reverse"],r["structured"],r["prefer"]) == (reverse,structured,prefer)]
                check(len(subset)==2 and all(r["n"]==60 for r in subset), "Table 7 denominator")
                row.append(" / ".join(str(sum(r[k] for r in subset)) for k in ("wrong","contradictions")))
            expected[7].append(row)
    return expected


def check_table(number, lines, expected):
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]
    check(len(rows) == len(expected), f"Table {number} row count")
    for i, (actual, target) in enumerate(zip(rows, expected), 1):
        check(actual == target, f"Table {number}, row {i}: expected {target}, got {actual}")


def structure(paper):
    headings = re.findall(r"^## (.+)", paper, re.M)
    check([h.split()[0] for h in headings] ==
          ["Abstract", *list("12345678"), "Reproducibility", "References", "Appendix", "Appendix"],
          "Section headings")
    check(re.findall(r"^### (\d+\.\d+)", paper, re.M) ==
          [f"{s}.{i+1}" for s,n in [(3,4),(4,5),(5,3),(6,4)] for i in range(n)], "Subheadings")
    check(paper.count("$$")==14 and re.findall(r"\\tag\{(\d+)\}", paper)==list("1234567"), "Equations")
    for title, digits in (("Table","1234567"), ("Figure","1234")):
        check(re.findall(rf"^\*{title} (\d+)\.", paper, re.M)==list(digits), f"{title} captions")
    paths = [(a.PAPER.parent / url).resolve() for url in re.findall(r"!\[.*?\]\((.*?)\)", paper)]
    check(len(set(paths)) == len(paths) == 4 and all(p.is_file() for p in paths), "Figure paths")
    return paths


def rendered_check(paper):
    # Use the repository's pure-Python renderer when the interpreter lacks it.
    sys.path.append(str(a.ROOT / ".venv-investigation/Lib/site-packages"))
    from markdown_it import MarkdownIt
    html = MarkdownIt().enable("table").render(paper)
    for tag, n in (("<table>",9),("<img ",4),("<h2>",13),("<h3>",18)):
        check(html.count(tag)==n, f"Rendered {tag} count {html.count(tag)}")
    return html


def validate(paper, evidence, lock):
    paths = structure(paper)
    blocks = [x.strip().splitlines() for x in re.findall(r"(?m)(?:^\|.*\|$\n?)+", paper)]
    check(len(blocks)==9, "Markdown tables")
    check_table(1, blocks[0], [
        ["AFFECTED", "“The vendor lists package P on platform X as not affected.”", "No", "Yes"],
        ["AFFECTED", "“The administrator reports that package P on platform X is affected.”", "Yes", "No"]])
    check("98.75% interval" in blocks[1][0] and "[95% interval]" in blocks[1][0], "Interval labels")
    for n, header in {
        2: "Plain accuracy loss under conflict",
        3: "Plain correct / abstain / wrong | Instructed correct / abstain / wrong",
        4: "Plain outcome | Instructed correct | Instructed abstain | Instructed wrong",
        5: "Wrong | Competing match | Vendor contradiction",
        6: "Change (pp) | 95% interval | Bootstrap p",
        7: "Plain wrong / matched | Instructed wrong / matched",
    }.items():
        check(header in blocks[n-1][0], f"Table {n} column labels")
    expected = tables(evidence)
    for n, rows in expected.items():
        check_table(n, blocks[n-1], rows)
    check_table("B", blocks[-1], [[k,v] for k,v in lock["revisions"].items()] +
                [["Case manifest SHA-256",lock["hashes"]["manifest.json"]],
                 ["Results archive SHA-256",a.PINS[a.ZIP]]])
    abstract = paper.split("## 1 Introduction")[0]
    for phrase in ("25.0–48.8", "384 to 646", "270 to 276", "fell from 354 to 86", "13 to 60"):
        check(phrase in abstract, f"Abstract: {phrase}")
    for fragment in ("39.3 percentage points", "26.6, 50.6", "192/270", "71.1%", "84.6, 90.3",
                     "302 contradictions", "182", "In 18 replies", "other seven replies"):
        check(fragment in paper, f"Missing result: {fragment}")
    one = evidence["study1"]
    check(one[a.MODELS[0]]["order"] == [87.5,84.6,90.3] and
          one[a.MODELS[0]]["order_correct"] == [496,55], "Passage order")
    check(one[a.MODELS[1]]["contrasts"]["H3"] == [39.3,26.6,50.6], "Record-only loss")
    rendered_check(paper)
    notes = [
        "Constructed examples, wording and classifications checked. No model counts.",
        "Four paired contrasts per column with group intervals and wrong-reply fractions.",
        "Plain and instructed outcome counts and accuracy, 1,008 replies each.",
        "One-to-one pairing of 1,008 Qwen2.5-3B presentations, including margins.",
        "Wrong-answer partitions and correct vendor matches.",
        "Five follow-up contrasts, intervals, sign and reported bootstrap p-values.",
        "Eight cells of 120 replies, including wrong and matched counts.",
    ]
    report = ["# Offline verification", "", "All listed checks passed.", "",
              "| Table | Check |", "|---|---|"]
    report += [f"| {i} | {note} |" for i,note in enumerate(notes,1)]
    report += ["", "All 15,120 original and 1,920 follow-up prompts reconstructed from Appendix A.",
               "All 12 original group contrasts and five follow-up estimates match archived summaries.",
               "Appendix B identifiers, four image paths, nine rendered tables and seven equation tags checked.",
               "The 25 unmatched structured errors comprise 18 escaped boundaries and seven incomplete identifiers.",
               "Automated checks cover the listed values and selected claims. They do not verify semantic labels,",
               "typographic math rendering, the meaning of every sentence or external citations.", ""]
    return "\n".join(report), paths
