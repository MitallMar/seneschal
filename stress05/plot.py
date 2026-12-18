from stats import read
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
a=read('replay')[2606][3][1]['track']
x,y=zip(*[(r[0]/60,r[1]) for r in a])
fig,ax=plt.subplots(figsize=(11,3.8))
ax.set_facecolor('#f3f6fa')
ax.axhspan(0,.72,color='#ffe0ca')
ax.axhline(.72,ls='--',color='#bf4e19',label='Порог 0,72 м')
ax.plot(x,y,color='#086580',linewidth=1.6,label='Ближайшая пара')
ax.text(0.99,.91,'Выше 2,4 м линия обрезана',transform=ax.transAxes,ha='right',color='#566171',fontsize=8)
ax.set(xlim=(0,max(x)),ylim=(0,2.4),xlabel='Игровое время, с',ylabel='Расстояние, м')
ax.set_title('Cavern05   /   Маршрут 2606   ·   Раздельные приказы',loc='left',pad=15,weight='bold')
ax.legend(frameon=False,ncol=2,loc='upper center')
for s in ax.spines.values():s.set_visible(False)
fig.tight_layout()
fig.savefig('separation.png',dpi=150)
