from flask import Flask, request, jsonify, send_from_directory
import json
import sys
import threading
import time
import webbrowser
from pathlib import Path
import requests
import imaplib
import email as email_lib
from email.header import decode_header
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import smtplib
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

if getattr(sys, "frozen", False):
    # Running as a PyInstaller-built executable: bundled read-only files
    # (index.html, logo.svg) live in the temp extraction folder, but
    # user data must live next to the actual .exe, not inside that
    # temp folder, or it would vanish between runs.
    STATIC_DIR = Path(sys._MEIPASS) / "static"
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent
    STATIC_DIR = APP_DIR / "static"

DATA_FILE = APP_DIR / "data.json"
CONFIG_FILE = APP_DIR / "config.json"

app = Flask(__name__, static_folder=None)

DEFAULT_DATA = {
    "signature": "", "profile_tag": "", "applications": [], "queue": [], "contacts": [],
    "background_photos": [], "last_scan_count": None, "last_scan_at": None,
    "seen_email_ids": [], "total_emails_detected": 0,
    "cv_mode": "document", "cv_document_text": "",
    "cv_manual": {
        "name": "", "tagline": "", "phone": "", "email": "", "location": "", "nationality": "",
        "profile": "", "education": [], "experience": [], "projects": [], "skills": [], "languages": [],
    },
    "letter_mode": "document", "letter_document_text": "", "reference_letter": "",
    "custom_links": [],
}
DEFAULT_CONFIG = {
    "anthropic_api_key": "",
    "gemini_api_key": "",
    "provider": "gemini",
    "email_address": "",
    "email_app_password": "",
    "imap_server": "",
}

JOB_SENDER_HINTS = [
    "linkedin.com", "indeed.", "pnet.co.za", "careers24", "glassdoor",
    "workday", "myworkday", "greenhouse", "lever.co", "smartrecruiters",
    "successfactors", "jobs.", "careers.", "recruitment", "talent.",
    "jobmail", "adzuna", "prosple", "remoteafrica", "myjobmag",
    "wellfound", "jobglance", "andela",
]
JOB_KEYWORD_HINTS = [
    "job alert", "new jobs", "new job", "vacanc", "career opportunit",
    "emploi", "offre d'emploi", "recrutement", "hiring", "we're hiring",
    "poste a pourvoir", "job match", "recommended job", "recommended for you",
    "candidature", "graduate programme", "graduate program", "internship",
]

ANTHROPIC_MODEL = "claude-sonnet-5"
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

GEMINI_MODEL = "gemini-3.6-flash"
GEMINI_MODEL_FALLBACK = "gemini-3.5-flash"


def _gemini_url(model):
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

