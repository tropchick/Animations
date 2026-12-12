"""Second Shift, S01E01 cold open. Deterministic sound synthesis, no samples or API.
Run: python sound.py /tmp/shift15.wav  [--stems /tmp/shift-stems]
"""
import argparse
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
SECONDS = 15
N = SR * SECONDS
TAU = np.pi * 2
CUT = 6.75
HIT = 12.58
rng = np.random.default_rng(103)
u = rng.uniform


def axis(seconds):
    return np.arange(round(seconds * SR)) / SR


def unit(x):
    return x / max(np.sqrt(np.mean(x * x)), 1e-8)


def amp(db):
    return 10 ** (db / 20)


def db(x):
    return 20 * np.log10(max(x, 1e-9))


def ease(x):
    v = np.clip(x, 0, 1)
    return v*v*(3-2*v)


def gate(t, attack=.005, release=.01):
    return ease(t / attack) * ease((t[-1] - t) / release)


@lru_cache(maxsize=256)
def bp(low, high):
    return signal.butter(2, (low, high), 'bandpass', fs=SR, output='sos')


def noise(t, low, high):
    return unit(signal.sosfilt(bp(low, high), rng.standard_normal(len(t))))


def wave(freq, phase=0):
    return np.sin((TAU / SR) * np.cumsum(freq) + phase)


def wander(t, rate):
    """Bounded, softly changing values at the given average rate."""
    return np.interp(t*rate, np.arange(int(t[-1]*rate)+2), u(-1, 1, int(t[-1]*rate)+2))


# Sends for the back of the restaurant, the counter and the electrical appliances.
day, close, hum, storm = [np.zeros((N, 2)) for _ in range(4)]


def put(bus, at, x, gain, pan=0):
    # Equal power pan plus head transit delay, at most 0.27 ms.
    for ch, level in enumerate((1-pan, 1+pan)):
        start = round(at*SR) + round(max(0, 1-level)*13)
        stop = min(start + len(x), N)
        if stop > max(start, 0):
            bus[max(start, 0):stop, ch] += x[max(-start, 0):stop-start] * (amp(gain)*np.sqrt(level*.5))


def modal(bus, at, notes, life, volume, pan, strike=.25, bend=0):
    """Excite inharmonic modes. life is the longest 1/e time in seconds."""
    t = axis(life*6)
    bend_time = bend*.011*(1-np.exp(-t/.011))
    x = np.zeros_like(t)
    for f, weight, damp in notes:
        x += weight*np.sin(TAU*f*(t+bend_time) + u(-.45, .45))*np.exp(-t/(life*damp))
    x += strike*noise(t, 590, 8600)*np.exp(-t/.0033)
    put(bus, at, x*gate(t, .00048, life*.25), volume, pan)


def room(bus, wet, rt, start):
    """Early reflections and diffuse stereo decay. High frequencies decay first."""
    t = axis(rt*1.12)
    out = bus.copy()
    for c in range(2):
        h = np.zeros_like(t)
        for dt, energy in ((.009, .7), (.017, .52), (.026, .43), (.039, .33), (.051, .19)):
            h[round((dt + u(-.00175,.00175))*SR)] = energy
        diffuse = ease((t-.012)/.023)*np.exp(-6.91*t/rt)
        h += diffuse * (.055*noise(t, 95, 2200) + .064*noise(t, 2100, 7200)*np.exp(-10*t))
        h = signal.sosfilt(bp(130, 5800), h)
        h /= np.linalg.norm(h)
        send = .67*bus[:, c]+.33*bus[:, 1-c]
        out[start:, c] += wet*signal.oaconvolve(send[start:], h)[:N-start]
    return out


