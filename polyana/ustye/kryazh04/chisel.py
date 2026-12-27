"""Relief carved into the continuous cage. Functions use rest position, NOT posed pixels."""
from body import *
from forge.surface import power
import trimesh
from numpy import exp,sin,cos,sqrt,pi


def fade(x,a,b):
    return smooth((x-a)/(b-a))


def bell(x,c,w):
    return exp(-((x-c)/w)**2)


def ridges(t):
    return .44*sin(t)+.14*sin(2*t+.45)-.78*exp(-4.3*(1-cos(t-.54)))


def hide_detail(points):
    x,y,z=points.T
    side=np.sign(x)
    a=np.abs(x)
    # Raised scapular crest, diagonal channels and secondary loose folds toward the flank.
    arm=fade(a,.79,1.455)*fade(y,.08,-.57)
    hip=fade(y,.15,.74)*fade(z,1.61,.91)
    roots=fade(y,.18,-.56)*fade(a,1.38,.896)*fade(z,1.14,1.68)
    back=fade(y,-.71,-.01)*fade(y,1.62,1.23)*(1-.81*hip)
    wobble=.53*sin(6.7*y+5*a-3*z+side*.4)+.31*cos(9*z-2*x+8*y)+.16*sin(17*x+12*z)
    wrinkle=.18*sin(12*x+24*y+16*z)+.174*cos(19*z-6*a+14*y)
    # Load-bearing columns follow the long axis. Avoid bilateral texture clones.
    line=a-.645+.151*bell(y,-1.47,.45)-.052*z+.044*sin(6*y+.26*side)
    sculpt=.055*bell(line,0,.151)-.028*bell(line,-.216,.061)-.025*bell(line,.251,.069)
    sculpt+=.014*sin(19*line+2*wobble)+.011*ridges(26*(a-.12*y+.14*z)+1.62*wobble)
    crest=roots*sculpt
    # From the crest toward each elbow. Compressed skin on front, longer over extensor.
    scap=fade(a,.66,.98)*fade(a,1.76,1.47)*fade(y,.12,-.51)*fade(z,.91,1.34)
    band=1.51*a+.51*y+.48*z+.087*sin(y*5+side*.4)+.047*cos(z*5+a*2)
    shoulder=(.023*ridges(19*band+1.12*wobble)+.012*ridges(31*band+.63*wobble)) * scap
    # Bent elbow groove and lower layers.
    elbow=fade(z,.54,.842)*fade(z,1.73,1.14)
    wrist=bell(z,.405,.25)
    cross=z-.107*sin((a-1.42)*5+.23*side)+.125*(y+1.18)+.035*sin(8*y+4*z+side)
    loose=.018*ridges(cross*38.+wobble)*elbow
    loose+=.022*ridges((z+.07*y-.035*cos(7*x+y*4))*52+.36*wobble)*wrist
    loose+=.022*sin(20*(a+.19*z)+1.2*wobble)*bell(z,.78,.316)
    loose+=.007*sin(24*y+6*z-5*side)*fade(z,.15,.55)
    # Flank bands run over the loin, flowing down to the groin.
    skin=y+.088*(z-1.35)**2+.123*cos(a*3+1.3*z)+.079*sin(3.21*y+.67*a-1.53*z+.18*side)
    fold=.029*ridges(skin*27+.46*wobble)+.010*ridges(50*skin+.9*wobble)
    hock=.021*ridges(32*(z-.31*y+.14*sin(x*6.2))+.72*wobble)*hip
    ripple=.011*wrinkle+.013*wobble+.006*sin(33*y+15*z+10*a)+.007*cos(a*20-23*z+6*y)
    amp=fade(z,.194,.48)*fade(y,-2.05,-1.58)*fade(y,1.686,1.43)
    return amp*(crest+shoulder+arm*loose+fold*back+hock+ripple)


