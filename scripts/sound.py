# Makes sound.wav from the "sound" list in reel.json. Everything is synthesised, so there is nothing to license.
# Each event: {"type": ..., "at": seconds, "len": seconds, "gain": 0..1, "pan": -1..1, ...}
import numpy as np, wave, json, sys
SR = 44100
def main():
    cfg = json.load(open('reel.json', encoding='utf8')); D = cfg['end_frame']/cfg['fps']; n = int(round(SR*D)); t = np.arange(n)/SR; rng = np.random.default_rng(3)
    L, R = np.zeros(n), np.zeros(n); noise = lambda: rng.standard_normal(n)
    def band(x, lo, hi):
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); X *= 1/(1+(lo/np.maximum(f, 1e-3))**4)/(1+(f/hi)**4); return np.fft.irfft(X, len(x))
    norm = lambda x: x/(np.abs(x).max()+1e-9)
    sines = lambda fs: sum(np.sin(2*np.pi*f*t) for f in fs)/len(fs)
    def kick(k, f0, drop, tau): return np.sin(2*np.pi*(f0*k+drop*tau*(1-np.exp(-k/tau))))
    for e in cfg.get('sound', []):
        ty, a, d, g, pan = e['type'], e.get('at', 0), e.get('len', .5), e.get('gain', .4), e.get('pan', 0); k = (t-a).clip(0); on = t >= a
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
        elif ty == 'beat':
            x = np.zeros(n); step = 60/e.get('bpm', 124); b, i = a, 0
            while b < a+d:
                kk = (t-b).clip(0); x += kick(kk, 48, 80, .03)*np.exp(-kk/.14)*(t >= b); h = b+step/2; kk = (t-h).clip(0); x += .15*band(noise(), 7000, 15000)*np.exp(-kk/.025)*(t >= h); b += step; i += 1
        else: sys.exit(f'unknown sound type: {ty}')
        L += x*g*(1-max(pan, 0)); R += x*g*(1+min(pan, 0))
    fade = np.interp(t, [0, .03, D-.35, D], [0, 1, 1, 0]); s = np.tanh(np.stack([L*fade, R*fade], 1)*1.15); s = s/(np.abs(s).max()+1e-9)*.89
    w = wave.open('sound.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s*32767).astype('<i2').tobytes()); w.close()
if __name__ == '__main__': main()
