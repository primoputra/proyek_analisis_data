import altair as alt
import streamlit as st

import olah_data as od

BIRU, BIRU_MUDA, ORANYE, ABU, TEKS, TEKS_KEDUA = "#1E5AA8", "#9DBDE3", "#D9730D", "#6B7785", "#1B2733", "#4A5663"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
BULAN_PENDEK = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
# Vega tidak memakai pemisah ribuan titik secara bawaan.
SUMBU_RIBUAN = alt.Axis(labelExpr="replace(format(datum.value, ',d'), /,/g, '.')")
FILTER = ("tahun", "jenis_hari", "cuaca")

st.set_page_config(page_title="Sewa sepeda", layout="wide")


@st.cache_data(show_spinner="Memuat data sewa sepeda...")
def muat():
    return od.muat_harian(), od.muat_per_jam()


def jam_teks(jam):
    return f"{jam:02d}.00"


def awal_kecil(teks):
    return teks[0].lower() + teks[1:]


# Abu bawaan Streamlit untuk caption dan sumbu terlalu pucat untuk teks kecil (di bawah 4,5:1).
def keterangan(teks):
    st.markdown(f":small[{teks}]")


def tampilkan(grafik):
    grafik = grafik.configure_axis(labelColor=TEKS_KEDUA, titleColor=TEKS_KEDUA)
    st.altair_chart(grafik.configure_legend(labelColor=TEKS_KEDUA), width="stretch")


def hapus_filter():
    for kunci in FILTER:
        st.session_state[kunci] = "Semua"


def grafik_batang(data, kolom, nama):
    data = data.assign(
        angka=data["rata"].map(od.format_angka),
        puncak=data["rata"] == data["rata"].max(),
    )
    dasar = alt.Chart(data).encode(
        y=alt.Y(f"{kolom}:N", sort=list(data[kolom]), title=None, axis=alt.Axis(labelLimit=200, labelFontSize=13)),
        x=alt.X("rata:Q", title="Rata-rata sewa per hari",
                # Angkanya sudah tertulis di ujung batang.
                axis=alt.Axis(labels=False, ticks=False, grid=False),
                scale=alt.Scale(domain=[0, data["rata"].max() * 1.18])),
        tooltip=[
            alt.Tooltip(f"{kolom}:N", title=nama),
            alt.Tooltip("angka:N", title="Rata-rata sewa per hari"),
            alt.Tooltip("hari:Q", title="Jumlah hari"),
        ],
    )
    batang = dasar.mark_bar().encode(
        color=alt.condition("datum.puncak", alt.value(BIRU), alt.value(BIRU_MUDA))
    )
    nilai = dasar.mark_text(align="left", dx=4, color=TEKS, fontSize=13).encode(text="angka:N")
    tampilkan((batang + nilai).properties(height=45 * len(data) + 20))


def grafik_tren(tren):
    data = tren.assign(
        nama_bulan=[BULAN_PENDEK[b - 1] for b in tren["bulan"]],
        angka=tren["rata"].map(od.format_angka),
        label=tren["tahun"].astype(str),
    )
    dasar = alt.Chart(data).encode(
        x=alt.X("nama_bulan:N", sort=BULAN_PENDEK,
                # Sisa 45px di kanan adalah tempat label tahun.
                scale=alt.Scale(type="point", domain=BULAN_PENDEK, range=[12, alt.ExprRef("width - 45")]),
                title=None, axis=alt.Axis(labelAngle=0, labelOverlap="greedy", labelSeparation=4)),
        y=alt.Y("rata:Q", title="Rata-rata sewa per hari", axis=SUMBU_RIBUAN, scale=alt.Scale(zero=True)),
        color=alt.Color("label:N", scale=alt.Scale(domain=["2011", "2012"], range=[ABU, BIRU]), legend=None),
    )
    dekat = alt.selection_point(name="dekat", nearest=True, on="pointerover",
                                fields=["nama_bulan", "label"], empty=False)
    sasaran = dasar.mark_point(opacity=0, size=300).encode(
        tooltip=[
            alt.Tooltip("nama_bulan:N", title="Bulan"),
            alt.Tooltip("label:N", title="Tahun"),
            alt.Tooltip("angka:N", title="Rata-rata sewa per hari"),
            alt.Tooltip("hari:Q", title="Jumlah hari"),
        ]
    ).add_params(dekat)
    titik = dasar.mark_point(filled=True, opacity=1).encode(
        size=alt.condition(dekat, alt.value(140), alt.value(35))
    )
    ujung = dasar.transform_window(
        urut="row_number()", sort=[alt.SortField("bulan", order="descending")], groupby=["tahun"]
    ).transform_filter("datum.urut == 1").mark_text(align="left", dx=9, fontWeight="bold").encode(text="label:N")
    tampilkan((dasar.mark_line() + titik + ujung + sasaran).properties(height=320))


