import unittest

import indonesia
import internasional
import lomba
import mawapres
import saring
import terjemah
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


class Mawapres(unittest.TestCase):
    def baca(self, isi, tingkat="nasional", **b):
        return mawapres.baca({"judul": "Lomba X", "url": "https://silomba.com/x", "isi": isi} | b, tingkat)

    def test_peserta(self):
        for isi, harap in (("Dapat diikuti secara individu maupun tim maksimal 3 orang.", ["perorangan", "tim"]),
                           ("Lomba bersifat individu, bukan kelompok atau perwakilan instansi.", ["perorangan"]),
                           ("Take part alone or in a team of 2 to 5 members.", ["perorangan", "tim"]),
                           ("Keputusan tim juri tidak dapat diganggu gugat.", []), ("Terbuka untuk mahasiswa.", [])):
            self.assertEqual(self.baca(isi)["peserta"], harap, isi)

    def test_dapat(self):
        for isi, harap in (("Total hadiah Rp 5.000.000 dan karya dibukukan.", ["uang", "publikasi"]),
                           ("Biaya pendaftaran Rp 50.000.", []), ("Karya belum pernah dipublikasikan.", []),
                           ("Subtema: literasi investasi.", []), ("Pemenang memperoleh beasiswa.", ["dana"])):
            self.assertEqual(self.baca(isi)["dapat"], harap, isi)

    def test_lembaga(self):
        self.assertEqual(self.baca("Lomba esai.", penyelenggara="BEM Universitas X")["lembaga"], "kampus")
        self.assertEqual(self.baca("Lomba esai.", penyelenggara="Kementerian Agama")["lembaga"], "lembaga")
        self.assertEqual(self.baca("Lomba esai.", penyelenggara="PT Maju")["lembaga"], "lain")
        self.assertEqual(self.baca("Terbuka untuk mahasiswa universitas mana pun.")["lembaga"], "")

    def test_tingkat(self):
        self.assertEqual(self.baca("Open to students in Southeast Asia.", "internasional")["tingkat"], "regional")
        self.assertEqual(self.baca("Open to students in Southeast Asia and worldwide.", "internasional")["tingkat"], "internasional")
        self.assertEqual(self.baca("E-sertifikat juara nasional.", "internasional")["tingkat"], "nasional")
        self.assertEqual(self.baca("Kompetisi berskala internasional.")["tingkat"], "internasional")

    def test_skor(self):
        for tingkat, peserta, harap in (("internasional", ["perorangan"], (40, 50)), ("internasional", ["tim"], (30, 40)),
                                        ("regional", ["perorangan"], (30, 40)), ("nasional", ["tim"], (10, 20)),
                                        ("nasional", [], (10, 30)), ("nasional", ["perorangan", "tim"], (10, 30))):
            self.assertEqual(mawapres.skor({"tingkat": tingkat, "peserta": peserta}), harap)

    def test_perlu_cek(self):
        self.assertTrue(mawapres.perlu_cek({"biaya": "Rp 50.000", "lembaga": ""}))
        self.assertFalse(mawapres.perlu_cek({"biaya": "Rp 50.000", "lembaga": "kampus"}))
        self.assertFalse(mawapres.perlu_cek({"biaya": "Gratis", "lembaga": ""}))
        self.assertFalse(mawapres.perlu_cek({"biaya": "", "lembaga": ""}))

    def test_tersimpan_dan_tampil(self):
        d = situs.perbarui([], [k("Mahasiswa aktif S1, individu.")], [], "2027-01-01")
        self.assertEqual((d[0]["peserta"], d[0]["lembaga"]), (["perorangan"], "kampus"))
        li = situs.baris(d[0], "2027-01-01")
        self.assertIn('data-skor="20 30"', li)
        self.assertIn("Skor juara 1: 20–30", li)


