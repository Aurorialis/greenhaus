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

#CSS for mobile layout setup
st.markdown(
    """
    <style>
    .block-container {padding:1rem 0.75rem 3rem 0.75rem;}
    h1 {font-size: 1.5rem !important; line-height: 1.2;}
    .stButton button, .stFormSubmitButton button {width: 100%; min-height: 3rem;}
    div[data-baseweb="select"] {min-height: 3rem;}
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
})

#Climate data file path, and file list for selection
csv_path = Path(__file__).parent / "climate_data"
csv_files = {file.stem: file for file in sorted(csv_path.glob("*.csv"))}

#Error check to make sure files exist
if not csv_files:
    st.error(f"No data files found in {csv_path}")
    st.stop()

end_year = 2026     #Hardcoded for now, should adapt to current year later

#Page title and info
st.title("Historical Climate Data by City")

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
    confirmed = st.form_submit_button("Confirm")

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

#Trendline checkbox
show_trend1 = st.checkbox("Temperature Trend", True)

#Temperature chart creation
fig1, ax1 = plt.subplots(figsize=(8,5))
ax1.plot(
    df["date"],
    df["temperature"],
    color="tab:red",
    linewidth=1.3,
    label="Yearly Average"
)

#Temperature Trend Line (by decade)
if show_trend1:
    ax1.plot(
        df["date"],
        df["temperature_trend"],
        color = (0,0,0),
        linewidth=1.6,
        alpha=0.7,
        label="Trend"
    )

#Temperature chart formatting
ax1.axhline(0, color="gray", linewidth=0.8, linestyle="--")
ax1.set_xlim(df["date"].min(), df["date"].max())
ax1.set_xlabel("Year")
ax1.set_ylabel("Temperature (°C)")
ax1.set_title(f"Average Yearly Temperature: {df["date"].min():%Y} - {df["date"].max():%Y}")  #Wildcard for variable dates
ax1.legend(loc="upper left")
fig1.tight_layout(pad=3)

st.pyplot(fig1)
plt.close(fig1)

#Precip trend line
show_trend2 = st.checkbox("Precipitation Trend", True)

#Precipitation chart creation
fig2, ax2 = plt.subplots(figsize=(8,5))
ax2.plot(
    df["date"],
    df["precip"],
    color="tab:blue",
    linewidth=1.3,
    alpha=0.7,
    label="Yearly Average"
)

#Precip Trend Line (by decade)
if show_trend2:
    ax2.plot(
        df["date"],
        df["precip_trend"],
        color = (0,0,0),
        linewidth=1.6,
        alpha=0.7,
        label="Trend"
    )

#Precip chart formatting
ax2.axhline(0, color="gray", linewidth=0.8, linestyle="--")
ax2.set_xlim(df["date"].min(), df["date"].max())
ax2.set_xlabel("Year")
ax2.set_ylabel("Precipitation (mm)")
ax2.set_title(f"Average Annual Precipitation: {df["date"].min():%Y} - {df["date"].max():%Y}")  #Wildcard for variable dates
ax2.legend(loc="upper right")
fig2.tight_layout(pad=3)

st.pyplot(fig2)
plt.close(fig2)

#Solar radiation trend line
show_trend3 = st.checkbox("Incoming Solar Radiation Trend", True)

#Solar radiation chart creation
fig3, ax3 = plt.subplots(figsize=(8,6))
ax3.plot(
    df["date"],
    df["solar"],
    color="tab:orange",
    linewidth=1.3,
    alpha=0.7,
    label="Yearly Average"
)

#Solar radiation trend line (by decade)
if show_trend3:
    ax3.plot(
        df["date"],
        df["solar_trend"],
        color = (0,0,0),
        linewidth=1.6,
        alpha=0.7,
        label="Trend"
    )

#Solar radiation chart formatting
y_min_solar = df["solar"].min()
y_max_solar = df["solar"].max()
buffer = (y_max_solar - y_min_solar) * 0.1
ax3.set_xlim(df["date"].min(), df["date"].max())
ax3.set_ylim(y_min_solar - buffer, y_max_solar + buffer)
ax3.set_xlabel("Year")
ax3.set_ylabel("Solar Radiation (MJ/m2)")
ax3.set_title(f"Average Annual Incoming Solar Radiation: {df["date"].min():%Y} - {df["date"].max():%Y}")  #Wildcard for variable dates
ax3.legend(loc="upper right")
fig3.tight_layout(pad=3)

st.pyplot(fig3)
plt.close(fig3)