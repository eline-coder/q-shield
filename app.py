
import streamlit as st
import pandas as pd
import plotly.express as px
import json
from pathlib import Path

from risk_engine import analyse_inventory


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Q-SHIELD",
    page_icon="🛡️",
    layout="wide"
)

# Always use files in the same folder as app.py
BASE_DIR = Path(__file__).resolve().parent
PROFILE_FILE = BASE_DIR / "organisation_profile.json"
INVENTORY_FILE = BASE_DIR / "inventory.csv"

INVENTORY_COLUMNS = [
    "system_name",
    "organisation",
    "industry",
    "algorithm",
    "key_size",
    "cryptographic_purpose",
    "data_sensitivity",
    "confidentiality_years",
    "exposure",
    "migration_complexity",
    "system_owner"
]

RISK_ORDER = ["Critical", "High", "Moderate", "Low"]


# --------------------------------------------------
# 2. ORGANISATION SETUP
# --------------------------------------------------

if not PROFILE_FILE.exists():

    st.title("🛡️ Q-SHIELD")
    st.subheader("Welcome to Q-SHIELD")

    st.write(
        "Establish your organisation profile to begin "
        "assessing cryptographic quantum readiness."
    )

    with st.form("organisation_setup"):

        organisation_name = st.text_input(
            "Organisation name",
            placeholder="e.g. Example Hospital"
        )

        industry = st.selectbox(
            "Industry",
            [
                "Banking",
                "Healthcare",
                "Government",
                "Technology",
                "Education",
                "Energy",
                "Other"
            ]
        )

        setup_submitted = st.form_submit_button(
            "Set up Q-SHIELD",
            use_container_width=True
        )

    if setup_submitted:

        if not organisation_name.strip():
            st.error("Please enter your organisation name.")

        else:
            profile = {
                "organisation": organisation_name.strip(),
                "industry": industry
            }

            PROFILE_FILE.write_text(
                json.dumps(profile, indent=4),
                encoding="utf-8"
            )

            pd.DataFrame(
                columns=INVENTORY_COLUMNS
            ).to_csv(INVENTORY_FILE, index=False)

            st.success("Organisation setup complete!")
            st.rerun()

    st.stop()


# --------------------------------------------------
# 3. LOAD ORGANISATION AND INVENTORY
# --------------------------------------------------

with open(PROFILE_FILE, "r", encoding="utf-8") as file:
    profile = json.load(file)

organisation = profile["organisation"]
industry = profile["industry"]

if not INVENTORY_FILE.exists():
    pd.DataFrame(
        columns=INVENTORY_COLUMNS
    ).to_csv(INVENTORY_FILE, index=False)

inventory = pd.read_csv(INVENTORY_FILE)
# Ensure the inventory has the expected columns
for column in INVENTORY_COLUMNS:
    if column not in inventory.columns:
        inventory[column] = pd.Series(dtype="object")

inventory = inventory[INVENTORY_COLUMNS]

df = analyse_inventory(inventory)


# --------------------------------------------------
# 4. HEADER
# --------------------------------------------------

st.title("🛡️ Q-SHIELD")
st.subheader("Quantum Readiness Assessment Platform")

st.caption(
    f"Cryptographic vulnerability assessment | "
    f"{organisation} | {industry}"
)

st.divider()


# --------------------------------------------------
# 5. EXECUTIVE OVERVIEW
# --------------------------------------------------

st.header("Assessment Overview")

total_systems = len(df)

vulnerable_systems = (
    df["quantum_status"] == "Quantum-vulnerable"
).sum()

critical_systems = (
    df["risk_level"] == "Critical"
).sum()

high_hndl_systems = (
    df["hndl_exposure"] == "High"
).sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Systems Assessed", total_systems)
col2.metric("Quantum-Vulnerable", int(vulnerable_systems))
col3.metric("Critical Priority", int(critical_systems))
col4.metric("High HNDL Exposure", int(high_hndl_systems))

