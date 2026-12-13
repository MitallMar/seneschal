"""Волны в круглом сосуде. СИ внутри расчёта, на выходе сантиметры Unreal."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.special import jnp_zeros, jv

FPS, N = 60, 181
R, DEPTH, STONE, HEIGHT = .175, .30, .016, .45
HIT = np.array([.034, -.015])
G = 9.81
TOUCH = 36 / FPS
SPEED = np.sqrt(2 * G * (HEIGHT - STONE))
NR, NA = 90, 200
TAU = np.pi * 2


def modes(r, theta, times, center, width, velocity, max_order=14):
    # Функции Бесселя с нулевой радиальной производной на стенке.
    # Начальный толчок вниз сглажен размером пятна контакта.
    out = np.zeros((len(times), NR, NA), np.float32)
    polar = np.arctan2(center[1], center[0])
    rad = np.linalg.norm(center)
    for m in range(max_order + 1):
        a = jnp_zeros(m, 30)
        k = a / R
        w = np.sqrt((G*k + 7.28e-5*k**3) * np.tanh(k*DEPTH))
        norm = np.pi*R**2 * (1-(m/a)**2)*jv(m,a)**2 / (2 if m else 1)
        proj = TAU*width**2 * jv(m,k*rad)*np.exp(-.5*(width*k)**2) / norm
        t = np.maximum(0, times[:, None])
        # Эффективные потери у стенок и в поверхностной плёнке.
        response = -velocity * proj * np.sin(w*t)/w * np.exp(-(1.45 + .000052*k*k)*t)
        radial = response @ jv(m, np.outer(k,r))
        out += radial[:,:,None] * np.cos(m*(theta-polar))
    return out


def beads(t, rng):
    # Скорость вылета задаётся долей скорости удара. Дальше свободный полёт.
    for i in range(32):
        angle = TAU * (i+rng.random())/32
        jet = i < 4
        dt = t - (rng.uniform(.115,.155) if jet else rng.uniform(.026,.06))
        vz = SPEED * (rng.uniform(.25,.36) if jet else rng.uniform(.12,.36))
        vr = SPEED * (rng.uniform(.01,.08) if jet else rng.uniform(.055,.185))
        z0 = STONE * (2.6 if jet else rng.uniform(.7,1.6))
        z = z0 + vz*dt - .5*G*dt**2
        radius = rng.uniform(.00085,.00215) * STONE/.016
        size = np.clip(np.minimum(dt/.012, z/.005),0,1)*radius
        dist = (.003 if jet else 1.24*STONE) + vr*dt
        pos = HIT + dist[:,None]*np.array([np.cos(angle),np.sin(angle)])
        size[np.linalg.norm(pos,axis=1)>R-radius]=0
        yield np.column_stack((pos, z)), size, vz-G*dt


def compute(dest):
    assert np.linalg.norm(HIT)+3*STONE < R
    times = np.arange(N)/FPS - TOUCH
    t = np.maximum(times,0)
    r = np.linspace(R/NR, R, NR)
    theta = np.arange(NA)*TAU/NA
    x,y = np.outer(r,np.cos(theta)),np.outer(r,np.sin(theta))
    d = np.hypot(x-HIT[0], y-HIT[1])/STONE
    phi = np.arctan2(y-HIT[1],x-HIT[0])
    h = modes(r,theta,t,HIT,.88*STONE,.48*SPEED)
    # Ближняя нелинейная часть удара аппроксимируется воронкой, венцом и струёй.
    # Объём поправки вычитается ниже, чтобы не создавать воду.
    u = t[:,None,None]*np.sqrt(G/STONE)
    def pulse(when, width):
        return (1-np.exp(-u*6))*np.exp(-((u-when)/width)**2)
    rim = 1+.17*np.sin(7*phi+.7)+.13*np.sin(11*phi)+.09*np.cos(17*phi-1)
    h += STONE*(1.9*pulse(1.05,.74)*rim*np.exp(-((d-1.11-.42*u)/.29)**2)
                -1.45*pulse(1.48,1.04)*np.exp(-d*d/1.1)
                +3.08*pulse(3.36,.74)*np.exp(-d*d/.26))
    # Вытеснение по объёму погружающейся сферы. После удара учитываем
    # сопротивление воды и плавучесть для камня плотностью 2650 кг/м³.
    vt2 = (2.65-1)*8*G*STONE/(3*.55)
    vt = np.sqrt(vt2)
    k = (SPEED-vt)/(SPEED+vt)
    b = G*(1-1/2.65)/vt
    travel = vt*(t+np.log((1-k*np.exp(-2*b*t))/(1-k))/b)
    z = np.where(times<0, HEIGHT-.5*G*np.maximum(0,times+SPEED/G)**2,
                 np.maximum(-DEPTH+STONE,STONE-travel))
    sub = np.clip(STONE-z,0,2*STONE)
    rise = sub**2*(STONE-sub/3)/R**2
    h += (rise - np.average(h.mean(2),axis=1,weights=r))[:,None,None]
    surf = np.empty((N,1+NR*NA,3),np.float32)
    surf[:,1:,0]=x.ravel()
    surf[:,1:,1]=y.ravel()
    surf[:,1:,2]=h.reshape(N,-1)
    surf[:,0,:]=surf[:,1:NA+1,:].mean(1)
    faces=[]
    for j in range(NA):
        a,b=1+j,1+(j+1)%NA
        faces.append((0,a,b))
        for _ in range(NR-1):
            faces.extend(((a,a+NA,b+NA),(a,b+NA,b)))
            a+=NA
            b+=NA
    parts=[surf]
    for pos,size,vz in beads(times,np.random.default_rng(413)):
        # Малые капли скрыты под поверхностью до отрыва и после возврата.
        pos[size==0]=[0,0,-.08]
        size=np.maximum(size,.00018)
        sphere = [[0,0,-1]]
        off=sum(a.shape[1] for a in parts)
        for i in range(1,6):
            lat=np.pi*(i/6-.5)
            for j in range(8):
                lon=TAU*j/8
                sphere.append([np.cos(lon)*np.cos(lat),np.sin(lon)*np.cos(lat),np.sin(lat)])
        sphere.append([0,0,1])
        for j in range(8):
            a,c=off+1+j,off+1+(j+1)%8
            faces.append((off,c,a))
            for _ in range(4):
                faces.extend(((a,c,c+8),(a,c+8,a+8)))
                a+=8
                c+=8
            faces.append((a,c,off+41))
        stretch=np.clip(1+.48*np.abs(vz),1,1.6)
        scale=size[:,None]*np.column_stack((stretch**-.5,stretch**-.5,stretch))
        parts.append(pos[:,None,:]+np.array(sphere)[None,:,:]*scale[:,None,:])
    v=np.concatenate(parts,axis=1).astype('f')*100
    assert np.isfinite(v).all() and not np.any(h[times<=0])
    assert np.max(np.abs(np.average(h.mean(2),axis=1,weights=r)-rise)) < 1e-7
    dest.mkdir(exist_ok=True,parents=True)
    np.savez(dest/'mesh.npz',v=v,f=np.array(faces,'i'),fps=FPS)
    meta=dict(fps=FPS,frames=N,hit=TOUCH,center=[-120.4,543.5,15],offset=(HIT*100).tolist(),
              z=(100*z+15).tolist(),rms_cm=(100*h.std((1,2))).tolist(),
              crest_cm=(100*h.max((1,2))).tolist(),speed=SPEED)
    (dest/'motion.json').write_text(json.dumps(meta))
    print(v.shape,'impact m/s',SPEED,'crest cm',100*h.max(),'tail rms mm',1000*h[-1].std())


if __name__ == '__main__':
    compute(Path(sys.argv[1]))
