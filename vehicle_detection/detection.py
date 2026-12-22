
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


# ==========================================
# 1. LOAD YOLO MODEL
# ==========================================

model = YOLO("yolov8s.pt")


# ==========================================
# 2. VEHICLE CLASS DEFINITIONS
# ==========================================

VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}


# ==========================================
# 3. ROAD REGION DEFINITIONS
# ==========================================

REFERENCE_WIDTH = 1478
REFERENCE_HEIGHT = 822

ROAD_ROIS = {

    "Road A": [
        (280, 0),
        (470, 0),
        (650, 290),
        (550, 350)
    ],

    "Road B": [
        (900, 170),
        (1478, 0),
        (1478, 270),
        (880, 420)
    ],

    "Road C": [
        (650, 470),
        (820, 420),
        (1040, 822),
        (760, 822)
    ],

    "Road D": [
        (0, 360),
        (520, 310),
        (610, 390),
        (0, 570)
    ]
}


# ==========================================
# 4. PROCESS VIDEO
# ==========================================

def process_video(video_path):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(
            f"Cannot open video: {video_path}"
        )

    vehicle_ids = set()

    print("JARVIS AI Vehicle Detection Started...")

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                break

            height, width = frame.shape[:2]

            scale_x = width / REFERENCE_WIDTH
            scale_y = height / REFERENCE_HEIGHT

            # Initialize road counts for every frame
            road_counts = {
                road: 0 for road in ROAD_ROIS
            }

            total_count = 0
            unassigned_count = 0

            scaled_rois = {}

            # ==================================
            # 5. DRAW ROAD REGIONS
            # ==================================

            for road, points in ROAD_ROIS.items():

                polygon = np.array(
                    [
                        (
                            int(x * scale_x),
                            int(y * scale_y)
                        )
                        for x, y in points
                    ],
                    dtype=np.int32
                )

                scaled_rois[road] = polygon

                cv2.polylines(
                    frame,
                    [polygon],
                    True,
                    (255, 255, 0),
                    2
                )

                label_x, label_y = polygon[0]

                cv2.putText(
                    frame,
                    road,
                    (label_x, max(label_y + 25, 30)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (255, 255, 0),
                    2
                )

            # ==================================
            # 6. YOLO DETECTION AND TRACKING
            # ==================================

            results = model.track(
                frame,
                persist=True,
                tracker="bytetrack.yaml",
                conf=0.20,
                iou=0.5,
                imgsz=1280,
                classes=list(VEHICLE_CLASSES.keys()),
                verbose=False
            )

            for result in results:

                if result.boxes is None:
                    continue

                for box in result.boxes:

                    class_id = int(box.cls[0])

                    if class_id not in VEHICLE_CLASSES:
                        continue

                    total_count += 1

                    # Bounding box coordinates
                    x1, y1, x2, y2 = map(
                        int,
                        box.xyxy[0].tolist()
                    )

                    # Vehicle centre
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2

                    confidence = float(box.conf[0])

                    # ==================================
                    # 7. VEHICLE TRACKING
                    # ==================================

                    if box.id is not None:

                        track_id = int(box.id[0])

                        vehicle_ids.add(track_id)

                        display_label = (
                            f"{VEHICLE_CLASSES[class_id]} "
                            f"ID:{track_id} "
                            f"{confidence:.2f}"
                        )

                    else:

                        display_label = (
                            f"{VEHICLE_CLASSES[class_id]} "
                            f"{confidence:.2f}"
                        )

                    # ==================================
                    # 8. ROAD-WISE VEHICLE COUNTING
                    # ==================================

                    assigned = False

                    for road, polygon in scaled_rois.items():

                        inside = cv2.pointPolygonTest(
                            polygon,
                            (center_x, center_y),
                            False
                        )

                        if inside >= 0:

                            road_counts[road] += 1

                            assigned = True

                            break

                    if not assigned:
                        unassigned_count += 1

                    # ==================================
                    # 9. DRAW VEHICLE BOUNDING BOX
                    # ==================================

                    cv2.rectangle(
                        frame,
                        (x1, y1),
                        (x2, y2),
                        (0, 255, 0),
                        2
                    )

                    cv2.putText(
                        frame,
                        display_label,
                        (x1, max(y1 - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 0),
                        2
                    )

            # ==================================
            # 10. DISPLAY ROAD-WISE COUNTS
            # ==================================

            cv2.rectangle(
                frame,
                (10, 10),
                (390, 225),
                (0, 0, 0),
                -1
            )

            cv2.putText(
                frame,
                "JARVIS TRAFFIC MONITOR",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            y_position = 75

            for road, count in road_counts.items():

                cv2.putText(
                    frame,
                    f"{road}: {count} vehicles",
                    (20, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 255),
                    2
                )

                y_position += 30

            cv2.putText(
                frame,
                f"Total: {total_count}",
                (20, y_position + 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            # ==================================
            # 11. RETURN DATA TO STREAMLIT
            # ==================================

            yield {
                "frame": cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                ),

                "road_counts": road_counts,

                "total_count": total_count,

                "unassigned_count": unassigned_count,

                "unique_ids": len(vehicle_ids)
            }

    finally:

        cap.release()


# ==========================================
# 12. STANDALONE VIDEO TEST
# ==========================================

def detect_vehicles(video_path):

    print("JARVIS AI Vehicle Detection Started...")

    for data in process_video(video_path):

        display_frame = cv2.cvtColor(
            data["frame"],
            cv2.COLOR_RGB2BGR
        )

        print("Road counts:", data["road_counts"])

        cv2.imshow(
            "JARVIS - Intelligent Traffic Management",
            display_frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cv2.destroyAllWindows()

    print("Detection completed successfully.")


# ==========================================
# 13. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    project_root = Path(__file__).resolve().parent.parent

    video_path = (
        project_root / "sample_videos" / "traffic.mp4"
    )

    detect_vehicles(video_path)
