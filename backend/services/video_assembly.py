"""
Video Assembly Service - FFmpeg-based video production
- Ken Burns effect (slow zoom)
- Fade in/out transitions
- TikTok-style subtitles (Montserrat Bold, white + black stroke)
- Auto-sync subtitles with voice
- Background music (15-20% volume)
- Output: 1920x1080 MP4 H264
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


def _ensure_ffmpeg():
    """Verify ffmpeg/ffprobe are available; install if missing."""
    if shutil.which("ffprobe") and shutil.which("ffmpeg"):
        return
    logger.warning("ffmpeg/ffprobe missing — installing now")
    subprocess.run(["apt-get", "update", "-qq"], capture_output=True)
    subprocess.run(["apt-get", "install", "-y", "ffmpeg", "-qq"], capture_output=True)
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg installation failed — ffprobe still not found")
    logger.info("ffmpeg installed successfully")


def _run_ffmpeg(cmd: List[str], label: str = "ffmpeg") -> subprocess.CompletedProcess:
    """Run an FFmpeg command with thread limits and lower CPU priority (nice)."""
    _ensure_ffmpeg()
    # Inject thread limit right after 'ffmpeg -y'
    if cmd[0] == "ffmpeg" and "-threads" not in cmd:
        idx = cmd.index("-y") + 1 if "-y" in cmd else 1
        cmd = cmd[:idx] + ["-threads", str(FFMPEG_THREADS)] + cmd[idx:]
    # Prefix with nice for lower scheduling priority
    cmd = ["nice", "-n", "15"] + cmd
    logger.info(f"[{label}] Running: {' '.join(cmd[:8])}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"[{label}] Error: {result.stderr[:300]}")
    return result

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

# Background music volume (17% = middle of 15-20%)
MUSIC_VOLUME = 0.17

# Subtitle styling (TikTok style)
SUBTITLE_FONT = "Montserrat-Bold"
SUBTITLE_FONTSIZE = 56
SUBTITLE_COLOR = "white"
SUBTITLE_OUTLINE_COLOR = "black"
SUBTITLE_OUTLINE_WIDTH = 4
SUBTITLE_MARGIN_BOTTOM = 80


@dataclass
class SubtitleSegment:
    """Subtitle segment with timing"""
    start: float
    end: float
    text: str


def get_audio_duration(audio_path: Path) -> float:
    """Get audio duration using ffprobe"""
    _ensure_ffmpeg()
    cmd = [
        "ffprobe", "-v", "quiet",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 30.0  # Default fallback


def generate_ken_burns_filter(duration: float, direction: str = "zoom_in") -> str:
    """Generate FFmpeg filter for Ken Burns slow zoom effect
    
    Effects cycle through: zoom_in, zoom_out, pan_left, pan_right
    """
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
    else:  # pan_right
        return (
            f"scale=4000:-1,"
            f"zoompan=z='1.08':"
            f"x='iw/2-(iw/zoom/2)-((iw/zoom)*0.08*(on/{total_frames}))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )


def generate_subtitles_from_text(text: str, audio_duration: float) -> List[SubtitleSegment]:
    """Generate auto-synced subtitle segments from text
    
    Timing is calculated based on word count to match voice duration exactly.
    """
    segments = []
    
    # Clean text
    clean_text = text.replace('[PAUSE]', '.')
    clean_text = clean_text.replace('[SCENE', '').replace(']', '')
    
    # Split into sentences
    sentences = [s.strip() for s in clean_text.replace('!', '.').replace('?', '.').split('.') if s.strip()]
    
    if not sentences:
        return segments
    
    # Calculate time per word for exact sync
    total_words = sum(len(s.split()) for s in sentences)
    time_per_word = audio_duration / max(total_words, 1)
    
    current_time = 0.0
    
    for sentence in sentences:
        words = sentence.split()
        if not words:
            continue
        
        # Split long sentences into chunks (max 6 words for readability)
        for i in range(0, len(words), 6):
            chunk_words = words[i:i+6]
            chunk = ' '.join(chunk_words)
            
            chunk_duration = len(chunk_words) * time_per_word
            chunk_duration = max(chunk_duration, 1.2)  # Min 1.2 seconds per subtitle
            
            segments.append(SubtitleSegment(
                start=current_time,
                end=min(current_time + chunk_duration, audio_duration),
                text=chunk.upper()  # TikTok style: uppercase
            ))
            
            current_time += chunk_duration
    
    return segments


def generate_subtitles_ass(segments: List[SubtitleSegment], output_path: Path) -> Path:
    """Generate ASS subtitle file with TikTok-style animation"""
    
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
        # Format time as H:MM:SS.cc
        start_h = int(seg.start // 3600)
        start_m = int((seg.start % 3600) // 60)
        start_s = seg.start % 60
        
        end_h = int(seg.end // 3600)
        end_m = int((seg.end % 3600) // 60)
        end_s = seg.end % 60
        
        start_time = f"{start_h}:{start_m:02d}:{start_s:05.2f}"
        end_time = f"{end_h}:{end_m:02d}:{end_s:05.2f}"
        
        # Clean text
        text = seg.text.replace('\n', '\\N')
        
        # TikTok-style pop animation
        animated_text = f"{{\\fad(100,80)\\t(0,80,\\fscx105\\fscy105)\\t(80,160,\\fscx100\\fscy100)}}{text}"
        
        events.append(f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{animated_text}")
    
    ass_content = ass_header + "\n".join(events)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ass_content)
    
    logger.info(f"Generated subtitles: {output_path}")
    return output_path


def create_scene_video(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    scene_text: str,
    scene_index: int
) -> Path:
    """Create video segment for a single scene
    
    - Ken Burns slow zoom effect
    - Fade in/out transitions
    - Auto-synced TikTok-style subtitles
    - Duration matches voice exactly
    """
    
    # Get exact audio duration
    duration = get_audio_duration(audio_path)
    
    # Alternate Ken Burns effect
    directions = ["zoom_in", "zoom_out", "pan_left", "pan_right"]
    direction = directions[scene_index % len(directions)]
    
    # Generate Ken Burns filter
    ken_burns = generate_ken_burns_filter(duration, direction)
    
    # Generate subtitles
    subtitles_path = output_path.with_suffix('.ass')
    segments = generate_subtitles_from_text(scene_text, duration)
    generate_subtitles_ass(segments, subtitles_path)
    
    # Build FFmpeg command with fade transitions
    filter_complex = (
        f"[0:v]{ken_burns},"
        f"fade=t=in:st=0:d={FADE_DURATION},"
        f"fade=t=out:st={max(0, duration - FADE_DURATION)}:d={FADE_DURATION},"
        f"format=yuv420p[v];"
        f"[v]ass={subtitles_path}[vout]"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "1:a",
        "-c:v", VIDEO_CODEC,
        "-preset", VIDEO_PRESET,
        "-crf", str(VIDEO_CRF),
        "-c:a", AUDIO_CODEC,
        "-b:a", AUDIO_BITRATE,
        "-shortest",
        str(output_path)
    ]
    
    logger.info(f"Creating scene video: {output_path}")
    result = _run_ffmpeg(cmd, f"scene_{scene_index}")
    
    if result.returncode != 0:
        raise Exception(f"Failed to create scene video: {result.stderr[:200]}")
    
    # Cleanup subtitle file
    if subtitles_path.exists():
        subtitles_path.unlink()
    
    return output_path


def concatenate_videos(video_paths: List[Path], output_path: Path) -> Path:
    """Concatenate multiple video segments with crossfade transitions"""
    
    if len(video_paths) == 1:
        import shutil
        shutil.copy(video_paths[0], output_path)
        return output_path
    
    # Create concat file
    concat_file = output_path.with_suffix('.txt')
    with open(concat_file, 'w') as f:
        for vp in video_paths:
            f.write(f"file '{vp}'\n")
    
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c:v", VIDEO_CODEC,
        "-c:a", AUDIO_CODEC,
        str(output_path)
    ]
    
    result = _run_ffmpeg(cmd, "concat")
    
    # Cleanup
    if concat_file.exists():
        concat_file.unlink()
    
    if result.returncode != 0:
        raise Exception(f"Failed to concatenate: {result.stderr[:200]}")
    
    return output_path


def add_background_music(
    video_path: Path,
    music_path: Path,
    output_path: Path,
    volume: float = MUSIC_VOLUME
) -> Path:
    """Add background music at 15-20% volume"""
    
    if not music_path.exists():
        import shutil
        shutil.copy(video_path, output_path)
        return output_path
    
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-stream_loop", "-1",
        "-i", str(music_path),
        "-filter_complex",
        f"[1:a]volume={volume},afade=t=in:st=0:d=2,afade=t=out:st=999999:d=3[music];"
        f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=3[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", AUDIO_CODEC,
        "-b:a", AUDIO_BITRATE,
        "-shortest",
        str(output_path)
    ]
    
    result = _run_ffmpeg(cmd, "music")
    
    if result.returncode != 0:
        logger.warning(f"Music mixing failed, copying original: {result.stderr[:100]}")
        import shutil as sh
        sh.copy(video_path, output_path)
    
    return output_path


def add_intro_outro(video_path: Path, output_path: Path, title: str) -> Path:
    """Add title card intro with fade"""
    
    intro_path = video_path.with_name("intro_temp.mp4")
    safe_title = title[:45].replace("'", "").replace('"', '')
    
    # Create 4-second intro with title
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c=black:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:d=4",
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-vf",
        f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        f"text='{safe_title}':"
        f"fontcolor=white:fontsize=52:"
        f"x=(w-text_w)/2:y=(h-text_h)/2:"
        f"alpha='if(lt(t,0.5),t/0.5,if(lt(t,3.5),1,(4-t)/0.5))'",
        "-c:v", VIDEO_CODEC,
        "-c:a", AUDIO_CODEC,
        "-t", "4",
        str(intro_path)
    ]
    
    result = _run_ffmpeg(cmd, "intro")
    
    if result.returncode == 0 and intro_path.exists():
        concatenate_videos([intro_path, video_path], output_path)
        intro_path.unlink()
    else:
        import shutil
        shutil.copy(video_path, output_path)
    
    return output_path
