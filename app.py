
import math
import time
from pathlib import Path

import streamlit as st

from integration.traffic_analyzer import get_traffic_updates


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Intelligent Traffic Management",
    page_icon="🚦",
    layout="wide"
)

MIN_GREEN = 10
MAX_GREEN = 60
YELLOW_TIME = 3
ALL_RED_TIME = 2

PROJECT_ROOT = Path(__file__).resolve().parent
VIDEO_PATH = PROJECT_ROOT / "sample_videos" / "traffic.mp4"

ROAD_NAMES = ["Road A", "Road B", "Road C", "Road D"]

st.title("🚦 Intelligent Traffic Management System")
st.info("AI-powered adaptive traffic management prototype")


# ==========================================================
# 2. HELPER FUNCTIONS
# Keep these ABOVE every section that calls them.
# ==========================================================

def calculate_priority_scores(roads):
    """Calculate normalized priority scores for all roads."""

    if not roads:
        return {}

    max_vehicles = max(
        1,
        max(data["vehicles"] for data in roads.values())
    )

    max_waiting = max(
        1,
        max(data["waiting"] for data in roads.values())
    )

    scores = {}

    for road, data in roads.items():

        queue_score = data["vehicles"] / max_vehicles
        waiting_score = data["waiting"] / max_waiting
        congestion_score = data["congestion"] / 100

        scores[road] = (
            0.4 * queue_score
            + 0.4 * waiting_score
            + 0.2 * congestion_score
        )

    return scores


def calculate_green_time(priority):
    """Convert priority score into green signal duration."""

    green_time = MIN_GREEN + int(
        priority * (MAX_GREEN - MIN_GREEN)
    )

    return min(MAX_GREEN, max(MIN_GREEN, green_time))


def get_fair_signal_order(scores, rotation=0):
    """Sort roads by priority and rotate equal-priority groups."""

    base_order = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    priority_groups = []

    for road in base_order:

        if (
            not priority_groups
            or not math.isclose(
                scores[road],
                scores[priority_groups[-1][0]],
                abs_tol=1e-9
            )
        ):
            priority_groups.append([road])

        else:
            priority_groups[-1].append(road)

    final_order = []

    for group in priority_groups:

        if len(group) > 1:

            shift = rotation % len(group)
            group = group[shift:] + group[:shift]

        final_order.extend(group)

    return final_order


def initialize_signal_state():
    """Initialize automatic signal simulator state."""

    if "road_index" not in st.session_state:
        st.session_state.road_index = 0

    if "signal_stage" not in st.session_state:
        st.session_state.signal_stage = 0

    if "stage_start" not in st.session_state:
        st.session_state.stage_start = time.time()

    if "tie_rotation" not in st.session_state:
        st.session_state.tie_rotation = 0


def advance_signal(signal_order):
    """Move the signal to the next stage or next road."""

    if st.session_state.signal_stage < 2:

        st.session_state.signal_stage += 1

    else:

        st.session_state.signal_stage = 0

        if st.session_state.road_index >= len(signal_order) - 1:

            st.session_state.road_index = 0
            st.session_state.tie_rotation += 1

        else:

            st.session_state.road_index += 1

    st.session_state.stage_start = time.time()


# ==========================================================
# 3. JUNCTION CONFIGURATION
# ==========================================================

st.header("1. Junction Configuration")

number_of_roads = st.selectbox(
    "Select number of incoming roads",
    [2, 3, 4, 5, 6],
    index=2
)


# ==========================================================
# 4. TRAFFIC SOURCE
# ==========================================================

st.header("2. Traffic Source")

scenario = st.selectbox(
    "Choose traffic input source",
    [
        "Manual Input",
        "Normal Traffic",
        "Rush Hour",
        "Uneven Traffic",
        "YOLO Video Detection"
    ]
)


# ==========================================================
# 5. SAMPLE TRAFFIC DATA
# ==========================================================

scenario_data = {

    "Normal Traffic": [
        (10, 20, 30),
        (12, 25, 35),
        (9, 18, 25),
        (11, 22, 30),
        (10, 20, 30),
        (8, 15, 20)
    ],

    "Rush Hour": [
        (35, 80, 90),
        (12, 30, 35),
        (40, 100, 95),
        (15, 40, 45),
        (30, 70, 85),
        (10, 25, 30)
    ],

    "Uneven Traffic": [
        (45, 90, 95),
        (5, 15, 20),
        (8, 20, 25),
        (3, 10, 10),
        (12, 30, 40),
        (6, 15, 20)
    ]
}


# ==========================================================
# 6. INITIALIZE TRAFFIC INPUTS
# ==========================================================

if "previous_scenario" not in st.session_state:
    st.session_state.previous_scenario = scenario

