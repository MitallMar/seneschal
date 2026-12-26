#pragma once
#include "field.h"
// Pigment values are sRGB sample values in [0,255]. No baked key light.
enum Mat {Skin,SkinDark,Nose,Mouth,Tongue,Tooth,Claw,EyeBlack,Iris,Glint,HornGold,
    HornLight,HornDark,RidgeSkin,Pad,Lip,EarInside,Gum,Fang,Brow};
enum Part {Body,Fore,Hind,PawFore,PawHind,Head,Jaw,Ear,Plate,Ridge};
struct Coords {
    V p,n;
    float u,v;       // source loft coordinates
    float arc,span;  // metric distance along the fibre, circumference
    float ao,curv;
    int m,part;
};
struct Pigment {V colour;float rough,ao,relief;};
// Angular overlapping dabs in a periodic moving frame. Each mark has a
// polygonal tip, a dry edge and a broad face whose tone follows the undercoat.
inline float dab(float u,float arc,float span,float size,float ratio,float slope,int seed) {
    int count=max(5,int(span/size+.5f));
    float X=u*count,Y=arc/(size*ratio);
    int ix=(int)floorf(X),iy=(int)floorf(Y);
    float colour=0;
    for(int j=iy-1;j<=iy+1;j++)for(int i=ix-1;i<=ix+1;i++){
        uint32_t h=hash31((i%count+count)%count,j,seed);
        float y=Y-j-.2f-.6f*float(h&255)/255;
        float x=X-i-.2f-.6f*float((h>>8)&255)/255;
        float rnd=float((h>>16)&255)/255;
        y*=1.24f+.51f*rnd;
        x=(x+y*(slope+.76f*rnd-.38f))*(1.68f+.87f*rnd);
        float d=max(abs(x)*.81f+abs(y)*.49f,max(abs(y)+.37f*abs(x+.16f),.96f*x+.67f*y));
        float a=ramp(.96f,.86f-rnd*.10f,d);
        float tone=(float(h>>24)/255-.5f)*2;
        float brush=tone+.18f*x-.13f*y+.21f*(x>.47f+.25f*y);
        colour=mix(colour,brush,a);
    }
    return colour;
}
inline Pigment paint(const Coords& s){
    V p=s.p,n=s.n;
    int m=s.m,part=s.part;
    bool horn=m==HornGold||m==HornLight||m==HornDark||m==Brow;
    bool ivory=m==Fang||m==Claw||m==Tooth;
    bool eye=m==EyeBlack||m==Iris||m==Glint;
    bool leg=part==Fore||part==Hind;
    float side=abs(p.x), up=n.z, h=p.z, u=s.u, v=sat(s.v);
    float scale=part==Head||part==Jaw?1.39f:leg?1.1f:1;
    if(horn||ivory||part==PawFore||part==PawHind)scale*=1.22f;
    // Curl on the muscle and stretch of the horn. The periodic frame closes the hidden seam.
    float broad=noise(p*9.2f), twist=noise(p*21.6f+V{2.3f,1.2f,4.4f});
    float angle=tau*u+(.13f*broad+.062f*twist)*(horn?.5f:1);
    float r=max(.008f,s.span/tau)*scale;
    V q={cosf(angle)*r,sinf(angle)*r,s.arc*scale};
    q.z+=.028f*twist+.012f*broad;
    q.x+=.005f*twist; q.y-=.008f*twist;
    float a=facet(q*V{26,26,10}+V{3.1f,6.6f,1.9f});
    float b=facet(q*V{58,58,27}+V{7.3f,5.7f,9.1f});
    float c=facet(q*V{126,126,60}+V{4.2f,7.1f,4.9f});
    float dry=facet(q*V{273,273,120}+V{7.8f,1.4f,6.1f});
    float grain=noise(p*532.f);
    float pressure=.53f*a+.31f*b+.16f*c;
    float ridge=ramp(.22f,.28f,pressure+.054f*dry);
    float trace=gauss((.21f-pressure-.024f*dry)*52);
    float light=(.65f+.35f*twist)*ramp(.42f,.51f,b+.18f*dry+.22f*a);
    float depth=ramp(-.17f,-.21f,pressure+.06f*c);
    float stroke=a*11.6f+b*8.6f+c*6.9f+dry*4.25f+grain*1.95f+
            ridge*6.7f+trace*2.6f+light*6.4f-depth*4.9f;
    float k=s.curv, convex=ramp(.07f,.52f,k), groove=ramp(-.015f,-.31f,k);
    float ao=s.ao;
    float W=horn?.022f:leg?.043f:.035f;
    if(part==Head||part==Jaw)W=.0135f;
    if(part==PawFore||part==PawHind||ivory)W=.009f;
    float tilt=horn?.095f:leg?.25f*sinf(h*8.6f):.32f*cosf(p.y*11);
    float coord=u+.0075f*broad+.0023f*twist+.00032f*c;
    float arm=s.arc+.009f*broad+.0015f*twist;
    float large=dab(coord,arm,s.span,W,2.14f,tilt,7);
    float fine=dab(coord,arm,s.span,W*.41f,2.3f,tilt,91);
    float nib=dab(coord,arm,s.span,W*.19f,3.8f,tilt,131);
    stroke=stroke*.46f+large*17.6f+fine*9.9f+nib*6.9f;
    stroke+=5.9f*ramp(.28f,.32f,large+.24f*nib)-6.3f*ramp(-.36f,-.41f,large+.2f*fine);
    float rough=.72f+.062f*twist-.05f*pressure+.023f*grain;
    V colour={136,85,87},direction={1,.84f,.79f};
    float relief=.35f*a+.147f*b+.070f*c+.03f*dry+.014f*grain+.032f*ridge-.047f*depth;
    relief=.82f*relief+.137f*large+.07f*fine+.026f*nib;
    float ink=1, crease=0;
    if(m==Skin){
        colour=colour+V{10,4,0}*broad+V{8,5,4}*twist;
        if(part==Body){
            float tail=ramp(-.55f,-.72f,p.y);
            // Countershading, a narrow wine streak along the flank, warm breast.
            float dorsal=ramp(-.03f,.91f,up+.1f*pressure);
            float ventral=ramp(-.35f,-.91f,up+.06f*twist);
            float mantle=gauss((h-.805f-.087f*p.y-.067f*sinf(9*p.y)+.015f*a)/.062f);
            float throat=gauss((p.y-.545f)*6.f)*gauss((h-.664f)*7.f);
            colour=colour+V{5,6,9}*dorsal-V{17,12,10}*mantle+V{6,4,0}*throat-
                   V{18,13,12}*ventral+V{3,5,6}*tail;
            colour=colour-V{14,10,9}*ramp(.87f,.62f,h+.034f*a);
            float ribs=(p.y+.56f*h-.025f*broad)*9.7f;
            float tension=gauss((p.y-.11f)/.22f)*gauss((h-.724f)/.12f)*ramp(.4f,.83f,abs(n.x));
            crease=gauss((frac(ribs)-.47f)*11.f)*tension;
            colour=colour+gray((3.2f*cosf(ribs*tau)-10*crease)*tension);
            relief+=.66f*cosf(ribs*tau)*tension-.19f*crease;
        }else if(leg){
            float main=ramp(.32f,.65f,h),sinew=gauss((h-.39f)/.25f);
            float strand=tau*(u-.042f*sinf(h*10.4f)+.008f*twist);
            float fibre=cosf(strand*5+.62f*sinf(7*h));
            float muscle=cosf(strand*3-.4f*sinf(h*12.3f));
            float fold=ramp(-.66f,-1,fibre);
            float outer=ramp(.01f,.75f,abs(n.x));
            float torso=part==Fore?.34f:-.39f;
            float hx=part==Fore?.21f:.42f;
            main*=gauss((h-.7f)/.183f);
            float Y=(p.y-torso+hx*(h-.69f))+.008f*b+.024f*sinf(h*20.8f);
            float tendonA=Y-.098f+.054f*cosf(13*h);
            float tendonB=Y+.083f-.035f*sinf(9*h);
            float incision=(gauss(tendonA/.012f)+gauss(tendonB/.009f))*main*outer;
            float high=(gauss((tendonA+.026f)/.027f)+gauss((tendonB-.022f)/.02f))*main*outer;
            colour=colour+V{18,13,11}*high-V{6,4,4}*incision;
            relief+=.95f*high-.84f*incision;
            float contrast=outer*(.68f*main+sinew);
            colour=colour+V{6,4,3}*outer+gray(contrast*(fibre*4.1f+muscle*4-fold*9));
            colour=colour-V{10,8,7}*ramp(.87f,.56f,h+.018f*broad);
            float ankle=ramp(.21f,.075f,h+.01f*twist);
            colour=mix(colour,V{83,60,63},ankle);
            float bend=part==Fore?.176f:.287f;
            crease=gauss((h-bend-.008f*twist)/.032f)*gauss((frac(h*68+twist*.39f+u*3)-.5f)*8)*.48f;
            relief+=(.55f*fibre+.48f*muscle-.29f*fold)*contrast-.23f*crease;
        }
        if(part==Head||part==Jaw||(part==Body&&p.y>.58f)){
            V trunk=colour;
            float skinRelief=relief;
            float snout=ramp(.91f,1.082f,p.y+.011f*twist);
            float bridge=gauss(side/.026f)*ramp(.05f,.85f,n.z);
            colour=mix(colour,V{97,73,75},snout)+V{22,14,12}*bridge;
            colour=colour+V{13,8,7}*gauss((p.y-.837f)/.062f)*ramp(.45f,.86f,abs(n.x));
            float roll=(p.y+.23f*(p.z-.76f)+.29f*side+.006f*twist+.003f*c)*45;
            float curl=gauss((p.y-1.026f)/.035f)*ramp(.27f,.77f,n.z+.14f);
            float orbit=h-.811f+.47f*(p.y-.865f)-.002f*b;
            float cheek=gauss((p.y-.862f)/.055f)*ramp(.033f,.072f,side);
            float liner=gauss(orbit/.019f)*cheek;
            float lid=gauss((orbit+.039f)/.012f)*cheek;
            float lidEdge=gauss((orbit+.030f)/.007f)*cheek;
            float jowl=gauss((orbit+.061f)/.013f)*ramp(.042f,.077f,side)*gauss((p.y-.80f)/.071f);
            float slash=gauss((orbit+.044f-.28f*(p.y-.829f))/.0038f)*cheek;
            colour=colour-V{57,35,34}*liner+V{16,12,10}*lid-V{16,13,10}*lidEdge+
                   V{18,11,8}*jowl-V{12,9,7}*slash;
            relief+=.42f*lid-.53f*lidEdge+.73f*jowl-.26f*slash;
            crease=gauss((frac(roll)-.38f)*6)*curl*.73f;
            colour=colour-gray(18*crease);
            relief+=.31f*(sinf(roll*tau)*.55f*curl-crease);
            if(part==Body){
                float weight=ramp(.58f,.78f,p.y);
                colour=mix(trunk,colour,weight);relief=mix(skinRelief,relief,weight);
            }
        }else if(part==Ear){
            colour=mix(V{92,60,66},V{57,42,48},ramp(.15f,.85f,v)); rough=.6f;
        }
    }else if(horn){
        V base = m==HornLight?V{227,186,139}:m==HornDark?V{203,133,66}:m==Brow?V{236,166,83}:V{229,155,73};
        float grooveDir=facet(q*V{213,213,11}+V{1,2,3});
        float band=s.arc*67+1.63f*broad+.17f*b+.048f*dry;
        float lamina=.5f+.5f*cosf(band*3.14159265f);
        float fissure=ramp(.75f,.91f,lamina)*ramp(.11f,.61f,twist);
        // Worn flake edges and irregular amber chips. Avoid circumferential bands.
        float corner=abs(u-.485f+.034f*fine+.017f*nib);
        float brk=facet(q*V{23,23,36}+V{13,15,12});
        float broken=ramp(.78f,.28f,corner*7+brk+.16f*dry)*ramp(.26f,.58f,large+.29f*grain);
        float chip=ramp(.18f,.61f,k+.19f*c)*broken;
        float nick=ramp(.46f,.58f,abs(nib)+.21f*b)*ramp(.074f,.014f,corner)*ramp(.74f,.91f,abs(fine));
        float wear=sat(convex*(.48f+.31f*b+.34f*c)+.19f*ridge);
        float rim=ramp(.29f,.58f,k+.12f*c-.05f*dry);
        float tip=ramp(.7f,.985f,v);
        colour=base+V{12,11,8}*broad+V{10,9,8}*twist;
        colour=colour+V{13,15,12}*grooveDir+V{28,28,21}*wear+V{10,8,7}*tip-
               V{11,15,13}*fissure+V{19,23,27}*rim-V{37,32,28}*chip;
        // Planes on either side of the growth ridge retain separate ochres.
        float lip=ramp(.45f,.485f,u+.006f*b);
        float top=ramp(.535f,.57f,u+.006f*b);
        float stripe=gauss((u-.64f+.009f*b)/.016f);
        float edge=gauss((u-.501f+.004f*c)/.009f);
        float plane=ramp(.62f,.649f,u+.006f*c);
        float border=gauss((u-.878f+.004f*c)/.012f);
        colour=colour-V{45,37,29}*(1-lip)-V{18,14,9}*(1-top)
               -V{10,8,7}*plane+V{23,25,26}*stripe+V{46,49,39}*edge+V{31,31,26}*border;
        colour=colour-V{25,22,17}*ramp(.08f,-.65f,n.z);
        colour=colour-V{49,42,37}*nick+V{31,24,17}*broken;
        // Two shallow asymmetric flakes on the outer edge of each supraorbital shield.
        if(m==Brow){
            float d=(p.y-(p.x<0?.842f:.874f))/.011f;
            float e=(p.y-(p.x<0?.897f:.824f))/.006f;
            float line=min(abs(d-.28f)+.28f*d,abs(e+.19f)-.17f*e);
            float flake=line+(u-.402f)*10+.108f*c+.037f*dry;
            float cut=ramp(.94f,.84f,flake)*ramp(.34f,.41f,u);
            float brokenEdge=gauss((flake-.945f)/.108f)*ramp(.351f,.42f,u);
            colour=colour-V{49,39,26}*cut+V{58,49,39}*brokenEdge;
            relief+=.157f*brokenEdge-.336f*cut;
        }
        float shore=m==Brow?.41f:.404f;
        float rimEdge=u-shore+.011f*c+.004f*dry+.021f*broken;
        float dirt=ramp(.015f,-.004f,rimEdge);
        float keel=ramp(.011f,.023f,abs(u-.700f+.005f*b));
        colour=colour-V{19,16,11}*keel;
        colour=mix(colour,colour*V{.81f,.66f,.53f}+V{8,5,4},dirt);
        colour=colour+V{49,41,33}*gauss((rimEdge-.017f)/.009f);
        relief+=.262f*gauss((rimEdge-.013f)/.018f)-.091f*dirt;
        relief-=.55f*nick;
        relief+=.65f*stripe+.325f*edge-.5f*border;
        direction={.94f,1,.89f};
        relief=.64f*relief+.061f*grooveDir-.065f*fissure-.198f*chip+.036f*rim;
        relief*=.42f+.58f*ramp(.005f,.135f,min(v,1-v));
        rough=.49f-.098f*wear-.053f*rim+.061f*a+.047f*grooveDir-.034f*tip;
        ink=1.09f;
    }else if(m==RidgeSkin){
        colour=V{133,87,94}+V{10,7,8}*broad+V{18,14,12}*v+V{11,8,8}*convex;
        colour=colour-V{58,41,38}*ramp(.57f,.19f,v+.025f*a)-V{35,26,23}*ramp(.52f,-.1f,n.z);
        colour=colour-V{16,13,11}*gauss((v-.52f+.017f*twist)/.04f);
        colour=colour+V{36,28,26}*gauss((v-.859f+.026f*c)/.049f);
        float scaleEdge=gauss((abs(u-.5f)-.236f+.009f*b)/.031f)*ramp(.23f,.51f,v);
        colour=colour+V{21,15,12}*scaleEdge-V{9,7,5}*ramp(.07f,.023f,abs(u-.5f));
        rough=.63f+.08f*pressure; relief*=.74f;
    }else if(ivory){
        float root=ramp(.48f,.05f,v+.045f*c);
        float stripe=noise(q*V{316,316,11});
        colour=mix(m==Claw?V{203,169,137}:V{246,222,184},V{162,116,82},root*.73f);
        float stain=ramp(.57f,.24f,v+.077f*stripe+.106f*broad+.027f*c)*ramp(-.91f,.41f,stripe+.68f*twist);
        colour=colour+V{18,16,16}*stripe+gray(6*convex)-V{47,56,48}*stain;
        colour=colour*V{.9f,.892f,.873f};
        ink=.37f;
        rough=(m==Claw?.46f:.31f)+.07f*root+.05f*stripe;
        relief=.17f*relief+.025f*stripe;
    }else if(eye){
        colour=m==Iris?V{255,142,24}:m==Glint?V{255,250,227}:V{28,16,17};
        if(m==Iris)colour=colour+V{16,30,9}*facet(q*V{690,690,36});
        rough=.18f;ao=.89f+.11f*ao;relief=0;ink=.068f;
    }else if(m==SkinDark||m==Pad||m==EarInside){
        colour=m==EarInside?V{67,43,47}:m==Pad?V{74,49,49}:V{85,61,65};
        if(part==PawFore||part==PawHind){
            colour=colour+V{14,10,9}*ramp(.02f,.078f,h)+V{9,7,6}*ramp(.5f,.95f,v);
        }
        rough=.68f+.09f*c; relief*=.58f;ink=.73f;
    }else if(m==Nose){
        float grain2=facet(p*415);
        float pore=ramp(-.35f,-.58f,grain2);
        colour=V{62,45,46}+gray(8*grain2-13*pore);
        rough=.42f+.08f*grain2; relief=.057f*grain2-.036f*pore;ink=.61f;
    }else{
        colour=m==Lip?V{76,43,43}:m==Tongue?V{168,77,69}:m==Gum?V{137,63,56}:V{82,38,33};
        colour=colour+V{16,7,9}*broad;
        rough=(m==Lip?.51f:.41f)+.049f*twist; ink=.51f; relief*=.29f;
    }
    colour=colour+direction*(ink*(stroke+6.5f*convex-11.f*groove-7.5f*crease));
    // A restrained pigment wash survives unlit previews. AO remains a separate physical channel.
    colour=colour*(1-(1-ao)*(eye?.06f:ivory?.12f:.274f));
    if(horn) colour=colour*(m==HornLight?V{.827f,.818f,.78f}:V{.866f,.81f,.743f});
    else if(!eye&&!ivory) colour=colour*V{.834f,.859f,.877f};
    return {vmin(gray(255),vmax(gray(7),colour)),sat(rough),sat(.23f+.77f*ao),relief};
}
