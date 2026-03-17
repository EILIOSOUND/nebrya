"""
Video Assembly Service - FFmpeg-based video production
Ken Burns effect, dynamic subtitles, background music
"""

import os
import subprocess
import json
import logging
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Video dimensions (vertical format)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30

# Subtitle styling (TikTok style)
SUBTITLE_FONT = "Montserrat-Bold"
SUBTITLE_FONTSIZE = 64
SUBTITLE_COLOR = "white"
SUBTITLE_OUTLINE_COLOR = "black"
SUBTITLE_OUTLINE_WIDTH = 4

# Ken Burns effect settings
ZOOM_START = 1.0
ZOOM_END = 1.15
PAN_RANGE = 0.05  # 5% pan


@dataclass
class SubtitleSegment:
    """Represents a subtitle segment with timing"""
    start: float
    end: float
    text: str


def get_audio_duration(audio_path: Path) -> float:
    """Get duration of audio file using ffprobe"""
    cmd = [
        "ffprobe", "-v", "quiet",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def generate_ken_burns_filter(duration: float, direction: str = "zoom_in") -> str:
    """Generate FFmpeg filter for Ken Burns effect
    
    Args:
        duration: Scene duration in seconds
        direction: zoom_in, zoom_out, pan_left, pan_right
    """
    total_frames = int(duration * VIDEO_FPS)
    
    if direction == "zoom_in":
        # Zoom in effect
        return (
            f"scale=8000:-1,"
            f"zoompan=z='min(zoom+0.0005,1.15)':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )
    elif direction == "zoom_out":
        # Zoom out effect
        return (
            f"scale=8000:-1,"
            f"zoompan=z='if(lte(zoom,1.0),1.15,max(1.0,zoom-0.0005))':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )
    elif direction == "pan_left":
        # Pan left with slight zoom
        return (
            f"scale=8000:-1,"
            f"zoompan=z='1.1':"
            f"x='iw/2-(iw/zoom/2)+((iw/zoom)*0.1*(on/{total_frames}))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )
    else:  # pan_right
        # Pan right with slight zoom
        return (
            f"scale=8000:-1,"
            f"zoompan=z='1.1':"
            f"x='iw/2-(iw/zoom/2)-((iw/zoom)*0.1*(on/{total_frames}))':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )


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
Style: Default,{SUBTITLE_FONT},{SUBTITLE_FONTSIZE},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{SUBTITLE_OUTLINE_WIDTH},2,2,50,50,120,1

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
        
        # Clean text and add animation
        text = seg.text.replace('\n', '\\N')
        
        # TikTok-style pop-in effect
        animated_text = f"{{\\fad(150,100)\\t(0,100,\\fscx110\\fscy110)\\t(100,200,\\fscx100\\fscy100)}}{text}"
        
        events.append(f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{animated_text}")
    
    ass_content = ass_header + "\n".join(events)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ass_content)
    
    logger.info(f"Generated subtitles: {output_path}")
    return output_path


def generate_subtitles_from_text(text: str, audio_duration: float) -> List[SubtitleSegment]:
    """Generate subtitle segments from text with estimated timing
    
    Uses word count to estimate timing, splitting into readable chunks.
    """
    segments = []
    
    # Clean text
    clean_text = text.replace('[PAUSE]', '.')
    
    # Split into sentences
    sentences = [s.strip() for s in clean_text.replace('!', '.').replace('?', '.').split('.') if s.strip()]
    
    if not sentences:
        return segments
    
    # Calculate time per word
    total_words = sum(len(s.split()) for s in sentences)
    time_per_word = audio_duration / total_words if total_words > 0 else 0.5
    
    current_time = 0.0
    
    for sentence in sentences:
        words = sentence.split()
        if not words:
            continue
            
        # Split long sentences into chunks of max 8 words
        chunks = []
        for i in range(0, len(words), 8):
            chunk = ' '.join(words[i:i+8])
            chunks.append(chunk)
        
        for chunk in chunks:
            chunk_words = len(chunk.split())
            duration = chunk_words * time_per_word
            duration = max(duration, 1.5)  # Minimum 1.5 seconds per subtitle
            
            segments.append(SubtitleSegment(
                start=current_time,
                end=current_time + duration,
                text=chunk.upper()  # TikTok style: uppercase
            ))
            
            current_time += duration
    
    return segments


def create_scene_video(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    scene_text: str,
    scene_index: int
) -> Path:
    """Create a video segment for a single scene with Ken Burns effect"""
    
    # Get audio duration
    duration = get_audio_duration(audio_path)
    
    # Alternate Ken Burns effect direction
    directions = ["zoom_in", "zoom_out", "pan_left", "pan_right"]
    direction = directions[scene_index % len(directions)]
    
    # Generate Ken Burns filter
    ken_burns = generate_ken_burns_filter(duration, direction)
    
    # Create temporary subtitle file
    subtitles_path = output_path.with_suffix('.ass')
    segments = generate_subtitles_from_text(scene_text, duration)
    generate_subtitles_ass(segments, subtitles_path)
    
    # FFmpeg command for scene video
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-filter_complex", 
        f"[0:v]{ken_burns},format=yuv420p[v];"
        f"[v]ass={subtitles_path}[vout]",
        "-map", "[vout]",
        "-map", "1:a",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(output_path)
    ]
    
    logger.info(f"Creating scene video: {output_path}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        logger.error(f"FFmpeg error: {result.stderr}")
        raise Exception(f"Failed to create scene video: {result.stderr}")
    
    # Clean up subtitle file
    if subtitles_path.exists():
        subtitles_path.unlink()
    
    return output_path


def concatenate_videos(video_paths: List[Path], output_path: Path) -> Path:
    """Concatenate multiple video segments into one"""
    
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
        "-c", "copy",
        str(output_path)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    # Clean up
    if concat_file.exists():
        concat_file.unlink()
    
    if result.returncode != 0:
        logger.error(f"Concat error: {result.stderr}")
        raise Exception(f"Failed to concatenate videos: {result.stderr}")
    
    return output_path


def add_background_music(video_path: Path, music_path: Path, output_path: Path, music_volume: float = 0.15) -> Path:
    """Add background music to video with low volume"""
    
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-stream_loop", "-1",  # Loop music
        "-i", str(music_path),
        "-filter_complex",
        f"[1:a]volume={music_volume}[music];"
        f"[0:a][music]amix=inputs=2:duration=shortest[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(output_path)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        logger.error(f"Music error: {result.stderr}")
        # If music fails, just copy the original
        import shutil
        shutil.copy(video_path, output_path)
    
    return output_path


def add_intro_outro(video_path: Path, output_path: Path, title: str) -> Path:
    """Add title card intro and outro to video"""
    
    # Create title card using FFmpeg
    intro_path = video_path.with_name("intro_temp.mp4")
    
    # Title card: 3 seconds black background with text (escaped for safety)
    safe_title = title[:40].replace("'", "\\'")
    
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c=black:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:d=3",
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-filter_complex",
        f"[0:v]drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        f"text='{title[:40]}':"
        f"fontcolor=white:fontsize=48:"
        f"x=(w-text_w)/2:y=(h-text_h)/2[v]",
        "-map", "[v]",
        "-map", "1:a",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-t", "3",
        str(intro_path)
    ]
    
    subprocess.run(cmd, capture_output=True, text=True)
    
    # Concatenate intro + main video
    if intro_path.exists():
        concatenate_videos([intro_path, video_path], output_path)
        intro_path.unlink()
    else:
        import shutil
        shutil.copy(video_path, output_path)
    
    return output_path
