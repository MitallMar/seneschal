import subprocess as sp, pathlib,sys
d=pathlib.Path(sys.argv[1])
files=[d/'output/audio/Ustye'/f'{n}_00001.flac' for n in ('Lake','StillWaterLong','Vault','Watch','Homeward')]
args=sum((['-i',str(p)] for p in files),[])
fl=[]
for i,sec in enumerate([120,300,120,120,180]):
 fl.append(f'[{i}:a]atrim=end_sample={sec*44100},asetpts=PTS-STARTPTS,volume=-4dB[a{i}]')
fl+=['[a0]asplit=2[beg][end]','[beg]atrim=start=60,asetpts=PTS-STARTPTS[b0]','[end]atrim=end=60,asetpts=PTS-STARTPTS[a5]']
for i in range(1,6):fl.append(f'[b{i-1}][a{i}]acrossfade=d=8:c1=qsin:c2=qsin[b{i}]')
fl.append('[b5]acompressor=threshold=0.12:ratio=2.2:attack=150:release=1200:knee=4:makeup=1.1[master]')
target=d/'Music02-Cycle.flac'
sp.run(['ffmpeg','-n','-v','error',*args,'-filter_complex',';'.join(fl),'-map','[master]','-map_metadata','-1','-c:a','flac','-sample_fmt','s16',str(target)],check=True)
mp=d/'Music02-Cycle.mp3'
sp.run(['ffmpeg','-n','-v','error','-i',str(target),'-c:a','libmp3lame','-q:a','2',str(mp)],check=True)
for p in [mp,target,*files]:
 sp.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
 print(p.name,sp.check_output(['ffprobe','-v','error','-show_entries','stream=duration','-of','csv=p=0',str(p)]).decode().strip())
