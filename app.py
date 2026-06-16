import os
import base64
import tempfile
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image

from damage_logic import predict_damage
from report_generator import generate_pdf_report


st.set_page_config(
    page_title="Two-Wheeler Damage Assessment",
    page_icon="",
    layout="wide"
)


def get_severity_color(severity: str):
    if severity == "Low":
        return "green"
    elif severity == "Minor":
        return "blue"
    elif severity == "Medium":
        return "orange"
    return "red"


def get_severity_label(severity: str):
    if severity == "Low":
        return "LOW"
    elif severity == "Minor":
        return "MINOR"
    elif severity == "Medium":
        return "MEDIUM"
    return "MAJOR"


def get_estimated_cost_display(result):
    estimated_cost = result.get("estimated_cost", "Not available")
    if isinstance(estimated_cost, dict):
        return estimated_cost.get("display", "Not available")
    return estimated_cost


def get_image_base64(image_path):
    try:
        if os.path.exists(image_path):
            with open(image_path, "rb") as img_file:
                return base64.b64encode(img_file.read()).decode("utf-8")
    except Exception:
        return None
    return None


def confidence_status(confidence: int):
    if confidence >= 85:
        return "High"
    elif confidence >= 70:
        return "Good"
    return "Moderate"


def render_stat_card(label, value, icon_text, hint=""):
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="stat-icon">{icon_text}</div>
            <div>
                <div class="stat-label">{label}</div>
                <div class="stat-value">{value}</div>
                <div class="stat-hint">{hint}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HERO_IMAGE_PATH = os.path.join(BASE_DIR, "assets", "hero_bike.webp")
hero_image_base64 = get_image_base64(HERO_IMAGE_PATH)

if hero_image_base64:
    hero_background_css = f"""
        background-image:
            linear-gradient(100deg, rgba(5, 10, 20, 0.88) 0%, rgba(10, 18, 35, 0.76) 45%, rgba(10, 18, 35, 0.35) 100%),
            url("data:image/webp;base64,{hero_image_base64}");
        background-size: cover;
        background-position: center right;
        background-repeat: no-repeat;
    """
else:
    hero_background_css = """
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 45%, #334155 100%);
    """


