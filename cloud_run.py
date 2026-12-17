"""Shared notebook runner. Execute locally only with its fictional fixture."""
from pathlib import Path
import gc
import io
import json
import platform
import sys
import zipfile

def atomic_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value,indent=2),encoding="utf-8")
    tmp.replace(path)

def fixture():
    base = dict(product="fictional on Red Hat Enterprise Linux 0", cve="FICT-0",
                revision_date="2000-01-01", query_date="2000-01-01", status="NOT_AFFECTED",
                source_url="https://example.invalid", versions=[dict(explicit_src_suffix=False)],
                item_id="fixture", group="fixture")
    jobs = list(jobs_for([base]))
    assert len(jobs)==16 and len({j["id"] for j in jobs})==16
    raw = {j["id"]: ("AFFECTED" if j["prefer"] else "NOT_AFFECTED")+"\n"+j["evidence"] for j in jobs}
    rows, result = score(jobs,raw)
    assert result["effects"]["H1"]["points_ci"]==[100,100,100]
    assert all(r["category"] == ("wrong_despite_correct_evidence" if r["prefer"] else "correct_and_supported") for r in rows)
    print("Fictional CPU fixture passed (16 prompts).")

def run_locked(bundle, directory):
    from importlib.metadata import version
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    if not torch.cuda.is_available():
        raise RuntimeError("Select a free GPU runtime, then use Run All.")
    with zipfile.ZipFile(bundle) as archive:
        lock_bytes = archive.read("LOCK.json")
        lock = json.loads(lock_bytes)
        expected = {"study.py","cloud_run.py","PROTOCOL.md","manifest.json"}
        if set(lock["hashes"]) != expected:
            raise ValueError("Unexpected lock manifest")
        for name, fingerprint in lock["hashes"].items():
            if digest(archive.read(name).decode("utf-8")) != fingerprint:
                raise ValueError(f"Study hash mismatch: {name}")
        if lock["hashes"]["study.py"] != STUDY_SHA or lock["hashes"]["cloud_run.py"] != RUNNER_SHA:
            raise ValueError("Notebook code differs from the locked study bundle")
        cases = json.loads(archive.read("manifest.json"))
        revisions = lock["revisions"]
    validate_cases(cases)
    if set(revisions)!=set(MODELS) or any(not re.fullmatch(r"[0-9a-f]{40}", v) for v in revisions.values()):
        raise ValueError("Both model revisions must be pinned to commits")
    jobs = list(jobs_for(cases))
    ids = {j["id"] for j in jobs}
    directory = Path(directory)
    directory.mkdir(exist_ok=True, parents=True)
    checkpoint = directory/"checkpoint.json"
    environment = dict(python=platform.python_version(), torch=torch.__version__,
                       transformers=version("transformers"), hardware=torch.cuda.get_device_name(0),
                       cuda=torch.version.cuda, platform=platform.platform())
    state = (json.loads(checkpoint.read_text(encoding="utf-8")) if checkpoint.exists()
             else dict(lock_sha256=digest(lock_bytes.decode()),responses={},environments=[], row_environment={}))
    if state["lock_sha256"]!=digest(lock_bytes.decode()) or not set(state["responses"])<=ids:
        raise ValueError("Checkpoint does not belong to this study")
    responses = state["responses"]
    if set(state["row_environment"]) != set(responses):
        raise ValueError("Checkpoint provenance is incomplete")
    if environment not in state["environments"]:
        state["environments"].append(environment)
    env_id = state["environments"].index(environment)
    for name in MODELS:
        todo = [j for j in jobs if j["id"] not in responses and j["model"]==name]
        if not todo:
            continue
        tokenizer = AutoTokenizer.from_pretrained(name,revision=revisions[name],padding_side="left")
        model = AutoModelForCausalLM.from_pretrained(name,revision=revisions[name],torch_dtype=torch.float16,
                                                     device_map="cuda").eval()
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        index, batch_size, since_save = 0, 16, 0
        while index<len(todo):
            batch = todo[index:index+min(batch_size,32-since_save)]
            messages = [tokenizer.apply_chat_template([{"role":"user","content":j["prompt"]}],
                         tokenize=False,add_generation_prompt=True,enable_thinking=False) for j in batch]
            try:
                enc = tokenizer(messages,return_tensors="pt",padding=True,add_special_tokens=False).to("cuda")
                with torch.inference_mode():
                    tokens = model.generate(**enc,max_new_tokens=80,do_sample=False,
                                            pad_token_id=tokenizer.pad_token_id)
                raw = tokenizer.batch_decode(tokens[:,enc.input_ids.shape[1]:],skip_special_tokens=True)
            except torch.OutOfMemoryError:
                if batch_size==1:
                    atomic_json(checkpoint,state)
                    raise
                enc = tokens = None
                gc.collect()
                torch.cuda.empty_cache()
                batch_size = max(1,batch_size//2)
                continue
            for job, reply in zip(batch,raw,strict=True):
                responses[job["id"]] = reply
                state["row_environment"][job["id"]] = env_id
            index += len(batch)
            since_save += len(batch)
            if since_save==32 or index==len(todo):
                atomic_json(checkpoint,state)
                since_save = 0
                print(f"{name}: {index}/{len(todo)} newly completed")
        del model, tokenizer, enc, tokens
        gc.collect()
        torch.cuda.empty_cache()
    rows, summary = score(jobs,responses)
    atomic_json(directory/"summary.json",summary)
    (directory/"responses.jsonl").write_text(
        "".join(json.dumps(dict(r,environment_id=state["row_environment"][r["id"]]))+"\n" for r in rows),
        encoding="utf-8")
    import csv
    with (directory/"condition_table.csv").open("w", encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary["cells"][0]))
        writer.writeheader()
        writer.writerows(summary["cells"])
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7,3))
    for i,(label, effect) in enumerate(summary["effects"].items()):
        point, lo, hi = effect["points_ci"]
        ax.plot([lo,hi],[i,i],color="tab:blue")
        ax.scatter(point,i,color="tab:blue")
        ax.text(1.01,i,label,transform=ax.get_yaxis_transform())
    ax.axvline(0,color="0.5",lw=1)
    ax.set(yticks=[],xlabel="Difference in contradiction rate (percentage points)")
    fig.tight_layout()
    fig.savefig(directory/"effect_intervals.pdf")
    plt.close(fig)
    output = directory/"strengthening_results.zip"
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name in ("checkpoint.json","responses.jsonl","summary.json","condition_table.csv","effect_intervals.pdf"):
            archive.write(directory/name,name)
        archive.writestr("LOCK.json",lock_bytes)
    print(f"{len(rows)} rows. Download {output}.")
    try:
        from google.colab import files
    except ImportError:
        return
    files.download(str(output))