def people():
    # A diffuse formant cloud, with no words, recorded voices or phoneme sequence.
    for _ in range(28):
        length = u(1.55, 4.5)
        t = axis(length)
        f0 = u(101, 218)
        pitch = f0*(1 + .091*wander(t, 4.1) + .034*wander(t, 15))
        phi = (TAU/SR)*np.cumsum(pitch)
        voice = np.zeros_like(t)
        for k in range(1, 12):
            hz = f0*k
            weight = .15/k + .49*np.exp(-((hz-u(380,650))/220)**2)
            weight += .15*np.exp(-((hz-u(1150,1590))/400)**2)
            voice += weight*np.sin(phi*k+u(-3,3))
        rhythm = ease(.6 + .9*wander(t, u(4.5, 9.5)))
        loud = ease(.67+.85*wander(t, 2))
        source = unit(voice)*rhythm + .185*noise(t, 680, 3250)*ease(.4+wander(t, 8))
        put(day, u(-length*.65, 6.45), source*loud*gate(t,.08,.13), u(-45,-39), u(-.89,.89))
    # Broad diffuse bodies keep the room occupied between little peaks.
    for side in (-.77, .77):
        t = axis(7.1)
        put(day, 0, noise(t, 235, 1180)*(.77+.21*wander(t,6)), -41, side)
    # Tray, cups and cutlery, a different distance to each table.
    for at, pan, factor in [
        (.21,-.61,.91), (.254,-.61,1.52), (.54,-.54,1.2), (1.11,.52,.65),
        (2.31,.4,1.6), (2.418,.52,.89), (3.63,-.33,1.26), (3.74,-.35,.77),
        (4.11,.86,1.58), (4.95,-.22,.91), (5.21,-.15,1.54), (6.28,.6,.77),
    ]:
        modal(day, at, [(f*factor,w,d) for f,w,d in
              [(727,.73,.27),(1610,.88,.88),(2462,.38,1),(3909,.48,.48),(5291,.19,.36)]],
              u(.064,.16), u(-39,-30), pan, .98)
    for at in (.93, 1.312, 2.71, 3.18, 3.28, 4.71, 5.85):
        target = u(-.84, .64)
        modal(day, at, [(172,1,.71),(317,.6,.48),(928,.21,.23)], .068, -26, target, .54, -.08)
        t = axis(.12)
        put(day, at+.05, noise(t,260,3400)*gate(t,.017,.09), -40, target)


def machines():
    t = axis(SECONDS)
    # Extractor fan, compressor and a little mains bleed. Keep running over the cut.
    fan = wave(99.95+.19*wander(t,.81)) + .29*wave(199.9+.3*wander(t,.78))
    fan += .65*wave(73.6+.55*wander(t,1.5)) + .24*wave(294.4+.84*wander(t,1.5))
    put(hum, 0, fan*(.91+.095*wander(t,1.24)), -39, -.14)
    put(hum, 0, noise(t, 82, 330)*(.94+.09*wander(t, 2.6)), -39, -.41)
    put(hum, 0, noise(t, 380, 1470)*(.83+.12*wander(t,3.8)), -45, .32)
    # Fryer, tiny sizzling drops and thermostat switching.
    put(hum, 0, noise(t,1800,7410)*(.88+.21*wander(t,11)), -49, -.62)
    for at in u(0, SECONDS, 352):
        t0 = axis(.023)
        put(hum, at, noise(t0, 1800, 7550)*np.exp(-t0/u(.001,.004))*gate(t0,.0001,.004),
            u(-59,-39), u(-.72,-.34))
    for at in (3.98, 9.73):
        for dt, vol in [(0,-31),(.039,-34),(.047,-41)]:
            modal(hum, at+dt, [(371,.62,1),(1198,.4,.46),(2261,.26,.35)], .024, vol,-.47,.85)
    # Distant rain through glass. Droplet taps never resolve into a full outdoor layer.
    for p in (-.33,.75):
        put(storm, 0, noise(t,183,2490)*(.78+.14*wander(t,2)), -44, p)
    for at in u(CUT, SECONDS, 94):
        f = u(620,1820)
        modal(storm, at, [(f,.72,.92),(f*1.57,.18,.56)], .011, u(-59,-43), u(.18,.93), .33,.28)
    storm[:] *= ease((t[:, None]-CUT+.013)/.29)
    # A brief change in air pressure under the abrupt removal of customers.
    a = axis(.81)
    pulse = wave(39+64*np.exp(-a/.125))+.32*wave(82+111*np.exp(-a/.14))
    put(close,CUT-.021,(pulse+.29*noise(a,40,120))*np.exp(-a/.227)*gate(a,.029,.22),-18)
    a = axis(.32)
    put(close,CUT-.32,noise(a,86,542)*ease(a/.33)**2*gate(a,.025,.014),-30,.06)


