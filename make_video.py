import asyncio, os, subprocess, math, random
from PIL import Image, ImageDraw, ImageFont
import edge_tts

W, H = 720, 1280
OUT = "output"
os.makedirs(OUT, exist_ok=True)
VOICE = "kk-KZ-AigulNeural"
DURATION = 120
SCENES = [
    ("ПАЛЕСТИНА", "Бұл — тарихы терең, тағдыры ауыр халық.", 10, "opening"),
    ("ҮЙ… ЕСТЕЛІК…", "Көп адам үшін үй — қауіпсіздік пен балалық шақтың мекені.", 10, "homes"),
    ("ҚИРАНДЫЛЫҚ", "Соғыс басталғанда көшелердегі тыныштық жарылыстар мен үрейге ауысты.", 10, "ruins"),
    ("БАЛАЛАР", "Балалар ойыншықтарын емес, кейде су мен нанды іздеп қалды.", 10, "children"),
    ("АНАЛАР", "Аналар әр түнде жақындарын аман алып қалуды тілеп, таңды күтті.", 10, "mother"),
    ("КӨШУ", "Мыңдаған отбасы үйін тастап, қауіпсіз орын іздеуге мәжбүр болды.", 10, "displacement"),
    ("МЕКТЕПТЕР", "Сынып бөлмелері бос қалды. Кітап пен білімге апарар жол үзіліп жатты.", 10, "school"),
    ("ДӘРІГЕРЛЕР", "Дәрігерлер мен құтқарушылар шаршағанына қарамай, адам өмірін арашалауға тырысты.", 10, "medical"),
    ("ЖЕТПЕЙТІН НӘРСЕЛЕР", "Ауызсу, дәрі, электр мен азық — күнделікті күреске айналды.", 10, "aid"),
    ("ҮН", "Қайғының артында аты-жөні, арманы, отбасы бар адамдар тұр.", 10, "candles"),
    ("ҮМІТ", "Қараңғылық қанша қою болса да, адамдар бір-біріне қол созып, үмітін сақтайды.", 10, "olive"),
    ("БЕЙБІТШІЛІК", "Балалар қауіпсіз өмір сүретін күн келсін. Әлем үнсіз қалмасын. Палестинаға бейбітшілік тілейміз.", 10, "dawn"),
]
NARRATION = """Палестина. Бұл — тарихы терең, тағдыры ауыр халық. Бұл фильм — соңғы жылдардағы Газадағы соғыстың бейбіт тұрғындарға әкелген қасіреті туралы, құрметпен айтылған көркем баяндау.

Көп адам үшін үй — қауіпсіздік пен балалық шақтың мекені. Есіктің алдындағы ағаш, отбасының дастарханы, терезеден көрінетін көше — бәрі естелік. Бірақ соғыс басталғанда, тыныштық жарылыстар мен үрейге ауысты.

Балалар ойыншықтарын емес, кейде су мен нанды іздеп қалды. Кейбірі жақындарын жоғалтты, кейбірі туған үйінен алыстады. Аналар әр түнде жақындарын аман алып қалуды тілеп, таңды күтті.

Мыңдаған отбасы үйін тастап, қауіпсіз орын іздеуге мәжбүр болды. Көш жолдары ұзақ, барар жері белгісіз. Сынып бөлмелері бос қалды. Кітап пен білімге апарар жол үзіліп жатты.

Дәрігерлер мен құтқарушылар шаршағанына қарамай, адам өмірін арашалауға тырысты. Ауызсу, дәрі, электр мен азық — күнделікті күреске айналды. Қайғының артында аты-жөні, арманы, отбасы бар адамдар тұр.

Бірақ адамдар бір-біріне қол созады. Бір үзім нан бөліседі, жаралыға көмектеседі, баланың көңілін жұбатуға тырысады. Қараңғылық қанша қою болса да, үміттің жарығы сөнбеуі керек.

Балалар қауіпсіз өмір сүретін күн келсін. Әр адам өмір сүруге, білім алуға, үйіне оралуға құқылы. Әлем үнсіз қалмасын. Палестинаға бейбітшілік тілейміз."""
COLORS = {
 "opening":(12,20,33),"homes":(38,31,28),"ruins":(43,38,34),"children":(28,38,47),
 "mother":(49,33,35),"displacement":(35,37,40),"school":(28,34,47),
 "medical":(36,41,44),"aid":(34,47,39),"candles":(24,23,29),
 "olive":(26,43,34),"dawn":(31,39,50)
}
def font(size, bold=False):
    path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path,size) if os.path.exists(path) else ImageFont.load_default()

def wrap(draw, text, f, maxw):
    out=[]; line=""
    for word in text.split():
        test=(line+" "+word).strip()
        if draw.textbbox((0,0),test,font=f)[2] > maxw and line:
            out.append(line); line=word
        else: line=test
    if line: out.append(line)
    return out

