import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import lomba


def hari(n):
    return (date.today() + timedelta(days=n)).isoformat()


class Tes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.asli = lomba.RIWAYAT, lomba.HASIL
        lomba.RIWAYAT, lomba.HASIL = d / "riwayat.json", d / "hasil"
        self.d = d

    def tearDown(self):
        lomba.RIWAYAT, lomba.HASIL = self.asli
        self.tmp.cleanup()

    def catat(self, **isi):
        p = self.d / "p.json"
        p.write_text(json.dumps(isi), encoding="utf-8")
        lomba.catat(p)
        return next(lomba.HASIL.glob("*.md")).read_text(encoding="utf-8")

    def test_tanggal(self):
        self.assertEqual(lomba.baca_tanggal("1 November 2026 - 7 Januari 2027"), "2027-01-07")
        self.assertEqual(lomba.baca_tanggal("Nov 11, 2026 - Jan 11, 2027"), "2027-01-11")
        self.assertIsNone(lomba.baca_tanggal("segera"))

    def test_tidak_diulang(self):
        a = {"judul": "Lomba Esai 2027", "url": "https://a.id/x", "deadline": hari(5)}
        self.catat(lolos=[a])
        b = {"judul": "Lomba Esai", "url": "https://b.id/y", "deadline": hari(6)}
        c = {"judul": "Lain", "url": "http://www.a.id/x/", "deadline": hari(6)}
        self.assertEqual(self.catat(lolos=[a, b, c]).count("## ["), 1)

    def test_edisi_tahun_depan_dianggap_baru(self):
        lama = [{"judul": "Lomba Esai 2026", "url": "https://a.id/1", "deadline": "2026-01-10"}]
        self.assertFalse(lomba.sudah_ada({"judul": "Lomba Esai 2027", "url": "https://a.id/2", "deadline": "2027-01-10"}, lama))

    def test_yang_tutup_dibuang_dan_hari_terakhir_diterima(self):
        isi = self.catat(lolos=[{"judul": "Lewat", "url": "https://a.id/1", "deadline": hari(-1)},
                                {"judul": "Terakhir", "url": "https://a.id/2", "deadline": hari(0)}])
        self.assertNotIn("Lewat", isi)
        self.assertIn("Terakhir", isi)

    def test_ditolak_tercatat(self):
        self.catat(ditolak=[{"judul": "Khusus SMA", "url": "https://a.id/3", "alasan": "SMA"}])
        self.assertEqual(lomba.muat_riwayat()[0]["status"], "ditolak")

    def test_riwayat_rusak_menghentikan(self):
        lomba.RIWAYAT.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            lomba.muat_riwayat()


class Mulai(unittest.TestCase):
    def test_baca_mulai(self):
        m = lomba.baca_mulai
        self.assertEqual(m("Pendaftaran: 21 Desember 2026 – 16 Februari 2027", "2027-02-16"), "2026-12-21")
        self.assertEqual(m("Batch 1: 7 Des - 27 Des 2026. Batch 2: 28 Des - 17 Jan 2027", "2027-01-17"), "2026-12-07")
        self.assertEqual(m("Periode pendaftaran dibuka mulai 18 hingga 28 Desember 2026", "2026-12-28"), "2026-12-18")
        self.assertEqual(m("Pendaftaran dibuka 10 Des 2026 Hari ini", "2027-01-04"), "2026-12-10")
        self.assertEqual(m("Early Bird: 28 Des - 5 Jan 2027", "2027-01-05"), "2026-12-28")

    def test_tanpa_tanggal_mulai(self):
        m = lomba.baca_mulai
        self.assertIsNone(m("Pendaftaran dibuka hingga 31 Januari 2027", "2027-01-31"))
        self.assertIsNone(m("Pengumuman 1 Januari 2027. Diterbitkan 3 Desember 2026", "2027-01-31"))
        self.assertIsNone(m("Pendaftaran: 1 - 5 Januari 2027", None))


if __name__ == "__main__":
    unittest.main()
