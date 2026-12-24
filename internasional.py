"""Sumber lomba internasional. Hasil rinciannya sudah memuat status, jadi tidak lewat saring.py."""
import html
import re

from lomba import baca_tanggal, teks, unduh

SEMUA = (r"open to (?:all|everyone|anyone|any|students|artists|designers|photographers|creators|individuals|participants)"
         r"|(?:all|any) (?:nationalit|countr)|worldwide|(?:around|across|all over) the world|around the globe"
         r"|no (?:age|nationality|geographic\w*) (?:limit|restriction)|no restrictions? on|international (?:artists|students|entries)"
         r"|undergraduate|university students|students? (?:from|of) (?:any|all)")
SEKOLAH = r"high[- ]school|secondary school|middle school|ages? (?:\d{1,2}) ?(?:-|–|to) ?1[0-8]\b"
PERGURUAN = r"undergraduate|universit|college|bachelor|all ages|no age"


BUKAN_LOMBA = r"scholarship|accelerator|fellowship|\bgrants?\b|residenc|anthology|call for submissions|webinar"


def gugur(judul, t, gratis):
    """Alasan penolakan yang berlaku untuk semua sumber internasional, atau None."""
    j, t = judul.lower(), t.lower()
    if re.search(BUKAN_LOMBA, j) and not re.search(r"competition|contest|challenge", j):
        return "bukan lomba"
    usia = [int(b) for b in re.findall(r"\bage[sd]?(?: between)? \d{1,2} ?(?:-|–|to|and) ?(\d{1,2})\b", j + " " + t)]
    kuliah = re.search(r"undergraduate|universit|college students|bachelor", t)
    if (usia and max(usia) <= 18) or (not kuliah and re.search(r"12th grade|grades? \d{1,2} ?(?:-|–|to) ?12\b", t)):
        return "khusus usia sekolah"
    if re.search(r"open to (?:professional|companies)", t) and not re.search(r"student|amateur", t):
        return "khusus profesional"
    # Penghargaan industri umumnya berbayar dan menilai karya komersial.
    if not gratis and not re.search(r"student|universit|young|youth|emerging|amateur", j + " " + t):
        return "ajang profesional tanpa jalur mahasiswa"
    return None


def meta(sumber):
    m = re.search(r'<meta[^>]+(?:name|property)="(?:og:)?description"[^>]+content="([^"]+)"', sumber)
    return teks(html.unescape(m[1])) if m else ""


def potong(t, batas=170):
    return t if len(t) <= batas else t[:batas].rsplit(" ", 1)[0].rstrip(" ,.:;-") + "…"


# --- studentcompetitions.com: jenjang dan wilayah tertulis di halaman rincian ---

def studentcompetitions():
    dasar, item = "https://studentcompetitions.com/competitions", {}
    for hal in range(1, 16):
        daftar = re.findall(r'"name":"((?:[^"\\]|\\.)*)","url":"(https://studentcompetitions\.com/competitions/[\w-]+)"',
                            unduh(f"{dasar}?page={hal}"))
        baru = [u for _, u in daftar if u not in item]
        if not baru:
            break
        item |= {u: {"judul": "", "url": u, "sumber": "studentcompetitions"} for u in baru}
    return list(item.values())


