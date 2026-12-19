"""Assemble the extension from verified outputs, without editing the human draft."""
import json, re
from pathlib import Path
from design import HERE, MODELS, NEUTRAL, sha
from runner import RUN, verify
from pilot import replay

PAPER=HERE.parents[2]/"paper/verdicts_tmlr"


def archived():
    effects=json.loads((HERE/"archived_control.json").read_bytes())
    data=json.loads((HERE/"retrospective.json").read_bytes())
    out="""### 5.4 Does the instruction help specifically under disagreement?

We reanalyzed Study 1 after inspecting the original results. For each case, we computed the change in accuracy after adding the authority instruction, separately for conflict and neutral notes. We then subtracted the neutral-note change from the conflict change. Both comparisons use the plain prompt as the baseline. We resampled the 60 package-title groups jointly across conditions for 10,000 replicates. The intervals in Table 8 are descriptive and unadjusted for the selection of these contrasts.

| Model | Gain with conflict | Gain with neutral note | Difference [95% interval] |
|---|---:|---:|---:|
"""
    for model,d in effects.items():
        x,y=d["gains_pp"]["conflict"],d["gains_pp"]["neutral"]
        z,lo,hi=d["interaction_pp_and_95_interval"]
        out+=f"| {model} | {x:.1f} | {y:.1f} | {z:.1f} [{lo:.1f}, {hi:.1f}] |\n"
    out+="""
*Table 8. Post hoc instruction effects in percentage points on the original 84 cases. A positive difference can reflect an improvement under conflict, a decline under neutral evidence, or both.*

Qwen2.5-3B illustrates the ambiguity. The 45.0-point difference combines a 26.0-point gain under conflict with a 19.0-point loss under neutral notes. Reporting only the difference would overstate how much the instruction improved decisions in the presence of a competing claim.

We also separated the six competing-note wordings. Each wording contributed 168 replies per model and method, covering both passage orders. For Qwen3-4B, the instruction raised the number of correct replies from 79 to 166 for the forum wording. When the note claimed to supersede earlier information, the count stayed at 84. For Phi-3.5-mini, the short wording yielded 125 correct replies without the instruction and 122 with it. These exploratory comparisons change several features of the note together and cannot identify which words caused the differences.

### 5.5 What would a second answer order buy?

We evaluated a decision rule on the archived Study 2 replies. The rule answers only if the two label orders yield the same definite verdict. Otherwise, it defers. For each single-order baseline, we also calculated the expected number of wrong decisions if we retained a uniformly random subset of its answers at the same coverage. This comparison separates the effect of deferring more often from the effect of choosing which cases to defer.

| Qwen2.5-3B condition | Errors, AFFECTED first | Errors, NOT_AFFECTED first | Agreement answered / 120 | Agreement errors | Expected errors at matched coverage, first / reversed |
|---|---:|---:|---:|---:|---:|
"""
    for item in data["study2"]:
        if not item["model"].startswith("Qwen"):
            continue
        p=item["policies"]
        label=("Instruction" if item["prefer"] else "Plain")+", "+("structured" if item["structured"] else "prose")
        single,rev,agree,rs,rr=(p[k] for k in ("single_order","reversed_order","defer_on_disagreement",
                                              "random_deferral_single_order","random_deferral_reversed_order"))
        out+=f"| {label} | {single['wrong']} | {rev['wrong']} | {120-agree['abstain']} | {agree['wrong']} | {rs['wrong']:.2f} / {rr['wrong']:.2f} |\n"
    return out+"""
*Table 9. Each single-order strategy answers all 120 questions using one call per question. Agreement uses two. Expected errors are fractional because random deferral is evaluated analytically.*

Agreement retained no wrong Qwen2.5-3B answers, but the reversed order alone answered all 120 questions correctly in three of the four conditions. The remaining condition, structured records with the instruction, shows the cost of eliminating six observed errors. Agreement deferred 66 cases, including 60 that the reversed order answered correctly. Phi answered every question correctly under either order, so the second call supplied no accuracy benefit.

These results depend on the observed direction of the errors. If a model gives the same wrong answer twice, agreement accepts it. Choosing the better order after seeing the answers is also an optimistic comparison. A direct lookup of the exact archived status would match the reference by construction and require no generator call. This reference assumes product resolution has already succeeded.

"""


