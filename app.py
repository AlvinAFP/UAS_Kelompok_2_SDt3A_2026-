import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="SpecMetric - Evaluasi Laptop", layout="wide")

# 1. Load Data Default atau Upload CSV
st.title("KentangTech : Evaluasi Performa & Value Perangkat")
st.markdown("Analisis komparasi spesifikasi, skor performa, dan efisiensi harga laptop.")

@st.cache_data
def load_default_data():
    data = {
        "Brand": ["Lenovo", "ASUS", "Acer", "Apple", "HP", "MSI", "Dell", "Axioo"],
        "Model": ["IdeaPad Slim 5", "TUF Gaming A15", "Aspire Lite 14", "MacBook Air M2", "Victus 15", "Modern 14", "Inspiron 14", "Pongo 725"],
        "CPU_Score": [68, 85, 52, 88, 82, 65, 70, 80],
        "GPU_Score": [35, 82, 25, 70, 78, 30, 40, 75],
        "RAM_GB": [16, 16, 8, 16, 16, 8, 16, 16],
        "Storage_GB": [512, 512, 512, 512, 1024, 512, 512, 512],
        "Harga_Juta": [10.5, 14.8, 6.8, 16.5, 13.2, 8.2, 11.5, 10.9]
    }
    return pd.DataFrame(data)

# Sidebar: Filter & Upload Data
st.sidebar.header("⚙️ Pengaturan & Data")
uploaded_file = st.sidebar.file_uploader("Upload Dataset Laptop (CSV)", type=["csv"])
df = pd.read_csv(uploaded_file) if uploaded_file is not None else load_default_data()

max_budget = st.sidebar.slider("Maksimal Budget (Juta Rp)", 5.0, 30.0, 20.0, step=0.5)
min_ram = st.sidebar.selectbox("Minimal RAM (GB)", [4, 8, 16, 32], index=1)

# 2. Pengolahan Data (Perhitungan Skor & Klasifikasi)
def proses_evaluasi(dataframe):
    df_proc = dataframe.copy()
    # Bobot Skor Performa (0-100)
    skor_ram = (df_proc["RAM_GB"] / 32.0) * 100
    skor_storage = (df_proc["Storage_GB"] / 1024.0) * 100
    df_proc["Performa_Score"] = (
        (df_proc["CPU_Score"] * 0.40) +
        (df_proc["GPU_Score"] * 0.30) +
        (skor_ram.clip(upper=100) * 0.20) +
        (skor_storage.clip(upper=100) * 0.10)
    ).round(1)
    
    # Value Score (Performa per 1 Juta Rupiah)
    df_proc["Value_Score"] = (df_proc["Performa_Score"] / df_proc["Harga_Juta"]).round(2)
    
    # Klasifikasi Otomatis
    def klasifikasi(row):
        if row["GPU_Score"] >= 70 and row["RAM_GB"] >= 16:
            return "Heavy / Gaming / AI"
        elif row["RAM_GB"] >= 16:
            return "Productivity / Coding"
        return "Office & Dasar"
        
    df_proc["Kategori"] = df_proc.apply(klasifikasi, axis=1)
    return df_proc

df_hasil = proses_evaluasi(df)
df_filtered = df_hasil[(df_hasil["Harga_Juta"] <= max_budget) & (df_hasil["RAM_GB"] >= min_ram)]

# 3. KPI Ringkasan
col1, col2, col3 = st.columns(3)
if not df_filtered.empty:
    best_perf = df_filtered.loc[df_filtered["Performa_Score"].idxmax()]
    best_val = df_filtered.loc[df_filtered["Value_Score"].idxmax()]
    col1.metric("Jumlah Perangkat Sesuai", f"{len(df_filtered)} Unit")
    col2.metric("Performa Tertinggi", f"{best_perf['Brand']} {best_perf['Model']}", f"Skor: {best_perf['Performa_Score']}")
    col3.metric("Paling Worth It (Value)", f"{best_val['Brand']} {best_val['Model']}", f"Value: {best_val['Value_Score']}")

# 4. Tab Menu Utama
tab1, tab2, tab3 = st.tabs(["📊 Visualisasi & Ranking", "🧮 Simulator Evaluasi Custom", "📋 Data Hasil Olahan"])

with tab1:
    st.subheader("Perbandingan Skor Performa vs Harga")
    if not df_filtered.empty:
        fig, ax = plt.subplots(figsize=(8, 4))
        df_sorted = df_filtered.sort_values("Performa_Score", ascending=True)
        ax.barh(df_sorted["Brand"] + " " + df_sorted["Model"], df_sorted["Performa_Score"], color="#2b7bba")
        ax.set_xlabel("Skor Performa (0 - 100)")
        ax.set_xlim(0, 100)
        st.pyplot(fig)
    else:
        st.warning("Tidak ada perangkat yang sesuai kriteria filter.")

with tab2:
    st.subheader("Uji Spesifikasi Perangkat Kamu")
    c1, c2 = st.columns(2)
    nama_dev = c1.text_input("Nama Perangkat", "Laptop Saya")
    harga_dev = c2.number_input("Harga (Juta Rp)", 3.0, 50.0, 10.0)
    cpu_dev = c1.slider("Estimasi Skor CPU (1-100)", 10, 100, 70)
    gpu_dev = c2.slider("Estimasi Skor GPU (1-100)", 10, 100, 50)
    ram_dev = c1.selectbox("Kapasitas RAM (GB)", [4, 8, 16, 32, 64], index=2)
    ssd_dev = c2.selectbox("Kapasitas SSD (GB)", [256, 512, 1024, 2048], index=1)
    
    if st.button("Hitung Evaluasi"):
        custom_df = pd.DataFrame([{
            "Brand": "Custom", "Model": nama_dev, "CPU_Score": cpu_dev,
            "GPU_Score": gpu_dev, "RAM_GB": ram_dev, "Storage_GB": ssd_dev, "Harga_Juta": harga_dev
        }])
        res = proses_evaluasi(custom_df).iloc[0]
        st.success(f"**Hasil Evaluasi {nama_dev}:** Skor Performa = **{res['Performa_Score']}** | Value Score = **{res['Value_Score']}** | Kategori: **{res['Kategori']}**")

with tab3:
    st.subheader("Tabel Hasil Pengolahan Data")
    st.dataframe(df_filtered.sort_values("Value_Score", ascending=False), use_container_width=True)
    csv_download = df_filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Unduh Hasil Analisis (CSV)", csv_download, "hasil_evaluasi_laptop.csv", "text/csv")
