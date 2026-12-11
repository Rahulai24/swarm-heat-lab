"""Simple PSO versus Simulated Annealing. Run: python simulation.py --out results
Requires Python 3.12+ and NumPy. No optimization library is used.
"""
import argparse, csv, hashlib, json, math, platform, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

N, D, BUDGET, RUNS = 20, 2, 5000, 30
LOW, HIGH, MASTER_SEED = -5.12, 5.12, 20261211
TARGET = 1e-3
CONFIG = dict(population=N,dimension=D,evaluations=BUDGET,runs=RUNS,
              bounds=[LOW,HIGH],master_seed=MASTER_SEED,success_threshold=TARGET,
              pso=dict(w=0.7,c1=1.5,c2=1.5,initial_velocity=0,velocity_cap=0.2*(HIGH-LOW),updates=249),
              sa=dict(T0=10.0,Tend=0.001,proposal_sigma=0.5,proposals=4980),
              initialization='Same 20 uniform candidates, counted for both. SA starts at their best; PSO keeps all 20.',
              primary_rule='Lower median final objective on each function; prefer an algorithm only if it wins both, otherwise report a mixed outcome.',
              boundary='Clip candidates; PSO also zeros velocity components hitting a bound.')

def objective(name, x):
    """One objective value per row of x; smaller is better."""
    if name=='Sphere': return np.sum(x*x,axis=1)
    if name=='Rastrigin': return np.sum(x*x+10*(1-np.cos(2*np.pi*x)),axis=1)
    raise ValueError(name)

