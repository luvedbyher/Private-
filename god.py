#!/usr/bin/env python3

"""

DEV GOD BOT — Railway Edition (FULLY FIXED)

PACE 0.01 · 𒐫 title fill · Owner-only /start · 85 gap lines

"""



# ═══════════════════════════════════════════

# AUTO PIP INSTALL

# ═══════════════════════════════════════════

import subprocess, sys



def _ensure_dependencies():

    try:

        import aiogram  # noqa

        return

    except ImportError:

        pass

    print("📦 Installing aiogram==3.15.0 ...")

    try:

        subprocess.check_call([

            sys.executable, "-m", "pip", "install",

            "aiogram==3.15.0", "--quiet", "--no-warn-script-location"

        ])

        print("✅ aiogram installed")

    except subprocess.CalledProcessError as e:

        print(f"❌ pip install failed: {e}")

        sys.exit(1)



_ensure_dependencies()



# ═══════════════════════════════════════════

# IMPORTS

# ═══════════════════════════════════════════

import asyncio, os, re, json, time, random, signal, logging, threading

from datetime import datetime

from typing import Dict, List

from http.server import HTTPServer, BaseHTTPRequestHandler



from aiogram import Bot, Dispatcher, Router, F

from aiogram.types import Message

from aiogram.filters import Command, CommandObject

from aiogram.enums import ChatType

from aiogram.client.session.aiohttp import AiohttpSession

from aiogram.exceptions import (

    TelegramRetryAfter, TelegramNetworkError,

    TelegramBadRequest, TelegramForbiddenError,

)



# ═══════════════════════════════════════════

# LOGGING

# ═══════════════════════════════════════════

logging.basicConfig(

    format="%(asctime)s - [%(levelname)s] - %(message)s",

    level=logging.INFO

)

logger = logging.getLogger(__name__)

logging.getLogger("aiogram").setLevel(logging.WARNING)

logging.getLogger("aiohttp").setLevel(logging.WARNING)



START_TIME = time.time()

SHUTDOWN_FLAG = False



# ═══════════════════════════════════════════

# HEALTH CHECK

# ═══════════════════════════════════════════

class HealthCheckHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        payload = (

            f'{{"ok":true,"bots":{len(BOT_POOL)},'

            f'"nc":{len(NC_TASKS)},"spam":{len(SPAM_TASKS)},'

            f'"clock":{len(CLOCK_TASKS)},"reply":{len(REPLY_TASKS)},'

            f'"uptime":{int(time.time()-START_TIME)}}}'

        )

        self.send_response(200)

        self.send_header('Content-type', 'application/json')

        self.end_headers()

        self.wfile.write(payload.encode())



    def log_message(self, *args):

        return



def run_health_check():

    port = int(os.environ.get("PORT", 8080))

    try:

        HTTPServer(('0.0.0.0', port), HealthCheckHandler).serve_forever()

    except Exception as e:

        logger.warning(f"Health check failed: {e}")



# ═══════════════════════════════════════════

# CONFIG

# ═══════════════════════════════════════════

PRIMARY_OWNER = 8875141344

ADMIN_IDS = {8875141344, 8875141344}

ADMIN_FILE = "admins.json"

PACE = 0.01



BOT_TOKENS = [

    "9105742323:AAF6OrPgAaJbr2uy9-lV9MfCtlSVDxaDqq8",

    "9118000271:AAHKvhKUyAYwYDNgfvmyGZqxQMGf7BZZOmw",

    "",

    "",

    "",

    "",

    "",

    "",

    "",

    "",

]

BOT_TOKENS = [t.strip() for t in BOT_TOKENS if t and ":" in t]



if not BOT_TOKENS:

    logger.error("❌ No valid tokens!")

    raise SystemExit(1)



# ═══════════════════════════════════════════

# ADMIN PERSISTENCE

# ═══════════════════════════════════════════

