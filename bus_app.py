import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import urllib.request
import urllib.parse
import json
from datetime import datetime
import os

st.set_page_config(page_title="HelpTech Systems | All-Place Live Bus Tracker", page_icon="🚌", layout="wide")

st.title("🚌 HelpTech Systems — All-Place Live Bus Tracker")
st.caption("எந்த ஊர், கிராமம் அல்லது நகரத்தையும் கூகுள் மேப்ஸ் போலத் தேடிப் பேருந்து இருப்பிடத்தை அறியலாம்!")

DATA_FILE = "all_india_bus_live.csv"

def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    return pd.DataFrame(columns=["Time", "City", "Bus_No", "From_Place", "To_Place", "Current_Stop", "Crowd", "Lat", "Lon"])

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

# எந்தவொரு ஊர் / கிராமத்தையும் வேகமாகக் கண்டுபிடிக்கும் Photon + OpenStreetMap சர்வர்
@st.cache_data(ttl=86400)
def find_any_place(place_name):
    if not place_name:
        return 11.1271, 78.6569, 7  # Default: முழு தமிழ்நாடு
    try:
        q = urllib.parse.quote(f"{place_name}, India")
        url = f"https://komoot.io{q}&limit=1"
        req = urllib.request.Request(url, headers={"User-Agent": "HelpTechSystems/1.0"})
        with urllib.request.urlopen(req, timeout=3) as res:
            data = json.loads(res.read().decode())
            if data.get("features"):
                lon, lat = data["features"][0]["geometry"]["coordinates"]
                return float(lat), float(lon), 14
    except Exception:
        pass
    return 13.0827, 80.2707, 12

df = load_data()

# --- 1. கூகுள் மேப்ஸ் போல எந்த ஊரையும் தேடும் பகுதி ---
with st.form("search_form"):
    c1, c2, c3 = st.columns([2, 2, 1])
    with c1:
        search_place = st.text_input("📍 எந்த ஊர் / இடம் (Any Village, Town, or City):", placeholder="எ.கா: Tambaram, Pollachi, Tindivanam...")
    with c2:
        search_bus = st.text_input("🚌 பஸ் எண் (Bus No - Optional):", placeholder="எ.கா: 21G, 570, SETC...")
    with c3:
        st.write("")
        st.write("")
        st.form_submit_button("🔎 தேடு (Search)", type="primary", use_container_width=True)

map_lat, map_lon, zoom_lvl = find_any_place(search_place)

filtered_df = df.copy()
if search_place:
    filtered_df = filtered_df[
        filtered_df["City"].str.contains(search_place, case=False, na=False) |
        filtered_df["Current_Stop"].str.contains(search_place, case=False, na=False)
    ]
if search_bus:
    filtered_df = filtered_df[filtered_df["Bus_No"].str.contains(search_bus, case=False, na=False)]

# வேகமான மேப் (returned_objects=[] உள்ளதால் சுற்றாமல் நிற்கும்!)
m = folium.Map(location=[map_lat, map_lon], zoom_start=zoom_lvl)

if search_place:
    folium.Marker(
        location=[map_lat, map_lon],
        tooltip=f"📍 {search_place}",
        icon=folium.Icon(color="blue", icon="search")
    ).add_to(m)

if not filtered_df.empty:
    for _, row in filtered_df.tail(30).iterrows():
        popup_txt = f"<b>🚌 {row['Bus_No']}</b><br>📍 {row['Current_Stop']}<br>🛣️ {row['From_Place']} ➔ {row['To_Place']}<br>👥 {row['Crowd']}<br>🕒 {row['Time']}"
        folium.Marker(
            location=[float(row["Lat"]), float(row["Lon"])],
            popup=folium.Popup(popup_txt, max_width=230),
            tooltip=f"🚌 {row['Bus_No']} ({row['Current_Stop']})",
            icon=folium.Icon(color="orange", icon="bus", prefix="fa")
        ).add_to(m)

st_folium(m, width=1100, height=400, returned_objects=[])

if not filtered_df.empty:
    st.success(f"✅ {len(filtered_df)} நேரடிப் பேருந்து தகவல்கள்:")
    st.dataframe(filtered_df[["Time", "City", "Bus_No", "From_Place", "To_Place", "Current_Stop", "Crowd"]].iloc[::-1], use_container_width=True)

st.divider()

# --- 2. எந்த ஊர் பஸ்ஸையும் பதிவேற்றும் பகுதி ---
st.subheader("📡 எந்த ஊர் பஸ் இருப்பிடத்தையும் மேப்பில் சேருங்கள்")

with st.form("add_any_bus"):
    u1, u2, u3 = st.columns(3)
    with u1:
        in_city = st.text_input("🏙️ ஊர் / நகரம் (Village / Town / City):", placeholder="எ.கா: Chengalpattu")
        in_bus = st.text_input("🚌 பஸ் எண் (Bus No):", placeholder="எ.கா: 500A / SETC")
    with u2:
        in_from = st.text_input("🚩 புறப்படும் இடம் (From):", placeholder="எ.கா: Chengalpattu")
        in_to = st.text_input("🏁 சேரும் இடம் (To):", placeholder="எ.கா: Broadway")
    with u3:
        in_stop = st.text_input("📍 இப்போது பஸ் நிற்கும் இடம் (Current Stop):", placeholder="எ.கா: Guduvanchery")
        in_crowd = st.selectbox("👥 கூட்ட நெரிசல்:", [
            "🟢 இருக்கைகள் உள்ளன (Seats Available)",
            "🟡 நின்று செல்லலாம் (Standing Room)",
            "🔴 அதிக கூட்டம் (Overcrowded)"
        ])

    if st.form_submit_button("✅ மேப்பில் பஸ் இருப்பிடத்தைப் பதிவேற்று (Pin on Map)", type="primary"):
        if in_city and in_bus and in_stop:
            lat, lon, _ = find_any_place(f"{in_stop}, {in_city}")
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

st.caption("© 2026 HelpTech Systems | Universal All-Place Transit Map")
