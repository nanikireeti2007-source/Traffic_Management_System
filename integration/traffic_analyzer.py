from pathlib import Path
from vehicle_detection.detection import process_video


def get_traffic_updates(video_path):
    video_path = Path(video_path)

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    yield from process_video(video_path)