def _load_admins():

    global ADMIN_IDS

    try:

        if os.path.exists(ADMIN_FILE):

            with open(ADMIN_FILE, "r") as f:

                data = json.load(f)

                loaded = set(int(x) for x in data.get("admins", []))

                loaded.add(PRIMARY_OWNER)

                ADMIN_IDS = loaded

                logger.info(f"📂 Admins loaded: {sorted(ADMIN_IDS)}")

    except Exception as e:

        logger.warning(f"Admin load failed: {e}")



def _save_admins():

    try:

        with open(ADMIN_FILE, "w") as f:

            json.dump({"admins": sorted(ADMIN_IDS)}, f)

    except Exception as e:

        logger.warning(f"Admin save failed: {e}")



# ═══════════════════════════════════════════

# GLOBAL STATE

# ═══════════════════════════════════════════

BOT_POOL: List[Bot] = []

BOT_USERNAMES: Dict[int, str] = {}

BOT_RESTART_COUNT: Dict[int, int] = {}



NC_TASKS:      Dict[int, List[asyncio.Task]] = {}

ENC_TASKS:     Dict[int, List[asyncio.Task]] = {}

SPAM_TASKS:    Dict[int, asyncio.Task] = {}

CLOCK_TASKS:   Dict[int, asyncio.Task] = {}

REPLY_TASKS:   Dict[int, asyncio.Task] = {}

REPLY_TARGETS: Dict[int, str] = {}

PENDING_REPLIES: Dict[int, List[int]] = {}



SPAM_INFO:     Dict[int, dict] = {}

CLOCK_INFO:    Dict[int, dict] = {}



LOCKS:         Dict[int, asyncio.Lock] = {}



def get_lock(chat_id):

    if chat_id not in LOCKS:

        LOCKS[chat_id] = asyncio.Lock()

    return LOCKS[chat_id]



def is_owner(uid): return uid in ADMIN_IDS



# ═══════════════════════════════════════════

# FANCY FONT

# ═══════════════════════════════════════════

_FANCY = {

    'A':'𝐀','B':'𝐁','C':'𝐂','D':'𝐃','E':'𝐄','F':'𝐅','G':'𝐆','H':'𝐇',

    'I':'𝐈','J':'𝐉','K':'𝐊','L':'𝐋','M':'𝐌','N':'𝐍','O':'𝐎','P':'𝐏',

    'Q':'𝐐','R':'𝐑','S':'𝐒','T':'𝐓','U':'𝐔','V':'𝐕','W':'𝐖','X':'𝐗',

    'Y':'𝐘','Z':'𝐙',

    'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ',

    'j':'ᴊ','k':'ᴋ','l':'ʟ','m':'ᴍ','n':'ɴ','o':'ᴏ','p':'ᴘ','q':'ǫ','r':'ʀ',

    's':'s','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'x','y':'ʏ','z':'ᴢ',

}

def fancy(t): return "".join(_FANCY.get(c, c) for c in str(t))



# ═══════════════════════════════════════════

# SPAM CATEGORIES

# ═══════════════════════════════════════════

