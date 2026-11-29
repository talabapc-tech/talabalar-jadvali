# -*- coding: utf-8 -*-
"""
MUKAMMAL 100% SVG VA ULTRA-MODERN PREMIUM DIZAYNDAGI HISOBOT YASAGICH
===================================================================
- 2 ta Asosiy Ko'rinish: (1) Umumiy Baza & Hujjatlar | (2) Akademik Guruhlar Jurnali
- Jadval ichidan to'g'ridan-to'g'ri Guruhni Dropdown orqali almashtirish va bir zumda saqlash
- Multi-Sheet Excel Eksport (Barcha 7 ta guruh alohida sheetlarda)
- Guruhma-guruh alohida Excel eksport (Alifbo A-Z tartibida)
"""

import openpyxl
import json
import os
import re
import sys
import shutil

sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
EXCEL_PATH = os.path.join(BASE_DIR, 'data', 'Talabalar_Toliq_Royxati.xlsx')

wb = openpyxl.load_workbook(EXCEL_PATH)
ws = wb.worksheets[0]
VERIF_FILE = os.path.join(BASE_DIR, 'scripts', 'verifications.json')
verif_map = {}
if os.path.exists(VERIF_FILE):
    try:
        with open(VERIF_FILE, 'r', encoding='utf-8') as vf:
            verif_map = json.load(vf)
    except Exception as e_vf:
        print(f"verifications.json yuklash xatosi: {e_vf}")

students = []

def name_flag(m):
    """
    24-ustun ("Ism mosligi") matnidan rang belgisini aniqlaydi.
    Tartib muhim: "IMLO FARQI" ichida ham "FARQ" bor, shuning uchun
    aniqrog'i avval tekshiriladi.
    """
    u = re.sub(r"[`‘’ʻʼ´]", "'", str(m or '')).upper()
    if 'BOSHQA ODAM' in u:
        return 'boshqa'
    if 'TEKSHIRILSIN' in u:
        return 'tekshir'
    if 'IMLO FARQI' in u or 'TRANSLIT' in u:
        return 'translit'
    if 'FARQ' in u or 'TUTUQ' in u:
        return 'farq'
    if 'MOS' in u:
        return 'ok'
    return ''


def clean_w(w):
    w = (w or '').lower().strip()
    for ch in ["'", "`", "‘", "’", "ʻ", "ʼ", "-", "_", "."]:
        w = w.replace(ch, "")
    w = w.replace("abdu", "abdi").replace("zaxro", "zahro").replace("uzoq", "uzak")
    return w


def name_skeleton(w):
    """Familiyaning undosh skeleti — lotin yozuvidagi farqlarga chidamli:
    Arziqulova = Arzikulova, Xasanova = Hasanova, To'xtayeva = Tuxtayeva, Izzatulloyeva = Izatullayeva,
    Yo'ldosheva = Yuldosheva, Usmonova = Usmanova (lekin Yusupova ≠ Choriyeva)."""
    w = clean_w(w).replace('x', 'h').replace('q', 'k')
    w = re.sub(r'[aeiou]', '', w)
    return re.sub(r'(.)\1+', r'\1', w)

all_docx_files = []
files_dir = os.path.join(BASE_DIR, 'hujjatlar', 'shartnomalar')
if os.path.exists(files_dir):
    all_docx_files = [f for f in os.listdir(files_dir) if f.endswith('.docx')]

MANUAL_MAP_PATH = os.path.join(BASE_DIR, 'scripts', 'manual_file_map.json')
manual_files_map = {}
if os.path.exists(MANUAL_MAP_PATH):
    try:
        with open(MANUAL_MAP_PATH, 'r', encoding='utf-8') as mf:
            mdata = json.load(mf)
            manual_files_map = mdata.get('fayllar', mdata if isinstance(mdata, dict) else {})
    except Exception as e:
        print(f"manual_file_map yuklash xatosi: {e}")

def find_student_doc_file(shnum, ism, fish, group=""):
    shnum = str(shnum or '').strip()
    ism = str(ism or '').strip()
    fish = str(fish or '').strip()
    group = str(group or '').strip()

    # 0. Qo'lda belgilangan xarita (manual_file_map.json) - ENG USTUVOR
    for k in [f"{ism}|{group}", f"{fish}|{group}", ism, fish, f"sh_{shnum}"]:
        if k in manual_files_map:
            val = manual_files_map[k]
            mapped_file = val.get('file', '') if isinstance(val, dict) else str(val or '')
            if mapped_file:
                if os.path.exists(os.path.join(files_dir, mapped_file)):
                    return mapped_file
            else:
                return ""

    name_words = [clean_w(w) for w in ism.split() if len(clean_w(w)) >= 3]

    # 1. Shartnoma raqami VA FAMILIYA mos kelishi SHART! Raqamlar turli kurslarda takrorlanadi —
    #    faqat ism mos kelganda boshqa talabaning fayli olinardi (Yusupova Dilnura 98 ≠ Choriyeva Dilnura 98)
    if shnum and shnum.isdigit() and name_words:
        target_num = int(shnum)
        surname = name_words[0]
        sur_skel = name_skeleton(surname)
        for f in all_docx_files:
            f_clean_num = re.sub(r'\(\d+\)', '', f)
            nums = re.findall(r'\b\d{1,4}\b', f_clean_num)
            if nums and any(int(n) == target_num for n in nums):
                f_tokens = [clean_w(w) for w in re.split(r'[^a-zA-Z0-9]+', clean_w(f.lower())) if clean_w(w)]
                if surname in f_tokens or (len(sur_skel) >= 3 and any(name_skeleton(t) == sur_skel for t in f_tokens)):
                    return f

    # 2. To'liq Familiya va Ism bo'yicha qidirish (ikkala so'z ham aniq bo'lishi shart!)
    if len(name_words) >= 2:
        for f in all_docx_files:
            f_clean = clean_w(f.lower().replace('.docx', ''))
            f_tokens = [clean_w(w) for w in re.split(r'[^a-zA-Z0-9]+', f_clean) if clean_w(w)]
            
            match_all = True
            for nw in name_words:
                found = False
                for token in f_tokens:
                    if nw == token:
                        found = True
                        break
                    if nw.rstrip('va').rstrip('a') == token.rstrip('va').rstrip('a') and len(nw) >= 5:
                        found = True
                        break
                if not found:
                    match_all = False
                    break
            if match_all:
                return f

    return ""

_SHNUM_PREFIX_RE = re.compile(r'^\s*\d{2}\s*/\s*\d{2}\s*sh\s*/\s*a\s*(\d+)\s*$', re.IGNORECASE)


