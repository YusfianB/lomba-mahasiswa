"""Kelompokkan lomba per bidang dari kata di judul dan ringkasannya. Satu lomba bisa masuk beberapa bidang."""
import re

BIDANG = {
    "esai": ("Esai dan artikel", r"\besai|\bessay|\bartikel|\bopini|jurnalis|kepenulisan|\bwriting (?:challenge|contest|competition)|menulis(?! dongeng| karya| puisi| cerpen)"),
    "ilmiah": ("Karya tulis ilmiah", r"karya tulis|karya ilmiah|\bl?kti|\bpaper\b|makalah|penelitian|\briset|\bresearch|scientific|bricsed"),
    "sastra": ("Puisi, cerpen, dan sastra", r"\bpuisi|\bcerpen|cerita pendek|dongeng|bercerita|sastra|\bnovel\b|poetry|short stor"),
    "poster": ("Poster dan infografis", r"\bposter|infografis|infographic"),
    "desain": ("Desain grafis dan produk", r"\bdesain(?! poster)|(?<!poster )\bdesign|\blogo\b|fashion|periklanan|advertising|kemasan"),
    "arsitektur": ("Arsitektur dan interior", r"arsitek|architect|\binterior|houzee"),
    "seni": ("Seni, komik, dan animasi", r"\bseni\b|\bart\b|\bkomik|ilustra|illustrat|animasi|animation|animayo|kaligrafi|lukis|projection mapping|pemetaan proyeksi"),
    "foto": ("Fotografi", r"\bfoto|photo|\bpano\b"),
    "video": ("Film dan video", r"\bvideo|\bfilm|\breels|movie|sinema"),
    "bisnis": ("Bisnis dan wirausaha", r"\bbisnis|business|wirausaha|entrepreneur|startup|\bstudi kasus|case competition|scaling challenge|"
               r"innovation challenge|marketing|brandstorm|hult prize|biz\b"),
    "ekonomi": ("Ekonomi dan keuangan", r"akuntansi|accounting|\bekonomi\b|economics|fintech|aftech|valuation|valuasi|keuangan|\bfinance|asuransi|insurance|investasi"),
    "teknologi": ("Aplikasi dan hackathon", r"hackathon|\bhack\b|\bctf\b|quillctf|teknologi|technolog|pemrograman|programming|aplikasi|\bapplication competition|"
                  r"\btech\b|ngoding|keamanan siber|cyber ?security|software"),
    "data": ("AI dan data", r"\bai\b|kecerdasan buatan|artificial intelligence|ilmu data|data science|drivendata|machine learning|tantangan data|data challenge|statisti"),
    "teknik": ("Teknik dan robotika", r"engineering|rekayasa|\bcad\b|elektro\b|robot|\bmesin\b|mechanical|\bteknik\b|logistik|rantai pasok|petroleum|\bspe\b"),
    "sains": ("Sains dan olimpiade", r"olimpiade|olympiad|\bsains|(?<!data )(?<!social )\bscience|matematika|\bmath|fisika|physics|kimia|chemistry|biologi|academic achievement"),
    "kesehatan": ("Kesehatan dan kedokteran", r"kedokteran|\bmedis|medical|kesehatan|\bhealth|cardiac|farmasi|keperawatan|\bk3\b|stikes"),
    "lingkungan": ("Energi dan lingkungan", r"\benergi\b|\benergy|\biklim|climate|lingkungan|environment|sustainab|dekarbonisasi"),
    "pidato": ("Pidato, debat, dan bahasa", r"pidato|ceramah|\bdebat|debate|speech (?:contest|competition)|speaking competition|public speaking|speak for|baca puisi|linguisti"),
    "islam": ("Keislaman", r"islam|syariah|masjid|umrah|ramadh?an|puasa|baznas|zakat|pesantren|dakwah|tilawah|muslim|\d{4} h\b|kaligrafi arab"),
    "sosial": ("Sosial dan kebijakan", r"human rights|hak asasi|kebijakan|\bpolicy|inovasi sosial|social (?:innovation|good|science)|kemiskinan|\bhukum\b|literasi"),
}
# Kata yang cukup jelas untuk dipercaya dari uraian, walau judulnya sudah menunjukkan bidang lain.
JELAS = {
    "arsitektur": r"architecture\b|arsitektur|interior design",
    "teknik": r"teknik elektro|\bcad\b|robot sumo|energy design challenge",
    "islam": r"islami\b|dakwah|kaligrafi arab",
    "sosial": r"inovasi sosial|human rights",
    "ekonomi": r"akuntansi|fintech",
}

# Bidang yang menyebut tema, bukan bentuk karyanya. Kalau judul hanya memberi tema, bentuknya dicari di uraian.
TEMA = {"islam", "kesehatan", "lingkungan", "sosial"}


def bidang(judul, uraian=""):
    judul, uraian = judul.lower(), uraian.lower()
    hasil = {k for k, (_, pola) in BIDANG.items() if re.search(pola, judul)}
    # Judul lebih tepat daripada uraian, jadi uraian dibaca penuh hanya bila judul belum menunjukkan bentuk lombanya.
    pola = JELAS if hasil - TEMA else {k: p for k, (_, p) in BIDANG.items()}
    hasil |= {k for k, p in pola.items() if re.search(p, uraian)}
    return [k for k in BIDANG if k in hasil] or ["lain"]
