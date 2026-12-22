
import math
import time
from pathlib import Path

import streamlit as st

from integration.traffic_analyzer import get_traffic_updates


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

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

st.title("🚦 Intelligent Traffic Management System")
st.info("AI-powered adaptive traffic management prototype")


# --------------------------------------------------
# 2. JUNCTION CONFIGURATION
# --------------------------------------------------

st.header("1. Junction Configuration")

number_of_roads = st.selectbox(
    "Select number of incoming roads",
    [2, 3, 4, 5, 6],
    index=2
)


# --------------------------------------------------
# 3. TRAFFIC SCENARIO
# --------------------------------------------------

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


# --------------------------------------------------
# 4. SAMPLE TRAFFIC DATA
# --------------------------------------------------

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


# --------------------------------------------------
# 5. INITIALIZE TRAFFIC INPUTS
# --------------------------------------------------

if "previous_scenario" not in st.session_state:
    st.session_state.previous_scenario = scenario

if st.session_state.previous_scenario != scenario:

    if scenario != "YOLO Video Detection":

        for i in range(number_of_roads):

            if scenario == "Manual Input":
                values = (10, 20, 50)

            else:
                values = scenario_data[scenario][i]

            st.session_state[f"vehicles_{i}"] = values[0]
            st.session_state[f"waiting_{i}"] = values[1]
            st.session_state[f"congestion_{i}"] = values[2]

    st.session_state.previous_scenario = scenario


# --------------------------------------------------
# 6. YOLO VIDEO DETECTION
# --------------------------------------------------

if scenario == "YOLO Video Detection":

    st.subheader("AI Vehicle Detection")

    st.info(
        "YOLO will analyse the sample traffic video "
        "and calculate vehicle counts for each road."
    )

    if number_of_roads != 4:
        st.warning(
            "The current YOLO detection module has four road regions. "
            "Select 4 incoming roads for accurate mapping."
        )

    if st.button("Start YOLO Traffic Analysis"):

        if not VIDEO_PATH.exists():

            st.error(f"Video not found: {VIDEO_PATH}")

        else:

            video_display = st.empty()
            traffic_display = st.empty()

            latest_counts = {}

            try:

                for data in get_traffic_updates(VIDEO_PATH):

                    video_display.image(
                        data["frame"],
                        caption="JARVIS AI Vehicle Detection",
                        use_container_width=True
                    )

                    latest_counts = data["road_counts"]

                    with traffic_display.container():

                        st.subheader("Live Road-wise Vehicle Counts")

                        cols = st.columns(4)

                        for index, road in enumerate(
                            ["Road A", "Road B", "Road C", "Road D"]
                        ):

                            cols[index].metric(
                                road,
                                latest_counts[road]
                            )

                        st.metric(
                            "Total detected vehicles",
                            data["total_count"]
                        )

                # Save the last processed frame's counts
                for i in range(4):

                    road_name = f"Road {chr(65 + i)}"

                    st.session_state[f"vehicles_{i}"] = (
                        latest_counts.get(road_name, 0)
                    )

                st.session_state.yolo_loaded = True

                st.success(
                    "YOLO analysis completed! "
                    "Latest road-wise counts loaded into the controller."
                )

            except Exception as error:

                st.error(f"YOLO processing failed: {error}")

    if st.session_state.get("yolo_loaded", False):

        st.success(
            "YOLO vehicle counts are available for signal calculation."
        )

        st.caption(
            "The controller uses the latest processed frame's counts."
        )


# --------------------------------------------------
# 7. TRAFFIC INPUT
# --------------------------------------------------

st.divider()
st.header("3. Traffic Input")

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


# --------------------------------------------------
# 8. PRIORITY CALCULATION
# --------------------------------------------------