def normalize_shnum(v):
    """'26/27 SH/A 15' -> '15' (telegram_sync_service.normalize_shnum bilan bir xil)"""
    s_ = str(v or '').strip()
    m_ = _SHNUM_PREFIX_RE.match(s_)
    return m_.group(1) if m_ else s_


# Turli kurslarda bir xil shartnoma raqamlari bor — "sh_<raqam>" tasdiq kaliti faqat yagona raqamga ishlatiladi
_shnum_count = {}
for _r in range(2, ws.max_row + 1):
    _k = normalize_shnum(ws.cell(row=_r, column=5).value)
    if _k:
        _shnum_count[_k] = _shnum_count.get(_k, 0) + 1

for r in range(2, ws.max_row + 1):
    tr = ws.cell(row=r, column=1).value
    ism = str(ws.cell(row=r, column=2).value or '').strip()
    yon = str(ws.cell(row=r, column=3).value or '').strip()
    status_str = str(ws.cell(row=r, column=4).value or '').strip()
    shnum = normalize_shnum(ws.cell(row=r, column=5).value)
    sana_val = str(ws.cell(row=r, column=6).value or '').strip()
    sana_clean = sana_val.split()[0] if sana_val else ''
    ota = str(ws.cell(row=r, column=7).value or '').strip()
    fish = str(ws.cell(row=r, column=8).value or '').strip()
    pv = str(ws.cell(row=r, column=10).value or '').strip()
    pinfl = str(ws.cell(row=r, column=11).value or '').replace(' ', '').strip()
    ber = str(ws.cell(row=r, column=12).value or '').strip()
    dob = str(ws.cell(row=r, column=13).value or '').strip()
    sh_doc = str(ws.cell(row=r, column=15).value or '').strip()
    sh_qr = str(ws.cell(row=r, column=16).value or '').strip()
    mak = str(ws.cell(row=r, column=17).value or '').strip()
    doc_tur_val = str(ws.cell(row=r, column=18).value or 'Shahodatnoma').strip()
    yil = str(ws.cell(row=r, column=19).value or '').strip()
    tel = str(ws.cell(row=r, column=20).value or '').strip()
    group = str(ws.cell(row=r, column=23).value or '').strip()
    # Rasmiy hujjatlardagi F.I.SH — foydalanuvchi ro'yxati bilan solishtirish uchun
    pass_fish = str(ws.cell(row=r, column=9).value or '').strip()
    cert_fish = str(ws.cell(row=r, column=14).value or '').strip()
    name_match = str(ws.cell(row=r, column=24).value or '').strip()
    
    # 26–27-ustunlar: safdan chiqarish / akademik ta'til buyrug'i
    buyruq = str(ws.cell(row=r, column=26).value or '').strip()
    _bs = ws.cell(row=r, column=27).value
    buyruq_sana = _bs.strftime('%d.%m.%Y') if hasattr(_bs, 'strftime') else str(_bs or '').strip()

    # 25-ustun: Operator Tasdig'i
    raw_verified = str(ws.cell(row=r, column=25).value or 'KUTILMOQDA').strip().upper()
    verified_status = 'TASDIQLANDI' if 'TASDIQ' in raw_verified else 'KUTILMOQDA'
    
    # JSON keshdagi eng so'nggi tasdiq holati ustuvor hisoblanadi
    r_key = str(r)
    sh_key = f"sh_{shnum}" if shnum and _shnum_count.get(shnum) == 1 else None
    pin_key = f"pinfl_{pinfl}" if pinfl else None
    if pin_key and pin_key in verif_map:
        verified_status = verif_map[pin_key]
    elif sh_key and sh_key in verif_map:
        verified_status = verif_map[sh_key]
    elif r_key in verif_map:
        verified_status = verif_map[r_key]

    # 28-ustun: Bazaga kiritilganligi (standart: KIRITILDI)
    raw_baza = str(ws.cell(row=r, column=28).value or 'KIRITILDI').strip().upper()
    baza_status = 'KIRITILMAGAN' if ('MAGAN' in raw_baza or 'YOQ' in raw_baza or "YO'Q" in raw_baza) else 'KIRITILDI'
    b_r_key = f"baza_{r}"
    b_sh_key = f"baza_sh_{shnum}" if shnum and _shnum_count.get(shnum) == 1 else None
    b_pin_key = f"baza_pinfl_{pinfl}" if pinfl else None
    if b_pin_key and b_pin_key in verif_map:
        baza_status = verif_map[b_pin_key]
    elif b_sh_key and b_sh_key in verif_map:
        baza_status = verif_map[b_sh_key]
    elif b_r_key in verif_map:
        baza_status = verif_map[b_r_key]
    
    if not ism and not shnum:
        continue

    # Pasport turini aniqlash
    pass_type = "Mavjud emas"
    if pv:
        if pv.startswith(('AD', 'AE')):
            pass_type = "ID-karta"
        elif pv.startswith(('AB', 'AC', 'AA', 'FA')):
            pass_type = "Biometrik Pasport"
        else:
            pass_type = "ID-karta"

    # Statusni aniqlash
    if pv and pinfl and dob and sh_doc:
        status = "full"
    elif pv or sh_doc:
        status = "chala"
    else:
        status = "yoq"

    # Aniq va xatosiz doc_file qidirish
    doc_file = find_student_doc_file(shnum, ism, fish, group)

    students.append({
        'row': r,
        'tr': tr or len(students) + 1,
        'shnum': shnum,
        'sana': sana_clean,
        'ism': ism,
        'ota': ota,
        'fish': fish or f"{ism} {ota}".strip(),
        'yon': yon or "Hamshiralik ishi",
        'group': group,
        'pv': pv,
        'pass_type': pass_type,
        'pinfl': pinfl,
        'dob': dob,
        'ber': ber,
        'sh_doc': sh_doc,
        'sh_qr': sh_qr,
        'mak': mak,
        'doc_tur': doc_tur_val,
        'yil': yil,
        'tel': tel,
        'doc_file': doc_file,
        'status': status,
        'pass_fish': pass_fish,
        'cert_fish': cert_fish,
        'name_match': name_match,
        # Ism mosligi darajasi: ok | translit | farq | tekshir | boshqa
        'name_flag': name_flag(name_match),
        # Operator tekshiruvi va tasdig'i
        'verified': verified_status,
        # Bazaga kiritilganligi tasdig'i: KIRITILDI | KIRITILMAGAN
        'baza': baza_status,
        # Safdan chiqarish / akademik ta'til buyrug'i
        'buyruq': buyruq,
        'buyruq_sana': buyruq_sana,
    })

