import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import urllib.request
import urllib.parse
import json
from datetime import datetime
import os

st.set_page_config(page_title="HelpTech Systems | All-City Bus Tracker", page_icon="🚌", layout="wide")

st.title("🚌 HelpTech Systems — All-City Live Bus Tracker")
st.caption("தமிழ்நாடு முழுவதும் எந்த ஊர் பேருந்தையும் கூகுள் மேப்ஸ் போலத் தேடி நேரடி இருப்பிடத்தை அறியலாம்!")

DATA_FILE = "all_india_bus_live.csv"

def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    return pd.DataFrame(columns=["Time", "City", "Bus_No", "From_Place", "To_Place", "Current_Stop", "Crowd", "Lat", "Lon"])

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

# எந்த ஊர் / இடத்தையும் மேப்பில் தேடும் இலவச OpenStreetMap Geocoder Function
@st.cache_data(ttl=3600)
def get_coordinates(place_name):
    try:
        query = urllib.parse.quote(f"{place_name}, Tamil Nadu, India")
        url = f"https://openstreetmap.org{query}&format=json&limit=1"
        req = urllib.request.Request(url, headers={"User-Agent": "HelpTechBusTracker/1.0"})
        with urllib.request.urlopen(req, timeout=5) as res:
            data = json.loads(res.read().decode())
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception:
        pass
    return 13.0827, 80.2707  # Default: Chennai

df = load_data()

# --- 1. கூகுள் மேப்ஸ் போலத் தேடும் பகுதி (Universal Search Bar) ---
st.subheader("🔍 எந்த ஊர் & பஸ் வேண்டுமானாலும் தேடுங்கள் (Google Maps Style Search)")

s1, s2, s3 = st.columns([2, 2, 1])
with s1:
    search_city = st.text_input("🏙️ ஊர் / நகரம் (City / Town):", placeholder="எ.கா: Chennai, Madurai, Salem, Trichy...")
with s2:
    search_bus = st.text_input("🚌 பஸ் எண் அல்லது வழித்தடம் (Bus No / Route):", placeholder="எ.கா: 21G, 570, 12B, SETC...")
with s3:
    st.write("")
    st.write("")
    search_clicked = st.button("🔎 தேடு (Search)", type="primary", use_container_width=True)

# தேடலுக்கு ஏற்ற டேட்டா வடிகட்டுதல்
filtered_df = df.copy()
if search_city:
    filtered_df = filtered_df[filtered_df["City"].str.contains(search_city, case=False, na=False)]
if search_bus:
    filtered_df = filtered_df[filtered_df["Bus_No"].str.contains(search_bus, case=False, na=False)]

# மேப் மையப்புள்ளி (Map Center) நிர்ணயம்
if search_city:
    map_lat, map_lon = get_coordinates(search_city)
    zoom_lvl = 13
elif not filtered_df.empty:
    map_lat, map_lon = float(filtered_df.iloc[-1]["Lat"]), float(filtered_df.iloc[-1]["Lon"])
    zoom_lvl = 12
else:
    map_lat, map_lon = 11.1271, 78.6569  # முழு தமிழ்நாடு மையம்
    zoom_lvl = 7

# நேரடி Interactive Map உருவாக்கம்
m = folium.Map(location=[map_lat, map_lon], zoom_start=zoom_lvl)

if not filtered_df.empty:
    for _, row in filtered_df.tail(25).iterrows():
        popup_txt = f"<b>🚌 Bus: {row['Bus_No']}</b><br>📍 Stop: {row['Current_Stop']}<br>🛣️ {row['From_Place']} ➔ {row['To_Place']}<br>👥 {row['Crowd']}<br>🕒 {row['Time']}"
        folium.Marker(
            location=[float(row["Lat"]), float(row["Lon"])],
            popup=folium.Popup(popup_txt, max_width=250),
            tooltip=f"🚌 {row['Bus_No']} ({row['Current_Stop']})",
            icon=folium.Icon(color="orange", icon="bus", prefix="fa")
        ).add_to(m)
elif search_city:
    folium.Marker(
        location=[map_lat, map_lon],
        tooltip=f"📍 {search_city}",
        icon=folium.Icon(color="blue", icon="info-sign")
    ).add_to(m)

st_folium(m, width=1100, height=420)

# தேடல் முடிவுகள் அட்டவணை
if not filtered_df.empty:
    st.success(f"✅ {len(filtered_df)} நேரடிப் பேருந்து தகவல்கள் கிடைத்துள்ளன:")
    st.dataframe(filtered_df[["Time", "City", "Bus_No", "From_Place", "To_Place", "Current_Stop", "Crowd"]].iloc[::-1], use_container_width=True)
else:
    st.info("💡 இந்தத் தேடலுக்குப் புதிய நேரடிப் பதிவுகள் இல்லை. கீழே உள்ள படிவத்தில் எந்த ஊர் பஸ்ஸையும் நீங்களே பதிவேற்றலாம்!")

st.divider()

# --- 2. எந்த ஊர் பஸ்ஸையும் பதிவேற்றும் பகுதி (Add Live Bus Location Anywhere) ---
st.subheader("📡 எந்த ஊர் பேருந்தின் நேரடி இருப்பிடத்தையும் பகிருங்கள்")

with st.form("universal_bus_form"):
    u1, u2, u3 = st.columns(3)
    with u1:
        in_city = st.text_input("🏙️ ஊர் பெயர் (City / District):", placeholder="எ.கா: Madurai / Chennai")
        in_bus = st.text_input("🚌 பஸ் எண் (Bus Number):", placeholder="எ.கா: 48A / 21G / SETC")
    with u2:
        in_from = st.text_input("🚩 புறப்படும் இடம் (From):", placeholder="எ.கா: Mattuthavani")
        in_to = st.text_input("🏁 சேரும் இடம் (To):", placeholder="எ.கா: Periyar Bus Stand")
    with u3:
        in_stop = st.text_input("📍 இப்போது பஸ் நிற்கும் இடம் (Current Stop):", placeholder="எ.கா: Goripalayam")
        in_crowd = st.selectbox("👥 கூட்ட நெரிசல்:", [
            "🟢 இருக்கைகள் உள்ளன (Seats Available)",
            "🟡 நின்று செல்லலாம் (Standing Room)",
            "🔴 அதிக கூட்டம் (Overcrowded)"
        ])

    sub_btn = st.form_submit_button("✅ மேப்பில் பஸ் இருப்பிடத்தைப் பதிவேற்று (Pin on Live Map)", type="primary")
    if sub_btn and in_city and in_bus and in_stop:
        lat, lon = get_coordinates(f"{in_stop}, {in_city}")
        now_t = datetime.now().strftime("%d-%m-%Y %I:%M %p")
        new_row = pd.DataFrame([{
            "Time": now_t,
            "City": in_city.strip(),
            "Bus_No": in_bus.strip(),
            "From_Place": in_from.strip(),
            "To_Place": in_to.strip(),
            "Current_Stop": in_stop.strip(),
            "Crowd": in_crowd,
            "Lat": lat,
            "Lon": lon
        }])
        df = pd.concat([df, new_row], ignore_index=True)
        save_data(df)
        st.success(f"✅ {in_city} - {in_bus} பேருந்து நேரடி மேப்பில் இணைக்கப்பட்டுவிட்டது!")
        st.rerun()

st.caption("© 2026 HelpTech Systems | Universal Live Transit Map")
