import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# =========================================================================
# 1. KONFIGURASI HALAMAN & STYLE
# =========================================================================
st.set_page_config(page_title="AI Student Impact Refined Dashboard", layout="wide")

st.markdown("""
    <style>
    .kpi-box {
        background-color: #f8f9fa; padding: 20px; border-radius: 10px;
        border-left: 5px solid #1a365d; text-align: center;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.05);
    }
    .kpi-title { font-size: 13px; color: #6c757d; font-weight: bold; text-transform: uppercase; }
    .kpi-value { font-size: 26px; color: #1a365d; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# =========================================================================
# 2. PIPELINE DATA
# =========================================================================
@st.cache_data
def load_data():
    df = pd.read_csv('ai_student_impact_clean_latest.csv')
    df['Delta_GPA'] = df['Post_Semester_GPA'] - df['Pre_Semester_GPA']
    df['AI_Usage_Segment'] = pd.cut(
        df['Weekly_GenAI_Hours'], bins=[-1, 5, 15, 40], 
        labels=['Light User', 'Moderate User', 'Heavy User']
    )
    return df

df_base = load_data()

# =========================================================================
# 3. SIDEBAR FILTER
# =========================================================================
st.sidebar.title("🎛️ Panel Kontrol Filter")
st.sidebar.markdown("---")

selected_majors = st.sidebar.multiselect(
    "1. Rumpun Jurusan", options=sorted(df_base['Major_Category'].unique()), 
    default=list(df_base['Major_Category'].unique())
)

year_order = ['Freshman', 'Sophomore', 'Junior', 'Senior', 'Graduate']
selected_years = st.sidebar.multiselect(
    "2. Tahun Studi", options=year_order, default=year_order
)

all_policies = ['All Policies'] + list(df_base['Institutional_Policy'].unique())
selected_policy = st.sidebar.radio("3. Kebijakan Institusi", options=all_policies, index=0)

# Reaktif Filter Prosedur
df_filtered = df_base[
    (df_base['Major_Category'].isin(selected_majors)) & 
    (df_base['Year_of_Study'].isin(selected_years))
]
if selected_policy != 'All Policies':
    df_filtered = df_filtered[df_filtered['Institutional_Policy'] == selected_policy]

# =========================================================================
# MAIN DASHBOARD ELEMEN
# =========================================================================
st.title("📊 Dashboard Analisis Karakteristik & Risiko GenAI Mahasiswa")
st.markdown("Dashboard ini telah disesuaikan untuk memuat seluruh distribusi parameter prestasi, tren komposisi angkatan, dan matriks profil risiko mental.")
st.markdown("---")

if df_filtered.empty:
    st.warning("⚠️ Kombinasi filter kosong. Silakan sesuaikan kembali filter Anda.")
else:
    # --- KARTU KPI UTAMA ---
    kpi_col1, kpi_col2, kpi_col3 = st.columns(3)
    with kpi_col1:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">Rata-rata IPK</div><div class="kpi-value">{df_filtered["Post_Semester_GPA"].mean():.2f}</div></div>', unsafe_allow_html=True)
    with kpi_col2:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">Rata-rata Retensi Keahlian</div><div class="kpi-value">{df_filtered["Skill_Retention_Score"].mean():.1f}%</div></div>', unsafe_allow_html=True)
    with kpi_col3:
        pct_burnout = (len(df_filtered[df_filtered['Burnout_Risk_Level']=='High']) / len(df_filtered)) * 100
        st.markdown(f'<div class="kpi-box" style="border-left-color:#c53030;"><div class="kpi-title">Rasio High Burnout Risk</div><div class="kpi-value" style="color:#c53030;">{pct_burnout:.1f}%</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # =========================================================================
    # KELOMPOK VISUALISASI UTAMA (MEMENUHI 4 KEBUTUHAN BARU)
    # =========================================================================
    row1_col1, row1_col2 = st.columns(2)

    # VISUALISASI 1: Distribusi GPA Pre vs Post per Major_Category
    with row1_col1:
        st.subheader("1. Perbandingan Nilai Capaian IPK (Pre vs Post) per Jurusan")
        gpa_comp = df_filtered.groupby('Major_Category')[['Pre_Semester_GPA', 'Post_Semester_GPA']].mean().reset_index()
        fig1 = go.Figure()
        fig1.add_trace(go.Bar(x=gpa_comp['Major_Category'], y=gpa_comp['Pre_Semester_GPA'], name='Pre-Semester GPA', marker_color='#cbd5e0'))
        fig1.add_trace(go.Bar(x=gpa_comp['Major_Category'], y=gpa_comp['Post_Semester_GPA'], name='Post-Semester GPA', marker_color='#1a365d'))
        fig1.update_layout(barmode='group', height=350, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig1, use_container_width=True)

    # VISUALISASI 2: Distribusi Burnout_Risk_Level per Institutional_Policy
    with row1_col2:
        st.subheader("2. Distribusi Tingkat Risiko Burnout Berdasarkan Kebijakan")
        burnout_policy = df_filtered.groupby(['Institutional_Policy', 'Burnout_Risk_Level']).size().reset_index(name='Count')
        fig2 = px.bar(
            burnout_policy, x='Institutional_Policy', y='Count', color='Burnout_Risk_Level',
            barmode='stack', color_discrete_map={'Low': '#2f855a', 'Medium': '#ecc94b', 'High': '#c53030'}
        )
        fig2.update_layout(height=350, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    row2_col1, row2_col2 = st.columns(2)

    # VISUALISASI 3: Tren/komposisi penggunaan AI per Year_of_Study
    with row2_col1:
        st.subheader("3. Komposisi Profil Segmen Penggunaan AI per Tahun Studi")
        ai_comp = df_filtered.groupby(['Year_of_Study', 'AI_Usage_Segment'], observed=False).size().reset_index(name='Total')
        # Urutkan berdasarkan tata kronologis kuliah
        ai_comp['Year_of_Study'] = pd.Categorical(ai_comp['Year_of_Study'], categories=year_order, ordered=True)
        ai_comp = ai_comp.sort_values('Year_of_Study')
        
        fig3 = px.bar(
            ai_comp, x='Year_of_Study', y='Total', color='AI_Usage_Segment', barmode='relative',
            color_discrete_map={'Light User': '#a0aec0', 'Moderate User': '#3182ce', 'Heavy User': '#e53e3e'}
        )
        fig3.update_layout(height=350, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig3, use_container_width=True)

    # VISUALISASI 4: Profil risiko mahasiswa berdasarkan AI dependency dan burnout risk
    with row2_col2:
        st.subheader("4. Profil Risiko Ketergantungan AI vs Tingkat Burnout")
        fig4 = px.box(
            df_filtered, x='Burnout_Risk_Level', y='Perceived_AI_Dependency',
            color='Burnout_Risk_Level', category_orders={"Burnout_Risk_Level": ["Low", "Medium", "High"]},
            color_discrete_map={'Low': '#2f855a', 'Medium': '#ecc94b', 'High': '#c53030'},
            labels={'Perceived_AI_Dependency': 'Skala Ketergantungan AI (1-5)', 'Burnout_Risk_Level': 'Risiko Burnout'}
        )
        fig4.update_layout(height=350, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig4, use_container_width=True)

    # VISUALISASI 5: Pelengkap Matriks Komparasi Efisiensi (Sweet Spot Scatter)
    st.markdown("---")
    st.subheader("5. Peta Sebaran Detail: Jam Penggunaan AI Mingguan vs Retensi Kompetensi Mandiri")
    fig5 = px.scatter(
        df_filtered.sample(min(1000, len(df_filtered)), random_state=42), 
        x='Weekly_GenAI_Hours', y='Skill_Retention_Score', color='Burnout_Risk_Level',
        color_discrete_map={'Low': '#2f855a', 'Medium': '#ecc94b', 'High': '#c53030'}, opacity=0.7
    )
    fig5.add_hline(y=75, line_dash="dash", line_color="red", annotation_text="Batas Aman Kelulusan Retensi (75%)")
    fig5.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig5, use_container_width=True)