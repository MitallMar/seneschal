"""E05 sRGB, roughness and metallic. Same coordinates on both meshes."""
# Socket and slabs, honed edge, oxide, fastenings, wood, hide, binding, joint.
PALETTES={
    'river':(
        ((125,130,130,.45,.65),(215,220,218,.31,.76),(77,73,67,.53,.57),(161,113,63,.41,.62),
         (189,139,82,.61,0),(107,57,38,.59,0),(152,93,51,.55,0),(42,39,35,.64,.26)),
        ((73,88,102,.4,.65),(206,215,221,.31,.72),(45,50,59,.49,.5),(162,114,64,.41,.6),
         (148,86,48,.61,0),(61,48,41,.59,0),(105,77,51,.53,0),(42,39,35,.64,.26))),
    'grove':(
        ((51,91,67,.46,.38),(218,220,182,.34,.68),(48,57,44,.51,.49),(186,137,64,.39,.61),
         (181,138,69,.65,0),(69,49,32,.59,0),(134,103,63,.57,0),(25,32,28,.64,.16)),
        ((108,61,44,.46,.39),(233,198,147,.34,.69),(59,42,37,.48,.54),(187,117,57,.39,.62),
         (131,65,41,.61,0),(76,39,30,.59,0),(159,96,60,.55,0),(35,21,19,.64,.13))),
    'rift':(
        ((57,78,112,.36,.61),(198,220,234,.27,.76),(38,45,57,.48,.52),(210,139,66,.35,.72),
         (85,49,37,.55,0),(62,38,34,.57,0),(151,77,43,.5,0),(18,25,32,.67,.23)),
        ((100,99,106,.39,.54),(229,226,216,.3,.76),(44,40,44,.47,.52),(169,81,39,.4,.67),
         (125,71,40,.61,0),(90,49,39,.58,0),(186,140,84,.53,0),(28,22,30,.6,.23)))
}

def grain(np,smooth,noise,recipe,special,m,x,y,z,scale,medium,matte,rand,rgb,depth,finish):
    shape=recipe['shape']
    h=z-recipe['reach']
    if m==0 and shape=='grove':
        # Fibres turn with the hooked blade, becoming almost horizontal at the root.
        X=x*167/recipe['blade']
        Z=h*164/recipe['drop']
        curve=X-.00345*Z**2+.13*Z+1.6*medium+2.7*scale
        bundle=np.sin(curve*.305+np.sin(.08*Z)+2*scale)
        hair=noise(.71*curve,.032*Z)
        stripe=smooth(bundle+.15*matte,.73,1.18)*smooth(-scale,-1.,.72)
        v=np.float32((64.,53.,19.) if special else (62.,61.,29.))
        rgb+=stripe[:,None]*v+(hair*10+bundle*7)[:,None]
        depth+=hair*.08+stripe*.16
        finish-=stripe*.068
    elif m==0 and shape=='rift':
        # Fold lines in individual split plates, cut by pale mineral seams.
        slab=x*178/recipe['blade']
        slope=np.where(h>24.,-.36,.19)
        joint=-96+slope*(h-24)
        shift=np.where(slab<joint,0.,np.where(slab<-55,28.,7.))
        f=h+.43*slab+.19*y+2.9*scale+1.6*medium+.29*matte+shift
        layer=np.sin(.17*f+.62*scale)
        line=1.-smooth(abs(np.sin(.115*f)),.022,.19)
        thin=1.-smooth(abs(np.sin(.42*f+.65)),.008,.111)
        rgb+=(layer*13+line*46+thin*24+shift*.78)[:,None]*np.float32((.8,.96,1.))
        depth+=.102*line+.06*thin
        finish+=.025*layer-.055*line
    elif m==0 and shape=='river':
        # Patches of forging scale beneath the brighter cutting bevel.
        stain=smooth(scale-.38*matte+.23*rand,.22,1.4)
        rgb-=stain[:,None]*np.float32((21.,28.,33.))
        finish+=stain*.065
    elif m==1:
        grind=noise(.038*x+.02*h,1.16*h-.18*x)
        rgb+=8*grind[:,None]
        depth+=.045*grind
    elif m==3:
        oxide=smooth(scale+.46*matte-.71*medium,.61,1.36)
        rgb-=oxide[:,None]*np.float32((46.,12.,-8.))
    return rgb,depth,finish
