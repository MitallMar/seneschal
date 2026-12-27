"""Lossless sequences, one bounded invocation per chapter. Recheck the encoded stream separately."""
from exhibit import *
import time
CHAPTERS=[300,210,240,240,240,360,240,240,300,210,240,384,240,300]
TOTAL=sum(CHAPTERS)

def run(work,proj,dest,mode):
    sync(proj)
    shutil.copyfile(HERE/'director.gd',proj/'stage/director.gd')
    if mode=='resume':
        assert dest.is_dir() and not (dest.parent/'pending').exists()
    else:dest.mkdir(parents=True,exist_ok=False)
    tmp=dest.parent/(dest.name+'-rgb')
    if mode!='test':tmp.mkdir(exist_ok=True)
    for i in (['test'] if mode=='test' else range(len(CHAPTERS))):
        if mode=='resume':
            first=sum(CHAPTERS[:i])
            last=first+CHAPTERS[i]
            exists=[(dest/f'{k:05}.png').is_file() for k in range(first,last)]
            if all(exists):
                assert (proj/(dest.name+'_'+str(i)+'.exit')).read_text().strip()=='0'
                continue
            assert not any(exists),'Move the entire interrupted chapter to a retained work folder before resuming'
        args=['--windowed','--single-window','--position','-4600,-3000','--resolution','1920x1080',
              '--disable-vsync','--script','res://director.gd','--',dest.as_posix(),str(i)]
        count=70 if i=='test' else CHAPTERS[i]
        if i!='test':
            raw=tmp/(str(i)+'.rgb')
            assert not raw.exists()
            args.append(raw.as_posix())
        start=time.monotonic()
        cmd=[str(exe(work)),'--audio-driver','Dummy','--path',str(proj/'stage'),*args]
        env=dict(os.environ,TEMP=str(proj/'tmp'),TMP=str(proj/'tmp'))
        tag=dest.name+'_'+str(i)
        result=subprocess.run(cmd,capture_output=True,timeout=900,env=env,cwd=proj,creationflags=subprocess.CREATE_NO_WINDOW)
        (proj/(tag+'.out')).write_bytes(result.stdout)
        (proj/(tag+'.err')).write_bytes(result.stderr)
        (proj/(tag+'.exit')).write_text(str(result.returncode))
        assert not result.stderr.strip() and result.returncode==0
        lines=result.stdout.decode('utf8',errors='replace')
        assert 'ERROR:' not in lines and f'MOVIE {TOTAL} {count}' in lines.splitlines()
        if i!='test':
            assert raw.stat().st_size==1920*1080*3*count
            subprocess.run(['ffmpeg','-n','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
                '-framerate','60','-i',str(raw),'-start_number',str(sum(CHAPTERS[:i])),'-compression_level','1',
                '-threads','4',str(dest/'%05d.png')],check=True)
        print(i,count,round(time.monotonic()-start,1),flush=True)
    if mode!='test':assert sorted(f.name for f in dest.iterdir())==[f'{k:05}.png' for k in range(TOTAL)]

def encode(path,dst):
    subprocess.run(['ffmpeg','-n','-loglevel','error','-framerate','60','-i',str(path/'%05d.png'),
        '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-an','-vcodec','libx264','-threads','6',
        '-preset','medium','-crf','15','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709',str(dst)],check=True)
    cmd=['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,r_frame_rate,duration','-of','json',str(dst)]
    info=json.loads(subprocess.check_output(cmd))
    video,=info['streams']
    assert video['codec_name']=='h264' and int(video['nb_frames'])==TOTAL and video['r_frame_rate']=='60/1'
    assert [video['width'],video['height']]==[1920,1080]
    print(video)

if __name__=='__main__':
    if sys.argv[1]=='encode':encode(*map(Path,sys.argv[2:4]))
    else:run(*map(Path,sys.argv[2:5]),sys.argv[1])