st.markdown(
    f"""
    <style>
    .stApp {{
        background:
            radial-gradient(circle at top left, rgba(239, 68, 68, 0.10), transparent 28%),
            radial-gradient(circle at top right, rgba(249, 115, 22, 0.10), transparent 25%),
            linear-gradient(180deg, #f8fafc 0%, #eef2f7 100%);
        color: #0f172a;
    }}

    .block-container {{
        padding-top: 1.3rem;
        padding-bottom: 2rem;
        max-width: 1320px;
    }}

    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #f1f5f9 0%, #e2e8f0 100%);
        border-right: 1px solid #cbd5e1;
    }}

    section[data-testid="stSidebar"] * {{
        color: #0f172a !important;
    }}

    .hero-card {{
        {hero_background_css}
        border-radius: 34px;
        padding: 48px 44px;
        color: white;
        box-shadow: 0 22px 55px rgba(15, 23, 42, 0.28);
        margin-bottom: 18px;
        overflow: hidden;
        min-height: 360px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        border: 1px solid rgba(255,255,255,0.16);
    }}

    .hero-top-badge {{
        width: fit-content;
        padding: 9px 15px;
        border-radius: 999px;
        background: rgba(34, 197, 94, 0.16);
        border: 1px solid rgba(134, 239, 172, 0.35);
        color: #bbf7d0;
        font-size: 13px;
        font-weight: 800;
        margin-bottom: 18px;
        backdrop-filter: blur(8px);
    }}

    .hero-title {{
        font-size: 54px;
        font-weight: 950;
        line-height: 1.05;
        margin-bottom: 14px;
        letter-spacing: -1.2px;
        max-width: 960px;
        color: #ffffff;
        text-shadow: 0 5px 22px rgba(0,0,0,0.45);
    }}

    .hero-subtitle {{
        font-size: 18px;
        color: #e2e8f0;
        max-width: 820px;
        line-height: 1.7;
        margin-bottom: 24px;
        text-shadow: 0 3px 14px rgba(0,0,0,0.45);
    }}

    .hero-chip {{
        display: inline-block;
        padding: 10px 17px;
        margin: 7px 8px 0 0;
        border-radius: 999px;
        background: rgba(255,255,255,0.16);
        border: 1px solid rgba(255,255,255,0.26);
        color: #ffffff;
        font-size: 13px;
        font-weight: 800;
        backdrop-filter: blur(9px);
        box-shadow: 0 8px 18px rgba(0,0,0,0.14);
    }}

    .workflow-strip {{
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin: 4px 0 18px 0;
    }}

    .mini-step {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(255,255,255,0.95);
        color: #0f172a;
        border: 1px solid #e2e8f0;
        padding: 10px 15px;
        border-radius: 999px;
        font-size: 13px;
        font-weight: 850;
        box-shadow: 0 8px 18px rgba(15,23,42,0.06);
    }}

    .mini-step-active {{
        background: linear-gradient(135deg, #ef4444 0%, #f97316 100%);
        color: white;
        border: 1px solid rgba(255,255,255,0.25);
    }}

    .stat-card {{
        background: rgba(255,255,255,0.95);
        border: 1px solid #e2e8f0;
        border-radius: 22px;
        padding: 17px;
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.07);
        display: flex;
        align-items: center;
        gap: 14px;
        min-height: 102px;
    }}

    .stat-icon {{
        width: 48px;
        height: 48px;
        border-radius: 16px;
        background: linear-gradient(135deg, #0f172a 0%, #334155 100%);
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 14px;
        font-weight: 900;
        flex-shrink: 0;
        box-shadow: 0 10px 20px rgba(15,23,42,0.18);
    }}

    .stat-label {{
        font-size: 12px;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.55px;
        font-weight: 900;
    }}

    .stat-value {{
        font-size: 22px;
        color: #0f172a;
        font-weight: 950;
        line-height: 1.25;
        margin-top: 3px;
    }}

    .stat-hint {{
        font-size: 12px;
        color: #94a3b8;
        margin-top: 2px;
    }}

    .section-title {{
        font-size: 22px;
        font-weight: 950;
        color: #0f172a;
        margin-bottom: 10px;
    }}

    .input-panel, .preview-panel {{
        background: rgba(255,255,255,0.96);
        border: 1px solid #e2e8f0;
        border-radius: 24px;
        padding: 22px;
        box-shadow: 0 12px 28px rgba(15, 23, 42, 0.07);
        margin-bottom: 15px;
        height: 100%;
        color: #0f172a;
    }}

    .result-card {{
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 24px;
        padding: 20px;
        box-shadow: 0 12px 26px rgba(15, 23, 42, 0.075);
        height: 100%;
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}

    .result-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 18px 34px rgba(15, 23, 42, 0.11);
    }}

    .result-label {{
        font-size: 12px;
        color: #64748b;
        margin-bottom: 7px;
        text-transform: uppercase;
        letter-spacing: 0.55px;
        font-weight: 950;
    }}

    .result-value {{
        font-size: 25px;
        font-weight: 950;
        color: #0f172a;
        line-height: 1.25;
    }}

    .result-value-sm {{
        font-size: 19px;
        font-weight: 900;
        color: #0f172a;
        line-height: 1.35;
    }}

    .badge-green, .badge-blue, .badge-orange, .badge-red {{
        display: inline-block;
        padding: 10px 17px;
        border-radius: 999px;
        font-weight: 950;
        font-size: 14px;
    }}

    .badge-green {{
        background: #dcfce7;
        color: #166534;
    }}

    .badge-blue {{
        background: #dbeafe;
        color: #1d4ed8;
    }}

    .badge-orange {{
        background: #ffedd5;
        color: #c2410c;
    }}

    .badge-red {{
        background: #fee2e2;
        color: #b91c1c;
    }}

    .info-box {{
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        color: #1d4ed8;
        padding: 16px;
        border-radius: 18px;
        font-size: 14px;
        line-height: 1.6;
        margin-top: 12px;
    }}

    .warning-box {{
        background: #fff7ed;
        border: 1px solid #fed7aa;
        color: #c2410c;
        padding: 16px;
        border-radius: 18px;
        font-size: 14px;
        line-height: 1.6;
        margin-top: 12px;
    }}

    .success-box {{
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #047857;
        padding: 16px;
        border-radius: 18px;
        font-size: 14px;
        line-height: 1.6;
        margin: 16px 0;
    }}

    .dark-note {{
        background: #0f172a;
        color: #cbd5e1;
        border-radius: 20px;
        padding: 18px;
        line-height: 1.6;
        box-shadow: 0 14px 30px rgba(15, 23, 42, 0.16);
    }}

    .about-card {{
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 24px;
        padding: 24px;
        box-shadow: 0 12px 28px rgba(15, 23, 42, 0.07);
        color: #0f172a;
        height: 100%;
    }}

    .developer-card {{
        background: linear-gradient(135deg, #0f172a 0%, #334155 100%);
        color: white;
        border-radius: 24px;
        padding: 24px;
        box-shadow: 0 14px 34px rgba(15, 23, 42, 0.18);
        height: 100%;
    }}

    .developer-name {{
        font-size: 30px;
        font-weight: 950;
        margin-bottom: 8px;
    }}

    .developer-sub {{
        color: #cbd5e1;
        font-size: 15px;
        line-height: 1.6;
    }}

    .footer-box {{
    margin-top: 22px;
    padding: 12px;
    border-radius: 14px;
    background: transparent;
    color: #64748b;
    text-align: center;
    font-size: 12px;
    border-top: 1px solid #e2e8f0;
}}

    div[data-testid="stFileUploader"] > section {{
        border-radius: 20px !important;
        border: 1.5px dashed #94a3b8 !important;
        background: #ffffff !important;
        padding: 12px !important;
        color: #0f172a !important;
    }}

    div[data-testid="stFileUploader"] * {{
        color: #0f172a !important;
    }}

    div[data-testid="stImage"] img {{
        border-radius: 22px !important;
        box-shadow: 0 12px 28px rgba(15, 23, 42, 0.10);
        border: 1px solid #e2e8f0;
    }}

    .stTabs [data-baseweb="tab-list"] {{
        gap: 10px;
        border-bottom: 1px solid #e2e8f0;
    }}

    .stTabs [data-baseweb="tab"] {{
        font-weight: 850;
        padding: 12px 16px;
        color: #0f172a !important;
    }}

    .stRadio label, .stCheckbox label, .stSelectbox label, .stFileUploader label {{
        color: #0f172a !important;
        font-weight: 650 !important;
    }}

    .stButton > button {{
        border-radius: 15px;
        font-weight: 900;
        border: none;
        padding: 0.78rem 1rem;
        background: linear-gradient(135deg, #ef4444 0%, #f97316 100%);
        color: white;
        box-shadow: 0 12px 24px rgba(239, 68, 68, 0.24);
    }}

    .stDownloadButton > button {{
        border-radius: 15px;
        font-weight: 900;
        border: none;
        padding: 0.78rem 1rem;
        background: linear-gradient(135deg, #0f172a 0%, #334155 100%);
        color: white;
        box-shadow: 0 12px 24px rgba(15, 23, 42, 0.24);
    }}

    @media (max-width: 900px) {{
        .hero-title {{
            font-size: 34px;
        }}
    }}
    </style>
    """,
    unsafe_allow_html=True
)


