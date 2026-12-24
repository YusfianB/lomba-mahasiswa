"""Baca rincian yang berguna untuk calon mawapres dari teks lomba, lalu perkirakan skornya.

Skor mengikuti Tabel 4 Panduan Pilmapres Sarjana 2026 (bidang Kompetisi, juara 1).
Yang tidak tertulis di sumber dibiarkan kosong, tidak ditebak.
"""
import re

SKOR = {"internasional": ((40, 50), (30, 40)), "regional": ((30, 40), (20, 30)), "nasional": ((20, 30), (10, 20))}

INDIVIDU = r"\bindividu(?:al|als)?\b|perorangan|perseorangan|\bsolo\b|satu orang penulis|\bindividually\b|(?:enter|part|participate|compete|work) alone"
TIM = (r"(?<!bukan )\btim\b(?! juri| panitia| penilai| penyelenggara| editor| kami| redaksi| kreatif)|berkelompok|(?<!bukan )\bkelompok\b|\bberegu"
       r"|\bteams?\b (?:of (?:up|any|one|two|three|four|\d)|may|can|must|up|size|members?|from|will|has|have|works?|leader)|(?:\bin|\bas|\ba|per|each|or|and|your) teams?\b|, teams\b")
UANG = (r"uang (?:pembinaan|tunai)|cash prize|prize money|in (?:cash )?prizes|"
        r"(?:hadiah|royalti|prizes?|awards?|awarded|cash|reward|juara|winners?|grand prix)\b[^.;]{0,70}?(?:rp|idr|usd|us\$|\$|€|£|₹|eur|jpy|gbp)\s?\.?\s?\d|"
        r"(?:hadiah|total)[^.;]{0,40}\d+\s?(?:juta|jt)|\$[\d,]+ (?:in|prize)")
# Kalimat tentang terbitan yang bukan hadiah: syarat karya, sumber acuan, atau pengumuman hasil.
BUKAN_TERBIT = (r"(?:belum|tidak|never|not)(?: \w+){0,3} (?:di)?publi\w+|(?:telah|sudah|wajib|yang|untuk|poster) (?:di)?(?:publikasi(?:kan)?|terbitkan)"
                r"|(?:as|already|identifiable private information|previously|if) published|grant publication|published or implemented"
                r"|(?:data|results?|code)\b[^.]{0,40}published|exhibition (?:&|and) spatial|publicly screened|(?:audio|literacy) screening|screening audio")
PUBLIKASI = (r"dibukukan|antologi|(?:di)?publikasi(?:kan)?\b|\bpameran|exhibition|exhibited|\bscreenings?\b|screened"
             r"|(?:be|are|is|and|get|gets) (?:also )?published|publication (?:in|of)|published (?:in|on)|be featured|on display")
DANA = r"\bbeasiswa|scholarship|\bmagang|internship|pendanaan|\bfunding|\bgrants?\b(?! publication)|\bhibah|investasi (?:hingga|sampai|awal|senilai)|residency|fellowship|inkubasi"

LEMBAGA = (r"united nations|\bohchr\b|unesco|unicef|\bundp\b|world bank|european union|\bkementerian|\bkemen[a-z]{3,}|baznas|badan amil zakat"
           r"|pemerintah (?:kota|provinsi|kabupaten|daerah)|\bpemprov|\bpemkot|metropolitan government|ministry of|kedutaan|embassy|puspresnas")
KAMPUS = (r"\buniversit(?:as|y|ies)\b|\binstitut\b|politeknik|polytechnic|\bstikes\b|sekolah tinggi|\bstkip\b|\bstmik\b|\buin\b|\biain\b|fakultas"
          r"|himpunan mahasiswa|\bhima[a-z]+|\bbem\b|\bukm\b|school of|\bcollege\b|\bmit\b|\bsma\b|\bugm\b|\bunair\b|\bundip\b|\bunand\b|\bunib[a-z]+")
OLEH = (r"diselenggarakan oleh|diadakan oleh|dipersembahkan oleh|menyelenggarakan|menghadirkan|mengadakan|menggelar|mempersembahkan|mengajak seluruh|proudly presents?|dalam rangka"
        r"|(?:organi[sz]ed|hosted|presented|run|held|launched|created) by|has (?:opened|launched|announced)|have (?:opened|announced)|is hosting|proud to announce|invites")
