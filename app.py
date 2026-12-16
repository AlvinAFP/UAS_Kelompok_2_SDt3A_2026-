import os
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(
    page_title="KentangTech",
    layout="wide",
)

st.title("KentangTech : Komparasi CPU/GPU & Simulator Performa")
st.markdown(
    "Platform komparasi **CPU & GPU (Desktop/Laptop)** berbasis database PassMark serta "
    "**Simulator Evaluasi Performa & Value Komputer**."
)

@st.cache_data
def load_hardware_excel(file_source):
    xl = pd.ExcelFile(file_source)
    return {
        "CPU Desktop": xl.parse("CPU Desktop"),
        "GPU Desktop": xl.parse("GPU Desktop"),
        "CPU Laptop": xl.parse("CPU Laptop"),
        "GPU Laptop": xl.parse("GPU Laptop"),
    }


def proses_evaluasi(dataframe):
    df_proc = dataframe.copy()
    skor_ram = (df_proc["RAM_GB"] / 32.0) * 100
    skor_storage = (df_proc["Storage_GB"] / 1024.0) * 100
    df_proc["Performa_Score"] = (
        (df_proc["CPU_Score"] * 0.40)
        + (df_proc["GPU_Score"] * 0.30)
        + (skor_ram.clip(upper=100) * 0.20)
        + (skor_storage.clip(upper=100) * 0.10)
    ).round(1)
    df_proc["Value_Score"] = (df_proc["Performa_Score"] / df_proc["Harga_Juta"]).round(2)

    def klasifikasi(row):
        if row["GPU_Score"] >= 70 and row["RAM_GB"] >= 16:
            return "Heavy / Gaming / AI"
        elif row["RAM_GB"] >= 16:
            return "Productivity / Coding"
        return "Office & Dasar"

    df_proc["Kategori"] = df_proc.apply(klasifikasi, axis=1)
    return df_proc

st.sidebar.header(" Sumber Database Hardware")

default_xlsx_path = "database_gpu_cpu_lengkap.xlsx"
uploaded_xlsx = st.sidebar.file_uploader(
    "Upload Database CPU/GPU (.xlsx)",
    type=["xlsx"],
    help="Gunakan file database_gpu_cpu_lengkap.xlsx jika tidak berada di folder yang sama.",
)

hw_db = None
if uploaded_xlsx is not None:
    hw_db = load_hardware_excel(uploaded_xlsx)
elif os.path.exists(default_xlsx_path):
    hw_db = load_hardware_excel(default_xlsx_path)

if "saved_builds" not in st.session_state:
    st.session_state["saved_builds"] = []

tab1, tab2 = st.tabs(
    [
        "Komparasi CPU & GPU",
        "Simulator Evaluasi Komputer",
    ]
)