# Talabalar safidan chiqarilganlar (maxsus guruh) — rasmiy kontingentga kirmaydi
def is_withdrawn_group(g):
    g_clean = str(g or '').strip().lower()
    return g_clean in ['talabalar safidan chiqarilganlar', 'safdan chiqarilganlar', 'safdan chiqarilgan', 'n', 'belgilanmagan'] or 'chiqaril' in g_clean

# Talabalar ro'yxatini 1- Guruh (26-01...26-07, safdan chiqarilganlar oxirida), 2- I.F.O (A-Z) bo'yicha saralash
def student_uz_sort_key(s):
    grp = str(s.get('group') or '').strip()
    # 0 = Rasmiy guruhlar (26-01 ... 26-07), 1 = Safdan chiqarilganlar / belgilanmagan
    grp_rank = 1 if is_withdrawn_group(grp) or not grp else 0
    name = (s.get('fish') or s.get('ism') or '').strip().lower()
    for ch in ["'", "`", "‘", "’", "ʻ", "ʼ", "´", "-", "_", "."]:
        name = name.replace(ch, "")
    return (grp_rank, grp.lower(), name)

students.sort(key=student_uz_sort_key)
for idx, s in enumerate(students, 1):
    s['tr'] = idx

total = len(students)

GROUPS_LIST_OFFICIAL = ["26-01", "26-02", "26-03", "26-04", "26-05", "26-06"]
official_students = [s for s in students if s['group'] in GROUPS_LIST_OFFICIAL]
official_total = len(official_students)   # rasmiy kontingent soni (safdan chiqarilganlarsiz)
# Akademik ta'til olganlar — alohida maxsus guruh (safdan chiqarilganlarga qo'shilmaydi)
leave_students = [s for s in students if 'akademik' in str(s['group'] or '').lower()]
withdrawn_students = [s for s in students if (is_withdrawn_group(s['group']) or s['group'] not in GROUPS_LIST_OFFICIAL) and s not in leave_students]
withdrawn_count = len(withdrawn_students)

full  = sum(1 for s in official_students if s['status'] == 'full')
chala = sum(1 for s in official_students if s['status'] == 'chala')
yoq   = sum(1 for s in official_students if s['status'] == 'yoq')
id_cards = sum(1 for s in official_students if s['pass_type'] == 'ID-karta')
bio_pass = sum(1 for s in official_students if s['pass_type'] == 'Biometrik Pasport')

# Operator tasdiqlagan talabalar statistikasi (faqat rasmiy kontingent)
verified_count = sum(1 for s in official_students if s['verified'] == 'TASDIQLANDI')
pending_count  = official_total - verified_count

# Yo'nalishlar bo'yicha aniq statistika
hamshiralik_count = sum(1 for s in students if 'hamshira' in s['yon'].lower())
farmatsiya_count   = sum(1 for s in students if 'farmat' in s['yon'].lower())
feldsher_count     = sum(1 for s in students if ('feldsh' in s['yon'].lower() or 'davolash' in s['yon'].lower()))
hamshira_feldsher_count = hamshiralik_count + feldsher_count

# Guruhlar ro'yxati va rasmiy guruh rahbarlari
GROUPS_LIST = ["26-01", "26-02", "26-03", "26-04", "26-05", "26-06"]
GROUP_LEADERS = {
    "26-01": "Mirzayeva.D",
    "26-02": "Ochilov.D",
    "26-03": "A.Asraliyev",
    "26-04": "Xamdamova.M",
    "26-05": "Rayimova.X",
    "26-06": "Yuldashev.O",
    "26-07": "Asraliyev.A"
}
groups_count = {g: sum(1 for s in students if s['group'] == g) for g in GROUPS_LIST}
unassigned_count = withdrawn_count

# Guruhlar bo'yicha tasdiqlash monitoringi kartalari
group_titles_short = {
    "26-01": "Farmatsiya ishi",
    "26-02": "Hamshiralik ishi",
    "26-03": "Hamshiralik ishi",
    "26-04": "Hamshiralik ishi",
    "26-05": "Hamshiralik ishi",
    "26-06": "Hamshiralik ishi",
    "26-07": "Hamshiralik ishi"
}

# SVG Belgilar (Platformada umuman emojilar ishlatilmaydi, faqat SVG belgilardan foydalaniladi)
SVG_CALENDAR = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:13px;height:13px;display:inline-block;vertical-align:-2px;margin-right:4px;"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>'
SVG_AWARD = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:13px;height:13px;display:inline-block;vertical-align:-2px;margin-right:4px;"><circle cx="12" cy="8" r="7"></circle><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"></polyline></svg>'
SVG_EDIT = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:13px;height:13px;display:inline-block;vertical-align:-2px;margin-right:4px;"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>'
SVG_ID_CARD = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;height:14px;display:inline-block;vertical-align:-2px;margin-right:4px;"><rect x="3" y="4" width="18" height="16" rx="3"></rect><circle cx="9" cy="10" r="2"></circle><line x1="15" y1="8" x2="17" y2="8"></line><line x1="15" y1="12" x2="17" y2="12"></line><line x1="7" y1="16" x2="17" y2="16"></line></svg>'
SVG_CHECK = '<svg class="svg-status svg-success" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>'
SVG_WARN  = '<svg class="svg-status svg-warning" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>'
SVG_CROSS = '<svg class="svg-status svg-danger" viewBox="0 0 24 24" fill="none" stroke="#ef4444" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>'
SVG_FILE  = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline></svg>'
SVG_LINK  = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg>'
SVG_USER = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;height:14px;"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>'
SVG_USERS = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;height:14px;"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>'
SVG_BOOK = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;height:14px;"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>'
SVG_CHECK_CIRCLE = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.5" style="width:14px;height:14px;"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>'
SVG_CHECK_SM = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="width:12px;height:12px;display:inline-block;vertical-align:-1px;margin-right:4px;"><polyline points="20 6 9 17 4 12"></polyline></svg>'
SVG_CLOCK_SM = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="width:12px;height:12px;display:inline-block;vertical-align:-1px;margin-right:4px;"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>'
SVG_WARN_SM = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:12px;height:12px;display:inline-block;vertical-align:-1px;margin-right:4px;"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>'
SVG_CROSS_SM = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="width:12px;height:12px;display:inline-block;vertical-align:-1px;margin-right:4px;"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>'
SVG_PHONE = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:13px;height:13px;display:inline-block;vertical-align:-2px;margin-right:4px;"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>'
SVG_EYE = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;height:14px;display:inline-block;vertical-align:-2px;margin-right:4px;"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>'
SVG_CREST = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" style="width:22px;height:22px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>'
SVG_PHARMACY = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" style="width:14px;height:14px;display:inline-block;vertical-align:-2px;margin-right:6px;"><path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z"></path><path d="m8.5 8.5 7 7"></path></svg>'
SVG_NURSING = '<svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2" style="width:14px;height:14px;display:inline-block;vertical-align:-2px;margin-right:6px;"><path d="M22 12h-4l-3 9L9 3l-3 9H2"></path></svg>'

