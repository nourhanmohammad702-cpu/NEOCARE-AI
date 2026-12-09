
import os
import html
from io import BytesIO
from datetime import datetime

import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv

load_dotenv()

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="NEOCARE AI",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# 2. SESSION STATE
# =====================================================

defaults = {
    "logged_in": False,
    "email": "",
    "profile": {},
    "measurements": {},
    "chat_history": [],
    "language": "English",
    "alerts": [],
    "read_alerts": [],
    "device": {
        "name": "NEOCARE Demo Monitor",
        "device_type": "Health Monitor",
        "device_id": "NEO-DEMO-001",
        "connection": "Not Connected",
        "battery": 100,
        "notes": ""
    },
    "device_logs": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =====================================================
# 3. CUSTOM DESIGN
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #10182D;
    color: #FFFFFF;
}

[data-testid="stSidebar"] {
    background-color: #111D34;
    border-right: 1px solid #344767;
}

[data-testid="stSidebar"] * {
    color: #FFFFFF;
}

h1, h2, h3, h4, p, label {
    color: #FFFFFF;
}

.hero {
    background: linear-gradient(120deg, #253D66, #493B70);
    padding: 30px;
    border-radius: 18px;
    border: 1px solid #45577E;
    margin-bottom: 25px;
}

.metric-card {
    background: #202E49;
    border: 1px solid #354B6B;
    padding: 22px;
    border-radius: 15px;
    text-align: center;
    min-height: 110px;
}

.metric-label {
    color: #CBD5E1;
    font-size: 14px;
}

.metric-value {
    color: #5EEAD4;
    font-size: 28px;
    font-weight: bold;
}

.section-card {
    background: #202E49;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #354B6B;
}

.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
input,
textarea {
    color: #172033 !important;
    background-color: #F8FAFC !important;
    -webkit-text-fill-color: #172033 !important;
    border-radius: 8px !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #64748B !important;
    -webkit-text-fill-color: #64748B !important;
}

[data-baseweb="select"] {
    background-color: #F8FAFC !important;
    border-radius: 8px !important;
}

[data-baseweb="select"] * {
    color: #172033 !important;
}

[role="listbox"],
[role="option"] {
    background-color: #FFFFFF !important;
    color: #172033 !important;
}

.stButton button {
    background-color: #6658D3;
    color: white !important;
    border: none;
    border-radius: 10px;
    min-height: 42px;
}

.stButton button:hover {
    background-color: #8275EC;
    color: white !important;
}

.stDownloadButton button {
    background-color: #168E83;
    color: white !important;
    border-radius: 10px;
    min-height: 42px;
}

div[data-testid="stMetric"] {
    background: #202E49;
    padding: 15px;
    border-radius: 12px;
}

hr {
    border-color: #354B6B;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 4. HELPER FUNCTIONS
# =====================================================

def metric_card(label, value):

    st.markdown(
        f'<div class="metric-card">'
        f'<div class="metric-label">{html.escape(str(label))}</div>'
        f'<div class="metric-value">{html.escape(str(value))}</div>'
        f'</div>',
        unsafe_allow_html=True
    )


# FIXED TABLE FUNCTION
def show_table(data):

    if not data:
        st.info("No information available yet.")
        return

    rows = []

    for key, value in data.items():

        rows.append({
            "Field": str(key).replace("_", " ").title(),
            "Information": str(value)
        })

    table_data = pd.DataFrame(rows)

    st.dataframe(
        table_data,
        use_container_width=True,
        hide_index=True
    )


def generate_alerts(measurements):

    alerts = []

    if not measurements:
        return alerts

    heart_rate = measurements.get("heart_rate")
    temperature = measurements.get("temperature")

    # General software review prompts only.
    # These are not medical diagnostic thresholds.

    if heart_rate is not None and heart_rate > 0:

        if heart_rate < 50 or heart_rate > 120:

            alerts.append({
                "id": "heart_rate_review",
                "title": "Heart Rate Review",
                "message": (
                    "The entered heart-rate value is outside "
                    "the app's general review range. Recheck "
                    "the measurement and consider professional advice."
                ),
                "type": "Review"
            })

    if temperature is not None and temperature > 0:

        if temperature < 35 or temperature >= 38:

            alerts.append({
                "id": "temperature_review",
                "title": "Temperature Review",
                "message": (
                    "The entered temperature may need a recheck. "
                    "Consider the measurement method and how you feel."
                ),
                "type": "Review"
            })

    if not alerts:

        alerts.append({
            "id": "record_saved",
            "title": "Health Record Saved",
            "message": (
                "Your latest measurements are saved. "
                "No automatic review prompt was generated."
            ),
            "type": "Information"
        })

    return alerts


def add_device_log(action):

    st.session_state.device_logs.insert(0, {
        "action": action,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

    st.session_state.device_logs = (
        st.session_state.device_logs[:20]
    )


# =====================================================
# 5. PDF REPORT
# =====================================================

def make_pdf():

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import (
        getSampleStyleSheet,
        ParagraphStyle
    )
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )

    output = BytesIO()

    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "NeoTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#273B62"),
        alignment=TA_CENTER,
        spaceAfter=20
    )

    heading_style = ParagraphStyle(
        "NeoHeading",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#168E83"),
        spaceBefore=15,
        spaceAfter=10
    )

    story = [
        Paragraph("NEOCARE AI - HEALTH REPORT", title_style),
        Paragraph(
            "Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M"),
            styles["Normal"]
        ),
        Spacer(1, 20)
    ]

    story.append(Paragraph("Patient Profile", heading_style))

    profile_rows = [["Field", "Information"]]

    for key, value in st.session_state.profile.items():
        profile_rows.append([
            str(key).title(),
            str(value)
        ])

    if len(profile_rows) == 1:
        profile_rows.append(["Status", "No profile information"])

    profile_table = Table(
        profile_rows,
        colWidths=[150, 350],
        repeatRows=1
    )

    profile_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F1")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
        ("GRID", (0, 0), (-1, -1), 0.7, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    story.append(profile_table)
    story.append(Spacer(1, 20))

    story.append(Paragraph("Health Measurements", heading_style))

    measurement_rows = [["Measurement", "Value"]]

    for key, value in st.session_state.measurements.items():

        measurement_rows.append([
            str(key).replace("_", " ").title(),
            str(value)
        ])

    if len(measurement_rows) == 1:
        measurement_rows.append([
            "Status",
            "No measurements available"
        ])

    measurement_table = Table(
        measurement_rows,
        colWidths=[150, 350],
        repeatRows=1
    )

    measurement_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F1")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
        ("GRID", (0, 0), (-1, -1), 0.7, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    story.append(measurement_table)
    story.append(Spacer(1, 20))

    story.append(Paragraph(
        "Informational report only. This report is not a medical "
        "diagnosis and does not replace professional healthcare.",
        styles["Normal"]
    ))

    doc.build(story)

    return output.getvalue()


# =====================================================
# 6. EXCEL REPORT
# =====================================================

def make_excel():

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()

    ws = wb.active
    ws.title = "Patient Profile"

    ws.append(["NEOCARE AI - PATIENT REPORT"])
    ws.append(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M")])
    ws.append([])
    ws.append(["Field", "Information"])

    for key, value in st.session_state.profile.items():
        ws.append([key.title(), value])

    if not st.session_state.profile:
        ws.append(["Status", "No profile information"])

    ws2 = wb.create_sheet("Health Measurements")

    ws2.append(["NEOCARE AI - HEALTH MEASUREMENTS"])
    ws2.append(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M")])
    ws2.append([])
    ws2.append(["Measurement", "Value"])

    for key, value in st.session_state.measurements.items():
        ws2.append([key.replace("_", " ").title(), value])

    if not st.session_state.measurements:
        ws2.append(["Status", "No measurements available"])

    for sheet in [ws, ws2]:

        sheet.freeze_panes = "A4"

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF", size=16)
            cell.fill = PatternFill("solid", fgColor="273B62")

        for cell in sheet[4]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="168E83")

        for row in sheet.iter_rows():

            for cell in row:

                cell.alignment = Alignment(
                    vertical="center",
                    wrap_text=True
                )

                if cell.row > 4:
                    cell.font = Font(color="000000")

        for column in sheet.columns:

            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )

            sheet.column_dimensions[
                get_column_letter(column[0].column)
            ].width = min(max(max_length + 5, 18), 45)

    output = BytesIO()
    wb.save(output)

    return output.getvalue()


# =====================================================
# 7. LOGIN PAGE
# =====================================================

if not st.session_state.logged_in:

    left, center, right = st.columns([1, 1.2, 1])

    with center:

        st.markdown(
            '<div class="hero">'
            '<h1 style="text-align:center">💠 NEOCARE AI</h1>'
            '<p style="text-align:center">'
            'Smart Healthcare Management System'
            '</p>'
            '</div>',
            unsafe_allow_html=True
        )

        st.subheader("Welcome Back")

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login = st.form_submit_button(
                "LOGIN",
                use_container_width=True
            )

        if login:

            if email.strip() and password.strip():

                st.session_state.logged_in = True
                st.session_state.email = email.strip()

                st.rerun()

            else:
                st.error("Please enter your email and password.")

        st.caption(
            "Demo login only. Real account authentication "
            "has not been configured."
        )

    st.stop()


# =====================================================
# 8. SIDEBAR
# =====================================================

st.sidebar.markdown("# 💠 NEOCARE AI")
st.sidebar.caption("SMART HEALTHCARE PLATFORM")
st.sidebar.divider()

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "Patient Profile",
        "Health Analysis",
        "Smart Alerts",
        "AI Assistant",
        "Reports",
        "Device Information",
        "Settings"
    ]
)

