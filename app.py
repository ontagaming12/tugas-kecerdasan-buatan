import streamlit as st
import pandas as pd
import os
import random
import numpy as np
import base64
from math import radians, cos, sin, asin, sqrt

# 1. KONFIGURASI HALAMAN
st.set_page_config(page_title="SmartTripper AI", layout="wide")

# --- FUNGSI HELPER: FORMAT RUPIAH (FIX NAMEERROR) ---
def format_rupiah(val):
    return f"Rp {int(val):,}".replace(",", ".")

# --- FUNGSI TAMBAHAN: HITUNG JARAK (GIS) ---
def haversine(lon1, lat1, lon2, lat2):
    # Menghitung jarak antara dua titik koordinat dalam KM
    if pd.isna(lon1) or pd.isna(lat1) or pd.isna(lon2) or pd.isna(lat2):
        return 0.0
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    return 6371 * c # Radius bumi dalam KM

# --- FUNGSI TAMBAHAN: AI PACKING TIPS ---
def get_packing_tips(category):
    tips = {
        "Budaya": "👟 Sepatu nyaman, 📷 Kamera, 💧 Botol minum",
        "Taman Hiburan": "🧢 Topi, 👕 Baju ganti, 🧴 Sunblock, 🔋 Powerbank",
        "Cagar Alam": "🦟 Obat nyamuk, 🥾 Sepatu outdoor, 🧥 Jaket ringan",
        "Bahari": "🩱 Baju renang, 🕶️ Kacamata hitam, 🧴 Sunscreen, 👜 Tas anti air",
        "Pusat Perbelanjaan": "🛍️ Tas belanja, 💳 Kartu non-tunai, 📱 HP terisi penuh"
    }
    return tips.get(category, "👟 Perlengkapan travel standar")

# 2. FUNGSI HELPER: KONVERSI GAMBAR KE BASE64
def get_base64_image(image_path):
    if os.path.exists(image_path):
        try:
            with open(image_path, "rb") as img_file:
                return base64.b64encode(img_file.read()).decode()
        except: return None
    return None

# 3. CSS ANTI-GHOST SPACE & POSISI TOMBOL DI DALAM GRID
st.markdown("""
    <style>
    .main { background-color: #f5f7fa; }
    [data-testid="stVerticalBlock"] { gap: 0rem !important; }
    
    .place-card {
        background-color: white; 
        padding: 0px; 
        border-radius: 15px; 
        border: 1px solid #eee;
        height: 460px; 
        display: flex; 
        flex-direction: column;
        box-shadow: 0 4px 10px rgba(0,0,0,0.03); 
        margin-bottom: 25px; 
        overflow: hidden;
        transition: 0.3s;
    }
    .place-card:hover { transform: translateY(-5px); box-shadow: 0 10px 25px rgba(0,0,0,0.1); }

    .img-box { width: 100%; height: 180px; background-size: cover; background-position: center; }

    .card-content {
        padding: 15px 15px 5px 15px;
        display: flex;
        flex-direction: column;
        flex-grow: 1;
    }

    .card-title-html { 
        font-size: 1.1em; font-weight: bold; color: #003580; 
        height: 2.6em; line-height: 1.3; overflow: hidden; margin-bottom: 5px;
    }
    
    .card-info-html { color: #666; font-size: 0.85em; }
    
    .price-text-html { color: #e67e22; font-weight: bold; font-size: 1.2em; margin-top: auto; margin-bottom: 10px; }

    .button-container {
        padding: 0 15px 15px 15px;
        background-color: white; 
        margin-top: -15px; 
    }

    div.stButton > button {
        width: 100% !important;
        background: linear-gradient(135deg, #003580 0%, #0056b3 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 25px !important; 
        font-weight: bold !important;
        font-size: 0.9em !important;
        height: 38px !important;
        transition: 0.3s !important;
    }
    
    div.stButton > button:hover {
        background: linear-gradient(135deg, #0056b3 0%, #003580 100%) !important;
        transform: scale(1.02);
    }
    </style>
    """, unsafe_allow_html=True)

# 4. LOAD DATA
@st.cache_data
def load_data():
    try:
        data = pd.read_csv('tourism_with_id.csv', sep=';', engine='python')
        data.columns = [c.strip() for c in data.columns]
        data['Lat'] = pd.to_numeric(data['Lat'], errors='coerce')
        data['Long'] = pd.to_numeric(data['Long'], errors='coerce')
        return data.dropna(subset=['Place_Name'])
    except Exception as e:
        st.error(f"Error Membaca CSV: {e}")
        return pd.DataFrame()

# 5. LOGIKA GENETIKA
def genetic_algorithm(df_kota, budget, n=4):
    pool = df_kota.to_dict('records')
    if len(pool) < n: return pool
    populasi = [random.sample(pool, n) for _ in range(50)]
    best_route = None
    max_rating = -1
    for route in populasi:
        total_p = sum(item['Price'] for item in route)
        if total_p <= budget:
            total_r = sum(item['Rating'] for item in route)
            if total_r > max_rating:
                max_rating = total_r
                best_route = route
    if not best_route:
        best_route = sorted(populasi, key=lambda x: sum(i['Price'] for i in x))[0]
    return best_route

