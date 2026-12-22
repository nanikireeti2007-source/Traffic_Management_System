
import math
import time
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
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

st.title("🚦 Intelligent Traffic Management System")
st.info("Prototype Mode: Simulated traffic observations")


# --------------------------------------------------
# STEP 1: JUNCTION CONFIGURATION
# --------------------------------------------------

st.header("1. Junction Configuration")

number_of_roads = st.selectbox(
    "Select number of incoming roads",
    [2, 3, 4, 5, 6],
    index=2
)


# --------------------------------------------------
# STEP 2: TRAFFIC SCENARIO SELECTION
# --------------------------------------------------

st.header("2. Traffic Scenario")

scenario = st.selectbox(
    "Choose a traffic condition",
    [
        "Manual Input",
        "Normal Traffic",
        "Rush Hour",
        "Uneven Traffic"
    ]
)

# Sample traffic data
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


# STEP 2: TRAFFIC INPUT

st.header("3. Traffic Input")

# Detect scenario changes
if "previous_scenario" not in st.session_state:
    st.session_state.previous_scenario = scenario

if st.session_state.previous_scenario != scenario:

    for i in range(number_of_roads):

        if scenario == "Manual Input":
            values = (10, 20, 50)

        else:
            values = scenario_data[scenario][i]

        st.session_state[f"vehicles_{i}"] = values[0]
        st.session_state[f"waiting_{i}"] = values[1]
        st.session_state[f"congestion_{i}"] = values[2]

    st.session_state.previous_scenario = scenario


# Collect traffic input
roads = {}

for i in range(number_of_roads):

    road_name = f"Road {chr(65 + i)}"

    with st.expander(road_name, expanded=True):

        col1, col2, col3 = st.columns(3)

        # Initialize widget values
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
# STEP 3: PRIORITY CALCULATION FUNCTION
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
# STEP 4: GREEN TIME CALCULATION FUNCTION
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
# STEP 5: TRAFFIC PRIORITY ANALYSIS
# --------------------------------------------------

st.divider()
st.header("3. Traffic Priority Analysis")

scores = calculate_priority_scores(roads)


# --------------------------------------------------
# STEP 6: SIGNAL PRIORITY DECISION
# --------------------------------------------------

st.divider()
st.header("4. Signal Priority Decision")

for road, score in scores.items():

    st.write(f"**{road}: {score:.3f}**")
    st.progress(score)

priority_road = max(scores, key=scores.get)

st.success(
    f"🚦 Highest priority: {priority_road}"
)


# --------------------------------------------------
# STEP 7: SIGNAL SCHEDULING ENGINE
# --------------------------------------------------

st.divider()
st.header("5. Signal Scheduling Engine")


# Initialize fairness rotation
if "tie_rotation" not in st.session_state:
    st.session_state.tie_rotation = 0


# Sort roads by priority
base_sorted_roads = sorted(
    scores,
    key=scores.get,
    reverse=True
)


# Group roads having equal priority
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


# Rotate every group of tied roads
sorted_roads = []

for group in priority_groups:

    if len(group) > 1:

        rotation = (
            st.session_state.tie_rotation % len(group)
        )

        group = group[rotation:] + group[:rotation]

    sorted_roads.extend(group)


# Display proposed signal sequence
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

st.info(
    "This is a proposed scheduling sequence, "
    "not a live traffic signal controller."
)


# --------------------------------------------------
# STEP 8: AUTOMATIC SIGNAL SIMULATION
# --------------------------------------------------

st.divider()
st.header("6. Automatic Signal Simulation")


# Initialize simulation state
if "road_index" not in st.session_state:
    st.session_state.road_index = 0

if "signal_stage" not in st.session_state:
    st.session_state.signal_stage = 0

if "stage_start" not in st.session_state:
    st.session_state.stage_start = time.time()


# Keep road index valid if junction size changes
st.session_state.road_index %= len(sorted_roads)

stages = ["GREEN", "YELLOW", "ALL-RED"]

current_road = sorted_roads[
    st.session_state.road_index
]

current_stage = stages[
    st.session_state.signal_stage
]


# Calculate current signal timing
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
# SIGNAL TRANSITION FUNCTION
# --------------------------------------------------

def advance_signal():

    if st.session_state.signal_stage < 2:

        st.session_state.signal_stage += 1

    else:

        st.session_state.signal_stage = 0

        if st.session_state.road_index == len(sorted_roads) - 1:

            # Complete cycle finished
            st.session_state.road_index = 0

            # Rotate tied roads for the next cycle
            st.session_state.tie_rotation += 1

        else:

            st.session_state.road_index += 1

    st.session_state.stage_start = time.time()


# --------------------------------------------------
# MANUAL SIGNAL ADVANCE
# --------------------------------------------------

if st.button("Advance Signal", key="advance_signal_button"):

    advance_signal()
    st.rerun()


# --------------------------------------------------
# AUTOMATIC SIGNAL TRANSITION
# --------------------------------------------------

if elapsed >= durations[st.session_state.signal_stage]:

    advance_signal()
    st.rerun()


# --------------------------------------------------
# COUNTDOWN REFRESH
# --------------------------------------------------

if remaining > 0:

    time.sleep(1)
    st.rerun()


# --------------------------------------------------
# RESET SIMULATION
# --------------------------------------------------

if st.button("Reset Simulation", key="reset_simulation_button"):

    st.session_state.road_index = 0
    st.session_state.signal_stage = 0
    st.session_state.stage_start = time.time()
    st.session_state.tie_rotation = 0

    st.rerun()
