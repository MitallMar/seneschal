import pathlib,sys
from stats import read
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axs=plt.subplots(2,1,figsize=(10,5.6),sharex=True)
for ax,path,title,color in zip(axs,[pathlib.Path(sys.argv[1]),pathlib.Path('.')],["Cavern05","После исправления"],["#976040","#036965"]):
    item=read(path/"replay")[2606][3][1]
    times=[r[0]/60 for r in item["track"]]
    dist=[r[1] for r in item["track"]]
    ax.set_facecolor('#f2f5fa')
    ax.axhspan(0,.72,color='#ffe3d4')
    ax.axhline(.72,ls='--',color='#bf4e19')
    ax.plot(times,dist,color=color,linewidth=1.6)
    ax.set(xlim=(0,260),ylim=(0,2.4),ylabel='Дистанция, м')
    ax.set_title(title+'    /    минимум %.3f м    /    ниже 0,72 м суммарно %.1f с'%(item["minsep"],item["close_s"]),loc='left',pad=8,weight='bold',fontsize=11)
    for s in ax.spines.values():s.set_visible(False)
axs[-1].set_xlabel('Игровое время, с')
fig.suptitle("Маршрут 2606   ·   Расстояние между двумя ближайшими героями",fontsize=14,weight='bold')
fig.text(.065,.015,'График с шагом 10 кадров, верхняя граница 2,4 м. Минимум и время рассчитаны по всем кадрам.',fontsize=9)
fig.tight_layout(rect=(0,.035,1,1))
fig.savefig('before-after.png',dpi=140)
