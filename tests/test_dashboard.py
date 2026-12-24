import json
import sys
from itertools import product
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

AKAR = Path(__file__).parents[1]
sys.path.insert(0, str(AKAR / "dashboard"))

import olah_data as od


def jalankan():
    st.cache_data.clear()
    return AppTest.from_file(str(AKAR / "dashboard" / "dashboard.py"), default_timeout=30).run()


def teks_tampil(at):
    teks = []
    for jenis in ("title", "subheader", "markdown", "caption", "info", "error"):
        teks += [e.value for e in getattr(at, jenis)]
    for m in at.metric:
        teks += [m.label, m.value]
    teks += [e.label for e in at.expander]
    grafik = at.get("vega_lite_chart")
    assert grafik or not at.metric
    # spec berupa JSON; data grafik ada di datasets terpisah dan dibuat dari label yang sama.
    teks += [json.dumps(json.loads(g.proto.spec), ensure_ascii=False) for g in grafik]
    return "\n".join(teks)


def test_keadaan_awal():
    at = jalankan()
    assert not at.exception
    assert at.metric[0].value == "4.504"
    assert "—" not in teks_tampil(at)


def test_semua_kombinasi_filter():
    at = jalankan()
    pilihan = product(["Semua", 2011, 2012], ["Semua", *od.JENIS_HARI], ["Semua", *od.CUACA])
    for nilai in pilihan:
        for kontrol, v in zip(at.segmented_control, nilai):
            kontrol.set_value(v)
        at.run()
        assert not at.exception, nilai
        assert "—" not in teks_tampil(at), nilai


def test_pilihan_dilepas_berarti_semua():
    at = jalankan()
    at.segmented_control[0].set_value(None)
    at.run()
    assert not at.exception
    assert at.metric[0].value == "4.504"


def test_hapus_filter():
    at = jalankan()
    for kontrol, v in zip(at.segmented_control, [2011, "Hari libur", "Mendung"]):
        kontrol.set_value(v)
    at.run()
    assert at.metric[0].value != "4.504"
    at.button[0].click().run()
    assert at.metric[0].value == "4.504"
    assert [k.value for k in at.segmented_control] == ["Semua"] * 3


def test_filter_tanpa_hasil(monkeypatch):
    saring = od.saring
    monkeypatch.setattr(od, "saring", lambda harian, **kw: saring(harian, tahun=1999))
    at = jalankan()
    assert not at.exception
    assert "Hapus filter" in at.info[0].value
    assert len(at.segmented_control) == 3
    assert not at.metric


def test_berkas_data_hilang(monkeypatch):
    monkeypatch.setattr(od, "DATA_HARIAN", AKAR / "tidak_ada.csv")
    at = jalankan()
    st.cache_data.clear()
    assert not at.exception
    assert "tidak_ada.csv" in at.error[0].value


def test_peringatan_hanya_saat_data_sedikit():
    at = jalankan()
    assert not at.warning
    at.segmented_control[2].set_value(od.CUACA[2])
    at.run()
    assert "21 hari" in at.warning[0].value