def grafik_jam(data, batas_atas):
    nama = {"tetap": "Pelanggan tetap", "sesekali": "Pengguna sesekali"}
    panjang = data.melt(["jam", "hari"], list(nama), var_name="kelompok", value_name="rata")
    panjang = panjang.assign(
        kelompok=panjang["kelompok"].map(nama),
        pukul=panjang["jam"].map(jam_teks),
        angka=panjang["rata"].map(od.format_angka),
    )
    dasar = alt.Chart(panjang).encode(
        x=alt.X("jam:Q", title="Jam", scale=alt.Scale(domain=[0, 23]),
                axis=alt.Axis(values=[0, 4, 8, 12, 16, 20], labelExpr="pad(datum.value, 2, '0', 'left') + '.00'")),
        y=alt.Y("rata:Q", title="Rata-rata sewa per jam", axis=SUMBU_RIBUAN,
                scale=alt.Scale(domain=[0, batas_atas])),
        color=alt.Color("kelompok:N", scale=alt.Scale(domain=list(nama.values()), range=[BIRU, ORANYE]),
                        legend=alt.Legend(orient="top", title=None)),
    )
    dekat = alt.selection_point(name="dekat", nearest=True, on="pointerover",
                                fields=["jam", "kelompok"], empty=False)
    sasaran = dasar.mark_point(opacity=0, size=300).encode(
        tooltip=[
            alt.Tooltip("pukul:N", title="Pukul"),
            alt.Tooltip("kelompok:N", title="Pengguna"),
            alt.Tooltip("angka:N", title="Rata-rata sewa"),
            alt.Tooltip("hari:Q", title="Jumlah hari"),
        ]
    ).add_params(dekat)
    titik = dasar.mark_point(filled=True).encode(
        opacity=alt.condition(dekat, alt.value(1), alt.value(0)), size=alt.value(100)
    )
    tampilkan((dasar.mark_line() + titik + sasaran).properties(height=300))


def bagian_filter():
    for kunci in FILTER:
        st.session_state.setdefault(kunci, "Semua")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.segmented_control("Tahun", ["Semua", 2011, 2012], key="tahun")
        st.segmented_control("Jenis hari", ["Semua", *od.JENIS_HARI], key="jenis_hari",
                             help="Hari libur mencakup akhir pekan dan hari libur nasional.")
        st.segmented_control("Cuaca", ["Semua", *od.CUACA], key="cuaca",
                             # Label penuh terpotong di layar ponsel.
                             format_func=lambda c: "Hujan/salju" if c == od.CUACA[2] else c)
        st.button("Hapus filter", on_click=hapus_filter)
    # Pilihan yang dilepas bernilai None dan diperlakukan sama dengan "Semua".
    return {k: None if st.session_state[k] == "Semua" else st.session_state[k] for k in FILTER}


