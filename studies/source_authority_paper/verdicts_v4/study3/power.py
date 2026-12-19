"""Illustrative full-design planning scenarios. All parameters are assumptions."""
from pathlib import Path
import json,sys
from design import HERE
sys.path.append(str(HERE.parents[2]/".venv-investigation/Lib/site-packages"))
import numpy as np


def simulate(n, effect, shared, trials=800, draws=500):
    # Two equally sized cases in each package group, perfectly correlated within group.
    # A group-level flip is common to all presentations, occasionally to all three models.
    rng=np.random.default_rng(20261218+n+int(effect*100)+int(shared*1000))
    groups=n//2
    def delta(gain, opposition):
        flips=rng.choice([-1.,0.,1.],size=(trials,groups,3),p=[opposition,1-2*opposition-gain,opposition+gain])
        common=rng.random((trials,groups,1))<shared
        return np.where(common,flips[:,:,:1],flips).mean(axis=2)
    conflict=delta(effect,.10)
    neutral=delta(0,.05)
    interaction=conflict-neutral
    accepted=0
    for i in range(trials):
        resampled=rng.integers(groups,size=(draws,groups))
        estimates=interaction[i,resampled].mean(axis=1)
        lower=np.sort(estimates)[int(.025*draws)]
        accepted+=int(lower>.05+1e-12 and conflict[i].mean()>0)
    return dict(n_cases=n,group_size=2,models=3,interaction=effect,shared_flip_probability=shared,
                trials=trials,bootstrap_draws=draws,estimated_pass_probability=accepted/trials)


if __name__=="__main__":
    values=[simulate(n,d,s) for n in (64,128,256,512) for d in (.10,.20) for s in (.25,.75)]
    (HERE/"power_scenarios.json").write_text(json.dumps(values,indent=2)+"\n",encoding="utf8")
    print([(v["n_cases"],v["interaction"],v["estimated_pass_probability"]) for v in values
           if v["shared_flip_probability"]==.75])
