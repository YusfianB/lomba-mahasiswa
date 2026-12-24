"""Sumber lomba Indonesia yang menuliskan sasaran peserta sebagai label, jadi dinilai dari label itu.

Tiap sumber mengembalikan [{judul, url, ...}]; butir yang belum lengkap diisi oleh fungsi di RINCI.
"""
import html
import json
import re
import unicodedata
from datetime import date, datetime, timedelta

import lomba
from lomba import baca_mulai, baca_tanggal, unduh

SASARAN = r"(?:Pelajar|Siswa|Mahasiswa|Umum|Pemuda|Santri|SD|SMP|SMA|SMK|MA|Sederajat)"
TANGGAL = r"((?:\d{1,2}(?: [a-z]+)?(?: 20\d\d)?\s*(?:[-–—]|s/d|sampai|hingga)\s*)?\d{1,2} [a-z]+ 20\d\d)"


def teks(sumber):
    # Judul bergaya huruf tebal matematika (𝗟𝗢𝗠𝗕𝗔) dijadikan huruf biasa agar bisa dicari.
    return unicodedata.normalize("NFKC", lomba.teks(sumber))


def nilai(peserta):
    """Status dari label peserta, misalnya ['Mahasiswa', 'SMA/SMK']."""
    p = " ".join(peserta).lower()
    if re.search(r"mahasiswa|\bs1\b|umum", p):
        return "cocok", ""
    return ("tolak", "khusus pelajar") if p else ("cek", "syarat peserta tidak jelas")


def potong(t, batas=170):
    t = re.sub(r"\s+", " ", re.sub(r"[^\w\s.,:;!?%&()/'\"+–-]", "", t)).strip()
    return t if len(t) <= batas else t[:batas].rsplit(" ", 1)[0].rstrip(" ,.:;-") + "…"


def biaya(t):
    """Bila teks menyebut gratis dan juga harga, harga yang disebut lebih dulu dianggap biaya daftar.
    Harga setelah kata gratis berarti gratis hanya di tahap awal, jadi tidak diberi label."""
    gratis = re.search(r"(?i)pendaftaran(?:nya)?\s*:?\s*(?:100% )?gratis|gratis (?:tanpa biaya )?pendaftaran|tanpa biaya|tidak dipungut biaya"
                       r"|bersifat gratis|(?:htm|biaya|registration fee)[^.\d]{0,25}(?:gratis|\bfree\b)|free registration", t)
    harga = re.search(r"(?i)\b(?:htm|biaya|registration fee)\b.{0,50}?(?:rp|idr|\d{2,3}[.,]\d{3}|\d+k\b)", t)
    if gratis and harga:
        return "Berbayar" if harga.start() < gratis.start() else ""
    if gratis:
        return "" if "tahap awal" in t[max(0, gratis.start() - 60):gratis.end()].lower() else "Gratis"
    return "Berbayar" if harga else ""


# --- kabarlomba.com: umpan Blogger, isi lengkap dalam satu permintaan ---

def judul_kabarlomba(judul):
    """Buang ekor 'untuk Mahasiswa, Hadiah Uang Tunai' yang ditambahkan blog; kembalikan (judul, sasaran di ekor)."""
    inti = re.split(r"[,:]?(?: dan| Total)? (?:Berh|H)adiah\b", judul)[0]
    m = re.search(rf"(?:[ ,&/:]+(?:(?:dan|untuk|Tingkat|Terbuka|Gratis|Total|{SASARAN})\b))+$", inti)
    return (inti[:m.start()], m[0]) if m else (inti, "")


def kabarlomba():
    hasil = []
    for e in json.loads(unduh("https://www.kabarlomba.com/feeds/posts/default?alt=json&max-results=150"))["feed"]["entry"]:
        url = next((l["href"] for l in e["link"] if l["rel"] == "alternate"), "")
        isi = teks(e["content"]["$t"])
        m = re.search(r"(?i)deadline(?: pendaftaran)?\s*:?\s*(?:\d{1,2}\s*[-–]\s*)?(\d{1,2} [a-z]+ 20\d\d)", isi)
        if not url or not m:
            continue  # rangkuman bulanan, bukan lomba
        label = [c["term"] for c in e.get("category", [])]
        lengkap = teks(e["title"]["$t"])
        judul, ekor = judul_kabarlomba(lengkap)
        # Label blog kadang keliru; sasaran di judul lebih dipercaya bila hanya menyebut sekolah.
        khusus = re.search(r"Pelajar|Siswa|\bSD|SMP|SMA|SMK", ekor) and not re.search("Mahasiswa|Umum", ekor)
        status, alasan = ("tolak", "khusus pelajar") if khusus else \
            nilai([x for x in label if re.search("Mahasiswa|Umum|SMA|SMP|SD", x)])
        uraian = isi.split(lengkap, 1)[-1] if lengkap in isi else ""
        uraian = re.sub(r"^\s*Halo,? (?:Sobat KabarLomba|para pencari info lomba) ?[!,]\s*", "", uraian)
        hasil.append({"judul": judul, "url": url, "deadline": baca_tanggal(m[1]), "isi": isi[:3500],
                      "mulai": baca_mulai(isi, baca_tanggal(m[1])),
                      "tingkat": "internasional" if "Lomba Internasional" in label else "nasional",
                      "penyelenggara": "", "biaya": "Gratis" if re.search(r"\bGratis\b(?!\?)", lengkap) else biaya(isi), "hadiah": "",
                      "ringkasan": potong(uraian), "status": status, "alasan": alasan})
    return hasil


