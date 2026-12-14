"""Run with Python 3.10+ and ffprobe. Uses the standard library only."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

def require(test, message):
    if not test:
        raise ValueError(message)

def speech(path):
    # Each row has an editorial version, a listening aid and the actual TTS input.
    seen = set()
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(rows, list) and rows, "Empty narration")
    for row in rows:
        key = row["id"]
        require(key and key not in seen, f"Missing or duplicate id {key}")
        seen.add(key)
        clean, marked = row["text"], row["stress"]
        require(row["tts"].strip() and clean.strip(), f"{key}: empty voice text")
        require("\u0301" not in clean and marked.replace("\u0301","")==clean,
                f"{key}: stress copy must differ only by combining accents")
        require(not re.search(r"(?<![аеёиоуыэюя])\u0301",marked,re.I), f"{key}: misplaced accent")
        for token in re.findall("[а-яё\u0301]+",marked.lower()):
            require(token.count("\u0301")<=1, f"{key}: multiple accents in {token}")
            if token.replace("\u0301","") in {"замок","замка","замки","мука","муки","плачу",
                                              "стоит","уже","атлас","дорога","белки","стрелки",
                                              "орган","пропасть","потом","передохнуть"}:
                require("\u0301" in token, f"{key}: resolve stress for {token}")
        # A reviewed script is not evidence that the audio was reviewed.
        require(row.get("heard") is True, f"{key}: listen to the rendered line")
    print("Reviewed lines:",len(rows))

def probe(path, exe):
    require(path.is_file() and path.stat().st_size>0, f"Missing {path}")
    return json.loads(subprocess.check_output([exe,"-v","error","-show_streams","-show_format",
                                               "-of","json",str(path)]))

def subtitles(path, duration, lang):
    content=path.read_text(encoding="utf-8-sig").strip()
    def seconds(stamp):
        h,m,s,ms=map(int,re.split("[:,]",stamp))
        require(m<60 and s<60,stamp)
        return 3600*h+60*m+s+ms/1000
    prev=0
    blocks=re.split(r"\n\s*\n",content)
    for i,block in enumerate(blocks,1):
        lines=block.splitlines()
        require(3<=len(lines)<=4 and lines[0]==str(i),f"{path} cue {i}: check lines/index")
        stamp=r"(\d{2}:\d{2}:\d{2},\d{3})"
        match=re.fullmatch(stamp+" --> "+stamp,lines[1])
        require(match, f"{path} cue {i}: timestamp")
        a,b=map(seconds,match.groups())
        require(prev<=a<b<=duration+.001,f"{path} cue {i}: overlap or outside video")
        prev=b
        txt=unicodedata.normalize("NFC"," ".join(lines[2:]))
        require(not (lang=="RU" and "\u0301" in txt),f"{path} cue {i}: TTS accent")
        if max(map(len,lines[2:]))>42 or len(txt)/(b-a)>21:
            print(f"Review readability: {path.name} cue {i}")
    print(path.name,len(blocks),"cues")

def delivery(folder, languages, exe):
    for lang in languages:
        base=folder/lang.upper()
        info=probe(base.with_suffix(".mp4"),exe)
        streams=info["streams"]
        video=next((x for x in streams if x["codec_type"]=="video"),None)
        require(video and any(x["codec_type"]=="audio" for x in streams),f"{base}: need audio and video")
        require(video["width"]*9==video["height"]*16,f"{base}: expected 16:9")
        subtitles(base.with_suffix(".srt"),float(info["format"]["duration"]),lang.upper())
        fields=re.split(r"\n\s*\n",base.with_suffix(".txt").read_text(encoding="utf-8-sig").strip())
        require(len(fields)>=3 and fields[0].strip() and any(x.strip() for x in fields[1:-1])
                and re.search(r"#\w",fields[-1]),f"{base}: title, description, hashtags")
        thumb=folder/(lang.upper()+"-A.jpg")
        if not thumb.exists():
            thumb=folder/"A.jpg"
        pic=probe(thumb,exe)["streams"][0]
        require(pic["width"]*9==pic["height"]*16 and pic["width"]>=1280,f"{thumb}: size")
        print(lang,"package OK")

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--speech",type=Path)
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--langs",nargs="+",default=["RU","DE","FR"])
    cli.add_argument("--ffprobe",default="ffprobe")
    opts=cli.parse_args()
    if not (opts.speech or opts.folder):
        cli.error("Supply --speech or --folder")
    try:
        if opts.speech:
            speech(opts.speech)
        if opts.folder:
            delivery(opts.folder,opts.langs,opts.ffprobe)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))

