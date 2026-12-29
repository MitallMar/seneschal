"""Two matching video rows. First the authored shapes, then the approximation.
The right half of each row is the original physical playback at matched sampling."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from film import *
def pack(art,folder,ref):
    folder.mkdir(exist_ok=True)
    media=folder/'four.mp4'
    if not media.exists():
        p=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-n','-f','rawvideo','-s','1800x1484','-pix_fmt','rgb24','-r','60','-i','-',
            '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-an','-c:v','libx264','-preset','veryfast','-crf','15','-threads','6','-g','15','-bf','0','-movflags','+faststart',str(media)],stdin=subprocess.PIPE)
        board=Image.new('RGB',(1800,1484),dark)
        for x in (0,914):
            for y in (0,742):board.paste(bg(886,742),(x,y))
        errors=[]
        try:
            for i in range(270):
                name='%04d.png'%i
                sheet=board.copy()
                a=read_rgba(art/'front'/name)
                b=cv.cvtColor(cv.imdecode(np.fromfile(art/'compressed'/name,dtype='uint8'),-1),cv.COLOR_BGRA2RGBA)
                for j in (0,1):
                    f=reduced(a[93:1007,j*1440+177:j*1440+1268],886,742)
                    g=Image.fromarray(cv.resize(b[46:503,j*720+88:j*720+634],(886,742),interpolation=cv.INTER_CUBIC))
                    sheet.paste(f,(914*j,0),f)
                    sheet.paste(g,(914*j,742),g)
                # Compare independent renders after resampling to the 200 px case.
                arr=np.asarray(sheet)[742:]
                pair=[cv.resize(arr[:,x:x+886],(153,128),interpolation=cv.INTER_AREA) for x in (0,914)]
                err=cv.absdiff(*pair)[27:106,35:120,:]
                errors.append((round(float(err.mean()),4),float(np.percentile(err,99))))
                p.stdin.write(sheet.tobytes())
        finally:
            p.stdin.close()
            assert p.wait()==0
        (folder/'image-diff.json').write_text(json.dumps(errors))
        print('ROI 200 px · median of frame MAE, worst frame MAE',np.median(np.array(errors)[:,0]),np.max(np.array(errors)[:,0]))
    import base64
    txtfile=Path(__file__).with_name('viewer.html').read_text(encoding='utf-8')
    for key,source in [('VIDEO',media),('REF',ref)]:
        txtfile=txtfile.replace('%%'+key+'%%',base64.b64encode(source.read_bytes()).decode('ascii'))
    (folder/'Compare.html').write_text(txtfile,encoding='utf8')
if __name__=='__main__':pack(*map(Path,sys.argv[1:4]))
