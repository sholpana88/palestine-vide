import asyncio, os, subprocess, math
from PIL import Image, ImageDraw, ImageFont
import edge_tts

W, H = 1280, 720
OUT = "output"
os.makedirs(OUT, exist_ok=True)
VOICE = "kk-KZ-AigulNeural"
SCENES = [
    ("ПАЛЕСТИНА…", "Бұл жай ғана жердің атауы емес.", 5),
    ("ТУҒАН ЖЕР", "Бұл — туған жерін аңсаған халықтың үміті.", 6),
    ("БАЛАЛАРДЫҢ ҮНІ", "Қираған үйлердің арасында балалық шағын жоғалтқан балалар бар.", 7),
    ("ҮМІТ СӨНБЕСІН", "Бірақ олардың жүрегіндегі үміт әлі сөнген жоқ.", 6),
    ("БЕЙБІТШІЛІК КЕРЕК", "Әлем үнсіз қалмасын. Әрбір баланың өмір сүруге, білім алуға және бақытты болуға құқығы бар. Палестинаға бейбітшілік тілейміз.", 10),
]

def font(size, bold=False):
    candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in candidates:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def make_frame(title, subtitle, idx, t):
    im = Image.new("RGB", (W,H), (13,18,27))
    px = im.load()
    for y in range(H):
        for x in range(W):
            glow = max(0, 1 - math.sqrt(((x-W*.5)/(W*.85))**2 + ((y-H*.42)/(H*.9))**2))
            px[x,y] = (int(9+16*glow), int(15+20*glow), int(24+24*glow))
    d = ImageDraw.Draw(im, "RGBA")
    # distant skyline silhouettes
    for j in range(14):
        x = j*105-15
        h = 100 + ((j*47)%170)
        d.rectangle((x,H-100-h,x+80,H-100), fill=(5,8,13,220))
        d.rectangle((x+18,H-100-h+25,x+28,H-100-h+45), fill=(190,145,80,70))
        d.rectangle((x+48,H-100-h+55,x+58,H-100-h+75), fill=(190,145,80,55))
    # Palestinian flag motif
    fy = 95
    d.rectangle((W-300,fy,W-70,fy+42), fill=(245,245,240,230))
    d.rectangle((W-300,fy+42,W-70,fy+84), fill=(20,20,20,235))
    d.rectangle((W-300,fy+84,W-70,fy+126), fill=(0,125,75,235))
    d.polygon([(W-300,fy),(W-220,fy+63),(W-300,fy+126)], fill=(205,35,50,245))
    d.rectangle((0,H-96,W,H), fill=(0,0,0,130))
    d.text((W//2,245), title, font=font(58,True), fill=(255,255,255), anchor="mm", stroke_width=1, stroke_fill=(0,0,0))
    # wrap subtitle
    words, lines, line = subtitle.split(), [], ""
    f = font(31)
    for word in words:
        test = (line+" "+word).strip()
        if d.textbbox((0,0),test,font=f)[2] > 1040:
            lines.append(line); line=word
        else: line=test
    if line: lines.append(line)
    y = 340
    for line in lines:
        d.text((W//2,y),line,font=f,fill=(240,240,240),anchor="mm")
        y += 48
    d.text((W//2,H-48),"🇵🇸  ПАЛЕСТИНАҒА БЕЙБІТШІЛІК",font=font(24,True),fill=(255,255,255),anchor="mm")
    return im

async def main():
    narration = " ".join(s[1] for s in SCENES)
    communicate = edge_tts.Communicate(narration, VOICE, rate="-8%", pitch="-2Hz")
    await communicate.save(f"{OUT}/voice.mp3")
    # Build still frames; each scene is animated with a gentle zoom.
    for i,(title,sub,duration) in enumerate(SCENES):
        make_frame(title,sub,i,0).save(f"{OUT}/scene{i:02d}.png")
    inputs=[]
    for i,(_,_,duration) in enumerate(SCENES):
        inputs += ["-loop","1","-t",str(duration),"-i",f"{OUT}/scene{i:02d}.png"]
    cmd=["ffmpeg","-y"]
    cmd += inputs
    cmd += ["-i",f"{OUT}/voice.mp3","-filter_complex",
      "".join(f"[{i}:v]scale=1280:720,zoompan=z='min(zoom+0.0004,1.06)':d=1:s=1280x720:fps=25,setsar=1[v{i}];" for i in range(len(SCENES))) +
      "".join(f"[v{i}]" for i in range(len(SCENES))) + f"concat=n={len(SCENES)}:v=1:a=0[v]",
      "-map","[v]","-map",f"{len(SCENES)}:a","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest","-movflags","+faststart",f"{OUT}/palestine-kazakh.mp4"]
    subprocess.run(cmd,check=True)
if __name__ == "__main__":
    asyncio.run(main())