with tab1:
    if hw_db is None:
        st.warning(
            "Database Excel (`database_gpu_cpu_lengkap.xlsx`) belum ditemukan di folder kerja. "
            "Silakan unggah file `.xlsx` melalui sidebar di sebelah kiri."
        )
    else:
        kategori_hw = st.radio(
            "Pilih Kategori Database Hardware:",
            ["CPU Desktop", "GPU Desktop", "CPU Laptop", "GPU Laptop"],
            horizontal=True,
        )
        df_hw = hw_db[kategori_hw].copy()

        # Filter baris
        f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
        search_q = f1.text_input("Cari Model / Arsitektur", "")
        brands = ["Semua"] + sorted(df_hw["Merek"].dropna().unique().tolist())
        sel_brand = f2.selectbox("Merek", brands)
        tiers = ["Semua", "Flagship", "High-end", "Mid-range", "Entry", "Legacy"]
        sel_tier = f3.selectbox("Tier", tiers)
        min_year = int(df_hw["Tahun Rilis"].min())
        max_year = int(df_hw["Tahun Rilis"].max())
        sel_year = f4.number_input("Tahun Min", min_value=min_year, max_value=max_year, value=2018)

        df_hw_filt = df_hw[df_hw["Tahun Rilis"] >= sel_year]
        if sel_brand != "Semua":
            df_hw_filt = df_hw_filt[df_hw_filt["Merek"] == sel_brand]
        if sel_tier != "Semua":
            df_hw_filt = df_hw_filt[df_hw_filt["Tier"] == sel_tier]
        if search_q.strip():
            mask = (
                df_hw_filt["Model"].astype(str).str.contains(search_q, case=False, na=False)
                | df_hw_filt["Arsitektur"].astype(str).str.contains(search_q, case=False, na=False)
                | df_hw_filt["Seri"].astype(str).str.contains(search_q, case=False, na=False)
            )
            df_hw_filt = df_hw_filt[mask]

        # Head-to-Head Comparator
        st.subheader("Komparasi Head-to-Head (Pilih hingga 4 Model)")
        model_options = df_hw["Model"].tolist()
        default_cmp = model_options[:2] if len(model_options) >= 2 else model_options
        selected_models = st.multiselect(
            "Pilih model untuk dibandingkan:",
            options=model_options,
            default=default_cmp,
            max_selections=4,
        )

        if selected_models:
            df_cmp = df_hw[df_hw["Model"].isin(selected_models)].copy()
            c_chart, c_tbl = st.columns([5, 7])
            with c_chart:
                fig_cmp, ax_cmp = plt.subplots(figsize=(6, 3.8))
                ax_cmp.barh(df_cmp["Model"], df_cmp["Skor Overall (0-100)"], color="#2b7bba")
                ax_cmp.set_xlim(0, 100)
                ax_cmp.set_xlabel("Skor Overall (0 - 100)")
                ax_cmp.set_title("Perbandingan Skor Overall")
                st.pyplot(fig_cmp)
            with c_tbl:
                st.dataframe(df_cmp.set_index("Model").T, use_container_width=True)

        st.divider()
        st.subheader(f"Top 10 & Tabel {kategori_hw} ({len(df_hw_filt)} Model)")
        if not df_hw_filt.empty:
            top10 = df_hw_filt.sort_values("Skor Overall (0-100)", ascending=False).head(10)
            fig_top, ax_top = plt.subplots(figsize=(9, 4))
            top10_rev = top10.iloc[::-1]
            ax_top.barh(top10_rev["Model"], top10_rev["Skor Overall (0-100)"], color="#2b7bba")
            ax_top.set_xlim(0, 100)
            ax_top.set_xlabel("Skor Overall (0 - 100)")
            st.pyplot(fig_top)

            st.dataframe(
                df_hw_filt.sort_values("Skor Overall (0-100)", ascending=False),
                use_container_width=True,
            )
            csv_hw = df_hw_filt.to_csv(index=False).encode("utf-8")
            st.download_button(
                f"Unduh Data {kategori_hw} (CSV)",
                csv_hw,
                f"database_{kategori_hw.lower().replace(' ', '_')}.csv",
                "text/csv",
            )
        else:
            st.info("Tidak ada model yang cocok dengan kriteria filter.")

