import unittest

import internasional
import lomba
import saring
import situs


def k(syarat, jenis="Kompetisi", jenjang="", url="https://luarkampus.id/events/x", judul="Lomba X"):
    j = f"Jenjang Pendidikan {jenjang} " if jenjang else ""
    p = f"Persyaratan Persyaratan Umum {syarat} " if syarat else ""
    return {"judul": judul, "url": url, "deadline": "2027-01-10",
            "isi": f"Lomba X BEM Simpan Bagikan Event Ini Gratis Tentang Event Lomba esai. Kategori {jenis} {j}{p}"}


class Saring(unittest.TestCase):
    def uji(self, harap, *a, **b):
        self.assertEqual(saring.saring(k(*a, **b))[0], harap)

    def test_peserta(self):
        self.uji("cocok", "Mahasiswa aktif D3/S1.")
        self.uji("cocok", "Terbuka untuk siswa SMA dan mahasiswa.")
        self.uji("cocok", "Terbuka untuk umum.")
        self.uji("tolak", "Siswa SMA/sederajat.", jenjang="SMA")
        self.uji("tolak", "Peserta berusia 8–18 tahun.")
        self.uji("tolak", "Terbuka untuk peneliti jenjang S3.")
        self.uji("tolak", "Hanya terbuka bagi anggota himpunan mahasiswa.")
        self.uji("tolak", "Mahasiswa aktif.", jenis="Leadership")

    def test_tidak_jelas(self):
        self.uji("cek", "Unggah karya ke Instagram.", jenjang="SMP")
        self.uji("cek", "", jenjang="S1")
        self.uji("cek", "Siswa SMA/sederajat.", jenjang="SMA S1")
        self.uji("cek", "Wajib kartu pers. Bukan staf perguruan tinggi.", jenjang="S1")
        self.uji("tolak", "", jenjang="SMA")

    def test_rincian(self):
        i = k("Mahasiswa.")
        self.assertEqual((saring.biaya(i), saring.penyelenggara(i), saring.ringkasan(i)), ("Gratis", "BEM", "Lomba esai."))


class Internasional(unittest.TestCase):
    def test_gugur(self):
        g = internasional.gugur
        self.assertIn("sekolah", g("Essay Contest", "Are you aged 10-18? University credit.", True))
        self.assertIn("sekolah", g("Space Contest", "Students up to 12th grade.", True))
        self.assertIn("bukan", g("IELTS Prep Scholarship", "students", True))
        self.assertIn("profesional", g("Design Awards", "Entry fee applies to studios.", False))
        self.assertIsNone(g("AI Hackathon (ages 7–24)", "students", True))
        self.assertIsNone(g("Poster Competition", "Designers of any nationality.", True))

    def test_kembar_antar_situs(self):
        a = {"judul": "Hult Prize 2027", "url": "https://a.id/1", "deadline": "2027-02-28"}
        b = {"judul": "iF Design Student Award", "url": "https://a.id/2", "deadline": "2027-02-03"}
        r = [{"judul": "iF DESIGN STUDENT AWARD 2027 - Concept", "url": "https://b.id/2", "deadline": "2027-02-03"},
             {"judul": "Hult Case 2027", "url": "https://b.id/1", "deadline": "2027-02-28"}]
        self.assertTrue(lomba.sudah_ada(b, r))
        self.assertTrue(lomba.judul_termuat("Excellence Awards (IEA) 2027", "Excellence Awards 2027"))
        self.assertFalse(lomba.judul_termuat("Lomba Esai (SMA)", "Lomba Esai (S1)"))
        self.assertFalse(lomba.sudah_ada(a, r))


class Situs(unittest.TestCase):
    def test_tidak_diulang(self):
        a = situs.perbarui([], [k("Mahasiswa.")], [], "2027-01-01")
        b = situs.perbarui(a, [k("Mahasiswa.", url="https://lombahub.com/x")], [], "2027-01-02")
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["tanggal"], "2027-01-01")

    def test_tanpa_deadline_diperiksa_lagi_besok(self):
        self.assertEqual(situs.perbarui([], [k("Mahasiswa.") | {"deadline": None}], [], "2027-01-01"), [])

    def test_halaman(self):
        d = situs.perbarui([], [k("Mahasiswa.", judul="<script>x</script>")], [], "2027-01-01")
        d += [d[0] | {"judul": "Sudah lewat", "deadline": "2026-12-31"}, d[0] | {"judul": "Jahat", "url": "javascript:x"},
              d[0] | {"judul": "Dibuang", "status": "tolak"}]
        h = situs.halaman(d, "2027-01-02")
        self.assertIn("&lt;script&gt;x", h)
        for t in ("Sudah lewat", "Jahat", "Dibuang", "{{"):
            self.assertNotIn(t, h)
        self.assertEqual(h.count("<li "), 1)


if __name__ == "__main__":
    unittest.main()
