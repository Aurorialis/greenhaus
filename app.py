from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

#Page config, layout, sidebar
st.set_page_config(
    page_title="Alberta Climate Visualized", 
    layout="centered",                          #Mobile friendly
    initial_sidebar_state="collapsed"           #More room on page
)

logo_path = Path(__file__).parent / "logo.png"
if logo_path.exists():
    st.logo(str(logo_path), size="large")

#CSS for mobile layout setup
st.markdown(
    """
    <style>
    .block-container {padding:3.5rem 0.75rem 3rem 0.75rem;}
    h1 {font-size: 1.5rem !important; line-height: 1.2;}
    .stButton button, .stFormSubmitButton button {width: 100%; min-height: 3rem;}
    div[data-baseweb="select"] {min-height: 3rem;}
    h1 {letter-spacing: -0.02em; font-weight: 700;}
    .title-banner {background: #7BC47F; border-radius: 0.75rem; padding: 1rem 1.25rem; margin-bottom: 1rem;}
    .title-banner h1 {margin: 0 !important; padding: 0 !important; color: #10261A;}
    </style>
    """,
    unsafe_allow_html=True
)

#Font sizes in chart
plt.rcParams.update({
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    #Matched to theme colors
    "axes.edgecolor": "#CBD5E1",
    "axes.labelcolor": "#475569",
    "text.color": "#0F172A",
    "xtick.color": "#64748B",
    "ytick.color": "#64748B",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.6,
})

#Climate data file path, and file list for selection
csv_path = Path(__file__).parent / "climate_data"
csv_files = {file.stem: file for file in sorted(csv_path.glob("*.csv"))}

#Error check to make sure files exist
if not csv_files:
    st.error(f"No data files found in {csv_path}")
    st.stop()

end_year = 2026     #Hardcoded for now, should adapt to current year later

#Title because css styling is impossible without hecking the base level code apparently
st.markdown(
    '<div class="title-banner"><h1>Historical Climate Data by City</h1></div>',
    unsafe_allow_html=True
)

#Select a city from availabe climate files
city = st.selectbox(
    "City", 
    list(csv_files.keys()), 
    index=None, 
    placeholder="Select a city from the list"
)

#Stop script until city is selected, needed from index=None
if city is None:
    st.stop()

#Get data from csv
@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="latin-1")                          #Encoding swap for degree symbol
    df = df.iloc[:, 1:5]                                                #Township uneeded for now
    df.columns = ["date", "temperature", "precip", "solar"]             #Column names
    df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y")    #Match date format to csv dates
    for col in ["temperature", "precip", "solar"]:                      #Generate trendline before filtering to reduce start cutoff
        df[f"{col}_trend"] = df[col].rolling(10,center=True).mean()
    return df.reset_index(drop=True)                                    #Return dataframe

#Confirm csv file exists in path
if not csv_path.exists():
    st.error(f"CSV not found: '{csv_path}'")    #Error printout
    st.stop()                                   #Stopping point

#Load csv file
data = load_data(csv_files[city])
first_year = int(data["date"].dt.year.min())
last_year = int(data["date"].dt.year.max())


#Year Selection Box
with st.form("year_form"):
    year_select = st.selectbox(
        "Start Year",
        options=list(range(first_year, last_year+1)),
        index=None,
        placeholder="Select a year"
    )
    confirmed = st.form_submit_button("Confirm", type="primary")

#Checking input
if confirmed:
    if year_select is None:
        st.session_state.pop("start_year", None)
        st.error("Please Select a Year Before Pressing Confirm")
    else:
        st.session_state["start_year"] = int(year_select)

#Generate session
start_year = st.session_state.get("start_year")

#If a valid year was not entered
if start_year is None:
    st.info("Enter a year to start from, then click confirm")
    st.stop()

#Create dataframe with filtered year data
df = data[data["date"].dt.year.between(start_year, last_year)].reset_index(drop=True)
if df.empty:
    st.info(f"Data from {start_year} to {end_year} unavailable")
    st.stop()
st.success("Data found!")

#Dynamic year span
year_span = f"{df["date"].min():%Y} - {df["date"].max():%Y}"

#Modular chart creation
def create_chart(column, color, ylabel, title, zero_line=False):
    fig, ax = plt.subplots(figsize=(5,3.6))
    ax.plot(df["date"], df[column], color=color, linewidth=0.8, label="Yearly Average")
    fig.patch.set_alpha(0.0)    #Transparent background for charts
    ax.set_facecolor("none")

    #trend line
    if show_trend[column]:
        ax.plot(df["date"], df[f"{column}_trend"], color="black", linewidth=1, label="Trend")   #arf

    #0 line
    if zero_line:
        ax.axhline(0, color="gray", linewidth=0.8, linestyle="--")

    #X and Y bounds
    ax.set_xlim(df["date"].min(), df["date"].max())
    y_min, y_max = df[column].min(), df[column].max()
    buffer = (y_max - y_min) * 0.10     #10% buffer
    ax.set_ylim(y_min - buffer, y_max + buffer)

    #Labels, Title, Legend
    ax.set_xlabel("Year")
    ax.set_ylabel(ylabel)
    ax.set_title(f"{title}\n{year_span}")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5,-0.18), ncol=2, frameon=False)
    fig.tight_layout(pad=1.5)

    #Make the final chart
    st.pyplot(fig, width="stretch")
    plt.close(fig)
    
#Trendline checkboxes
show_trend = {}

#Temperature chart
show_trend["temperature"] = st.checkbox("Temperature Trend", True)
create_chart("temperature", "tab:red", "Temperature (°C)", "Average Yearly Temperature", zero_line=True)

#Precipitation chart
show_trend["precip"] = st.checkbox("Precipitation Trend", True)
create_chart("precip", "tab:blue", "Precipitation (mm)", "Average Yearly Precipitation", zero_line=True)

#Solar Radiation chart
show_trend["solar"] = st.checkbox("Solar Radiation Trend", True)
create_chart("solar", "tab:orange", "Solar Radiation (MJ/m²)", "Average Incoming Solar Radiation")