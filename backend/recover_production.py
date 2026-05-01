"""Recovery script: continue video assembly from existing assets.
Runs in background, doesn't block the API.
"""
import sys
sys.path.insert(0, '/app/backend')

import time
import subprocess
import os
from pathlib import Path
from services.video_assembly import (
    create_scene_video, concatenate_videos,
    add_background_music, add_intro_outro,
    _validate_mp4, post_process_audio, get_audio_duration
)
from pymongo import MongoClient

EP_ID = "92f96956-8193-43b8-8206-d035cc11811a"
VIDEOS_DIR = Path("/app/backend/production_assets/videos")
AUDIO_DIR = Path("/app/backend/production_assets/audio")
IMAGES_DIR = Path("/app/backend/production_assets/images")
MUSIC_DIR = Path("/app/backend/production_assets/music")

NUM_SCENES = 8

def wait_for_ffmpeg():
    """Wait until no FFmpeg processes are running for this episode."""
    print("Waiting for current FFmpeg to finish...")
    while True:
        result = subprocess.run(["pgrep", "-f", f"ffmpeg.*{EP_ID}"], capture_output=True)
        if result.returncode != 0:
            print("FFmpeg finished!")
            return
        time.sleep(5)
        print("  ...still running")

def recover_production():
    print(f"=== Recovery for episode {EP_ID} ===")

    # Wait for any running FFmpeg to finish
    wait_for_ffmpeg()
    time.sleep(2)

    # Create scene videos for any missing scenes
    scene_videos = []
    for i in range(NUM_SCENES):
        scene_path = VIDEOS_DIR / f"{EP_ID}_scene_{i}.mp4"
        audio_path = AUDIO_DIR / f"{EP_ID}_scene_{i}.mp3"
        image_path = IMAGES_DIR / f"{EP_ID}_scene_{i}.png"

        if scene_path.exists() and _validate_mp4(scene_path, f"scene_{i}"):
            print(f"Scene {i}: already exists, skipping")
            scene_videos.append(scene_path)
            continue

        if not audio_path.exists() or not image_path.exists():
            print(f"Scene {i}: missing audio or image, skipping")
            continue

        print(f"Scene {i}: generating video...")
        # Read a dummy scene text for subtitles (we don't have the script here)
        # The audio will provide the timing
        try:
            create_scene_video(image_path, audio_path, scene_path, "", i)
            scene_videos.append(scene_path)
            print(f"Scene {i}: done!")
        except Exception as e:
            print(f"Scene {i}: FAILED - {e}")

    if not scene_videos:
        print("No scene videos available. Cannot continue.")
        return

    print(f"\n=== Concatenating {len(scene_videos)} scenes ===")
    concat_path = VIDEOS_DIR / f"{EP_ID}_concat.mp4"
    concatenate_videos(scene_videos, concat_path)

    print("\n=== Adding background music ===")
    music_path = MUSIC_DIR / "ambient_dark.mp3"
    music_out = VIDEOS_DIR / f"{EP_ID}_music.mp4"
    add_background_music(concat_path, music_path, music_out)

    print("\n=== Adding intro ===")
    final_path = VIDEOS_DIR / f"{EP_ID}_final.mp4"
    add_intro_outro(music_out, final_path, "USS Nimitz Encounter (Tic Tac UAP)")

    if _validate_mp4(final_path, "final"):
        print(f"\n=== SUCCESS! Final video: {final_path} ({os.path.getsize(final_path) / 1024 / 1024:.1f} MB) ===")
        # Update DB
        client = MongoClient("mongodb://localhost:27017")
        db = client["test_database"]
        from datetime import datetime, timezone
        db.episodes.update_one(
            {"id": EP_ID},
            {"$set": {
                "status": "completed",
                "video_path": str(final_path),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        print("Database updated to completed!")
    else:
        print("FAILED: final video is invalid")

if __name__ == "__main__":
    recover_production()
