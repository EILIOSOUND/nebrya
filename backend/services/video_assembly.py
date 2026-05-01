"""
Video Assembly Service - FFmpeg-based video production
- Ken Burns effect (slow zoom)
- Fade in/out transitions
- TikTok-style subtitles (Montserrat Bold, white + black stroke)
- Auto-sync subtitles with voice
- Audio post-processing (denoise, normalize, fade)
- Background music (15-20% volume)
- Output: 1920x1080 MP4 H264 with movflags +faststart
- Validation after every step
"""

import subprocess
import shutil
import logging
from pathlib import Path
from typing import List
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Maximum FFmpeg threads to prevent CPU overload
FFMPEG_THREADS = 2

# ============ VIDEO CONFIGURATION ============
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
VIDEO_CODEC = "libx264"
VIDEO_PRESET = "medium"
VIDEO_CRF = 23
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "192k"

# Ken Burns effect
KEN_BURNS_ZOOM_SPEED = 0.0003
KEN_BURNS_MAX_ZOOM = 1.12

# Fade transition
FADE_DURATION = 0.5

# Background music volume (17%)
MUSIC_VOLUME = 0.17

# Subtitle styling (TikTok style)
SUBTITLE_FONT = "Montserrat-Bold"
SUBTITLE_FONTSIZE = 56
SUBTITLE_OUTLINE_WIDTH = 4
SUBTITLE_MARGIN_BOTTOM = 80


# ============ CORE HELPERS ============

def _ensure_ffmpeg():
    """Verify ffmpeg/ffprobe are available; install if missing."""
    if shutil.which("ffprobe") and shutil.which("ffmpeg"):
        return
    logger.warning("ffmpeg/ffprobe missing - installing now")
    subprocess.run(["apt-get", "update", "-qq"], capture_output=True)
    subprocess.run(["apt-get", "install", "-y", "ffmpeg", "-qq"], capture_output=True)
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg installation failed - ffprobe still not found")
    logger.info("ffmpeg installed successfully")


def _run_ffmpeg(cmd: List[str], label: str = "ffmpeg") -> subprocess.CompletedProcess:
    """Run an FFmpeg command with thread limits and lower CPU priority."""
    _ensure_ffmpeg()
    if cmd[0] == "ffmpeg" and "-threads" not in cmd:
        idx = cmd.index("-y") + 1 if "-y" in cmd else 1
        cmd = cmd[:idx] + ["-threads", str(FFMPEG_THREADS)] + cmd[idx:]
    cmd = ["nice", "-n", "15"] + cmd
    logger.info(f"[{label}] Running: {' '.join(cmd[:8])}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"[{label}] FFmpeg failed (rc={result.returncode}): {result.stderr[-500:]}")
    return result


def _validate_mp4(path: Path, label: str = "") -> bool:
    """Validate an MP4 file is readable by ffprobe."""
    if not path.exists() or path.stat().st_size < 1000:
        logger.error(f"[{label}] File missing or too small: {path}")
        return False
    _ensure_ffmpeg()
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True
    )
    if result.returncode != 0 or not result.stdout.strip():
        logger.error(f"[{label}] Invalid MP4: {path} - {result.stderr[:200]}")
        return False
    logger.info(f"[{label}] Validated: {path} (duration={result.stdout.strip()}s)")
    return True


def get_audio_duration(audio_path: Path) -> float:
    """Get audio duration using ffprobe."""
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


# ============ AUDIO POST-PROCESSING ============

def post_process_audio(audio_path: Path) -> Path:
    """Clean audio: denoise, remove silence, normalize volume, smooth edges.

    Pipeline:
    1. afftdn        - FFT-based noise reduction (removes hiss/breath noise)
    2. silenceremove  - strip leading/trailing silence
    3. loudnorm      - EBU R128 loudness normalization
    4. afade          - smooth fade in (0.15s) and fade out (0.15s)
    """
    out_path = audio_path.with_suffix('.clean.mp3')

    # Get duration for fade-out calculation
    duration = get_audio_duration(audio_path)
    fade_out_start = max(0, duration - 0.2)

    audio_filter = (
        "afftdn=nf=-20:nr=12:nt=w,"
        "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB:"
        "stop_periods=-1:stop_silence=0.05:stop_threshold=-45dB,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,"
        f"afade=t=in:d=0.15,afade=t=out:st={fade_out_start}:d=0.2"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(audio_path),
        "-af", audio_filter,
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(out_path)
    ]

    result = _run_ffmpeg(cmd, "audio_clean")

    if result.returncode != 0 or not out_path.exists() or out_path.stat().st_size < 500:
        logger.warning(f"Audio post-processing failed, keeping original: {audio_path}")
        return audio_path

    # Replace original with cleaned version
    shutil.move(str(out_path), str(audio_path))
    logger.info(f"Audio cleaned: {audio_path}")
    return audio_path


