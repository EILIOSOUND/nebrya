"""
Video Assembly Service - FAST approach
- Scene videos: image + audio, simple scale/crop, NO per-scene subtitles
- Subtitles burned ONCE on the final concatenated video
- Background music + intro
- Output: 1920x1080 MP4 H264 movflags +faststart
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
    logger.info(f"[{label}] Running FFmpeg...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"[{label}] Failed: {result.stderr[-400:]}")
    return result


def _validate_mp4(path: Path, label: str = "") -> bool:
    if not path.exists() or path.stat().st_size < 1000:
        logger.error(f"[{label}] Missing/small: {path}")
        return False
    _ensure_ffmpeg()
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True
    )
    if r.returncode != 0 or not r.stdout.strip():
        logger.error(f"[{label}] Invalid: {r.stderr[:200]}")
        return False
    logger.info(f"[{label}] OK ({r.stdout.strip()}s)")
    return True


def get_audio_duration(audio_path: Path) -> float:
    _ensure_ffmpeg()
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True, text=True
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 30.0


def post_process_audio(audio_path: Path) -> Path:
    """Clean: denoise, trim silence, normalize, fade."""
    out = audio_path.with_suffix('.clean.mp3')
    dur = get_audio_duration(audio_path)
    cmd = [
        "ffmpeg", "-y", "-i", str(audio_path),
        "-af", (
            "afftdn=nf=-20:nr=12:nt=w,"
            "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB:"
            "stop_periods=-1:stop_silence=0.05:stop_threshold=-45dB,"
            "loudnorm=I=-16:TP=-1.5:LRA=11,"
            f"afade=t=in:d=0.15,afade=t=out:st={max(0, dur - 0.2)}:d=0.2"
        ),
        "-c:a", "libmp3lame", "-b:a", "192k", str(out)
    ]
    r = _run_ffmpeg(cmd, "audio_clean")
    if r.returncode == 0 and out.exists() and out.stat().st_size > 500:
        shutil.move(str(out), str(audio_path))
    else:
        if out.exists():
            out.unlink()
    return audio_path


def create_scene_video(
    image_path: Path, audio_path: Path, output_path: Path,
    scene_text: str, scene_index: int
) -> Path:
    """Create scene video FAST: scale+crop+fade, NO subtitles (added later on final)."""
    post_process_audio(audio_path)
    duration = get_audio_duration(audio_path)

    # Alternate pan directions
    directions = ["center", "pan_left", "center", "pan_right"]
    direction = directions[scene_index % 4]

    if direction == "pan_left":
        vf = (
            f"scale={int(VIDEO_WIDTH * 1.15)}:{int(VIDEO_HEIGHT * 1.15)}:"
            f"force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
            f"'(iw-{VIDEO_WIDTH})*t/{duration}':'(ih-{VIDEO_HEIGHT})/2',"
            f"fade=t=in:d={FADE_DURATION},fade=t=out:st={max(0,duration-FADE_DURATION)}:d={FADE_DURATION},"
            f"format=yuv420p"
        )
    elif direction == "pan_right":
        vf = (
            f"scale={int(VIDEO_WIDTH * 1.15)}:{int(VIDEO_HEIGHT * 1.15)}:"
            f"force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
            f"'(iw-{VIDEO_WIDTH})*(1-t/{duration})':'(ih-{VIDEO_HEIGHT})/2',"
            f"fade=t=in:d={FADE_DURATION},fade=t=out:st={max(0,duration-FADE_DURATION)}:d={FADE_DURATION},"
            f"format=yuv420p"
        )
    else:
        # Center: scale to fill, crop center
        vf = (
            f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:"
            f"force_original_aspect_ratio=increase,"
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},"
            f"fade=t=in:d={FADE_DURATION},fade=t=out:st={max(0,duration-FADE_DURATION)}:d={FADE_DURATION},"
            f"format=yuv420p"
        )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", str(duration),
        "-i", str(image_path),
        "-i", str(audio_path),
        "-vf", vf,
        "-map", "0:v", "-map", "1:a",
        "-c:v", VIDEO_CODEC, "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        "-shortest",
        str(output_path)
    ]

    r = _run_ffmpeg(cmd, f"scene_{scene_index}")
    if r.returncode != 0:
        raise Exception(f"Scene {scene_index} failed: {r.stderr[-200:]}")
    if not _validate_mp4(output_path, f"scene_{scene_index}"):
        raise Exception(f"Scene {scene_index} invalid")
    return output_path


def concatenate_videos(video_paths: List[Path], output_path: Path) -> Path:
    """Concatenate scenes using filter_complex concat."""
    if len(video_paths) == 1:
        shutil.copy(video_paths[0], output_path)
        return output_path

    inputs = []
    parts = []
    for i, vp in enumerate(video_paths):
        inputs.extend(["-i", str(vp)])
        parts.append(f"[{i}:v][{i}:a]")

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", "".join(parts) + f"concat=n={len(video_paths)}:v=1:a=1[vout][aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", VIDEO_CODEC, "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(output_path)
    ]
    r = _run_ffmpeg(cmd, "concat")
    if r.returncode != 0:
        raise Exception(f"Concat failed: {r.stderr[-200:]}")
    if not _validate_mp4(output_path, "concat"):
        raise Exception("Concat invalid")
    return output_path


@dataclass
class SubtitleSegment:
    start: float
    end: float
    text: str


def _build_subtitles_for_scenes(scene_texts: List[str], scene_durations: List[float]) -> List[SubtitleSegment]:
    """Build subtitle segments for the full video (all scenes concatenated)."""
    segments = []
    offset = 0.0
    for text, dur in zip(scene_texts, scene_durations):
        clean = text.replace('[PAUSE]', '.').replace('[SCENE', '').replace(']', '')
        sentences = [s.strip() for s in clean.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        total_words = sum(len(s.split()) for s in sentences)
        if total_words == 0:
            offset += dur
            continue
        tpw = dur / total_words
        t = offset
        for sentence in sentences:
            words = sentence.split()
            for i in range(0, len(words), 6):
                chunk = ' '.join(words[i:i + 6])
                cdur = max(len(words[i:i + 6]) * tpw, 1.0)
                segments.append(SubtitleSegment(t, min(t + cdur, offset + dur), chunk.upper()))
                t += cdur
        offset += dur
    return segments


def _write_ass_file(segments: List[SubtitleSegment], output_path: Path) -> Path:
    header = f"""[Script Info]