if "history" not in st.session_state:
    st.session_state.history = []

if "last_result" not in st.session_state:
    st.session_state.last_result = None


st.sidebar.markdown("## Project Controls")
st.sidebar.caption("Two-wheeler damage assessment prototype")

affected_part = st.sidebar.selectbox(
    "Select affected part manually",
    [
        "Fuel Tank",
        "Mudguard",
        "Side Panel",
        "Headlight",
        "Indicator",
        "Mirror",
        "Silencer",
        "Handlebar",
        "Leg Guard",
        "Seat / Body Cover",
        "Tail Light",
        "Other"
    ]
)

vehicle_type = st.sidebar.selectbox(
    "Vehicle type",
    ["Bike", "Scooter", "Electric Scooter", "Moped", "Other Two-Wheeler"]
)

language = st.sidebar.selectbox(
    "Report language",
    ["English", "Hindi", "Marathi"]
)

st.sidebar.divider()

st.sidebar.markdown("### System Mode")
st.sidebar.info(
    "Manual part selection with image-processing based analysis. Future version can use a trained ML or YOLO model."
)

st.sidebar.markdown("### Recommended Input")
st.sidebar.write(
    "- Clear damaged part photo\n"
    "- Good lighting\n"
    "- Avoid selfies / screenshots / documents\n"
    "- Keep damaged area visible\n"
    "- Use close-up shot when possible"
)