class Indonesia(unittest.TestCase):
    def test_judul(self):
        j = indonesia.judul_kabarlomba
        self.assertEqual(j("PRIME 2027 SPE UB SC Mahasiswa, Hadiah Uang Tunai & Piala"), ("PRIME 2027 SPE UB SC", " Mahasiswa"))
        self.assertEqual(j("Lomba Poster SiberFest 2027 Gratis: Hadiah Jutaan Rupiah untuk Siswa SMA/SMK")[0], "Lomba Poster SiberFest 2027")
        self.assertEqual(j("NARASI 2027: Lomba Esai Nasional Mahasiswa, 8 Kategori dan Hadiah Uang")[0],
                         "NARASI 2027: Lomba Esai Nasional Mahasiswa, 8 Kategori")

    def test_sasaran(self):
        self.assertEqual(indonesia.nilai(["Mahasiswa", "SMA/SMK"])[0], "cocok")
        self.assertEqual(indonesia.nilai(["SMA/SMK", "SMP"])[0], "tolak")
        self.assertEqual(indonesia.nilai([])[0], "cek")

    def test_deadline(self):
        d = indonesia.deadline_silomba
        self.assertEqual(d([("28 Des - 17 Jan 2027", "Batch 2"), ("22 Jan 2027", "Pengumpulan"), ("31 Jan 2027", "Pengumuman")], ""), "2027-01-17")
        self.assertEqual(d([], "Pendaftaran: 21 Desember 2026 – 16 Februari 2027 Pengumuman: 27 Februari 2027"), "2027-02-16")
        self.assertEqual(d([], "Pendaftaran ditutup Minggu, 31 Januari 2027 pukul 23.59. Final 4 Februari 2027"), "2027-01-31")
        self.assertIsNone(d([], "Pengumuman 27 Februari 2027"))

    def test_biaya(self):
        self.assertEqual(indonesia.biaya("Pendaftaran: GRATIS!"), "Gratis")
        self.assertEqual(indonesia.biaya("GRATIS buat 5 tim pertama!"), "")
        self.assertEqual(indonesia.biaya("HTM: 60.019 (Batch 1)"), "Berbayar")
        self.assertEqual(indonesia.biaya("Biaya mulai Rp15.000 per karya. Modul tanpa biaya."), "Berbayar")
        self.assertEqual(indonesia.biaya("Tahap awal tidak dipungut biaya."), "")
        self.assertEqual(indonesia.biaya("Abstrak bersifat gratis. Finalis membayar biaya Rp100.000."), "")

    def test_acara_sama(self):
        x = lambda judul, situs, deadline="2027-01-07", **k: {"judul": judul, "url": f"https://{situs}/{judul}", "deadline": deadline, **k}
        a = x("Lomba Infografis INVISCO BEM FISIP UNTAN 2027", "a.id")
        self.assertTrue(lomba.sudah_ada(x("INVISCO - Information to Visual Competition", "b.id"), [a]))
        self.assertTrue(lomba.sudah_ada(x("LOMBA INFOGRAFIS INVISCO 2026", "b.id", "2027-01-17"), [a]))
        self.assertFalse(lomba.sudah_ada(x("Lomba Esai BEM FISIP UNTAN", "b.id"), [a]))
        self.assertFalse(lomba.sudah_ada(x("Lomba Esai INVISCO", "a.id"), [a]))
        self.assertFalse(lomba.sudah_ada(x("Lomba Esai INVISCO", "b.id"), [a | {"status": "tolak"}]))
        self.assertFalse(lomba.sudah_ada(x("Lomba Esai INVISCO", "b.id", "2027-05-01"), [a]))


class Terjemah(unittest.TestCase):
    EN = "The contest is open to students of all ages and countries."

    def test_bahasa(self):
        self.assertTrue(terjemah.inggris(self.EN))
        self.assertFalse(terjemah.inggris("Lomba desain untuk mahasiswa dan umum dari seluruh Indonesia."))

    def test_gagal_tetap_asli(self):
        def minta(t):
            raise ValueError("jatah habis")
        i = {"ringkasan": self.EN, "deadline": "2027-01-01"}
        self.assertEqual(terjemah.lengkapi([i], minta), (0, ["jatah habis"]))
        self.assertNotIn("ringkasan_id", i)

    def test_hanya_yang_perlu(self):
        daftar = [{"ringkasan": self.EN, "deadline": "2027-01-01"}, {"ringkasan": "Lomba esai untuk umum.", "deadline": "2027-01-01"},
                  {"ringkasan": self.EN, "ringkasan_id": "sudah", "deadline": "2027-01-01"}]
        self.assertEqual(terjemah.lengkapi(daftar, lambda t: "<b>terjemahan"), (1, []))
        self.assertEqual(daftar[2]["ringkasan_id"], "sudah")
        self.assertIn("&lt;b&gt;terjemahan", situs.ringkasan(daftar[0]))


class Bidang(unittest.TestCase):
    def test_bidang(self):
        from bidang import bidang
        self.assertEqual(bidang("National Business Plan & Essay Competition"), ["esai", "bisnis"])
        self.assertEqual(bidang("QuillCTF January 2027"), ["teknologi"])
        self.assertEqual(bidang("LUNATHON 2027", "7 hari ngoding"), ["teknologi"])
        self.assertEqual(bidang("Lomba Ceramah Nasional"), ["pidato"])
        self.assertEqual(bidang("Lomba Desain Poster Nasional"), ["poster"])
        self.assertEqual(bidang("Architecture and Design Awards"), ["desain", "arsitektur"])
        self.assertEqual(bidang("Cipta Karya Nasional"), ["lain"])

    def test_uraian_melengkapi_judul_yang_hanya_tema(self):
        from bidang import bidang
        self.assertEqual(bidang("MIPA Syariah Expo", "Esai ilmiah dan poster dakwah"), ["esai", "poster", "islam"])
        self.assertEqual(bidang("Lomba Puisi Nasional", "Hadiah untuk penulis esai dan artikel"), ["sastra"])


class Internasional(unittest.TestCase):
    def test_gugur(self):
        g = internasional.gugur
        self.assertIn("sekolah", g("Essay Contest", "Are you aged 10-18? University credit.", True))
        self.assertIn("sekolah", g("Space Contest", "Students up to 12th grade.", True))
        self.assertIn("bukan", g("IELTS Prep Scholarship", "students", True))
        self.assertIn("profesional", g("Design Awards", "Entry fee applies to studios.", False))
        self.assertIsNone(g("AI Hackathon (ages 7–24)", "students", True))
        self.assertIsNone(g("Poster Competition", "Designers of any nationality.", True))

    def test_aturan_drivendata(self):
        n = internasional.nilai_aturan
        self.assertEqual(n("Eligibility The Competition is open to any natural person who is 18 years of age.")[0], "cocok")
        self.assertEqual(n("Eligibility This competition is open to all, but prizes need a permanent resident of the United States.")[0], "tolak")
        self.assertEqual(n("Rules")[0], "cek")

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