def calculate_priority_scores(roads):

    max_vehicles = max(
        1,
        max(r["vehicles"] for r in roads.values())
    )

    max_waiting = max(
        1,
        max(r["waiting"] for r in roads.values())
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


# --------------------------------------------------
# 9. GREEN TIME CALCULATION
# --------------------------------------------------

def calculate_green_time(priority):

    green_time = MIN_GREEN + int(
        priority * (MAX_GREEN - MIN_GREEN)
    )

    return min(
        MAX_GREEN,
        max(MIN_GREEN, green_time)
    )


# --------------------------------------------------
# 10. TRAFFIC PRIORITY ANALYSIS
# --------------------------------------------------

st.divider()
st.header("4. Traffic Priority Analysis")

scores = calculate_priority_scores(roads)

for road, score in scores.items():

    st.write(f"**{road}: {score:.3f}**")

    st.progress(score)


# --------------------------------------------------
# 11. SIGNAL PRIORITY DECISION
# --------------------------------------------------

st.divider()
st.header("5. Signal Priority Decision")

priority_road = max(scores, key=scores.get)

st.success(
    f"🚦 Highest priority: {priority_road}"
)


# --------------------------------------------------
# 12. SIGNAL SCHEDULING ENGINE
# --------------------------------------------------

st.divider()
st.header("6. Signal Scheduling Engine")

if "tie_rotation" not in st.session_state:
    st.session_state.tie_rotation = 0


base_sorted_roads = sorted(
    scores,
    key=scores.get,
    reverse=True
)


# Group roads with equal priority
priority_groups = []

for road in base_sorted_roads:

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


# Rotate tied roads fairly
sorted_roads = []

for group in priority_groups:

    if len(group) > 1:

        rotation = (
            st.session_state.tie_rotation % len(group)
        )

        group = group[rotation:] + group[:rotation]

    sorted_roads.extend(group)


st.subheader("Proposed Signal Sequence")

for index, road in enumerate(sorted_roads):

    priority = scores[road]

    green_time = calculate_green_time(priority)

    st.write(f"### {index + 1}. {road}")

    col1, col2, col3 = st.columns(3)

    col1.metric("Green", f"{green_time} sec")
    col2.metric("Yellow", f"{YELLOW_TIME} sec")
    col3.metric("All-red", f"{ALL_RED_TIME} sec")

    st.progress(priority)


# --------------------------------------------------
# 13. AUTOMATIC SIGNAL SIMULATION
# --------------------------------------------------

st.divider()
st.header("7. Automatic Signal Simulation")


if "road_index" not in st.session_state:
    st.session_state.road_index = 0

if "signal_stage" not in st.session_state:
    st.session_state.signal_stage = 0

if "stage_start" not in st.session_state:
    st.session_state.stage_start = time.time()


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

elapsed = time.time() - st.session_state.stage_start

remaining = max(
    0,
    math.ceil(
        durations[st.session_state.signal_stage] - elapsed
    )
)


# Display current signal
st.subheader(f"Current Road: {current_road}")

if current_stage == "GREEN":

    st.success("🟢 GREEN — Vehicles may proceed")

elif current_stage == "YELLOW":

    st.warning("🟡 YELLOW — Prepare to stop")

else:

    st.error("🔴 ALL-RED — All roads must stop")


st.metric("Time Remaining", f"{remaining} seconds")


# --------------------------------------------------
# 14. SIGNAL TRANSITION FUNCTION
# --------------------------------------------------

def advance_signal():

    if st.session_state.signal_stage < 2:

        st.session_state.signal_stage += 1

    else:

        st.session_state.signal_stage = 0

        if st.session_state.road_index == len(sorted_roads) - 1:

            st.session_state.road_index = 0

            st.session_state.tie_rotation += 1

        else:

            st.session_state.road_index += 1

    st.session_state.stage_start = time.time()


# --------------------------------------------------
# 15. MANUAL SIGNAL ADVANCE
# --------------------------------------------------

if st.button("Advance Signal"):

    advance_signal()

    st.rerun()


# --------------------------------------------------
# 16. AUTOMATIC SIGNAL TRANSITION
# --------------------------------------------------

if elapsed >= durations[st.session_state.signal_stage]:

    advance_signal()

    st.rerun()


# --------------------------------------------------
# 17. COUNTDOWN REFRESH
# --------------------------------------------------

if remaining > 0:

    time.sleep(1)

    st.rerun()


# --------------------------------------------------
# 18. RESET SIMULATION
# --------------------------------------------------

if st.button("Reset Simulation"):

    st.session_state.road_index = 0
    st.session_state.signal_stage = 0
    st.session_state.stage_start = time.time()
    st.session_state.tie_rotation = 0

    st.rerun()
