import streamlit as st
import pandas as pd
import datetime
import random
import folium
from streamlit_folium import st_folium
from streamlit_autorefresh import st_autorefresh
import os

st.set_page_config(page_title="Basa Jao", layout="wide")

# ----------------------------
# 🚍 Bus Route Information with coordinates
# ----------------------------
routes = {
    "38": {
        "name": "Daudhar → Patiala",
        "frequency": 30,  # minutes
        "stops": {
            "Daudhar": (30.655, 75.268),
            "Toosa": (30.700, 75.350),
            "Mishriwala": (30.750, 75.400),
            "Patiala": (30.3398, 76.3869),
        },
    },
    "67": {
        "name": "Toosa → Mishriwala",
        "frequency": 15,
        "stops": {
            "Toosa": (30.700, 75.350),
            "Mishriwala": (30.750, 75.400),
        },
    },
    "12": {
        "name": "Daudhar → Mishriwala",
        "frequency": 120,
        "stops": {
            "Daudhar": (30.655, 75.268),
            "Toosa": (30.700, 75.350),
            "Patiala": (30.3398, 76.3869),
            "Mishriwala": (30.750, 75.400),
        },
    }
}

LOG_FILE = "gps_logs.csv"

# ----------------------------
# 🚦 GPS Simulator
# ----------------------------
def simulate_gps(route_id):
    route = routes[route_id]
    stops = list(route["stops"].keys())

    # Pick random stop as bus location (simulation)
    stop_index = random.randint(0, len(stops) - 1)
    location = stops[stop_index]

    # Estimate times
    freq = route["frequency"]
    now = datetime.datetime.now().replace(second=0, microsecond=0)
    next_departure = now + datetime.timedelta(minutes=freq - (now.minute % freq))
    arrival_time = next_departure + datetime.timedelta(minutes=(len(stops) - stop_index - 1) * 10)
    eta = (arrival_time - datetime.datetime.now()).seconds // 60

    return {
        "route_id": route_id,
        "route_name": route["name"],
        "current_location": location,
        "coords": route["stops"][location],
        "next_departure": next_departure.strftime("%H:%M"),
        "arrival_time": arrival_time.strftime("%H:%M"),
        "eta": eta,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stops": route["stops"],
    }

# ----------------------------
# 📝 Save GPS Logs
# ----------------------------
def save_log(info):
    new_entry = pd.DataFrame([{
        "timestamp": info["timestamp"],
        "route_id": info["route_id"],
        "route_name": info["route_name"],
        "current_location": info["current_location"],
        "next_departure": info["next_departure"],
        "arrival_time": info["arrival_time"],
        "eta": info["eta"]
    }])

    if os.path.exists(LOG_FILE):
        old = pd.read_csv(LOG_FILE)
        df = pd.concat([old, new_entry], ignore_index=True)
    else:
        df = new_entry

    df.to_csv(LOG_FILE, index=False)

# ----------------------------
# 🌍 Map Generator
# ----------------------------
def plot_map(info, route_id):
    stops = info["stops"]
    bus_map = folium.Map(location=info["coords"], zoom_start=11)

    # Add stops
    for stop, coords in stops.items():
        folium.Marker(coords, popup=stop, icon=folium.Icon(color="blue", icon="bus")).add_to(bus_map)

    # Add route path
    folium.PolyLine(list(stops.values()), color="green", weight=3).add_to(bus_map)

    # Add bus current location
    folium.Marker(
        info["coords"],
        popup=f"🚌 Bus {route_id} at {info['current_location']}",
        icon=folium.Icon(color="red", icon="arrow-up")
    ).add_to(bus_map)

    return bus_map

# ----------------------------
# 🔄 Auto Refresh
# ----------------------------
st_autorefresh(interval=30 * 1000, limit=None, key="basa_jao_refresh")

# ----------------------------
# 🔍 Main App
# ----------------------------
st.title("🚌 Basa Jao – Real-Time Public Transport Tracking")

search_mode = st.radio("Search Bus By:", ["Route Number", "Place Name", "View Logs"])

if search_mode == "Route Number":
    route_id = st.selectbox("Select Route Number", list(routes.keys()))
    info = simulate_gps(route_id)
    save_log(info)  # ✅ save every refresh

    st.subheader(f"Bus Route {route_id}: {routes[route_id]['name']}")
    st.write(f"📍 Current Location: **{info['current_location']}**")
    st.write(f"🕑 Next Departure: {info['next_departure']}")
    st.write(f"🕒 Estimated Arrival: {info['arrival_time']}")
    st.write(f"⏳ ETA: {info['eta']} minutes")
    st.write("🚏 Stops:", " → ".join(info["stops"].keys()))

    bus_map = plot_map(info, route_id)
    st_folium(bus_map, width=700, height=500)

elif search_mode == "Place Name":
    place = st.selectbox("Select Place", ["Daudhar", "Toosa", "Mishriwala", "Patiala"])
    matching_routes = [rid for rid, r in routes.items() if place in r["stops"]]

    if matching_routes:
        st.subheader(f"🚍 Buses passing through {place}")
        for rid in matching_routes:
            info = simulate_gps(rid)
            save_log(info)

            st.write(f"### 🚌 Route {rid}: {routes[rid]['name']}")
            st.write(f"- 📍 Current Location: **{info['current_location']}**")
            st.write(f"- 🕑 Next Departure: {info['next_departure']}")
            st.write(f"- 🕒 Arrival Time: {info['arrival_time']}")
            st.write(f"- ⏳ ETA: {info['eta']} minutes")

            bus_map = plot_map(info, rid)
            st_folium(bus_map, width=700, height=400)
            st.write("---")
    else:
        st.warning("No buses available for this place.")

elif search_mode == "View Logs":
    if os.path.exists(LOG_FILE):
        df = pd.read_csv(LOG_FILE)
        st.subheader("📜 GPS Tracking Logs")
        st.dataframe(df.tail(20))  # show latest 20 entries
        st.download_button("⬇ Download All Logs", df.to_csv(index=False), "gps_logs.csv")
    else:
        st.info("No logs available yet.")
