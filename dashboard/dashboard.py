from math import tau
from pathlib import Path

import altair as alt
import streamlit as st

import olah_data as od

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
BULAN_PENDEK = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
# Vega tidak memakai pemisah ribuan titik secara bawaan.
SUMBU_RIBUAN = alt.Axis(labelExpr="replace(format(datum.value, ',d'), /,/g, '.')")
FILTER = ("tahun", "jenis_hari", "cuaca")
# Warna roda tetap karena panel tempatnya sama di kedua tema.
JARI, JARI_PUNCAK, PELEK, LABEL_RODA = "#7FD1C7", "#FFC24B", "#3A6473", "#C9DDE3"

st.set_page_config(page_title="Sewa sepeda", layout="wide")

# Nilai tiap warna ada di .streamlit/config.toml. st.context.theme tidak dipakai karena
# nilainya belum diperbarui saat pengguna mengganti tema lewat menu.
WARNA = alt.Scale(domain=["biru", "oranye", "toska", "kuning", "merah", "ungu", "abu", "teks"])
DINGIN_KE_PANAS = ["biru", "toska", "kuning", "merah"]
WARNA_KATEGORI = {
    **dict(zip(od.MUSIM, DINGIN_KE_PANAS)),
    **dict(zip(od.SUHU, DINGIN_KE_PANAS)),
    **dict(zip(od.CUACA, ["kuning", "abu", "biru"])),
}


@st.cache_data(show_spinner="Memuat data sewa sepeda...")
def muat():
    return od.muat_harian(), od.muat_per_jam()


def jam_teks(jam):
    return f"{jam:02d}.00"


def awal_kecil(teks):
    return teks[0].lower() + teks[1:]


# Abu bawaan st.caption terlalu pucat untuk teks kecil (di bawah 4,5:1).
def keterangan(teks):
    st.markdown(f":small[{teks}]")


def tampilkan(grafik):
    # Tanpa ini grafik mengecat latar halaman di atas kartu.
    st.altair_chart(grafik.configure(background="transparent"), width="stretch")


def hapus_filter():
    for kunci in FILTER:
        st.session_state[kunci] = "Semua"


def grafik_batang(data, kolom, nama, tinggi_baris=45):
    data = data.assign(
        angka=data["rata"].map(od.format_angka),
        warna=data[kolom].map(WARNA_KATEGORI),
    )
    dasar = alt.Chart(data).encode(
        y=alt.Y(f"{kolom}:N", sort=list(data[kolom]), title=None, axis=alt.Axis(labelLimit=200, labelFontSize=13)),
        x=alt.X("rata:Q", title="Rata-rata sewa per hari",
                # Angkanya sudah tertulis di ujung batang.
                axis=alt.Axis(labels=False, ticks=False, grid=False),
                # Sisa 45px di kanan adalah tempat angka, selebar apa pun layarnya.
                scale=alt.Scale(domain=[0, data["rata"].max()], range=[0, alt.ExprRef("width - 45")])),
        tooltip=[
            alt.Tooltip(f"{kolom}:N", title=nama),
            alt.Tooltip("angka:N", title="Rata-rata sewa per hari"),
            alt.Tooltip("hari:Q", title="Jumlah hari"),
        ],
    )
    batang = dasar.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color("warna:N", scale=WARNA, legend=None))
    nilai = dasar.mark_text(align="left", dx=4, fontSize=13).encode(
        text="angka:N", color=alt.datum("teks")
    )
    tampilkan((batang + nilai).properties(height=tinggi_baris * len(data) + 20))


