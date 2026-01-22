import streamlit as st
import requests
import pandas as pd
from datetime import date

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="Jurnal Guru Pro", 
    layout="wide", 
    page_icon="🎓",
    initial_sidebar_state="expanded"
)

BASE_URL = "http://127.0.0.1:8001"
MAPEL_DEFAULT = [
    "Matematika", "IPA", "IPS", "PPKn", "PAI", 
    "Basa Sunda", "Bahasa Indonesia", "Bahasa Inggris", 
    "Seni Budaya", "PJOK", "Informatika"
]

# --- CUSTOM CSS AGAR LEBIH CANTIK ---
st.markdown("""
    <style>
    /* Ubah warna background header utama */
    .stAppHeader {background-color: #f0f2f6;}
    
    /* Style untuk tombol utama */
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        font-weight: bold;
    }
    
    /* Kotak Login */
    div[data-testid="stForm"] {
        border: 2px solid #4CAF50;
        padding: 20px;
        border-radius: 15px;
    }
    
    /* Judul Halaman */
    h1 {
        color: #2E86C1;
        font-family: 'Helvetica', sans-serif;
    }
    </style>
    """, unsafe_allow_html=True)

# --- FUNGSI REQUEST ---
def req(method, endpoint, data=None, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    url = f"{BASE_URL}{endpoint}"
    try:
        if method == "GET": return requests.get(url, headers=headers)
        if method == "POST": return requests.post(url, json=data, headers=headers)
    except: return None

# --- STATE MANAGEMENT ---
if 'token' not in st.session_state: st.session_state.token = None
if 'attendance_data' not in st.session_state: st.session_state.attendance_data = pd.DataFrame()

# ==========================================
# 🔐 HALAMAN LOGIN
# ==========================================
if not st.session_state.token:
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.markdown("<h1 style='text-align: center;'>🏫 E-Jurnal Guru</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center;'>Silakan masuk untuk memulai kegiatan belajar mengajar.</p>", unsafe_allow_html=True)
        
        tab_login, tab_daftar = st.tabs(["🔑 Masuk", "📝 Daftar Guru Baru"])

        with tab_login:
            with st.form("login_form"):
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                btn_login = st.form_submit_button("🚀 Masuk Aplikasi", type="primary")
                
                if btn_login:
                    res = requests.post(f"{BASE_URL}/token", data={"username": u, "password": p})
                    if res.status_code == 200:
                        st.session_state.token = res.json()['access_token']
                        st.rerun()
                    else:
                        st.error("Username atau Password salah!")

        with tab_daftar:
            with st.form("reg_form"):
                reg_u = st.text_input("Username Baru")
                reg_n = st.text_input("Nama Lengkap")
                reg_p = st.text_input("Password", type="password")
                btn_reg = st.form_submit_button("Daftar Sekarang")
                
                if btn_reg:
                    res = req("POST", "/users", {"username": reg_u, "full_name": reg_n, "role": "guru", "password": reg_p})
                    if res and res.status_code == 200: st.success("Akun dibuat! Silakan Login.")
                    else: st.error("Gagal daftar.")

# ==========================================
# 🏫 DASHBOARD UTAMA
# ==========================================
else:
    token = st.session_state.token
    
    # --- SIDEBAR ---
    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/3135/3135715.png", width=100)
        st.title(f"Menu Guru")
        
        if st.button("🚪 Logout", type="secondary"):
            st.session_state.token = None
            st.rerun()
        
        st.markdown("---")
        st.caption("⚙️ PENGATURAN DATA")
        
        with st.expander("📂 Setup Mapel & Siswa"):
            if st.button("📥 1. Load Mapel Default"):
                for m in MAPEL_DEFAULT: req("POST", "/subjects", {"name": m}, token)
                st.toast("Mapel berhasil dimuat!", icon="✅")

            st.write("**2. Import Excel Siswa**")
            file = st.file_uploader("Upload .xlsx", type=['xlsx'], label_visibility="collapsed")
            if file and st.button("Proses File Excel"):
                try:
                    df = pd.read_excel(file)
                    if 'Nama' in df.columns and 'Kelas' in df.columns:
                        bar = st.progress(0)
                        for i, row in df.iterrows():
                            payload = {"name": str(row['Nama']), "class_name": str(row['Kelas'])}
                            req("POST", "/students", payload, token)
                            bar.progress((i + 1) / len(df))
                        st.success(f"✅ Berhasil import {len(df)} siswa!")
                    else: st.error("Format Excel Salah! (Butuh kolom: Nama, Kelas)")
                except Exception as e: st.error(f"Error: {e}")

    # --- KONTEN UTAMA ---
    st.markdown("### 📅 Dashboard Absensi & Jurnal")
    
    # Statistik Singkat (Hiasan)
    k1, k2, k3 = st.columns(3)
    k1.metric("Hari Ini", date.today().strftime("%d %b %Y"))
    k2.metric("Status Server", "Online", delta="OK")
    
    tab_input, tab_history = st.tabs(["📝 Input Kehadiran", "📊 Riwayat Mengajar"])

    # === TAB 1: INPUT ===
    with tab_input:
        subjects = req("GET", "/subjects", token=token).json() or []
        classes = req("GET", "/classes", token=token).json() or []

        if not subjects or not classes:
            st.info("👆 Silakan Import Data Siswa & Mapel di Sidebar sebelah kiri dulu ya.")
        else:
            # Container filter dengan background warna tipis
            with st.container():
                c1, c2, c3 = st.columns([1, 1, 2])
                with c1: kelas_pilih = st.selectbox("📂 Pilih Kelas", classes)
                with c2: 
                    mapel_dict = {m['name']: m['id'] for m in subjects}
                    mapel_pilih = st.selectbox("📚 Mata Pelajaran", list(mapel_dict.keys()))
                with c3: topik = st.text_input("📝 Materi / Topik Ajar")

            st.markdown("---")
            
            # Ambil data siswa jika belum ada di session atau jika kelas berubah
            if st.button("🔍 Tampilkan Siswa") or st.session_state.attendance_data.empty:
                students = req("GET", f"/students?class_name={kelas_pilih}", token=token).json()
                if students:
                    # Default Status = Hadir
                    data_awal = [{"ID": s['id'], "Nama Siswa": s['name'], "Status": "Hadir"} for s in students]
                    st.session_state.attendance_data = pd.DataFrame(data_awal)
                else:
                    st.warning("Kelas ini belum ada siswanya.")
                    st.session_state.attendance_data = pd.DataFrame()

            # FITUR TOMBOL CEPAT (QUICK ACTION)
            if not st.session_state.attendance_data.empty:
                st.subheader(f"Daftar Siswa: {kelas_pilih}")
                
                # Tombol Cepat
                col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)
                if col_btn1.button("✅ Semua Hadir"):
                    st.session_state.attendance_data['Status'] = "Hadir"
                if col_btn2.button("😷 Semua Sakit"):
                    st.session_state.attendance_data['Status'] = "Sakit"
                if col_btn3.button("🏖️ Semua Libur"):
                    st.session_state.attendance_data['Status'] = "Libur"
                if col_btn4.button("❌ Reset"):
                    st.session_state.attendance_data['Status'] = "Hadir"

                # Tabel Editor (Bisa diubah manual satu per satu juga)
                edited_df = st.data_editor(
                    st.session_state.attendance_data,
                    column_config={
                        "ID": st.column_config.NumberColumn(disabled=True),
                        "Nama Siswa": st.column_config.TextColumn(disabled=True),
                        "Status": st.column_config.SelectboxColumn(
                            "Kehadiran",
                            options=["Hadir", "Sakit", "Izin", "Alpha", "Libur"],
                            required=True,
                            width="medium"
                        )
                    },
                    hide_index=True,
                    use_container_width=True,
                    height=400,
                    key="editor_absen" # Key penting agar sinkron dengan tombol
                )

                # Tombol Simpan Besar
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("💾 SIMPAN LAPORAN & ABSENSI", type="primary"):
                    if not topik:
                        st.error("⚠️ Mohon isi Materi / Topik Pembelajaran dulu!")
                    else:
                        items = []
                        # Ambil data dari editor
                        for index, row in edited_df.iterrows():
                            items.append({"student_id": row['ID'], "status": row['Status']})
                        
                        payload = {
                            "subject_id": mapel_dict[mapel_pilih],
                            "topic": topik,
                            "students": items
                        }
                        
                        res = req("POST", "/attendance/bulk", payload, token)
                        if res and res.status_code == 200:
                            st.balloons()
                            st.success("✅ Data berhasil disimpan ke Database!")
                        else:
                            st.error("❌ Gagal menyimpan data.")

    # === TAB 2: RIWAYAT ===
    with tab_history:
        c_ref, c_spacer = st.columns([1, 5])
        with c_ref: 
            if st.button("🔄 Refresh"): st.rerun()
            
        logs = req("GET", "/attendance/recap", token=token)
        if logs and logs.status_code == 200:
            df_logs = pd.DataFrame(logs.json())
            if not df_logs.empty:
                # Styling tabel riwayat
                st.dataframe(
                    df_logs, 
                    use_container_width=True,
                    column_config={
                        "Tanggal": st.column_config.DateColumn("Tanggal", format="DD/MM/YYYY"),
                        "Status": st.column_config.TextColumn("Status", help="H=Hadir, S=Sakit, etc")
                    }
                )
            else:
                st.info("Belum ada data riwayat mengajar.")
        else:
            st.error("Gagal koneksi ke server.")