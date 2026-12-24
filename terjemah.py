"""Terjemahkan ringkasan berbahasa Inggris lewat MyMemory (gratis, tanpa kunci, jatah 5000 huruf per hari)."""
import html
import json
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from lomba import unduh

JATAH = 4500


def inggris(t):
    kata = re.findall(r"[a-z]+", t.lower())
    en = sum(k in {"the", "of", "is", "and", "to", "for", "with", "from", "by", "has", "are", "an"} for k in kata)
    return en >= 2 and en > sum(k in {"yang", "dan", "untuk", "dengan", "di", "dari", "ini", "adalah"} for k in kata)


def minta(t):
    jawab = json.loads(unduh("https://api.mymemory.translated.net/get?" + urllib.parse.urlencode({"q": t, "langpair": "en|id"})))
    hasil = html.unescape(jawab["responseData"]["translatedText"] or "")
    if str(jawab["responseStatus"]) != "200" or not hasil or "MYMEMORY WARNING" in hasil:
        raise ValueError(f"MyMemory menolak ({jawab['responseStatus']})")
    return hasil


def lengkapi(lomba_buka, minta=minta):
    """Isi ringkasan_id. Yang belum kebagian jatah atau gagal tetap tampil dalam bahasa asli dan dicoba lagi besok."""
    antre, sisa = [], JATAH
    for i in sorted(lomba_buka, key=lambda i: i["deadline"]):
        t = i.get("ringkasan", "")
        if inggris(t) and not i.get("ringkasan_id") and len(t) <= sisa:
            antre.append(i)
            sisa -= len(t)
    gagal = []
    with ThreadPoolExecutor(4) as kolam:
        for i, f in [(i, kolam.submit(minta, i["ringkasan"])) for i in antre]:
            try:
                i["ringkasan_id"] = f.result()
            except Exception as e:
                gagal.append(str(e))
    return len(antre) - len(gagal), gagal
