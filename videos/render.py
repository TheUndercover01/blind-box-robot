#!/usr/bin/env python3
"""Render both widescreen videos (2560x1440) on a GPU: frames, words, sound, mp4.
    python videos/render.py            both videos
    python videos/render.py 1          only video 1 (or 2)
    python videos/render.py --test     one still per shot, to check the GPU works
    --fast  quicker, slightly softer     --cpu  no graphics card (hours)
Finished frames are kept, so you can stop and run it again."""
import os,sys,subprocess,shutil,argparse,glob,time,asyncio,json
os.chdir(os.path.dirname(os.path.abspath(__file__)))
a=argparse.ArgumentParser(); a.add_argument('video',nargs='?',choices=['1','2','all'],default='all'); a.add_argument('--test',action='store_true'); a.add_argument('--fast',action='store_true'); a.add_argument('--cpu',action='store_true'); A=a.parse_args()
os.environ['BBR_DEVICE']='cpu' if A.cpu else 'gpu'
SC,SPP=(0.85,8) if A.fast or A.cpu else (1.3333334,32)
VIDEOS=dict(movie=dict(n=896,script='moview.py',dir='mvw',shots=dict(i=205,r=481,s=616,f=135,e=75),sound='snd2.py',out='video-1',test=[150,460,880]),
            tools=dict(n=815,script='movie2w.py',dir='mv2w',shots=dict(a=275,c=90,t=375,b=375,z=75),sound='snd3.py',out='video-2',test=[40,330,465,800]))
NEED=dict(movie={150:[('i',150)],460:[('r',255),('s',255)],880:[('e',59)]},tools={40:[('a',40)],330:[('c',55)],465:[('t',100),('b',100)],800:[('z',60)]})
def run(*cmd): subprocess.run([sys.executable,*cmd],check=True)
def ffmpeg():
    exe=shutil.which('ffmpeg')
    if exe: return exe
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
async def words(name,frames):
    from playwright.async_api import async_playwright
    J=lambda f:json.load(open(f)) if os.path.exists(f) else None
    shutil.rmtree(f'ovw/{name}',ignore_errors=True); os.makedirs(f'ovw/{name}')
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path=os.environ.get('BBR_CHROMIUM'),args=['--allow-file-access-from-files']); pg=await br.new_page(viewport=dict(width=1920,height=1080),device_scale_factor=4/3)
        await pg.goto('file://'+os.path.abspath('ovw.html')); await pg.evaluate('m=>{MV=m}',dict(hits=J('mvw_hits.json'),e=J('mvw_e.json'),t2=J('mv2w.json')))
        await pg.evaluate("()=>Promise.all([500,600,700,800].map(w=>document.fonts.load(w+' 40px BBInter')))")
        for f in frames:
            await pg.evaluate('([v,f])=>draw(v,f)',[name,f]); await pg.screenshot(path=f'ovw/{name}/{f:04d}.png',omit_background=True)
        await br.close()
if not os.path.exists('../results/code/panda/panda.xml'): subprocess.run(['bash','../get_panda.sh'],check=True)
for name in [n for n,k in (('movie','1'),('tools','2')) if A.video in(k,'all')]:
    V=VIDEOS[name]; t=time.time()
    if A.test:
        shutil.rmtree(V['dir'],ignore_errors=True)
        for f in V['test']:
            for shot,i in NEED[name][f]: run(V['script'],shot,str(SC),'1',str(SPP),f'{i}:{i+1}')
    else:
        # frames rendered at other settings must not be mixed in
        mark=f"{V['dir']}/settings.txt"; now=f'{SC} {SPP} {os.environ["BBR_DEVICE"]}'
        if os.path.exists(V['dir']) and (not os.path.exists(mark) or open(mark).read()!=now): shutil.rmtree(V['dir'])
        os.makedirs(V['dir'],exist_ok=True); open(mark,'w').write(now)
        for shot,n in V['shots'].items():
            run(V['script'],shot,str(SC),'1',str(SPP),f'0:{n}')
    frames=V['test'] if A.test else list(range(V['n']))
    asyncio.run(words(name,frames))
    shutil.rmtree(f'cpw/{name}',ignore_errors=True)
    run('compw.py',name,','.join(map(str,frames)),*(['test'] if A.test else []))
    if A.test: print('stills in',os.path.abspath(f'cpw/{name}')); continue
    run(V['sound'],name); os.makedirs('out',exist_ok=True); out=f"out/{V['out']}.mp4"
    subprocess.run([ffmpeg(),'-y','-loglevel','error','-framerate','30','-i',f'cpw/{name}/%04d.png','-i',f'{name}.wav','-vf','noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','16','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],check=True)
    if name=='movie':
        shutil.copy(out,'../assets/video-1.mp4')
        subprocess.run([ffmpeg(),'-y','-loglevel','error','-i',out,'-vf','fps=10,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','../assets/video-1.gif'],check=True)
    print(os.path.abspath(out),f'({(time.time()-t)/60:.0f} min)')
