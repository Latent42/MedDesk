from pathlib import Path
import csv
import numpy as np
from sklearn.metrics import roc_auc_score,confusion_matrix
from scipy.stats import rankdata
root=Path(__file__).resolve().parent
results=[]
seen=set()
for name,total,pos in [('drishti',101,70),('rimone',485,172),('refuge',400,40)]:
    p=root/(name+'.csv')
    if not p.exists():continue
    rows=list(csv.DictReader(p.open()))
    if len(rows)!=total:
        print(name,"pending",len(rows))
        continue
    assert len(set(r['id'] for r in rows))==total
    y=np.array([int(r['label']) for r in rows])
    s=np.array([float(r['score']) for r in rows])
    assert y.sum()==pos and np.all((0<=s)&(s<=1))
    assert np.array_equal(s>=.5,[int(r['prediction']) for r in rows])
    ndup=0
    for r in rows:
        ndup+=int(r['sha256'] in seen)
        seen.add(r['sha256'])
    tn,fp,fn,tp=confusion_matrix(y,s>=.5).ravel().tolist()
    auc=roc_auc_score(y,s)
    rng=np.random.default_rng(20261226)
    b=np.hstack([rng.choice(s[y==k],(3000,(y==k).sum())) for k in (1,0)])
    ar=(rankdata(b,axis=1)[:,:pos].sum(1)-pos*(pos+1)/2)/(pos*(total-pos))
    low,high=np.quantile(ar,[.025,.975])
    assert abs(((s[y==1,None]>s[y==0]).mean()+.5*(s[y==1,None]==s[y==0]).mean())-auc)<1e-8
    result=dict(dataset=name,n=total,positive=pos,negative=total-pos,TP=tp,FN=fn,TN=tn,FP=fp,sensitivity=tp/pos,specificity=tn/(total-pos),FNR=fn/pos,AUC=auc,low95=low,high95=high,accuracy=(tp+tn)/total,exact_repeats=ndup)
    results.append({k:round(float(v),6) if isinstance(v,float) else v for k,v in result.items()})
    print(results[-1])
if results:
    with (root/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0])
        w.writeheader()
        w.writerows(results)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve
if len(results)==3:
    fig,axes=plt.subplots(1,3,figsize=(13,5.1))
    for ax,d,title in zip(axes,results,['Drishti-GS','RIM-ONE DL','REFUGE • labelled subset']):
        rows=list(csv.DictReader((root/(d['dataset']+'.csv')).open()))
        x,y,_=roc_curve([int(r["label"]) for r in rows],[float(r["score"]) for r in rows])
        ax.plot([0,1],[0,1],'--',color='#9baeba',lw=1)
        ax.plot(x,y,color='#00776e',lw=2)
        ax.scatter(1-d['specificity'],d['sensitivity'],color='#da552b',s=56,zorder=3,clip_on=False)
        ax.set(xlim=(0,1),ylim=(0,1),aspect='equal',xlabel='False positive rate')
        ax.set_title(title+'   /   n = '+str(d['n']),loc='left',fontsize=12,color='#172e46',pad=12)
        ax.text(.035,.05,"AUC %.3f   [%.3f, %.3f]"%(d['AUC'],d['low95'],d['high95']),transform=ax.transAxes,color='#172e46',bbox=dict(facecolor='white',alpha=.92,edgecolor='none'))
        ax.spines[['top','right']].set_visible(False)
        ax.grid(alpha=.14)
    axes[0].set_ylabel('Sensitivity')
    fig.suptitle('MedGemma 2 Q8   /   Glaucoma classification',x=.065,ha='left',fontsize=17,fontweight='bold',color='#172e46')
    fig.subplots_adjust(left=.065,right=.98,wspace=.25,top=.83,bottom=.18)
    fig.text(.065,.035,'Orange dot: fixed threshold 0.50      |      Dashed line: chance      |      95% CI: 3,000 image-level stratified bootstrap replicates',color='#455f73')
    fig.savefig(root/'roc.png',dpi=160)