# --- silomba.id: peta situs, lalu halaman tiap lomba ---

def silomba():
    batas = (date.today() - timedelta(days=60)).isoformat()
    peta = re.findall(r"<loc>(https://silomba\.id/lomba/[^<]+)</loc>\s*<lastmod>([^<]+)", unduh("https://silomba.id/sitemap.xml"))
    peta = sorted((p for p in peta if p[1][:10] >= batas), key=lambda p: p[1], reverse=True)[:150]
    return [{"judul": "", "url": u, "sumber": "silomba"} for u, _ in peta]


def deadline_silomba(linimasa, isi):
    """linimasa: [(tanggal, nama tahap)]. Tahap pendaftaran didahulukan daripada pengumpulan karya,
    dan deskripsi hanya dipakai bila linimasa tidak menyebutkannya."""
    tahap = (r"daftar|regist|batch|gelombang|early", r"pengumpulan|submi|deadline|batas|periode")
    for pola in tahap:
        t = [baca_tanggal(tgl) for tgl, nama in linimasa
             if re.search(pola, nama, re.I) and not re.search(r"pengumuman|seleksi|ulang", nama, re.I)]
        if any(t):
            return max(filter(None, t))
    for pola in tahap:
        t = [baca_tanggal(x) for x in re.findall(rf"(?i)(?:{pola})[^.!?\d]{{0,30}}(?:\d\s*[:(]\s*)?{TANGGAL}", isi)]
        if any(t):
            return max(filter(None, t))
    return None


def rinci_silomba(item):
    item.pop("sumber")
    mentah = unduh(item["url"])
    isi = teks(mentah)
    m = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", mentah)
    peserta = [teks(p) for p in re.findall(r"lucide-users[^>]*>.*?</svg>([^<]+)</div>", mentah)]
    blok = re.search(r"(?s)>Timeline</h2>(.*?)</ol>", mentah)
    linimasa = [(teks(a), teks(b)) for a, b in re.findall(
        r"(?s)<p[^>]*>(.*?)</p><h3[^>]*>(.*?)</h3>", re.sub(r"<!--.*?-->", "", blok[1]))] if blok else []
    uraian = re.search(r"Deskripsi Lomba (.*?)(?: Silomba hanya media|$)", isi)
    uraian = uraian[1] if uraian else ""
    judul = teks(m[1]) if m else item["url"]
    status, alasan = nilai([p for p in peserta if not re.search(r"\d", p)])
    if "Pendaftaran Ditutup" in isi:
        status, alasan = "tolak", "pendaftaran ditutup"
    deadline = deadline_silomba(linimasa, uraian)
    tahap = " ".join(f"{nama}: {tgl}." for tgl, nama in linimasa) + " " + uraian
    return item | {"judul": judul, "deadline": deadline, "mulai": baca_mulai(tahap, deadline), "isi": uraian[:3500],
                   "tingkat": "internasional" if re.search(r"(?i)\binternational|\binternasional", judul) else "nasional",
                   "penyelenggara": "", "biaya": biaya(uraian), "hadiah": "", "ringkasan": potong(uraian),
                   "status": status, "alasan": alasan}


# --- lombakita.com: satu halaman daftar, rincian peserta di halaman lomba ---

def lombakita():
    pola = (r'(?s)class="competition-title-link" href="([^"]+)"><span class="competition-title-text">(.*?)</span>'
            r'.*?<time dateTime="([^"]+)"')
    hasil = []
    for url, judul, waktu in re.findall(pola, unduh("https://lombakita.com/competitions")):
        wib = datetime.fromisoformat(waktu.replace("Z", "+00:00")) + timedelta(hours=7)
        hasil.append({"judul": teks(judul), "url": "https://lombakita.com" + html.unescape(url),
                      "deadline": wib.date().isoformat(), "sumber": "lombakita"})
    return hasil


def rinci_lombakita(item):
    item.pop("sumber")
    mentah = unduh(item["url"])
    isi = teks(mentah)
    peserta = [teks(p) for p in re.findall(r"(?s)<dt>Peserta</dt><dd>(.*?)</dd>", mentah)]
    oleh = re.search(r"Diselenggarakan oleh (.{2,80}?) Masuk untuk", isi)
    harga = re.search(r"Biaya pendaftaran (Gratis|Rp [\d.]+)", isi)
    status, alasan = nilai(peserta)
    linimasa = isi[isi.find("Linimasa"):][:200]
    return item | {"mulai": baca_mulai(linimasa, item["deadline"]), "isi": isi[:3500], "penyelenggara": oleh[1] if oleh else "",
                   "tingkat": "internasional" if re.search(r"(?i)\binternational|\binternasional", item["judul"]) else "nasional",
                   "biaya": harga[1] if harga else "", "hadiah": "", "ringkasan": "", "status": status, "alasan": alasan}


SUMBER = {"kabarlomba": kabarlomba, "silomba": silomba, "lombakita": lombakita}
RINCI = {"silomba": rinci_silomba, "lombakita": rinci_lombakita}