def solve(algorithm,name,initial,seed):
    rng=np.random.default_rng(seed)
    evaluations=0
    def evaluate(x):
        nonlocal evaluations
        assert np.all(np.isfinite(x)) and np.all(x>=LOW) and np.all(x<=HIGH)
        evaluations+=len(x)
        return objective(name,x)
    start=time.perf_counter_ns()
    values=evaluate(initial)
    idx=int(np.argmin(values));best=float(values[idx]);best_x=initial[idx].copy()
    history=[(evaluations,best)]
    if algorithm=='PSO':
        x=initial.copy();v=np.zeros_like(x);personal=x.copy();personal_f=values.copy()
        for _ in range((BUDGET-N)//N):
            r1,r2=rng.random((N,D)),rng.random((N,D))
            v=.7*v+1.5*r1*(personal-x)+1.5*r2*(best_x-x)
            v=np.clip(v,-.2*(HIGH-LOW),.2*(HIGH-LOW))
            proposed=x+v;hit=(proposed<LOW)|(proposed>HIGH)
            x=np.clip(proposed,LOW,HIGH);v[hit]=0
            values=evaluate(x);improved=values<personal_f
            personal[improved]=x[improved];personal_f[improved]=values[improved]
            idx=int(np.argmin(personal_f))
            if personal_f[idx]<best: best=float(personal_f[idx]);best_x=personal[idx].copy()
            history.append((evaluations,best))
    elif algorithm=='SA':
        x=best_x.copy();current=best
        for t in range(BUDGET-N):
            temperature=10*(.001/10)**(t/(BUDGET-N-1))
            candidate=np.clip(x+rng.normal(0,.5,D),LOW,HIGH)
            value=float(evaluate(candidate[None,:])[0]);delta=value-current
            if delta<=0 or rng.random()<math.exp(-delta/temperature):
                x,current=candidate,value
            if value<best: best=value;best_x=candidate.copy()
            history.append((evaluations,best))
    else: raise ValueError(algorithm)
    runtime_ms=(time.perf_counter_ns()-start)/1e6
    h=np.asarray(history)
    assert evaluations==BUDGET and np.all(np.diff(h[:,1])<=0)
    assert np.all(np.isfinite(h)) and np.all(h[:,1]>=0)
    assert np.isclose(objective(name,best_x[None,:])[0],best,rtol=1e-12,atol=1e-15)
    return h,best_x,runtime_ms

def csv_write(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    (out/'config.json').write_text(json.dumps(CONFIG,indent=2))
    # Basic mathematical and deterministic replay checks; these are not measured runs.
    for name in ('Sphere','Rastrigin'):
        assert objective(name,np.zeros((1,D)))[0]==0
        assert objective(name,np.array([[1.,2.]]))[0]==5
    warm=np.random.default_rng(777).uniform(LOW,HIGH,(N,D))
    for algorithm in ('PSO','SA'):
        h,x,_=solve(algorithm,'Sphere',warm,888)
        h2,x2,_=solve(algorithm,'Sphere',warm,888)
        assert np.array_equal(h,h2) and np.array_equal(x,x2)
    started=datetime.now(timezone.utc).isoformat()
    rows=[];traces=[];summary=[];paired=[];solutions=[]
    for case,name in enumerate(('Sphere','Rastrigin')):
        for rep in range(RUNS):
            seeds=np.random.SeedSequence([MASTER_SEED,case,rep]).generate_state(3)
            initial=np.random.default_rng(int(seeds[0])).uniform(LOW,HIGH,(N,D))
            # Alternate execution order to reduce systematic warm-up/order bias.
            for alg in (('PSO','SA') if rep%2==0 else ('SA','PSO')):
                seed=int(seeds[1 if alg=='PSO' else 2])
                h,x,ms=solve(alg,name,initial,seed)
                hit=np.flatnonzero(h[:,1]<=TARGET)
                rows.append(dict(function=name,run=rep+1,algorithm=alg,initial_seed=int(seeds[0]),algorithm_seed=seed,
                                 initial_best=float(h[0,1]),final_objective=float(h[-1,1]),runtime_ms=ms,evaluations=BUDGET,
                                 success=int(len(hit)>0),first_success_evaluations=int(h[hit[0],0]) if len(hit) else '',
                                 x1=float(x[0]),x2=float(x[1])))
                traces.extend(dict(function=name,run=rep+1,algorithm=alg,evaluations=int(e),best=float(f)) for e,f in h)
        for alg in ('PSO','SA'):
            data=[r for r in rows if r['function']==name and r['algorithm']==alg]
            f=np.array([r['final_objective'] for r in data]);ms=np.array([r['runtime_ms'] for r in data])
            q1,med,q3=np.quantile(f,[.25,.5,.75]);tq1,tmed,tq3=np.quantile(ms,[.25,.5,.75])
            hits=[r['first_success_evaluations'] for r in data if r['success']]
            summary.append(dict(function=name,algorithm=alg,mean=float(f.mean()),sd=float(f.std(ddof=1)),
                                median=float(med),q1=float(q1),q3=float(q3),minimum=float(f.min()),maximum=float(f.max()),
                                successes=len(hits),median_first_success=float(np.median(hits)) if hits else '',
                                runtime_median_ms=float(tmed),runtime_q1_ms=float(tq1),runtime_q3_ms=float(tq3)))
        a=[r for r in rows if r['function']==name and r['algorithm']=='PSO']
        b=[r for r in rows if r['function']==name and r['algorithm']=='SA']
        pw=sum(x['final_objective']<y['final_objective'] for x,y in zip(a,b))
        sw=sum(y['final_objective']<x['final_objective'] for x,y in zip(a,b))
        paired.append(dict(function=name,pso_wins=pw,sa_wins=sw,ties=RUNS-pw-sw))
        print(name,summary[-2:],flush=True)
    csv_write(out/'runs.csv',rows);csv_write(out/'convergence.csv',traces)
    csv_write(out/'summary.csv',summary);csv_write(out/'paired_comparison.csv',paired)
    meta=dict(started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),
              python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),machine=platform.machine(),
              hardware_note='CPU model and RAM were not exposed to the sandbox.',
              timing='perf_counter_ns; includes search, fitness evaluations, bounds checks and history; excludes imports, shared candidate generation, file writes and charts. Single process; alternating algorithm order.',
              checks='Passed known optimum and non-optimum checks, same-seed replay, bounds/finite checks, exact evaluation count, monotone best-so-far and returned-vector objective checks.',
              measured_runs=len(rows),total_evaluations=BUDGET*len(rows),
              script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (out/'metadata.json').write_text(json.dumps(meta,indent=2))
    print(paired);print(meta['checks'])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path('results'))
    run(parser.parse_args().out)
