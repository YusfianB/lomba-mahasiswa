"""Penyaring tanpa AI: menilai dari teks halaman apakah mahasiswa S1 boleh ikut.

saring(item) mengembalikan (status, alasan); status: cocok, cek (syarat tidak jelas), atau tolak.
"""
import re

JENIS = r"(?:Kompetisi|Pendanaan Project|Leadership|Konferensi, Forum & Summit|Konferensi|Seminar|Volunteer|Exchange|Internship|Riset|Beasiswa)"
JENJANG = r"(?:SD|SMP|SMA|D1|D2|D3|D4|S1|S2|S3|Non-Degree|Gap Year|Profesi)"

MAHASISWA = r"mahasiswa|undergraduate|university student|\bs1\b|perguruan tinggi"
SEKOLAH = r"\bsiswa|\bpelajar|\bsma\b|\bsmk\b|\bsmp\b|sekolah menengah"
UMUM = r"(?:untuk|bagi) umum|masyarakat umum|semua kalangan|berbagai latar belakang|tidak (?:ada|memiliki) batasan (?:usia|negara)"
TERTUTUP = r"hanya terbuka bagi anggota|merupakan anggota komunitas"
WARTAWAN = r"kartu pers|insan pers"
PASCASARJANA = r"\bs3\b|\bphd\b|doktor|magister"


def bagian(isi):
    """Pecah teks halaman menjadi jenis acara, jenjang, dan syarat."""
    jenis = re.findall(rf"Kategori (?:Lomba )?((?:{JENIS} )+)", isi)
    jenjang = re.findall(rf"Jenjang Pendidikan ((?:{JENJANG} )+)", isi)
    m = re.search(r"Persyaratan (?:Persyaratan Umum|Lainnya) (.*)", isi)
    return (jenis[-1] if jenis else ""), (jenjang[-1].split() if jenjang else []), (m[1] if m else "")


def rentang_usia(teks):
    m = re.search(r"(?:usia|berusia) (?:antara )?(\d{1,2})\s*(?:–|-|sampai|hingga)\s*(\d{1,2})", teks)
    return (int(m[1]), int(m[2])) if m else None


def saring(item):
    isi = item["isi"]
    if "luarkampus.id" in item["url"]:
        jenis, jenjang, syarat = bagian(isi)
        if jenis and "Kompetisi" not in jenis:
            # Ada lomba proposal yang diberi jenis "Pendanaan Project".
            if "Pendanaan" in jenis and "kompetisi" in isi.lower() and re.search(r"mahasiswa[^.]{0,40}s1\b", syarat.lower() + isi.lower()):
                return "cek", "berupa pendanaan proyek"
            return "tolak", "bukan lomba"
    else:
        # Dua situs lain menulis sasaran peserta di awal halaman.
        jenjang, syarat = [], isi[:700]
    s = re.sub(r"lulusan perguruan tinggi", "lulusan", syarat.lower())
    umum, usia = re.search(UMUM, s), rentang_usia(s)

    if re.search(TERTUTUP, s) and not umum:
        return "tolak", "khusus anggota"
    if usia and usia[1] <= 18:
        return "tolak", "khusus usia sekolah"
    if re.search(PASCASARJANA, s) and not re.search(r"\bs1\b|undergraduate|sarjana \(", s):
        return "tolak", "khusus S2/S3"
    # Label S1 yang bertentangan dengan teks: biarkan pembaca memeriksa daripada salah membuang.
    bentrok = lambda alasan: ("cek", "label dan syarat bertentangan") if "S1" in jenjang else ("tolak", alasan)
    if re.search(WARTAWAN, s) and not umum:
        return bentrok("khusus wartawan")
    if re.search(MAHASISWA, s):
        return "cocok", ""
    if re.search(SEKOLAH, s):
        return bentrok("khusus pelajar")
    if umum or (usia and usia[0] <= 20 and usia[1] >= 21 and "lulusan" not in s):
        return "cocok", ""
    # Label jenjang sering keliru, jadi hanya dipercaya bila tidak ada teks syarat.
    if not syarat and jenjang and "S1" not in jenjang:
        return "tolak", "jenjang tidak mencakup S1"
    return "cek", "syarat peserta tidak jelas"


def biaya(item):
    isi = item["isi"]
    if re.search(r"Event Ini Gratis|(?i:tanpa biaya|tidak dipungut biaya|pendaftaran gratis)", isi) \
            or re.search(r"\bgratis\b", item["judul"].lower()):
        return "Gratis"
    if re.search(r"Event Ini Berbayar|(?i:membayar biaya pendaftaran|biaya (?:registrasi|pendaftaran)[^.]{0,60}rp)", isi):
        return "Berbayar"
    return ""


def tingkat(item):
    return "internasional" if re.search(r"Tingkat Internasional|(?i:\binternasional\b|international)", item["judul"] + " " + item["isi"][:600]) else "nasional"


def penyelenggara(item):
    m = re.search(r"(.*?) Simpan Bagikan Event Ini", item["isi"])
    if m and item["judul"] in m[1]:
        return m[1].rsplit(item["judul"], 1)[1].strip()
    m = re.search(r"Penyelenggara (.{3,60}?)(?= [A-Z][a-z]+ [a-z]|$|\. )", item["isi"][:400])
    return m[1].strip() if m and "lombahub" in item["url"] else ""


def ringkasan(item, batas=170):
    m = re.search(r"Tentang Event (.*?)(?: Kategori (?:Lomba )?" + JENIS + r"| Persyaratan |$)", item["isi"])
    t = m[1].strip() if m else ""
    if t.startswith("Kategori "):
        return ""
    if len(t) <= batas:
        return t
    return t[:batas].rsplit(" ", 1)[0].rstrip(" ,.:;-") + "…"
