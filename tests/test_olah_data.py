import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "dashboard"))

import olah_data as od


@pytest.fixture(scope="module")
def harian():
    return od.muat_harian()


@pytest.fixture(scope="module")
def per_jam():
    return od.muat_per_jam()


def ringkas(harian, kolom, urutan):
    hasil = od.rata_rata(harian, kolom, urutan)
    return hasil["rata"].round().tolist(), hasil["hari"].tolist()


def test_data_harian_satu_baris_per_hari(harian, per_jam):
    assert len(harian) == 731
    assert harian["tanggal"].is_unique
    assert round(harian["total"].mean()) == 4504
    jumlah_jam = per_jam.groupby("tanggal")["total"].sum()
    assert harian.set_index("tanggal")["total"].to_dict() == jumlah_jam.to_dict()


def test_musim(harian):
    assert ringkas(harian, "musim", od.MUSIM) == ([2604, 4992, 5644, 4728], [181, 184, 188, 178])


def test_cuaca(harian):
    assert ringkas(harian, "cuaca", od.CUACA) == ([4877, 4036, 1803], [463, 247, 21])


def test_suhu(harian):
    hasil = od.rata_rata(harian, "kelompok_suhu", od.SUHU).set_index("kelompok_suhu")
    assert round(hasil.loc["20-30°C", "rata"]) == 5706
    assert hasil.loc["20-30°C", "hari"] == 249
    assert round(hasil.loc["Di bawah 10°C", "rata"]) == 2893


def test_tahun_dan_selisih(harian):
    assert ringkas(harian, "tahun", [2011, 2012])[0] == [3406, 5600]
    assert od.selisih_persen(5600, 3406) == 64
    assert od.selisih_persen(1803, 4877) == -63


def test_tren_bulanan(harian):
    tren = od.tren_bulanan(harian)
    assert list(tren.columns) == ["tahun", "bulan", "rata", "hari"]
    assert len(tren) == 24
    assert tren["hari"].sum() == 731


def test_pola_jam(harian, per_jam):
    pola = od.pola_jam(per_jam, harian).set_index(["jenis_hari", "jam"])
    assert pola.loc[("Hari kerja", 17), "total"] == pytest.approx(525.3, abs=0.1)
    assert pola.loc[("Hari kerja", 8), "total"] == pytest.approx(477.0, abs=0.1)
    libur = pola.loc["Hari libur", "sesekali"]
    assert libur.idxmax() == 14
    assert libur.max() == pytest.approx(139.6, abs=0.1)


def test_rata_per_jam(harian, per_jam):
    rata = od.rata_per_jam(per_jam, harian)
    assert list(rata.columns) == ["jam", "rata"]
    assert len(rata) == 24
    assert rata.loc[rata["rata"].idxmax(), "jam"] == 17


def test_saring_kombinasi(harian, per_jam):
    hasil = od.saring(harian, tahun=2012, jenis_hari="Hari libur", cuaca="Cerah")
    assert set(hasil["tahun"]) == {2012}
    assert set(hasil["jenis_hari"]) == {"Hari libur"}
    assert set(hasil["cuaca"]) == {"Cerah"}
    assert len(od.saring(harian)) == 731
    assert set(od.pola_jam(per_jam, hasil)["jenis_hari"]) == {"Hari libur"}


def test_hasil_kosong_tidak_error(harian, per_jam):
    kosong = od.saring(harian, tahun=1999)
    assert kosong.empty
    assert od.rata_rata(kosong, "musim", od.MUSIM).empty
    assert od.tren_bulanan(kosong).empty
    assert od.pola_jam(per_jam, kosong).empty
    assert od.jam_tersibuk(per_jam, kosong) is None


def test_format_angka():
    assert od.format_angka(4504.35) == "4.504"
    assert od.format_angka(525.3) == "525"
