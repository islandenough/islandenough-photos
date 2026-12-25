"""릴스 배경음악: 저작권이 끝난 캐럴 '징글벨'(1857) 후렴을 직접 합성한다.

종소리 멜로디 + 베이스 + 썰매방울 + 가벼운 킥. 140 BPM, 8마디(약 13.7초).
사용법: python3 tools/make_music.py 출력.wav
"""
import sys, wave
import numpy as np

SR = 44100
BPM = 140
BEAT = 60 / BPM
TOTAL = 32 * BEAT + 0.6  # 8마디 + 끝 울림

NOTE = {'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23, 'G4': 392.00, 'A4': 440.00, 'B4': 493.88,
        'C5': 523.25, 'D5': 587.33, 'E5': 659.25, 'F5': 698.46, 'G5': 783.99,
        'C2': 65.41, 'F2': 87.31, 'G2': 98.00, 'C3': 130.81, 'E3': 164.81, 'G3': 196.00, 'A3': 220.00, 'B3': 246.94}

# 후렴 둘째 부분: 징글벨 징글벨 징글 올 더 웨이 / 오 왓 펀 잇 이즈 투 라이드 …
MELODY = [('E5', 1), ('E5', 1), ('E5', 2), ('E5', 1), ('E5', 1), ('E5', 2),
          ('E5', 1), ('G5', 1), ('C5', 1.5), ('D5', 0.5), ('E5', 4),
          ('F5', 1), ('F5', 1), ('F5', 1.5), ('F5', 0.5), ('F5', 1), ('E5', 1), ('E5', 1), ('E5', 0.5), ('E5', 0.5),
          ('G5', 1), ('G5', 1), ('F5', 1), ('D5', 1), ('C5', 4)]
CHORDS = ['C', 'C', 'C', 'C', 'F', 'C', 'G', 'C']  # 마디마다
ROOT = {'C': ('C2', 'C3'), 'F': ('F2', 'C3'), 'G': ('G2', 'B3')}
TRIAD = {'C': ('C4', 'E4', 'G4'), 'F': ('F4', 'A4', 'C5'), 'G': ('G3', 'B3', 'D4')}

out = np.zeros(int(TOTAL * SR) + SR)


def add(sig, t):
    i = int(t * SR)
    out[i:i + len(sig)] += sig[:max(0, len(out) - i)]


def env(n, attack=0.005, decay=0.6):
    t = np.arange(n) / SR
    e = np.exp(-t / decay)
    a = int(attack * SR)
    e[:a] *= np.linspace(0, 1, a)
    return e


def bell(f, dur, amp=0.32):
    n = int((dur + 0.8) * SR); t = np.arange(n) / SR
    # 종소리: 기본음 + 비정수 배음, 배음은 더 빨리 사라짐
    s = (np.sin(2 * np.pi * f * t) * env(n, 0.003, 0.9)
         + 0.45 * np.sin(2 * np.pi * f * 2.0 * t) * env(n, 0.002, 0.35)
         + 0.22 * np.sin(2 * np.pi * f * 3.01 * t) * env(n, 0.002, 0.18)
         + 0.12 * np.sin(2 * np.pi * f * 4.2 * t) * env(n, 0.001, 0.08))
    return amp * s


def pluck(f, dur, amp=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2 * t)
    return amp * s * env(n, 0.01, dur * 0.5)


def bass(f, dur, amp=0.38):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t)
    e = env(n, 0.01, dur * 0.6); e[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    return amp * s * e


rng = np.random.default_rng(7)


def shaker(amp=0.06):
    n = int(0.07 * SR)
    noise = rng.standard_normal(n)
    noise = np.diff(noise, prepend=0)  # 고음 위주
    return amp * noise * env(n, 0.002, 0.02)


def kick(amp=0.5):
    n = int(0.18 * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-t * 25) + 45
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.07)


# 멜로디
t = 0.0
for name, beats in MELODY:
    add(bell(NOTE[name], beats * BEAT), t)
    t += beats * BEAT

# 반주
for bar, ch in enumerate(CHORDS):
    b0 = bar * 4 * BEAT
    lo, hi = ROOT[ch]
    last = bar == len(CHORDS) - 1
    add(bass(NOTE[lo], 2 * BEAT if not last else 4 * BEAT), b0)
    if not last:
        add(bass(NOTE[hi] / 2 if hi.endswith('3') else NOTE[lo], 2 * BEAT), b0 + 2 * BEAT)
    for k in (1, 3):  # 뒷박 화음
        if last and k == 3: break
        for nme in TRIAD[ch]:
            add(pluck(NOTE[nme], BEAT * 0.9), b0 + k * BEAT)
    for k in range(8 if not last else 2):  # 썰매방울 8분음표
        add(shaker(0.07 if k % 2 else 0.045), b0 + k * BEAT / 2)
    for k in (0, 2):
        if last and k == 2: break
        add(kick(), b0 + k * BEAT)

# 마무리: 끝 0.6초 서서히 줄이고 잘라냄, 음량 맞춤
out = out[:int(TOTAL * SR)]
fade = int(0.6 * SR); out[-fade:] *= np.linspace(1, 0, fade) ** 2
out = np.tanh(out * 1.1)  # 부드럽게 눌러 찢어짐 방지
out *= 0.89 / np.max(np.abs(out))
stereo = np.stack([out, out], axis=1)

with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((stereo * 32767).astype('<i2').tobytes())
print('ok', sys.argv[1], round(TOTAL, 2), 's')
