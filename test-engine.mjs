import assert from 'node:assert/strict';
import {Experiment,makeConfig,objective,routeMetrics,distanceToSegment,maps} from './dist/engine.mjs';
assert.equal(objective('Sphere',[0,0]),0);assert.equal(objective('Rastrigin',[1,2]),5);
assert.equal(distanceToSegment({x:1,y:1},[0,0],[2,0]),1);
const world={start:[0,0],goal:[20,0],margin:0,obstacles:[{x:10,y:0,r:1}]};
assert.equal(routeMetrics([4,0,8,0,12,0,16,0],world).feasible,false);
assert.equal(routeMetrics([0,4,6,4,14,4,20,4],world).feasible,true);
for(const mode of ['landscape','path']) for(const f of ['Sphere','Rastrigin']) for(const n of [20,40,50]){
 const c=makeConfig({mode,function:f,n,budget:2000}),e=new Experiment(c).finish(),replay=new Experiment(c).finish();
 assert.equal(e.p.evals,2000);assert.equal(e.s.evals,2000);assert.equal(e.p.best,replay.p.best);assert.equal(e.s.best,replay.s.best);
 assert.equal(e.history[0].p.best,e.history[0].s.best);
 for(const side of ['p','s']){assert.deepEqual(e[side].bx,replay[side].bx);assert.equal(e.f(e[side].bx),e[side].best);for(let i=1;i<e.history.length;i++)assert.ok(e.history[i][side].best<=e.history[i-1][side].best);assert.ok(e[side].bx.every(v=>v>=e.lo&&v<=e.hi));}
}
for(const name of Object.keys(maps)){const c=makeConfig({mode:'path',world:{...makeConfig().world,obstacles:maps[name]}});const e=new Experiment(c).finish();console.log(name,'PSO',routeMetrics(e.p.bx,c.world).feasible,'SA',routeMetrics(e.s.bx,c.world).feasible);}
console.log('Passed deterministic replay, known optima, collision geometry, equal budgets, bounds, returned fitness and monotone archives.');
