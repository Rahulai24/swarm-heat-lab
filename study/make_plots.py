"""Create report figures from saved results. Run: python make_plots.py --results results --out figures"""
import argparse,csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def plots(root,out):
    out.mkdir(parents=True,exist_ok=True)
    runs=list(csv.DictReader((root/'runs.csv').open()))
    traces=list(csv.DictReader((root/'convergence.csv').open()))
    colors={'PSO':'#17618A','SA':'#B55C16'}
    plt.rcParams.update({'font.family':'DejaVu Serif','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2})
    def save(fig,name):
        fig.savefig(out/(name+'.png'),dpi=220,bbox_inches='tight')
        fig.savefig(out/(name+'.pdf'),bbox_inches='tight');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(8,3.5),constrained_layout=True)
    grid=np.arange(20,5001,20)
    for ax,name in zip(axes,('Sphere','Rastrigin')):
        for alg in ('PSO','SA'):
            series=[]
            for rep in range(1,31):
                rows=[r for r in traces if r['function']==name and r['algorithm']==alg and int(r['run'])==rep]
                h=np.array([[int(r['evaluations']),float(r['best'])] for r in rows])
                v=h[np.searchsorted(h[:,0],grid,side='right')-1,1];series.append(v)
            q1,med,q3=np.quantile(series,[.25,.5,.75],axis=0)
            ax.plot(grid,np.maximum(med,1e-16),label=alg,color=colors[alg],lw=1.8)
            ax.fill_between(grid,np.maximum(q1,1e-16),np.maximum(q3,1e-16),color=colors[alg],alpha=.18)
        ax.axhline(1e-3,color='black',ls=':',lw=1,label='Success target')
        ax.set(title=name,xlabel='Objective evaluations',ylabel='Best objective (log scale)',yscale='log',ylim=(1e-16,100),xlim=(0,5000));ax.legend(fontsize=8)
    save(fig,'convergence')
    fig,axes=plt.subplots(1,2,figsize=(8,3.1),constrained_layout=True)
    for ax,name in zip(axes,('Sphere','Rastrigin')):
        data=[np.array([float(r['final_objective']) for r in runs if r['function']==name and r['algorithm']==a]) for a in ('PSO','SA')]
        bp=ax.boxplot([np.maximum(a,1e-32) for a in data],tick_labels=['PSO','SA'],patch_artist=True,showfliers=False)
        for patch,c in zip(bp['boxes'],colors.values()):patch.set_facecolor(c);patch.set_alpha(.3)
        for i,(vals,alg) in enumerate(zip(data,('PSO','SA')),1):
            jitter=np.random.default_rng(i).uniform(-.09,.09,len(vals));ax.scatter(i+jitter,np.maximum(vals,1e-32),s=13,alpha=.65,color=colors[alg])
        ax.axhline(1e-3,color='black',ls=':',lw=1)
        ax.set(title=name,yscale='log',ylabel='Final objective (log scale)',ylim=(1e-33,1))
    save(fig,'final_distribution')
    fig,ax=plt.subplots(figsize=(8,2.8),constrained_layout=True)
    xs=np.arange(2);width=.3
    for ai,alg in enumerate(('PSO','SA')):
        arr=[np.array([float(r['runtime_ms']) for r in runs if r['function']==n and r['algorithm']==alg]) for n in ('Sphere','Rastrigin')]
        q1,med,q3=np.array([np.quantile(a,[.25,.5,.75]) for a in arr]).T
        bars=ax.bar(xs+(ai-.5)*width,med,width,label=alg,color=colors[alg],yerr=np.array([med-q1,q3-med]),capsize=4)
        ax.bar_label(bars,fmt='%.2f',padding=6,fontsize=10)
    ax.set(xticks=xs,xticklabels=['Sphere','Rastrigin'],ylabel='Runtime per run (ms)',ylim=(0,47),title='Measured runtime at 5,000 evaluations');ax.legend()
    save(fig,'runtime')
    fig,axes=plt.subplots(1,2,figsize=(8,3.4),constrained_layout=True)
    lims=[(-5.12,5.12),(-.06,.06)]
    for ax,lim,title in zip(axes,lims,['Rastrigin landscape','Final solutions near the optimum']):
        u=np.linspace(*lim,350);xx,yy=np.meshgrid(u,u)
        z=xx**2+yy**2+10*(2-np.cos(2*np.pi*xx)-np.cos(2*np.pi*yy))
        ax.contourf(xx,yy,z,levels=20,cmap='Greys',alpha=.65)
        for alg,marker in [('PSO','o'),('SA','x')]:
            subset=[r for r in runs if r['function']=='Rastrigin' and r['algorithm']==alg]
            ax.scatter([float(r['x1']) for r in subset],[float(r['x2']) for r in subset],s=24,c=colors[alg],marker=marker,label=alg)
        ax.scatter([0],[0],marker='*',s=100,facecolors='none',edgecolors='black',label='Known optimum',zorder=5)
        ax.set(title=title,xlabel='x₁',ylabel='x₂',xlim=lim,ylim=lim,aspect='equal');ax.legend(fontsize=7,loc='upper right')
    save(fig,'solutions')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',type=Path,default=Path('results'));p.add_argument('--out',type=Path,default=Path('figures'))
    a=p.parse_args();plots(a.results,a.out)
