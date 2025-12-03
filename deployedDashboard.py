from pymongo import MongoClient
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

# -------------------- PAGE CONFIG --------------------
st.set_page_config(page_title="WHO Analytics Dashboard (MongoDB)", layout="wide")

st.title("WHO Analytics Dashboard (MongoDB)")
st.write("WHO Health Indicator Analysis – Cloud Deployment (MongoDB Only)")

# -------------------- MONGODB CONNECTION --------------------
MONGO_URI = "mongodb+srv://taqHealthAdmin:9Dk1cVG5EbCEuN6t@healthdb.fkjlofw.mongodb.net/?appName=healthDB"
client = MongoClient(MONGO_URI)
db = client["healthcare_db"]

# ✅ ONLY COLLECTION YOU HAVE
who_col = db["who_mdg_0000000026"]

# -------------------- LOAD DATA FROM MONGODB --------------------
df_who = pd.DataFrame(list(who_col.find()))
client.close()

# -------------------- SAFE COLUMN NORMALISATION --------------------
df_who.columns = df_who.columns.astype(str).str.strip().str.lower()

# -------------------- DROP MONGO _id --------------------
df_who.drop(columns=["_id"], inplace=True, errors="ignore")

# -------------------- RENAME WHO SCHEMA (KEEP NUMERICVALUE ONLY) --------------------
df_who.rename(columns={
    "spatialdim": "country",
    "timedim": "year",
    "numericvalue": "metric_value",   # ✅ numeric metric
    "indicatorcode": "indicatorcode"
}, inplace=True)

# -------------------- DROP TEXTUAL VALUE COLUMN SAFELY --------------------
# (We only want the numeric metric)
if "value" in df_who.columns:
    df_who.drop(columns=["value"], inplace=True)

# -------------------- VALIDATION --------------------
required_cols = {"year", "metric_value", "indicatorcode"}
if not required_cols.issubset(df_who.columns):
    st.error("❌ Required columns missing in WHO MongoDB collection")
    st.write("Available columns:", df_who.columns.tolist())
    st.stop()

# -------------------- TYPE CONVERSION --------------------
df_who["year"] = pd.to_numeric(df_who["year"], errors="coerce")
df_who["metric_value"] = pd.to_numeric(df_who["metric_value"], errors="coerce")

df_who = df_who.dropna(subset=["year", "metric_value"])

# -------------------- SIDEBAR FILTERS --------------------
st.sidebar.header("Filters")

indicator_list = sorted(df_who["indicatorcode"].dropna().unique())
selected_indicator = st.sidebar.selectbox("Select WHO Indicator", indicator_list)

years = sorted(df_who["year"].dropna().unique())
selected_year_range = st.sidebar.select_slider(
    "Select Year Range",
    options=years,
    value=(years[0], years[-1])
)

# -------------------- FILTERED DATA --------------------
df_filtered = df_who[
    (df_who["indicatorcode"] == selected_indicator) &
    (df_who["year"] >= selected_year_range[0]) &
    (df_who["year"] <= selected_year_range[1])
].sort_values("year")

# -------------------- KPI SECTION --------------------
st.subheader("Key Metrics")

latest_year = int(df_filtered["year"].max())
latest_value = df_filtered[df_filtered["year"] == latest_year]["metric_value"].mean()

col1, col2 = st.columns(2)
col1.metric("Selected Indicator", selected_indicator)
col2.metric(f"Latest Value ({latest_year})", f"{latest_value:.2f}")

# -------------------- WHO TREND CHART --------------------
st.subheader("WHO Indicator Trend")

fig1, ax1 = plt.subplots()
ax1.plot(df_filtered["year"], df_filtered["metric_value"], marker="o")
ax1.set_xlabel("Year")
ax1.set_ylabel("Indicator Value")
ax1.set_title("WHO Indicator Trend Over Time")
st.pyplot(fig1)

# -------------------- COUNTRY COMPARISON --------------------
if "country" in df_who.columns:
    st.subheader("Latest Year – Country Comparison")

    df_country = df_who[
        (df_who["indicatorcode"] == selected_indicator) &
        (df_who["year"] == latest_year)
    ].sort_values("metric_value", ascending=False)

    top_countries = df_country.head(10)

    fig2, ax2 = plt.subplots()
    ax2.bar(top_countries["country"], top_countries["metric_value"])
    ax2.set_xticklabels(top_countries["country"], rotation=45, ha="right")
    ax2.set_ylabel("Indicator Value")
    ax2.set_title(f"Top 10 Countries – {latest_year}")
    st.pyplot(fig2)

# -------------------- DATA PREVIEW --------------------
st.subheader("Filtered Data Preview")
st.dataframe(df_filtered.head(50))

# -------------------- SUCCESS --------------------
st.success("✅ WHO MongoDB Dashboard Loaded Successfully (NumericValue Used, No SQLite)")
