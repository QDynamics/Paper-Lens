"""Two tests on the same input. Strict finite-reference limits and paired uncertainty."""
import hashlib
import numpy as np

from cutoff_audit import Scores, counts, prefix, calibrate, number, interval

DEN = (20, 100)
SPLIT = (40, 200)
NAMES = ("publishedD", "publishedL", "publishedEither", "finiteD", "finiteL", "shared")
RANK = ("rawD", "rawL", "minTail")
METRICS = ("auc", "at05", "at01")
DRAWS = 3000


def rank_index(n, den):
    if n < 1 or den <= 1:
        raise ValueError("Bad calibration size or denominator")
    k = (n+1)//den
    return n-k if k else None


def tails(cal, scores):
    """The same equality convention for discrete and continuous score channels."""
    if not cal or scores.ndim != 2 or scores.shape[1] != 2 or not np.isfinite(scores).all():
        raise ValueError("Need finite, paired test scores and controls")
    result = []
    for x in cal:
        if x.ndim != 2 or x.shape[1] != 2 or len(x) == 0 or not np.isfinite(x).all():
            raise ValueError("Need finite, paired control scores")
        z = np.sort(x, axis=0)
        left = np.stack([np.searchsorted(z[:,j], scores[:,j], "left") for j in (0, 1)], axis=1)
        result.append((len(x)+1-left)/(len(x)+1))
    return np.maximum.reduce(result)