with tab2:
    st.subheader("Simulator Evaluasi Performa & Bottleneck Komputer")
    sim_col1, sim_col2 = st.columns(2)
    platform_mode = sim_col1.radio("Tipe Perangkat:", ["PC Desktop", "Laptop"], horizontal=True)
    input_mode = sim_col2.radio(
        "Mode Input CPU & GPU:",
        ["Pilih dari Database", "Slider Manual"] if hw_db is not None else ["Slider Manual"],
        horizontal=True,
    )

    c1, c2 = st.columns(2)
    nama_dev = c1.text_input("Nama Rakitan / Perangkat", "PC / Laptop Saya")
    harga_dev = c2.number_input("Estimasi Harga Total (Juta Rp)", 2.0, 150.0, 15.0, step=0.5)

    cpu_tdp = 65
    gpu_tdp = 115

    if input_mode == "Pilih dari Database" and hw_db is not None:
        cpu_key = "CPU Desktop" if platform_mode == "PC Desktop" else "CPU Laptop"
        gpu_key = "GPU Desktop" if platform_mode == "PC Desktop" else "GPU Laptop"
        df_c = hw_db[cpu_key]
        df_g = hw_db[gpu_key]

        sel_cpu_name = c1.selectbox("Pilih Processor (CPU)", df_c["Model"].tolist())
        sel_gpu_name = c2.selectbox("Pilih Kartu Grafis (GPU)", df_g["Model"].tolist())

        cpu_row = df_c[df_c["Model"] == sel_cpu_name].iloc[0]
        gpu_row = df_g[df_g["Model"] == sel_gpu_name].iloc[0]

        cpu_dev = min(round(float(cpu_row["Skor Overall (0-100)"]) * 1.15), 100)
        gpu_dev = min(round(float(gpu_row["Skor Overall (0-100)"]) * 1.10), 100)
        cpu_tdp = float(cpu_row["TDP (W)" if platform_mode == "PC Desktop" else "TDP (W, tipikal)"] or 45)
        gpu_tdp = float(gpu_row["TDP (W)" if platform_mode == "PC Desktop" else "TGP maks (W)"] or 100)
        c1.caption(f"Skor CPU terhitung: **{cpu_dev}/100** · TDP: {int(cpu_tdp)}W")
        c2.caption(f"Skor GPU terhitung: **{gpu_dev}/100** · TDP/TGP: {int(gpu_tdp)}W")
    else:
        cpu_dev = c1.slider("Estimasi Skor CPU (1-100)", 10, 100, 70)
        gpu_dev = c2.slider("Estimasi Skor GPU (1-100)", 10, 100, 50)

    ram_dev = c1.selectbox("Kapasitas RAM (GB)", [4, 8, 16, 32, 64, 128], index=2)
    ssd_dev = c2.selectbox("Kapasitas SSD (GB)", [256, 512, 1024, 2048, 4096], index=1)

    custom_df = pd.DataFrame(
        [
            {
                "Tipe": platform_mode,
                "Nama": nama_dev,
                "CPU_Score": cpu_dev,
                "GPU_Score": gpu_dev,
                "RAM_GB": ram_dev,
                "Storage_GB": ssd_dev,
                "Harga_Juta": harga_dev,
            }
        ]
    )
    res = proses_evaluasi(custom_df).iloc[0]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Skor Performa", f"{res['Performa_Score']} / 100")
    m2.metric("Value Score", f"{res['Value_Score']} / Jt")
    m3.metric("Kategori", res["Kategori"])
    total_watt = int(cpu_tdp + gpu_tdp + (75 if platform_mode == "PC Desktop" else 25))
    rec_psu = int(((total_watt * 1.35 + 49) // 50) * 50)
    m4.metric("Estimasi Daya", f"{total_watt} W", f"Saran PSU: {rec_psu}W" if platform_mode == "PC Desktop" else "Adaptor")

    diff = cpu_dev - gpu_dev
    if abs(diff) <= 18:
        st.success(f"**Kombinasi Seimbang:** CPU ({cpu_dev}) dan GPU ({gpu_dev}) selaras tanpa bottleneck berarti.")
    elif diff < -18:
        st.warning(f"**Potensi CPU Bottleneck:** GPU ({gpu_dev}) jauh lebih kencang dari CPU ({cpu_dev}). Pertimbangkan upgrade CPU.")
    else:
        st.info(f"**Fokus CPU / Produktivitas:** CPU ({cpu_dev}) unggul jauh di atas GPU ({gpu_dev}), cocok untuk coding & multitasking.")

    b1, b2 = st.columns([3, 1])
    if b1.button("Simpan Rakitan ke Perbandingan"):
        st.session_state["saved_builds"].append(res.to_dict())
        st.success(f"'{nama_dev}' berhasil disimpan!")
    if st.session_state["saved_builds"] and b2.button("Hapus Riwayat"):
        st.session_state["saved_builds"] = []
        st.rerun()

    if st.session_state["saved_builds"]:
        st.divider()
        st.subheader("Perbandingan Rakitan Tersimpan")
        df_saved = pd.DataFrame(st.session_state["saved_builds"]).sort_values("Value_Score", ascending=False)
        st.dataframe(df_saved, use_container_width=True)
        csv_sim = df_saved.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Unduh Hasil Simulasi (CSV)",
            csv_sim,
            "hasil_simulasi_performa.csv",
            "text/csv",
        )
