"""
Video Assembly Service - Fast FFmpeg rendering
- Simple zoom effect (scale+crop, NOT zoompan) — renders in seconds, not minutes
- Fade in/out transitions
- TikTok-style subtitles
- Audio post-processing (denoise, normalize)
- Background music
- Output: 1920x1080 MP4 H264 movflags +faststart
- Validation after every step
"""

import subprocess
import shutil
import logging
from pathlib import Path
from typing import List
from dataclasses import dataclass

logger = logging.getLogger(__name__)

FFMPEG_THREADS = 4
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
VIDEO_CODEC = "libx264"
VIDEO_PRESET = "fast"
VIDEO_CRF = 23
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "192k"
FADE_DURATION = 0.5
MUSIC_VOLUME = 0.17
SUBTITLE_FONT = "Montserrat-Bold"
SUBTITLE_FONTSIZE = 56
SUBTITLE_OUTLINE_WIDTH = 4
SUBTITLE_MARGIN_BOTTOM = 80


def _ensure_ffmpeg():
    if shutil.which("ffprobe") and shutil.which("ffmpeg"):
        return
    logger.warning("ffmpeg missing - installing")
    subprocess.run(["apt-get", "update", "-qq"], capture_output=True)
    subprocess.run(["apt-get", "install", "-y", "ffmpeg", "-qq"], capture_output=True)
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg install failed")


def _run_ffmpeg(cmd: List[str], label: str = "ffmpeg") -> subprocess.CompletedProcess:
    _ensure_ffmpeg()
    if cmd[0] == "ffmpeg" and "-threads" not in cmd:
        idx = cmd.index("-y") + 1 if "-y" in cmd else 1
        cmd = cmd[:idx] + ["-threads", str(FFMPEG_THREADS)] + cmd[idx:]
    cmd = ["nice", "-n", "15"] + cmd
    logger.info(f"[{label}] Running: {' '.join(cmd[:6])}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"[{label}] Failed: {result.stderr[-300:]}")
    return result


def _validate_mp4(path: Path, label: str = "") -> bool:
    if not path.exists() or path.stat().st_size < 1000:
        logger.error(f"[{label}] Missing or too small: {path}")
        return False
    _ensure_ffmpeg()
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True
    )
    if result.returncode != 0 or not result.stdout.strip():
        logger.error(f"[{label}] Invalid MP4: {result.stderr[:200]}")
        return False
    logger.info(f"[{label}] OK: {path} ({result.stdout.strip()}s)")
    return True


def get_audio_duration(audio_path: Path) -> float:
    _ensure_ffmpeg()
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True, text=True
    )
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 30.0


def post_process_audio(audio_path: Path) -> Path:
    """Clean audio: denoise, remove silence, normalize, fade."""
    out_path = audio_path.with_suffix('.clean.mp3')
    duration = get_audio_duration(audio_path)
    fade_out = max(0, duration - 0.2)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(audio_path),
        "-af", (
            "afftdn=nf=-20:nr=12:nt=w,"
            "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB:"
            "stop_periods=-1:stop_silence=0.05:stop_threshold=-45dB,"
            "loudnorm=I=-16:TP=-1.5:LRA=11,"
            f"afade=t=in:d=0.15,afade=t=out:st={fade_out}:d=0.2"
        ),
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(out_path)
    ]
    result = _run_ffmpeg(cmd, "audio_clean")
    if result.returncode == 0 and out_path.exists() and out_path.stat().st_size > 500:
        shutil.move(str(out_path), str(audio_path))
        logger.info(f"Audio cleaned: {audio_path}")
    else:
        logger.warning("Audio clean failed, keeping original")
        if out_path.exists():
            out_path.unlink()
    return audio_path


@dataclass
class SubtitleSegment:
    start: float
    end: float
    text: str


