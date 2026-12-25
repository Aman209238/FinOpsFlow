import hashlib
import io

import pandas as pd
import plotly.express as px
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet

from finopsflow.ingestion import detect_provider, get_ingestor
from finopsflow.normalization import normalize_to_focus
from finopsflow.analytics.anomaly_detection import (
    detect_anomalies,
    detect_grouped_anomalies
)
from finopsflow.database.db_manager import insert_cost_data


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="FinOpsFlow | Cloud Intelligence",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------
# DESIGN SYSTEM
# --------------------------------------------------
st.markdown(
    """
    <style>
    :root {
        --forest: #0b2b21;
        --forest-2: #123d30;
        --emerald: #08a477;
        --mint: #d9f8eb;
        --ink: #14251e;
        --muted: #74847c;
        --line: #e5ece8;
        --surface: #ffffff;
        --canvas: #f4f7f5;
    }

    /* Main application */
    .stApp {
        background: var(--canvas);
        color: var(--ink);
    }

    [data-testid="stHeader"] {
        background: rgba(244,247,245,0.92);
    }

    [data-testid="stToolbar"] {
        right: 1rem;
    }

    /* Sidebar background */
    section[data-testid="stSidebar"] {
        background: var(--forest);
        border-right: 1px solid rgba(255,255,255,0.06);
        height: 100vh !important;
        overflow: hidden !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        background: var(--forest);
    }

    [data-testid="stSidebar"] * {
        color: #e8f4ee;
    }

    /* Sidebar scrolling */
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        height: 100vh !important;
        max-height: 100vh !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        scrollbar-width: thin;
        scrollbar-color: #43866b #0b2b21;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar {
        width: 7px;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar-track {
        background: #0b2b21;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb {
        background: #43866b;
        border-radius: 10px;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        overflow: visible !important;
    }

    /* Sidebar navigation */
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        color: #d7e8df !important;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] > div {
        gap: 7px;
    }

    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.45rem;
    }

    [data-testid="stSidebar"] hr {
        margin: 0.35rem 0 !important;
        border-color: rgba(255,255,255,0.13);
    }

    [data-testid="stSidebar"] [data-testid="stFileUploader"],
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        margin-bottom: 0 !important;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] {
        margin-top: -0.25rem;
        margin-bottom: 0 !important;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
        background: #08a477;
        border-radius: 9px;
        padding: 8px 10px;
    }

    /* Sidebar billing uploader */
    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
        background: #123b2e !important;
        border: 1px dashed #4d8d73;
        border-radius: 12px;
    }

    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {
        background: #0aa779 !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        border: 0;
        border-radius: 8px;
    }

    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button:hover {
        background: #087f5d !important;
        color: #ffffff !important;
    }

    /* Upload instructions: WHITE */
    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"],
    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] *,
    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] small,
    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] span,
    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] p {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        opacity: 1 !important;
    }

    /* Uploaded filename and file size: BLACK */
    section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"],
    section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
    }

    /* Fix selected value visibility in sidebar dropdown */
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="combobox"],
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="combobox"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
        visibility: visible !important;
        font-weight: 700 !important;
        filter: none !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {
        color: #000000 !important;
        fill: #000000 !important;
    }

    /* Dropdown menu options */
    div[data-baseweb="popover"] [role="option"] {
        background: #ffffff !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    div[data-baseweb="popover"] [role="option"]:hover {
        background: #d9f8eb !important;
    }

    /* Main content container */
    [data-testid="stMainBlockContainer"] {
        padding-top: 1.25rem;
        padding-bottom: 2.5rem;
        max-width: 1600px;
    }

    h1, h2, h3, h4 {
        color: var(--ink);
        letter-spacing: -0.025em;
    }

    p, .stCaption {
        color: var(--muted);
    }

    /* Metric cards */
    div[data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 17px 18px;
        box-shadow: 0 3px 12px rgba(18,55,39,0.035);
    }

    div[data-testid="stMetricLabel"] {
        color: #718178;
        font-size: 0.78rem;
    }

    div[data-testid="stMetricValue"] {
        color: #13251d;
        font-weight: 750;
    }

    div[data-testid="stMetricDelta"] {
        font-size: 0.72rem;
    }

    /* Charts and data tables */
    div[data-testid="stPlotlyChart"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 8px 8px 0 8px;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 12px;
        overflow: hidden;
    }

    /* Top header */
    .topline {
        display: flex;
        justify-content: space-between;
        align-items: center;
        color: #718178;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 7px;
    }

    /* Hero banner */
    .hero-banner {
        position: relative;
        overflow: hidden;
        background: linear-gradient(
            105deg,
            #0b3025 0%,
            #10543e 56%,
            #087c5a 100%
        );
        border-radius: 17px;
        padding: 28px 30px;
        margin: 8px 0 17px 0;
        min-height: 145px;
        box-shadow: 0 10px 25px rgba(13,75,51,.13);
    }

    .hero-banner:after {
        content: "";
        position: absolute;
        width: 210px;
        height: 210px;
        right: 5%;
        top: -115px;
        border: 18px solid rgba(255,255,255,.045);
        border-radius: 50%;
        box-shadow: 0 145px 0 -18px rgba(255,255,255,.035);
    }

    .hero-kicker {
        display: inline-block;
        color: #b9f3d8;
        background: rgba(207,255,232,.12);
        border: 1px solid rgba(207,255,232,.18);
        border-radius: 30px;
        padding: 5px 10px;
        font-size: 9px;
        font-weight: 800;
        letter-spacing: 1.2px;
    }

    .hero-banner h1 {
        color: #fff !important;
        font-size: 30px;
        line-height: 1.12;
        margin: 12px 0 7px 0;
    }

    .hero-banner h1 span {
        color: #57e3b1;
    }

    .hero-banner p {
        color: #d2e8dd !important;
        font-size: 12px;
        margin: 0;
        max-width: 650px;
    }

    .hero-tags {
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
        margin-top: 8px;
    }

    .hero-tags span {
        border: 1px solid rgba(220,255,237,.25);
        color: #e0f7eb;
        border-radius: 20px;
        padding: 4px 9px;
        font-size: 9px;
        font-weight: 700;
    }

    /* Section headings */
    .section-heading {
        font-size: 15px;
        font-weight: 800;
        color: #1b3026;
        margin: 8px 0 2px 0;
    }

    .section-subtitle {
        font-size: 10px;
        color: #84928b;
        margin-bottom: 10px;
    }

    /* Dashboard panels */
    .panel-card {
        background: #fff;
        border: 1px solid #e5ece8;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 3px 12px rgba(18,55,39,.035);
        min-height: 110px;
    }

    .panel-title {
        font-size: 12px;
        font-weight: 800;
        color: #20372b;
        margin-bottom: 3px;
    }

    .panel-subtitle {
        font-size: 9px;
        color: #87948d;
        margin-bottom: 10px;
    }

    /* Anomaly insight rows */
    .insight-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
        padding: 10px 11px;
        margin: 7px 0;
        border: 1px solid #edf1ee;
        border-radius: 9px;
        background: #fff;
    }

    .insight-name {
        font-size: 10px;
        font-weight: 750;
        color: #263a30;
    }

    .insight-detail {
        font-size: 9px;
        color: #87948d;
        margin-top: 2px;
    }

    .severity {
        font-size: 8px;
        font-weight: 800;
        letter-spacing: .4px;
    }

    .severity-high {
        color: #c2414b;
    }

    .severity-medium {
        color: #b7791f;
    }

    .severity-low {
        color: #0a8a63;
    }

    /* Sidebar branding */
    .sidebar-brand-wrap {
        position: absolute;
        top: -66px;
        left: 32px;
        z-index: 1001;
    }

    .sidebar-brand {
        font-size: 19px;
        font-weight: 850;
        color: #fff;
        letter-spacing: -.7px;
    }

    .sidebar-sub {
        color: #8bb5a0;
        font-size: 8px;
        letter-spacing: 1.5px;
        font-weight: 800;
        margin-top: 4px;
    }

    /* Sidebar system status */
    .sidebar-status {
        background: #143d30;
        border: 1px solid #285744;
        border-radius: 10px;
        padding: 11px;
        margin-top: 15px;
    }

    .sidebar-status strong {
        color: #55e1ad;
        font-size: 10px;
    }

    .sidebar-status div {
        color: #a9c8b8;
        font-size: 9px;
        margin-top: 4px;
    }

    /* Empty states */
    .empty-panel {
        background: #fff;
        border: 1px dashed #cbd9d1;
        border-radius: 14px;
        padding: 25px;
        text-align: center;
        color: #728178;
    }

    /* Buttons */
    .stButton > button,
    .stDownloadButton > button {
        border-radius: 9px;
        border: 1px solid #dbe6df;
        font-weight: 700;
    }

    .stButton > button[kind="primary"] {
        background: #079b70;
        border-color: #079b70;
    }

    /* Main dashboard text readability */
    .main .section-subtitle,
    .main .stCaption,
    .main [data-testid="stCaptionContainer"],
    .main [data-testid="stMetricLabel"],
    .main [data-testid="stMetricLabel"] p,
    .main [data-testid="stMarkdownContainer"] small {
        color: #17231F !important;
        opacity: 1 !important;
    }

    .main [data-testid="stMetricValue"] {
        color: #17231F !important;
    }

    .main .element-container p {
        color: #26352E;
    }

    /* Sidebar uploaded-file success message */
    section[data-testid="stSidebar"] [data-testid="stAlert"] {
        background-color: #d9f8eb !important;
        border: 1px solid #08a477 !important;
    }

    section[data-testid="stSidebar"] [data-testid="stAlert"] p,
    section[data-testid="stSidebar"] [data-testid="stAlert"] span,
    section[data-testid="stSidebar"] [data-testid="stAlert"] div {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
    }
        /* Main dashboard: convert grey text to black */
    .main p,
    .main span,
    .main label,
    .main small,
    .main [data-testid="stCaptionContainer"],
    .main [data-testid="stMarkdownContainer"],
    .main [data-testid="stMetricLabel"],
    .main [data-testid="stMetricDelta"],
    .main [data-testid="stDataFrame"] *,
    .main [data-testid="stTable"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
    }

    /* Preserve hero banner text */
    .main .hero-banner *,
    .main .hero-banner p,
    .main .hero-banner h1,
    .main .hero-banner span {
        color: #ffffff !important;
        -webkit-text-fill-color: unset !important;
    }

    /* Preserve hero accent text */
    .main .hero-banner h1 span {
        color: #57e3b1 !important;
    }

    /* Keep dashboard panel text unchanged */
    .main .panel-card *,
    .main .panel-title,
    .main .panel-subtitle {
        color: inherit;
        -webkit-text-fill-color: unset;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# --------------------------------------------------
# DATA AND DISPLAY HELPERS
# --------------------------------------------------
def make_chart_theme(fig, height=285):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#65766d", size=10),
        margin=dict(l=12, r=12, t=48, b=12),
        title=dict(font=dict(size=13, color="#20372b"), x=0.02),
        legend_title_text="",
        height=height,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#edf1ee")
    fig.update_yaxes(gridcolor="#edf1ee", zeroline=False)
    return fig

def money_label(value, currency):
    if currency == "Multiple":
        return "Mixed currencies"
    if value is None:
        return "—"
    if currency == "Unknown":
        return f"{value:,.2f}"
    return f"{value:,.2f} {currency}"


def process_billing_files(files):
    frames = []
    processed_names = []

    for uploaded_file in files:
        raw_df = pd.read_csv(io.BytesIO(uploaded_file.getvalue()))

        column_lookup = {
            str(column).strip().lower(): column
            for column in raw_df.columns
        }

        if {"provider", "effective_cost"}.issubset(column_lookup):
            normalized_df = raw_df.copy()

            def copy_if_present(source_name, target_name):
                source_column = column_lookup.get(source_name)
                if source_column is not None:
                    normalized_df[target_name] = normalized_df[source_column]

            copy_if_present("provider", "DetectedProvider")
            copy_if_present("effective_cost", "EffectiveCost")
            copy_if_present("service_name", "ServiceName")
            copy_if_present("currency", "BillingCurrency")
            copy_if_present("billing_period_start", "ChargePeriodStart")
            copy_if_present("resource_type", "ResourceType")
            copy_if_present("resource_id", "ResourceId")
            copy_if_present("account_id", "BillingAccountId")
            copy_if_present("region", "RegionId")
            copy_if_present("usage_amount", "UsageQuantity")
            copy_if_present("usage_unit", "UsageUnit")

            normalized_df["DetectedProvider"] = (
                normalized_df["DetectedProvider"]
                .astype(str).str.strip().str.upper()
            )

            invalid_providers = sorted(
                set(normalized_df["DetectedProvider"].dropna())
                - {"AWS", "AZURE"}
            )

            if invalid_providers:
                raise ValueError(
                    "Unsupported provider value(s): "
                    + ", ".join(invalid_providers)
                    + ". The provider column must contain AWS or Azure."
                )

            normalized_df["EffectiveCost"] = pd.to_numeric(
                normalized_df["EffectiveCost"],
                errors="coerce"
            )

            if "BillingCurrency" in normalized_df.columns:
                normalized_df["BillingCurrency"] = (
                    normalized_df["BillingCurrency"].astype(str).str.upper()
                )

            if "ChargePeriodStart" in normalized_df.columns:
                normalized_df["ChargePeriodStart"] = pd.to_datetime(
                    normalized_df["ChargePeriodStart"],
                    errors="coerce"
                )

        else:
            provider = detect_provider(raw_df.columns)
            ingestor = get_ingestor(provider)

            result = ingestor.ingest_dataframe(
                raw_df,
                source_path=uploaded_file.name
            )

            focus_table = normalize_to_focus(result)
            normalized_df = focus_table.to_pandas()
            normalized_df["DetectedProvider"] = str(provider).upper()

        normalized_df["SourceFile"] = uploaded_file.name
        frames.append(normalized_df)
        processed_names.append(uploaded_file.name)

    if not frames:
        raise ValueError("No billing records were found in the uploaded files.")

    combined_df = pd.concat(frames, ignore_index=True)

    if "EffectiveCost" not in combined_df.columns:
        raise ValueError("Billing data does not contain an EffectiveCost column.")

    combined_df["EffectiveCost"] = pd.to_numeric(
        combined_df["EffectiveCost"],
        errors="coerce"
    )

    combined_df = combined_df.dropna(subset=["EffectiveCost"])

    if combined_df.empty:
        raise ValueError("No numeric billing costs were found in the uploaded files.")

    anomalies = detect_anomalies(
        combined_df,
        cost_column="EffectiveCost"
    )

    return combined_df, anomalies, processed_names


def get_currency(data):
    if data is None or data.empty or "BillingCurrency" not in data.columns:
        return "Unknown"

    values = (
        data["BillingCurrency"]
        .dropna()
        .astype(str)
        .str.upper()
        .unique()
    )

    if len(values) == 0:
        return "Unknown"

    return values[0] if len(values) == 1 else "Multiple"
def safe_total(data):
    
    if data is None or data.empty or "EffectiveCost" not in data.columns:
        return 0.0

    if get_currency(data) == "Multiple":
        return None

    return float(
        pd.to_numeric(data["EffectiveCost"], errors="coerce")
        .fillna(0)
        .sum()
    )
def generate_pdf_report(data, currency, anomaly_data=None):
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    elements = []

    # Report title
    elements.append(
        Paragraph(
            "FinOpsFlow - Cloud Billing Report",
            styles["Title"]
        )
    )
    elements.append(Spacer(1, 15))

    # Billing summary
    total = safe_total(data)

    total_text = (
        "Mixed currencies"
        if total is None
        else money_label(total, currency)
    )

    elements.append(
        Paragraph(
            f"<b>Total Cloud Spend:</b> {total_text}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"<b>Billing Records:</b> {len(data)}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 15))

    # Billing records table
    elements.append(
        Paragraph("Billing Summary", styles["Heading2"])
    )

    columns = [
        col for col in [
            "DetectedProvider",
            "ServiceName",
            "EffectiveCost",
            "BillingCurrency"
        ]
        if col in data.columns
    ]

    if columns:
        table_data = [columns]

        for _, row in data[columns].head(25).iterrows():
            table_data.append([
                str(row[col])[:45]
                for col in columns
            ])

        table = Table(table_data, repeatRows=1)

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123d30")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))

        elements.append(table)

    elements.append(Spacer(1, 15))

    # Anomaly summary
    anomaly_count = (
        len(anomaly_data)
        if anomaly_data is not None
        else 0
    )

    elements.append(
        Paragraph(
            f"<b>Anomalies Detected:</b> {anomaly_count}",
            styles["Normal"]
        )
    )

    doc.build(elements)

    buffer.seek(0)

    return buffer.getvalue()
def section_title(title, subtitle):
    st.markdown(
        f'<div class="section-heading">{title}</div>'
        f'<div class="section-subtitle">{subtitle}</div>',
        unsafe_allow_html=True
    )


def show_empty(message="Upload an AWS or Azure billing CSV from the sidebar to see live insights."):
    st.markdown(
        f'<div class="empty-panel">{message}</div>',
        unsafe_allow_html=True
    )


# --------------------------------------------------
# SIDEBAR: BRAND, BILLING UPLOAD AND NAVIGATION
# --------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand-wrap">
            <div class="sidebar-brand">◉ FinOpsFlow</div>
            <div class="sidebar-sub">CLOUD COST INTELLIGENCE</div>
        </div>
        <div style="height: 0px;"></div>
        """,
        unsafe_allow_html=True
    )
    st.markdown("---")
    st.markdown("### Upload billing data")

    uploaded_files = st.file_uploader(
        "Drop AWS or Azure CSV files here",
        type=["csv"],
        accept_multiple_files=True,
        help="You can upload one or more AWS or Azure billing CSV files",
        key="sidebar_billing_uploader"
    )

    st.caption("Supported formats: CSV · AWS · Azure")

    detection_scope = st.selectbox(
        "Anomaly detection scope",
        ["Overall", "Provider-wise", "Service-wise", "Resource-wise"],
        key="anomaly_detection_scope"
    )
    if st.session_state.get("focus_df") is not None:
        st.success(
            f"{len(st.session_state.get('processed_names', []))} file(s) loaded"
        )

    st.caption("WORKSPACE")

    page = st.radio(
        "NAVIGATION",
        [
            "Overview",
            "Cost Analytics",
            "Anomaly Monitoring",
            "Billing Data",
            "Reports"
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")

    st.markdown(
        '<div class="sidebar-status">'
        '<strong>● SYSTEM READY</strong>'
        '<div>Your cloud cost workspace is ready for analysis.</div>'
        '</div>',
        unsafe_allow_html=True
    )


# --------------------------------------------------
# TOP HEADER AND HERO
# --------------------------------------------------
st.markdown(
    '<div class="topline">'
    '<span>CLOUD MANAGEMENT / DASHBOARD</span>'
    '<span>FINOPSFLOW WORKSPACE</span>'
    '</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="hero-banner">'
    '<div class="hero-kicker">● FINOPSFLOW CLOUD INTELLIGENCE</div>'
    '<h1>Know your cloud.<br><span>Control your costs.</span></h1>'
    '<p>A unified workspace to monitor cloud expenditure, compare providers and detect unusual spending.</p>'
    '<div class="hero-tags">'
    '<span>✓ AWS + AZURE READY</span>'
    '<span>✓ COST ANALYTICS</span>'
    '<span>✓ ANOMALY DETECTION</span>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)


# --------------------------------------------------
# INGEST UPLOADED FILES ONCE PER FILE SET
# --------------------------------------------------

if uploaded_files:
    file_bytes = [file.getvalue() for file in uploaded_files]

    signature_source = "".join(
        file.name + hashlib.md5(content).hexdigest()
        for file, content in zip(uploaded_files, file_bytes)
    )

    signature = hashlib.md5(
        signature_source.encode("utf-8")
    ).hexdigest()

    if st.session_state.get("file_signature") != signature:
        try:
            with st.spinner("Processing and normalizing billing data..."):
                focus_df, anomalies, processed_names = process_billing_files(
                    uploaded_files
                )

                inserted_count = insert_cost_data(
                    focus_df,
                    batch_signature=signature,
                    source_files=processed_names
                )

                st.session_state["focus_df"] = focus_df
                st.session_state["anomalies"] = anomalies
                st.session_state["processed_names"] = processed_names
                st.session_state["file_signature"] = signature

            st.sidebar.success(
                f"Billing data processed successfully. "
                f"{inserted_count} new records saved to DuckDB."
            )

        except Exception as error:
            st.error(f"Unable to process billing data: {error}")
            st.stop()


# --------------------------------------------------
# LOAD SESSION DATA AND DERIVED METRICS
# --------------------------------------------------
focus_df = st.session_state.get("focus_df")
anomalies = st.session_state.get("anomalies")
processed_names = st.session_state.get("processed_names", [])
if focus_df is not None and not focus_df.empty:
    scope_columns = {
        "Overall": None,
        "Provider-wise": "DetectedProvider",
        "Service-wise": "ServiceName",
        "Resource-wise": "ResourceId",
    }

    selected_column = scope_columns[detection_scope]

    if selected_column is None:
        anomalies = detect_anomalies(
            focus_df,
            cost_column="EffectiveCost"
        )
    elif selected_column not in focus_df.columns:
        anomalies = pd.DataFrame()
    else:
        anomalies = detect_grouped_anomalies(
            focus_df,
            cost_column="EffectiveCost",
            group_columns=(selected_column,)
        )

    st.session_state["anomalies"] = anomalies
has_data = focus_df is not None and not focus_df.empty

currency = get_currency(focus_df)
total_cost = safe_total(focus_df)
record_count = len(focus_df) if has_data else 0
anomaly_count = len(anomalies) if anomalies is not None else 0


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------
if page == "Overview":

    section_title(
        "Overview",
        "Your cloud spend, clearly in view."
    )

    if has_data:
        if currency == "Multiple":
            st.warning(
                "Multiple currencies detected. Totals are shown as source amounts "
                "and are not converted."
            )

        provider_count = (
            focus_df["DetectedProvider"].nunique()
            if "DetectedProvider" in focus_df.columns
            else 0
        )

        st.caption(
            f"Loaded {len(processed_names)} file(s) | "
            f"{provider_count} provider(s) · Currency: {currency}"
        )

    else:
        provider_count = 0
        st.info(
            "Upload one or more AWS or Azure billing CSV files using "
            "the uploader in the left sidebar. The dashboard will populate "
            "with your actual billing data."
        )

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Total cloud spend",
        money_label(total_cost, currency) if has_data else "—"
    )

    k2.metric(
        "Billing records",
        f"{record_count:,}" if has_data else "—"
    )

    k3.metric(
        "Anomalies detected",
        f"{anomaly_count:02d}" if has_data else "—"
    )

    k4.metric(
        "Cloud providers",
        str(provider_count) if has_data else "—"
    )

    left, right = st.columns([1.55, 1])

    with left:
        section_title(
            "Cloud spending trend",
            "Monthly effective cost across all uploaded providers."
        )

        if has_data and "ChargePeriodStart" in focus_df.columns:
            trend_df = focus_df.copy()

            trend_df["ChargePeriodStart"] = pd.to_datetime(
                trend_df["ChargePeriodStart"],
                errors="coerce"
            )

            trend_df = trend_df.dropna(subset=["ChargePeriodStart"])

            if not trend_df.empty:
                trend_df["Month"] = (
                    trend_df["ChargePeriodStart"]
                    .dt.to_period("M")
                    .astype(str)
                )

                monthly = (
                    trend_df.groupby("Month", as_index=False)["EffectiveCost"]
                    .sum()
                )

                fig = px.bar(
                    monthly,
                    x="Month",
                    y="EffectiveCost",
                    title="Monthly effective cost",
                    color_discrete_sequence=["#b8f2dc"]
                )

                if len(monthly):
                    fig.update_traces(marker_line_width=0)
                    fig.update_traces(
                        marker_color=(
                            ["#b8f2dc"] * max(0, len(monthly) - 1)
                            + ["#079b70"]
                        )
                    )

                st.plotly_chart(
                    make_chart_theme(fig, 285),
                    use_container_width=True
                )

            else:
                show_empty(
                    "No valid billing dates are available in the uploaded records."
                )

        else:
            show_empty(
                "Monthly spending trend will appear here after billing data is uploaded."
            )

    with right:
        section_title(
            "Spend by provider",
            "Cost distribution across detected cloud platforms."
        )

        if has_data and "DetectedProvider" in focus_df.columns:
            provider_costs = (
                focus_df.groupby("DetectedProvider", as_index=False)["EffectiveCost"]
                .sum()
            )

            fig = px.pie(
                provider_costs,
                names="DetectedProvider",
                values="EffectiveCost",
                hole=0.62,
                color_discrete_sequence=["#079b70", "#4388e8", "#f0a329"]
            )

            fig.update_traces(
                textposition="inside",
                textinfo="percent+label",
                marker=dict(line=dict(color="white", width=3))
            )

            st.plotly_chart(
                make_chart_theme(fig, 285),
                use_container_width=True
            )

        else:
            show_empty(
                "Provider distribution will appear after billing data is uploaded."
            )

    lower_left, lower_right = st.columns([1.25, 1])

    with lower_left:
        section_title(
            "Cost intelligence",
            "Explore the highest-cost services in your billing data."
        )

        if has_data and "ServiceName" in focus_df.columns:
            service_costs = (
                focus_df.groupby("ServiceName", as_index=False)["EffectiveCost"]
                .sum()
                .sort_values("EffectiveCost", ascending=False)
                .head(5)
            )

            if not service_costs.empty:
                st.dataframe(
                    service_costs.rename(
                        columns={
                            "ServiceName": "Service",
                            "EffectiveCost": f"Cost ({currency})"
                        }
                    ),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                show_empty("No service-level cost data is available.")

        else:
            show_empty("Top services and cost insights will appear after upload.")

    with lower_right:
        section_title(
            "Anomaly monitoring",
            "Recent unusual spending signals."
        )

        if has_data and anomalies is not None and not anomalies.empty:
            preview = anomalies.head(3)

            for idx, (_, row) in enumerate(preview.iterrows()):
                name = str(
                    row.get(
                        "ServiceName",
                        row.get(
                            "ResourceName",
                            row.get(
                                "DetectedProvider",
                                f"Billing record {idx + 1}"
                            )
                        )
                    )
                )

                amount = row.get("EffectiveCost", None)

                amount_text = (
                    money_label(float(amount), currency)
                    if pd.notna(amount)
                    else "Amount unavailable"
                )

                st.markdown(
                    f'<div class="insight-row">'
                    f'<div>'
                    f'<div class="insight-name">{name}</div>'
                    f'<div class="insight-detail">Unusual spend · {amount_text}</div>'
                    f'</div>'
                    f'<span class="severity severity-high">REVIEW</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )

            st.caption(
                f"{anomaly_count} unusual record(s) detected in total."
            )

        elif has_data:
            st.success(
                "No unusual spending detected in the uploaded records."
            )

        else:
            show_empty(
                "Anomaly alerts will appear here after billing data is uploaded."
            )


# --------------------------------------------------
# COST ANALYTICS
# --------------------------------------------------
elif page == "Cost Analytics":

    section_title(
        "Cost Analytics",
        "Explore provider, service and monthly spending patterns."
    )

    if not has_data:
        show_empty()

    else:
        if currency == "Multiple":
            st.warning(
                "Multiple currencies detected. Charts show source amounts "
                "without currency conversion."
            )

        c1, c2 = st.columns(2)

        with c1:
            if "ServiceName" in focus_df.columns:
                service_costs = (
                    focus_df.groupby("ServiceName", as_index=False)["EffectiveCost"]
                    .sum()
                    .sort_values("EffectiveCost", ascending=False)
                    .head(10)
                )

                fig = px.bar(
                    service_costs,
                    x="EffectiveCost",
                    y="ServiceName",
                    orientation="h",
                    title="Top 10 services by cost",
                    color_discrete_sequence=["#079b70"]
                )

                fig.update_layout(
                    yaxis={"categoryorder": "total ascending"}
                )

                st.plotly_chart(
                    make_chart_theme(fig, 340),
                    use_container_width=True
                )

            else:
                st.info(
                    "ServiceName is not available in the normalized data."
                )

        with c2:
            if "DetectedProvider" in focus_df.columns:
                provider_costs = (
                    focus_df.groupby("DetectedProvider", as_index=False)["EffectiveCost"]
                    .sum()
                )

                fig = px.pie(
                    provider_costs,
                    names="DetectedProvider",
                    values="EffectiveCost",
                    hole=0.58,
                    title="Provider cost distribution",
                    color_discrete_sequence=["#079b70", "#4388e8"]
                )

                st.plotly_chart(
                    make_chart_theme(fig, 340),
                    use_container_width=True
                )

            else:
                st.info("Provider labels are not available.")

        if "ChargePeriodStart" in focus_df.columns:
            monthly_df = focus_df.copy()

            monthly_df["ChargePeriodStart"] = pd.to_datetime(
                monthly_df["ChargePeriodStart"],
                errors="coerce"
            )

            monthly_df = monthly_df.dropna(
                subset=["ChargePeriodStart"]
            )

            if not monthly_df.empty:
                monthly_df["Month"] = (
                    monthly_df["ChargePeriodStart"]
                    .dt.to_period("M")
                    .astype(str)
                )

                monthly_costs = (
                    monthly_df.groupby(
                        ["Month", "DetectedProvider"],
                        as_index=False
                    )["EffectiveCost"]
                    .sum()
                )

                fig = px.line(
                    monthly_costs,
                    x="Month",
                    y="EffectiveCost",
                    color="DetectedProvider",
                    markers=True,
                    title="Monthly effective cost",
                    color_discrete_sequence=["#079b70", "#4388e8"]
                )

                st.plotly_chart(
                    make_chart_theme(fig, 330),
                    use_container_width=True
                )

            else:
                st.info("No valid billing dates are available.")

        else:
            st.info(
                "Monthly trend is unavailable because ChargePeriodStart is missing."
            )


# --------------------------------------------------
# ANOMALY MONITORING
# --------------------------------------------------
elif page == "Anomaly Monitoring":

    section_title(
        "Anomaly Monitoring",
        "Identify unusual cloud spending and investigate potential cost spikes."
    )

    if not has_data:
        show_empty()
    elif anomalies is None or anomalies.empty:
        if detection_scope != "Overall":
            st.info(
                f"No anomalies detected for {detection_scope}. "
                "Some groups may have fewer than 4 positive-cost records. "
                "Upload more billing records for more reliable detection."
            )
        else:
            st.success(
                "No unusual spending detected in the uploaded records."
            )

    else:
        st.warning(
            f"{anomaly_count} unusual spending record(s) detected."
        )

        if "anomaly_reason" in anomalies.columns:
            reason_counts = anomalies["anomaly_reason"].value_counts()

            cols = st.columns(
                max(1, min(4, len(reason_counts)))
            )

            for col, (reason, count) in zip(
                cols,
                reason_counts.items()
            ):
                with col:
                    st.metric(str(reason), f"{count:,}")

        st.markdown("#### Unusual spending records")

        st.dataframe(
            anomalies,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download anomaly report",
            data=anomalies.to_csv(index=False).encode("utf-8"),
            file_name="finopsflow_anomaly_report.csv",
            mime="text/csv"
        )


# --------------------------------------------------
# BILLING DATA
# --------------------------------------------------
elif page == "Billing Data":

    section_title(
        "Billing Data",
        "Review uploaded files and normalized FOCUS records."
    )

    if not has_data:
        show_empty()

    else:
        st.markdown("#### Uploaded files")

        for name in processed_names:
            st.write(f"📄 {name}")

        st.caption(
            f"{record_count:,} normalized billing records · Currency: {currency}"
        )

        st.dataframe(
            focus_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download normalized FOCUS CSV",
            data=focus_df.to_csv(index=False).encode("utf-8"),
            file_name="finopsflow_focus_data.csv",
            mime="text/csv"
        )


# --------------------------------------------------
# REPORTS
# --------------------------------------------------
elif page == "Reports":

    section_title(
        "Reports",
        "Export normalized billing data and anomaly findings."
    )

    if not has_data:
        show_empty()

    else:
        st.metric(
            "Records available for export",
            f"{record_count:,}"
        )

        st.download_button(
            "Download billing report (CSV)",
            data=focus_df.to_csv(index=False).encode("utf-8"),
            file_name="finopsflow_billing_report.csv",
            mime="text/csv",
            use_container_width=True
        )
        pdf_data = generate_pdf_report(
            focus_df,
            currency,
            anomalies
        )

        st.download_button(
            "Download billing report (PDF)",
            data=pdf_data,
            file_name="finopsflow_billing_report.pdf",
            mime="application/pdf",
            use_container_width=True
        )

        if anomalies is not None and not anomalies.empty:
            st.download_button(
                "Download anomaly report (CSV)",
                data=anomalies.to_csv(index=False).encode("utf-8"),
                file_name="finopsflow_anomaly_report.csv",
                mime="text/csv",
                use_container_width=True
            )

        else:
            st.info(
                "No anomaly records are available to export."
            )