st.sidebar.divider()
st.sidebar.write("👤 " + st.session_state.email)

if st.sidebar.button("Logout", use_container_width=True):

    st.session_state.logged_in = False
    st.session_state.chat_history = []

    st.rerun()

st.sidebar.divider()
st.sidebar.caption("NEOCARE AI | Smart Healthcare")
st.sidebar.caption("Designed with Python & Streamlit")


# =====================================================
# 9. DASHBOARD
# =====================================================

if page == "Dashboard":

    st.markdown(
        '<div class="hero">'
        '<h1>Welcome to NEOCARE AI 💠</h1>'
        '<p>Your Smart Healthcare Management Dashboard</p>'
        '</div>',
        unsafe_allow_html=True
    )

    profile = st.session_state.profile
    measurements = st.session_state.measurements

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "Patient Profile",
            "Saved" if profile else "Pending"
        )

    with c2:
        metric_card(
            "Health Records",
            str(1 if measurements else 0)
        )

    with c3:
        metric_card("AI Assistant", "Ready")

    with c4:
        metric_card("System Status", "Active")

    st.write("")
    st.subheader("📊 Healthcare Overview")

    if measurements:

        chart_data = pd.DataFrame({
            "Measurement": ["Weight", "Height", "Heart Rate"],
            "Value": [
                measurements.get("weight", 0),
                measurements.get("height", 0),
                measurements.get("heart_rate", 0)
            ]
        })

        fig = px.bar(
            chart_data,
            x="Measurement",
            y="Value",
            color="Measurement",
            title="Latest Entered Measurements"
        )

    else:

        chart_data = pd.DataFrame({
            "Month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
            "Records": [5, 12, 9, 18, 22, 28]
        })

        fig = px.area(
            chart_data,
            x="Month",
            y="Records",
            markers=True,
            title="Sample Healthcare Records"
        )

    fig.update_layout(
        paper_bgcolor="#202E49",
        plot_bgcolor="#202E49",
        font_color="white",
        title_font_color="#5EEAD4"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("⚡ Quick Information")

    st.info(
        "Use the sidebar to access patient information, "
        "health analysis, reports and the AI assistant."
    )


# =====================================================
# 10. PATIENT PROFILE
# =====================================================

elif page == "Patient Profile":

    st.title("👤 Patient Profile")
    st.write("Enter and manage profile information.")

    old = st.session_state.profile

    with st.form("profile_form"):

        name = st.text_input(
            "Full Name",
            value=old.get("name", "")
        )

        age = st.number_input(
            "Age",
            min_value=0,
            max_value=120,
            value=int(old.get("age", 18))
        )

        gender_options = ["Male", "Female", "Other"]
        old_gender = old.get("gender", "Male")

        gender = st.selectbox(
            "Gender",
            gender_options,
            index=gender_options.index(old_gender)
        )

        phone = st.text_input(
            "Phone Number",
            value=old.get("phone", "")
        )

        email = st.text_input(
            "Email",
            value=old.get("email", st.session_state.email)
        )

        save = st.form_submit_button(
            "Save Profile",
            use_container_width=True
        )

    if save:

        st.session_state.profile = {
            "name": name,
            "age": age,
            "gender": gender,
            "phone": phone,
            "email": email
        }

        st.success("Profile saved successfully!")

    st.subheader("Saved Information")
    show_table(st.session_state.profile)


# =====================================================
# 11. HEALTH ANALYSIS
# =====================================================

elif page == "Health Analysis":

    st.title("📊 Health Analysis")

    st.write(
        "Enter health measurements for informational analysis."
    )

    old = st.session_state.measurements

    with st.form("health_form"):

        col1, col2 = st.columns(2)

        with col1:

            weight = st.number_input(
                "Weight (kg)",
                min_value=0.0,
                max_value=500.0,
                value=float(old.get("weight", 60.0))
            )

            height = st.number_input(
                "Height (cm)",
                min_value=0.0,
                max_value=300.0,
                value=float(old.get("height", 165.0))
            )

        with col2:

            heart_rate = st.number_input(
                "Heart Rate",
                min_value=0,
                max_value=300,
                value=int(old.get("heart_rate", 75))
            )

            temperature = st.number_input(
                "Temperature (°C)",
                min_value=0.0,
                max_value=50.0,
                value=float(old.get("temperature", 37.0))
            )

        analyze = st.form_submit_button(
            "Analyze Data",
            use_container_width=True
        )

    if analyze:

        if weight <= 0 or height <= 0:

            st.error("Please enter valid weight and height.")

        else:

            bmi = round(
                weight / ((height / 100) ** 2),
                2
            )

            st.session_state.measurements = {
                "weight": weight,
                "height": height,
                "heart_rate": heart_rate,
                "temperature": temperature,
                "bmi": bmi
            }

            st.success("Measurements saved successfully!")

    if st.session_state.measurements:

        data = st.session_state.measurements

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric("BMI", data["bmi"])

        with c2:
            st.metric("Heart Rate", data["heart_rate"])

        with c3:
            st.metric("Temperature", data["temperature"])

        st.info(
            "These measurements are informational only. "
            "They are not a medical diagnosis. BMI interpretation "
            "also depends on age and other factors."
        )


# =====================================================
# 12. SMART ALERTS
# =====================================================

elif page == "Smart Alerts":

    st.title("🔔 Smart Alerts")

    st.markdown(
        '<div class="hero">'
        '<h2>Health Alert Center</h2>'
        '<p>Review reminders generated from your saved measurements.</p>'
        '</div>',
        unsafe_allow_html=True
    )

    measurements = st.session_state.measurements

    if not measurements:

        st.warning(
            "No health measurements are saved yet. "
            "Open Health Analysis and save your measurements first."
        )

    else:

        alerts = generate_alerts(measurements)
        st.session_state.alerts = alerts

        total_alerts = len(alerts)

        unread_alerts = [
            a for a in alerts
            if a["id"] not in st.session_state.read_alerts
        ]

        col1, col2, col3 = st.columns(3)

        with col1:
            metric_card("Total Alerts", total_alerts)

        with col2:
            metric_card("Unread Alerts", len(unread_alerts))

        with col3:
            metric_card(
                "Last Updated",
                datetime.now().strftime("%H:%M")
            )

        st.divider()
        st.subheader("📋 Latest Measurements")
        show_table(measurements)

        st.divider()
        st.subheader("🔔 Generated Alerts")

        for alert in alerts:

            is_read = (
                alert["id"] in st.session_state.read_alerts
            )

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    st.markdown("### " + alert["title"])
                    st.write(alert["message"])

                    if is_read:
                        st.caption("Status: Read")
                    else:
                        st.caption("Status: Unread")

                with col2:

                    if not is_read:

                        if st.button(
                            "Mark as Read",
                            key="read_" + alert["id"]
                        ):

                            st.session_state.read_alerts.append(
                                alert["id"]
                            )

                            st.rerun()

                    else:
                        st.success("Read")

        st.divider()

        if st.button(
            "Refresh Alerts",
            use_container_width=True
        ):
            st.rerun()

        st.warning(
            "These are general software reminders, not medical "
            "diagnoses or emergency monitoring. If you feel unwell "
            "or are concerned about a reading, contact a qualified "
            "healthcare professional."
        )


# =====================================================
# 13. AI ASSISTANT
# =====================================================

elif page == "AI Assistant":

    st.title("🤖 NEOCARE AI Assistant")

    st.markdown(
        '<div class="hero">'
        '<h2>Smart Healthcare Assistant</h2>'
        '<p>Ask general health and wellness questions.</p>'
        '</div>',
        unsafe_allow_html=True
    )

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:

        st.warning(
            "Groq API key is missing. "
            "Add GROQ_API_KEY to your .env file."
        )

        st.stop()

    try:

        from groq import Groq
        client = Groq(api_key=api_key)

    except Exception as error:

        st.error(f"Groq initialization error: {error}")
        st.stop()

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask NEOCARE AI...")

    if question:

        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        profile = st.session_state.profile
        measurements = st.session_state.measurements

        safe_context = {
            "age": profile.get("age"),
            "measurements": measurements
        }

        system_prompt = f"""
        You are NEOCARE AI, a friendly general health
        information assistant.

        Available non-identifying demo context:
        {safe_context}

        Rules:
        - Answer clearly and simply.
        - Respond in the same language as the user.
        - Explain general health concepts.
        - If asked about recorded measurements, use available
          context and explain its limitations.
        - Do not diagnose diseases.
        - Do not prescribe medicines or treatments.
        - Do not claim to monitor real medical devices.
        - Do not invent patient measurements.
        - Encourage consulting a qualified healthcare professional.
        - For urgent or severe symptoms, advise seeking
          immediate professional or emergency help.
        """

        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        messages.extend(
            st.session_state.chat_history[-12:]
        )

        try:

            with st.chat_message("assistant"):

                with st.spinner("NEOCARE AI is thinking..."):

                    response = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=messages,
                        temperature=0.5,
                        max_tokens=1000
                    )

                    answer = (
                        response.choices[0].message.content
                    )

                    st.markdown(answer)

            st.session_state.chat_history.append({
                "role": "assistant",
                "content": answer
            })

        except Exception as error:

            st.error(f"AI connection error: {error}")

            st.caption(
                "Check your API key, internet connection "
                "and model access."
            )