groups_stats_cards = []

# 1. Barchasi kartasi (Boshlang'ich tanlov)
v_total_all = verified_count
v_pct_all = round(v_total_all / total * 100) if total > 0 else 0
all_card_item = f'''
      <div class="grp-stat-card grp-stat-all active" id="grp-stat-card-all" onclick="filterByGroup('')" title="Barcha guruhlar talabalarini ko'rish uchun bosing">
        <div class="grp-selected-indicator">{SVG_CHECK_SM}Tanlangan</div>
        <div class="grp-stat-top">
          <span class="grp-stat-badge">Barcha Guruhlar</span>
          <span class="grp-stat-percent" id="grp-percent-all">{v_pct_all}%</span>
        </div>
        <div class="grp-stat-sub">7 ta guruh umumiy jurnali</div>
        <div class="grp-stat-leader">
          <span class="leader-icon">{SVG_USERS}</span> Barcha guruhlar
        </div>
        <div class="grp-stat-count">
          <strong id="grp-vcount-all">{v_total_all}</strong> / <span id="grp-total-all">{total}</span> tasdiqlandi
        </div>
        <div class="grp-stat-bar">
          <div class="grp-stat-bar-fill" id="grp-bar-all" style="width:{v_pct_all}%;"></div>
        </div>
      </div>'''
groups_stats_cards.append(all_card_item)

for g in GROUPS_LIST:
    g_total = groups_count.get(g, 0)
    g_verified = sum(1 for s in students if s['group'] == g and s['verified'] == 'TASDIQLANDI')
    g_percent = round((g_verified / g_total * 100)) if g_total > 0 else 0
    badge_bg = '#059669' if g == '26-01' else '#2563eb'
    completed_cls = ' grp-stat-completed' if (g_verified == g_total and g_total > 0) else ''
    g_title = group_titles_short.get(g, "Hamshiralik ishi")
    g_leader = GROUP_LEADERS.get(g, '—')

    card_item = f'''
      <div class="grp-stat-card{completed_cls}" id="grp-stat-card-{g}" onclick="filterByGroup('{g}')" title="Guruh {g} talabalarini ko'rish uchun bosing">
        <div class="grp-selected-indicator">{SVG_CHECK_SM}Tanlangan</div>
        <div class="grp-stat-top">
          <span class="grp-stat-badge" style="background:{badge_bg};">Guruh {g}</span>
          <span class="grp-stat-percent" id="grp-percent-{g}">{g_percent}%</span>
        </div>
        <div class="grp-stat-sub">{g_title}</div>
        <div class="grp-stat-leader">
          {SVG_USER} Rahbar: <strong class="leader-name">{g_leader}</strong>
        </div>
        <div class="grp-stat-count">
          <strong id="grp-vcount-{g}">{g_verified}</strong> / <span id="grp-total-{g}">{g_total}</span> tasdiqlandi
        </div>
        <div class="grp-stat-bar">
          <div class="grp-stat-bar-fill" id="grp-bar-{g}" style="width:{g_percent}%;"></div>
        </div>
      </div>'''
    groups_stats_cards.append(card_item)

groups_stats_cards_html = "\n".join(groups_stats_cards)

# 2. TALABALAR KONTINGENTI VA AKADEMIK TAQSIMOT BO'LIMI (TIBBIYOT PORTALI USLUBI)
kontingent_rows = []
for idx_g, g in enumerate(GROUPS_LIST, 1):
    cnt = groups_count.get(g, 0)
    g_ver = sum(1 for s in students if s['group'] == g and s['verified'] == 'TASDIQLANDI')
    g_pct = round(g_ver / cnt * 100) if cnt > 0 else 0
    leader = GROUP_LEADERS.get(g, '—')
    is_farmat = (g == '26-01')
    badge_cls = 'k-grp-badge-farm' if is_farmat else 'k-grp-badge-hamsh'
    badge_bg = '#059669' if is_farmat else '#2563eb'
    g_yon_short = "Farmatsiya ishi" if is_farmat else "Hamshiralik ishi"
    yon_icon = SVG_PHARMACY if is_farmat else SVG_NURSING

    # Progress ranglari (dashboard bilan to'liq uyg'un)
    if g_pct == 100:
        ver_status_cls = 'k-ver-completed'
        bar_bg = 'linear-gradient(90deg, #059669, #10b981)'
    elif g_pct >= 90:
        ver_status_cls = 'k-ver-near'
        bar_bg = 'linear-gradient(90deg, #0284c7, #38bdf8)'
    else:
        ver_status_cls = 'k-ver-pending'
        bar_bg = 'linear-gradient(90deg, #d97706, #f59e0b)'

    g_share = round(cnt / total * 100, 1) if total > 0 else 0
    k_row = f'''
            <tr class="kontingent-row" id="kontingent-row-{g}" onclick="filterByGroup('{g}')" title="Guruh {g} talabalarini ko'rish uchun bosing">
              <td class="td-tr" style="text-align:center;">
                <span class="k-num-badge">{idx_g}</span>
              </td>
              <td class="td-leader" style="font-weight:700;">
                <span class="leader-avatar">{SVG_USER}</span> {leader}
              </td>
              <td class="td-group" style="text-align:center;">
                <span class="k-grp-badge {badge_cls}" style="background:{badge_bg};">Guruh {g}</span>
              </td>
              <td class="td-yon" style="font-size:13px; font-weight:600;">
                <span class="k-yon-wrap">{yon_icon}<span>{g_yon_short}</span></span>
              </td>
              <td class="td-count" style="text-align:center;">
                <span class="k-count-pill"><strong id="kontingent-count-{g}">{cnt}</strong> nafar <span class="k-count-share">({g_share}%)</span></span>
              </td>
              <td class="td-ver" style="text-align:center;">
                <div class="k-ver-wrap">
                  <span id="kontingent-ver-{g}" class="k-ver-text {ver_status_cls}">{g_ver}/{cnt} ({g_pct}%)</span>
                  <div class="k-mini-bar"><div id="kontingent-bar-{g}" class="k-mini-bar-fill" style="width:{g_pct}%; background:{bar_bg};"></div></div>
                </div>
              </td>
              <td class="td-action" style="text-align:center;">
                <span class="k-action-btn">Saralash →</span>
              </td>
            </tr>'''
    kontingent_rows.append(k_row)