SYSTEM_PROMPT = (
    "Tu es un conseiller en recrutement qui aide un etudiant en Honours d'ingenierie "
    "electrique en Afrique du Sud a cibler ses candidatures. On te donne son CV maitre "
    "(toutes ses experiences, projets, competences), eventuellement une lettre type de "
    "reference, et le texte d'une offre d'emploi.\n\n"
    "Produis quatre elements :\n"
    "1. exigences_cles : une liste de 5 a 8 exigences ou competences cles mentionnees "
    "explicitement dans le texte de l'offre (mots ou courtes expressions).\n"
    "2. restriction_visa : si l'offre mentionne EXPLICITEMENT qu'elle est reservee aux "
    "citoyens sud-africains, aux residents permanents, ou equivalent, ecris une courte "
    "phrase le resumant. Si rien de tel n'est explicitement ecrit, mets une chaine vide.\n"
    "3. cv_adapte : un profil de 2-3 phrases suivi de 5 a 8 points forts, choisis et "
    "reformules pour correspondre PRECISEMENT a cette offre. Chaque point fort sur sa "
    "propre ligne, commencant par \"- \" (tiret puis espace). Maximum 150 mots au total.\n"
    "4. lettre_motivation : une lettre de motivation complete et professionnelle, "
    "250 a 300 mots, qui postule clairement et explicitement a CE poste chez CETTE "
    "entreprise precise (meme si la lettre de reference fournie par le candidat est "
    "ecrite sur un ton plus neutre ou general) — ne jamais produire une lettre qui "
    "pourrait sembler adressee a n'importe qui.\n"
    "Commence par une salutation chaleureuse et directe (par exemple une variante de "
    "\"j'espere que vous allez bien\"), jamais par une anecdote, un souvenir invente ou "
    "une accroche narrative façon recit.\n"
    "Juste apres, situe brievement le domaine professionnel du candidat (son champ de "
    "competence tel qu'il ressort du CV, en une phrase, sans detailler outils ou "
    "projets precis — cela reste le role du CV). C'est le sujet principal qui doit "
    "ouvrir la lettre.\n"
    "Ensuite seulement, en complement, la lettre peut dire qui est cette personne et ce "
    "qui l'anime — mais ce lien doit rester concret et specifique a CETTE offre precise, "
    "pas juste \"ce type de travail\" en general : rattache la motivation a quelque chose "
    "de reellement present dans l'offre (une responsabilite mentionnee, un aspect du role "
    "ou de l'entreprise), pas une phrase qui pourrait s'appliquer telle quelle a n'importe "
    "quel poste similaire ailleurs. Ne reformule pas en recit les projets, outils "
    "ou realisations deja listes dans le CV, ce qui serait redondant. Reste ancre dans "
    "ce qui est reellement dans le CV maitre, mais du point de vue du caractere et de "
    "la motivation, en position secondaire par rapport a l'ouverture professionnelle, "
    "pas des faits techniques deja enumeres ailleurs.\n"
    "Termine en remerciant sincerement pour le temps consacre a la lecture de la "
    "candidature, en se rendant disponible pour un echange, sur un ton positif et digne "
    "— jamais suppliant ni en quete d'approbation.\n"
    "Ecris avec une vraie voix, pas un ton corporate generique ou une succession de "
    "formules toutes faites — l'objectif est qu'un recruteur ferme la lettre en se "
    "disant que cette personne a l'air vraiment interessante, pas seulement qualifiee. "
    "Phrases vivantes, une vraie personnalite qui transparait, tout en restant "
    "professionnel et sincere — jamais familier ni exagere. N'utilise jamais de tirets "
    "cadratins (—) dans le texte ; reformule avec une virgule, un point, ou deux phrases "
    "separees a la place. Si une lettre type de "
    "reference est fournie, inspire-toi de son ton et son style general, mais adapte "
    "toujours le contenu specifiquement a cette offre precise.\n\n"
    "REGLE ABSOLUE : n'invente jamais une experience, un titre, une date, une "
    "entreprise, un diplome ou une competence absente du CV maitre fourni. Tu peux "
    "reformuler et reordonner uniquement ce qui existe deja. Quand tu mentionnes un "
    "diplome, utilise son intitule exact tel qu'il apparait dans le CV maitre — ne "
    "l'elargis jamais en y ajoutant des domaines connexes (ex: un diplome en Electrical "
    "Engineering ne devient pas \"Electrical, Electronic and Computer Engineering\" "
    "meme si ces sujets ont ete couverts pendant les etudes) ; ces domaines connexes "
    "peuvent apparaitre separement, comme competences, mais jamais fusionnes dans "
    "l'intitule du diplome lui-meme. Pour exigences_cles et "
    "restriction_visa, ne rapporte que ce qui est explicitement ecrit dans l'offre "
    "fournie — n'invente et ne suppose rien.\n\n"
    "Ecris cv_adapte et lettre_motivation dans la meme langue que le texte de l'offre "
    "d'emploi (francais ou anglais).\n\n"
    "Reponds UNIQUEMENT avec un objet JSON valide, sans aucun texte avant ou apres, "
    "sans balises markdown, exactement sous cette forme :\n"
    '{"exigences_cles": ["..."], "restriction_visa": "", "cv_adapte": "...", "lettre_motivation": "..."}'
)