# =====================================================
# 14. REPORTS
# =====================================================

elif page == "Reports":

    st.title("📑 Health Reports")

    profile = st.session_state.profile
    measurements = st.session_state.measurements

    if not profile and not measurements:

        st.info(
            "Enter profile or health measurements "
            "before generating a report."
        )

    else:

        st.success("Your report is ready.")

        st.subheader("Patient Information")
        show_table(profile)

        st.subheader("Health Measurements")
        show_table(measurements)

        col1, col2 = st.columns(2)

        with col1:

            try:

                pdf_data = make_pdf()

                st.download_button(
                    "📄 Download PDF Report",
                    data=pdf_data,
                    file_name="NEOCARE_Health_Report.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

            except Exception as error:

                st.error(f"PDF generation error: {error}")

        with col2:

            try:

                excel_data = make_excel()

                st.download_button(
                    "📊 Download Excel Report",
                    data=excel_data,
                    file_name="NEOCARE_Health_Report.xlsx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    use_container_width=True
                )

            except Exception as error:

                st.error(f"Excel generation error: {error}")


# =====================================================
# 15. DEVICE INFORMATION
# =====================================================

elif page == "Device Information":

    st.title("📱 Device Information")

    st.markdown(
        '<div class="hero">'
        '<h2>Device Management Center</h2>'
        '<p>Manage device details and review connection status.</p>'
        '</div>',
        unsafe_allow_html=True
    )

    device = st.session_state.device

    col1, col2, col3 = st.columns(3)

    with col1:
        metric_card("Device", device["name"])

    with col2:
        metric_card("Connection", device["connection"])

    with col3:
        metric_card("Battery", str(device["battery"]) + "%")

    st.divider()
    st.subheader("⚙️ Device Settings")

    with st.form("device_settings_form"):

        device_name = st.text_input(
            "Device Name",
            value=device["name"]
        )

        device_types = [
            "Health Monitor",
            "Smart Watch",
            "Heart Rate Monitor",
            "Temperature Sensor",
            "Other"
        ]

        current_type = device["device_type"]

        if current_type not in device_types:
            current_type = "Health Monitor"

        device_type = st.selectbox(
            "Device Type",
            device_types,
            index=device_types.index(current_type)
        )

        device_id = st.text_input(
            "Device ID",
            value=device["device_id"]
        )

        battery = st.slider(
            "Battery Level",
            min_value=0,
            max_value=100,
            value=int(device["battery"])
        )

        notes = st.text_area(
            "Device Notes",
            value=device["notes"],
            placeholder="Write device notes here..."
        )

        save_device = st.form_submit_button(
            "Save Device Information",
            use_container_width=True
        )

    if save_device:

        st.session_state.device.update({
            "name": device_name,
            "device_type": device_type,
            "device_id": device_id,
            "battery": battery,
            "notes": notes
        })

        add_device_log("Device information updated")

        st.success("Device information saved successfully!")
        st.rerun()

    st.divider()
    st.subheader("📡 Connection Management")

    current_connection = st.session_state.device["connection"]

    st.write("Current Status: **" + current_connection + "**")

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "Set Demo Connection",
            use_container_width=True
        ):

            st.session_state.device["connection"] = "Demo Connected"

            add_device_log("Demo connection enabled")

            st.success(
                "Demo connection enabled. "
                "No physical device is connected."
            )

            st.rerun()

    with col2:

        if st.button(
            "Disconnect",
            use_container_width=True
        ):

            st.session_state.device["connection"] = "Not Connected"

            add_device_log("Device disconnected")

            st.info("Device status changed to Not Connected.")

            st.rerun()

    st.info(
        "Important: The connection buttons only change the app's "
        "demo status. They do not connect to Bluetooth, Wi-Fi, "
        "or a physical medical device."
    )

    st.divider()
    st.subheader("🧾 Device Activity Log")

    if st.session_state.device_logs:

        for item in st.session_state.device_logs:

            st.markdown(
                f"- **{item['action']}** — {item['time']}"
            )

    else:
        st.caption("No device activity recorded yet.")

    st.divider()
    st.subheader("Supported Future Integrations")

    st.write("- Heart Rate Monitor")
    st.write("- Temperature Sensor")
    st.write("- Smart Health Wearables")
    st.write("- Bluetooth / Wi-Fi devices")