def signal_order(start, level):
    # Same piezo in both halves, with fast membrane ringing at release.
    for dt,f,d in [(0,1051,.087),(.133,1398,.128)]:
        t = axis(d+.044)
        theta = TAU*f*(t+.00009*(1-np.exp(-t/.004)))
        tone = np.sin(theta)+.19*np.sin(2*theta+.2)+.087*np.sin(3*theta)
        env = gate(t,.004,.014)*np.exp(-np.maximum(t-d,0)/.007)
        put(hum,start+dt,tone*env,level,-.33)
        put(hum,start+dt+.002,noise(t,1000,3800)*env*np.exp(-t/.004),-42,-.33)


def cloth(at, length, gain, pan=0):
    t = axis(length)
    source = .66*noise(t,130,760) + .47*noise(t,830,3800) + .15*noise(t,3900,7800)
    put(close, at, source*gate(t,length*.38,length*.5)*(.82+.21*wander(t,31)),gain,pan)


def kraft(at, length, gain, pan):
    """Distributed paper creases with tiny impulses and low resonances of the bag."""
    t = axis(length)
    x = .33*noise(t,410,1540)+.16*noise(t,1950,7150)
    for _ in range(round(245*length)):
        j = int(u(0, len(t)))
        d = u(.0012,.0065)
        q = t[:min(len(t)-j,round(d*5*SR))]
        f = u(940,5240)
        source = .57*np.sin(TAU*f*q)+.81*rng.standard_normal(len(q))
        x[j:j+len(q)] += source*np.exp(-q/d)*(.14+u(0,1)**4)
    shape = (.75+.32*wander(t,49))*gate(t, .15*length,.53*length)
    put(close,at,signal.sosfilt(bp(180,9900),x)*shape,gain+1.6,pan)
    modal(close,at+.08*length,[(244,.88,1),(409,.56,.67),(905,.49,.52)],.029,gain,pan,.9,-.08)


def body():
    for at,d,v in [(3.46,.22,-39),(4.13,.53,-32),(4.62,.49,-31),(5.14,.24,-34),
                   (6.93,.48,-34),(7.32,.42,-36),(13.58,.2,-37)]:
        cloth(at,d,v,-.07)
    for at,d,v,p in [(5.31,.22,-34,.1),(5.52,.37,-24,-.08),(5.86,.19,-28,-.04),
                     (6.09,.34,-23,.05),(6.51,.3,-24,.06),(6.82,.17,-31,.05),
                     (7.21,.34,-31,.05),(7.71,.19,-36,-.08),(8.44,.15,-37,-.11),
                     (13.61,.14,-34,.06)]:
        kraft(at,d,v,p)
    for at,d,gain in [(8.03,.59,-33),(13.59,.31,-35)]:
        t = axis(d)
        inhale = .55*noise(t,530,1100)+.28*noise(t,1020,1820)+.38*noise(t,2330,4010)
        put(close,at,inhale*(.82+.13*wander(t,28))*gate(t,d*.35,d*.52),gain,-.035)