unassigned_disp = 'table-row' if unassigned_count > 0 else 'none'
unassigned_ver = sum(1 for s in students if (not s['group'] or s['group'] not in GROUPS_LIST) and s['verified'] == 'TASDIQLANDI')
unassigned_pct = round(unassigned_ver / unassigned_count * 100) if unassigned_count > 0 else 0
unassigned_share = round(unassigned_count / total * 100, 1) if total > 0 else 0
k_unassigned_row = f'''
            <tr class="kontingent-row kontingent-unassigned-row" id="kontingent-row-unassigned" onclick="filterByGroup('belgilanmagan')" title="N-guruh (noma'lum / taqsimlanmagan) talabalarni ko'rish uchun bosing" style="display:{unassigned_disp};">
              <td class="td-tr" style="text-align:center; font-weight:700; font-size:12.5px; color:#d97706;">•</td>
              <td class="td-leader" style="font-weight:700; color:#d97706;">
                <span class="leader-avatar">{SVG_WARN_SM}</span> Noma'lum / Biriktirilmagan
              </td>
              <td class="td-group" style="text-align:center;">
                <span class="k-grp-badge" style="background:#d97706;">N-Guruh</span>
              </td>
              <td class="td-yon td-yon-unassigned" style="font-size:13px; font-weight:600;">Tayinlanishi kutilmoqda</td>
              <td class="td-count" style="text-align:center;">
                <span class="k-count-pill k-count-pill-unassigned"><strong id="kontingent-count-unassigned">{unassigned_count}</strong> nafar <span class="k-count-share">({unassigned_share}%)</span></span>
              </td>
              <td class="td-ver" style="text-align:center;">
                <div class="k-ver-wrap">
                  <span id="kontingent-ver-unassigned" class="k-ver-text" style="color:#d97706;">{unassigned_ver}/{unassigned_count} ({unassigned_pct}%)</span>
                  <div class="k-mini-bar"><div id="kontingent-bar-unassigned" class="k-mini-bar-fill" style="width:{unassigned_pct}%; background:#d97706;"></div></div>
                </div>
              </td>
              <td class="td-action" style="text-align:center;">
                <span class="k-action-btn k-action-btn-unassigned">Saralash →</span>
              </td>
            </tr>'''

# N-Guruh qatori kontingent jadvaliga QO'SHILMAYDI (rasmiy emas)
# unassigned_row faqat texnik maqsadlar uchun qoldiriladi
# kontingent_rows.append(k_unassigned_row)  <- ataylab o'chirilgan


kontingent_rows_html = "\n".join(kontingent_rows)

kontingent_panel_html = f'''
    <!-- Talabalar Kontingenti va Guruh Rahbarlari Bo'limi (Tibbiyot Texnikumi Portali) -->
    <div class="kontingent-panel">
      <!-- Panel Header & KPI Badges -->
      <div class="kontingent-header">
        <div style="display:flex; align-items:center; gap:14px;">
          <div class="k-crest-box">
            {SVG_CREST}
          </div>
          <div>
            <div class="kontingent-title">
              Talabalar Kontingenti va Guruh Rahbarlari
            </div>
            <div class="kontingent-subtitle">
              Shahrisabz Tibbiyot Texnikumi rasmiy akademik taqsimoti &bull; Istalgan guruh qatorini bosib filtrlashingiz mumkin
            </div>
          </div>
        </div>
        <!-- Yuqori ko'rsatkichlar & Eksport -->
        <div class="kontingent-header-pills">
          <span class="k-header-pill k-header-pill-accreditation">Rasmiy Kontingent: 2026/2027</span>
          <span class="k-header-pill">{SVG_USERS} Jami: <strong id="k-header-total">{official_total}</strong> nafar talaba</span>
          <span class="k-header-pill">{SVG_BOOK} <strong>7</strong> ta akademik guruh</span>
          <span class="k-header-pill">{SVG_USER} <strong>7</strong> nafar guruh rahbari</span>
          <span class="k-header-pill k-header-pill-success">{SVG_CHECK_CIRCLE} <strong id="k-header-verified">{verified_count}</strong> ta tasdiqlangan</span>
          <button type="button" class="k-header-pill k-header-pill-export" onclick="exportAllGroupsMultiSheetExcel()" title="Barcha 7 ta guruhni 7 ta alohida varaq bilan bitta Excel qilib yuklash">
            <svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;height:14px;"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
            Excel Eksport (.xlsx)
          </button>
          <button type="button" class="k-header-pill k-header-pill-telegram" onclick="openSendTelegramModal()" title="Har bir guruh ro'yxatini Telegram'ga yuborish">
            <svg class="svg-icon" viewBox="0 0 24 24" fill="currentColor" style="width:13px;height:13px;"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.75-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
            Telegramga Yuborish
          </button>
        </div>
      </div>

      <!-- Rasmiy Kontingent Jadvali (Variant 5 Uslubi - Spaced Separated Rows) -->
      <div class="kontingent-table-card">
        <div class="kontingent-table-wrap">
          <table class="kontingent-table">
            <thead>
              <tr>
                <th style="width:55px; text-align:center;">№</th>
                <th style="text-align:left; min-width:220px;">Mas'ul murabbiy</th>
                <th style="text-align:center; width:130px;">Akademik guruh</th>
                <th style="text-align:left; min-width:200px;">Ixtisoslik (Yo'nalishi)</th>
                <th style="text-align:center; width:170px;">Talabalar soni</th>
                <th style="text-align:center; width:200px;">Hujjatlar tasdig'i</th>
                <th style="text-align:center; width:130px;">Harakat</th>
              </tr>
            </thead>
            <tbody>
{kontingent_rows_html}
            </tbody>
            <tfoot>
              <tr class="kontingent-footer" onclick="filterByGroup('')" title="Barcha talabalarni ko'rish uchun bosing">
                <td class="td-jami-label" colspan="4">
                  <div style="display:flex; align-items:center; gap:8px;">
                    <span style="font-weight:800; letter-spacing:0.5px;">JAMI TALABALAR KONTINGENTI</span>
                    <span style="font-size:11.5px; opacity:0.75; font-weight:600;">(7 ta akademik guruh)</span>
                  </div>
                </td>
                <td class="td-jami-count" style="text-align:center;">
                  <span class="k-count-pill k-count-pill-total"><strong id="kontingent-count-total">{official_total}</strong> nafar (100%)</span>
                </td>
                <td class="td-jami-ver" style="text-align:center;">
                  <strong id="kontingent-ver-total">{verified_count} / {official_total} ({round(verified_count/official_total*100, 1) if official_total else 0}%)</strong>
                </td>
                <td class="td-jami-action" style="text-align:center;">
                  <span class="k-action-btn k-action-btn-all">Barchasi →</span>
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>
    </div>
'''