def live(report):
    out="""### 5.6 Study 3. An exploratory control for vendor mention

The plain baseline in Study 1 omitted the authority prefix entirely. To keep the vendor domain visible in both arms, we paired the original authority instruction with a neutral prefix.

> """+NEUTRAL.strip()+"""

The original archive yielded no balanced cohort after excluding earlier CVEs and package groups. A bounded draw of 200 additional public record paths yielded 198 complete downloads. Four eligible cases could be selected in balance, comprising two affected and two unaffected products from four new CVEs and four package groups. We fixed the smaller design locally before inference on 18 December 2026. Its purpose was to test the comparison on fresh cases, with no population-level inference.

We crossed the two prefixes with neutral and opposing administrator notes and both answer-label orders. We kept passage order fixed within a case, assigning one case of each status to each passage order. Each prefix–note cell therefore represents eight presentations of four cases. We used the original administrator-note wording. The prefixes differ in wording and length, so the comparison controls vendor mention without isolating every effect of the added text.

We requested GPT-OSS 120B and GPT-OSS 20B through Groq, with temperature zero, low reasoning effort and a 256-token completion limit. Both models belong to the same family. We applied the archived parser to the visible text and treated abstentions and unparseable responses as inaccurate. Only complete model panels are included below.

| Model | Note | Neutral prefix | Authority prefix | Accuracy change (pp) |
|---|---|---:|---:|---:|
"""
    details=[]
    for model,d in report.items():
        if "analysis" not in d:
            details.append(f"{model} returned {d['responses']} of 32 replies and was excluded from the contrasts.")
            continue
        a=d["analysis"]
        for note in ("neutral","conflict"):
            def cell(prefix):
                x=a["counts"][prefix+"_"+note]
                return " / ".join(str(x.get(k,0)) for k in ("correct","wrong","abstain","unparsed"))
            out+=f"| {model} | {note} | {cell('neutral')} | {cell('authority')} | {a[note+'_gain']:.1f} |\n"
        if (a["transitions"] != {"abstain to correct":8} or a["neutral_gain"] != 0
                or a["counts"]["neutral_neutral"] != {"correct":8}):
            raise ValueError("Review pilot interpretation against changed results")
    if len(details)==0:
        details.append("Both models abstained on every conflicting presentation with the neutral prefix and answered every one correctly with the authority instruction. On neutral notes, every response was already correct under both prefixes. The resulting 100-point difference for each model is entirely attributable to eight abstention-to-correct transitions. Neither model issued a wrong definite verdict under either prefix, so the pilot provides no evidence that the instruction corrected a previously wrong decision.")
    return out+"""
*Table 10. Correct / wrong / abstaining / unparsed counts out of eight presentations per cell. The contrast subtracts neutral-prefix accuracy from authority-prefix accuracy.*

"""+"\n\n".join(details)+"""

A single presentation moves a cell by 12.5 percentage points. The two label orders reuse each product. The pilot cannot establish generalization across products or model families, and the change of both model and cohort precludes a direct performance ranking against Studies 1 and 2.

"""


def main():
    report=replay()
    if not all("analysis" in r for r in report.values()):
        raise ValueError("This manuscript version requires both complete panels")
    extension=archived()+live(report)
    master=(PAPER/"TMLR_MASTER.md").read_text(encoding="utf8")
    anchor="## 6 Discussion"
    if master.count(anchor)!=1:
        raise ValueError("Unexpected paper format")
    merged=master.replace(anchor,extension+anchor)
    if merged.replace(extension,"")!=master:
        raise ValueError("Unexpected manuscript change")
    abstract=" In a separate four-case pilot, two GPT-OSS models changed every conflicting presentation from abstention to a correct answer when instructed to follow the vendor. Neither model issued a wrong verdict in either condition."
    conclusion="The four-case pilot illustrates why the distinction matters. All of the accuracy gain came from answering previously deferred questions. The retrospective order check likewise exposed a cost to deferral. Requiring agreement eliminated observed errors, yet in three of the four Qwen follow-up settings a single reversed-order call answered every question correctly."
    merged=merged.replace("\n\n## 1 Introduction",abstract+"\n\n## 1 Introduction",1)
    merged=merged.replace("## Reproducibility and AI assistance",conclusion+"\n\n## Reproducibility and AI assistance",1)
    if merged.replace(extension,"").replace(abstract,"").replace(conclusion+"\n\n","")!=master:
        raise ValueError("Original text changed")
    for link in re.findall(r"!\[.*?\]\((.*?)\)",merged):
        if not (PAPER/link).is_file():
            raise ValueError(link)
    (PAPER/"EXTENSION.md").write_text(extension,encoding="utf8")
    (PAPER/"TMLR_EXTENDED.md").write_text(merged,encoding="utf8")
    files=[RUN/"lock.json",RUN/"cases.json",*RUN.glob("*.jsonl"),HERE/"archived_control.json",
           HERE/"retrospective.json",PAPER/"TMLR_MASTER.md",PAPER/"TMLR_EXTENDED.md"]
    (RUN/"summary.json").write_text(json.dumps(dict(results=report,
        hashes={p.name:sha(p.read_bytes()) for p in files}),indent=2),encoding="utf8")


if __name__=="__main__":
    main()