def cup():
    # Coated paper sliding over quartz, an edge tick, then the hollow body and rim.
    t = axis(.384)
    rub = noise(t,286,1240)+.39*noise(t,1520,4710)+.41*wave(420+285*t+31*wander(t,58))
    put(close,11.704,rub*gate(t,.12,.08)*(.82+.26*wander(t,57)),-31,.29)
    modal(close,12.105,[(298,.77,1),(713,.44,.53),(2491,.23,.36)],.046,-27,.33,.41)
    for dt,volume,p in [(0,-11,.38),(.034,-17,.4),(.24,-19,.44),(.358,-24,.47),(.423,-28,.48)]:
        at = HIT+dt
        modal(close,at,[(117,.63,1),(249,.67,.67),(431,.63,.54),(806,.39,.42),(1439,.36,.19)],
              .058,volume-1.6,p,1.34,.046)
        modal(close,at+.009,[(781,.69,.32),(1726,.47,.74),(3207,.38,.53)],
              .039,volume-8,p,1.38,-.025)
    for offset in (.004, .039, .054, .12, .185, .231, .311, .384, .469, .603, .739):
        f = u(1140,2340)
        modal(close,HIT+offset,[(f,.73,1),(f*1.59,.6,.62),(f*2.35,.34,.53)],
              u(.026,.06),-26-16*offset,.47,.58,-.06)
    # Liquid and ice slosh once against the sealed lid.
    t = axis(.37)
    splash = noise(t, 125, 550)*.53 + noise(t, 655, 1840)*.33 + noise(t, 2200, 6200)*.21
    put(close,HIT+.014,splash*gate(t,.018,.31)*(.77+.21*wander(t,55)),-26,.46)
    t = axis(.626)
    roll = (noise(t, 237, 892) + .4*noise(t,1300,3370))*(.57+.41*wave(14-12*t))
    put(close,HIT+.362,roll*gate(t,.04,.48),-32,.55)


def render(out, stems):
    people()
    machines()
    signal_order(1.65,-23.5)
    signal_order(14.15,-23.4)
    body()
    cup()
    # Gate the diffuse field too. The restaurant changes in the middle of a tail.
    beds = {'crowd': room(day,.94,.66,0), 'foley': room(close,.24,.55,0),
            'kitchen': room(hum,.46,.59,0), 'rain': room(storm,.34,.51,int(SR*CUT))}
    t = axis(SECONDS)
    beds['crowd'] *= (1-ease((t[:,None]-CUT+.009)/.009))
    edges = gate(t,.044,.10)
    for k,b in beds.items():
        beds[k] = signal.sosfilt(bp(34, 15700), b, axis=0)*edges[:,None]
    # Narrow the diffuse bed slightly for phone and mono playback.
    beds['crowd'] = .79*beds['crowd'] + .27*beds['crowd'].mean(axis=1,keepdims=True)
    for k in ('kitchen','rain'):
        beds[k] *= (1-.24*ease((t[:,None]-CUT+.009)/.021))
    mix = sum(beds.values())
    # Modest soft knee on the cup transients, preserving the room dynamics.
    mix = .86*np.tanh(mix*MASTER/.86)
    assert np.isfinite(mix).all() and mix.shape == (720000,2)
    if stems:
        stems.mkdir(exist_ok=True,parents=True)
        for name,x in beds.items():
            wavfile.write(stems/(name+'.wav'),SR,x.astype(np.float32))
    out.parent.mkdir(exist_ok=True,parents=True)
    dith = rng.triangular(-1,0,1,mix.shape)
    wavfile.write(out, SR, np.rint(mix*32767+dith).astype('<i2'))
    print('Peak %.2f dBFS, stereo r %.2f' % (db(abs(mix).max()),np.corrcoef(mix.T)[0,1]))
    for a,b in [(0,6.75),(6.75,9),(9,11.5),(11.5,13.5),(13.5,15)]:
        part = mix[round(a*SR):round(b*SR)]
        print('%5.2f-%5.2f  RMS %5.1f dBFS   peak %5.1f dBFS' %
              (a,b,db(np.sqrt((part*part).mean())),db(abs(part).max())))
    freq, power = signal.welch(mix.mean(axis=1),SR,nperseg=8192,scaling='density')
    for a,b in [(20,120),(120,500),(500,2000),(2000,6000),(6000,16000)]:
        rms = np.sqrt(power[(freq>=a)&(freq<b)].sum()*freq[1])
        print('%5d-%5d Hz  mono %5.1f dBFS' % (a,b,db(rms)))


MASTER = 3.6
if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('output',type=Path)
    args.add_argument('--stems',type=Path)
    ns = args.parse_args()
    render(ns.output,ns.stems)