def bagian_ringkasan(data, per_jam):
    bulanan = data.groupby("bulan")["total"].mean()
    kiri, tengah, kanan = st.columns(3)
    kiri.metric("Rata-rata sewa per hari", od.format_angka(data["total"].mean()))
    tengah.metric("Bulan teramai", BULAN[bulanan.idxmax() - 1])
    kanan.metric("Jam tersibuk", jam_teks(od.jam_tersibuk(per_jam, data)))
    keterangan(f"Dihitung dari {od.format_angka(len(data))} hari.")
    if len(data) < 30:
        st.warning(f"Pilihan ini hanya mencakup {len(data)} hari, jadi hasilnya belum tentu mewakili pola yang umum.")


def bagian_tren(data):
    tren = od.tren_bulanan(data)
    tahunan = data.groupby("tahun")["total"].mean()
    if len(tahunan) == 2:
        persen = od.selisih_persen(tahunan[2012], tahunan[2011])
        arah = "naik" if persen >= 0 else "turun"
        st.subheader(f"Sewa tahun 2012 {arah} {abs(persen)}% dibanding 2011")
    else:
        puncak = tren.loc[tren["rata"].idxmax()]
        st.subheader(f"Tahun {int(puncak['tahun'])} paling ramai di bulan {BULAN[int(puncak['bulan']) - 1]}")
    grafik_tren(tren)


def bagian_musim(data):
    musim = od.rata_rata(data, "musim", od.MUSIM)
    judul = f"{musim.loc[musim['rata'].idxmax(), 'musim']} paling ramai"
    if len(musim) > 1:
        judul += f", {awal_kecil(musim.loc[musim['rata'].idxmin(), 'musim'])} paling sepi"
    st.subheader(judul)
    grafik_batang(musim, "musim", "Musim")
    with st.expander("Catatan tentang nama musim"):
        st.write(
            "Label musim asli pada data bergeser satu musim: yang ditandai gugur ternyata jatuh pada "
            "21 Juni sampai 22 September dengan suhu sekitar 25°C. Di sini nama musim mengikuti bulannya."
        )


def bagian_cuaca_suhu(data, tanpa_filter_cuaca, filter_cuaca):
    kiri, kanan = st.columns(2)
    with kiri:
        cuaca = od.rata_rata(tanpa_filter_cuaca, "cuaca", od.CUACA)
        rata = dict(zip(cuaca["cuaca"], cuaca["rata"]))
        cerah, hujan = od.CUACA[0], od.CUACA[2]
        if cerah in rata and hujan in rata:
            persen = od.selisih_persen(rata[hujan], rata[cerah])
            arah = "rendah" if persen <= 0 else "tinggi"
            st.subheader(f"Saat {awal_kecil(hujan)}, sewa {abs(persen)}% lebih {arah} daripada saat cerah")
        else:
            st.subheader("Rata-rata sewa menurut cuaca")
        grafik_batang(cuaca, "cuaca", "Cuaca")
        jumlah_hujan = int(cuaca.loc[cuaca["cuaca"] == hujan, "hari"].sum())
        catatan = f"Hari hujan atau salju ringan yang dihitung: {jumlah_hujan} hari."
        if filter_cuaca:
            catatan += " Grafik ini tetap menampilkan semua cuaca agar bisa dibandingkan."
        keterangan(catatan)
    with kanan:
        suhu = od.rata_rata(data, "kelompok_suhu", od.SUHU)
        puncak = suhu.loc[suhu["rata"].idxmax(), "kelompok_suhu"]
        st.subheader(f"Paling ramai saat suhu {awal_kecil(puncak)}")
        grafik_batang(suhu, "kelompok_suhu", "Suhu")


def bagian_jam(data, per_jam):
    pola = od.pola_jam(per_jam, data)
    pola["hari"] = pola["jenis_hari"].map(data["jenis_hari"].value_counts())
    batas_atas = float(pola[["tetap", "sesekali"]].max().max()) * 1.08
    ada = [j for j in od.JENIS_HARI if j in set(pola["jenis_hari"])]
    for kolom, jenis in zip(st.columns(len(ada)), ada):
        bagian = pola[pola["jenis_hari"] == jenis]
        with kolom:
            st.subheader(f"{jenis} paling ramai pukul {jam_teks(int(bagian.loc[bagian['total'].idxmax(), 'jam']))}")
            grafik_jam(bagian, batas_atas)
    keterangan(
        "Pelanggan tetap adalah penyewa yang terdaftar. Pengguna sesekali adalah penyewa yang tidak terdaftar."
    )