def grafik_tren(tren):
    data = tren.assign(
        nama_bulan=[BULAN_PENDEK[b - 1] for b in tren["bulan"]],
        angka=tren["rata"].map(od.format_angka),
        label=tren["tahun"].astype(str),
        warna=tren["tahun"].map({2011: "toska", 2012: "ungu"}),
    )
    dasar = alt.Chart(data).encode(
        x=alt.X("nama_bulan:N", sort=BULAN_PENDEK,
                # Sisa 45px di kanan adalah tempat label tahun.
                scale=alt.Scale(type="point", domain=BULAN_PENDEK, range=[12, alt.ExprRef("width - 45")]),
                title=None, axis=alt.Axis(labelAngle=0, labelOverlap="greedy", labelSeparation=4)),
        y=alt.Y("rata:Q", title="Rata-rata sewa per hari", axis=SUMBU_RIBUAN, scale=alt.Scale(zero=True)),
        color=alt.Color("warna:N", scale=WARNA, legend=None),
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
    ).transform_filter("datum.urut == 1").mark_text(align="left", dx=9, fontWeight="bold").encode(
        text="label:N", color=alt.datum("teks"), detail="label:N"
    )
    tampilkan((dasar.mark_line(strokeWidth=3) + titik + ujung + sasaran).properties(height=320))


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
        color=alt.Color("kelompok:N", scale=alt.Scale(domain=list(nama.values())),
                        legend=alt.Legend(orient="top", title=None, symbolOpacity=1,
                                          # Berdampingan terpotong di layar ponsel.
                                          columns=alt.ExprRef("width < 300 ? 1 : 2"))),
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
    bidang = dasar.mark_area(opacity=0.18).encode(y=alt.Y("rata:Q", stack=None))
    tampilkan((bidang + dasar.mark_line(strokeWidth=3) + titik + sasaran).properties(height=300))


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


def roda_jam(rata):
    pusat, pelek = 26, 122
    data = rata.assign(
        selesai=rata["jam"] + 1,
        pukul=rata["jam"].map(jam_teks),
        angka=rata["rata"].map(od.format_angka),
        warna=(rata["jam"] == rata.loc[rata["rata"].idxmax(), "jam"]).map({True: JARI_PUNCAK, False: JARI}),
    )
    putaran = alt.Scale(domain=[0, 24], range=[0, tau])
    jari = alt.Chart(data).mark_arc(innerRadius=pusat, padAngle=0.03).encode(
        theta=alt.Theta("jam:Q", scale=putaran, stack=None),
        theta2="selesai:Q",
        # Nol ada di poros, jadi panjang jari-jari sebanding dengan rata-ratanya.
        radius=alt.Radius("rata:Q", scale=alt.Scale(type="linear", domain=[0, data["rata"].max()],
                                                    range=[pusat, pelek - 4])),
        color=alt.Color("warna:N", scale=None),
        tooltip=[alt.Tooltip("pukul:N", title="Pukul"),
                 alt.Tooltip("angka:N", title="Rata-rata sewa per jam")],
    )
    lingkar = alt.Chart(alt.Data(values=[{}]))
    rim = lingkar.mark_arc(innerRadius=pelek, outerRadius=pelek + 2, color=PELEK, theta=0, theta2=tau)
    poros = lingkar.mark_arc(innerRadius=pusat - 6, outerRadius=pusat - 3, color=PELEK, theta=0, theta2=tau)
    angka_jam = alt.Chart(alt.Data(values=[{"jam": j, "teks": f"{j:02d}"} for j in (0, 6, 12, 18)])).mark_text(
        radius=pelek + 17, color=LABEL_RODA, fontSize=13, fontWeight=600
    ).encode(theta=alt.Theta("jam:Q", scale=putaran, stack=None), text="teks:N")
    grafik = alt.layer(rim, poros, jari, angka_jam).properties(
        width=300, height=320, padding=0, autosize=alt.AutoSizeParams(type="none"))
    st.altair_chart(grafik.configure(background="transparent").configure_view(strokeWidth=0), width="content")


def bagian_hero(hero, data, per_jam):
    with hero:
        kiri, kanan = st.columns([3, 2], vertical_alignment="center")
    with kiri:
        st.title("Kapan sepeda paling banyak disewa?")
        st.write("Data penyewaan sepeda Capital Bikeshare di Washington D.C. sepanjang 2011-2012.")
        if data is None or data.empty:
            return
        bulanan = data.groupby("bulan")["total"].mean()
        with st.container(key="utama"):
            st.metric("Rata-rata sewa per hari", od.format_angka(data["total"].mean()))
        with st.container(horizontal=True, gap="large"):
            st.metric("Bulan teramai", BULAN[bulanan.idxmax() - 1], width="content")
            st.metric("Jam tersibuk", jam_teks(od.jam_tersibuk(per_jam, data)), width="content")
        with st.container(key="catatan_hero"):
            keterangan(f"Dihitung dari {od.format_angka(len(data))} hari.")
    with kanan, st.container(key="roda", horizontal_alignment="center"):
        roda_jam(od.rata_per_jam(per_jam, data))
        keterangan("Makin panjang jari-jarinya, makin ramai jam itu.")