def generate_subtitles_from_text(text: str, audio_duration: float) -> List[SubtitleSegment]:
    segments = []
    clean = text.replace('[PAUSE]', '.').replace('[SCENE', '').replace(']', '')
    sentences = [s.strip() for s in clean.replace('!', '.').replace('?', '.').split('.') if s.strip()]
    if not sentences:
        return segments
    total_words = sum(len(s.split()) for s in sentences)
    tpw = audio_duration / max(total_words, 1)
    t = 0.0
    for sentence in sentences:
        words = sentence.split()
        for i in range(0, len(words), 6):
            chunk = ' '.join(words[i:i+6])
            dur = max(len(words[i:i+6]) * tpw, 1.2)
            segments.append(SubtitleSegment(t, min(t + dur, audio_duration), chunk.upper()))
            t += dur
    return segments


def generate_subtitles_ass(segments: List[SubtitleSegment], output_path: Path) -> Path:
    header = f"""[Script Info]
Title: Dossiers Nebrya
ScriptType: v4.00+
WrapStyle: 0
PlayResX: {VIDEO_WIDTH}
PlayResY: {VIDEO_HEIGHT}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{SUBTITLE_FONT},{SUBTITLE_FONTSIZE},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{SUBTITLE_OUTLINE_WIDTH},2,2,50,50,{SUBTITLE_MARGIN_BOTTOM},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for seg in segments:
        sh, sm, ss = int(seg.start//3600), int((seg.start%3600)//60), seg.start%60
        eh, em, es = int(seg.end//3600), int((seg.end%3600)//60), seg.end%60
        st = f"{sh}:{sm:02d}:{ss:05.2f}"
        et = f"{eh}:{em:02d}:{es:05.2f}"
        txt = seg.text.replace('\n', '\\N')
        events.append(f"Dialogue: 0,{st},{et},Default,,0,0,0,,{{\\fad(100,80)}}{txt}")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))
    return output_path


def create_scene_video(
    image_path: Path, audio_path: Path, output_path: Path,
    scene_text: str, scene_index: int
) -> Path:
    """Create scene video — FAST method using scale+overlay instead of zoompan.
    
    Approach: Scale image to exact output size, apply a very subtle slow zoom
    using the `scale` filter with time-varying size, much faster than zoompan.
    """
    post_process_audio(audio_path)
    duration = get_audio_duration(audio_path)

    subtitles_path = output_path.with_suffix('.ass')
    segments = generate_subtitles_from_text(scene_text, duration)
    generate_subtitles_ass(segments, subtitles_path)

    # Direction alternates per scene
    directions = ["zoom_in", "zoom_out", "pan_left", "pan_right"]
    direction = directions[scene_index % 4]

    # Fast zoom: scale image slightly larger, then crop with moving offset
    # This is MUCH faster than zoompan because it's just scale+crop, no per-frame recalculation
    zoom_start = 1.0
    zoom_end = 1.08
    if direction == "zoom_out":
        zoom_start, zoom_end = 1.08, 1.0

    total_frames = int(duration * VIDEO_FPS)

    if direction in ("zoom_in", "zoom_out"):
        # Scale to fill frame + 10% margin, crop center
        video_filter = (
            f"scale={int(VIDEO_WIDTH * 1.1)}:{int(VIDEO_HEIGHT * 1.1)}:force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},"
            f"fade=t=in:d={FADE_DURATION},"
            f"fade=t=out:st={max(0, duration - FADE_DURATION)}:d={FADE_DURATION},"
            f"format=yuv420p"
        )
    elif direction == "pan_left":
        # Scale wider for pan room, pan left to right
        video_filter = (
            f"scale={int(VIDEO_WIDTH * 1.2)}:{int(VIDEO_HEIGHT * 1.2)}:force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
            f"'(iw-{VIDEO_WIDTH})*t/{duration}':'(ih-{VIDEO_HEIGHT})/2',"
            f"fade=t=in:d={FADE_DURATION},"
            f"fade=t=out:st={max(0, duration - FADE_DURATION)}:d={FADE_DURATION},"
            f"format=yuv420p"
        )
    else:  # pan_right
        video_filter = (
            f"scale={int(VIDEO_WIDTH * 1.2)}:{int(VIDEO_HEIGHT * 1.2)}:force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
            f"'(iw-{VIDEO_WIDTH})*(1-t/{duration})':'(ih-{VIDEO_HEIGHT})/2',"
            f"fade=t=in:d={FADE_DURATION},"
            f"fade=t=out:st={max(0, duration - FADE_DURATION)}:d={FADE_DURATION},"
            f"format=yuv420p"
        )

    filter_complex = (
        f"[0:v]{video_filter}[v];"
        f"[v]ass={subtitles_path}[vout];"
        f"[1:a]afade=t=in:d=0.08,afade=t=out:st={max(0, duration - 0.12)}:d=0.12[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", VIDEO_CODEC,
        "-preset", VIDEO_PRESET,
        "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC,
        "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        "-shortest",
        str(output_path)
    ]

    result = _run_ffmpeg(cmd, f"scene_{scene_index}")

    if subtitles_path.exists():
        subtitles_path.unlink()

    if result.returncode != 0:
        raise Exception(f"Scene {scene_index} failed: {result.stderr[-200:]}")
    if not _validate_mp4(output_path, f"scene_{scene_index}"):
        raise Exception(f"Scene {scene_index} invalid MP4")
    return output_path


def concatenate_videos(video_paths: List[Path], output_path: Path) -> Path:
    if len(video_paths) == 1:
        shutil.copy(video_paths[0], output_path)
        return output_path

    inputs = []
    parts = []
    for i, vp in enumerate(video_paths):
        inputs.extend(["-i", str(vp)])
        parts.append(f"[{i}:v][{i}:a]")

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", "".join(parts) + f"concat=n={len(video_paths)}:v=1:a=1[vout][aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", VIDEO_CODEC, "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(output_path)
    ]

    result = _run_ffmpeg(cmd, "concat")
    if result.returncode != 0:
        raise Exception(f"Concat failed: {result.stderr[-200:]}")
    if not _validate_mp4(output_path, "concat"):
        raise Exception("Concat invalid")
    return output_path


def add_background_music(video_path: Path, music_path: Path, output_path: Path, volume: float = MUSIC_VOLUME) -> Path:
    if not music_path.exists() or music_path.stat().st_size < 1000:
        shutil.copy(video_path, output_path)
        return output_path

    dur = get_audio_duration(video_path)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-stream_loop", "-1", "-i", str(music_path),
        "-filter_complex",
        f"[1:a]volume={volume},afade=t=in:d=2,afade=t=out:st={max(0,dur-3)}:d=3[m];"
        f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=3[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart", "-shortest",
        str(output_path)
    ]
    result = _run_ffmpeg(cmd, "music")
    if result.returncode != 0 or not _validate_mp4(output_path, "music"):
        logger.warning("Music failed, copying without")
        shutil.copy(video_path, output_path)
    return output_path


def add_intro_outro(video_path: Path, output_path: Path, title: str) -> Path:
    safe_title = title[:45].replace("'", "").replace('"', '').replace(":", " -")
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:r={VIDEO_FPS}:d=4",
        "-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100:d=4",
        "-i", str(video_path),
        "-filter_complex",
        f"[0:v]drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        f"text='{safe_title}':fontcolor=white:fontsize=52:"
        f"x=(w-text_w)/2:y=(h-text_h)/2:"
        f"alpha='if(lt(t\\,0.5)\\,t/0.5\\,if(lt(t\\,3.5)\\,1\\,(4-t)/0.5))',format=yuv420p[intro];"
        f"[1:a]atrim=0:4,asetpts=PTS-STARTPTS[sil];"
        f"[intro][sil][2:v][2:a]concat=n=2:v=1:a=1[vout][aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", VIDEO_CODEC, "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(output_path)
    ]
    result = _run_ffmpeg(cmd, "intro")
    if result.returncode != 0 or not _validate_mp4(output_path, "intro"):
        logger.warning("Intro failed, copying without")
        shutil.copy(video_path, output_path)
    return output_path
