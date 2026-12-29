# softer hearth: low flame flutter + muffled, sparse crackle. Seamless 60 s loop.
import numpy as np,wave,sys
from scipy.signal import butter,sosfilt
sr=48000;T=60;n=sr*T
def make(fn,seed,rate,pop_every,body_db,crk_db,top):
    r=np.random.default_rng(seed);f=np.fft.rfftfreq(n,1/sr)
    def noise(shape):x=np.fft.irfft(np.fft.rfft(r.normal(size=n))*shape,n);return x/x.std()
    bp=lambda lo,hi:1/np.sqrt(1+(lo/np.maximum(f,1e-3))**6)/np.sqrt(1+(f/hi)**6)
    def body():                                  # irregular 3-11 Hz flutter, no slow swells (those sound like wind)
        fl=np.clip(1+.45*noise(bp(3,11)),.15,2.2);return noise(bp(95,360)*1/np.sqrt(np.maximum(f,30)))*fl
    common=body();B=np.stack([.8*common+.45*body(),.8*common+.45*body()],1);B/=B.std()
    C=np.zeros((n,2))
    def put(at,c,p):
        i=(int(at*sr)+np.arange(len(c)))%n;np.add.at(C[:,0],i,c*np.sqrt(1-p));np.add.at(C[:,1],i,c*np.sqrt(p))
    def tick(a,d,lo,hi):
        m=int(sr*d*9);t=np.arange(m)/sr;e=(1-np.exp(-t/.0007))*np.exp(-t/d);c=sosfilt(butter(2,[lo,hi],'band',fs=sr,output='sos'),r.normal(size=m))*e;return a*c/(np.abs(c).max()+1e-9)
    t=0
    while t<T:
        s=t
        for _ in range(r.integers(1,5)):
            s+=r.exponential(.11);put(s,tick(r.uniform(.12,.5)**1.4,r.uniform(.002,.007),r.uniform(350,900),r.uniform(1600,top)),r.uniform(.38,.6))
        t+=r.exponential(1/rate)+.15
    t=r.uniform(2,pop_every)
    while t<T-1:put(t,tick(r.uniform(.5,.75),r.uniform(.010,.018),140,1100),r.uniform(.42,.55));t+=pop_every*r.uniform(.6,1.5)
    C=np.real(np.fft.irfft(np.fft.rfft(C,axis=0)*(1/np.sqrt(1+(f/top)**4))[:,None],n,axis=0))
    x=B*10**(body_db/20)+C/np.abs(C).max()*10**(crk_db/20);x=np.tanh(x)
    w=wave.open(fn,'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
    P=np.abs(np.fft.rfft(x[:,0]))**2;h=np.sqrt((x.reshape(-1,480,2)**2).mean((1,2)))
    print(fn,'peak',round(20*np.log10(abs(x).max()),1),'rms',round(20*np.log10(x.std()),1),'median moment',round(20*np.log10(np.median(h)),1),'energy>2.5kHz %',round(100*P[f>2500].sum()/P.sum(),2),'loop step',abs(x[0]-x[-1]).max().round(4),'typical',np.abs(np.diff(x[:,0])).mean().round(4))
make('assets/fire_soft_A_60s.wav',21,1.5,9,-32,-13,3200)
make('assets/fire_embers_B_60s.wav',34,.7,20,-31,-17,2400)