SPAM_CATEGORIES = [

    ("Hearts",   ["❤️","🧡","💛","💚","💙","💜","🤎","🖤","🤍","🩷","🩵","🩶"]),

    ("Colors",   ["🔴","🟠","🟡","🟢","🔵","🟣","🟤","⚫","⚪"]),

    ("Box",      ["🟥","🟧","🟨","🟩","🟦","🟪","🟫","⬛","⬜"]),

    ("Fire",     ["🔥","💥","✨","🌟","⭐","💫","☄️","🌠","🎇","🎆","⚡","🌩️","🌪️","❄️","🌊","💧"]),

    ("Skull",    ["💀","☠️","👻","👽","👾","🤖","👹","👺","🧟","🧛"]),

    ("Evil",     ["😈","👿","😡","😠","🤬","🤯","😤","😾","💢","🗯️","💨","🖕","👊","✊"]),

    ("Sad",      ["😭","😢","😥","😓","😞","😔","😟","🙁","☹️","😩","😫","🥺","😿","💔"]),

    ("Happy",    ["😂","🤣","😆","😅","😁","😄","😃","😀","🙂","😊","😇","🥰","😍","🤩","😘"]),

    ("Cool",     ["😎","🤓","🧐","🤠","🥳","🥸","🫡","🤫","🤔","😏","😒","🙄","😬","😑","😐"]),

    ("Pastel",   ["🩵","🩷","🩶","🪼","🪩","🪷","🫟","🌹","🥀","🌸","💐","🌷","🌺","🌻","🌼"]),

    ("Nature",   ["🌈","☀️","🌤️","⛅","🌥️","☁️","🌧️","⛈️","🌨️","🍃","🍂","🍁","🍄","🌵","🌴","🌳","🌱","🍀"]),

    ("Animals",  ["🦋","🐛","🐜","🐝","🪲","🐞","🦗","🕷️","🦂","🐢","🐍","🦎","🐊","🐅","🐆","🦓","🦍","🐘","🦒","🦘","🐎","🦌","🐕","🐈","🐓","🦃","🦚","🦜"]),

    ("Sea",      ["🐳","🐋","🐬","🦭","🐟","🐠","🐡","🦈","🐙","🐚","🪸","🦀","🦞","🦐","🦑","🐌"]),

    ("Mythical", ["🐉","🐲","🦕","🦖","🦄","🧚","🧜","🧞"]),

    ("Fruits",   ["🍏","🍎","🍐","🍊","🍋","🍌","🍉","🍇","🍓","🫐","🍈","🍒","🍑","🥭","🍍","🥝"]),

    ("Food",     ["🍔","🍟","🍕","🌭","🥪","🥙","🌮","🌯","🥗","🍝","🍜","🍲","🍛","🍣","🍱","🍤"]),

    ("Sweets",   ["🍰","🎂","🧁","🍮","🍭","🍬","🍫","🍿","🍩","🍪","🌰","🥜","🍯","☕","🍵","🧋"]),

    ("Games",    ["🎮","🕹️","🎲","♟️","🎯","🎳","🎰","🧩","⚽","🏀","🏈","⚾","🎾","🏐","🎱","🎣"]),

    ("Art",      ["🎨","🖌️","🖍️","✏️","📝","🎭","🎬","🎤","🎧","🎼","🎹","🥁","🎷","🎺","🎸","🎻"]),

    ("Objects",  ["💎","⚙️","⛓️","⚔️","🛡️","🔮","🎀","🧿","📿","🕯️","🔦","💡","🔭","🔬","📡","🧭","🔑"]),

    ("Weapons",  ["🗡️","🔪","🪓","🔫","💣","🧨","🔨","⚒️","🛠️","⛏️","🪚"]),

    ("Girly",    ["👑","💄","💅","🧸","🪆","🎁","🎈","🎉","🎊"]),

    ("Gothic",   ["🦇","🌑","🌚","⚰️","🪦","⚱️"]),

]

SPAM_TOTAL_ROWS = len(SPAM_CATEGORIES)



CLOCK_ROW = [

    "🕐","🕑","🕒","🕓","🕔","🕕","🕖","🕗","🕘","🕙","🕚","🕛",

    "🕜","🕝","🕞","🕟","🕠","🕡","🕢","🕣","🕤","🕥","🕦","🕧",

]



# ═══════════════════════════════════════════

# TEMPLATES

# ═══════════════════════════════════════════

SPAM_BODY        = fancy("#KI #MAA #BHEN #KO #KUTTIYA #BANA #KAR #CHODUGA ¿?࿐")

CLOCK_BODY_FANCY = fancy("#Tɪᴍᴇ #Dɪᴋʜᴀᴛᴇ #Dɪᴋʜᴀᴛᴇ #Tᴇʀɪ #Mᴀ #Cʜᴏᴅᴜ #Mᴀᴅᴀʀᴄʜxᴅ")



CLOCK_GAP_LINES = 85

SPAM_GAP_LINES  = 85