# =====================================================
# 16. SETTINGS
# =====================================================

elif page == "Settings":

    st.title("⚙️ Settings")

    st.subheader("Account Information")

    st.write("Logged in as: " + st.session_state.email)

    st.divider()
    st.subheader("Language Preference")

    language = st.selectbox(
        "Choose Language",
        ["English", "Arabic"],
        index=(
            0 if st.session_state.language == "English"
            else 1
        )
    )

    if language != st.session_state.language:

        st.session_state.language = language

        st.success(
            "Language preference saved for this session."
        )

    st.divider()
    st.subheader("Data Management")

    if st.button(
        "Clear Health Measurements",
        use_container_width=True
    ):

        st.session_state.measurements = {}
        st.session_state.alerts = []
        st.session_state.read_alerts = []

        st.success("Health measurements cleared.")

    if st.button(
        "Clear AI Conversation",
        use_container_width=True
    ):

        st.session_state.chat_history = []

        st.success("AI conversation cleared.")

    if st.button(
        "Clear Device Activity Log",
        use_container_width=True
    ):

        st.session_state.device_logs = []

        st.success("Device activity log cleared.")

    st.divider()
    st.subheader("About NEOCARE AI")

    st.markdown(
        '<div class="section-card">'
        '<h3>💠 NEOCARE AI</h3>'
        '<p>Smart Healthcare Management Platform</p>'
        '<p>Developed using Python and Streamlit.</p>'
        '<p>AI integration powered by Groq.</p>'
        '<p>Version 1.0</p>'
        '</div>',
        unsafe_allow_html=True
    )


# =====================================================
# 17. FIXED FOOTER
# =====================================================

st.divider()

footer_html = (
    '<div style="text-align:center; padding:15px;">'
    '<h4 style="color:#5EEAD4;">'
    '💠 NEOCARE AI | Smart Healthcare'
    '</h4>'
    '<p style="color:#CBD5E1;">'
    'Designed with Python & Streamlit'
    '</p>'
    '</div>'
)

st.markdown(
    footer_html,
    unsafe_allow_html=True
)
