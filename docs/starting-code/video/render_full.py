# resumable full render: 60 pieces of 30 s, worker k of n. Finished pieces are kept; run again to carry on.
import sys,os,time
K,NW=int(sys.argv[1]),int(sys.argv[2]);sys.argv=['x'];os.environ.pop('DEMO',None);exec(open('render2.py').read().split("if __name__")[0]);cv2.setNumThreads(1)
C=900;N=int(os.environ.get('PIECES','60'));T0=time.time();assert T*FPS==C*N,f'{T:.0f} s needs PIECES={T*FPS/C:g}'
for c in range(N):
    o=f'full/p{c:02d}.mp4';lk=f'full/p{c:02d}.lock'
    if os.path.exists(o):continue
    if time.time()-T0>float(os.environ.get('BUDGET','6000')):print('time budget reached',flush=True);break
    try:os.close(os.open(lk,os.O_CREAT|os.O_EXCL))
    except FileExistsError:continue
    q=time.time();tmp=f'full/tmp{c:02d}.mp4'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-threads','1','-preset','fast','-crf','16','-maxrate','32M','-bufsize','48M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','300','-video_track_timescale','15360',tmp],stdin=subprocess.PIPE)
    for i in range(c*C,c*C+C):p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close();assert p.wait()==0
    n=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',tmp]).strip().strip(b','));assert n==C,n
    os.replace(tmp,o);os.remove(lk);print(time.strftime('%H:%M:%S'),f'piece {c:02d} ok {time.time()-q:.0f}s {os.path.getsize(o)>>20}MB',flush=True)