def format_pass_display(val):
    if not val:
        return '<span style="color:#ef4444;font-weight:700;">—</span>'
    s = str(val).strip().upper()
    return f'<span class="mono-pass">{s}</span>'

def format_pinfl_display(val):
    if not val:
        return '<span style="color:#ef4444;font-weight:700;">—</span>'
    s = re.sub(r'\D', '', str(val).strip())
    if len(s) == 14:
        p1, p2, p3 = s[0:6], s[6:10], s[10:14]
        return (f'<span class="pinfl-group">{p1}</span>'
                f'<span class="pinfl-group">{p2}</span>'
                f'<span class="pinfl-group pinfl-end">{p3}</span>')
    return f'<span class="mono-pinfl">{s}</span>'

def format_doc_display(val):
    if not val:
        return '<span style="color:#ef4444;font-weight:700;">—</span>'
    s = str(val).strip().upper()
    return f'<span class="mono-doc">{s}</span>'

# Pre-render rows & cards
table_rows = []
card_rows = []
for idx, s in enumerate(students, 1):
    status_icon = SVG_CHECK if s['status'] == 'full' else (SVG_WARN if s['status'] == 'chala' else SVG_CROSS)
    
    pass_type_tag = ''
    pass_badge = ''
    if s['pass_type'] == 'ID-karta':
        pass_type_tag = '<span class="sub-pill">ID</span>'
        pass_badge = '<span class="badge badge-id">ID-karta</span>'
    elif s['pass_type'] == 'Biometrik Pasport':
        pass_type_tag = '<span class="sub-pill">Bio</span>'
        pass_badge = '<span class="badge badge-bio">Biometrik</span>'
    else:
        pass_badge = '<span class="badge badge-none">Yo\'q</span>'
        
    if s['doc_file']:
        file_btn_mini = f'''<button type="button" class="btn-file-mini btn-file-has" onclick="openStudentModal({idx-1})" title="{s['doc_file']}">{SVG_FILE} docx</button>'''
    else:
        file_btn_mini = f'''<button type="button" class="btn-file-mini btn-file-none" onclick="openStudentModal({idx-1})" title="Fayl biriktirish">{SVG_FILE} +</button>'''
        
    qr_mini_btn = f'''<a href="{s['sh_qr']}" target="_blank" class="mini-qr-link" title="QR PDF ochish">{SVG_LINK}</a>''' if s.get('sh_qr') else ''

    pinfl_html = format_pinfl_display(s['pinfl'])
    pv_html = format_pass_display(s['pv'])
    sh_html = format_doc_display(s['sh_doc'])

    clean_fish = s['fish'] or f"{s['ism']} {s['ota']}".strip()
    is_withdrawn = is_withdrawn_group(s['group']) or (s['group'] not in GROUPS_LIST)
    if is_withdrawn:
        grp_name = "Safdan chiqarilgan"
        grp_clean = "withdrawn"
        grp_class = "grp-withdrawn"
    else:
        grp_name = s['group'] or "Noma'lum"
        grp_clean = s['group'].replace('-', '').lower() if s['group'] else 'n'
        grp_class = f"grp-{grp_clean}"

    # Operator Tasdig'i (Ixcham tugmalar)
    if s['verified'] == 'TASDIQLANDI':
        c_verified_badge = f'<span class="c-badge c-badge-verified" id="vbadge-card-{idx-1}">{SVG_CHECK_SM}TASDIQLANDI</span>'
        c_verify_btn = f'''<button type="button" class="btn-verify btn-verified" id="vbtn-card-{idx-1}" onclick="toggleStudentVerification({idx-1}, {s['row']})" title="Tasdiqni bekor qilish">{SVG_CHECK_SM}Tasdiqlangan</button>'''
        table_v_btn = f'''<button type="button" class="btn-v-mini btn-v-ok" id="vbtn-row-{idx-1}" onclick="toggleStudentVerification({idx-1}, {s['row']})" title="Tasdiqlangan. Bekor qilish uchun bosing">{SVG_CHECK_SM} OK</button>'''
    else:
        c_verified_badge = f'<span class="c-badge c-badge-pending" id="vbadge-card-{idx-1}">{SVG_CLOCK_SM}KUTILMOQDA</span>'
        c_verify_btn = f'''<button type="button" class="btn-verify btn-verify-action" id="vbtn-card-{idx-1}" onclick="toggleStudentVerification({idx-1}, {s['row']})" title="Ushbu talaba ma'lumotlarini to'g'ri deb tasdiqlash">{SVG_CHECK_SM}Ma'lumotlar to'g'ri</button>'''
        table_v_btn = f'''<button type="button" class="btn-v-mini btn-v-wait" id="vbtn-row-{idx-1}" onclick="toggleStudentVerification({idx-1}, {s['row']})" title="Ushbu talabani to'g'ri deb tasdiqlash">{SVG_CLOCK_SM} Kutilmoqda</button>'''

    # Jadval Qatori (Minimalist va Bir oynaga to'liq sig'adigan)
    row_html = f'''<tr class="student-row" id="student-row-{idx-1}"
      data-shnum="{s['shnum'].lower()}"
      data-name="{clean_fish.lower()}"
      data-group="{s['group'].lower()}"
      data-pass="{s['pv'].lower()}"
      data-passtype="{s['pass_type']}"
      data-pinfl="{s['pinfl']}"
      data-dob="{s['dob']} {s['ber']}"
      data-doc="{s['sh_doc'].lower()}"
      data-doctype="{s['doc_tur']}"
      data-mak="{s['mak'].lower()}"
      data-yil="{s['yil']}"
      data-yon="{s['yon'].lower()}"
      data-status="{s['status']}"
      data-file="{s['doc_file'].lower()}"
      data-verified="{s['verified'].lower()}">
      
      <td style="text-align:center;font-weight:700;color:#94a3b8;">{idx}</td>
      <td style="text-align:center;white-space:nowrap;">
        <span class="table-group-badge {grp_class}">{grp_name}</span>
      </td>
      <td style="text-align:center;white-space:nowrap;">
        <span class="shnum-clean" onclick="openStudentModal({idx-1})" title="Talaba oynasini ochish">#{s['shnum'] or '—'}</span>
      </td>
      <td style="cursor:pointer;" onclick="openStudentModal({idx-1})" title="Talaba ma'lumotlarini ko'rish / Fayl biriktirish">
        <div class="student-name">{clean_fish}</div>
      </td>
      <td style="white-space:nowrap;">
        {pv_html}{pass_type_tag}
      </td>
      <td style="white-space:nowrap;text-align:center;">
        {pinfl_html}
      </td>
      <td style="white-space:nowrap;text-align:center;">
        <span class="clean-dob">{s['dob'] or '—'}</span>
      </td>
      <td style="white-space:nowrap;">
        {sh_html}{qr_mini_btn}
      </td>
      <td>
        <div class="cell-school" title="{s['mak'] or '—'}">{s['mak'] or '—'}</div>
      </td>
      <td style="text-align:center;font-weight:700;font-size:12px;color:inherit;">{s['yil'] or '—'}</td>
      <td style="text-align:center;white-space:nowrap;">{file_btn_mini}</td>
      <td style="text-align:center;white-space:nowrap;">{table_v_btn}</td>
      <td style="text-align:center;">{status_icon}</td>
    </tr>'''
    table_rows.append(row_html)

    # Karta Ko'rinishi (Student Card - Dropdownli va Zamonaviy)
    if s['status'] == 'full':
        c_status_badge = f'''<span class="c-badge c-badge-full">{SVG_CHECK_SM}TO'LIQ TOPILDI</span>'''
    elif s['status'] == 'chala':
        c_status_badge = f'''<span class="c-badge c-badge-chala">{SVG_WARN_SM}QISMAN TOPILDI</span>'''
    else:
        c_status_badge = f'''<span class="c-badge c-badge-yoq">{SVG_CROSS_SM}FAYL YO'Q</span>'''

    card_qr_btn = f'''<a href="{s['sh_qr']}" target="_blank" class="btn-action btn-qr" style="display:inline-flex;padding:5px 12px;font-size:12px;" title="Rasmiy e-shahodatnoma PDF">{SVG_LINK} QR PDF ochish</a>''' if s['sh_qr'] else ''
    card_verified_class = " card-verified" if s['verified'] == 'TASDIQLANDI' else ""

    dob_badge = f'''<span class="card-meta-pill" title="Tug\'ilgan sana">{SVG_CALENDAR} {s.get("dob", "") or "—"}</span>''' if s.get('dob') else ''
    tel_badge = f'''<span class="card-meta-pill" title="Telefon raqami">{SVG_PHONE} {s.get("tel", "")}</span>''' if s.get('tel') else ''
    file_pill = f'''<span class="card-meta-pill file-pill" onclick="openStudentModal({idx-1})" title="{s['doc_file'] or 'Fayl biriktirilmagan'}">{SVG_FILE} {s['doc_file'] or 'Fayl biriktirilmagan'}</span>'''

    school_name = s['mak'] or "Ma'lumot kiritilmagan"
    doc_file_name = s['doc_file'] or "Fayl yo'q"

    card_html = f'''<div class="student-card{card_verified_class}" id="student-card-{idx-1}"
      data-shnum="{s['shnum'].lower()}"
      data-name="{clean_fish.lower()}"
      data-group="{s['group'].lower()}"
      data-pass="{s['pv'].lower()}"
      data-passtype="{s['pass_type']}"
      data-pinfl="{s['pinfl']}"
      data-dob="{s['dob']} {s['ber']}"
      data-doc="{s['sh_doc'].lower()}"
      data-doctype="{s['doc_tur']}"
      data-mak="{s['mak'].lower()}"
      data-yil="{s['yil']}"
      data-yon="{s['yon'].lower()}"
      data-status="{s['status']}"
      data-file="{s['doc_file'].lower()}"
      data-verified="{s['verified'].lower()}">
      
      <!-- 1. Karta Header: T/R, Yuqorida Guruhi, Shartnoma raqami, Holati -->
      <div class="card-header">
        <div class="card-header-left">
          <span class="card-tr-badge">#{idx}</span>
          <span class="card-group-badge {grp_class}">{grp_name}</span>
          <span class="card-shnum-pill" onclick="openStudentModal({idx-1})" title="Talaba oynasini ochish">Shartnoma #{s['shnum'] or '—'}</span>
        </div>
        <div class="card-header-right">
          {c_verified_badge}
          {c_status_badge}
        </div>
      </div>

      <!-- 2. Karta Doimiy Ko'rinadigan Qismi: Yagona F.I.SH va Meta Ma'lumotlar -->
      <div class="card-main-info">
        <div class="card-student-name" onclick="openStudentModal({idx-1})" title="Talaba oynasini ochish / tahrirlash">
          {clean_fish}
        </div>
        <div class="card-meta-tags">
          {dob_badge}
          {tel_badge}
          {file_pill}
        </div>

        <!-- 3. Dropdown Ochish / Yopish Tugmasi -->
        <button type="button" class="card-dropdown-btn" id="btn-toggle-{idx-1}" onclick="toggleCardDetails({idx-1})" title="Pasport va ta'lim hujjatlari ma'lumotlarini ko'rish / yopish">
          <span class="btn-text">
            <svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="3"></rect><circle cx="9" cy="10" r="2"></circle><line x1="15" y1="8" x2="17" y2="8"></line><line x1="15" y1="12" x2="17" y2="12"></line><line x1="7" y1="16" x2="17" y2="16"></line></svg>
            Pasport & Ta'lim Hujjatlari Tafsilotlari
          </span>
          <span class="btn-chevron" id="toggle-icon-{idx-1}">
            <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" stroke-width="2.5" fill="none"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </span>
        </button>
      </div>

      <!-- 4. Dropdown Ichidagi To'liq Ma'lumotlar Konteyneri -->
      <div class="card-dropdown-details" id="card-details-{idx-1}" style="display:none;">
        <div class="card-columns-2">
          
          <div class="card-box card-box-passport">
            <div class="box-title">
              <svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="4" width="18" height="16" rx="3"></rect><circle cx="9" cy="10" r="2"></circle><line x1="15" y1="8" x2="17" y2="8"></line><line x1="15" y1="12" x2="17" y2="12"></line><line x1="7" y1="16" x2="17" y2="16"></line></svg>
              PASPORT VA JSHSHIR (PINFL)
            </div>
            <div class="pass-info-list">
              <div class="pass-row">
                <span class="pass-label">Pasport / ID:</span>
                <div style="display:flex; align-items:center; gap:8px;">
                  <strong class="pass-number-large">{format_pass_display(s['pv'])}</strong>
                  {pass_badge}
                </div>
              </div>
              <div class="pass-row">
                <span class="pass-label">JShShIR (PINFL):</span>
                <strong class="pinfl-number-large">{format_pinfl_display(s['pinfl'])}</strong>
              </div>
              <div class="pass-row">
                <span class="pass-label">Tug'ilgan sana (DOB):</span>
                <strong class="date-large">{s['dob'] or '—'}</strong>
              </div>
              <div class="pass-row">
                <span class="pass-label">Pasport berilgan sana:</span>
                <strong class="date-medium">{s['ber'] or '—'}</strong>
              </div>
            </div>
          </div>

          <div class="card-box card-box-doc">
            <div class="box-title">
              <svg class="svg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"><circle cx="12" cy="8" r="7"></circle><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"></polyline></svg>
              TA'LIM HUJJATI (SHAHODATNOMA / DIPLOM)
            </div>
            <div class="doc-info-list">
              <div class="doc-row">
                <span class="doc-label">Hujjat Raqami:</span>
                <div style="display:flex; align-items:center; gap:8px;">
                  <strong class="doc-number-large">{format_doc_display(s['sh_doc'])}</strong>
                  <span class="doc-type-pill">{s['doc_tur']}</span>
                </div>
              </div>
              <div class="doc-row">
                <span class="doc-label">Tugatgan Muassasasi:</span>
                <span class="doc-school-text">{school_name}</span>
              </div>
              <div class="doc-row">
                <span class="doc-label">Bitirgan yili:</span>
                <strong class="doc-year-badge">{s['yil'] or '—'}-yil</strong>
              </div>
              {f'<div class="doc-row" style="margin-top:6px;">{card_qr_btn}</div>' if s['sh_qr'] else ''}
            </div>
          </div>

        </div>

        <!-- Dropdown Footer: Tugmalar (Tahrirlash va Tasdiqlash) -->
        <div class="card-footer">
          <div class="card-footer-left">
            <span class="contact-label">{SVG_FILE} Fayl:</span>
            <span class="file-name-pill" title="{s['doc_file']}">{doc_file_name}</span>
          </div>
          <div class="card-footer-right" style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
            {c_verify_btn}
            <button type="button" class="btn-card-action btn-card-update" onclick="openStudentModal({idx-1}, true)" title="Ma'lumotlarni va guruhni tahrirlash (ichidan almashtirish)">
              {SVG_EDIT} Tahrirlash
            </button>
            <button type="button" class="btn-card-action" onclick="openStudentModal({idx-1}, false)" title="Hujjat rasmlarini ko'rish">
              {SVG_EYE} Rasmlar
            </button>
          </div>
        </div>

      </div>
    </div>'''
    card_rows.append(card_html)

