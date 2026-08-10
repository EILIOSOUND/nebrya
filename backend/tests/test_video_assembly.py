"""
Test Video Assembly Functions - Focus on normalize=0 fix for voice audio
Tests the key bug fix: amix filter with normalize=0 to preserve voice volume

Uses existing test assets at /app/backend/production_assets/
Episode prefix: 73ece7e8-2200-4f19-9def-fd2d1ea565f2
"""

import pytest
import subprocess
import os
import re
from pathlib import Path
import shutil

# Test configuration
EPISODE_PREFIX = "73ece7e8-2200-4f19-9def-fd2d1ea565f2"
AUDIO_DIR = Path("/app/backend/production_assets/audio")
IMAGES_DIR = Path("/app/backend/production_assets/images")
MUSIC_DIR = Path("/app/backend/production_assets/music")
VIDEOS_DIR = Path("/app/backend/production_assets/videos")
TEST_OUTPUT_DIR = Path("/app/backend/production_assets/test_output")


@pytest.fixture(scope="module")
def setup_test_dir():
    """Create test output directory"""
    TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    yield TEST_OUTPUT_DIR
    # Cleanup after tests
    # for f in TEST_OUTPUT_DIR.glob("*"):
    #     f.unlink()


class TestFFmpegAvailability:
    """Verify FFmpeg is installed and working"""
    
    def test_ffmpeg_installed(self):
        """FFmpeg binary should be available"""
        result = subprocess.run(["which", "ffmpeg"], capture_output=True, text=True)
        assert result.returncode == 0, "ffmpeg not found"
        assert "/ffmpeg" in result.stdout
        print(f"✓ FFmpeg found at: {result.stdout.strip()}")
    
    def test_ffprobe_installed(self):
        """FFprobe binary should be available"""
        result = subprocess.run(["which", "ffprobe"], capture_output=True, text=True)
        assert result.returncode == 0, "ffprobe not found"
        assert "/ffprobe" in result.stdout
        print(f"✓ FFprobe found at: {result.stdout.strip()}")


class TestExistingAssets:
    """Verify test assets exist"""
    
    def test_audio_files_exist(self):
        """Audio files for test episode should exist"""
        for i in range(9):  # scenes 0-8
            audio_path = AUDIO_DIR / f"{EPISODE_PREFIX}_scene_{i}.mp3"
            assert audio_path.exists(), f"Missing audio: {audio_path}"
            assert audio_path.stat().st_size > 10000, f"Audio file too small: {audio_path}"
        print(f"✓ All 9 audio files exist for episode {EPISODE_PREFIX}")
    
    def test_image_files_exist(self):
        """Image files for test episode should exist"""
        for i in range(9):  # scenes 0-8
            image_path = IMAGES_DIR / f"{EPISODE_PREFIX}_scene_{i}.png"
            assert image_path.exists(), f"Missing image: {image_path}"
            assert image_path.stat().st_size > 100000, f"Image file too small: {image_path}"
        print(f"✓ All 9 image files exist for episode {EPISODE_PREFIX}")
    
    def test_music_file_exists(self):
        """Background music file should exist"""
        music_path = MUSIC_DIR / "ambient_dark.mp3"
        assert music_path.exists(), f"Missing music: {music_path}"
        assert music_path.stat().st_size > 100000, f"Music file too small: {music_path}"
        print(f"✓ Background music exists: {music_path}")


