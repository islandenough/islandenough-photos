"""릴스 시험 영상: 9:16 세로, 약 14초, 실제 매장 사진을 천천히 가로로 훑으며 장면마다 한 문장."""
import os, subprocess, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = '/home/user/islandenough-photos'
OUT = sys.argv[1]
SITE = 'https://islandenoughpartyroom.com/photos/'
CACHE = os.path.join(REPO, '.cache')
W, H, FPS = 1080, 1920, 30
GREEN = (20, 58, 44); GOLD = (236, 196, 110); MINT = (170, 230, 200)


def font(w, s):
    return ImageFont.truetype(f'{REPO}/tools/fonts/Pretendard-{w}.otf', s)


def photo(path):
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, path.replace('/', '_'))
    if not os.path.exists(fn):
        urllib.request.urlretrieve(SITE + path, fn)
    im = Image.open(fn).convert('RGB')
    s = H / im.height
    return im.resize((int(im.width * s), H), Image.LANCZOS)


# (사진, 작은 글씨, 큰 글씨, 길이 초, 훑는 방향)
SCENES = [
    ('yeoksam/p03-a26173.jpg', '연말 모임', '1차 고깃집\n2차 호프\n3차 노래방…', 2.0, 1),
    ('yangjae/p01-ed6a27.jpg', '올해는', '한 곳에서\n끝까지.', 1.8, -1),
    ('yangjae/p07-936f33.jpg', '먹고 싶은 건 각자', '배달·술 반입 자유\n콜키지 0원', 2.0, 1),
    ('gangnam/p04-aada24.jpg', '노래방 안 가도 돼요', '무선 마이크 ·\n빔프로젝터 무료', 1.8, -1),
    ('yeoksam/p09-694900.jpg', '테이블 하나가 아니라', '공간 전체를\n우리끼리', 1.8, 1),
    ('dosan/p06-94351a.jpg', '서울 5곳', '최대 78명까지\n단독 대관', 1.8, -1),
]
CTA_SEC = 2.6


def overlay(small, big):
    """글자 판 (투명 배경). 릴스 화면의 위·아래 버튼 자리를 피해 가운데 위쪽에 둔다."""
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # 글자 뒤 어둡게
    for y in range(380, 1320):
        t = 1 - abs((y - 850) / 470)
        d.line([(0, y), (W, y)], fill=(8, 24, 18, int(150 * max(0, t) ** 0.8)))
    sf = font('Bold', 52)
    bw = int(d.textlength(small, font=sf)) + 64
    d.rounded_rectangle([80, 560, 80 + bw, 650], radius=45, fill=GOLD)
    d.text((80 + bw // 2, 605), small, font=sf, fill=GREEN, anchor='mm')
    size = 120
    while any(d.textlength(l, font=font('ExtraBold', size)) > W - 200 for l in big.split('\n')):
        size -= 4
    d.multiline_text((80, 700), big, font=font('ExtraBold', size), fill='white', spacing=22,
                     stroke_width=2, stroke_fill=(8, 24, 18))
    return ov


def cta():
    im = Image.new('RGB', (W, H), GREEN); d = ImageDraw.Draw(im)
    d.text((W // 2, 520), 'ISLAND ENOUGH', font=font('Bold', 56), fill=GOLD, anchor='mm')
    d.multiline_text((W // 2, 800), '연말 모임은\n아일랜드이너프에서', font=font('ExtraBold', 104), fill='white',
                     anchor='mm', align='center', spacing=24)
    d.text((W // 2, 1040), '강남 · 역삼 · 양재 · 도산공원 · 수유', font=font('Medium', 46), fill=MINT, anchor='mm')
    d.rounded_rectangle([140, 1160, W - 140, 1290], radius=65, fill=GOLD)
    d.text((W // 2, 1225), '프로필 링크에서 예약', font=font('ExtraBold', 58), fill=GREEN, anchor='mm')
    return im


def main():
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                           '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for path, small, big, sec, way in SCENES:
        bg = photo(path); ov = overlay(small, big)
        n = int(sec * FPS); span = bg.width - W
        for k in range(n):
            t = k / max(1, n - 1)
            x = int(span * (0.15 + 0.7 * (t if way > 0 else 1 - t)))
            fr = bg.crop((x, 0, x + W, H)).convert('RGBA')
            a = min(1, k / 6)  # 글자 0.2초 동안 나타남
            o = ov if a >= 1 else Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 0)), ov, a)
            ff.stdin.write(Image.alpha_composite(fr, o).convert('RGB').tobytes())
    end = cta()
    for k in range(int(CTA_SEC * FPS)):
        ff.stdin.write(end.tobytes())
    ff.stdin.close(); ff.wait()
    print('ok', OUT)


if __name__ == '__main__':
    main()
