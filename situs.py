"""Perbarui data.json lalu tulis publik/index.html. Dijalankan tiap hari oleh GitHub Actions.

  python situs.py          -> cari lomba baru, simpan, tulis halaman
  python situs.py halaman  -> tulis ulang halaman saja dari data.json
"""
import json
import sys
from datetime import date
from html import escape
from pathlib import Path

import internasional
import lomba
import saring

DASAR = Path(__file__).resolve().parent
DATA = DASAR / "data.json"
PUBLIK = DASAR / "publik"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember"]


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
        data.append(catatan)
    return data


def baris(i, hari_ini):
    sisa = (date.fromisoformat(i["deadline"]) - date.fromisoformat(hari_ini)).days
    hitung = "Hari ini" if sisa == 0 else f"{sisa} hari lagi"
    info = [escape(i[k]) for k in ("penyelenggara", "biaya") if i.get(k)]
    luar = i.get("tingkat") == "internasional"
    if luar:
        info.append("Internasional")
    if i.get("hadiah"):
        info.append("Hadiah: " + escape(i["hadiah"]))
    cek = '<p class="cek">Cek syarat: keterangan peserta di sumber tidak jelas atau bertentangan.</p>' if i["status"] == "cek" else ""
    bahasa = ' lang="en"' if (any(x in i["url"] for x in internasional.HOST) or i.get("penyelenggara") == "DrivenData") else ""
    isi = f"<p{bahasa}>{escape(i['ringkasan'])}</p>" if i.get("ringkasan") else ""
    if sisa > 300:
        isi += '<p class="cek">Tanggal ini akhir seluruh rangkaian. Tahap pendaftaran bisa tutup lebih awal.</p>'
    kelompok = "gratis" if i.get("biaya", "").lower() == "gratis" else "berbayar" if i.get("biaya") else "lain"
    return f"""<li data-deadline="{i['deadline']}" data-biaya="{kelompok}" data-tingkat="{'internasional' if luar else 'nasional'}">
<div class="tutup{' dekat' if sisa <= 7 else ''}"><strong>{hitung}</strong><time datetime="{i['deadline']}">{tanggal_id(i['deadline'])}</time></div>
<div class="isi"><h3><a href="{escape(i['url'])}" rel="noopener nofollow">{escape(i['judul'])}</a></h3>
<p class="info">{'<span> · </span>'.join(info)}</p>{isi}{cek}</div></li>"""


def halaman(data, hari_ini):
    buka = sorted((i for i in data if i["status"] in ("cocok", "cek") and i["deadline"] >= hari_ini
                   and i["url"].startswith("https://")), key=lambda i: i["deadline"])
    baru = [i for i in buka if i["tanggal"] == hari_ini]
    lama = [i for i in buka if i["tanggal"] != hari_ini]
    daftar = lambda isi, kosong: (f"<ul>{''.join(baris(i, hari_ini) for i in isi)}</ul>" if isi
                                  else f'<p class="kosong">{kosong}</p>')
    return (DASAR / "templat.html").read_text(encoding="utf-8") \
        .replace("{{JUMLAH}}", str(len(buka))) \
        .replace("{{HARI_INI}}", hari_ini).replace("{{TANGGAL}}", tanggal_id(hari_ini)) \
        .replace("{{BARU}}", daftar(baru, "Belum ada lomba baru hari ini. Pencarian berikutnya besok pagi.")) \
        .replace("{{LAMA}}", daftar(lama, "Belum ada lomba dari hari sebelumnya. Lomba baru hari ini pindah ke sini besok."))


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
        lomba.simpan(DATA, data)
        print(f"{jumlah} terdaftar, {len(data) - sebelum} catatan baru")
        for i in data[sebelum:]:
            if i["status"] != "tutup":
                print(f"  {i['status']}: {i['judul']} {i.get('alasan', '')}")
    PUBLIK.mkdir(exist_ok=True)
    (PUBLIK / "index.html").write_text(halaman(data, hari_ini), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    utama(sys.argv[1:] == ["halaman"])