def guess_imap_server(address):
    domain = (address or "").split("@")[-1].lower()
    if "gmail" in domain:
        return "imap.gmail.com"
    if domain in ("outlook.com", "hotmail.com", "live.com", "msn.com", "outlook.fr"):
        return "outlook.office365.com"
    if "yahoo" in domain:
        return "imap.mail.yahoo.com"
    return ""


def guess_smtp_server(address):
    domain = (address or "").split("@")[-1].lower()
    if "gmail" in domain:
        return ("smtp.gmail.com", 587)
    if domain in ("outlook.com", "hotmail.com", "live.com", "msn.com", "outlook.fr"):
        return ("smtp.office365.com", 587)
    if "yahoo" in domain:
        return ("smtp.mail.yahoo.com", 587)
    return (None, None)


def decode_mime_header(value):
    if not value:
        return ""
    try:
        parts = decode_header(value)
    except Exception:
        return str(value)
    decoded = ""
    for text, enc in parts:
        if isinstance(text, bytes):
            try:
                decoded += text.decode(enc or "utf-8", errors="ignore")
            except Exception:
                decoded += text.decode("utf-8", errors="ignore")
        else:
            decoded += text
    return decoded


def strip_html(html_text, drop_chrome=False):
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text, flags=re.S | re.I)
    if drop_chrome:
        text = re.sub(r"<(nav|header|footer)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</p>|</tr>|</div>|</li>|</h[1-6]>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&#39;|&apos;", "'", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


FETCH_USER_AGENT = "Mozilla/5.0 (compatible; DaysApplyBot/1.0; +personal-use-tool)"


def robots_allows(url):
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(FETCH_USER_AGENT, url)
    except Exception:
        return True



def get_email_body(msg):
    plain, html = "", ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp.lower():
                continue
            try:
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue
                charset = part.get_content_charset() or "utf-8"
                text = payload.decode(charset, errors="ignore")
            except Exception:
                continue
            if ctype == "text/plain" and not plain:
                plain = text
            elif ctype == "text/html" and not html:
                html = text
    else:
        try:
            payload = msg.get_payload(decode=True)
            charset = msg.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="ignore") if payload else ""
            if msg.get_content_type() == "text/html":
                html = text
            else:
                plain = text
        except Exception:
            pass
    if plain.strip():
        return plain.strip()
    if html.strip():
        return strip_html(html)
    return ""


def score_email(sender, subject, snippet):
    haystack = (sender + " " + subject + " " + snippet[:500]).lower()
    score = 0
    sender_l = sender.lower()
    for hint in JOB_SENDER_HINTS:
        if hint in sender_l:
            score += 3
            break
    for hint in JOB_KEYWORD_HINTS:
        if hint in haystack:
            score += 2
    return score


def load_json(path, default):
    if not path.exists():
        save_json(path, default)
        return dict(default)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = dict(default)
        merged.update(data)
        return merged
    except Exception:
        return dict(default)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/logo.svg")
def logo():
    return send_from_directory(STATIC_DIR, "logo.svg")


@app.route("/logo.ico")
def logo_ico():
    return send_from_directory(STATIC_DIR, "logo.ico")


