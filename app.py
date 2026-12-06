"""Streamlit interface for the Sahulat Fraud Detection demo."""

from contextlib import contextmanager
from datetime import date, datetime
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from backend.auth import login as authenticate, register
from backend.db import Payment, Prediction, ServiceRequest, get_session, init_db
from backend.logger import logger
from backend.predict import (
    ALLOWED_CHANNELS,
    ALLOWED_METHODS,
    predict_payment,
)


st.set_page_config(
    page_title="SAHULAT APP",
    page_icon="assets/favicon.png",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Dancing+Script:wght@400;500;600&display=swap');

    html,
    body,
    #root,
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    .stMainBlockContainer {
        background: #fbe6f2 !important;
        background-image: none !important;
    }
    .stApp {
        color: #4a2570;
        font-family: Inter, ui-sans-serif, system-ui, sans-serif;
    }
    [data-testid="stMainBlockContainer"],
    .stMainBlockContainer {
        padding-top: 1rem !important;
    }
    [data-testid="stHeader"] {
        z-index: 0 !important;
        background: #fbe6f2 !important;
        border: 0 !important;
        box-shadow: none !important;
    }
    [data-testid="stToolbar"],
    [data-testid="stDecoration"] {
        background: transparent !important;
        border: 0 !important;
        box-shadow: none !important;
    }
    [data-testid="stAppDeployButton"],
    [data-testid="stDeployButton"],
    .stDeployButton {
        display: none !important;
    }
    [data-testid="stSidebar"],
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarUserContent"] {
        background: linear-gradient(180deg, #f6d9ec 0%, #e9dcf8 100%) !important;
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid #f0cfe6 !important;
        box-shadow: 4px 0 18px rgba(91, 42, 134, 0.08) !important;
    }
    [data-testid="stSidebar"] h1 {
        color: #4a2570 !important;
        font-weight: 700 !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"] {
        padding: 8px 12px;
        border-radius: 12px;
        background: transparent;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        background: #ffffffaa;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        background: #ffffff;
        box-shadow: 0 3px 12px rgba(91, 42, 134, 0.12);
        color: #7c3aed !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) [data-testid="stMarkdownContainer"] {
        color: #7c3aed !important;
    }
    [data-testid="stSidebarCollapsedControl"] button,
    [data-testid="collapsedControl"],
    [data-testid="collapsedControl"] button,
    [data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {
        display: flex !important;
        width: 44px !important;
        height: 44px !important;
        min-width: 44px !important;
        min-height: 44px !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 0 !important;
        border: 1px solid #f0cfe6 !important;
        border-radius: 12px !important;
        background: linear-gradient(135deg, #f6d9ec 0%, #e9dcf8 100%) !important;
        box-shadow: 0 3px 10px rgba(91, 42, 134, 0.16) !important;
        color: #4a2570 !important;
        cursor: pointer !important;
    }
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] {
        position: fixed !important;
        top: 0.5rem !important;
        left: 0.5rem !important;
        z-index: 1001 !important;
    }
    [data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] {
        display: flex !important;
        position: fixed !important;
        top: 0.5rem !important;
        left: 0.5rem !important;
        z-index: 1002 !important;
    }
    [data-testid="stHeader"] button {
        cursor: pointer;
    }
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    .stApp label,
    .stApp [data-testid="stCaptionContainer"],
    .stApp [data-testid="stMarkdownContainer"] {
        color: #4a2570 !important;
    }
    .sahulat-header {
        margin: 0 0 1rem;
        padding: 1.6rem 2rem;
        border-radius: 20px;
        color: #5b2a86;
        background: linear-gradient(120deg, #f9d6e8 0%, #e6d5f7 100%);
        box-shadow: 0 10px 28px rgba(91, 42, 134, 0.09);
        text-align: left;
    }
    .sahulat-quote-strip {
        position: relative;
        z-index: 1;
        display: flex;
        width: 100%;
        height: auto;
        min-height: 44px;
        box-sizing: border-box;
        align-items: center;
        justify-content: center;
        margin: 1rem 0 0.5rem;
        padding: 0.35rem 0.75rem;
        border-radius: 14px;
        background: #fbe6f2;
        color: #7c3aed;
        font-family: "Dancing Script", cursive;
        font-size: 20px;
        line-height: 1.25;
        text-align: center;
        overflow-wrap: anywhere;
    }
    .sahulat-header-title {
        margin: 0;
        color: #4a2570;
        font-size: 2.4rem;
        font-weight: 800;
        line-height: 1.15;
    }
    .sahulat-shield {
        display: inline-block;
        margin-right: 0.25rem;
    }
    .sahulat-header-subtitle {
        margin: 0.45rem 0 0;
        color: #704b91;
        font-size: 1.15rem;
    }
    .sahulat-header-apki {
        margin: 0.4rem 0 0;
        color: #704b91;
        font-size: 1.1rem;
        font-weight: 700;
    }
    .sahulat-header-quote {
        margin: 1rem 0 0;
        color: #766b7d;
        font-size: 1rem;
        font-style: italic;
        text-align: center;
    }
    .sahulat-stepbar {
        --step-progress: 0%;
        position: relative;
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 0;
        margin: 0 0 1.15rem;
        padding: 0.35rem 0 0.8rem;
    }
    .sahulat-stepbar.progress-0 { --step-progress: 0%; }
    .sahulat-stepbar.progress-1 { --step-progress: 25%; }
    .sahulat-stepbar.progress-2 { --step-progress: 50%; }
    .sahulat-stepbar.progress-3 { --step-progress: 75%; }
    .sahulat-stepbar.progress-4 { --step-progress: 100%; }
    .sahulat-stepbar::before {
        position: absolute;
        top: 26px;
        right: 10%;
        left: 10%;
        height: 2px;
        background: linear-gradient(
            90deg,
            #79c58e 0%,
            #79c58e var(--step-progress),
            #eadfea var(--step-progress),
            #eadfea 100%
        );
        content: "";
    }
    .sahulat-step-item {
        display: flex;
        position: relative;
        z-index: 1;
        flex-direction: column;
        min-width: 0;
        align-items: center;
        gap: 0.45rem;
        padding: 0;
        text-align: center;
    }
    .sahulat-step-circle {
        display: inline-flex;
        width: 38px;
        height: 38px;
        flex: 0 0 38px;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        border: 2px solid #e8dfea;
        background: #ffffff;
        font-size: 1rem;
        font-weight: 700;
    }
    .sahulat-step-item.completed .sahulat-step-circle {
        border-color: #41a96b;
        background: #41a96b;
        color: #ffffff;
    }
    .sahulat-step-item.current .sahulat-step-circle {
        border-color: #d6b8ee;
        background: #eadcf7;
        box-shadow: 0 0 0 5px rgba(124, 58, 237, 0.12);
        color: #5b2a86;
    }
    .sahulat-step-item.upcoming .sahulat-step-circle {
        border-color: #d9d2dc;
        background: #fffefe;
    }
    .sahulat-step-item.completed .sahulat-step-label { color: #347b4c; }
    .sahulat-step-item.current .sahulat-step-label {
        color: #5b2a86;
        font-weight: 700;
    }
    .sahulat-step-item.upcoming .sahulat-step-label { color: #817987; }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff !important;
        border: 1px solid #f3e6f5 !important;
        border-radius: 18px;
        box-shadow: 0 8px 26px rgba(91, 42, 134, 0.055);
        padding: 1rem 1.25rem;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.sahulat-header) {
        background: transparent !important;
        border: 0 !important;
        box-shadow: none !important;
        padding: 0 !important;
    }
    [data-testid="stSidebar"] div[data-testid="stVerticalBlockBorderWrapper"] {
        background: transparent !important;
        border: 0 !important;
        box-shadow: none !important;
    }
    .st-key-service-grid [data-testid="stHorizontalBlock"] {
        display: grid !important;
        grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
        gap: 1rem !important;
    }
    .st-key-service-grid [data-testid="stColumn"] {
        width: auto !important;
        max-width: none !important;
        min-width: 0 !important;
        flex: none !important;
    }
    .st-key-service-grid [data-testid="stVerticalBlockBorderWrapper"] {
        display: flex;
        height: 240px;
        min-height: 240px;
        flex-direction: column;
        box-sizing: border-box;
    }
    .st-key-service-grid [data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
        display: flex;
        height: 100%;
        flex-direction: column;
    }
    .service-card-title {
        height: 2.4em;
        min-height: 2.4em;
        margin: 0 0 0.3rem;
        overflow: hidden;
        font-size: 1.5rem;
        font-weight: 650;
        line-height: 1.2;
    }
    .service-card-title-text {
        display: -webkit-box;
        overflow: hidden;
        -webkit-box-orient: vertical;
        -webkit-line-clamp: 2;
    }
    .st-key-service-grid [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stElementContainer"]:last-child {
        margin-top: auto;
    }
    .sahulat-section-number {
        display: flex;
        width: 32px;
        height: 32px;
        align-items: center;
        justify-content: center;
        margin-bottom: 0.35rem;
        border-radius: 50%;
        background: #f9d6e8;
        color: #5b2a86;
        font-weight: 700;
    }
    .sahulat-note {
        padding: 0.9rem 1rem;
        border: 1px solid #f3e2b9;
        border-radius: 12px;
        background: #fffaf0;
        color: #66583b;
    }
    div[data-testid="stAlert"] { border-radius: 12px; }
    div[data-testid="stAlert"]:has([data-testid="stSuccessIcon"]) {
        border: 1px solid #d5efdc;
        background: #f2fbf4;
    }
    div[data-testid="stAlert"]:has([data-testid="stWarningIcon"]) {
        border: 1px solid #f3e5bf;
        background: #fffaf0;
    }
    .stButton > button,
    [data-testid="stFormSubmitButton"] button {
        border: 1px solid #bf8bd5 !important;
        border-radius: 14px !important;
        background: linear-gradient(120deg, #ed9ec5 0%, #9a72d0 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(124, 58, 237, 0.15);
    }
    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] button:hover {
        border-color: #a56fc4 !important;
        background: linear-gradient(120deg, #e68ab9 0%, #875cc1 100%) !important;
        color: #ffffff !important;
    }
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div,
    div[data-baseweb="select"] > div {
        border-color: #eadfea !important;
        border-radius: 12px !important;
    }
    div[data-baseweb="input"]:focus-within > div,
    div[data-baseweb="textarea"]:focus-within > div,
    div[data-baseweb="select"]:focus-within > div {
        border-color: #9a72d0 !important;
        box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.13) !important;
    }
    @media (prefers-reduced-motion: no-preference) {
        .sahulat-quote-strip {
            animation: quoteFade 600ms ease both;
        }
        .sahulat-shield {
            animation: sahulat-float 3s ease-in-out infinite;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            animation: fadeUp 600ms ease both;
        }
        .stButton > button,
        [data-testid="stFormSubmitButton"] button,
        [data-testid="stSidebar"] [data-testid="stRadio"] label[data-baseweb="radio"] {
            transition: background 200ms ease, box-shadow 200ms ease, transform 200ms ease;
        }
        .stButton > button:hover,
        [data-testid="stFormSubmitButton"] button:hover {
            box-shadow: 0 7px 16px rgba(124, 58, 237, 0.22);
            transform: translateY(-2px);
        }
        @keyframes sahulat-float {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-5px); }
        }
        @keyframes fadeUp {
            from { opacity: 0; transform: translateY(12px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes quoteFade {
            from { opacity: 0; }
            to { opacity: 1; }
        }
    }
    @media (max-width: 700px) {
        .sahulat-header { padding: 1.25rem 1.2rem; }
        .sahulat-header-title { font-size: 2rem; }
        .sahulat-quote-strip { padding-inline: 0.6rem; }
        .sahulat-step-label { font-size: 0.78rem; }
        .sahulat-stepbar::before { top: 25px; }
        div[data-testid="stVerticalBlockBorderWrapper"] { padding: 0.85rem; }
        .st-key-service-grid [data-testid="stHorizontalBlock"] {
            grid-template-columns: minmax(0, 1fr) !important;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        .sahulat-quote-strip,
        .sahulat-shield,
        div[data-testid="stVerticalBlockBorderWrapper"],
        .stButton > button,
        [data-testid="stFormSubmitButton"] button {
            animation: none !important;
            transition: none !important;
        }
        .stButton > button:hover,
        [data-testid="stFormSubmitButton"] button:hover {
            transform: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

PROJECT_ROOT = Path(__file__).resolve().parent
SERVICES_PATH = PROJECT_ROOT / "data" / "clean" / "services.csv"
PAYMENT_METHODS = [
    "Raast",
    "JazzCash",
    "Easypaisa",
    "Card",
    "Sahulat Wallet",
    "Cash on Service",
]
METHOD_TO_CHANNEL = {method: "App" for method in PAYMENT_METHODS}
PHONE_DETAIL_METHODS = {"Raast", "JazzCash", "Easypaisa", "Sahulat Wallet"}
STEP_LABELS = ["Login", "Service", "Payment", "Result", "History"]
CURRENT_STEP_BY_PAGE = {
    "Login / Register": 0,
    "Services": 1,
    "Payment": 2,
    "Result": 3,
    "History": 4,
}


@contextmanager
def numbered_section(number: int):
    with st.container(border=True):
        st.markdown(
            f'<div class="sahulat-section-number">{number}</div>',
            unsafe_allow_html=True,
        )
        yield


def render_header_and_steps(page: str) -> None:
    current_step = CURRENT_STEP_BY_PAGE[page]
    step_items = []
    for index, label in enumerate(STEP_LABELS):
        if index < current_step:
            status = "completed"
            marker = "✓"
        elif index == current_step:
            status = "current"
            marker = str(index + 1)
        else:
            status = "upcoming"
            marker = ""
        step_items.append(
            f'<div class="sahulat-step-item {status}" role="listitem">'
            f'<span class="sahulat-step-circle" aria-hidden="true">{marker}</span>'
            f'<span class="sahulat-step-label">{label}</span>'
            "</div>"
        )

    st.markdown(
        '<div class="sahulat-quote-strip">Making everyday life a little easier.</div>'
        '<header class="sahulat-header">'
        '<h1 class="sahulat-header-title"><span class="sahulat-shield">🛡️</span> SAHULAT APP</h1>'
        '<p class="sahulat-header-apki">APKI APP</p>'
        '<p class="sahulat-header-subtitle">Everyday services, one app.</p>'
        '<p class="sahulat-header-quote">Your everyday services, one tap away.</p>'
        "</header>"
        f'<div class="sahulat-stepbar progress-{current_step}" role="list">'
        f'{"".join(step_items)}'
        "</div>",
        unsafe_allow_html=True,
    )


@st.cache_data
def load_services(path: str) -> pd.DataFrame:
    services = pd.read_csv(path)
    required_columns = {
        "service_id",
        "service_name",
        "category",
        "min_price_pkr",
        "max_price_pkr",
    }
    missing_columns = required_columns.difference(services.columns)
    if missing_columns:
        raise ValueError(f"Service catalogue is missing columns: {sorted(missing_columns)}")
    if services[list(required_columns)].isna().any().any():
        raise ValueError("Service catalogue contains empty required values.")

    services["min_price_pkr"] = pd.to_numeric(
        services["min_price_pkr"],
        errors="raise",
    )
    services["max_price_pkr"] = pd.to_numeric(
        services["max_price_pkr"],
        errors="raise",
    )
    if (services["min_price_pkr"] > services["max_price_pkr"]).any():
        raise ValueError("Service catalogue contains an invalid price range.")
    return services


def current_user_id() -> int | None:
    return st.session_state.get("user_id")


def require_login() -> bool:
    if current_user_id() is None:
        st.warning("Please log in from the sidebar before continuing.")
        return False
    return True


def handle_login() -> None:
    user = authenticate(
        st.session_state.get("login_username", ""),
        st.session_state.get("login_password", ""),
    )
    st.session_state["login_password"] = ""
    if user is None:
        st.session_state["login_feedback"] = (
            "error",
            "Incorrect username or password.",
        )
        return

    st.session_state["user_id"] = user.id
    st.session_state["username"] = user.username
    st.session_state["navigation"] = "Services"
    st.session_state["_rerun_after_callback"] = True


def handle_service_selection(service: dict[str, str | int]) -> None:
    st.session_state["selected_service"] = service
    st.session_state.pop("last_prediction", None)
    st.session_state["navigation"] = "Payment"
    st.session_state["_rerun_after_callback"] = True


def handle_registration() -> None:
    try:
        register(
            st.session_state.get("register_username", ""),
            st.session_state.get("register_password", ""),
        )
    except ValueError as error:
        st.session_state["register_feedback"] = ("error", str(error))
    else:
        st.session_state["register_feedback"] = (
            "success",
            "Account created. Log in using the Login tab.",
        )
    finally:
        st.session_state["register_password"] = ""


def render_login_register() -> None:
    st.title("Welcome to Sahulat")
    st.write("Sign in or create a demo account to continue.")
    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        with st.form("login_form"):
            st.text_input("Username", key="login_username")
            st.text_input(
                "Password",
                type="password",
                key="login_password",
            )
            st.form_submit_button(
                "Log in",
                use_container_width=True,
                on_click=handle_login,
            )
        login_feedback = st.session_state.pop("login_feedback", None)
        if login_feedback:
            message_type, message = login_feedback
            getattr(st, message_type)(message)

    with register_tab:
        with st.form("register_form"):
            st.text_input("Choose a username", key="register_username")
            st.text_input(
                "Choose a password",
                type="password",
                key="register_password",
            )
            st.form_submit_button(
                "Create account",
                use_container_width=True,
                on_click=handle_registration,
            )
        register_feedback = st.session_state.pop("register_feedback", None)
        if register_feedback:
            message_type, message = register_feedback
            getattr(st, message_type)(message)


def render_services() -> None:
    st.title("Available services")
    st.caption("Service names and PKR ranges are read from the clean service catalogue.")
    try:
        services = load_services(str(SERVICES_PATH))
    except (OSError, ValueError, pd.errors.ParserError) as error:
        logger.error(
            "service_catalogue_error user_id=%s error_type=%s",
            current_user_id(),
            type(error).__name__,
        )
        st.error(f"Could not load the service catalogue: {error}")
        return

    with st.container(key="service-grid"):
        for start in range(0, len(services), 3):
            columns = st.columns(3, gap="medium")
            for column, (_, service) in zip(
                columns,
                services.iloc[start : start + 3].iterrows(),
            ):
                service_id = str(service["service_id"])
                service_details = {
                    "service_id": service_id,
                    "service_name": str(service["service_name"]),
                    "category": str(service["category"]),
                    "min_price_pkr": int(service["min_price_pkr"]),
                    "max_price_pkr": int(service["max_price_pkr"]),
                }
                with column:
                    st.markdown(
                        '<div class="service-card-title"><span class="service-card-title-text">'
                        f'{escape(service_details["service_name"])}</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.caption(service_details["category"])
                    st.write(
                        f"PKR {service_details['min_price_pkr']:,} – "
                        f"PKR {service_details['max_price_pkr']:,}"
                    )
                    st.button(
                        "Book",
                        key=f"book_{service_id}",
                        use_container_width=True,
                        on_click=handle_service_selection,
                        args=(service_details,),
                    )


def render_payment() -> None:
    st.title("Simulated payment")
    selected_service = st.session_state.get("selected_service")
    if not selected_service:
        st.info("Choose a service from the Services page first.")
        return

    if not set(PAYMENT_METHODS).issubset(ALLOWED_METHODS):
        st.error("The payment options do not match the model's allowed methods.")
        return
    if any(
        METHOD_TO_CHANNEL[method] not in ALLOWED_CHANNELS
        for method in PAYMENT_METHODS
    ):
        st.error("The demo channel does not match the model's allowed channels.")
        return

    st.subheader(selected_service["service_name"])
    st.caption(f"Category: {selected_service['category']}")
    amount_pkr = int(selected_service["min_price_pkr"])
    st.text_input(
        "Amount (PKR)",
        value=f"PKR {amount_pkr:,}",
        disabled=True,
        key=f"payment_amount_display_{selected_service['service_id']}",
    )
    method = st.selectbox("Payment method", PAYMENT_METHODS, key="payment_method")
    st.markdown(
        '<div class="sahulat-note">Demo only. No real payment is processed. '
        "Use fake demo values only. Do not enter real account or PIN details.</div>",
        unsafe_allow_html=True,
    )
    st.caption(f"Demo prediction channel: {METHOD_TO_CHANNEL[method]}.")

    with st.form("payment_form"):
        payment_detail = None
        if method in PHONE_DETAIL_METHODS:
            payment_detail = st.text_input(
                "Demo phone number (use a fake value)",
                placeholder="0300 000 0000",
                max_chars=24,
                key=f"payment_phone_{method}",
            )
        elif method == "Card":
            payment_detail = st.text_input(
                "Card last 4 digits (demo only)",
                placeholder="0000",
                max_chars=4,
                key="payment_card_last4",
            )
        else:
            st.caption("No additional payment details are needed for Cash on Service.")

        area = st.text_input("Service area")
        requested_date = st.date_input("Requested service date", value=date.today())
        submitted = st.form_submit_button(
            "Pay (simulated)",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return
    if not area.strip():
        st.error("Enter the service area to continue.")
        return
    if method in PHONE_DETAIL_METHODS and not (payment_detail or "").strip():
        st.error("Enter a fake demo-only phone number to continue.")
        return
    if method == "Card" and (
        payment_detail is None
        or len(payment_detail) != 4
        or not payment_detail.isdigit()
    ):
        st.error("Enter exactly 4 demo digits for the card.")
        return

    user_id = current_user_id()
    channel = METHOD_TO_CHANNEL[method]
    try:
        with get_session() as session:
            with session.begin():
                service_request = ServiceRequest(
                    user_id=user_id,
                    service_id=selected_service["service_id"],
                    service_name=selected_service["service_name"],
                    area=area.strip(),
                    requested_date=requested_date,
                    quoted_price_pkr=int(amount_pkr),
                )
                session.add(service_request)
                session.flush()

                payment = Payment(
                    user_id=user_id,
                    service_request_id=service_request.id,
                    amount_pkr=int(amount_pkr),
                    method=method,
                )
                session.add(payment)
                session.flush()
                payment_id = payment.id
    except SQLAlchemyError as error:
        logger.error(
            "payment_save_error user_id=%s error_type=%s",
            user_id,
            type(error).__name__,
        )
        st.error("Could not save the simulated payment. Please try again.")
        return

    try:
        result = predict_payment(
            user_id=user_id,
            payment_id=payment_id,
            method=method,
            channel=channel,
            paid_at=datetime.now(),
        )
    except (ValueError, RuntimeError, SQLAlchemyError) as error:
        st.error(f"Payment was saved, but prediction could not be completed: {error}")
        return

    st.session_state["last_prediction"] = {
        **result,
        "payment_id": payment_id,
        "method": method,
        "amount_pkr": int(amount_pkr),
        "service_name": selected_service["service_name"],
    }
    st.success("Simulated payment saved and prediction complete. Open Result in the sidebar.")


def get_latest_prediction(user_id: int) -> Prediction | None:
    with get_session() as session:
        return session.scalar(
            select(Prediction)
            .where(Prediction.user_id == user_id)
            .order_by(Prediction.created_at.desc(), Prediction.id.desc())
            .limit(1)
        )


def render_result() -> None:
    st.title("Prediction result")
    result = st.session_state.get("last_prediction")
    if result is None:
        prediction = get_latest_prediction(current_user_id())
        if prediction is None:
            st.info("No prediction is available yet. Make a simulated payment first.")
            return
        result = {
            "fraud_probability": prediction.fraud_probability,
            "is_fraud_predicted": prediction.is_fraud_predicted,
        }

    probability = result["fraud_probability"]
    if result["is_fraud_predicted"]:
        st.subheader("Likely fraud")
        st.warning("This payment may need review.")
    else:
        st.subheader("Looks authentic")
        st.success("No issue detected by the model.")
    st.metric("Fraud probability", f"{probability:.1%}")
    st.progress(float(probability))
    st.caption(
        "This model is trained on synthetic data and is a baseline, "
        "not production accuracy."
    )


def render_history() -> None:
    st.title("Your prediction history")
    user_id = current_user_id()
    with get_session() as session:
        rows = session.execute(
            select(
                Prediction.created_at,
                ServiceRequest.service_name,
                Payment.amount_pkr,
                Payment.method,
                Prediction.fraud_probability,
                Prediction.is_fraud_predicted,
                Prediction.model_name,
            )
            .join(Payment, Prediction.payment_id == Payment.id)
            .join(ServiceRequest, Payment.service_request_id == ServiceRequest.id)
            .where(Prediction.user_id == user_id)
            .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        ).all()

    if not rows:
        st.info("No saved predictions yet.")
        return

    history = pd.DataFrame(
        [
            {
                "Created": row.created_at,
                "Service": row.service_name,
                "Amount (PKR)": row.amount_pkr,
                "Method": row.method,
                "Fraud probability": f"{row.fraud_probability:.1%}",
                "Predicted fraud": "Yes" if row.is_fraud_predicted else "No",
                "Model": row.model_name,
            }
            for row in rows
        ]
    )
    st.dataframe(history, use_container_width=True, hide_index=True)


def main() -> None:
    init_db()
    if st.session_state.pop("_rerun_after_callback", False):
        st.rerun()

    st.sidebar.title("SAHULAT APP")
    if current_user_id() is not None:
        st.sidebar.text(f"Signed in as {st.session_state.get('username', 'user')}")
        if st.sidebar.button("Logout", use_container_width=True):
            for key in (
                "user_id",
                "username",
                "selected_service",
                "last_prediction",
                "login_password",
                "register_password",
            ):
                st.session_state.pop(key, None)
            st.rerun()
    else:
        st.sidebar.caption("Not signed in")

    page = st.sidebar.radio(
        "Navigate",
        ["Login / Register", "Services", "Payment", "Result", "History"],
        key="navigation",
    )
    render_header_and_steps(page)

    section_number = (
        ["Login / Register", "Services", "Payment", "Result", "History"].index(page) + 1
    )
    with numbered_section(section_number):
        if page == "Login / Register":
            render_login_register()
            return
        if not require_login():
            return
        if page == "Services":
            render_services()
        elif page == "Payment":
            render_payment()
        elif page == "Result":
            render_result()
        elif page == "History":
            render_history()


main()