def kartu(nama):
    return st.container(key=f"kartu_{nama}", height="stretch")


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
    grafik_batang(musim, "musim", "Musim", tinggi_baris=62)
    with st.expander("Catatan tentang nama musim"):
        st.write(
            "Label musim asli pada data bergeser satu musim: yang ditandai gugur ternyata jatuh pada "
            "21 Juni sampai 22 September dengan suhu sekitar 25°C. Di sini nama musim mengikuti bulannya."
        )


def bagian_cuaca_suhu(data, tanpa_filter_cuaca, filter_cuaca):
    kiri, kanan = st.columns(2)
    with kiri, kartu("cuaca"):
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
    with kanan, kartu("suhu"):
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
    nama_musim, bulan_sepi = sepi["musim"].rstrip(")").split(" (")
    pola = od.pola_jam(per_jam, harian).set_index(["jenis_hari", "jam"])
    kerja, libur = pola.loc[od.JENIS_HARI[0]], pola.loc[od.JENIS_HARI[1]]
    pagi = int(kerja.loc[:11, "total"].idxmax())
    sore = int(kerja.loc[12:, "total"].idxmax())
    isi = [
        (bulan_sepi, f"Jadwalkan servis besar di {awal_kecil(nama_musim)}.",
         f"Saat itu sewa paling rendah, rata-rata {od.format_angka(sepi['rata'])} per hari."),
        (f"{jam_teks(pagi)} dan {jam_teks(sore)}", "Isi ulang stok sepeda sebelum jam ini di hari kerja.",
         f"Di hari libur, siapkan stok untuk siang hari, puncaknya pukul {jam_teks(int(libur['total'].idxmax()))}."),
        (jam_teks(int(libur["sesekali"].idxmax())), "Tawarkan keanggotaan pada siang hari libur.",
         "Saat itu pengguna sesekali paling banyak."),
    ]
    with st.container(key="saran"):
        st.subheader("Yang bisa dilakukan")
        for kolom, (waktu, aksi, alasan) in zip(st.columns(3), isi):
            kolom.markdown(f"{waktu}\n\n**{aksi}**\n\n{alasan}")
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
    st.html(Path(__file__).with_name("gaya.css"))
    # Panel atas ikut filter, jadi tempatnya dipesan dulu dan diisi setelah filter dibaca.
    hero = st.container(key="hero")
    try:
        harian, per_jam = muat()
    except FileNotFoundError as galat:
        bagian_hero(hero, None, None)
        st.error(f"Berkas data tidak ditemukan: {galat.filename}. Pastikan berkas itu ada, lalu muat ulang halaman.")
        st.stop()

    with st.container(key="kartu_filter"):
        pilihan = bagian_filter()
    data = od.saring(harian, **pilihan)
    bagian_hero(hero, data, per_jam)
    if data.empty:
        st.info("Tidak ada hari yang cocok dengan filter ini. Ganti salah satu pilihan atau tekan Hapus filter.")
        st.stop()
    if len(data) < 30:
        st.warning(f"Pilihan ini hanya mencakup {len(data)} hari, jadi hasilnya belum tentu mewakili pola yang umum.")

    kiri, kanan = st.columns([3, 2])
    with kiri, kartu("tren"):
        bagian_tren(data)
    with kanan, kartu("musim"):
        bagian_musim(data)
    bagian_cuaca_suhu(data, od.saring(harian, **{**pilihan, "cuaca": None}), pilihan["cuaca"])
    with st.container(key="kartu_jam"):
        bagian_jam(data, per_jam)
    bagian_saran(harian, per_jam)
    bagian_data(data)


with st.container(horizontal_alignment="center"):
    with st.container(width=1100):
        halaman()
