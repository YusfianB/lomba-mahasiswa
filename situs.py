"""Perbarui data.json lalu tulis publik/index.html. Dijalankan tiap hari oleh GitHub Actions.

  python situs.py          -> cari lomba baru, simpan, tulis halaman
  python situs.py halaman  -> tulis ulang halaman saja dari data.json
"""
import json
import shutil
import sys
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

import lomba
import mawapres
import saring
import terjemah
from bidang import BIDANG, bidang

DASAR = Path(__file__).resolve().parent
DATA = DASAR / "data.json"
PUBLIK = DASAR / "publik"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember"]


SUMBER = {"luarkampus.id": "Luarkampus", "infolomba.id": "Info Lomba", "lombahub.com": "LombaHub",
          "kabarlomba.com": "KabarLomba", "silomba.id": "Silomba", "lombakita.com": "Lombakita",
          "studentcompetitions.com": "StudentCompetitions", "contestwatchers.com": "Contest Watchers",
          "opportunitydesk.org": "Opportunity Desk"}
SITUS_INGGRIS = ("StudentCompetitions", "Contest Watchers", "Opportunity Desk", "DrivenData")


def tanggal_id(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def muat():
    return json.loads(DATA.read_text(encoding="utf-8"))


def perbarui(data, kandidat, tutup, hari_ini):
    """Tambahkan lomba yang belum tercatat. Yang tanpa deadline dilewati agar diperiksa lagi besok."""
    data = data + [dict(t) for t in tutup]
    for k in kandidat:
        if not k["deadline"] or lomba.sudah_ada(k, data):
            continue
        # Sumber internasional menilai dan mengisi rinciannya sendiri.
        siap = k.get("status")
        status, alasan = (siap, k.get("alasan", "")) if siap else saring.saring(k)
        catatan = {"judul": k["judul"], "url": k["url"], "deadline": k["deadline"], "status": status,
                   "tanggal": hari_ini}
        if status == "tolak":
            catatan["alasan"] = alasan
        else:
            catatan |= {x: k.get(x, "") for x in ("penyelenggara", "biaya", "ringkasan", "hadiah", "tingkat")} if siap else \
                {"penyelenggara": saring.penyelenggara(k), "biaya": saring.biaya(k), "ringkasan": saring.ringkasan(k),
                 "tingkat": saring.tingkat(k)}
            if k.get("mulai"):
                catatan["mulai"] = k["mulai"]
            catatan |= mawapres.baca(k | catatan, catatan["tingkat"])
        data.append(catatan)
    return data


def pendek(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {BULAN[d.month - 1][:3]}"


def terbuka(data, hari_ini):
    return sorted((i for i in data if i["status"] in ("cocok", "cek") and i["deadline"] >= hari_ini
                   and i["url"].startswith("https://")), key=lambda i: i["deadline"])


def ringkasan(i):
    asli = i.get("ringkasan", "")
    if not asli:
        return ""
    if i.get("ringkasan_id"):
        return (f'<p class="id">{escape(i["ringkasan_id"])}</p>'
                f'<p class="asli" lang="en" hidden>{escape(asli)}</p>')
    return f"<p{' lang=\"en\"' if terjemah.inggris(asli) else ''}>{escape(asli)}</p>"


PESERTA = {"perorangan": "Perorangan", "tim": "Tim"}
DAPAT = {"uang": "Hadiah uang", "publikasi": "Publikasi atau pameran", "dana": "Pendanaan, beasiswa, atau magang"}


def jenis(i):
    return bidang(i["judul"], " ".join(i.get(k, "") for k in ("ringkasan", "ringkasan_id", "penyelenggara")))


def baris(i, hari_ini):
    sisa = (date.fromisoformat(i["deadline"]) - date.fromisoformat(hari_ini)).days
    tingkat, biaya, kelas = i.get("tingkat") or "nasional", i.get("biaya", ""), jenis(i)
    peserta, dapat, (rendah, tinggi) = i.get("peserta", []), i.get("dapat", []), mawapres.skor(i)
    kelompok = "gratis" if biaya.lower() == "gratis" else "berbayar" if biaya else "tidak"
    fakta = [f"<b>Skor juara 1: {rendah}–{tinggi}</b>", tingkat.capitalize(),
             " atau ".join(PESERTA[p] for p in peserta).capitalize(), escape(biaya) or "Biaya tidak disebutkan",
             "Hadiah: " + escape(i["hadiah"]) if i.get("hadiah") else ""]
    fakta += [DAPAT[d] for d in dapat if not (d == "uang" and i.get("hadiah"))]
    info = [", ".join(BIDANG[k][0] for k in kelas[:3] if k in BIDANG), escape(i.get("penyelenggara", ""))]
    if i.get("mulai"):
        info.append(("Daftar sejak " if i["mulai"] <= hari_ini else "Pendaftaran baru dibuka ") + tanggal_id(i["mulai"]))
    catatan = ""
    if mawapres.perlu_cek(i):
        catatan += '<p class="cek">Cek pengakuan kampus: lomba ini berbayar dan penyelenggaranya tidak disebutkan.</p>'
    if sisa > 300:
        catatan += '<p class="cek">Tanggal ini akhir seluruh rangkaian. Tahap pendaftaran bisa tutup lebih awal.</p>'
    if i["status"] == "cek":
        catatan += '<p class="cek">Cek syarat: keterangan peserta di sumber tidak jelas atau bertentangan.</p>'
    url = escape(i["url"])
    sumber = SUMBER.get(urlsplit(i["url"]).netloc.removeprefix("www."), "DrivenData")
    aksi = f'<a href="{url}" rel="noopener nofollow">Syarat dan pendaftaran di {sumber}</a>'
    if sumber in SITUS_INGGRIS:
        aksi += (f'<a href="https://translate.google.com/translate?sl=en&amp;tl=id&amp;u={quote(i["url"], safe="")}"'
                 ' rel="noopener nofollow">Versi bahasa Indonesia</a>')
    atribut = {"deadline": i["deadline"], "mulai": i.get("mulai", ""), "baru": i["tanggal"], "bidang": " ".join(kelas),
               "tingkat": tingkat, "biaya": kelompok, "peserta": " ".join(peserta) or "tidak", "dapat": " ".join(dapat) or "tidak",
               "lembaga": i.get("lembaga") or "tidak", "skor": f"{rendah} {tinggi}"}
    return f"""<li {' '.join(f'data-{k}="{v}"' for k, v in atribut.items())}>
<div class="tgl{' dekat' if sisa <= 7 else ''}"><time datetime="{i['deadline']}">{pendek(i['deadline'])}</time><span>{f'tutup {sisa} hari lagi' if sisa else 'tutup hari ini'}</span></div>
<div class="isi"><h3><a href="{url}" rel="noopener nofollow">{escape(i['judul'])}</a></h3>
<p class="fakta">{' · '.join(filter(None, fakta))}</p><p class="info">{' · '.join(filter(None, info))}</p>{ringkasan(i)}{catatan}<p class="aksi">{aksi}</p></div></li>"""


def halaman(data, hari_ini):
    buka = terbuka(data, hari_ini)
    # Bidang yang paling banyak lombanya di atas, karena daftar bidang awalnya hanya menampilkan sebagian.
    banyak = Counter(k for i in buka for k in jenis(i))
    urut = sorted(BIDANG, key=lambda k: -banyak[k])
    return (DASAR / "templat.html").read_text(encoding="utf-8") \
        .replace("{{BIDANG}}", "".join(f'<label><input type="checkbox" name="bidang" value="{k}">{BIDANG[k][0]}</label>'
                                       for k in urut)) \
        .replace("{{JUMLAH}}", str(len(buka))).replace("{{HARI_INI}}", hari_ini).replace("{{TANGGAL}}", tanggal_id(hari_ini)) \
        .replace("{{DAFTAR}}", "".join(baris(i, hari_ini) for i in buka))


def utama(hanya_halaman=False):
    hari_ini, data = date.today().isoformat(), muat()
    if not hanya_halaman:
        kandidat, tutup, gagal, jumlah = lomba.kumpulkan(data)
        for g in gagal:
            print(f"::warning::{g}")
        if not jumlah:
            sys.exit("Semua sumber gagal dibaca. Situs lama dibiarkan apa adanya.")
        sebelum = len(data)
        data = perbarui(data, kandidat, tutup, hari_ini)
        jumlah_terjemah, gagal = terjemah.lengkapi(terbuka(data, hari_ini))
        if gagal:
            print(f"::warning::{len(gagal)} ringkasan belum diterjemahkan: {gagal[0]}")
        lomba.simpan(DATA, data)
        print(f"{jumlah} terdaftar, {len(data) - sebelum} catatan baru, {jumlah_terjemah} ringkasan diterjemahkan")
        for i in data[sebelum:]:
            if i["status"] != "tutup":
                print(f"  {i['status']}: {i['judul']} {i.get('alasan', '')}")
    shutil.copytree(DASAR / "aset", PUBLIK, dirs_exist_ok=True)
    (PUBLIK / "index.html").write_text(halaman(data, hari_ini), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    utama(sys.argv[1:] == ["halaman"])
