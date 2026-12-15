# -*- coding: utf-8 -*-
"""align.py: 3D Studio Timing & Word-by-Word Alignment Engine.

Supports:
  - whisper_srt: auto-transcribes audio/vo.* using faster-whisper or openai-whisper to SRT
  - srt / elevenlabs / cartesia JSON / energy DP fallback -> build/timing.json
  - estimate: syllable/pace timing when no VO file exists yet
"""
from array import array
import json
import math
import os
import re
import shutil
import subprocess
import sys

SR = 16000


def plain(t):
    return (t or "").replace("*", "")


def load_story(proj):
    with open(os.path.join(proj, "story.json"), encoding="utf-8") as f:
        return json.load(f)


def lines_of(story):
    out = []
    for si, sh in enumerate(story.get("shots", [])):
        for l in sh.get("lines", []):
            o = {"text": l} if isinstance(l, str) else dict(l)
            o["shot"] = si
            out.append(o)
    return out


def tokens(text):
    return [w for w in re.findall(r"[\w'’\u0900-\u097F]+(?:[.,!?…]+|\.\.\.)?", plain(text).replace("—", " ").replace("-", " "))]


def syllables(word):
    w = re.sub(r"[^a-z\u0900-\u097F]", "", word.lower())
    if not w:
        return 1.0
    groups = re.findall(r"[aeiouy\u0905-\u0914\u093e-\u094c]+", w)
    n = len(groups)
    if w.endswith("e") and n > 1 and not w.endswith(("le", "ee")):
        n -= 1
    if re.search(r"\d", word):
        n = max(n, len(word))
    return max(1, n) + 0.15 * len(w) / 4


