import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path("vardiyaplan.db")
CRITERIA = [
    "Uyku uygunluğu",
    "Vardiyalar arası dinlenme",
    "İş çıktısı",
    "Fazla mesai yükü",
    "Vardiya tercihi uyumu",
    "İş kalitesi",
]
BENEFIT = [True, True, True, False, True, True]
RI = {1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}

st.set_page_config(page_title="VardiyaPlan", page_icon="🕒", layout="wide")

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            shift TEXT NOT NULL,
            preferred_shift TEXT NOT NULL,
            work_hours REAL NOT NULL,
            sleep_hours REAL NOT NULL,
            sleep_quality INTEGER NOT NULL,
            rest_hours REAL NOT NULL,
            recovery_gap REAL NOT NULL,
            overtime_hours REAL NOT NULL,
            output_score REAL NOT NULL,
            quality_score REAL NOT NULL
        )
    """)
    con.commit()
    return con

def load_data():
    con = db()
    df = pd.read_sql_query("SELECT * FROM employees ORDER BY date DESC, name", con)
    con.close()
    return df

def add_record(values):
    con = db()
    con.execute("""
        INSERT INTO employees
        (name,date,shift,preferred_shift,work_hours,sleep_hours,sleep_quality,
         rest_hours,recovery_gap,overtime_hours,output_score,quality_score)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, values)
    con.commit()
    con.close()

def clear_records():
    con = db()
    con.execute("DELETE FROM employees")
    con.commit()
    con.close()

def sleep_score(hours, quality):
    # 7-9 saat hedef aralığı örnektir; kişisel/klinik değerlendirme değildir.
    if 7 <= hours <= 9:
        duration = 100
    elif hours < 7:
        duration = max(0, 100 - (7 - hours) * 18)
    else:
        duration = max(0, 100 - (hours - 9) * 12)
    quality_score = (quality - 1) * 25
    return 0.7 * duration + 0.3 * quality_score

def recovery_score(hours):
    # 12 saat ve üzeri 100'e sabitlenir. Kurumun kendi güvenlik eşiği ayrıca tanımlanmalıdır.
    return min(max(hours, 0) / 12 * 100, 100)

def make_pairwise(judgements):
    n = len(CRITERIA)
    matrix = np.ones((n, n), dtype=float)
    k = 0
    for i in range(n):
        for j in range(i + 1, n):
            value = judgements[k]
            matrix[i, j] = value if value > 0 else 1 / abs(value)
            matrix[j, i] = 1 / matrix[i, j]
            k += 1
    return matrix

def ahp_weights(matrix):
    vals, vecs = np.linalg.eig(matrix)
    idx = np.argmax(vals.real)
    lam = vals[idx].real
    weights = np.abs(vecs[:, idx].real)
    weights = weights / weights.sum()
    n = matrix.shape[0]
    ci = (lam - n) / (n - 1) if n > 1 else 0
    cr = ci / RI.get(n, 1.49) if n > 2 else 0
    return weights, float(lam), float(ci), float(cr)

def topsis(df, weights):
    work = df.copy()
    work["Uyku uygunluğu"] = [
        sleep_score(h, q) for h, q in zip(work.sleep_hours, work.sleep_quality)
    ]
    work["Vardiyalar arası dinlenme"] = work["recovery_gap"].apply(recovery_score)
    work["İş çıktısı"] = work["output_score"]
    work["Fazla mesai yükü"] = work["overtime_hours"]
    work["Vardiya tercihi uyumu"] = np.where(
        work["shift"] == work["preferred_shift"], 100, 0
    )
    work["İş kalitesi"] = work["quality_score"]

    X = work[CRITERIA].astype(float).to_numpy()
    denom = np.sqrt((X ** 2).sum(axis=0))
    denom[denom == 0] = 1
    R = X / denom
    V = R * weights

    ideal_best = np.array([
        V[:, j].max() if BENEFIT[j] else V[:, j].min()
        for j in range(len(CRITERIA))
    ])
    ideal_worst = np.array([
        V[:, j].min() if BENEFIT[j] else V[:, j].max()
        for j in range(len(CRITERIA))
    ])
    d_best = np.sqrt(((V - ideal_best) ** 2).sum(axis=1))
    d_worst = np.sqrt(((V - ideal_worst) ** 2).sum(axis=1))
    denom_c = d_best + d_worst
    closeness = np.divide(d_worst, denom_c, out=np.zeros_like(d_worst), where=denom_c != 0)
    work["TOPSIS karar puanı"] = closeness * 100
    work["Uyku uygunluğu"] = work["Uyku uygunluğu"].round(1)
    work["Vardiyalar arası dinlenme"] = work["Vardiyalar arası dinlenme"].round(1)
    work["TOPSIS karar puanı"] = work["TOPSIS karar puanı"].round(2)
    return work.sort_values("TOPSIS karar puanı", ascending=False)