def rinci_studentcompetitions(item):
    item.pop("sumber")
    mentah = unduh(item["url"])
    isi = teks(mentah)
    m = re.search(r"How we curate Deadline (.*?) in .*?Eligibility (.*?) Region (.*?) About the competition (.*)", isi)
    judul = teks(re.search(r"(?s)<title[^>]*>(.*?)</title>", mentah)[1]).split(" | StudentCompetitions")[0]
    item |= {"judul": judul, "deadline": None, "isi": isi[:3500], "tingkat": "internasional"}
    if not m:
        return item
    peserta, wilayah, uraian = m[2], m[3], m[4].split("Ready to apply?")[0]
    oleh = re.search(re.escape(judul) + r" by (.{2,120}?) · ", isi)
    hadiah = re.search(r"Prize · (?:Cash|Mixed/Other|Other award) (.{1,60}?) Eligibility", isi)
    item |= {"deadline": baca_tanggal(m[1]), "isi": f"Eligibility {peserta} Region {wilayah}. {uraian}"[:3500],
             "penyelenggara": oleh[1] if oleh else "", "ringkasan": potong(meta(mentah) or uraian),
             "hadiah": hadiah[1] if hadiah and re.search(r"\d", hadiah[1]) and re.search(r"[A-Z]{3}|[$€£]", hadiah[1]) else "",
             "biaya": biaya(uraian) or ("Gratis" if "Free to enter" in isi[:isi.find(" Eligibility ")] else "")}
    item["hadiah"] = item["hadiah"].replace("Free to enter", "").strip()
    item["ringkasan"] = re.sub(r"^Deadline \d{1,2} \w+ \d{4}\.\s*", "", item["ringkasan"])
    alasan = gugur(judul, item["isi"], item["biaya"] == "Gratis")
    if alasan and not (alasan.startswith("ajang") and "Bachelor" in peserta):
        item["status"], item["alasan"] = "tolak", alasan
    elif not re.search(r"Global|Asia", wilayah):
        item["status"], item["alasan"] = "tolak", "wilayah tidak mencakup Indonesia"
    elif re.search(r"Bachelor|Open to everyone", peserta):
        item["status"] = "cocok"
    elif re.search(r"High school|Master|PhD", peserta) and "Students" not in peserta.replace("High school Students", ""):
        item["status"], item["alasan"] = "tolak", "jenjang tidak mencakup S1"
    else:
        item["status"] = "cek"
    return item


def biaya(t):
    if re.search(r"(?i)free to enter|no (?:entry|participation|registration|submission) fee|entry is free|free of charge"
                 r"|free entry|free to participate|no fees? ", t):
        return "Gratis"
    return "Berbayar" if re.search(r"(?i)entry fee|registration fee|submission fee|competition cost", t) else ""


# --- contestwatchers.com: umpan RSS sudah memuat isi lengkap ---

def umpan(url, halaman):
    for hal in range(1, halaman + 1):
        for blok in re.findall(r"(?s)<item>(.*?)</item>", unduh(f"{url}?paged={hal}")):
            ambil = lambda tag: [re.sub(r"<!\[CDATA\[|\]\]>", "", x).strip()
                                 for x in re.findall(rf"(?s)<{tag}>(.*?)</{tag}>", blok)]
            yield (html.unescape(ambil("title")[0]), html.unescape(ambil("link")[0]),
                   [html.unescape(k) for k in ambil("category")], "".join(ambil("content:encoded") or ambil("description")))


def contestwatchers():
    hasil = []
    for judul, url, kategori, mentah in umpan("https://www.contestwatchers.com/feed/", 6):
        paragraf = [teks(p) for p in re.findall(r"(?s)<p[^>]*>(.*?)</p>", mentah)]
        uraian = next((p for p in paragraf if len(p) > 90 and not p.startswith("Image source")), "")
        isi = teks(mentah)
        m = re.search(r"Deadline (\d{1,2} \w+ \d{4})", isi)
        i = {"judul": judul, "url": url, "deadline": baca_tanggal(m[1]) if m else None, "isi": isi[:3500],
             "tingkat": "internasional", "penyelenggara": "", "ringkasan": potong(uraian), "biaya": biaya(isi)}
        if {"Residency", "Grant", "Workshop"} & set(kategori):
            i["status"], i["alasan"] = "tolak", "bukan lomba"
        elif alasan := gugur(judul, isi, i["biaya"] == "Gratis"):
            i["status"], i["alasan"] = "tolak", alasan
        else:
            i["status"] = "cocok" if re.search(SEMUA, isi.lower()) or "Students Only" in kategori else "cek"
        hasil.append(i)
    return hasil


# --- opportunitydesk.org: halaman rincian menolak server GitHub, jadi hanya umpan RSS yang dibaca ---