def ffmpeg_decode(path, sr=SR, mono=True):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1" if mono else "2", "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    arr = array("f")
    arr.frombytes(raw[: (len(raw) // 4) * 4])
    return arr


def est_line(text, speed=1.0):
    p = plain(text).strip()
    if not p:
        return 0.5
    words = len(p.split())
    d = 0.1 + words * 0.25
    if re.search(r'[.!?]["\']?$', p):
        d += 0.12
    if re.search(r"(\.\.\.|…)$", p):
        d += 0.2
    if p.endswith(","):
        d += 0.05
    return max(0.32, d) / speed


def save_timing(proj, lines, source, total=None, words=None):
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    d = {"source": source, "lines": lines}
    if total:
        d["total"] = round(float(total), 3)
    if words:
        d["words"] = words
    outp = os.path.join(proj, "build", "timing.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    print(f"build/timing.json ({source}, {len(lines)} lines" + (f", audio {total:.2f}s" if total else "") + ")")
    return outp


def cmd_estimate(proj, speed=None):
    st = load_story(proj)
    L = lines_of(st)
    sp = float(speed or st.get("speed", 1.0))
    t = float(st.get("lead", 0))
    out = []
    for si, sh in enumerate(st.get("shots", [])):
        ls = [l for l in L if l["shot"] == si]
        for l in ls:
            d = l.get("dur") or est_line(l.get("text", ""), sp)
            out.append({"text": l.get("text", ""), "start": round(t, 3), "end": round(t + d, 3)})
            t += d + l.get("pause", 0)
        t += sh.get("hold", 0) if ls else sh.get("dur", 1)
    return save_timing(proj, out, "estimate", t)


def norm(w):
    return re.sub(r"[^\w\u0900-\u097F]", "", w.lower().replace("’", "'"))


def match_words(words, src):
    out = []
    j = 0
    for w in words:
        target = norm(w["w"])
        found = None
        for k in range(j, min(len(src), j + 8)):
            sw = norm(src[k]["w"])
            if sw == target or (target and len(target) >= 3 and sw.startswith(target[:4])):
                found = k
                break
        if found is None and j < len(src):
            found = j
        if found is None:
            prev_end = out[-1]["end"] if out else 0.0
            out.append({"w": w["w"], "start": prev_end, "end": round(prev_end + 0.2, 3)})
            continue
        out.append({"w": w["w"], "start": float(src[found]["start"]), "end": float(src[found]["end"])})
        j = found + 1
    return out


def words_from_srt(path, words):
    txt = open(path, encoding="utf-8").read()
    cues = []
    for b in re.split(r"\n\s*\n", txt.strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
        if not m:
            continue
        g = list(map(int, m.groups()))
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        rows = b.split("\n")
        body = " ".join(rows[2:]) if re.match(r"^\d+$", rows[0].strip()) else " ".join(rows[1:])
        toks = tokens(body)
        wt = [syllables(x) for x in toks]
        tot = sum(wt) or 1.0
        t = a
        for x, ww in zip(toks, wt):
            d = (e - a) * ww / tot
            cues.append({"w": x, "start": t, "end": t + d})
            t += d
    return match_words(words, cues)


def words_from_alignment_json(js, words):
    """Supports Cartesia word list, ElevenLabs forced-alignment words[], or char timestamps."""
    if isinstance(js, dict) and "words" in js and js["words"]:
        first = js["words"][0]
        if isinstance(first, dict) and ("start" in first or "w" in first):
            src = [{"w": x.get("text") or x.get("word") or x.get("w"), "start": x["start"], "end": x["end"]} for x in js["words"] if (x.get("text") or x.get("word") or x.get("w"))]
            return match_words(words, src)
    al = js.get("normalized_alignment") or js.get("alignment") or js
    ch = al.get("characters", [])
    s = al.get("character_start_times_seconds") or [x / 1000 for x in al.get("char_start_times_ms", [])]
    e = al.get("character_end_times_seconds") or [x / 1000 for x in al.get("char_end_times_ms", [])]
    src, cur = [], None
    for c, a, b in zip(ch, s, e):
        if c.strip() == "" or c in "<>":
            if cur:
                src.append(cur)
                cur = None
            continue
        if cur is None:
            cur = {"w": c, "start": a, "end": b}
        else:
            cur["w"] += c
            cur["end"] = b
    if cur:
        src.append(cur)
    src = [x for x in src if re.search(r"\w", x["w"])]
    return match_words(words, src)


def transcribe_word_timestamps(audio_path):
    """Uses faster-whisper or openai-whisper if available to extract exact word timings."""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segs, _ = model.transcribe(audio_path, word_timestamps=True)
        out = []
        for seg in segs:
            for w in getattr(seg, "words", []) or []:
                if w.word.strip():
                    out.append({"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
        if out:
            return out, "faster-whisper"
    except Exception:
        pass
    try:
        import whisper
        model = whisper.load_model("tiny")
        res = model.transcribe(audio_path, word_timestamps=True)
        out = []
        for seg in res.get("segments", []):
            for w in seg.get("words", []):
                if w.get("word", "").strip():
                    out.append({"w": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)})
        if out:
            return out, "openai-whisper"
    except Exception:
        pass
    return None, None


def align_by_energy(words, x, sr=SR):
    """Pure Python stdlib RMS energy + dynamic-programming aligner (zero numpy required!)."""
    hop = int(sr * 0.01)
    win = int(sr * 0.03)
    lx = len(x)
    n = max(1, (lx - win) // hop)
    db = []
    for i in range(n):
        s0 = i * hop
        s1 = min(lx, s0 + win)
        cnt = max(1, s1 - s0)
        sq = 0.0
        for k in range(s0, s1):
            v = x[k]
            sq += v * v
        rms = math.sqrt(sq / cnt + 1e-12)
        db.append(20.0 * math.log10(rms + 1e-9))
    dbs = []
    for i in range(n):
        a = max(0, i - 2)
        b = min(n, i + 3)
        dbs.append(sum(db[a:b]) / max(1, b - a))
    sd = sorted(dbs)
    floor = sd[min(n - 1, int(0.10 * (n - 1)))]
    peak = sd[min(n - 1, int(0.95 * (n - 1)))]
    thr = floor + max(6.0, (peak - floor) * 0.28)
    act = [v > thr for v in dbs]
    segs, i = [], 0
    while i < n:
        if act[i]:
            j = i
            while j < n and act[j]:
                j += 1
            segs.append([i * 0.01, j * 0.01])
            i = j
        else:
            i += 1
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < 0.07:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    segs = [s for s in merged if s[1] - s[0] > 0.05]
    if not segs:
        segs = [[0.05, max(0.2, lx / sr - 0.05)]]
    wts = [syllables(w["w"]) for w in words]
    cum = [0.0]
    for wv in wts:
        cum.append(cum[-1] + wv)
    total_w = cum[-1] or 1.0
    seg_d = [b - a for a, b in segs]
    Ts = sum(seg_d) or 1.0
    gaps, acc = [], 0.0
    for i in range(len(segs) - 1):
        acc += seg_d[i]
        gaps.append({"s": acc / Ts, "len": segs[i + 1][0] - segs[i][1], "i": i})
    K = len(words) - 1
    bpos = [cum[k + 1] / total_w for k in range(K)]

    def bscore(k):
        w = words[k]["w"]
        if re.search(r"(\.\.\.|…|[.!?])$", w):
            return 1.0
        if w.endswith(","):
            return 0.6
        if words[k].get("lineEnd"):
            return 0.35
        return 0.08

    BS = [bscore(k) for k in range(K)]
    GS = [min(g["len"], 0.5) / 0.5 for g in gaps]
    J, INF = len(gaps), 1e9
    dp = [[INF] * (K + 1) for _ in range(J + 1)]
    bt = [[0] * (K + 1) for _ in range(J + 1)]
    dp[0][0] = 0.0
    for i in range(J + 1):
        for k in range(K + 1):
            if i == 0 and k == 0:
                continue
            best, how = INF, 0
            if i > 0 and k > 0:
                c = dp[i - 1][k - 1] + 60.0 * (bpos[k - 1] - gaps[i - 1]["s"]) ** 2 - 1.2 * GS[i - 1] * BS[k - 1]
                if c < best:
                    best, how = c, 1
            if k > 0:
                c = dp[i][k - 1] + 0.9 * BS[k - 1]
                if c < best:
                    best, how = c, 2
            if i > 0:
                c = dp[i - 1][k] + 0.25 + 1.0 * GS[i - 1]
                if c < best:
                    best, how = c, 3
            dp[i][k], bt[i][k] = best, how
    anchors, i, k = {}, J, K
    while i > 0 or k > 0:
        h = bt[i][k]
        if h == 1:
            anchors[k - 1] = gaps[i - 1]
            i -= 1
            k -= 1
        elif h == 2:
            k -= 1
        else:
            i -= 1

    def speech_to_real(s):
        s = min(max(s, 0), 1) * Ts
        acc_s = 0.0
        for a, b in segs:
            d = b - a
            if s <= acc_s + d + 1e-9:
                return a + (s - acc_s)
            acc_s += d
        return segs[-1][1]

    keys = sorted(anchors)
    pts = [(-1, 0.0)] + [(k, anchors[k]["s"]) for k in keys] + [(K, 1.0)]
    bs = []
    for k in range(K):
        if k in anchors:
            bs.append(anchors[k]["s"])
            continue
        lo = max(p for p in pts if p[0] < k)
        hi = min(p for p in pts if p[0] > k)
        wlo = cum[lo[0] + 1] if lo[0] >= 0 else 0
        whi = cum[hi[0] + 1] if hi[0] < K else total_w
        f = (cum[k + 1] - wlo) / max(1e-9, whi - wlo)
        bs.append(lo[1] + (hi[1] - lo[1]) * f)
    out = []
    for idx, w in enumerate(words):
        st = segs[0][0] if idx == 0 else (segs[anchors[idx - 1]["i"] + 1][0] if (idx - 1) in anchors else speech_to_real(bs[idx - 1]))
        en = segs[-1][1] if idx == K else (segs[anchors[idx]["i"]][1] if idx in anchors else speech_to_real(bs[idx]))
        out.append({"w": w["w"], "start": round(st, 3), "end": round(max(en, st + 0.05), 3)})
    return out


def align_project(proj, audio=None, alignment=None, srt=None, use_whisper=True):
    st = load_story(proj)
    L = lines_of(st)
    if not audio and os.path.isdir(os.path.join(proj, "audio")):
        audio = next(
            (os.path.join("audio", f) for f in sorted(os.listdir(os.path.join(proj, "audio")))
             if f.lower().startswith("vo") and f.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"))),
            None,
        )
    if not audio:
        raise SystemExit("no voice-over found: place audio/vo.mp3 (or .wav) or pass --audio")
    apath = audio if os.path.isabs(audio) else os.path.join(proj, audio)
    x16 = ffmpeg_decode(apath, SR)
    total = len(x16) / SR
    words = []
    for li, l in enumerate(L):
        toks = tokens(l.get("text", ""))
        for k, t in enumerate(toks):
            words.append({"w": t, "line": li, "lineEnd": k == len(toks) - 1})
    if not words:
        raise SystemExit("story.json has no spoken lines")

    al_auto = os.path.join(proj, "build", "vo_words.json")
    if not alignment and os.path.exists(al_auto):
        alignment = al_auto

    if alignment:
        p = alignment if os.path.isabs(alignment) else os.path.join(proj, alignment)
        aligned = words_from_alignment_json(json.load(open(p, encoding="utf-8")), words)
        source = "alignment-json"
    elif srt:
        p = srt if os.path.isabs(srt) else os.path.join(proj, srt)
        aligned = words_from_srt(p, words)
        source = "srt"
    else:
        w_src, w_kind = transcribe_word_timestamps(apath) if use_whisper else (None, None)
        if w_src:
            aligned = match_words(words, w_src)
            source = w_kind
        else:
            aligned = align_by_energy(words, x16, SR)
            source = "energy"

    for w, a in zip(words, aligned):
        w.update(start=a["start"], end=a["end"])
    out = []
    for li, l in enumerate(L):
        ws = [w for w in words if w["line"] == li]
        if ws:
            out.append({"text": l.get("text", ""), "start": ws[0]["start"], "end": ws[-1]["end"]})
        else:
            out.append({"text": l.get("text", ""), "start": None, "end": None})
    for i, o in enumerate(out):
        if o["start"] is None:
            prev_end = next((out[k]["end"] for k in range(i - 1, -1, -1) if out[k]["end"] is not None), 0.0)
            nxt = next((out[k]["start"] for k in range(i + 1, len(out)) if out[k]["start"] is not None), prev_end + (L[i].get("dur") or 0.5))
            o["start"] = prev_end
            o["end"] = max(prev_end + 0.05, nxt)
    for i in range(1, len(out)):
        if out[i]["start"] < out[i - 1]["start"] + 0.05:
            out[i]["start"] = round(out[i - 1]["start"] + 0.05, 3)
        out[i]["end"] = max(out[i]["end"], out[i]["start"] + 0.05)

    return save_timing(proj, out, source, total, words=[{k: w[k] for k in ("w", "start", "end", "line")} for w in words])