Title: Dossiers Nebrya
ScriptType: v4.00+
WrapStyle: 0
PlayResX: {VIDEO_WIDTH}
PlayResY: {VIDEO_HEIGHT}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,{SUBTITLE_FONTSIZE},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{SUBTITLE_OUTLINE_WIDTH},2,2,50,50,{SUBTITLE_MARGIN_BOTTOM},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for seg in segments:
        sh, sm, ss = int(seg.start // 3600), int((seg.start % 3600) // 60), seg.start % 60
        eh, em, es = int(seg.end // 3600), int((seg.end % 3600) // 60), seg.end % 60
        events.append(
            f"Dialogue: 0,{sh}:{sm:02d}:{ss:05.2f},{eh}:{em:02d}:{es:05.2f},"
            f"Default,,0,0,0,,{{\\fad(100,80)}}{seg.text}"
        )
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))
    return output_path


def burn_subtitles(video_path: Path, output_path: Path, scene_texts: List[str], scene_durations: List[float]) -> Path:
    """Burn subtitles onto the final concatenated video in one pass."""
    ass_path = output_path.with_suffix('.ass')
    segments = _build_subtitles_for_scenes(scene_texts, scene_durations)
    _write_ass_file(segments, ass_path)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vf", f"ass={ass_path}",
        "-c:v", VIDEO_CODEC, "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(output_path)
    ]
    r = _run_ffmpeg(cmd, "subtitles")
    if ass_path.exists():
        ass_path.unlink()
    if r.returncode != 0 or not _validate_mp4(output_path, "subtitles"):
        logger.warning("Subtitle burn failed, copying without subtitles")
        shutil.copy(video_path, output_path)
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
        f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=3:normalize=0[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart", "-shortest",
        str(output_path)
    ]
    r = _run_ffmpeg(cmd, "music")
    if r.returncode != 0 or not _validate_mp4(output_path, "music"):
        shutil.copy(video_path, output_path)
    return output_path


def add_intro_outro(video_path: Path, output_path: Path, title: str) -> Path:
    """Add intro: create 4s title card, then concat with stream copy (instant)."""
    safe = title[:45].replace("'", "").replace('"', '').replace(":", " -")
    intro_path = output_path.with_name("_intro_temp.mp4")

    # Step 1: Create 4-second intro clip (fast - only 4s to encode)
    cmd_intro = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:r={VIDEO_FPS}:d=4",
        "-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100:d=4",
        "-vf", (
            f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
            f"text='{safe}':fontcolor=white:fontsize=52:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:"
            f"alpha='if(lt(t\\,0.5)\\,t/0.5\\,if(lt(t\\,3.5)\\,1\\,(4-t)/0.5))',"
            f"format=yuv420p"
        ),
        "-t", "4",
        "-c:v", VIDEO_CODEC, "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(intro_path)
    ]
    r = _run_ffmpeg(cmd_intro, "intro_clip")
    if r.returncode != 0 or not _validate_mp4(intro_path, "intro_clip"):
        logger.warning("Intro clip failed, skipping intro")
        shutil.copy(video_path, output_path)
        return output_path

    # Step 2: Concat intro + main using demuxer with stream copy (instant)
    concat_list = output_path.with_suffix('.concat.txt')
    with open(concat_list, 'w') as f:
        f.write(f"file '{intro_path}'\nfile '{video_path}'\n")

    cmd_concat = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output_path)
    ]
    r = _run_ffmpeg(cmd_concat, "intro_concat")

    # Cleanup
    if intro_path.exists():
        intro_path.unlink()
    if concat_list.exists():
        concat_list.unlink()

    if r.returncode != 0 or not _validate_mp4(output_path, "intro_final"):
        logger.warning("Intro concat failed, copying without intro")
        shutil.copy(video_path, output_path)
    return output_path