def build_spam_message(emoji: str, name: str, variant: int = 1) -> str:

    if variant == 2:

        now = datetime.now().strftime("%I:%M:%S %p")

        block = f"<{emoji}> #{name} {CLOCK_BODY_FANCY}"

        return f"🕐 {now}\n{block}" + ("\n" * CLOCK_GAP_LINES) + block

    head = f"^{emoji}^  #{name} {SPAM_BODY}"

    tail = f"#{name} {SPAM_BODY}  ^{emoji}^"

    return head + ("\n" * SPAM_GAP_LINES) + tail



def category_at(n: int):

    return SPAM_CATEGORIES[(max(1, n) - 1) % SPAM_TOTAL_ROWS]



# ═══════════════════════════════════════════

# NC TITLE BUILDER

# ═══════════════════════════════════════════

FILL_CHAR = "𒐫"

FILL_COST = 2

TITLE_MAX = 255



def utf16_len(s: str) -> int:

    return sum(2 if ord(c) > 0xFFFF else 1 for c in s)



def build_nc_title(text: str) -> str:

    while utf16_len(text) > TITLE_MAX - FILL_COST:

        text = text[:-1]

    remaining = TITLE_MAX - utf16_len(text)

    fill_count = remaining // FILL_COST

    result = text + (FILL_CHAR * fill_count)

    while utf16_len(result) > TITLE_MAX:

        result = result[:-1]

    return result



# ═══════════════════════════════════════════

# NC PRESETS

# ═══════════════════════════════════════════