if st.session_state.previous_scenario != scenario:

    for i in range(number_of_roads):

        if scenario == "Manual Input":
            values = (10, 20, 50)

        elif scenario in scenario_data:
            values = scenario_data[scenario][i]

        else:
            values = (10, 20, 50)

        st.session_state[f"vehicles_{i}"] = values[0]
        st.session_state[f"waiting_{i}"] = values[1]
        st.session_state[f"congestion_{i}"] = values[2]

    st.session_state.previous_scenario = scenario

    st.session_state.road_index = 0
    st.session_state.signal_stage = 0
    st.session_state.stage_start = time.time()
    st.session_state.tie_rotation = 0


# ==========================================================
# 7. YOLO VIDEO DETECTION + ADAPTIVE SIGNAL CONTROL
# ==========================================================

if scenario == "YOLO Video Detection":

    st.divider()
    st.header("3. AI Vehicle Detection")

    if number_of_roads != 4:

        st.warning(
            "Please select 4 incoming roads for the current YOLO ROI configuration."
        )

    else:

        st.info(
            "YOLO detects vehicles from the video and updates "
            "the adaptive traffic signal priorities."
        )

        if st.button("Start YOLO Traffic Analysis"):

            if not VIDEO_PATH.exists():

                st.error(f"Video not found: {VIDEO_PATH}")

            else:

                video_display = st.empty()
                traffic_display = st.empty()
                signal_display = st.empty()
                priority_display = st.empty()

                signal_stage = 0
                road_index = 0
                stage_start = time.monotonic()

                stages = ["GREEN", "YELLOW", "ALL-RED"]

                try:

                    for data in get_traffic_updates(VIDEO_PATH):

                        # ----------------------------------
                        # A. DISPLAY YOLO VIDEO
                        # ----------------------------------

                        video_display.image(
                            data["frame"],
                            caption="JARVIS AI Vehicle Detection",
                            use_container_width=True
                        )

                        latest_counts = data["road_counts"]

                        # ----------------------------------
                        # B. BUILD LIVE TRAFFIC DATA
                        # ----------------------------------

                        roads_live = {}

                        for i, road_name in enumerate(ROAD_NAMES):

                            vehicle_count = latest_counts.get(
                                road_name, 0
                            )

                            roads_live[road_name] = {
                                "vehicles": vehicle_count,
                                "waiting": st.session_state.get(
                                    f"waiting_{i}", 0
                                ),
                                "congestion": st.session_state.get(
                                    f"congestion_{i}", 50
                                )
                            }

                        # ----------------------------------
                        # C. CALCULATE LIVE PRIORITIES
                        # ----------------------------------

                        scores_live = calculate_priority_scores(
                            roads_live
                        )

                        sorted_live = get_fair_signal_order(
                            scores_live
                        )

                        # ----------------------------------
                        # D. DISPLAY VEHICLE COUNTS
                        # ----------------------------------

                        with traffic_display.container():

                            st.subheader(
                                "Live Road-wise Vehicle Counts"
                            )

                            cols = st.columns(4)

                            for i, road in enumerate(ROAD_NAMES):

                                cols[i].metric(
                                    road,
                                    latest_counts.get(road, 0)
                                )

                            st.metric(
                                "Total detected vehicles",
                                data["total_count"]
                            )

                        # ----------------------------------
                        # E. SIGNAL STAGE CONTROL
                        # ----------------------------------

                        current_road = sorted_live[
                            road_index % len(sorted_live)
                        ]

                        green_time = calculate_green_time(
                            scores_live[current_road]
                        )

                        durations = [
                            green_time,
                            YELLOW_TIME,
                            ALL_RED_TIME
                        ]

                        elapsed = (
                            time.monotonic() - stage_start
                        )

                        if elapsed >= durations[signal_stage]:

                            signal_stage += 1
                            stage_start = time.monotonic()

                            if signal_stage >= 3:

                                signal_stage = 0

                                road_index = (
                                    road_index + 1
                                ) % len(sorted_live)

                            current_road = sorted_live[
                                road_index % len(sorted_live)
                            ]

                            green_time = calculate_green_time(
                                scores_live[current_road]
                            )

                            durations = [
                                green_time,
                                YELLOW_TIME,
                                ALL_RED_TIME
                            ]

                        remaining = max(
                            0,
                            math.ceil(
                                durations[signal_stage]
                                - (
                                    time.monotonic()
                                    - stage_start
                                )
                            )
                        )

                        current_stage = stages[signal_stage]

                        # ----------------------------------
                        # F. DISPLAY LIVE SIGNAL
                        # ----------------------------------

                        with signal_display.container():

                            st.subheader(
                                "Live Adaptive Traffic Signal"
                            )

                            st.markdown(
                                f"### Current Road: {current_road}"
                            )

                            if current_stage == "GREEN":

                                st.success(
                                    f"🟢 GREEN — Vehicles may proceed "
                                    f"({remaining}s)"
                                )

                            elif current_stage == "YELLOW":

                                st.warning(
                                    f"🟡 YELLOW — Prepare to stop "
                                    f"({remaining}s)"
                                )

                            else:

                                st.error(
                                    f"🔴 ALL-RED — All roads must stop "
                                    f"({remaining}s)"
                                )

                            st.metric(
                                "Signal Countdown",
                                f"{remaining} seconds"
                            )

                        # ----------------------------------
                        # G. DISPLAY PRIORITY SCORES
                        # ----------------------------------

                        with priority_display.container():

                            st.subheader("Live Priority Scores")

                            for road, score in scores_live.items():

                                st.write(
                                    f"**{road}: {score:.3f}**"
                                )

                                st.progress(
                                    min(1.0, max(0.0, score))
                                )

                except Exception as error:

                    st.error(
                        f"YOLO processing failed: {error}"
                    )

                else:

                    st.success(
                        "YOLO video analysis completed!"
                    )


