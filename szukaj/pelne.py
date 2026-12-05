"""SZUKAJ+: rodziny bez STEP2 (TRIGGER ×1/×2/×3) — wszystkie kombinacje; z STEP2 (×1, ×2) — losowanie n konfiguracji. Limity 1/3/5/7, min 100 cykli.
Stara pula na początku (stałe numery P), nowe na końcu (zapis 'przed'); potem przytnij.py --zapisz."""
import sys, json, time, numpy as np
R, name, target, nS2 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); SP = sys.argv[5] if len(sys.argv) > 5 else None; sys.path.insert(0, R); sys.argv = ['search.py']
import search as SR
from engine import *
RULES = [(200, 1), (300, 3), (400, 5), (None, 7)]; MIN_CYC = 100; CAP2 = 2000
codes = SR.seed_codes(); al, step, trig = SR.specs(name)
X = np.array([al.index(c) for c in codes], np.int64); y = np.array([c[TARGET_POS[target]] == '1' for c in al], np.uint8)
STAB, SL = SR.tabs([s for _, s in step], al); TTAB, TL = SR.tabs(trig, al)
ser = np.array([t == 'SERIA' for t, _ in step]); nb = len(trig)
A = np.array([(a, x) for a in range(len(step)) for x in (range(1, 6) if ser[a] else (1,))], np.int64)
def ocen(cfg):
    OUT = np.zeros((len(cfg), 13), np.int64); run_cfg(STAB, SL, TTAB, TL, cfg, X, y, len(X), OUT)
    cyc = OUT[:, 1] + OUT[:, 2]; bu = OUT[:, 2]; lim = np.full(len(cfg), -1)
    for mc, mb in reversed(RULES):
        lim[cyc <= mc if mc is not None else cyc >= 0] = mb
    ok = (cyc >= MIN_CYC) & (bu <= lim)
    return np.concatenate([cfg[ok], cyc[ok, None], bu[ok, None]], 1)
W = []
# SP = pula SZUKAJ (już pełne przeszukanie) = rodzina TRIGGER ×1 bez STEP2 — bez liczenia od nowa
if SP:
    si = {s: i for i, (_, s) in enumerate(step)}; ti = {t: i for i, t in enumerate(trig)}
    K = ocen(np.array([[si[m[1]], ti[m[3]], m[2], m[4], -1, 1] for m in json.load(open(SP))['pool']], np.int64)); W.append(K)
    print(f'{name} {target} TRIGGER ×1: z puli SZUKAJ (pełne przeszukanie) · spełnia {len(K):,}', flush=True)
for tn in ((2, 3) if SP else (1, 2, 3)):
    t0 = time.time(); keep = []
    for i in range(0, len(A), 400):
        a = A[i:i + 400]
        g = np.stack(np.meshgrid(np.arange(len(a)), np.arange(nb), np.arange(1, 8), indexing='ij'), -1).reshape(-1, 3)
        cfg = np.stack([a[g[:, 0], 0], g[:, 1], a[g[:, 0], 1], g[:, 2], np.full(len(g), -1), np.full(len(g), tn)], 1).astype(np.int64)
        keep.append(ocen(cfg))
    K = np.concatenate(keep); W.append(K); print(f'{name} {target} TRIGGER ×{tn}: wszystkie {len(A) * nb * 7:,} w {time.time()-t0:.0f}s · spełnia {len(K):,}', flush=True)
rng = np.random.default_rng(11)
for tn in (1, 2):
    t0 = time.time(); keep = []
    for _ in range(nS2 // 2_000_000):
        n = 2_000_000; a = rng.integers(0, len(A), n)
        cfg = np.unique(np.stack([A[a, 0], rng.integers(0, nb, n), A[a, 1], rng.integers(1, 8, n), rng.integers(0, len(step), n), np.full(n, tn)], 1).astype(np.int64), axis=0)
        keep.append(ocen(cfg))
    K = np.unique(np.concatenate(keep), axis=0); n1 = len(K); K = K[np.lexsort((-K[:, 6], K[:, 7] / K[:, 6]))][:CAP2]; W.append(K)   # STEP2 to losowanie — najlepsze CAP2 wg LOST/cykl (appka liczy całą pulę po każdym kodzie)
    print(f'{name} {target} TRIGGER ×{tn} + STEP2: losowanie {nS2:,} w {time.time()-t0:.0f}s · spełnia {n1:,} → do puli najlepsze {len(K):,}', flush=True)
K = np.concatenate(W); K = K[np.lexsort((-K[:, 6], K[:, 7] / K[:, 6]))]
models = [[step[r[0]][0][0], step[r[0]][1], int(r[2]), trig[r[1]], int(r[3]), int(r[5]), step[r[4]][1] if r[4] >= 0 else ''] for r in K]
for lo, hi in [(100, 200), (201, 300), (301, 400), (401, 10**9)]:
    print(f'   cykle {lo}-{hi if hi < 10**8 else "…"}: {((K[:, 6] >= lo) & (K[:, 6] <= hi)).sum():,}')
pf = f'{R}/pool_{name}_{target}.json'; od = json.load(open(pf)); old = [m + [1, ''] if len(m) == 5 else m for m in od['pool']]
nr0 = od.get('nr') or list(range(1, len(old) + 1)); ks = {json.dumps(m, ensure_ascii=False) for m in old}
nowe = [m for m in models if json.dumps(m, ensure_ascii=False) not in ks]; top = max(nr0)
P = {'name': name, 'target': target, 'seedN': len(codes), 'rules': [list(r) for r in RULES], 'minCyc': MIN_CYC,
     'nr': nr0 + list(range(top + 1, top + 1 + len(nowe))), 'przed': {'n': len(old), 'max': top, 'seedN': od.get('seedN')}, 'pool': old + nowe}
json.dump(P, open(pf, 'w'), ensure_ascii=False, separators=(',', ':'))
print(f'   stara pula {len(old)} (do P{top}) — z nich spełnia {len(models) - len(nowe)} · nowe P{top + 1}–P{top + len(nowe)} ({len(nowe)})', flush=True)