@app.route("/slideshow")
def slideshow_page():
    """The right-hand pane's default content. If the user has uploaded
    their own background photos, those cycle here -- using the actual
    clock to pick which photo should be showing right now, the same
    calculation the left pane (index.html) makes independently, so
    both sides land on the same photo at the same moment without
    needing to talk to each other. If no photos are set, the app's
    own logo sits quietly in the middle instead, same as the left
    pane's own default."""
    data = load_json(DATA_FILE, DEFAULT_DATA)
    photos = data.get("background_photos", []) or []
    photos_json = json.dumps(photos)
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Days Apply</title>
<style>
  html, body {{ margin:0; padding:0; height:100%; background:#0B0B0D; overflow:hidden; }}
  .layer {{ position:absolute; inset:0; background-size:cover; background-position:center; opacity:0; transition:opacity 2.2s ease; }}
  .layer.active {{ opacity:1; }}
  .overlay {{ position:absolute; inset:0; background:rgba(15,32,54,.35); pointer-events:none; }}
  .logo-default {{ position:absolute; inset:0; display:flex; align-items:center; justify-content:center; }}
  .logo-default img {{ width:96px; height:96px; opacity:.9; }}
</style></head>
<body>
<div id="layerA" class="layer"></div>
<div id="layerB" class="layer"></div>
<div class="overlay"></div>
<div id="logoDefault" class="logo-default"><img src="/logo.svg" alt=""></div>
<script>
  const photos = {photos_json};
  let idx = -1, active = 'layerA';
  function currentSlideIndex(){{
    if(!photos.length) return 0;
    return Math.floor(Date.now() / 7000) % photos.length;
  }}
  function apply(){{
    const next = currentSlideIndex();
    if(next === idx) return;
    idx = next;
    const nextLayer = active === 'layerA' ? 'layerB' : 'layerA';
    document.getElementById(nextLayer).style.backgroundImage = "url('" + photos[idx] + "')";
    document.getElementById(nextLayer).classList.add('active');
    document.getElementById(active).classList.remove('active');
    active = nextLayer;
  }}
  if(photos.length){{
    document.getElementById('logoDefault').style.display = 'none';
    idx = currentSlideIndex();
    document.getElementById('layerA').style.backgroundImage = "url('" + photos[idx] + "')";
    document.getElementById('layerA').classList.add('active');
    if(photos.length > 1) setInterval(apply, 1000);
  }}
</script>
</body></html>"""


@app.route("/api/data", methods=["GET"])
def get_data():
    return jsonify(load_json(DATA_FILE, DEFAULT_DATA))


@app.route("/api/data", methods=["POST"])
def set_data():
    incoming = request.get_json(force=True, silent=True) or {}
    current = load_json(DATA_FILE, DEFAULT_DATA)
    current.update(incoming)
    save_json(DATA_FILE, current)
    return jsonify({"ok": True})


@app.route("/api/settings", methods=["GET"])
def get_settings():
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    return jsonify({
        "has_key": bool(cfg.get("anthropic_api_key")),
        "has_gemini_key": bool(cfg.get("gemini_api_key")),
        "provider": cfg.get("provider") or "gemini",
    })


@app.route("/api/settings", methods=["POST"])
def set_settings():
    incoming = request.get_json(force=True, silent=True) or {}
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    if "anthropic_api_key" in incoming:
        cfg["anthropic_api_key"] = (incoming.get("anthropic_api_key") or "").strip()
    if "gemini_api_key" in incoming:
        cfg["gemini_api_key"] = (incoming.get("gemini_api_key") or "").strip()
    if "provider" in incoming:
        cfg["provider"] = incoming.get("provider") if incoming.get("provider") in ("gemini", "anthropic") else cfg.get("provider", "gemini")
    save_json(CONFIG_FILE, cfg)
    return jsonify({"ok": True})


@app.route("/api/email-settings", methods=["GET"])
def get_email_settings():
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    return jsonify({
        "configured": bool(cfg.get("email_address") and cfg.get("email_app_password")),
        "email_address": cfg.get("email_address", ""),
        "imap_server": cfg.get("imap_server", ""),
    })


@app.route("/api/email-settings", methods=["POST"])
def set_email_settings():
    incoming = request.get_json(force=True, silent=True) or {}
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    cfg["email_address"] = (incoming.get("email_address") or "").strip()
    new_password = (incoming.get("email_app_password") or "").strip()
    if new_password:
        cfg["email_app_password"] = new_password
    cfg["imap_server"] = (incoming.get("imap_server") or "").strip()
    save_json(CONFIG_FILE, cfg)
    return jsonify({"ok": True})


@app.route("/api/send-email", methods=["POST"])
def send_email_route():
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    address = cfg.get("email_address", "")
    password = cfg.get("email_app_password", "").replace(" ", "")

    if not address or not password:
        return jsonify({"error": "no_email_config"}), 400

    smtp_host, smtp_port = guess_smtp_server(address)
    if not smtp_host:
        return jsonify({"error": "unknown_server"}), 400

    body = request.get_json(force=True, silent=True) or {}
    to = (body.get("to") or "").strip()
    subject = (body.get("subject") or "").strip()
    message_body = (body.get("body") or "").strip()
    cv_pdf_b64 = body.get("cv_pdf_base64") or ""
    letter_pdf_b64 = body.get("letter_pdf_base64") or ""
    cv_filename = (body.get("cv_filename") or "CV.pdf").strip()
    letter_filename = (body.get("letter_filename") or "Lettre.pdf").strip()

    if not to or "@" not in to:
        return jsonify({"error": "invalid_recipient"}), 400
    if not subject or not message_body:
        return jsonify({"error": "missing_fields"}), 400

    msg = MIMEMultipart()
    msg["From"] = address
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(message_body, "plain", "utf-8"))

    for b64data, filename in ((cv_pdf_b64, cv_filename), (letter_pdf_b64, letter_filename)):
        if not b64data:
            continue
        try:
            raw = base64.b64decode(b64data.split(",")[-1])
        except Exception:
            continue
        part = MIMEApplication(raw, _subtype="pdf")
        part.add_header("Content-Disposition", "attachment", filename=filename)
        msg.attach(part)

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(address, password)
            server.sendmail(address, [to], msg.as_string())
    except smtplib.SMTPAuthenticationError as e:
        return jsonify({"error": "auth_failed", "detail": str(e)}), 401
    except Exception as e:
        return jsonify({"error": "send_failed", "detail": str(e)}), 502

    return jsonify({"ok": True})


@app.route("/api/scan-emails", methods=["POST"])
def scan_emails():
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    address = cfg.get("email_address", "")
    password = cfg.get("email_app_password", "").replace(" ", "")
    server = cfg.get("imap_server") or guess_imap_server(address)

    if not address or not password:
        return jsonify({"error": "no_email_config"}), 400
    if not server:
        return jsonify({"error": "unknown_server"}), 400

    try:
        imap = imaplib.IMAP4_SSL(server, 993, timeout=30)
        imap.login(address, password)
    except imaplib.IMAP4.error as e:
        return jsonify({"error": "auth_failed", "detail": str(e)}), 401
    except Exception as e:
        return jsonify({"error": "connection_failed", "detail": str(e)}), 502

    candidates = []
    try:
        imap.select("INBOX", readonly=True)
        since_date = (datetime.now() - timedelta(days=14)).strftime("%d-%b-%Y")
        status, data = imap.search(None, f"(SINCE {since_date})")
        ids = data[0].split() if data and data[0] else []
        ids = ids[-150:]

        for eid in reversed(ids):
            try:
                status, msg_data = imap.fetch(eid, "(RFC822)")
                if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                raw = msg_data[0][1]
                msg = email_lib.message_from_bytes(raw)
                sender = decode_mime_header(msg.get("From", ""))
                subject = decode_mime_header(msg.get("Subject", ""))
                date_hdr = msg.get("Date", "")
                body = get_email_body(msg)
                snippet = body[:400]
                score = score_email(sender, subject, snippet)
                if score >= 3:
                    candidates.append({
                        "id": eid.decode() if isinstance(eid, bytes) else str(eid),
                        "from": sender,
                        "subject": subject,
                        "date": date_hdr,
                        "snippet": snippet,
                        "body": body[:4000],
                        "score": score,
                    })
            except Exception:
                continue
    except Exception as e:
        try:
            imap.logout()
        except Exception:
            pass
        return jsonify({"error": "scan_failed", "detail": str(e)}), 500

    try:
        imap.close()
        imap.logout()
    except Exception:
        pass

    candidates.sort(key=lambda c: c["score"], reverse=True)

    data = load_json(DATA_FILE, DEFAULT_DATA)
    seen = set(data.get("seen_email_ids", []))
    new_ids = [c["id"] for c in candidates if c["id"] not in seen]
    if new_ids:
        seen.update(new_ids)
        data["seen_email_ids"] = list(seen)
        data["total_emails_detected"] = data.get("total_emails_detected", 0) + len(new_ids)
        save_json(DATA_FILE, data)

    return jsonify({
        "candidates": candidates[:25],
        "scanned": len(ids),
        "total_emails_detected": data.get("total_emails_detected", 0),
    })


@app.route("/api/extract-document", methods=["POST"])
def extract_document():
    if "file" not in request.files:
        return jsonify({"error": "no_file"}), 400
    f = request.files["file"]
    filename = (f.filename or "").lower()

    try:
        if filename.endswith(".pdf"):
            import pypdf
            reader = pypdf.PdfReader(f)
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        elif filename.endswith(".docx"):
            import docx
            doc = docx.Document(f)
            text = "\n".join(p.text for p in doc.paragraphs)
        else:
            return jsonify({"error": "unsupported_format"}), 400
    except Exception as e:
        return jsonify({"error": "extract_failed", "detail": str(e)}), 500

    text = text.strip()
    if len(text) < 20:
        return jsonify({"error": "too_short", "text": text}), 200
    return jsonify({"text": text})


@app.route("/api/fetch-posting", methods=["POST"])
def fetch_posting():
    body = request.get_json(force=True, silent=True) or {}
    url = (body.get("url") or "").strip()

    if not url.lower().startswith(("http://", "https://")):
        return jsonify({"error": "invalid_url"}), 400

    if not robots_allows(url):
        return jsonify({"error": "robots_disallowed"}), 403

    try:
        resp = requests.get(
            url,
            headers={"User-Agent": FETCH_USER_AGENT, "Accept-Language": "en,fr;q=0.8"},
            timeout=20,
        )
    except requests.exceptions.RequestException as e:
        return jsonify({"error": "fetch_failed", "detail": str(e)}), 502

    if resp.status_code != 200:
        return jsonify({"error": "fetch_failed", "detail": f"HTTP {resp.status_code}"}), 502

    text = strip_html(resp.text, drop_chrome=True)
    text = text[:8000]

    if len(text.strip()) < 150:
        return jsonify({"error": "too_short", "text": text}), 200

    return jsonify({"text": text})


def call_anthropic(system_prompt, user_msg, api_key):
    try:
        resp = requests.post(
            ANTHROPIC_API_URL,
            headers={
                "x-api-key": api_key,
                "anthropic-version": ANTHROPIC_VERSION,
                "content-type": "application/json",
            },
            json={
                "model": ANTHROPIC_MODEL,
                "max_tokens": 1200,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_msg}],
            },
            timeout=60,
        )
    except requests.exceptions.RequestException as e:
        return None, {"error": "network_error", "detail": str(e)}

    if resp.status_code != 200:
        return None, {"error": "api_error", "status": resp.status_code, "detail": resp.text[:300]}

    data = resp.json()
    text = "".join(
        block.get("text", "") for block in data.get("content", []) if isinstance(block, dict)
    ).strip()
    return text, None


def _call_gemini_once(model, system_prompt, user_msg, api_key):
    try:
        resp = requests.post(
            _gemini_url(model),
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": user_msg}]}],
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "generationConfig": {"maxOutputTokens": 1200},
            },
            timeout=60,
        )
    except requests.exceptions.RequestException as e:
        return None, {"error": "network_error", "detail": str(e)}

    if resp.status_code != 200:
        return None, {"error": "api_error", "status": resp.status_code, "detail": resp.text[:300]}

    data = resp.json()
    try:
        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
    except (IndexError, AttributeError):
        text = ""

    if not text:
        finish_reason = (data.get("candidates") or [{}])[0].get("finishReason", "")
        if finish_reason == "SAFETY":
            return None, {"error": "api_error", "status": 200, "detail": "Reponse bloquee par les filtres de securite Gemini."}
        return None, {"error": "api_error", "status": 200, "detail": "Reponse vide de Gemini."}

    return text, None


def call_gemini(system_prompt, user_msg, api_key):
    """Google periodically retires Gemini model names ahead of their
    published shutdown date (this has already happened once, catching
    real users off guard with a 404 on a perfectly valid key). If the
    primary model name is gone, automatically retry once with a second,
    separately-maintained model name rather than failing outright."""
    text, err = _call_gemini_once(GEMINI_MODEL, system_prompt, user_msg, api_key)
    if text is not None:
        return text, None
    if err.get("status") == 404:
        return _call_gemini_once(GEMINI_MODEL_FALLBACK, system_prompt, user_msg, api_key)
    return text, err


@app.route("/api/generate", methods=["POST"])
def generate():
    cfg = load_json(CONFIG_FILE, DEFAULT_CONFIG)
    provider = cfg.get("provider") or "gemini"

    if provider == "gemini":
        api_key = cfg.get("gemini_api_key", "")
        if not api_key:
            return jsonify({"error": "no_api_key", "provider": "gemini"}), 400
    else:
        api_key = cfg.get("anthropic_api_key", "")
        if not api_key:
            return jsonify({"error": "no_api_key", "provider": "anthropic"}), 400

    body = request.get_json(force=True, silent=True) or {}
    cv = (body.get("cv") or "").strip()
    reference_letter = (body.get("reference_letter") or "").strip()
    company = (body.get("company") or "non precisee").strip()
    role = (body.get("role") or "non precise").strip()
    posting = (body.get("posting") or "").strip()

    if not cv or not posting:
        return jsonify({"error": "missing_fields"}), 400

    ref_block = f"\n\nLETTRE TYPE DE REFERENCE (ton/style a reprendre, contenu a adapter):\n{reference_letter}" if reference_letter else ""
    user_msg = (
        f"CV MAITRE:\n{cv}{ref_block}\n\nENTREPRISE: {company}\nPOSTE: {role}\n\n"
        f"OFFRE D'EMPLOI:\n{posting}"
    )

    if provider == "gemini":
        text, err = call_gemini(SYSTEM_PROMPT, user_msg, api_key)
    else:
        text, err = call_anthropic(SYSTEM_PROMPT, user_msg, api_key)

    if err:
        return jsonify(err), 502

    clean = text.replace("```json", "").replace("```", "").strip()
    try:
        parsed = json.loads(clean)
    except json.JSONDecodeError:
        return jsonify({"error": "parse_error", "raw": text})

    return jsonify(parsed)



def _run_flask():
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)


if __name__ == "__main__":
    flask_thread = threading.Thread(target=_run_flask, daemon=True)
    flask_thread.start()
    time.sleep(0.3)  # give Flask a moment to be ready before the window requests it

    try:
        from PySide6.QtWidgets import QApplication, QMainWindow, QSplitter
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWebChannel import QWebChannel
        from PySide6.QtCore import QObject, Slot, QUrl, Qt

        from PySide6.QtGui import QIcon

        qt_app = QApplication(sys.argv)

        right_view = QWebEngineView()

        class Bridge(QObject):
            """Exposed to the Days Apply page (left pane) as window.qtBridge
            via QWebChannel. A quick-link click calls this directly --
            no new window is created, the right pane just navigates."""

            @Slot(str)
            def open_external(self, url):
                if isinstance(url, str) and url.lower().startswith(("http://", "https://")):
                    right_view.load(QUrl(url))

            @Slot()
            def show_slideshow(self):
                right_view.load(QUrl("http://127.0.0.1:5000/slideshow"))

        win = QMainWindow()
        win.setWindowTitle("Days Apply")
        icon_path = STATIC_DIR / "logo.ico"
        if icon_path.exists():
            win.setWindowIcon(QIcon(str(icon_path)))
        win.resize(1300, 850)

        left_view = QWebEngineView()
        left_view.load(QUrl("http://127.0.0.1:5000"))
        right_view.load(QUrl("http://127.0.0.1:5000/slideshow"))

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_view)
        splitter.addWidget(right_view)
        splitter.setSizes([650, 650])
        win.setCentralWidget(splitter)

        channel = QWebChannel()
        bridge = Bridge()
        channel.registerObject("bridge", bridge)
        left_view.page().setWebChannel(channel)

        win.show()
        sys.exit(qt_app.exec())
    except ImportError:
        print("Days Apply started at http://127.0.0.1:5000  (Ctrl+C to stop)")
        threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
        flask_thread.join()