NAME_CHANGE_MESSAGES = [

    "{target} TERI BEHEN KI GAAND ME SUAR KA LUND",

    "{target} TERI BEHEN KO 100 KUTTO NE CHODA",

    "{target} TERI BEHEN KI GAAND MAR DIYA",

    "{target} TERI BEHEN KO RANDI BANA DIYA",

    "{target} TERI BEHEN KI GAAND ME 100 LUND",

    "{target} TERI BEHEN KI GAAND ME BAT",

    "{target} TERI BEHEN KI CHUT ME AAG",

    "{target} TERI BEHEN KI GAAND ME PATHAR",

    "{target} TERI BEHEN KO GANG BANG KARWA DIYA",

    "{target} TERI BEHEN KI CHUT ME SABKA LUND",

    "{target} TERI BUA KI CHUT ME HATHI KA LUND",

    "{target} TERI MASI KI GAAND MAR DIYA",

    "{target} TERI NANI KI CHUT ME AAG",

    "{target} TERI DADI KO KUTTA CHOD RAHA",

    "{target} TERI MAA KO BHAINS CHOD GAYA",

    "{target} TERE GHAR KI SAB RANDI",

    "{target} TERE PARIWAR KI SAB RANDI",

    "{target} TERI 7 PUSHT RANDI",

    "{target} TERI 7 PUSHT BHOSDIKE",

    "{target} TERI BEHEN KI GAAND ME KUTTE KA LUND",

    "{target} TERI BEHEN KI GAAND ME HATHI KA LUND",

    "{target} TERI BEHEN KO KUTTA CHODA",

    "{target} TERI BEHEN KO SUAR CHODA",

    "{target} TERI BEHEN KO BANDAR CHODA",

    "{target} TERI BEHEN KO SABNE CHODA",

    "{target} TERI BEHEN KO PURI BASTI NE CHODA",

    "{target} TERI MAA KI GAAND",

    "{target} TERI MAA KI GAAND ME LUND",

    "{target} TERI MAA KI GAAND MAR DIYA",

    "{target} TERI MAA KI GAAND ME BAT",

    "{target} TERI MAA KI GAAND ME KELA",

    "{target} TERI MAA KI GAAND ME KHIRA",

    "{target} TERI MAA KI GAAND ME HATHI KA LUND",

    "{target} TERI MAA KI GAAND ME SUAR KA LUND",

    "{target} TERI MAA KI GAAND ME SABKA LUND",

    "{target} TERI MAA KI GAAND ME PURI BASTI KA LUND",

    "{target} TERI MAA KO KUTTA CHODA",

    "{target} TERI MAA KO SUAR CHODA",

    "{target} TERI MAA KO BANDAR CHODA",

    "{target} TERI MAA KO BHAINS CHODA",

    "{target} TERI MAA KO HATHI CHODA",

    "{target} TERI MAA KO GADHA CHODA",

    "{target} TERI MAA KO BHOOT CHODA",

    "{target} TERI MAA KO SABNE CHODA",

    "{target} TERI MAA KO PURI BASTI NE CHODA",

    "{target} TERI MAA RANDI",

    "{target} TERI GAAND ME LUND GUS GAYA",

    "{target} TERI GAAND ME KELA GUS GAYA",

    "{target} TERI GAAND MAR DIYA",

    "{target} TERI GAAND ME BAT",

    "{target} TERI GAAND ME 100 LUND",

    "{target} TERI GAAND ME SABKA LUND",

    "{target} TERI GAAND ME HATHI KA LUND",

    "{target} TERI GAAND ME SUAR KA LUND",

    "{target} TERI GAAND ME KUTTE KA LUND",

    "{target} TERI GAAND ME BHOOT KA LUND",

    "{target} TERI GAAND ME BANDAR KA LUND",

    "{target} TERI GAAND ME AAG",

    "{target} TERI GAAND ME PURI BASTI KA LUND",

    "{target} TERI CHUT ME KEEDA",

    "{target} TERI CHUT ME AAG",

    "{target} TERI CHUT ME BAT",

    "{target} TERI CHUT ME 100 LUND",

    "{target} TERI CHUT ME PURI BASTI KA LUND",

    "{target} TU RANDI KA BACHCHA",

    "{target} TU KUTTA KA BACHCHA",

    "{target} TU SUAR KA BACHCHA",

    "{target} TU HARAMI KA BACHCHA",

    "{target} TU NAJAYAZ KA BACHCHA",

    "{target} TU BHOOT KA BACHCHA",

    "{target} TU BANDAR KA BACHCHA",

    "{target} TU BHAINS KA BACHCHA",

    "{target} TU GADHA KA BACHCHA",

    "{target} TU MUTTI KA BACHCHA",

    "{target} RANDI KAHAN CHALI",

    "{target} RANDI KE BACHHE",

    "{target} RANDI KI AULAAD",

    "{target} RANDI KI NANHI",

    "{target} RANDI KA BHAI",

    "{target} LUND CHOOS",

    "{target} LUND CHOOSNE WALA",

    "{target} LUND CHOOSNE WALI",

    "{target} LUND KA BHOOKHA",

    "{target} LUND KI PYAASI",

    "{target} LUND KA KEEDA",

    "{target} TERA LUND CHOTA",

    "{target} TERA LUND TUTA HUA",

    "{target} TERA LUND KAAT DIYA",

    "{target} TERA LUND ME KEEDA",

    "{target} TERA LUND ME AAG",

    "{target} GANDU KAHAN HAI",

    "{target} GANDU KE BACHHE",

    "{target} GANDU KI AULAAD",

    "{target} GANDU NUMBER 1",

    "{target} BHOSDIKE KAHAN HAI",

    "{target} BHOSDIKE KI AULAAD",

    "{target} BHOSDIKE KA BHAI",

    "{target} MADARCHOD KAHAN HAI",

    "{target} MADARCHOD KI AULAAD",

    "{target} CHUTIYA KAHAN HAI",

    "{target} CHUTIYE KI AULAAD",

    "{target} CHUTIYE KA BHAI",

    "{target} TERA BAAP BHOSDIKA",

    "{target} TERA BHAI BHOSDIKA",

    "{target} TERA CHACHA BHOSDIKA",

    "{target} TERA MAMA BHOSDIKA",

    "{target} TERA TAU BHOSDIKA",

    "{target} TERA DADA BHOSDIKA",

    "{target} TERA NANA BHOSDIKA",

    "{target} TERA BETA BHOSDIKA",

    "{target} TERA POTTA BHOSDIKA",

    "{target} TERA KHANDAAN RANDI",

    "{target} TERA KHANDAAN BHOSDIKA",

    "{target} TERA KHANDAAN MADARCHOD",

    "{target} TERA KHANDAAN CHUTIYA",

    "{target} TERA KHANDAAN GANDU",

    "{target} TERI AULAAD RANDI",

    "{target} TERI AULAAD KUTTI",

    "{target} TERI AULAAD SUAR",

    "{target} TERI AULAAD BHOSDIKE",

    "{target} TERI AULAAD MADARCHOD",

    "{target} TERI 7 PUSHT MADARCHOD",

    "{target} TERI 7 PUSHT KUTTI",

    "{target} TERI 7 PUSHT SUAR",

    "{target} TERI SHAKAL BHOOT JAISI",

    "{target} TERI SHAKAL SUAR JAISI",

    "{target} TERI SHAKAL KUTTE JAISI",

    "{target} TERI SHAKAL BANDAR JAISI",

    "{target} TERI SHAKAL GADHE JAISI",

    "{target} TU LANGDA KA BACHCHA",

    "{target} TU ANDHA KA BACHCHA",

    "{target} TU BAHRA KA BACHCHA",

    "{target} TU GUNGA KA BACHCHA",

    "{target} TU KUBDA KA BACHCHA",

    "{target} TU PAGAL KA BACHCHA",

    "{target} TU MENTAL KA BACHCHA",

    "{target} TU SCHIZOPHRENIC",

    "{target} TU DEPRESSED KA KEEDA",

    "{target} TU SUICIDAL KA BACHCHA",

    "{target} TU PSYCHO KA BACHCHA",

    "{target} TU SOCIOPATH",

    "{target} TU PSYCHOPATH",

    "{target} TU MANIAC",

    "{target} TU LUNATIC",

    "{target} TERI MAA KO AIDS HAI",

    "{target} TERI BEHEN KO GONORRHEA HAI",

    "{target} TERI MAA KO SYPHILIS HAI",

    "{target} TERE KHANDAAN ME HERPES",

    "{target} TERI MAA KI GAAND ME CANCER",

    "{target} TERI BEHEN KI GAAND ME TUMOR",

    "{target} TU TB KA KEEDA",

    "{target} TU POLIO KA BACHCHA",

    "{target} TU COVID KA AULAAD",

    "{target} TU PLAGUE KA KEEDA",

    "{target} TERI MAA KI GAAND ME BLACK HOLE",

    "{target} TERI MAA KI GAAND ME GALAXY",

    "{target} TERI MAA KI GAAND ME UNIVERSE",

    "{target} TERI MAA KI GAAND ME MULTIVERSE",

    "{target} TERI MAA KI GAAND ME TIME MACHINE",

    "{target} TERI MAA KI GAAND ME ALIEN KA LUND",

    "{target} TERI MAA KI GAAND ME GOD KA LUND",

    "{target} TERI MAA KI GAAND ME DEVIL KA LUND",

    "{target} TERI MAA KI GAAND ME SABKA LUND",

    "{target} TERI MAA KI GAAND ME PURI DUNIYA BASI HAI",

    "{target} TU 404 NOT FOUND",

    "{target} TU BLUE SCREEN OF DEATH",

    "{target} TU VIRUS KA BACHCHA",

    "{target} TU TROJAN HORSE",

    "{target} TU RANSOMWARE KA BACHCHA",

    "{target} TU PHISHING KA KEEDA",

    "{target} TU SPAM KA AULAAD",

    "{target} TU MALWARE KA BACHCHA",

    "{target} TU DDOS ATTACK",

    "{target} TU BOTNET KA KEEDA",

]