st.title("🕒 VardiyaPlan")
st.caption("Personel vardiya, uyku, dinlenme ve iş çıktısı için AHP-TOPSIS karar destek prototipi")

with st.sidebar:
    st.header("Proje menüsü")
    st.write("1. Personel kaydı\n2. AHP kriter ağırlıkları\n3. TOPSIS sıralaması\n4. Raporlama")
    st.divider()
    st.caption("Bu uygulama eğitim/prototip amaçlıdır. Tıbbi uygunluk veya yasal çalışma süresi kararı vermez.")

tab1, tab2, tab3, tab4 = st.tabs(["Personel kaydı", "AHP ağırlıkları", "TOPSIS analizi", "Veri ve rapor"])

with tab1:
    st.subheader("Yeni personel vardiya kaydı")
    with st.form("employee_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        name = c1.text_input("Personel adı / kodu", placeholder="Personel 001")
        date = c2.date_input("Kayıt tarihi")
        shift = c3.selectbox("Çalışılan vardiya", ["Sabah", "Akşam", "Gece"])
        preferred = c1.selectbox("Tercih edilen vardiya", ["Sabah", "Akşam", "Gece"])
        work_hours = c2.number_input("Toplam çalışma süresi (saat)", 0.0, 24.0, 8.0, 0.5)
        overtime = c3.number_input("Fazla mesai (saat)", 0.0, 24.0, 0.0, 0.5)
        sleep_hours = c1.number_input("Uyku süresi (saat)", 0.0, 24.0, 7.0, 0.5)
        sleep_quality = c2.slider("Uyku kalitesi (1 çok düşük - 5 çok iyi)", 1, 5, 3)
        rest_hours = c3.number_input("Uyku dışındaki kişisel dinlenme (saat)", 0.0, 24.0, 4.0, 0.5)
        recovery_gap = c1.number_input("Vardiyalar arası boşluk/dinlenme (saat)", 0.0, 72.0, 12.0, 0.5)
        output_score = c2.slider("İş çıktısı / hedef gerçekleşmesi (0-100)", 0, 100, 90)
        quality_score = c3.slider("İş kalitesi (0-100)", 0, 100, 90)
        submitted = st.form_submit_button("Personel kaydını ekle", type="primary")
        if submitted:
            if not name.strip():
                st.error("Personel adı veya kodu girin.")
            elif overtime > work_hours:
                st.error("Fazla mesai, toplam çalışma süresinden büyük olamaz.")
            else:
                add_record((
                    name.strip(), str(date), shift, preferred, work_hours, sleep_hours,
                    sleep_quality, rest_hours, recovery_gap, overtime, output_score, quality_score
                ))
                st.success(f"{name} kaydı eklendi.")

    st.info("Not: 'Uyku dışındaki kişisel dinlenme' ile 'vardiyalar arası boşluk' ayrı alanlardır. Böylece 4 saatlik kişisel dinlenme, vardiyalar arası süreyle karıştırılmaz.")

with tab2:
    st.subheader("AHP: Kriterlerin önem derecelerini belirleme")
    st.write("Her ikili karşılaştırmada soldaki kriterin sağdakine göre önemini seçin. 1 eşitlik; 3, 5, 7, 9 artan önem düzeyidir. Negatif değer, sağdaki kriterin daha önemli olduğunu belirtir.")
    options = [-9, -8, -7, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    default_judgements = [3, 2, 2, 3, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    judgements = []
    with st.form("ahp_form"):
        idx = 0
        for i in range(len(CRITERIA)):
            for j in range(i + 1, len(CRITERIA)):
                label = f"{CRITERIA[i]}  ↔  {CRITERIA[j]}"
                judgements.append(st.select_slider(label, options=options, value=default_judgements[idx]))
                idx += 1
        calc_ahp = st.form_submit_button("AHP ağırlıklarını hesapla", type="primary")
    if "ahp_judgements" not in st.session_state:
        st.session_state.ahp_judgements = default_judgements
    if calc_ahp:
        st.session_state.ahp_judgements = judgements
    matrix = make_pairwise(st.session_state.ahp_judgements)
    weights, lam, ci, cr = ahp_weights(matrix)
    st.dataframe(pd.DataFrame(matrix, index=CRITERIA, columns=CRITERIA).round(3), use_container_width=True)
    weight_df = pd.DataFrame({"Kriter": CRITERIA, "Ağırlık": weights})
    st.dataframe(weight_df.style.format({"Ağırlık": "{:.3f}"}), use_container_width=True)
    st.metric("Tutarlılık oranı (CR)", f"{cr:.3f}", help="Genel kabul gören eşik 0,10'dur. Üzerindeyse ikili karşılaştırmaları gözden geçirin.")
    if cr <= 0.10:
        st.success("Karşılaştırmaların tutarlılığı kabul edilebilir düzeyde (CR ≤ 0,10).")
    else:
        st.warning("CR 0,10'dan yüksek. Karşılaştırmaları yeniden değerlendirmeniz önerilir.")
    st.caption(f"λmax = {lam:.3f} | CI = {ci:.3f}")

with tab3:
    st.subheader("TOPSIS: Personel karşılaştırma ve sıralama")
    data = load_data()
    if len(data) < 2:
        st.warning("TOPSIS sıralaması için en az iki personel kaydı gerekir. Örnek veri ekleyebilir veya Personel kaydı sekmesinden kayıt oluşturabilirsiniz.")
    else:
        weights, _, _, cr = ahp_weights(make_pairwise(st.session_state.get("ahp_judgements", default_judgements)))
        result = topsis(data, weights)
        st.caption(f"AHP ağırlıkları kullanılıyor. AHP tutarlılık oranı: {cr:.3f}")
        show_cols = ["name", "date", "shift", "work_hours", "sleep_hours", "rest_hours",
                     "recovery_gap", "overtime_hours", "output_score", "quality_score", "TOPSIS karar puanı"]
        display = result[show_cols].rename(columns={
            "name":"Personel", "date":"Tarih", "shift":"Vardiya", "work_hours":"Çalışma (s)",
            "sleep_hours":"Uyku (s)", "rest_hours":"Kişisel dinlenme (s)",
            "recovery_gap":"Vardiyalar arası süre (s)", "overtime_hours":"Fazla mesai (s)",
            "output_score":"İş çıktısı", "quality_score":"İş kalitesi"
        })
        st.dataframe(display, use_container_width=True, hide_index=True)
        fig = px.bar(result, x="name", y="TOPSIS karar puanı", color="TOPSIS karar puanı",
                     range_y=[0, 100], title="Personel TOPSIS karar puanları")
        st.plotly_chart(fig, use_container_width=True)
        st.success(f"En yüksek TOPSIS karar puanı: {result.iloc[0]['name']} ({result.iloc[0]['TOPSIS karar puanı']:.2f})")
        st.caption("TOPSIS puanı göreli bir sıralama ölçüsüdür; doğrudan bilimsel olarak doğrulanmış iş verimliliği yüzdesi değildir.")
        if cr > 0.10:
            st.warning("AHP CR değeri 0,10 üzerinde. TOPSIS sıralamasını yorumlamadan önce AHP yargılarını gözden geçirin.")

with tab4:
    st.subheader("Kayıtlı veriler ve dışa aktarma")
    data = load_data()
    if data.empty:
        st.info("Henüz kayıt bulunmuyor.")
    else:
        st.dataframe(data, use_container_width=True, hide_index=True)
        csv = data.to_csv(index=False).encode("utf-8-sig")
        st.download_button("CSV olarak indir", csv, "vardiyaplan_personel.csv", "text/csv")
        st.download_button("Excel olarak indir", data.to_csv(index=False).encode("utf-8-sig"),
                           "vardiyaplan_personel_excel_icin.csv", "text/csv")
        if st.button("Tüm kayıtları sil", type="secondary"):
            clear_records()
            st.rerun()

st.divider()
st.caption("VardiyaPlan prototipi | Veriler bu bilgisayardaki SQLite veritabanında saklanır. Düzenli yedek alın.")
