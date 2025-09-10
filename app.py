import streamlit as st
import numpy as np
import pandas as pd

st.set_page_config(page_title="CRRC Thermal Calculator — Grid Hub", layout="wide")

# --- Constants ---
K = {
    "xps": 0.034,  # W/mK
    "pu": 0.025,   # W/mK
}

R_OTHER = {
    "roof": 0.2,
    "wall": 0.3,
}

DEFAULTS = {
    "outsideTemp": 35,
    "solarIrradiance": 800,
    "roofArea": 100,
    "wallArea": 200,
    "internalGainsPerArea": 5,
    "reflectance_noCRRC": 0.20,
    "emissivity": 0.8,
    "ventilationW_per_m2": 1.0,
}

# --- Helper functions ---
def parse_option(opt):
    if opt == "none":
        return None
    try:
        typ, mm = opt.split("-")
        return {"type": typ.lower(), "mm": float(mm)}
    except:
        return None

def option_rvalue(opt, kind):
    p = parse_option(opt)
    if not p:
        return 0
    k = K.get(p["type"], K["xps"])
    thickness_m = p["mm"] / 1000.0
    return thickness_m / k

def calc_U(Rins, kind):
    Rtot = R_OTHER[kind] + Rins
    return 1.0 / max(Rtot, 1e-6)

# --- UI ---
st.title("CRRC Thermal Calculator — Grid Hub")
st.write("Estimate indoor temperature with and without CRRC roof coating under steady-state conditions.")

col1, col2 = st.columns(2)

with col1:
    outsideTemp = st.number_input("Outside temperature (°C)", value=DEFAULTS["outsideTemp"])
    solar = st.number_input("Solar irradiance (W/m²)", value=DEFAULTS["solarIrradiance"])
    roofArea = st.number_input("Roof area (m²)", value=DEFAULTS["roofArea"])
    wallArea = st.number_input("Wall area (m²)", value=DEFAULTS["wallArea"])
    internalGainsArea = st.number_input("Internal gains (W/m²)", value=DEFAULTS["internalGainsPerArea"])
    ventProxy = st.number_input("Ventilation proxy (W/m²)", value=DEFAULTS["ventilationW_per_m2"])

with col2:
    roofOpt = st.selectbox("Roof insulation", ["none", "XPS-50", "XPS-80", "XPS-100", "XPS-150", "PU-50", "PU-80", "PU-100"])
    wallOpt = st.selectbox("Wall insulation", ["none", "XPS-50", "PU-50"])
    useCRRC = st.checkbox("Use CRRC coating", value=True)
    tsrCRRC = st.slider("CRRC TSR (%)", 0, 100, 88)
    emissivity = st.number_input("Emissivity (coating)", value=DEFAULTS["emissivity"], format="%.2f")

# --- Calculations ---
Rroof = option_rvalue(roofOpt, "roof")
Rwall = option_rvalue(wallOpt, "wall")
Uroof = calc_U(Rroof, "roof")
Uwall = calc_U(Rwall, "wall")

reflectanceCRRC = tsrCRRC / 100.0
reflect_noCRRC = DEFAULTS["reflectance_noCRRC"]
reflect = reflectanceCRRC if useCRRC else reflect_noCRRC

fracRoofSolar, fracWallSolar = 0.9, 0.1
Qsolar_absorbed = solar * (roofArea * fracRoofSolar + wallArea * fracWallSolar) * (1 - reflect)
Qint = internalGainsArea * (roofArea + wallArea)
Qvent = ventProxy * (roofArea + wallArea)
Htot = Uroof * roofArea + Uwall * wallArea

T_in = outsideTemp + (Qint + Qsolar_absorbed + Qvent) / max(Htot, 1e-6)
Qsolar_noCRRC = solar * (roofArea * fracRoofSolar + wallArea * fracWallSolar) * (1 - reflect_noCRRC)
T_in_noCRRC = outsideTemp + (Qint + Qsolar_noCRRC + Qvent) / max(Htot, 1e-6)

# --- Results ---
st.subheader("Results")
colR1, colR2 = st.columns(2)
with colR1:
    st.metric("Indoor temperature (with selection)", f"{T_in:.2f} °C")
with colR2:
    st.metric("Indoor temperature (no CRRC)", f"{T_in_noCRRC:.2f} °C", delta=f"{T_in_noCRRC - T_in:.2f} °C")


st.subheader("Breakdown")
data = {
    "Rroof (m²K/W)": Rroof,
    "Rwall (m²K/W)": Rwall,
    "Uroof (W/m²K)": Uroof,
    "Uwall (W/m²K)": Uwall,
    "Htot (W/K)": Htot,
    "Qsolar_absorbed (W)": Qsolar_absorbed,
    "Qint (W)": Qint,
    "Qvent (W)": Qvent,
}
st.table(pd.DataFrame.from_dict(data, orient="index", columns=["Value"]).round(2))