def scene_art(draw, kind, base):
    # Draw atmospheric silhouettes and symbolic scene-specific illustrations (not documentary footage).
    random.seed(kind)
    for i in range(16):
        x=i*52-10; h=random.randint(120,330)
        draw.rectangle((x,H-220-h,x+random.randint(40,72),H-220),fill=(9,13,18,210))
        if kind in ("ruins","homes"):
            draw.line((x+15,H-220-h+10,x+random.randint(10,50),H-220-h+random.randint(30,120)),fill=(120,98,78,80),width=3)
    if kind=="displacement":
        for i in range(5):
            x=70+i*125; y=790+(i%2)*70
            draw.polygon([(x,y),(x+55,y-65),(x+115,y),(x+115,y+80),(x,y+80)],fill=(165,143,117,150))
            draw.line((x+55,y-65,x+55,y+80),fill=(40,40,38,170),width=4)
    elif kind=="school":
        draw.rectangle((110,560,610,880),fill=(22,26,34,220),outline=(150,130,95,160),width=4)
        for x in range(150,590,100):
            draw.rectangle((x,620,x+55,710),fill=(105,123,142,100),outline=(170,160,140,130))
        draw.rectangle((300,760,410,880),fill=(9,12,18,220))
        for x in (170,450):
            draw.rectangle((x,900,x+90,930),fill=(70,55,40,200))
    elif kind=="medical":
        draw.rectangle((280,500,440,720),outline=(235,235,225,220),width=8)
        draw.rectangle((340,560,380,660),fill=(235,235,225,220))
        draw.rectangle((300,600,420,620),fill=(235,235,225,220))
    elif kind=="aid":
        for i in range(4):
            x=100+i*135
            draw.rounded_rectangle((x,720,x+100,850),radius=12,fill=(150,175,150,180),outline=(230,230,220,180),width=3)
            draw.line((x+50,735,x+50,835),fill=(230,230,220,140),width=3)
    elif kind=="candles":
        for i in range(7):
            x=100+i*80; y=900
            draw.rectangle((x,y,x+24,y+130),fill=(220,190,140,180))
            draw.ellipse((x-5,y-35,x+29,y+5),fill=(255,200,90,150))
    elif kind=="olive":
        draw.line((355,990,340,700,380,500),fill=(80,75,55,230),width=25)
        for x,y in [(330,610),(400,540),(280,570),(390,650),(310,480),(430,590)]:
            draw.ellipse((x-90,y-75,x+90,y+75),fill=(38,76,48,200))
        draw.ellipse((400,620,425,645),fill=(110,125,45,220))
    elif kind=="dawn":
        draw.ellipse((270,340,450,520),fill=(255,205,130,120))
        for i in range(8):
            draw.line((360,430,360+(i-4)*95,580),fill=(255,220,150,45),width=5)
    elif kind=="children":
        for x in (235,450):
            draw.ellipse((x-35,710,x+35,780),fill=(175,150,125,180))
            draw.line((x,780,x,930),fill=(150,150,145,180),width=16)
            draw.line((x,840,x-55,900),fill=(150,150,145,180),width=10)
            draw.line((x,840,x+55,900),fill=(150,150,145,180),width=10)

def make_frame(title, caption, idx, kind):
    base=COLORS[kind]
    im=Image.new("RGB",(W,H),base)
    px=im.load()
    for y in range(H):
        fade=y/H
        for x in range(W):
            glow=max(0,1-math.sqrt(((x-W*.5)/(W*.8))**2+((y-H*.35)/(H*.9))**2))
            px[x,y]=(min(255,int(base[0]+18*glow+15*fade)),min(255,int(base[1]+20*glow+10*fade)),min(255,int(base[2]+24*glow+8*fade)))
    d=ImageDraw.Draw(im,"RGBA")
    scene_art(d,kind,base)
    # subtle flag band
    fy=95
    d.rectangle((W-205,fy,W-45,fy+22),fill=(245,245,235,220))
    d.rectangle((W-205,fy+22,W-45,fy+44),fill=(15,15,15,230))
    d.rectangle((W-205,fy+44,W-45,fy+66),fill=(0,125,70,230))
    d.polygon([(W-205,fy),(W-150,fy+33),(W-205,fy+66)],fill=(200,35,45,240))
    # cinematic title/subtitle plate
    d.rounded_rectangle((45,300,W-45,460),radius=24,fill=(0,0,0,95))
    d.text((W//2,365),title,font=font(42,True),fill=(255,255,255,245),anchor="mm")
    f=font(29); lines=wrap(d,caption,f,590)
    y=980
    d.rounded_rectangle((35,940,W-35,1160),radius=24,fill=(0,0,0,145))
    for line in lines:
        d.text((W//2,y),line,font=f,fill=(250,250,245,245),anchor="mm")
        y+=48
    d.text((W//2,H-55),"🇵🇸  ПАЛЕСТИНА  •  БЕЙБІТШІЛІК",font=font(20,True),fill=(255,255,255,220),anchor="mm")
    return im

async def main():
    tts=edge_tts.Communicate(NARRATION,VOICE,rate="-7%",pitch="-2Hz")
    await tts.save(f"{OUT}/voice.mp3")
    for i,(title,caption,duration,kind) in enumerate(SCENES):
        make_frame(title,caption,i,kind).save(f"{OUT}/scene{i:02d}.png")
    args=["ffmpeg","-y"]
    for i,(_,_,duration,_) in enumerate(SCENES):
        args += ["-loop","1","-t",str(duration),"-i",f"{OUT}/scene{i:02d}.png"]
    args += ["-i",f"{OUT}/voice.mp3","-filter_complex",
        "".join(f"[{i}:v]scale=720:1280,zoompan=z='min(zoom+0.0005,1.08)':d=1:s=720x1280:fps=25,setsar=1[v{i}];" for i in range(len(SCENES))) +
        "".join(f"[v{i}]" for i in range(len(SCENES))) + f"concat=n={len(SCENES)}:v=1:a=0[v];[{len(SCENES)}:a]apad,atrim=0:{DURATION},afade=t=out:st=116:d=4[a]",
        "-map","[v]","-map","[a]","-c:v","libx264","-pix_fmt","yuv420p","-r","25","-c:a","aac","-b:a","160k","-t",str(DURATION),"-movflags","+faststart",f"{OUT}/palestine-kazakh.mp4"]
    subprocess.run(args,check=True)
if __name__=="__main__":
    asyncio.run(main())