KAWASAN = r"\b(?:se-?|negara |across |within |from |in )(?:asean|asia tenggara|asia pasifik|southeast asia|asia[- ]pacific|asia)\b|region asia\b(?! ,)"
# Nama kampus atau organisasi mahasiswa yang ditulis dengan huruf besar di pembuka teks Indonesia.
NAMA_KAMPUS = (r"(?:UKM|BEM|HIMA[A-Z]*|Himpunan Mahasiswa|HMPS?|[Uu]niversitas|UNIVERSITAS|Politeknik|Poltek|STIKES|STIM|STMIK|Institut|Fakultas|FKIP|BINUS) [A-Z]"
               r"|\bHIMA[A-Z]+\b")
SEDUNIA = r"region global|global\b|worldwide|around the world|any country|any nationality|berbagai negara|seluruh dunia|all countries|from everywhere"


def isi_lomba(k):
    """Teks milik lomba itu saja; Lombakita menempelkan lomba lain di bawahnya."""
    isi = k.get("isi", "")
    if "lombakita.com" in k["url"]:
        isi = isi.split("Lombakita menampilkan ulang")[0]
    return re.sub(r"\s+", " ", isi)


def lembaga(k, isi):
    nama = " ".join((k.get("penyelenggara", ""), k["judul"])).lower()
    # Nama kampus baru dianggap penyelenggara bila berdekatan dengan kata "diselenggarakan oleh", "menghadirkan", dan sejenisnya.
    dekat = " ".join(isi[max(0, m.start() - 160):m.end() + 140] for m in list(re.finditer(OLEH, isi, re.I))[:2]).lower()
    dekat = re.sub(r"(?:university|college) (?:students?|and)|perguruan tinggi", "", dekat)
    for t in (nama, dekat):
        if re.search(LEMBAGA, t):
            return "lembaga"
        if re.search(KAMPUS, t):
            return "kampus"
    if "studentcompetitions" not in k["url"] and re.search(NAMA_KAMPUS, isi[:600]):
        return "kampus"
    return "lain" if k.get("penyelenggara") or dekat else ""


def tingkat_lomba(k, isi, tingkat):
    """Perbaiki tingkat dari keterangan yang tertulis jelas; judul saja bisa menipu ("Pemuda Internasional" itu nama penyelenggara)."""
    if tingkat == "nasional" and re.search(r"(?:tingkat|skala) internasional", isi):
        return "internasional"
    if tingkat == "internasional" and re.search(r"(?:tingkat|skala|juara) nasional|lomba [^.]{0,40}\bnasional untuk", isi) \
            and not re.search(r"(?:tingkat|skala) internasional|" + SEDUNIA, isi):
        return "nasional"
    if tingkat == "internasional" and re.search(KAWASAN, isi) and not re.search(SEDUNIA, isi):
        return "regional"
    return tingkat


def baca(k, tingkat):
    isi = isi_lomba(k)
    kecil = (k["judul"] + ". " + isi).lower()
    tanpa = re.sub(BUKAN_TERBIT, "", kecil)
    return {
        "tingkat": tingkat_lomba(k, kecil, tingkat),
        "peserta": [n for n, p in (("perorangan", INDIVIDU), ("tim", TIM)) if re.search(p, kecil)],
        "dapat": [n for n, ada in (("uang", k.get("hadiah") or re.search(UANG, kecil)), ("publikasi", re.search(PUBLIKASI, tanpa)),
                                   ("dana", re.search(DANA, kecil))) if ada],
        "lembaga": lembaga(k, isi),
    }


def skor(i):
    """Rentang skor juara 1. Bila perorangan atau beregunya tidak tertulis, rentangnya mencakup keduanya."""
    sendiri, tim = SKOR[i.get("tingkat") or "nasional"]
    peserta = i.get("peserta") or ["perorangan", "tim"]
    pilih = [r for n, r in (("perorangan", sendiri), ("tim", tim)) if n in peserta]
    return min(r[0] for r in pilih), max(r[1] for r in pilih)


def perlu_cek(i):
    """Panduan hal. 19: ajang yang bisa diikuti siapa saja asal membayar tidak otomatis menjadi capaian unggulan."""
    return bool(i.get("biaya")) and i["biaya"].lower() != "gratis" and not i.get("lembaga")
