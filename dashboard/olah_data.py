from pathlib import Path

import pandas as pd

DATA_HARIAN = Path(__file__).parents[1] / "data" / "day.csv"
DATA_PER_JAM = Path(__file__).parent / "main_data.csv"

# Label asli dataset (springer/summer/fall/winter) bergeser satu musim:
# kode 3 adalah 21 Jun sampai 22 Sep, suhunya sekitar 25°C.
MUSIM = [
    "Musim dingin (Jan-Mar)",
    "Musim semi (Apr-Jun)",
    "Musim panas (Jul-Sep)",
    "Musim gugur (Okt-Des)",
]
CUACA = ["Cerah", "Mendung", "Hujan atau salju ringan"]
JENIS_HARI = ["Hari kerja", "Hari libur"]
SUHU = ["Di bawah 10°C", "10-20°C", "20-30°C", "Di atas 30°C"]


def muat_harian():
    mentah = pd.read_csv(DATA_HARIAN, parse_dates=["dteday"])
    suhu = mentah["temp"] * 47 - 8
    return pd.DataFrame(
        {
            "tanggal": mentah["dteday"],
            "tahun": mentah["dteday"].dt.year,
            "bulan": mentah["dteday"].dt.month,
            "musim": mentah["season"].map(dict(enumerate(MUSIM, 1))),
            "jenis_hari": mentah["workingday"].map({1: JENIS_HARI[0], 0: JENIS_HARI[1]}),
            "cuaca": mentah["weathersit"].map(dict(enumerate(CUACA, 1))),
            "suhu_c": suhu,
            # Batasnya sama dengan notebook.
            "kelompok_suhu": pd.cut(suhu, [-float("inf"), 10, 20, 30, float("inf")], labels=SUHU).astype(str),
            "sesekali": mentah["casual"],
            "tetap": mentah["registered"],
            "total": mentah["cnt"],
        }
    )


def muat_per_jam():
    mentah = pd.read_csv(DATA_PER_JAM, parse_dates=["dteday"])
    return pd.DataFrame(
        {
            "tanggal": mentah["dteday"],
            "jam": mentah["hr"],
            "jenis_hari": mentah["workingday"].map(
                {"Working Day": JENIS_HARI[0], "Holiday/Weekend": JENIS_HARI[1]}
            ),
            "sesekali": mentah["casual"],
            "tetap": mentah["registered"],
            "total": mentah["cnt"],
        }
    )


def saring(harian, tahun=None, jenis_hari=None, cuaca=None):
    for kolom, nilai in (("tahun", tahun), ("jenis_hari", jenis_hari), ("cuaca", cuaca)):
        if nilai is not None:
            harian = harian[harian[kolom] == nilai]
    return harian


def rata_rata(harian, kolom, urutan):
    hasil = harian.groupby(kolom)["total"].agg(rata="mean", hari="size")
    ada = [kategori for kategori in urutan if kategori in hasil.index]
    return hasil.loc[ada].rename_axis(kolom).reset_index()


def tren_bulanan(harian):
    return harian.groupby(["tahun", "bulan"], as_index=False).agg(rata=("total", "mean"), hari=("total", "size"))


def _jam_terpilih(per_jam, harian_tersaring):
    return per_jam[per_jam["tanggal"].isin(harian_tersaring["tanggal"])]


def pola_jam(per_jam, harian_tersaring):
    terpilih = _jam_terpilih(per_jam, harian_tersaring)
    return terpilih.groupby(["jenis_hari", "jam"], as_index=False)[["tetap", "sesekali", "total"]].mean()


def rata_per_jam(per_jam, harian_tersaring):
    return _jam_terpilih(per_jam, harian_tersaring).groupby("jam", as_index=False).agg(rata=("total", "mean"))


def jam_tersibuk(per_jam, harian_tersaring):
    rata = rata_per_jam(per_jam, harian_tersaring)
    return None if rata.empty else int(rata.loc[rata["rata"].idxmax(), "jam"])


def selisih_persen(baru, lama):
    return round((baru - lama) / lama * 100)


def format_angka(x):
    return f"{x:,.0f}".replace(",", ".")
