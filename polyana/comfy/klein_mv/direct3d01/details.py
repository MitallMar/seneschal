"""Matched magnified crops from the original render resolution."""
from publish import root, new, label, tile, gold, soft, ink
# (case, camera, crop centre, square side, label)
regions=[
    (1,"F",720,425,370,"Кромка · гарда"),
    (2,"F",720,440,488,"Дозор · гарда"),
    (3,"F",820,605,1110,"Старший дозор · защита кисти"),
    (4,"B",720,720,1080,"Спуск · оборот"),
    (5,"F",720,720,895,"Глубокий спуск · умбон"),
    (6,"F",890,915,720,"Шлем · нащёчник"),
    (7,"L",720,1035,790,"Берег · полотно в профиль"),
    (7,"F",720,1070,690,"Берег · полотно анфас")]
def plate():
    page=new(1700,1990)
    label(page,32,49,"Устье    /    Детали формы",38,ink,True)
    label(page,1665,49,"В каждой паре слева Pixal3D, справа Direct3D-V3 1.1",22,soft,False,"rm")
    for j,(i,k,x,y,w,title) in enumerate(regions):
        left=32+(j%2)*834
        top=100+(j//2)*470
        label(page,left,top+19,title,24,gold,True)
        for q,p in enumerate(["before","after"]):
            tile(page,left+q*403,top+48,400,400,root/f"case{i}"/p,k,(x-w//2,y-w//2,x+w//2,y+w//2))
    page.save(root/"details.jpg",quality=96,subsampling=0)
if __name__=="__main__": plate()
