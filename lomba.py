"""Pencari lomba harian.

  python lomba.py ambil            -> tulis kandidat.json: lomba yang masih buka dan belum pernah diproses
  python lomba.py catat pilihan.json -> simpan ke riwayat dan tulis hasil/TANGGAL.md

pilihan.json: {"lolos": [{"judul","url","deadline","penyelenggara","biaya","hadiah","ringkasan"}],
               "ditolak": [{"judul","url","deadline","alasan"}]}
deadline berformat YYYY-MM-DD.
"""
import html
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

DASAR = Path(__file__).resolve().parent
RIWAYAT = DASAR / "riwayat.json"
KANDIDAT = DASAR / "kandidat.json"
HASIL = DASAR / "hasil"

BULAN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6, "jul": 7, "agu": 8, "aug": 8,
         "sep": 9, "okt": 10, "oct": 10, "nov": 11, "des": 12, "dec": 12}


def unduh(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def teks(sumber):
    sumber = re.sub(r"(?s)<(script|style|svg)\b.*?</\1>|<!--.*?-->", " ", sumber)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", sumber))).strip()


def baca_tanggal(s):
    """Tanggal terakhir berformat '7 Januari 2027' atau 'Jan 11, 2027' dalam s."""
    hasil = []
    for m in re.finditer(r"(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4})|([A-Za-z]{3})[a-z]* (\d{1,2}), (\d{4})", s or ""):
        h, b, t = (m[1], m[2], m[3]) if m[1] else (m[5], m[4], m[6])
        if b.lower() in BULAN:
            try:
                hasil.append(date(int(t), BULAN[b.lower()], int(h)))
            except ValueError:
                pass
    return hasil[-1].isoformat() if hasil else None


def baca_mulai(isi, deadline):
    """Tanggal mulai pendaftaran paling awal yang tertulis di isi, atau None. Tanggal tulisan diterbitkan tidak dianggap mulai."""
    if not deadline:
        return None
    akhir, hasil = date.fromisoformat(deadline), []
    tahap = r"(?:pendaftaran|registrasi|regist\w*|periode(?: lomba| pendaftaran)?|gelombang \w+|batch \w+|early ?bird|dibuka|mulai|sejak)"
    tgl = r"(\d{1,2})(?: ([a-z]{3,9}))?(?: (20\d\d))?"
    rentang = rf"(?i)\b{tahap}\b[^.!?\d]{{0,30}}(?:\d\s*[:(]\s*)?{tgl}\s*(?:[-–—]|s/d|sampai|hingga)\s*(?:dengan )?\d{{1,2}} ([a-z]{{3,9}})(?: (20\d\d))?"
    tunggal = r"(?i)\b(?:buka pendaftaran|pendaftaran (?:\w+ )?dibuka|dibuka|registration opens?)\b(?: pada| mulai| sejak| tanggal| \w+day,)*\s*:?\s*(\d{1,2}) ([a-z]{3,9}) (20\d\d)"
    calon = [(m[1], m[2] or m[4], m[3] or m[5]) for m in re.finditer(rentang, isi)]
    calon += [(m[1], m[2], m[3]) for m in re.finditer(tunggal, isi)]
    for h, b, t in calon:
        b = BULAN.get(b[:3].lower())
        if not b:
            continue
        try:
            d = date(int(t or akhir.year), b, int(h))
            if d > akhir:  # "28 Des - 17 Jan 2027": tahun hanya ditulis di ujung
                d = d.replace(year=d.year - 1)
        except ValueError:
            continue
        if timedelta(0) <= akhir - d <= timedelta(days=300):
            hasil.append(d)
    return min(hasil).isoformat() if hasil else None


def kunci_url(url):
    return re.sub(r"^https?://(www\.)?", "", url.split("#")[0].split("?utm")[0]).rstrip("/").lower()


def kunci_judul(judul):
    kata = re.findall(r"[a-z0-9]+", judul.lower())
    return " ".join(k for k in kata if not re.fullmatch(r"20\d\d", k))


UMUM = set("the of and for in to a an di dan untuk lomba kompetisi competition contest award awards prize international "
           "internasional national nasional global tingkat edition th nd rd st".split())


def judul_termuat(a, b):
    """Benar bila kata khas judul yang satu termuat di judul lain, misalnya 'X Y' dan 'X Y - Student Challenge'."""
    # Singkatan dalam kurung diabaikan, kecuali jenjang: "(SMA)" dan "(S1)" memang lomba berbeda.
    a, b = (re.sub(r"\((?!SD|SMP|SMA|SMK|D\d|S\d)[A-Z&]{2,10}\)", "", j) for j in (a, b))
    if kunci_judul(a) and kunci_judul(a) == kunci_judul(b):
        return True
    a, b = sorted((set(kunci_judul(j).split()) - UMUM for j in (a, b)), key=len)
    return len(a) >= 2 and a <= b


# Singkatan yang lazim di judul dan bukan nama acara.
BUKAN_NAMA = (r"LKTI?N?|LOMBA|ESAI|ESSAY|POSTER|GRATIS|NASIONAL|KTI|SMA|SMK|SMP|ASEAN|BUMN|BAZNAS|HIMA\w*|HMJ?\w{0,3}|BEM|DEMA|FK\w*|FISIP"
              r"|FMIPA|FIB|FEB\w?|STIKES|STIE|STAI|STKIP|STMIK|POLTEK\w*|I[AT][A-Z]N?|UN[A-Z]+|U[A-Z]{2,3}|GDGOC|IEEE|[IVX]+")


def nama_acara(judul):
    """Singkatan khas dalam judul, misalnya {'mtic'}. Judul yang seluruhnya kapital tidak bisa dinilai."""
    kata = re.findall(r"[A-Za-z]+", judul)
    besar = [k for k in kata if k.isupper() and len(k) >= 4]
    if sum(k.isupper() for k in kata) > len(kata) * 0.8:
        return set()
    return {k.lower() for k in besar if not re.fullmatch(BUKAN_NAMA, k)}


def acara_sama(a, b):
    """Situs berbeda, nama acara sama, deadline paling jauh 31 hari: hampir pasti acara yang sama.
    Dalam satu situs tidak dipakai, karena cabang lomba memang ditulis terpisah."""
    situs = [kunci_url(x["url"]).split("/")[0] for x in (a, b)]
    if situs[0] == situs[1] or b.get("status") in ("tolak", "ditolak", "tutup") or not (a.get("deadline") and b.get("deadline")):
        return False
    if abs(date.fromisoformat(a["deadline"]) - date.fromisoformat(b["deadline"])) > timedelta(days=31):
        return False
    kata = [set(re.findall(r"[a-z]+", x["judul"].lower())) for x in (a, b)]
    return bool(nama_acara(a["judul"]) & kata[1] or nama_acara(b["judul"]) & kata[0])


def sudah_ada(item, riwayat):
    """Sama bila URL sama, judul sama (tanpa tahun) dengan deadline berdekatan, atau deadline persis sama
    dan judul yang satu termuat di judul lain.
    Edisi tahun berikutnya tetap dianggap lomba baru."""
    for r in riwayat:
        if kunci_url(r["url"]) == kunci_url(item["url"]):
            return True
        if acara_sama(item, r):
            return True
        if item.get("deadline") and item["deadline"] == r.get("deadline") and judul_termuat(item["judul"], r["judul"]):
            return True
        if kunci_judul(r["judul"]) and kunci_judul(r["judul"]) == kunci_judul(item["judul"]):
            a, b = r.get("deadline"), item.get("deadline")
            if not a or not b or abs(date.fromisoformat(a) - date.fromisoformat(b)) <= timedelta(days=120):
                return True
    return False


def muat_riwayat():
    # Riwayat rusak harus menghentikan proses; menganggapnya kosong akan mengulang semua lomba.
    return json.loads(RIWAYAT.read_text(encoding="utf-8")) if RIWAYAT.exists() else []


def simpan(path, data):
    sementara = path.with_suffix(".tmp")
    sementara.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(sementara, path)


# --- sumber: masing-masing mengembalikan [{judul, url, deadline?}] ---

def luarkampus():
    url = set()
    for hal in range(1, 11):
        baru = set(re.findall(r'"(/events/[\w-]+)["#]', unduh(f"https://luarkampus.id/events?page={hal}"))) - url
        if not baru:
            break
        url |= baru
    return [{"judul": "", "url": "https://luarkampus.id" + u} for u in sorted(url)]


def infolomba():
    item = {}
    for hal in ("https://www.infolomba.id/", "https://www.infolomba.id/events"):
        semua_blok = re.split(r'<div class="event-container', unduh(hal))[1:]
        if not semua_blok:
            raise ValueError(f"struktur {hal} berubah")
        for blok in semua_blok:
            m = re.search(r'(?s)event-title[^>]*>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', blok)
            if m and "event-past" not in blok[:40]:
                item[m[1]] = {"judul": teks(m[2]), "url": "https://www.infolomba.id/" + m[1].lstrip("/")}
    return list(item.values())


def lombahub():
    batas = (date.today() - timedelta(days=120)).isoformat()
    peta = re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", unduh("https://lombahub.com/sitemap.xml"))
    return [{"judul": "", "url": u} for u, t in peta if "/kompetisi-lomba/" in u and t[:10] >= batas]


SUMBER = {"luarkampus": luarkampus, "infolomba": infolomba, "lombahub": lombahub}


def lengkapi(item):
    import indonesia  # kedua modul ini memakai fungsi di berkas ini
    import internasional
    if "isi" in item:
        return item
    if item.get("sumber"):
        return (internasional.RINCI | indonesia.RINCI)[item["sumber"]](item)
    mentah = unduh(item["url"])
    isi = teks(mentah)
    if not item["judul"]:
        m = re.search(r"(?s)<title[^>]*>(.*?)</title>", mentah)
        item["judul"] = re.split(r" [|—] | - LombaHub", teks(m[1]))[0].strip() if m else item["url"]
    if not item.get("deadline"):
        m = re.search(r"(?:Tutup Pendaftaran|Deadline Pendaftaran)\s*:?\s*(\d{1,2} \w+ \d{4})", isi)
        item["deadline"] = baca_tanggal(m[1]) if m else None
    awal = max(isi.rfind("Buka Pendaftaran") - 200, 0) if "luarkampus" in item["url"] else 0
    if "infolomba.id" in item["url"]:
        awal = max(isi.find("dilihat " + item["judul"]), 0)
    item["isi"] = isi[awal:].split("Rekomendasi Kelas Kelas")[0][:3500]
    m = re.search(r"Buka Pendaftaran\s*:?\s*(\d{1,2} \w+ \d{4})", isi)
    item["mulai"] = baca_mulai("Buka pendaftaran: " + m[1] if m else item["isi"], item["deadline"])
    return item


def kumpulkan(riwayat):
    """Kembalikan (kandidat baru, yang sudah tutup, pesan gagal, jumlah terdaftar)."""
    import indonesia
    import internasional
    hari_ini, gagal, semua = date.today().isoformat(), [], []
    with ThreadPoolExecutor(8) as kolam:
        for nama, f in {n: kolam.submit(s) for n, s in (SUMBER | indonesia.SUMBER | internasional.SUMBER).items()}.items():
            try:
                daftar = f.result()
                if not daftar and nama != "infolomba":  # infolomba wajar kosong bila semua lombanya sudah lewat
                    gagal.append(f"{nama}: daftar kosong")
                semua += daftar
            except Exception as e:
                gagal.append(f"{nama}: {e}")
        lewat = {kunci_url(r["url"]) for r in riwayat}
        perlu = [i for i in semua if kunci_url(i["url"]) not in lewat]
        kandidat, tutup = [], []
        for i, f in [(i, kolam.submit(lengkapi, i)) for i in perlu]:
            try:
                i = f.result()
            except Exception as e:
                gagal.append(f"{i['url']}: {e}")
                continue
            if i["deadline"] and i["deadline"] < hari_ini:
                tutup.append({"judul": i["judul"], "url": i["url"], "deadline": i["deadline"],
                              "status": "tutup", "tanggal": hari_ini})
            elif not sudah_ada(i, riwayat + kandidat):
                kandidat.append(i)
    kandidat.sort(key=lambda i: i["deadline"] or "9999")
    return kandidat, tutup, gagal, len(semua)


def ambil():
    riwayat, hari_ini = muat_riwayat(), date.today().isoformat()
    kandidat, tutup, gagal, jumlah = kumpulkan(riwayat)
    if tutup:
        simpan(RIWAYAT, riwayat + tutup)
    simpan(KANDIDAT, {"tanggal": hari_ini, "gagal": gagal, "kandidat": kandidat})
    print(f"{jumlah} terdaftar, {len(kandidat)} kandidat baru, {len(tutup)} sudah tutup -> {KANDIDAT}")
    for g in gagal:
        print("GAGAL", g)


def catat(berkas):
    pilihan = json.loads(Path(berkas).read_text(encoding="utf-8"))
    riwayat, hari_ini, baru = muat_riwayat(), date.today().isoformat(), []
    for i in pilihan.get("lolos", []):
        date.fromisoformat(i["deadline"])
        if i["deadline"] < hari_ini:
            print("DILEWATI (tutup):", i["judul"])
        elif sudah_ada(i, riwayat):
            print("DILEWATI (sudah pernah):", i["judul"])
        else:
            baru.append(i)
            riwayat.append({"judul": i["judul"], "url": i["url"], "deadline": i["deadline"],
                            "status": "diberikan", "tanggal": hari_ini})
    for i in pilihan.get("ditolak", []):
        if not sudah_ada(i, riwayat):
            riwayat.append({"judul": i["judul"], "url": i["url"], "deadline": i.get("deadline"),
                            "status": "ditolak", "alasan": i.get("alasan", ""), "tanggal": hari_ini})
    HASIL.mkdir(exist_ok=True)
    laporan = HASIL / f"{hari_ini}.md"
    baris = [] if laporan.exists() else [f"# Lomba baru untuk mahasiswa S1, {hari_ini}\n"]
    for i in sorted(baru, key=lambda i: i["deadline"]):
        sisa = (date.fromisoformat(i["deadline"]) - date.today()).days
        baris.append(f"## [{i['judul']}]({i['url']})\n\n- Deadline: {i['deadline']} ({sisa} hari lagi)\n"
                     f"- Penyelenggara: {i.get('penyelenggara') or 'tidak disebutkan'}\n"
                     f"- Biaya: {i.get('biaya') or 'tidak disebutkan'}\n"
                     f"- Hadiah: {i.get('hadiah') or 'tidak disebutkan'}\n\n{i.get('ringkasan', '')}\n")
    if not baru and not laporan.exists():
        baris.append("Tidak ada lomba baru hari ini.\n")
    # Laporan ditulis dulu: bila gagal, lomba tidak telanjur tercatat sebagai sudah diberikan.
    with laporan.open("a", encoding="utf-8") as f:
        f.write("\n".join(baris) + ("\n" if baris else ""))
    simpan(RIWAYAT, riwayat)
    print(f"{len(baru)} lomba baru dicatat -> {laporan}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["ambil"]:
        ambil()
    elif len(sys.argv) == 3 and sys.argv[1] == "catat":
        catat(sys.argv[2])
    else:
        sys.exit(__doc__)
