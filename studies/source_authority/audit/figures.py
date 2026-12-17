"""Render the historical audit figures from the generated tables."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent / "results"
MODELS = ("Qwen3-4B","Qwen2.5-3B-Instruct","Qwen2.5-7B-Instruct","Phi-3.5-mini-instruct")
SHORT = ("Qwen3 4B","Qwen2.5 3B","Qwen2.5 7B","Phi-3.5 Mini")
COLORS = ("#166534","#92400e","#9f1239")
summary = json.loads((ROOT/"audit_summary.json").read_bytes())["models"]
with (ROOT/"condition_table.csv").open(encoding="utf-8",newline="") as stream:
    rows = list(csv.DictReader(stream))
aggregate = {(r["model"],r["method"],r["arm"]):r for r in rows if r["order"]=="all"}

def finish(fig,name):
    fig.savefig(ROOT/f"{name}.pdf",bbox_inches="tight")
    plt.close(fig)

fig, axes = plt.subplots(1,2,figsize=(8,3.4),sharey=True,layout="constrained")
for ax,h,title in zip(axes,("H1","H2"),("Accuracy loss with a conflicting note","Filtering gain over vendor instruction")):
    for i,m in enumerate(MODELS):
        point,lo,hi=summary[m]["contrasts"][h]["group"]
        ax.errorbar(point,i,xerr=[[point-lo],[hi-point]],fmt="o",capsize=3,color="#0f4c81")
    ax.set(yticks=range(4),yticklabels=SHORT,title=title,xlabel="Percentage points")
    ax.grid(axis="x",alpha=.25)
    ax.axvline(0,color=".6",lw=1)
axes[0].invert_yaxis()
finish(fig,"accuracy_effects")

fig,ax=plt.subplots(figsize=(7.2,3.4),layout="constrained")
for i,m in enumerate(MODELS):
    row=aggregate[m,"plain","conflict"]
    left=0
    for color,k in zip(COLORS,("correct","abstain","wrong")):
        pct=100*int(row[k])/int(row["n"])
        ax.barh(i,pct,left=left,color=color,label=k.capitalize() if i==0 else None)
        if pct>=5:
            ax.text(left+pct/2,i,f"{pct:.1f}",ha="center",va="center",color="white",fontsize=8)
        left+=pct
ax.set(yticks=range(4),yticklabels=SHORT,xlim=(0,100),xlabel="Responses (%)",title="Plain prompt with a conflicting note")
ax.invert_yaxis()
ax.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.2),frameon=False)
finish(fig,"conflict_outcomes")

fig,ax=plt.subplots(figsize=(7.2,3.1),layout="constrained")
x=[100*summary[m]["contradictions_among_wrong"] for m in MODELS]
ax.barh(range(4),x,color="#0f4c81")
for i,v in enumerate(x):
    ax.text(v+.3,i,f"{v:.1f}%",va="center",fontsize=9)
ax.set(yticks=range(4),yticklabels=SHORT,xlim=(0,32),xlabel="Share of wrong verdicts (%)",
       title="Wrong verdicts quoting the contradictory vendor record")
ax.invert_yaxis()
finish(fig,"verdict_evidence_contradictions")

wordings=("original","forum","update","team","short","hedged")
fig,axes=plt.subplots(2,2,figsize=(8,5.4),sharex=True,sharey=True,layout="constrained")
for ax,model,title in zip(axes.flat,MODELS,SHORT):
    for i,(method,order) in enumerate((("plain","vendor_first"),("plain","vendor_second"),
                                      ("prefer_vendor","vendor_first"),("prefer_vendor","vendor_second"))):
        y=[]
        for wording in wordings:
            cells=[r for r in rows if r["model"]==model and r["method"]==method
                   and r["arm"]=="conflict:"+wording and r["order"]==order]
            y.append(100*sum(int(r["correct"]) for r in cells)/sum(int(r["n"]) for r in cells))
        ax.plot(wordings,y,marker=("o","s")[i//2],linestyle=("-","--")[i%2],
                color=("#0f4c81","#9f1239")[i//2],
                label=f"{'Plain' if i<2 else 'Vendor prompt'}, {'first' if i%2==0 else 'second'}")
    ax.set(title=title,ylim=(0,104))
    ax.tick_params(axis="x",rotation=25,labelsize=8)
    ax.grid(axis="y",alpha=.2)
fig.supylabel("Accuracy (%)")
handles,labels=axes[0,0].get_legend_handles_labels()
fig.legend(handles,labels,ncol=2,loc="outside lower center",frameon=False)
finish(fig,"wording_and_order")