def bagian_saran(harian, per_jam):
    musim = od.rata_rata(harian, "musim", od.MUSIM)
    sepi = musim.loc[musim["rata"].idxmin()]
    pola = od.pola_jam(per_jam, harian).set_index(["jenis_hari", "jam"])
    kerja, libur = pola.loc[od.JENIS_HARI[0]], pola.loc[od.JENIS_HARI[1]]
    pagi = int(kerja.loc[:11, "total"].idxmax())
    sore = int(kerja.loc[12:, "total"].idxmax())
    st.subheader("Yang bisa dilakukan")
    st.markdown(
        f"""
1. **Jadwalkan servis besar di {awal_kecil(sepi['musim'])}.** Saat itu sewa paling rendah, rata-rata {od.format_angka(sepi['rata'])} per hari.
2. **Isi ulang stok sepeda sebelum pukul {jam_teks(pagi)} dan {jam_teks(sore)} di hari kerja.** Di hari libur, siapkan stok untuk siang hari, puncaknya pukul {jam_teks(int(libur['total'].idxmax()))}.
3. **Tawarkan keanggotaan kepada pengguna sesekali pada siang hari libur.** Jumlah mereka paling banyak pukul {jam_teks(int(libur['sesekali'].idxmax()))}.
"""
    )
    keterangan("Saran ini dihitung dari seluruh data 2011-2012 dan tidak berubah saat filter diganti.")


def bagian_data(data):
    tabel = data.assign(
        tanggal=data["tanggal"].dt.date,
        bulan=[BULAN[b - 1] for b in data["bulan"]],
        suhu_c=data["suhu_c"].round(1),
    ).rename(
        columns={
            "tanggal": "Tanggal", "tahun": "Tahun", "bulan": "Bulan", "musim": "Musim",
            "jenis_hari": "Jenis hari", "cuaca": "Cuaca", "suhu_c": "Suhu (°C)",
            "kelompok_suhu": "Kelompok suhu", "sesekali": "Pengguna sesekali",
            "tetap": "Pelanggan tetap", "total": "Total sewa",
        }
    )
    with st.expander("Lihat dan unduh data"):
        st.dataframe(tabel, hide_index=True)
        st.download_button("Unduh CSV", tabel.to_csv(index=False).encode("utf-8-sig"),
                           "sewa_sepeda_harian.csv", "text/csv")
    keterangan("Sumber data: Fanaee-T & Gama (2013). Dibuat oleh Primo Putra Ramadhan.")


def halaman():
    st.title("Kapan sepeda paling banyak disewa?")
    st.write("Data penyewaan sepeda Capital Bikeshare di Washington D.C. sepanjang 2011-2012.")
    try:
        harian, per_jam = muat()
    except FileNotFoundError as galat:
        st.error(f"Berkas data tidak ditemukan: {galat.filename}. Pastikan berkas itu ada, lalu muat ulang halaman.")
        st.stop()

    pilihan = bagian_filter()
    data = od.saring(harian, **pilihan)
    if data.empty:
        st.info("Tidak ada hari yang cocok dengan filter ini. Ganti salah satu pilihan atau tekan Hapus filter.")
        st.stop()

    bagian_ringkasan(data, per_jam)
    bagian_tren(data)
    bagian_musim(data)
    bagian_cuaca_suhu(data, od.saring(harian, **{**pilihan, "cuaca": None}), pilihan["cuaca"])
    bagian_jam(data, per_jam)
    bagian_saran(harian, per_jam)
    bagian_data(data)


with st.container(horizontal_alignment="center"):
    with st.container(width=1100):
        halaman()
