import streamlit as st

from database.schema import create_tables
from recruiter.interface import render_recruiter_portal


st.set_page_config(
    page_title="Recruiter Portal",
    layout="wide"
)

create_tables()

render_recruiter_portal()