# 6. FUNGSI RENDER KARTU
def render_card(item, key_suffix):
    this_item = item.copy()
    pid = str(this_item['Place_Id']).strip()
    img_path = f"asset/{pid}.jpg" if os.path.exists(f"asset/{pid}.jpg") else f"asset/{pid}.JPG"
    b64_data = get_base64_image(img_path)
    img_style = f"background-image: url('data:image/jpeg;base64,{b64_data}');" if b64_data else "background-color: #eee;"
    
    st.markdown(f'''
    <div class="place-card">
        <div class="img-box" style="{img_style}"></div>
        <div class="card-content">
            <div>
                <div class="card-title-html">{this_item["Place_Name"]}</div>
                <div class="card-info-html">{this_item["Category"]} | ⭐ {this_item["Rating"]}</div>
            </div>
            <div class="price-text-html">{format_rupiah(this_item["Price"])}</div>
        </div>
    ''', unsafe_allow_html=True)
    
    st.markdown('<div class="button-container">', unsafe_allow_html=True)
    if st.button(f"Lihat Detail ➜", key=f"btn_nested_{pid}_{key_suffix}"):
        st.session_state.selected_item = this_item
        st.session_state.page = 'detail'
        st.rerun()
    st.markdown('</div></div>', unsafe_allow_html=True)

# --- APP FLOW ---
if 'page' not in st.session_state: st.session_state.page = 'home'
if 'result' not in st.session_state: st.session_state.result = None

df = load_data()

if st.session_state.page == 'home':
    st.markdown("<h1 style='text-align: center; color: #003580;'>🌴 SmartTripper AI</h1>", unsafe_allow_html=True)
    
    if not df.empty:
        with st.sidebar:
            st.header("⚙️ Rencana Trip")
            list_kota = sorted(df['City'].unique())
            kota = st.selectbox("Pilih Kota:", list_kota, index=list_kota.index("Jakarta") if "Jakarta" in list_kota else 0)
            budget = st.number_input("Budget Maks (Rp):", min_value=0, value=500000, step=50000)
            
            if st.button("🚀 Generate Rute AI"):
                df_kota = df[df['City'] == kota]
                st.session_state.result = genetic_algorithm(df_kota, budget)
                st.session_state.kota_pilihan = kota
                st.rerun()

        if st.session_state.result:
            st.subheader(f"✨ Rute & GIS Intelligence ({st.session_state.kota_pilihan})")
            with st.expander("📊 Detail Rute Perjalanan & Barang Bawaan", expanded=True):
                route_data = st.session_state.result
                for i in range(len(route_data)):
                    st.markdown(f"**{i+1}. {route_data[i]['Place_Name']}**")
                    st.caption(f"🎒 Bawa: {get_packing_tips(route_data[i]['Category'])}")
                    if i < len(route_data) - 1:
                        dist = haversine(route_data[i]['Long'], route_data[i]['Lat'], 
                                         route_data[i+1]['Long'], route_data[i+1]['Lat'])
                        st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;⬇️ *Jarak ke lokasi berikutnya: ± {dist:.2f} KM*")
            
            cols_ai = st.columns(4)
            for i, item in enumerate(st.session_state.result):
                with cols_ai[i % 4]:
                    render_card(item, "ai")
            st.divider()

        st.subheader(f"📍 Semua Destinasi Wisata di {kota}")
        data_katalog = df[df['City'] == kota].to_dict('records')
        for i in range(0, len(data_katalog), 4):
            cols = st.columns(4)
            for j in range(4):
                if i + j < len(data_katalog):
                    with cols[j]:
                        render_card(data_katalog[i + j], "kat")

elif st.session_state.page == 'detail':
    if st.button("⬅ Kembali ke Beranda"):
        st.session_state.page = 'home'
        st.rerun()
    
    item = st.session_state.selected_item
    if item:
        st.divider()
        c1, c2 = st.columns([1, 2])
        with c1:
            pid = str(item['Place_Id']).strip()
            img_path = f"asset/{pid}.jpg" if os.path.exists(f"asset/{pid}.jpg") else f"asset/{pid}.JPG"
            if os.path.exists(img_path): st.image(img_path, use_container_width=True)
        with c2:
            st.header(item['Place_Name'])
            st.subheader(f"💰 {format_rupiah(item['Price'])}")
            st.write(f"**🎒 Barang Wajib:** {get_packing_tips(item['Category'])}")
            st.write(f"**Kategori:** {item['Category']} | **Rating:** ⭐ {item['Rating']}")
            st.markdown("---")
            st.markdown("### 📝 Deskripsi")
            st.write(item['Description'])