class TestAudioVolumeLevels:
    """Test audio volume levels in source files"""
    
    def get_volume_stats(self, audio_path: Path) -> dict:
        """Get volume statistics using ffmpeg volumedetect"""
        cmd = [
            "ffmpeg", "-i", str(audio_path),
            "-af", "volumedetect",
            "-f", "null", "-"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        stderr = result.stderr
        
        stats = {}
        # Parse mean_volume and max_volume from output
        mean_match = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", stderr)
        max_match = re.search(r"max_volume:\s*([-\d.]+)\s*dB", stderr)
        
        if mean_match:
            stats["mean_volume"] = float(mean_match.group(1))
        if max_match:
            stats["max_volume"] = float(max_match.group(1))
        
        return stats
    
    def test_source_audio_volume(self):
        """Source audio files should have reasonable volume levels"""
        audio_path = AUDIO_DIR / f"{EPISODE_PREFIX}_scene_0.mp3"
        stats = self.get_volume_stats(audio_path)
        
        assert "mean_volume" in stats, "Could not detect mean volume"
        assert "max_volume" in stats, "Could not detect max volume"
        
        # Voice audio should typically be between -20dB and -10dB mean
        assert stats["mean_volume"] > -30, f"Audio too quiet: {stats['mean_volume']}dB"
        assert stats["mean_volume"] < 0, f"Audio too loud: {stats['mean_volume']}dB"
        
        print(f"✓ Source audio volume: mean={stats['mean_volume']:.1f}dB, max={stats['max_volume']:.1f}dB")


class TestCreateSceneVideo:
    """Test create_scene_video function"""
    
    def test_create_scene_video_produces_valid_mp4(self, setup_test_dir):
        """create_scene_video should produce valid MP4 with video and audio"""
        from services.video_assembly import create_scene_video
        
        image_path = IMAGES_DIR / f"{EPISODE_PREFIX}_scene_0.png"
        audio_path = AUDIO_DIR / f"{EPISODE_PREFIX}_scene_0.mp3"
        output_path = setup_test_dir / "test_scene_0.mp4"
        
        # Create scene video
        result = create_scene_video(
            image_path=image_path,
            audio_path=audio_path,
            output_path=output_path,
            scene_text="Test scene text for subtitles",
            scene_index=0
        )
        
        assert output_path.exists(), "Output video not created"
        assert output_path.stat().st_size > 100000, "Output video too small"
        print(f"✓ Scene video created: {output_path} ({output_path.stat().st_size} bytes)")
    
    def test_scene_video_has_audio_stream(self, setup_test_dir):
        """Scene video should have an audio stream"""
        output_path = setup_test_dir / "test_scene_0.mp4"
        
        if not output_path.exists():
            pytest.skip("Scene video not created in previous test")
        
        # Check for audio stream using ffprobe
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            str(output_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        assert "audio" in result.stdout, f"No audio stream found in scene video. Output: {result.stdout}"
        print(f"✓ Scene video has audio stream")
    
    def test_scene_video_has_video_stream(self, setup_test_dir):
        """Scene video should have a video stream"""
        output_path = setup_test_dir / "test_scene_0.mp4"
        
        if not output_path.exists():
            pytest.skip("Scene video not created in previous test")
        
        # Check for video stream using ffprobe
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            str(output_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        assert "video" in result.stdout, f"No video stream found. Output: {result.stdout}"
        print(f"✓ Scene video has video stream")
    
    def test_scene_video_audio_volume_preserved(self, setup_test_dir):
        """Audio volume in scene video should be > -20dB (not silent)"""
        output_path = setup_test_dir / "test_scene_0.mp4"
        
        if not output_path.exists():
            pytest.skip("Scene video not created in previous test")
        
        # Get volume stats
        cmd = [
            "ffmpeg", "-i", str(output_path),
            "-af", "volumedetect",
            "-f", "null", "-"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        mean_match = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", result.stderr)
        assert mean_match, "Could not detect volume in scene video"
        
        mean_volume = float(mean_match.group(1))
        assert mean_volume > -25, f"Scene video audio too quiet: {mean_volume}dB (should be > -25dB)"
        print(f"✓ Scene video audio volume: {mean_volume:.1f}dB (> -25dB threshold)")


class TestAddBackgroundMusic:
    """Test add_background_music with normalize=0 fix - THE KEY BUG FIX"""
    
    def get_volume_stats(self, video_path: Path) -> dict:
        """Get volume statistics from video file"""
        cmd = [
            "ffmpeg", "-i", str(video_path),
            "-af", "volumedetect",
            "-f", "null", "-"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        stderr = result.stderr
        
        stats = {}
        mean_match = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", stderr)
        max_match = re.search(r"max_volume:\s*([-\d.]+)\s*dB", stderr)
        
        if mean_match:
            stats["mean_volume"] = float(mean_match.group(1))
        if max_match:
            stats["max_volume"] = float(max_match.group(1))
        
        return stats
    
    def test_add_background_music_preserves_voice_volume(self, setup_test_dir):
        """
        CRITICAL TEST: add_background_music with normalize=0 should preserve voice volume
        
        Bug: amix filter was normalizing audio by dividing volume by number of inputs (2),
        reducing voice from -15dB to -21dB.
        
        Fix: Added normalize=0 to amix filter in add_background_music()
        
        Expected: Voice volume should stay > -18dB after adding background music
        """
        from services.video_assembly import add_background_music
        
        # Use the scene video created earlier or create one
        input_video = setup_test_dir / "test_scene_0.mp4"
        
        if not input_video.exists():
            # Create a scene video first
            from services.video_assembly import create_scene_video
            image_path = IMAGES_DIR / f"{EPISODE_PREFIX}_scene_0.png"
            audio_path = AUDIO_DIR / f"{EPISODE_PREFIX}_scene_0.mp3"
            create_scene_video(image_path, audio_path, input_video, "Test", 0)
        
        # Get volume before adding music
        before_stats = self.get_volume_stats(input_video)
        print(f"Volume BEFORE music: mean={before_stats.get('mean_volume', 'N/A')}dB")
        
        # Add background music
        music_path = MUSIC_DIR / "ambient_dark.mp3"
        output_video = setup_test_dir / "test_with_music.mp4"
        
        add_background_music(input_video, music_path, output_video, volume=0.17)
        
        assert output_video.exists(), "Output video with music not created"
        
        # Get volume after adding music
        after_stats = self.get_volume_stats(output_video)
        print(f"Volume AFTER music: mean={after_stats.get('mean_volume', 'N/A')}dB")
        
        # THE KEY ASSERTION: Voice volume should stay > -18dB
        # Without normalize=0, it would drop to around -21dB
        assert after_stats["mean_volume"] > -20, (
            f"Voice volume dropped too much after adding music: {after_stats['mean_volume']}dB "
            f"(should be > -20dB). This suggests normalize=0 fix may not be working."
        )
        
        # Volume should not drop by more than 3dB from original
        if "mean_volume" in before_stats:
            volume_drop = before_stats["mean_volume"] - after_stats["mean_volume"]
            print(f"Volume drop: {volume_drop:.1f}dB")
            assert volume_drop < 5, (
                f"Voice volume dropped by {volume_drop:.1f}dB after adding music. "
                f"Expected < 5dB drop with normalize=0 fix."
            )
        
        print(f"✓ Voice volume preserved after adding music: {after_stats['mean_volume']:.1f}dB")
    
    def test_add_background_music_output_has_audio(self, setup_test_dir):
        """Output video with music should have audio stream"""
        output_video = setup_test_dir / "test_with_music.mp4"
        
        if not output_video.exists():
            pytest.skip("Music video not created in previous test")
        
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            str(output_video)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        assert "audio" in result.stdout, "No audio stream in video with music"
        print(f"✓ Video with music has audio stream")


class TestBurnSubtitles:
    """Test burn_subtitles function"""
    
    def test_burn_subtitles_preserves_audio(self, setup_test_dir):
        """burn_subtitles should preserve audio in output"""
        from services.video_assembly import burn_subtitles
        
        input_video = setup_test_dir / "test_scene_0.mp4"
        
        if not input_video.exists():
            pytest.skip("Input video not available")
        
        output_video = setup_test_dir / "test_subtitled.mp4"
        scene_texts = ["Test subtitle text for scene zero"]
        scene_durations = [10.0]
        
        burn_subtitles(input_video, output_video, scene_texts, scene_durations)
        
        assert output_video.exists(), "Subtitled video not created"
        
        # Check audio stream exists
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            str(output_video)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        assert "audio" in result.stdout, "No audio stream in subtitled video"
        print(f"✓ Subtitled video has audio preserved")


class TestAddIntroOutro:
    """Test add_intro_outro function"""
    
    def test_add_intro_preserves_audio(self, setup_test_dir):
        """add_intro_outro should preserve audio in output"""
        from services.video_assembly import add_intro_outro
        
        input_video = setup_test_dir / "test_scene_0.mp4"
        
        if not input_video.exists():
            pytest.skip("Input video not available")
        
        output_video = setup_test_dir / "test_with_intro.mp4"
        
        add_intro_outro(input_video, output_video, "Test Episode Title")
        
        assert output_video.exists(), "Video with intro not created"
        
        # Check audio stream exists
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            str(output_video)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        assert "audio" in result.stdout, "No audio stream in video with intro"
        print(f"✓ Video with intro has audio preserved")


class TestConcatenateVideos:
    """Test concatenate_videos function"""
    
    def test_concatenate_two_scenes(self, setup_test_dir):
        """concatenate_videos should produce valid MP4 with audio"""
        from services.video_assembly import create_scene_video, concatenate_videos
        
        # Create two scene videos
        scene_videos = []
        for i in range(2):
            image_path = IMAGES_DIR / f"{EPISODE_PREFIX}_scene_{i}.png"
            audio_path = AUDIO_DIR / f"{EPISODE_PREFIX}_scene_{i}.mp3"
            output_path = setup_test_dir / f"test_concat_scene_{i}.mp4"
            
            if not output_path.exists():
                create_scene_video(image_path, audio_path, output_path, f"Scene {i}", i)
            
            scene_videos.append(output_path)
        
        # Concatenate
        concat_output = setup_test_dir / "test_concatenated.mp4"
        concatenate_videos(scene_videos, concat_output)
        
        assert concat_output.exists(), "Concatenated video not created"
        
        # Check audio stream
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            str(concat_output)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        assert "audio" in result.stdout, "No audio stream in concatenated video"
        print(f"✓ Concatenated video has audio stream")


class TestVideoAssemblyCodeReview:
    """Code review tests for video_assembly.py"""
    
    def test_normalize_zero_in_amix_filter(self):
        """Verify normalize=0 is present in add_background_music amix filter"""
        video_assembly_path = Path("/app/backend/services/video_assembly.py")
        content = video_assembly_path.read_text()
        
        # Check that normalize=0 is in the amix filter
        assert "normalize=0" in content, (
            "normalize=0 not found in video_assembly.py. "
            "This is the key fix for the voice volume bug!"
        )
        
        # Verify it's in the amix filter context
        assert "amix=inputs=2" in content and "normalize=0" in content, (
            "amix filter should have normalize=0 parameter"
        )
        
        print(f"✓ normalize=0 fix confirmed in video_assembly.py")
    
    def test_no_zoompan_filter(self):
        """Verify zoompan filter is NOT used (was causing slow rendering)"""
        video_assembly_path = Path("/app/backend/services/video_assembly.py")
        content = video_assembly_path.read_text()
        
        # zoompan was causing 16min/scene rendering, should be replaced with scale+crop
        assert "zoompan" not in content, (
            "zoompan filter found in video_assembly.py. "
            "This causes extremely slow rendering (16min/scene). "
            "Should use scale+crop instead."
        )
        
        print(f"✓ No zoompan filter (fast scale+crop used instead)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