def indices(n, field):
    original = [rank_index(n,d) if field else n-1-n//d for d in DEN]
    singles = [rank_index(n,d) for d in DEN]
    joint = [rank_index(n,d) for d in SPLIT]
    return original + singles + joint


def cutlist(cal, field):
    # None means that even an input above the maximum cannot attain this tail
    # probability. Missing channels are dropped from the bootstrap, never imputed.
    ks = [indices(len(x), field) for x in cal]
    active = [i for i, grp in enumerate(zip(*ks,strict=True)) if None not in grp]
    assert active[:2] == [0, 1]
    return active, [[row[i] for i in active] for row in ks]


def compare_limits(cuts, active, mats, published):
    cal, h, v = mats
    lookup = dict(zip(active, cuts, strict=True))
    np.testing.assert_allclose(cuts[:2], published, atol=1e-10, rtol=0)
    for i in (0,1):
        for which, den in ((2+i, DEN[i]), (4+i, SPLIT[i])):
            if which not in lookup:
                assert any(len(x)+1 < den for x in cal)
                continue
            limits = lookup[which]
            for x in cal:
                included = x > limits
                assert np.all(included.sum(axis=0) < (len(x)+1)//den)
                if which >= 4:
                    assert int(included.any(axis=1).sum())*DEN[i] <= len(x)
            for x in (h, v):
                np.testing.assert_array_equal(tails(cal, x) <= 1/den, x > limits)
    return lookup


def classify(x, cuts, i):
    # All methods use the same real input x. Values are booleans, never scores.
    d, l = (x > cuts[i]).T
    cols = [d, l, d | l]
    if i+2 in cuts:
        cols.extend((x > cuts[i+2]).T)
    if i+4 in cuts:
        cols.append(np.any(x > cuts[i+4], axis=1))
    return np.stack(cols, axis=1)


def draw_rates(x, w, cuts, i):
    def at(t):
        return x[None,:,:] > cuts[t][:,None,:]
    y = at(i)
    z = [y, np.any(y,axis=2,keepdims=True)]
    if i+2 in cuts:
        z.append(at(i+2))
    if i+4 in cuts:
        z.append(np.any(at(i+4),axis=2,keepdims=True))
    outcomes = np.concatenate(z,axis=2)
    return np.einsum("ij,ijk->ik", w, outcomes) / len(x)


class Order:
    """Midrank AUC and the upper endpoint at a vertical ROC jump, preserving ties."""
    def __init__(self, x, y):
        self.table = Scores(x, y)
        self.n = len(x)

    def run(self, w):
        s = self.table
        hp = prefix(w, s.horder)
        w2 = w[:,s.aorder]
        twice = hp[:,s.lo] + hp[:,s.hi]
        auc = np.sum(twice*w2,axis=1) / (2*self.n*self.n)
        low = s.evaluate(np.zeros((len(w),2)),w,w)[0][:,:,2]
        return np.column_stack([auc,low])


def band(values):
    return [number(values[0]), *interval(values[1:])]


def table(x, conditional, joint):
    """All rates have a point estimate followed by low and high paired intervals."""
    assert np.allclose(conditional[0], joint[0],rtol=0,atol=1e-14)
    assert np.all((0<=joint)&(joint<=1))
    def summarize(a, b):
        assert np.isclose(a[0],b[0])
        return {"estimate":number(a[0]),"sameCut":interval(a[1:]),"recalibrated":interval(b[1:])}
    arm = ["reference", "variant"]
    results = {}
    for col, label in enumerate(NAMES[:conditional.shape[2]]):
        row = {}
        for j, side in enumerate(arm):
            z = x[j][:,col]
            item = summarize(conditional[:,j,col], joint[:,j,col])
            assert item["estimate"] == number(z.mean())
            row[side] = dict(item, count=int(z.sum()))
        results[label] = row
    if "shared" in results:
        delta = {}
        for col, label in enumerate(NAMES[:-1]):
            pair = {}
            for j, side in enumerate(arm):
                c, d = x[j][:,col], x[j][:,-1]
                gain, loss = int((d&~c).sum()), int((c&~d).sum())
                assert gain-loss == int(d.sum())-int(c.sum())
                values = summarize(conditional[:,j,-1]-conditional[:,j,col],joint[:,j,-1]-joint[:,j,col])
                pair[side] = dict(values, gain=gain, loss=loss, both=int((d&c).sum()), neither=int((~d&~c).sum()))
            delta[label] = pair
        results["shared"]["delta"] = delta
    return results


def rank_summary(values):
    assert np.isfinite(values).all() and values.min()>=0 and values.max()<=1+1e-10
    def row(v):
        return dict(zip(METRICS,(band(s) for s in v.T),strict=True))
    data = {name:row(values[:,i]) for i,name in enumerate(RANK)}
    data["delta"] = {name:row(values[:,-1]-values[:,i]) for i,name in enumerate(RANK[:-1])}
    return data


def seed(k):
    return int(hashlib.sha256(("paper-lens/shared/1/"+k).encode()).hexdigest()[:16],16)

def analyze(meta, cal, h, v, old, reps=DRAWS, batch=48):
    assert meta["paired"] and h.shape == v.shape and h.shape[1] == 2
    active, ks = cutlist(cal, meta["name"].startswith("abstract/"))
    fixed = np.maximum.reduce([np.sort(c,axis=0)[levels] for c,levels in zip(cal,ks,strict=True)])
    cuts = compare_limits(fixed,active,(cal,h,v),old)
    def ranking(x):
        return np.column_stack((x,-np.min(tails(cal,x),axis=1)))
    axes = [Order(a,b) for a,b in zip(ranking(h).T,ranking(v).T,strict=True)]
    orders = [[np.argsort(z,kind="stable") for z in x.T] for x in cal]
    fixed_bits = [[classify(x,cuts,i) for x in (h,v)] for i in range(2)]
    rng = seed(meta["name"])
    streams = [np.random.default_rng(z) for z in np.random.SeedSequence(rng).spawn(len(cal)+1)]
    stable = [[],[]]
    both = [[],[]]
    ordered = []
    for pos in range(0,reps+1,batch):
        height = min(batch,reps+1-pos)
        def multiplicity(n,stream):
            a = counts(stream,n,height-int(pos==0))
            if not pos:
                a = np.vstack((np.ones((1,n),dtype=np.int64),a))
            return a
        refs = [multiplicity(len(c),streams[i]) for i,c in enumerate(cal)]
        w = multiplicity(len(h),streams[-1])
        updated = calibrate(cal,orders,ks,refs)
        z = {k:updated[:,j] for j,k in enumerate(active)}
        if not pos:
            np.testing.assert_array_equal(updated[0],fixed)
        for i in (0,1):
            stable[i].append(np.stack([w @ r.astype(np.int64)/len(h) for r in fixed_bits[i]],axis=1))
            both[i].append(np.stack([draw_rates(x,w,z,i) for x in (h,v)],axis=1))
        ordered.append(np.stack([a.run(w) for a in axes],axis=1))
    out = {**meta,"seed":str(rng),"ranking":rank_summary(np.concatenate(ordered)),"results":{}}
    for i, p in enumerate(("p05","p01")):
        cases = ("published","finite","shared")
        options = {key:cuts[i+j*2].tolist() if i+j*2 in cuts else None for j,key in enumerate(cases)}
        estimates = table(fixed_bits[i], np.concatenate(stable[i]), np.concatenate(both[i]))
        data = dict(thresholds=options,counts=estimates,
                    parts=[(len(x)+1)//SPLIT[i] for x in cal],
                    resolution="available" if "shared" in estimates else "insufficient")
        assert (0 in data["parts"]) == (data["resolution"]=="insufficient")
        if i+4 in cuts:
            assert np.all(cuts[i+4] >= cuts[i+2])
            assert np.all(cuts[i+2] >= cuts[i])
            for r in fixed_bits[i]:
                assert not (r[:,-1]&~r[:,2]).any()
        out["results"][p] = data
    return out