def sculpt(p,f):
    p=p.copy()
    # Protect the silhouette at the heel and pull loose flesh behind the receiving plate.
    x,y,z=p.T.copy()
    p[:,1]+=.025*fade(-y,1.84,2.09)
    p[:,2]+=.058*bell(y,-.912,.597)*fade(z,1.887,2.30)
    p[:,2]+=.053*bell(y,.684,.453)*fade(z,1.755,2.08)
    # The long load-bearing folds start in the neck recess and follow the deltoid.
    shoulder=fade(z,.77,1.47)*fade(abs(x),.41,.84)*fade(y,.244,-.34)
    k=abs(x)-.925-.34*(y+1.031)-.088*np.sin(y*4+.15*np.sign(x))
    p[:,2]+=shoulder*(.05*bell(k,-.153,.144)-.062*bell(k,0,.104)+.052*bell(k,.216,.145))
    p[:,0]+=np.sign(x)*shoulder*(.031*bell(k,-.193,.116)-.038*bell(k,0,.122))
    # The paired crests taper rearwards and stay higher than the loin.
    cleft=bell(x,0.,.291)*fade(z,1.32,1.604)*bell(y,-.98,.792)
    p[:,2]-=.082*cleft
    p[:,2]+=bell(x,0.,.12)*.014*fade(z,1.44,1.66)
    # Lift the short rear tuft above the silhouette.
    p[:,2]+=.112*fade(y,1.353,1.652)*fade(z,1.253,1.574)
    # Broad wrists spread between the ends of the flexors and the pads. Add an
    # outer tendon and slightly offset each side instead of mirroring skin detail.
    side=np.sign(x)
    fore=fade(-y,.1,.78)*fade(abs(x),1.025,1.32)
    amount=bell(z,.36,.158)*fore
    p[:,0]+=(x-1.566*side)*.235*amount
    p[:,1]+=(y+1.058)*.201*amount-.039*amount
    p[:,0]+=side*.014*fore*bell(z,.72,.24)
    p[:,1]-=.021*bell(y,-1.318,.223)*bell(z,.873,.31)*fade(abs(x),1.0,1.446)
    ankle=fade(y,.62,.933)*bell(z,.311,.153)
    p[:,0]+=(x-.672*side)*.215*ankle
    p[:,1]+=(y-1.33)*.248*ankle
    # A quiet, low belly and a sweeping transition from the cheek into the thorax.
    p[:,2]-=.088*bell(y,-.115,.511)*fade(z,.913,.379)*fade(abs(x),1.,.51)
    p[:,2]+=.040*bell(y,.651,.541)*fade(z,1.146,.681)*fade(abs(x),.87,.431)
    p[:,1]-=.028*fade(y,.0,-.8)*fade(x,.84,1.47)*fade(z,.31,.89)
    p[:,0]+=.032*fade(y,1.26,1.57)
    p[:,2]+=.014*fade(y,1.31,1.635)
    # Distinct loads on the viewer-near side and the far side.
    p[:,0]-=.032*fade(z,.38,1.33)*bell(abs(x),1.48,.63)*fade(-y,.42,.865)
    p[:,2]+=.032*np.sign(x)*bell(abs(x),1.69,.359)*fade(z,.545,1.097)*fade(-y,.38,.85)
    norm=np.asarray(trimesh.Trimesh(p,f,process=False).vertex_normals)
    off=hide_detail(p)
    # Isotropic Laplacian pass for the skin displacement prevents edge aliasing on narrow quads.
    obj=trimesh.Trimesh(p,f,process=False)
    L=trimesh.smoothing.laplacian_calculation(obj,equal_weight=True)
    off=.60*off+.40*(L@off)
    p+=((.17+.083*elbow_mask(p))*off)[:,None]*norm
    return p


def elbow_mask(p):
    return bell(p[:,2],.791,.538)*fade(-p[:,1],.21,.57)


def toes(spec):
    result=[]
    for side,key in ((1,"L"),(-1,"R")):
        for index in ("1","2"):
            front=index=="1"
            count=4 if front else 3
            x0,y0,base=(1.571,-1.057,.141) if front else (.686,1.310,.103)
            for toe in range(count):
                h=toe-(1.5 if front else 1.)
                t=1. if front else .73
                length=(.579-.043*(h+.17)**2+.016*cos(14*h+side))*t
                width=(.139+.01*cos(2*h))*t
                pitch=.037*sin(side*3+toe)
                if toe==4:
                    length=.229
                    width=.076
                outline=[]
                shift=side*(x0+h*.141*t)
                tip=side*(x0+h*.24*t+pitch*.34)
                if toe==4:
                    tip=side*1.993
                    shift=side*1.819
                theta=circle(16)
                for j,(u,k,ratio) in enumerate(((.012,.56,.98),(.105,1.13,.97),(.225,1.16,.93),(.382,1.143,.918),
                        (.53,1.128,.896),(.607,1.073,.85),(.667,1.049,.849),(.757,1.084,.85),
                        (.846,.973,.80),(.918,.805,.76),(.969,.576,.7),(.992,.32,.69))):
                    x=shift+(tip-shift)*u+width*k*power(sin(theta),.855)
                    y=y0-u*length+side*width*k*power(sin(theta),.88)*h*.128
                    a=.134*t*(1+.046*cos(h*1.67+.1*side))
                    z=a*(ratio/.86+power(cos(theta),.73)*k*.91)
                    z+=.073*t*(1-u)**1.92
                    z=np.maximum(z,.002+.017*t*fade(u,.70,1.))
                    outline.append(np.stack([x,y,z],1))
                rings=np.array(outline)
                body=np.concatenate([np.array([[shift,y0+.042,base]]),rings.reshape(-1,3),[[tip,y0-length,.087*t]]])
                m,n=rings.shape[:2]
                tri=[]
                for i in range(n):
                    j=(i+1)%n
                    tri.append([0,i+1,j+1])
                    for k in range(m-1):
                        l=1+n*k
                        tri.extend([[l+i,l+i+n,l+j+n],[l+i,l+j+n,l+j]])
                    tri.append([1+(m-1)*n+i,len(body)-1,1+(m-1)*n+j])
                obj=trimesh.Trimesh(body,np.array(tri),process=False)
                if obj.volume<0:obj.invert()
                attr=np.zeros((len(body),3))
                attr[1:-1,1]=np.repeat(np.arange(m)/(m-1),n)
                attr[-1,1]=1.
                result.append((f"toe.{key}{index}.{toe}","foot."+key+index,body,np.array(obj.faces),attr))
    return result
