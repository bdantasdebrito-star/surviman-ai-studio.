import os, json, uuid, asyncio, subprocess, textwrap
from pathlib import Path
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw, ImageFont
import edge_tts

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
app = FastAPI(title="Surviman AI Studio")
app.mount("/outputs", StaticFiles(directory=str(OUT)), name="outputs")

HTML = (ROOT / "index.html").read_text(encoding="utf-8")

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML

def script_for(theme, duration):
    fallback = {
      "title": theme[:70],
      "scenes": [
        {"narration": f"Imagine se {theme}. No começo, ninguém acreditava que isso poderia acontecer.", "visual": "Um começo inesperado, atmosfera misteriosa"},
        {"narration": "Mas tudo mudou quando o primeiro acontecimento surpreendente apareceu. As pessoas ficaram sem reação.", "visual": "Uma cidade diante de uma grande surpresa"},
        {"narration": "Em poucas horas, a situação saiu do controle. Cada decisão trouxe uma consequência ainda maior.", "visual": "Tensão crescente, luzes dramáticas"},
        {"narration": "Então surgiu uma escolha capaz de mudar o destino de todos. E você, o que faria nessa situação?", "visual": "Clímax emocionante e pergunta final"}
      ]
    }
    key=os.getenv("OPENAI_API_KEY","").strip()
    if not key: return fallback
    try:
        from openai import OpenAI
        client=OpenAI(api_key=key)
        res=client.chat.completions.create(
          model=os.getenv("OPENAI_MODEL","gpt-4.1-mini"),
          response_format={"type":"json_object"},
          messages=[
            {"role":"system","content":"Crie roteiro curto para vídeo vertical viral em português brasileiro. Retorne JSON com title e scenes, exatamente 5 cenas. Cada cena deve ter narration (frase falada natural, 15-30 palavras) e visual (descrição visual breve). História com gancho, progressão, clímax e pergunta final. Não inclua instruções perigosas."},
            {"role":"user","content":f"Tema: {theme}. Duração desejada: {duration} segundos."}
          ], temperature=0.8)
        data=json.loads(res.choices[0].message.content)
        if isinstance(data.get("scenes"),list) and data["scenes"]: return data
    except Exception as e:
        print("OpenAI roteiro falhou; usando fallback:",e)
    return fallback

def font(size, bold=False):
    candidates=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    for f in candidates:
        if os.path.exists(f):
            return ImageFont.truetype(f,size)
    return ImageFont.load_default()

def make_card(path, title, visual, idx, total):
    w,h=720,1280
    im=Image.new("RGB",(w,h),(12,18,38))
    d=ImageDraw.Draw(im)
    # layered graphic backdrop
    for y in range(h):
        t=y/h
        c=(int(12+28*t),int(18+12*t),int(38+40*t))
        d.line((0,y,w,y),fill=c)
    d.ellipse((w*.12,h*.15,w*.9,h*.72),outline=(44,86,150),width=5)
    d.ellipse((w*.25,h*.28,w*.75,h*.62),outline=(70,125,195),width=3)
    d.rounded_rectangle((45,70,w-45,170),radius=25,fill=(18,32,62),outline=(80,150,240),width=3)
    d.text((70,100),f"WHAT IF  •  CENA {idx}/{total}",font=font(30,True),fill=(110,210,255))
    # wrap title/visual
    def wrap(txt, maxchars):
        words=txt.split(); lines=[]; line=""
        for word in words:
            if len(line)+len(word)+1>maxchars:
                lines.append(line); line=word
            else: line=(line+" "+word).strip()
        if line: lines.append(line)
        return lines
    y=390
    for line in wrap(title,22)[:5]:
        d.text((60,y),line,font=font(50,True),fill=(255,255,255),stroke_width=1,stroke_fill=(20,20,30)); y+=68
    y+=45
    for line in wrap(visual,30)[:6]:
        d.text((65,y),line,font=font(29),fill=(190,220,255)); y+=45
    d.rounded_rectangle((60,h-150,w-60,h-90),radius=25,fill=(24,80,140))
    d.text((95,h-135),"SURVIMAN AI STUDIO",font=font(26,True),fill="white")
    im.save(path)

@app.post("/generate")
async def generate(theme: str = Form(...), duration: int = Form(60), voice: str = Form("pt-BR-AntonioNeural")):
    theme=theme.strip()
    if len(theme)<4: return JSONResponse({"error":"Escreva um tema com pelo menos 4 caracteres."},status_code=400)
    duration=max(30,min(90,int(duration)))
    job=uuid.uuid4().hex[:10]
    folder=OUT/job; folder.mkdir()
    data=script_for(theme,duration)
    scenes=data.get("scenes",[])[:6]
    if not scenes: return JSONResponse({"error":"Não foi possível criar o roteiro."},status_code=500)
    narr=" ".join(str(s.get("narration","")) for s in scenes)
    audio=folder/"voice.mp3"
    try:
        communicate=edge_tts.Communicate(narr, voice)
        await communicate.save(str(audio))
    except Exception as e:
        return JSONResponse({"error":f"Falha na narração: {e}. Tente novamente ou escolha outra voz."},status_code=500)
    # Determine audio duration using ffprobe
    try:
        probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(audio)],text=True)
        audio_len=max(8,float(probe.strip()))
    except Exception: audio_len=float(duration)
    per=audio_len/len(scenes)
    clips=[]
    for i,s in enumerate(scenes,1):
        img=folder/f"scene{i}.png"
        make_card(img,data.get("title",theme),str(s.get("visual","A cena da história")),i,len(scenes))
        clip=folder/f"clip{i}.mp4"
        # subtle zoom animation per scene
        vf=f"scale=1080:1920,zoompan=z='min(zoom+0.0008,1.08)':d={int(per*25)}:s=1080x1920:fps=25,format=yuv420p"
        subprocess.run(["ffmpeg","-y","-loop","1","-i",str(img),"-t",str(per),"-vf",vf,"-r","25","-c:v","libx264","-pix_fmt","yuv420p",str(clip)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        clips.append(clip)
    concat=folder/"concat.txt"
    concat.write_text("\n".join(f"file '{p.as_posix()}'" for p in clips),encoding="utf-8")
    joined=folder/"joined.mp4"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(joined)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    final=folder/"surviman.mp4"
    subprocess.run(["ffmpeg","-y","-i",str(joined),"-i",str(audio),"-shortest","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(final)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    (folder/"roteiro.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    return {"ok":True,"video":f"/outputs/{job}/surviman.mp4","script":data,"message":"Vídeo gerado!"}