# ═══════════════════════════════════════════

# EMOJI ROTATE LIST

# ═══════════════════════════════════════════

EMOJI_LIST = [

    "🔥","⚡","✨","⭐","💫","🌟","☀️","🌙","💥","💢","🎯","💎","👑","🎨","🎭","🎵",

    "🎶","🎉","🎊","🎈","🎁","🔮","♨️","⚜️","🍀","🌸","🌹","🌊","🦋","❄️","💧","🌈",

    "🍁","🍂","🪐","🌠","🌌","🔱","⚔️","🛡️","❤️","🩷","🧡","💛","💚","💙","🩵","💜",

]



# ═══════════════════════════════════════════

# REPLY MESSAGES

# ═══════════════════════════════════════════

REPLY_MESSAGES = [

    "{target} TERI BEHEN KI GAAND ME SUAR KA LUND",

    "{target} TERI BEHEN KO 100 KUTTO NE CHODA",

    "{target} TERI BEHEN KI GAAND MAR DIYA",

    "{target} TERI BEHEN KO RANDI BANA DIYA",

    "{target} TERI BUA KI CHUT ME HATHI KA LUND",

    "{target} TERI MASI KI GAAND MAR DIYA",

    "{target} TERI DADI KO KUTTA CHOD RAHA",

    "{target} TERE GHAR KI SAB RANDI",

    "{target} TERI 7 PUSHT RANDI",

    "{target} TERI BEHEN KO KUTTA CHODA",

    "{target} TERI BEHEN KO SUAR CHODA",

    "{target} TERI BEHEN KO SABNE CHODA",

    "{target} TERI MAA KI GAAND ME LUND",

    "{target} TERI MAA KI GAAND MAR DIYA",

    "{target} TERI MAA KI GAAND ME BAT",

    "{target} TERI MAA KI GAAND ME HATHI KA LUND",

    "{target} TERI MAA KI GAAND ME SABKA LUND",

    "{target} TERI MAA KO KUTTA CHODA",

    "{target} TERI MAA KO SUAR CHODA",

    "{target} TERI MAA KO SABNE CHODA",

    "{target} TERI MAA RANDI",

    "{target} TERI GAAND ME LUND GUS GAYA",

    "{target} TERI GAAND MAR DIYA",

    "{target} TERI GAAND ME 100 LUND",

    "{target} TERI GAAND ME AAG",

    "{target} TERI CHUT ME KEEDA",

    "{target} TERI CHUT ME AAG",

    "{target} TU RANDI KA BACHCHA",

    "{target} TU KUTTA KA BACHCHA",

    "{target} TU SUAR KA BACHCHA",

    "{target} TU HARAMI KA BACHCHA",

    "{target} TU NAJAYAZ KA BACHCHA",

    "{target} TU BHOOT KA BACHCHA",

    "{target} TU BANDAR KA BACHCHA",

    "{target} RANDI KAHAN CHALI",

    "{target} RANDI KE BACHHE",

    "{target} RANDI KI AULAAD",

    "{target} LUND CHOOS",

    "{target} LUND CHOOSNE WALA",

    "{target} TERA LUND CHOTA",

    "{target} GANDU KAHAN HAI",

    "{target} GANDU KI AULAAD",

    "{target} BHOSDIKE KAHAN HAI",

    "{target} BHOSDIKE KI AULAAD",

    "{target} MADARCHOD KAHAN HAI",

    "{target} MADARCHOD KI AULAAD",

    "{target} CHUTIYA KAHAN HAI",

    "{target} CHUTIYE KI AULAAD",

    "{target} TERA BAAP BHOSDIKA",

    "{target} TERA BHAI BHOSDIKA",

    "{target} TERA DADA BHOSDIKA",

    "{target} TERA KHANDAAN RANDI",

    "{target} TERA KHANDAAN BHOSDIKA",

    "{target} TERI AULAAD RANDI",

    "{target} TERI 7 PUSHT MADARCHOD",

    "{target} TERI SHAKAL BHOOT JAISI",

    "{target} TERI SHAKAL SUAR JAISI",

    "{target} TU LANGDA KA BACHCHA",

    "{target} TU PAGAL KA BACHCHA",

    "{target} TU SCHIZOPHRENIC",

    "{target} TERI MAA KO AIDS HAI",

    "{target} TERI BEHEN KO GONORRHEA HAI",
]