# ==========================================================
# 8. TRAFFIC INPUT
# ==========================================================

st.divider()
st.header("4. Traffic Input")

roads = {}

for i in range(number_of_roads):

    road_name = f"Road {chr(65 + i)}"

    with st.expander(road_name, expanded=True):

        col1, col2, col3 = st.columns(3)

        if f"vehicles_{i}" not in st.session_state:
            st.session_state[f"vehicles_{i}"] = 10

        if f"waiting_{i}" not in st.session_state:
            st.session_state[f"waiting_{i}"] = 20

        if f"congestion_{i}" not in st.session_state:
            st.session_state[f"congestion_{i}"] = 50

        vehicles = col1.number_input(
            "Waiting vehicles",
            min_value=0,
            key=f"vehicles_{i}"
        )

        waiting = col2.number_input(
            "Waiting time (seconds)",
            min_value=0,
            key=f"waiting_{i}"
        )

        congestion = col3.slider(
            "Congestion level",
            0,
            100,
            key=f"congestion_{i}"
        )

        roads[road_name] = {
            "vehicles": vehicles,
            "waiting": waiting,
            "congestion": congestion
        }


# ==========================================================
# 9. TRAFFIC PRIORITY ANALYSIS
# ==========================================================

st.divider()
st.header("5. Traffic Priority Analysis")

scores = calculate_priority_scores(roads)

for road, score in scores.items():

    st.write(f"**{road}: {score:.3f}**")

    st.progress(
        min(1.0, max(0.0, score))
    )


# ==========================================================
# 10. SIGNAL PRIORITY DECISION
# ==========================================================

st.divider()
st.header("6. Signal Priority Decision")

priority_road = max(scores, key=scores.get)

st.success(
    f"🚦 Highest priority: {priority_road}"
)


# ==========================================================
# 11. SIGNAL SCHEDULING ENGINE
# ==========================================================

st.divider()
st.header("7. Signal Scheduling Engine")

initialize_signal_state()

sorted_roads = get_fair_signal_order(
    scores,
    st.session_state.tie_rotation
)

st.subheader("Proposed Signal Sequence")

for index, road in enumerate(sorted_roads):

    priority = scores[road]

    green_time = calculate_green_time(priority)

    st.write(f"### {index + 1}. {road}")

    col1, col2, col3 = st.columns(3)

    col1.metric("Green", f"{green_time} sec")
    col2.metric("Yellow", f"{YELLOW_TIME} sec")
    col3.metric("All-red", f"{ALL_RED_TIME} sec")

    st.progress(
        min(1.0, max(0.0, priority))
    )


# ==========================================================
# 12. AUTOMATIC SIGNAL SIMULATION
# ==========================================================

st.divider()
st.header("8. Automatic Signal Simulation")

# Keep road index valid if the number of roads changes.
st.session_state.road_index %= len(sorted_roads)

stages = ["GREEN", "YELLOW", "ALL-RED"]

current_road = sorted_roads[
    st.session_state.road_index
]

current_stage = stages[
    st.session_state.signal_stage
]

priority = scores[current_road]

green_time = calculate_green_time(priority)

durations = [
    green_time,
    YELLOW_TIME,
    ALL_RED_TIME
]

elapsed = (
    time.time() - st.session_state.stage_start
)

remaining = max(
    0,
    math.ceil(
        durations[st.session_state.signal_stage] - elapsed
    )
)

st.subheader(f"Current Road: {current_road}")

if current_stage == "GREEN":

    st.success("🟢 GREEN — Vehicles may proceed")

elif current_stage == "YELLOW":

    st.warning("🟡 YELLOW — Prepare to stop")

else:

    st.error("🔴 ALL-RED — All roads must stop")

st.metric(
    "Time Remaining",
    f"{remaining} seconds"
)


# ==========================================================
# 13. SIGNAL CONTROLS
# ==========================================================

col1, col2 = st.columns(2)

with col1:

    if st.button("Advance Signal"):

        advance_signal(sorted_roads)
        st.rerun()

with col2:

    if st.button("Reset Simulation"):

        st.session_state.road_index = 0
        st.session_state.signal_stage = 0
        st.session_state.stage_start = time.time()
        st.session_state.tie_rotation = 0

        st.rerun()


# ==========================================================
# 14. AUTOMATIC TRANSITION + COUNTDOWN
# ==========================================================

if elapsed >= durations[st.session_state.signal_stage]:

    advance_signal(sorted_roads)
    st.rerun()

if remaining > 0:

    time.sleep(1)
    st.rerun()