WILAYAH = {"Africa", "Asia", "America", "Europe", "Australia and Oceania"}


def opportunitydesk():
    hasil = []
    for judul, url, kategori, mentah in umpan("https://opportunitydesk.org/category/contests/feed/", 4):
        isi = teks(mentah)
        m = re.search(r"Deadline:? (.{0,20}?\w+ \d{1,2}, \d{4})", isi)
        pembuka = re.search(r"(?:Applications|Entries|Nominations) are open for .*?\d{4} ?\. (.*)", isi)
        i = {"judul": re.sub(r"\s*\([^()]*(?:prize|win|\$)[^()]*\)$", "", judul, flags=re.I), "url": url,
             "deadline": baca_tanggal(m[1]) if m else None, "isi": isi[:3500], "tingkat": "internasional",
             "penyelenggara": "", "biaya": biaya(isi),
             "ringkasan": potong(re.sub(r"\s*\[(?:…|\.\.\.)\]$", "…", pembuka[1])) if pembuka else ""}
        wilayah = WILAYAH & set(kategori)
        # Syarat peserta tidak ada di umpan, jadi yang tersisa selalu ditandai "cek".
        alasan = gugur(judul, isi, True)
        if wilayah and "Asia" not in wilayah:
            alasan = "wilayah tidak mencakup Indonesia"
        elif re.search(SEKOLAH, (judul + " " + isi).lower()) and not re.search(PERGURUAN, isi.lower()):
            alasan = "khusus pelajar"
        i["status"], i["alasan"] = ("tolak", alasan) if alasan else ("cek", "syarat tidak ada di umpan")
        hasil.append(i)
    return hasil


# --- drivendata.org: syarat peserta ada di halaman /rules/ tiap lomba ---

def drivendata():
    pola = (r'(?s)active-comp prize-comp" data-start_date="(\d{4})(\d\d)(\d\d)" data-deadline="-1(\d{4})(\d\d)(\d\d)'
            r'.*?<a[^>]*?href="([^"]+)"[^>]*?title="([^"]+)"')
    hasil = {}
    for t0, b0, h0, t, b, h, url, judul in re.findall(pola, unduh("https://www.drivendata.org/competitions/")):
        m = re.match(r"(?:https://[\w.-]+)?/competitions/\d+/[\w-]+/", url)
        if m:
            url = m[0] if m[0].startswith("https") else "https://www.drivendata.org" + m[0]
            hasil[url] = {"judul": teks(judul), "url": url, "deadline": f"{t}-{b}-{h}",
                          "mulai": f"{t0}-{b0}-{h0}", "sumber": "drivendata"}
    return list(hasil.values())


def nilai_aturan(aturan):
    """Status dari teks aturan DrivenData."""
    m = re.search(r"Eligibility (?:Restrictions )?((?:The|This) competition is .{0,900})", aturan, re.I)
    if not m:
        return "cek", "syarat tidak terbaca"
    if re.search(r"permanent resident of the United States|only (?:to )?(?:U\.?S\.?|United States)", m[1]):
        return "tolak", "hadiah khusus warga atau penduduk AS"
    return ("cocok", "") if re.search(r"natural person|worldwide|18 years|any (?:individual|person)", m[1]) else ("cek", "")


def rinci_drivendata(item):
    utama, aturan = unduh(item["url"]), teks(unduh(item["url"] + "rules/"))
    item.pop("sumber")
    status, alasan = nilai_aturan(aturan)
    ringkas = potong(meta(utama))
    item |= {"isi": aturan[:3500], "tingkat": "internasional", "penyelenggara": "DrivenData", "biaya": "",
             "ringkasan": ringkas, "status": status, "alasan": alasan}
    return item


SUMBER = {"studentcompetitions": studentcompetitions, "contestwatchers": contestwatchers,
          "opportunitydesk": opportunitydesk, "drivendata": drivendata}
RINCI = {"studentcompetitions": rinci_studentcompetitions, "drivendata": rinci_drivendata}
