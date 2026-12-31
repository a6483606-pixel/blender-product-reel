# Makes sound.wav from the "sound" list in reel.json. Synthesised sounds plus samples from wyzowl/sfx-kit (CC0, fetched by "reel.py sfx get"), so there is nothing to license.
# Each event: {"type": ..., "at": seconds, "len": seconds, "gain": 0..1, "pan": -1..1, ...}
#   {"type": "file", "id": "boom-hit-strong", "at": 7.68, "db": 3, "rate": 1, "cut": 1.2}   kit sample; "at" is the moment it should HIT, not where the file starts
# Top level of reel.json: "drive" = overall loudness, "knee" = how much peak is left before it rounds off.
import numpy as np, wave, json, sys
SR = 48000
def sample(id):                                           # one kit sample as (frames, 2) floats; the kit is 48 kHz, 24 bit
    w = wave.open(f'sfx/{id}.wav'); assert w.getframerate() == SR and w.getsampwidth() == 3, id; c = w.getnchannels(); b = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3).astype(np.int32)
    v = (b[:, 0] | b[:, 1] << 8 | b[:, 2] << 16); v = np.where(v >= 1 << 23, v-(1 << 24), v)/(1 << 23); return np.repeat(v.reshape(-1, c), 2//c, 1)
def main():
    cfg = json.load(open('reel.json', encoding='utf8')); D = cfg['end_frame']/cfg['fps']; n = int(round(SR*D)); t = np.arange(n)/SR; rng = np.random.default_rng(3)
    L, R = np.zeros(n), np.zeros(n); noise = lambda: rng.standard_normal(n)
    def band(x, lo, hi):
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); X *= 1/(1+(lo/np.maximum(f, 1e-3))**4)/(1+(f/hi)**4); return np.fft.irfft(X, len(x))
    norm = lambda x: x/(np.abs(x).max()+1e-9)
    sines = lambda fs: sum(np.sin(2*np.pi*f*t) for f in fs)/len(fs)
    def kick(k, f0, drop, tau): return np.sin(2*np.pi*(f0*k+drop*tau*(1-np.exp(-k/tau))))
    kit = {s['id']: s['sync']['at'] for s in json.load(open('sfx/sounds.json', encoding='utf8'))['sounds']} if any(e['type'] == 'file' for e in cfg.get('sound', [])) else {}
    for e in cfg.get('sound', []):
        ty, a, d, g, pan = e['type'], e.get('at', 0), e.get('len', .5), e.get('gain', .4), e.get('pan', 0); k = (t-a).clip(0); on = t >= a
        if ty == 'file':                                                                                                                            # kit sample: its sync point lands on "at"
            v = sample(e['id']); r = e.get('rate', 1); g = 10**(e.get('db', 0)/20)*e.get('gain', 1)
            if r != 1: q = np.arange(int(len(v)/r))*r; v = np.stack([np.interp(q, np.arange(len(v)), v[:, i]) for i in (0, 1)], 1)
            if 'cut' in e: v = v[:int(e['cut']*SR)]*np.interp(np.arange(min(len(v), int(e['cut']*SR))), [0, e['cut']*SR*.55, e['cut']*SR], [1, 1, 0])[:, None]
            i = int(round((a-kit[e['id']]/r)*SR)); v = v[max(-i, 0):]; i = max(i, 0); v = v[:n-i]; L[i:i+len(v)] += v[:, 0]*g*(1-max(pan, 0)); R[i:i+len(v)] += v[:, 1]*g*(1+min(pan, 0)); continue
        if ty == 'whoosh': x = norm(band(noise(), e.get('lo', 300), e.get('hi', 5000)))*np.interp(t, [a, a+d*.65, a+d], [0, 1, 0])**2                 # camera moves
        elif ty == 'click': x = norm(band(noise(), 1500, 12000)*np.exp(-k/.006)*on)+.45*np.sin(2*np.pi*1900*k)*np.exp(-k/.012)*on                   # a part snapping in
        elif ty == 'boom': x = kick(k, 46, 28, .09)*np.exp(-k/.38)*on                                                                               # weight under a click or a hard cut
        elif ty == 'slide': x = norm(band(noise(), 1500, 7000))*np.interp(t, [a, a+d*.9, a+d], [0, 1, 0])
        elif ty == 'chime': x = sines(e.get('notes', [784, 1175, 1568]))*np.exp(-k/d)*np.minimum(1, k/.004)*on                                      # price, success light, end card
        elif ty == 'pad': x = norm(sum(np.sin(2*np.pi*f*t+np.sin(.6*np.pi*t*i)) for i, f in enumerate([110, 164.8, 220.5, 329.6, 440.8], 1)))*np.interp(t, [a, a+.5, a+d-.4, a+d], [0, 1, 1, 0])
        elif ty == 'ambience': x = norm(band(noise(), e.get('lo', 80), e.get('hi', 900)))*np.interp(t, [a, a+.2, a+d-.3, a+d], [0, 1, 1, 0])        # street, wind, room
        elif ty == 'engine':                                                                                                                        # rpm: [[seconds, firing pulses per second], ...]; 0 = off
            p = e['rpm']; rate = np.interp(t, [q[0] for q in p], [q[1] for q in p]); ph = np.cumsum(rate)/SR
            x = norm(band(sum(np.sin(2*np.pi*ph*h+h*h)/h**.8 for h in range(1, 14))*(.75+.25*np.sin(np.pi*ph))+.5*band(noise(), 60, 700)*(1+np.sin(2*np.pi*ph)), 35, 900))*np.minimum(1, rate/20)
        elif ty == 'burst': x = norm(band(noise(), e.get('lo', 300), e.get('hi', 7000)))*np.exp(-k/(d*.38))*np.minimum(1, k/.008)*on                 # water thrown up by an impact
        elif ty == 'beep': x = (np.sin(2*np.pi*2350*k)+.35*np.sin(2*np.pi*4700*k))*np.interp(t, [a, a+.004, a+d, a+d+.02], [0, 1, 1, 0])               # car unlock
        elif ty == 'hum': x = sines([55, 110, 165.2])*np.interp(t, [a, a+.5, a+d-.4, a+d], [0, 1, 1, 0])
        elif ty == 'down': ph = np.cumsum(np.interp(t, [a, a+d], [420, 38]))/SR; x = (np.sin(2*np.pi*ph)+.4*np.sin(4*np.pi*ph))*np.interp(t, [a, a+.02, a+d*.6, a+d], [0, 1, .7, 0])   # the city loses power
        elif ty == 'beat':
            x = np.zeros(n); step = 60/e.get('bpm', 124); b, i = a, 0
            while b < a+d:
                kk = (t-b).clip(0); x += kick(kk, 48, 80, .03)*np.exp(-kk/.14)*(t >= b); h = b+step/2; kk = (t-h).clip(0); x += .15*band(noise(), 7000, 15000)*np.exp(-kk/.025)*(t >= h); b += step; i += 1
        else: sys.exit(f'unknown sound type: {ty}')
        L += x*g*(1-max(pan, 0)); R += x*g*(1+min(pan, 0))
    fade = np.interp(t, [0, .03, D-.35, D], [0, 1, 1, 0]); s = np.stack([L*fade, R*fade], 1)*cfg.get('drive', 1.6)
    B = 64; m = np.abs(s).max(1); m = np.pad(m, (0, -len(m) % B)).reshape(-1, B).max(1); need = np.minimum(1, cfg.get('knee', 1.5)/np.maximum(m, 1e-6))      # look-ahead limiter: 5 ms attack, 130 ms release, then short peaks round off softly
    look = np.array([need[i:i+5].min() for i in range(len(need))]); gr = np.ones(len(need)); q = 1.
    for i, v in enumerate(look): q = v if v < q else q+(v-q)*(1-np.exp(-B/SR/.13)); gr[i] = q
    gr = np.convolve(np.pad(gr, 2, mode='edge'), np.ones(5)/5, 'valid'); g = np.interp(np.arange(n), np.arange(len(gr))*B+B/2, gr); s = np.tanh(s*g[:, None])/np.tanh(cfg.get('knee', 1.5))*.86; s = np.clip(s, -.88, .88); print('limiter: deepest', round(20*np.log10(gr.min()), 1), 'dB')
    w = wave.open('sound.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s*32767).astype('<i2').tobytes()); w.close()
if __name__ == '__main__': main()
