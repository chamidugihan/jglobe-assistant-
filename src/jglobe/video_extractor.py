import os
import cv2
import base64
import shutil
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Tuple
import yt_dlp
from PIL import Image

# Temporary frame cache directory
CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "temp_video_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

class VideoExtractor:
    """
    Downloads videos from YouTube, TikTok, Instagram, Facebook, or local files,
    and extracts high-resolution UI keyframes for Multi-Modal Vision AI analysis.
    """
    def __init__(self):
        pass

    def download_video(self, url: str) -> Tuple[Path, str]:
        """
        Downloads video from social media (YouTube, TikTok, Instagram, Facebook) or direct URL.
        Returns: (video_file_path, video_title)
        """
        url = url.strip()
        # Clean existing cache if older files exist
        out_template = str(CACHE_DIR / "%(id)s.%(ext)s")

        ydl_opts = {
            "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]/best",
            "outtmpl": out_template,
            "quiet": True,
            "no_warnings": True,
            "max_filesize": 100 * 1024 * 1024, # 100MB max
            "overwrites": True
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video_title = info.get("title", "Social Media Video")
            filename = ydl.prepare_filename(info)
            # If extension changed after merge, locate downloaded file
            actual_path = Path(filename)
            if not actual_path.exists():
                # Search for file matching id in CACHE_DIR
                matched = list(CACHE_DIR.glob(f"{info.get('id', '')}.*"))
                if matched:
                    actual_path = matched[0]
                else:
                    raise FileNotFoundError(f"Downloaded video file not found for URL: {url}")
            return actual_path, video_title

    def extract_keyframes(self, video_path: Path, max_frames: int = 6) -> List[Dict[str, Any]]:
        """
        Extracts evenly spaced UI keyframes across the video.
        Returns list of dicts: {"frame_idx", "timestamp_sec", "file_path", "base64", "mime_type"}
        """
        if not video_path.exists():
            raise FileNotFoundError(f"Video file does not exist: {video_path}")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
        duration_sec = total_frames / fps if fps > 0 else 0

        # Sample positions across video timeline (e.g. 10%, 25%, 45%, 65%, 85%, 95%)
        sample_percentages = [0.08, 0.25, 0.45, 0.65, 0.85, 0.95][:max_frames]
        frame_indices = [int(p * total_frames) for p in sample_percentages]

        frames_dir = CACHE_DIR / "extracted_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        # Clear older frames
        for old_f in frames_dir.glob("*.jpg"):
            try:
                old_f.unlink()
            except Exception:
                pass

        extracted = []
        for rank, f_idx in enumerate(frame_indices, 1):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            # Resize if resolution is excessively large (keep width <= 1280px)
            h, w = frame.shape[:2]
            if w > 1280:
                scale = 1280 / w
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

            timestamp_sec = round(f_idx / fps, 1)
            frame_filename = f"frame_{rank}_{timestamp_sec}s.jpg"
            out_file = frames_dir / frame_filename

            # Save JPEG with high quality
            cv2.imwrite(str(out_file), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])

            # Convert to base64
            with open(out_file, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")

            extracted.append({
                "rank": rank,
                "timestamp_sec": timestamp_sec,
                "file_path": str(out_file),
                "base64": b64_data,
                "mime_type": "image/jpeg"
            })

        cap.release()
        return extracted

    def process_video_source(self, source_url_or_path: str, max_frames: int = 6) -> Tuple[List[Dict[str, Any]], str]:
        """
        Processes local file or web link (YouTube, TikTok, Instagram, FB) and extracts frames.
        Returns: (extracted_frames_list, source_title)
        """
        source = source_url_or_path.strip().strip('"').strip("'")
        local_path = Path(source)

        if local_path.is_file() and local_path.exists():
            # Local video file
            title = local_path.stem
            frames = self.extract_keyframes(local_path, max_frames=max_frames)
            return frames, title
        else:
            # Remote URL (YouTube, TikTok, Instagram, Facebook)
            video_file, title = self.download_video(source)
            frames = self.extract_keyframes(video_file, max_frames=max_frames)
            return frames, title

# Global video extractor instance
video_extractor = VideoExtractor()
