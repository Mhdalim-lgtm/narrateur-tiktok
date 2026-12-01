import os, uuid, base64, subprocess, json, shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI

ROOT = Path(__file__).parent
WORK = ROOT / "work"
WORK.mkdir(exist_ok=True)
app = FastAPI(title="Narrateur TikTok")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-2000:])
    return p.stdout

def probe_duration(path):
    raw = run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)])
    return float(raw.strip())

def extract_frames(video, folder, count=12):
    duration = probe_duration(video)
    n = max(1, min(count, int(duration // 2) + 1))
    paths=[]
    for i in range(n):
        t = min(max(0, duration*(i+0.5)/n), max(0,duration-0.1))
        out=folder/f"frame_{i:03}.jpg"
        run(["ffmpeg","-y","-ss",str(t),"-i",str(video),"-frames:v","1","-vf","scale=768:-1","-q:v","4",str(out)])
        paths.append(out)
    return paths, duration

def analyze_and_write(frames, language):
    content=[{"type":"input_text","text":
      "Analyse les images dans leur ordre chronologique. Décris uniquement ce qui est visible, sans inventer. "
      "Écris une narration continue et captivante, en français simple, phrases courtes, sans introduction ni conclusion inutile. "
      "Raconte les actions dans le bon ordre. Si un détail est incertain, ne le présente pas comme un fait. "
      "Réponds uniquement avec le texte de narration."}]
    for p in frames:
        b64=base64.b64encode(p.read_bytes()).decode()
        content.append({"type":"input_image","image_url":f"data:image/jpeg;base64,{b64}"})
    response=client.responses.create(model=os.getenv("VISION_MODEL","gpt-4.1-mini"),input=[{"role":"user","content":content}])
    return response.output_text.strip()

def make_srt(transcript):
    lines=[]
    for i, seg in enumerate(transcript):
        start=seg["start"]; end=seg["end"]
        def ts(x):
            ms=int(round(x*1000)); h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000; s=ms//1000; ms%=1000
            return f"{h:02}:{m:02}:{s:02},{ms:03}"
        lines += [str(i+1), f"{ts(start)} --> {ts(end)}", seg["text"].strip(), ""]
    return "\n".join(lines)

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT/"static/index.html").read_text(encoding="utf-8")

@app.post("/create")
async def create(video: UploadFile = File(...), voice: str = Form("alloy")):
    if not video.filename.lower().endswith((".mp4",".mov",".m4v",".webm")):
        raise HTTPException(400,"Importe une vidéo MP4, MOV ou WEBM.")
    job=uuid.uuid4().hex[:10]; folder=WORK/job; folder.mkdir()
    src=folder/("source"+Path(video.filename).suffix.lower())
    src.write_bytes(await video.read())
    try:
        frames,duration=extract_frames(src,folder)
        narration=analyze_and_write(frames,"français")
        if not narration:
            raise RuntimeError("Aucune narration n'a pu être générée.")
        speech=client.audio.speech.create(model="tts-1",voice=voice,input=narration)
        audio=folder/"voice.mp3"; speech.stream_to_file(audio)
        # Whisper returns word/segment timing for subtitles.
        with audio.open("rb") as f:
            tr=client.audio.transcriptions.create(model="whisper-1",file=f,response_format="verbose_json",timestamp_granularities=["segment"])
        segments=[{"start":s.start,"end":s.end,"text":s.text} for s in tr.segments]
        srt=folder/"captions.srt"; srt.write_text(make_srt(segments),encoding="utf-8")
        # Fit voice track to video length; preserve original video audio at low volume.
        output=folder/"result.mp4"
        style="FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=40"
        escaped=str(srt).replace("\\","/").replace(":","\\:")
        vf=f"subtitles='{escaped}':force_style='{style}'"
        run(["ffmpeg","-y","-i",str(src),"-i",str(audio),"-vf",vf,"-filter_complex","[0:a]volume=0.12[orig];[1:a]volume=1.0[voice];[orig][voice]amix=inputs=2:duration=first:dropout_transition=2[a]","-map","0:v","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","22","-c:a","aac","-shortest",str(output)])
        return {"job":job,"narration":narration,"video_url":f"/result/{job}"}
    except Exception as e:
        shutil.rmtree(folder,ignore_errors=True)
        raise HTTPException(500,f"Échec du traitement : {str(e)}")

@app.get("/result/{job}")
def result(job:str):
    path=WORK/job/"result.mp4"
    if not path.exists(): raise HTTPException(404,"Vidéo introuvable.")
    return FileResponse(path,media_type="video/mp4",filename="video_narration.mp4")