st.markdown(
    """
    <div class="hero-card">
        <div class="hero-top-badge">AI Prototype Active</div>
        <div class="hero-title">Two-Wheeler Damage Assessment System</div>
        <div class="hero-subtitle">
            Capture or upload a bike / scooter damage image. The system estimates damage type,
            severity, repair cost, insurance recommendation, and generates a professional support report.
        </div>
        <div>
            <span class="hero-chip">Upload / Camera</span>
            <span class="hero-chip">Smart Analysis</span>
            <span class="hero-chip">Repair Suggestion</span>
            <span class="hero-chip">Cost Estimation</span>
            <span class="hero-chip">PDF Report</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


st.markdown(
    """
    <div class="workflow-strip">
        <span class="mini-step mini-step-active">1 Upload</span>
        <span class="mini-step">2 Confirm</span>
        <span class="mini-step">3 Analyze</span>
        <span class="mini-step">4 Review</span>
        <span class="mini-step">5 Report</span>
    </div>
    """,
    unsafe_allow_html=True
)


c1, c2, c3, c4 = st.columns(4)

with c1:
    render_stat_card("Total analyses", len(st.session_state.history), "DATA", "Current session")
with c2:
    render_stat_card("Selected vehicle", vehicle_type, "TYPE", "Input category")
with c3:
    render_stat_card("Selected part", affected_part, "PART", "Manual selection")
with c4:
    render_stat_card("Report language", language, "LANG", "Report preference")


tab_analyze, tab_history, tab_about = st.tabs(
    ["Damage Analysis", "Analysis History", "About System"]
)


with tab_analyze:
    col_left, col_right = st.columns([1.05, 1], gap="large")

    with col_left:
        st.markdown('<div class="input-panel">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">1. Upload or capture vehicle image</div>', unsafe_allow_html=True)

        input_method = st.radio(
            "Choose image input method",
            ["Upload from device", "Capture from camera"],
            horizontal=True
        )

        image = None

        if input_method == "Upload from device":
            uploaded_file = st.file_uploader(
                "Upload damaged two-wheeler image",
                type=["jpg", "jpeg", "png", "webp"]
            )
            if uploaded_file is not None:
                image = Image.open(uploaded_file)

        else:
            camera_image = st.camera_input("Capture damaged part photo")
            if camera_image is not None:
                image = Image.open(camera_image)

        st.markdown(
            """
            <div class="info-box">
                <b>Input rule:</b> Upload only a clear bike / scooter damaged part image.
                The current prototype requires user confirmation before analysis.
            </div>
            """,
            unsafe_allow_html=True
        )
        st.markdown('</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="preview-panel">', unsafe_allow_html=True)
        st.markdown('<div class="section-title">2. Image preview</div>', unsafe_allow_html=True)

        if image is not None:
            st.image(image, caption="Selected image", use_container_width=True)
        else:
            st.markdown(
                """
                <div class="warning-box">
                    No image selected yet. Upload or capture a two-wheeler damaged part image to continue.
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown('</div>', unsafe_allow_html=True)

    if image is not None:
        confirm_vehicle = st.checkbox(
            "I confirm this image contains a clear bike / scooter damaged part."
        )

        analyze_btn = st.button("Analyze Damage", use_container_width=True)

        if analyze_btn:
            if not confirm_vehicle:
                st.error("Please confirm that the uploaded image contains a clear two-wheeler damaged part.")
                st.stop()

            with st.spinner("Analyzing image and preparing report..."):
                result = predict_damage(image, affected_part)

                result["vehicle_type"] = vehicle_type
                result["language"] = language
                result["timestamp"] = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

                estimated_cost_display = get_estimated_cost_display(result)

                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
                image.convert("RGB").save(temp_file.name)

                report_path = generate_pdf_report(result, temp_file.name)

                st.session_state.last_result = {
                    "severity": result["severity"],
                    "cost": estimated_cost_display,
                    "damage_type": result["damage_type"],
                    "confidence": result["confidence"]
                }

                st.session_state.history.append(
                    {
                        "Time": result["timestamp"],
                        "Vehicle Type": vehicle_type,
                        "Affected Part": result["affected_part"],
                        "Damage Type": result["damage_type"],
                        "Severity": result["severity"],
                        "Estimated Cost": estimated_cost_display,
                        "Confidence": f"{result['confidence']}%"
                    }
                )

            st.markdown(
                """
                <div class="success-box">
                    <b>Analysis completed successfully.</b> Review the damage dashboard below and download the report.
                </div>
                """,
                unsafe_allow_html=True
            )

            severity_color = get_severity_color(result["severity"])
            severity_badge_class = f"badge-{severity_color}"
            severity_label = get_severity_label(result["severity"])

            st.markdown("### Damage Assessment Dashboard")

            rc1, rc2, rc3, rc4 = st.columns(4)

            with rc1:
                st.markdown(
                    f"""
                    <div class="result-card">
                        <div class="result-label">Affected Part</div>
                        <div class="result-value">{result["affected_part"]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with rc2:
                st.markdown(
                    f"""
                    <div class="result-card">
                        <div class="result-label">Damage Type</div>
                        <div class="result-value-sm">{result["damage_type"]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with rc3:
                st.markdown(
                    f"""
                    <div class="result-card">
                        <div class="result-label">Severity</div>
                        <div class="{severity_badge_class}">{severity_label}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with rc4:
                st.markdown(
                    f"""
                    <div class="result-card">
                        <div class="result-label">Confidence</div>
                        <div class="result-value">{result["confidence"]}%</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            result_left, result_right = st.columns([1, 1], gap="large")

            with result_left:
                st.markdown("### Decision Summary")

                st.markdown(
                    f"""
                    <div class="dark-note">
                        <b>Repair action:</b> {result["repair_action"]}<br>
                        <b>Suggested action:</b> {result["suggested_action"]}<br>
                        <b>Estimated cost:</b> {estimated_cost_display}<br>
                        <b>Insurance suggestion:</b> {result["insurance_claim"]}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                st.write("")
                with open(report_path, "rb") as pdf_file:
                    st.download_button(
                        label="Download Insurance Support Report",
                        data=pdf_file,
                        file_name=os.path.basename(report_path),
                        mime="application/pdf",
                        use_container_width=True
                    )

            with result_right:
                st.markdown("### Technical Feature Analysis")

                features = result["features"]

                feature_df = pd.DataFrame(
                    {
                        "Feature": [
                            "Brightness",
                            "Contrast",
                            "Edge Density x1000",
                            "Saturation",
                            "Blur Score"
                        ],
                        "Value": [
                            round(features["brightness"], 2),
                            round(features["contrast"], 2),
                            round(features["edge_density"] * 1000, 2),
                            round(features["saturation"], 2),
                            round(features["blur_score"], 2)
                        ]
                    }
                )

                fig = go.Figure(
                    data=[
                        go.Bar(
                            x=feature_df["Feature"],
                            y=feature_df["Value"]
                        )
                    ]
                )

                fig.update_layout(
                    title="Image feature scores",
                    height=340,
                    margin=dict(l=20, r=20, t=40, b=20),
                    paper_bgcolor="white",
                    plot_bgcolor="white"
                )

                st.plotly_chart(fig, use_container_width=True)

                st.markdown("### Confidence Meter")
                st.progress(int(result["confidence"]) / 100)
                st.caption(f"Confidence status: {confidence_status(result['confidence'])}")

            quality_issues = result.get("quality_issues", [])

            if quality_issues:
                st.markdown("### Image Quality Notes")
                for issue in quality_issues:
                    st.warning(issue)
            else:
                st.markdown(
                    """
                    <div class="success-box">
                        Image quality appears acceptable for prototype-level analysis.
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with st.expander("View technical details"):
                st.json(
                    {
                        "vehicle_type": vehicle_type,
                        "affected_part": result["affected_part"],
                        "damage_type": result["damage_type"],
                        "severity": result["severity"],
                        "confidence": result["confidence"],
                        "estimated_cost": estimated_cost_display,
                        "features": result["features"],
                        "note": "This is a rule-based prototype. A trained ML model will improve accuracy."
                    }
                )


with tab_history:
    st.markdown("### Analysis History")

    if st.session_state.history:
        history_df = pd.DataFrame(st.session_state.history)

        h1, h2, h3 = st.columns(3)
        with h1:
            st.metric("Total Records", len(history_df))
        with h2:
            st.metric("Latest Severity", history_df.iloc[-1]["Severity"])
        with h3:
            st.metric("Latest Confidence", history_df.iloc[-1]["Confidence"])

        st.dataframe(history_df, use_container_width=True)

        csv_data = history_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download History CSV",
            data=csv_data,
            file_name="damage_analysis_history.csv",
            mime="text/csv"
        )
    else:
        st.info("No analysis history available yet. Analyze at least one image first.")


with tab_about:
    st.markdown("### About This System")

    a1, a2 = st.columns([1, 1], gap="large")

    with a1:
        st.markdown(
            """
            <div class="about-card">
                <h3>System Overview</h3>
                <p>
                    <b>AI-Based Two-Wheeler Damage Assessment and Repair Cost Estimation System</b>
                    is an image-based prototype designed for initial damage analysis of bikes and scooters.
                </p>
                <h4>Current Features</h4>
                <ul>
                    <li>Upload image from device</li>
                    <li>Capture image from camera</li>
                    <li>Manual affected part selection</li>
                    <li>Damage estimation using image-processing logic</li>
                    <li>Severity classification</li>
                    <li>Repair cost estimation</li>
                    <li>Insurance recommendation</li>
                    <li>PDF report generation</li>
                    <li>Session-based history tracking</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

    with a2:
        st.markdown(
            """
            <div class="developer-card">
                <div class="developer-name">Developed by Om Upare</div>
                <div class="developer-sub">
                    This system is designed as an AI-powered prototype for two-wheeler damage assessment,
                    repair-cost estimation, and insurance-support reporting.
                    <br><br>
                    <b>Technology Stack</b><br>
                    Python, Streamlit, OpenCV, Pillow, Pandas, Plotly, FPDF
                    <br><br>
                    <b>Future Enhancement</b><br>
                    Trained deep-learning model, YOLO-based damage localization,
                    better wrong-image rejection, and regional-language reports.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


st.markdown(
    """
    <div class="footer-box">
        Image-based two-wheeler damage assessment system for initial repair and insurance-support analysis.
    </div>
    """,
    unsafe_allow_html=True
)