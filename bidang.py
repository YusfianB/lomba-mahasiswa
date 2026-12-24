"""Kelompokkan lomba per bidang dari kata di judul dan ringkasannya. Satu lomba bisa masuk beberapa bidang."""
import re

BIDANG = {
    "tulis": ("Esai dan karya tulis", r"\besai|\bessay|karya tulis|\bl?kti|\bartikel|menulis|\bpuisi|\bcerpen|cerita pendek|dongeng|"
              r"\bwriting|\bpaper\b|jurnalis|\bopini|karya ilmiah|makalah|penelitian|\bresearch|\briset"),
    "desain": ("Desain dan seni", r"\bdesain|\bdesign|\bposter|infografis|infographic|\blogo\b|\bkomik|ilustra|illustrat|arsitek|architect|"
               r"interior|animasi|animation|\bseni\b|\bart\b|kaligrafi|fashion|periklanan|advertising|projection mapping|pemetaan proyeksi"),
    "bisnis": ("Bisnis dan wirausaha", r"\bbisnis|business|wirausaha|entrepreneur|startup|\bstudi kasus|case competition|scaling challenge|"
               r"\bvaluation|valuasi|akuntansi|accounting|fintech|ekonomi\b|economics|marketing|brandstorm|hult prize|biz\b"),
    "teknologi": ("Teknologi dan data", r"hackathon|\bhack\b|\bctf\b|quillctf|\bai\b|kecerdasan buatan|teknologi|technolog|ilmu data|drivendata|data science|"
                  r"tantangan data|data challenge|pemrograman|programming|aplikasi|application|robot|tech\b|engineering|rekayasa|\bcad\b|elektro|ngoding"),
    "sains": ("Sains dan olimpiade", r"olimpiade|olympiad|\bsains|\bscience|matematika|mathematic|fisika|physics|kimia|chemistry|biologi|"
              r"statisti|kedokteran|\bmedis|medical|kesehatan|energi|energy|iklim|climate|linguisti"),
    "foto": ("Foto dan video", r"\bfoto|photo|\bvideo|\bfilm|\breels|movie|sinema"),
}


def bidang(judul, uraian=""):
    # Judul lebih tepat daripada uraian, jadi uraian hanya dibaca bila judul tidak menunjukkan apa-apa.
    for t in (judul.lower(), uraian.lower()):
        hasil = [k for k, (_, pola) in BIDANG.items() if re.search(pola, t)]
        if hasil:
            return hasil
    return ["lain"]
