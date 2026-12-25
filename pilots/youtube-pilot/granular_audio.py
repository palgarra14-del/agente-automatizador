"""Original non-musical Foley approximation driven by solver activity.
Not recorded sand. No protected audio, external models, or samples.
"""
import wave
import numpy as np
from scipy.signal import butter,sosfilt

def synthesize(events,fps,rate=48000,seed=19):
    events=np.asarray(events,float)
    if events.ndim!=2 or events.shape[1]!=2 or not len(events) or not np.isfinite(events).all() or events.min()<0:
        raise ValueError('expected nonnegative displacement and relaxation per frame')
    n=round(len(events)*rate/fps);t=np.arange(n)/rate
    # The envelope follows simulated work, not an arbitrary music bed.
    effort=np.sqrt(events[:,0]+.45*events[:,1])
    effort/=max(float(effort.max()),1e-10)
    env=np.interp(t,np.arange(len(effort))/fps,effort,left=0,right=0)
    rng=np.random.default_rng(seed)
    noise=rng.normal(size=n)
    friction=sosfilt(butter(2,[380,5100],fs=rate,btype='bandpass',output='sos'),noise)
    grit=sosfilt(butter(2,[1600,7900],fs=rate,btype='bandpass',output='sos'),rng.normal(size=n))
    # Grain impulses, irregular stochastic bursts with roughly 3–8ms decay.
    impulses=np.zeros(n);indices=np.flatnonzero(rng.random(n)<.0024*env)
    impulses[indices]=rng.uniform(.4,1.3,size=len(indices))*rng.choice([-1,1],size=len(indices))
    grain=sosfilt(butter(1,[900,7200],fs=rate,btype='bandpass',output='sos'),impulses)
    grain=sosfilt(butter(1,1800,fs=rate,output='sos'),grain)
    mono=env*(.042*friction+.021*grit)+.09*grain
    fade=np.minimum(1,t/.025)*np.minimum(1,(n/rate-t)/.10);mono*=fade
    # Keep peaks predictable; subtle stereo decorrelation, no artificial music.
    stereo=np.stack((mono,.91*mono+.005*env*sosfilt(butter(1,[800,4000],fs=rate,btype='bandpass',output='sos'),rng.normal(size=n))),axis=1)
    return np.clip(stereo,-.7,.7)

def write_wav(path,pcm,rate=48000):
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate)
        f.writeframes((pcm*32767).astype('<i2').tobytes())