# ============ SUBTITLE GENERATION ============

@dataclass
class SubtitleSegment:
    start: float
    end: float
    text: str


def generate_subtitles_from_text(text: str, audio_duration: float) -> List[SubtitleSegment]:
    """Generate auto-synced subtitle segments from text."""
    segments = []
    clean_text = text.replace('[PAUSE]', '.').replace('[SCENE', '').replace(']', '')
    sentences = [s.strip() for s in clean_text.replace('!', '.').replace('?', '.').split('.') if s.strip()]

    if not sentences:
        return segments

    total_words = sum(len(s.split()) for s in sentences)
    time_per_word = audio_duration / max(total_words, 1)
    current_time = 0.0

    for sentence in sentences:
        words = sentence.split()
        if not words:
            continue
        for i in range(0, len(words), 6):
            chunk_words = words[i:i+6]
            chunk = ' '.join(chunk_words)
            chunk_duration = max(len(chunk_words) * time_per_word, 1.2)
            segments.append(SubtitleSegment(
                start=current_time,
                end=min(current_time + chunk_duration, audio_duration),
                text=chunk.upper()
            ))
            current_time += chunk_duration

    return segments


def generate_subtitles_ass(segments: List[SubtitleSegment], output_path: Path) -> Path:
    """Generate ASS subtitle file with TikTok-style animation."""
    ass_header = f"""[Script Info]
Title: Dossiers Nebrya Subtitles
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
        start_h = int(seg.start // 3600)
        start_m = int((seg.start % 3600) // 60)
        start_s = seg.start % 60
        end_h = int(seg.end // 3600)
        end_m = int((seg.end % 3600) // 60)
        end_s = seg.end % 60
        start_time = f"{start_h}:{start_m:02d}:{start_s:05.2f}"
        end_time = f"{end_h}:{end_m:02d}:{end_s:05.2f}"
        text = seg.text.replace('\n', '\\N')
        animated_text = f"{{\\fad(100,80)\\t(0,80,\\fscx105\\fscy105)\\t(80,160,\\fscx100\\fscy100)}}{text}"
        events.append(f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{animated_text}")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events))

    logger.info(f"Generated subtitles: {output_path}")
    return output_path


# ============ KEN BURNS ============

def generate_ken_burns_filter(duration: float, direction: str = "zoom_in") -> str:
    """Generate FFmpeg filter for Ken Burns slow zoom effect."""
    total_frames = int(duration * VIDEO_FPS)

    if direction == "zoom_in":
        return (
            f"scale=4000:-1,"
            f"zoompan=z='min(zoom+{KEN_BURNS_ZOOM_SPEED},{KEN_BURNS_MAX_ZOOM})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )
    elif direction == "zoom_out":
        return (
            f"scale=4000:-1,"
            f"zoompan=z='if(lte(zoom,1.0),{KEN_BURNS_MAX_ZOOM},max(1.0,zoom-{KEN_BURNS_ZOOM_SPEED}))':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )
    elif direction == "pan_left":
        return (
            f"scale=4000:-1,"
            f"zoompan=z='1.08':"
            f"x='iw/2-(iw/zoom/2)+((iw/zoom)*0.08*(on/{total_frames}))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )
    else:
        return (
            f"scale=4000:-1,"
            f"zoompan=z='1.08':"
            f"x='iw/2-(iw/zoom/2)-((iw/zoom)*0.08*(on/{total_frames}))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )


# ============ SCENE VIDEO CREATION ============

def create_scene_video(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    scene_text: str,
    scene_index: int
) -> Path:
    """Create video segment for a single scene with Ken Burns + subtitles.

    Audio is post-processed (denoise + normalize) before assembly.
    """
    # Step 0: Post-process audio (denoise, normalize, fade)
    post_process_audio(audio_path)

    duration = get_audio_duration(audio_path)
    directions = ["zoom_in", "zoom_out", "pan_left", "pan_right"]
    direction = directions[scene_index % len(directions)]
    ken_burns = generate_ken_burns_filter(duration, direction)

    subtitles_path = output_path.with_suffix('.ass')
    segments = generate_subtitles_from_text(scene_text, duration)
    generate_subtitles_ass(segments, subtitles_path)

    # Audio filter: crossfade-friendly padding + slight fade
    audio_filter = "afade=t=in:d=0.08,afade=t=out:st={fade_out}:d=0.12".format(
        fade_out=max(0, duration - 0.12)
    )

    filter_complex = (
        f"[0:v]{ken_burns},"
        f"fade=t=in:st=0:d={FADE_DURATION},"
        f"fade=t=out:st={max(0, duration - FADE_DURATION)}:d={FADE_DURATION},"
        f"format=yuv420p[v];"
        f"[v]ass={subtitles_path}[vout];"
        f"[1:a]{audio_filter}[aout]"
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
        raise Exception(f"Scene {scene_index} produced invalid MP4")

    return output_path


# ============ CONCATENATION ============

def concatenate_videos(video_paths: List[Path], output_path: Path) -> Path:
    """Concatenate video segments using filter_complex concat for reliable output."""
    if len(video_paths) == 1:
        shutil.copy(video_paths[0], output_path)
        return output_path

    # Build filter_complex concat with all inputs
    inputs = []
    filter_parts = []
    for i, vp in enumerate(video_paths):
        inputs.extend(["-i", str(vp)])
        filter_parts.append(f"[{i}:v][{i}:a]")

    filter_str = "".join(filter_parts) + f"concat=n={len(video_paths)}:v=1:a=1[vout][aout]"

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_str,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", VIDEO_CODEC,
        "-preset", VIDEO_PRESET,
        "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC,
        "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(output_path)
    ]

    result = _run_ffmpeg(cmd, "concat")

    if result.returncode != 0:
        raise Exception(f"Concatenation failed: {result.stderr[-200:]}")

    if not _validate_mp4(output_path, "concat"):
        raise Exception("Concatenation produced invalid MP4")

    return output_path


# ============ BACKGROUND MUSIC ============

def add_background_music(
    video_path: Path,
    music_path: Path,
    output_path: Path,
    volume: float = MUSIC_VOLUME
) -> Path:
    """Add background music at specified volume with proper fade."""
    if not music_path.exists() or music_path.stat().st_size < 1000:
        logger.warning("Music file missing or too small, skipping music")
        shutil.copy(video_path, output_path)
        return output_path

    vid_duration = get_audio_duration(video_path)
    fade_out_start = max(0, vid_duration - 3)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-stream_loop", "-1",
        "-i", str(music_path),
        "-filter_complex",
        f"[1:a]volume={volume},afade=t=in:st=0:d=2,afade=t=out:st={fade_out_start}:d=3[music];"
        f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=3[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", AUDIO_CODEC,
        "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        "-shortest",
        str(output_path)
    ]

    result = _run_ffmpeg(cmd, "music")

    if result.returncode != 0 or not _validate_mp4(output_path, "music"):
        logger.warning("Music mixing failed, using video without music")
        shutil.copy(video_path, output_path)

    return output_path


# ============ INTRO ============

def add_intro_outro(video_path: Path, output_path: Path, title: str) -> Path:
    """Add title card intro using single-pass filter_complex concat."""
    safe_title = title[:45].replace("'", "").replace('"', '').replace(":", " -")

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c=black:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:r={VIDEO_FPS}:d=4",
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100:d=4",
        "-i", str(video_path),
        "-filter_complex",
        f"[0:v]drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        f"text='{safe_title}':"
        f"fontcolor=white:fontsize=52:"
        f"x=(w-text_w)/2:y=(h-text_h)/2:"
        f"alpha='if(lt(t\\,0.5)\\,t/0.5\\,if(lt(t\\,3.5)\\,1\\,(4-t)/0.5))',format=yuv420p[intro];"
        f"[1:a]atrim=0:4,asetpts=PTS-STARTPTS[asilence];"
        f"[intro][asilence][2:v][2:a]concat=n=2:v=1:a=1[vout][aout]",
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", VIDEO_CODEC,
        "-preset", VIDEO_PRESET,
        "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC,
        "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(output_path)
    ]

    result = _run_ffmpeg(cmd, "intro")

    if result.returncode != 0 or not _validate_mp4(output_path, "intro"):
        logger.warning("Intro generation failed, using video without intro")
        shutil.copy(video_path, output_path)

    return output_path