st.caption(
    "Migration-priority scores are preliminary heuristics. "
    "They do not represent probabilities of successful attacks."
)

st.divider()


# --------------------------------------------------
# 6. RISK VISUALISATIONS
# --------------------------------------------------

st.header("Cryptographic Risk Landscape")

left, right = st.columns(2)

with left:
    st.subheader("Cryptographic Algorithms")

    if df.empty:
        st.info(
            "Algorithm distribution will appear once "
            "systems have been assessed."
        )
    else:
        algorithm_counts = (
            df["algorithm"]
            .value_counts()
            .rename_axis("Algorithm")
            .reset_index(name="Systems")
        )

        fig = px.pie(
            algorithm_counts,
            names="Algorithm",
            values="Systems",
            hole=0.5
        )

        fig.update_layout(height=350)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

with right:
    st.subheader("Migration Priority Distribution")

    if df.empty:
        st.info(
            "Migration-priority distribution will appear "
            "once systems have been assessed."
        )
    else:
        risk_counts = (
            df["risk_level"]
            .value_counts()
            .reindex(RISK_ORDER, fill_value=0)
            .rename_axis("Risk Level")
            .reset_index(name="Systems")
        )

        fig = px.bar(
            risk_counts,
            x="Risk Level",
            y="Systems",
            text="Systems",
            category_orders={"Risk Level": RISK_ORDER}
        )

        fig.update_layout(
            xaxis_title="Migration Priority",
            yaxis_title="Number of Systems",
            showlegend=False,
            height=350
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

st.divider()


# --------------------------------------------------
# 7. SYSTEM INVENTORY
# --------------------------------------------------

st.header("Cryptographic System Inventory")

st.write(
    "Review assessed cryptographic systems, their quantum "
    "vulnerability classifications and migration priorities."
)

col1, col2 = st.columns([1, 2])

with col1:
    risk_filter = st.multiselect(
        "Filter by migration priority",
        options=RISK_ORDER,
        default=RISK_ORDER
    )

with col2:
    search = st.text_input(
        "Search systems",
        placeholder="Enter a system name or algorithm..."
    )

filtered_df = df[
    df["risk_level"].isin(risk_filter)
].copy()

if search:
    matches = (
        filtered_df["system_name"].astype(str).str.contains(
            search, case=False, na=False
        )
        |
        filtered_df["algorithm"].astype(str).str.contains(
            search, case=False, na=False
        )
    )
    filtered_df = filtered_df[matches]

if not filtered_df.empty:

    priority_order = {
        "Critical": 0,
        "High": 1,
        "Moderate": 2,
        "Low": 3
    }

    filtered_df["_priority_order"] = (
        filtered_df["risk_level"].map(priority_order)
    )

    filtered_df = filtered_df.sort_values(
        by=["_priority_order", "risk_score"],
        ascending=[True, False]
    )

    display_columns = [
        "system_name",
        "algorithm",
        "key_size",
        "quantum_status",
        "risk_score",
        "risk_level",
        "hndl_exposure",
        "recommended_replacement"
    ]

    st.dataframe(
        filtered_df[display_columns],
        use_container_width=True,
        hide_index=True
    )

else:
    if df.empty:
        st.info("No systems have been added yet.")
    else:
        st.info("No systems match the selected filters.")

st.caption(
    f"Displaying {len(filtered_df)} of {total_systems} systems."
)


# --------------------------------------------------
# 8. ADD A CRYPTOGRAPHIC SYSTEM
# --------------------------------------------------

st.divider()
st.header("Organisation Inventory")

st.write(
    f"Add a cryptographic system to {organisation}'s inventory."
)

with st.form("add_system_form"):

    st.markdown("#### System Information")

    system_name = st.text_input(
        "System name",
        placeholder="e.g. Customer Database"
    )

    algorithm = st.selectbox(
        "Cryptographic algorithm",
        [
            "RSA", "ECDSA", "ECDH", "DH", "DSA",
            "AES", "ChaCha20", "Other"
        ]
    )

    key_size = st.number_input(
        "Key size (bits)",
        min_value=1,
        max_value=100000,
        value=2048
    )

    purpose = st.selectbox(
        "Cryptographic purpose",
        [
            "Key exchange",
            "Digital signatures",
            "Encryption",
            "Other"
        ]
    )

    col1, col2 = st.columns(2)

    with col1:
        sensitivity = st.selectbox(
            "Data sensitivity",
            ["High", "Medium", "Low"]
        )

        confidentiality_years = st.number_input(
            "Required confidentiality lifetime (years)",
            min_value=0,
            max_value=100,
            value=10
        )

    with col2:
        exposure = st.selectbox(
            "System exposure",
            ["Internet-facing", "Internal", "Restricted"]
        )

        complexity = st.selectbox(
            "Migration complexity",
            ["High", "Medium", "Low"]
        )

    system_owner = st.text_input(
        "System owner / department",
        placeholder="e.g. IT Security"
    )

    submitted = st.form_submit_button(
        "Add System to Inventory",
        use_container_width=True
    )


if submitted:

    if not system_name.strip():
        st.error("Please enter a system name.")

    elif algorithm == "Other":
        st.warning(
            "Custom algorithms are not supported by the current "
            "assessment. Please identify the algorithm first."
        )

    elif system_name.strip().lower() in (
        inventory["system_name"]
        .astype(str)
        .str.strip()
        .str.lower()
        .tolist()
    ):
        st.error(
            "A system with this name already exists in the inventory."
        )

    else:
        new_system = {
            "system_name": system_name.strip(),
            "organisation": organisation,
            "industry": industry,
            "algorithm": algorithm,
            "key_size": int(key_size),
            "cryptographic_purpose": purpose,
            "data_sensitivity": sensitivity,
            "confidentiality_years": int(confidentiality_years),
            "exposure": exposure,
            "migration_complexity": complexity,
            "system_owner": system_owner.strip()
        }

        updated_inventory = pd.concat(
            [inventory, pd.DataFrame([new_system])],
            ignore_index=True
        )

        updated_inventory.to_csv(
            INVENTORY_FILE,
            index=False
        )

        st.success(
            f"{system_name} has been added to the inventory!"
        )

        st.rerun()


# --------------------------------------------------
# 9. INDIVIDUAL SYSTEM ASSESSMENT
# --------------------------------------------------

st.divider()
st.header("Individual System Assessment")

if df.empty:

    st.info(
        "Your inventory is currently empty. "
        "Add your first cryptographic system above "
        "to begin your assessment."
    )

else:

    selected_system = st.selectbox(
        "Select a system to investigate",
        df["system_name"].tolist()
    )

    system = df[
        df["system_name"] == selected_system
    ].iloc[0]

    st.subheader("System Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("**System**")
        st.write(system["system_name"])
        st.write("**Algorithm**")
        st.write(system["algorithm"])

    with col2:
        st.write("**Key Size**")
        st.write(system["key_size"])
        st.write("**Cryptographic Purpose**")
        st.write(system["cryptographic_purpose"])

    with col3:
        st.write("**Quantum Status**")
        st.write(system["quantum_status"])
        st.write("**Migration Priority Score**")
        st.metric(
            "Priority",
            f"{system['risk_score']} / 100",
            delta=system["risk_level"],
            delta_color="off"
        )

    st.subheader("Technical Assessment")
    st.info(system["technical_reason"])

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Data Sensitivity**")
        st.write(system["data_sensitivity"])
        st.write("**Confidentiality Lifetime**")
        st.write(f"{system['confidentiality_years']} years")

    with col2:
        st.write("**System Exposure**")
        st.write(system["exposure"])
        st.write("**HNDL Exposure**")
        st.write(system["hndl_exposure"])

    st.subheader("Migration Recommendations")
    st.success(system["recommendation"])

    st.write("**Potential Post-Quantum Approach**")
    st.info(system["recommended_replacement"])

    # Score breakdown
    

    # Score breakdown
    st.subheader("Migration Priority Breakdown")

    st.write(
        "The score is calculated from five weighted factors. "
        "The breakdown below shows how each factor contributes "
        "to the overall migration priority."
    )

    breakdown = system["risk_breakdown"]
    breakdown_df = pd.DataFrame(breakdown)

    maximum_points = {
        "Algorithm vulnerability": 45,
        "Data sensitivity": 20,
        "Confidentiality lifetime": 20,
        "System exposure": 10,
        "Migration complexity": 5
    }

    # Guarantee that all required columns exist
    if "factor" not in breakdown_df.columns:
        breakdown_df["factor"] = "Unspecified"

    if "points" not in breakdown_df.columns:
        breakdown_df["points"] = 0

    if "max_points" not in breakdown_df.columns:
        breakdown_df["max_points"] = (
            breakdown_df["factor"]
            .map(maximum_points)
            .fillna(0)
        )

    if "reason" not in breakdown_df.columns:
        breakdown_df["reason"] = "No explanation available."

    breakdown_df["points"] = pd.to_numeric(
        breakdown_df["points"], errors="coerce"
    ).fillna(0)

    # Prepare the display table
    display_df = breakdown_df.reindex(
        columns=["factor", "points", "max_points", "reason"]
    )

    display_df = display_df.rename(
        columns={
            "factor": "Assessment Factor",
            "points": "Points Awarded",
            "max_points": "Maximum Points",
            "reason": "Explanation"
        }
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    # Breakdown chart
    fig = px.bar(
        breakdown_df,
        x="factor",
        y="points",
        range_y=[0, 50],
        text="points",
        labels={
            "factor": "Assessment Factor",
            "points": "Points Awarded"
        }
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="",
        yaxis_title="Points",
        height=350
    )

    st.plotly_chart(fig, use_container_width=True)



    # Methodology
    with st.expander("Understanding the assessment methodology"):

        st.markdown("""
        **1. Algorithm vulnerability**

        Evaluates whether the cryptographic algorithm is vulnerable
        to known quantum algorithms, particularly Shor's algorithm.

        **2. Data sensitivity**

        Considers the sensitivity of information protected by the system.

        **3. Confidentiality lifetime**

        Evaluates how long protected information needs to remain
        confidential. Longer lifetimes can increase potential
        Harvest Now, Decrypt Later concerns.

        **4. System exposure**

        Considers whether the system is internet-facing, internal
        or restricted.

        **5. Migration complexity**

        Estimates the organisational effort involved in transitioning
        to alternative cryptographic approaches.
        """)

        st.warning(
            "The score is a preliminary migration-prioritisation "
            "heuristic. It is not a probability of compromise, a formal "
            "certification or a substitute for a professional audit."
        )

    # HNDL explanation
    with st.expander("Understanding Harvest Now, Decrypt Later (HNDL)"):

        st.write(
            "HNDL describes the possibility of collecting encrypted "
            "information today with the intention of decrypting it in "
            "the future if sufficiently capable quantum computers "
            "become available."
        )

        st.write(
            "Information requiring long-term confidentiality may "
            "therefore deserve earlier migration planning."
        )

        st.warning(
            "This prototype assesses HNDL exposure using the algorithm "
            "and confidentiality lifetime entered for each system. "
            "It does not automatically discover cryptographic dependencies. "
            "For example, an AES system may depend on RSA or ECDH "
            "for key establishment."
        )


# --------------------------------------------------
# 10. FOOTER
# --------------------------------------------------

st.divider()

st.info(
    "Q-SHIELD is a prototype for preliminary cryptographic "
    "quantum-readiness assessment. Recommendations require "
    "system-specific technical validation before implementation."
)

st.caption(
    "Q-SHIELD | Quantum Readiness Assessment Platform | Prototype v1.0"
)

st.caption(
    "Data is stored locally in CSV and JSON files. "
    "Do not enter real confidential or sensitive organisational information."
)

st.caption(f"Inventory file in use: {INVENTORY_FILE}")