tbody_content = "\n".join(table_rows)
cards_content = "\n".join(card_rows)
students_json = json.dumps(students, ensure_ascii=False)

# Save full JSON database (talabalar_bazasi.json) for daily 18:00 Telegram Bot backup
json_db_path = os.path.join(BASE_DIR, 'data', 'talabalar_bazasi.json')
try:
    with open(json_db_path, 'w', encoding='utf-8') as jf:
        json.dump({
            'updated_at': __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_students': len(students),
            'students': students
        }, jf, ensure_ascii=False, indent=2)
except Exception as e:
    print(f"[OGOHLANTIRISH] talabalar_bazasi.json saqlanmadi: {e}")

# Next.js versiyasi (web/) uchun ma'lumot alohida JSON faylda — sahifaga
# 2.8 MB HTML ichidan ajratib olmasdan, faqat shu ~130 KB yuklanadi.
with open(os.path.join(BASE_DIR, 'data', 'students.json'), 'w', encoding='utf-8') as f:
    f.write(students_json)

# Formatlangan ko'p sahifali (8 ta guruh) Excel faylini saqlash
try:
    sys.path.insert(0, os.path.join(BASE_DIR, 'xizmatlar'))
    from telegram_sync_service import apply_full_excel_styling, build_full_multisheet_excel
    source_wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
    source_ws = source_wb.worksheets[0]
    multisheet_wb = build_full_multisheet_excel(source_ws)
    # Vaqt tamg'asini qotirib qo'yamiz: aks holda openpyxl har safar
    # docProps/core.xml ga yangi sana yozadi va ma'lumot umuman o'zgarmagan
    # bo'lsa ham fayl "o'zgargan" bo'lib har bir commit ga tushaveradi.
    import datetime as _dt
    import io as _io
    import time as _time
    import zipfile as _zipfile
    _fixed = _dt.datetime(2026, 1, 1, 0, 0, 0)
    multisheet_wb.properties.created = _fixed
    multisheet_wb.properties.modified = _fixed

    raw_buf = _io.BytesIO()
    multisheet_wb.save(raw_buf)
    raw_buf.seek(0)

    pinned_buf = _io.BytesIO()
    with _zipfile.ZipFile(raw_buf, 'r') as zin, _zipfile.ZipFile(pinned_buf, 'w', _zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data_bytes = zin.read(item.filename)
            if item.filename == 'docProps/core.xml':
                data_bytes = re.sub(
                    rb'(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)',
                    rb'\g<1>2026-01-01T00:00:00Z\g<2>',
                    data_bytes,
                )
            info = _zipfile.ZipInfo(item.filename, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = _zipfile.ZIP_DEFLATED
            info.external_attr = item.external_attr
            zout.writestr(info, data_bytes)

    xlsx_bytes = pinned_buf.getvalue()
    for _xlsx_path in (os.path.join(BASE_DIR, 'data', 'Talabalar_Yangilangan_Royxat.xlsx'),
                       os.path.join(BASE_DIR, 'qayta_tekshiruv', 'Talabalar_Yangilangan_Royxat.xlsx')):
        for _attempt in range(3):
            try:
                with open(_xlsx_path, 'wb') as _xf:
                    _xf.write(xlsx_bytes)
                break
            except (OSError, PermissionError):
                if _attempt == 2:
                    raise
                _time.sleep(0.3)
    print("[OK] Yangilangan Excel fayli (8 ta sahifali) saqlandi!")
except Exception as e_style:
    print(f"Excel stilini qo'llashda xatolik: {e_style}")

# Guruhlar uchun toza A4 PDF jurnallarini yangilash
try:
    try:
        from generate_pdfs import build_all_group_pdfs
    except ImportError:
        from qayta_tekshiruv.generate_pdfs import build_all_group_pdfs
    build_all_group_pdfs()
    print("[OK] Guruh PDF jurnallari muvaffaqiyatli yangilandi!")
except Exception as e_pdf:
    print(f"PDF jurnallarni yaratishda xatolik: {e_pdf}")

print("[OK] Talabalar JSON bazasi, Excel va PDF jurnallar yangilandi!")
