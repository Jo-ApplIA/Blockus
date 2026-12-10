"""Guarded browser actions for Blockus (beta only)."""
from __future__ import annotations
import os, re, time, urllib.error, urllib.parse, urllib.request
from dataclasses import dataclass
from urllib import robotparser

UA = "BlockusBrowser/1.0 (+https://appl-ia.fr)"
ROBOTS_CACHE_TTL = 300
_ROBOTS_CACHE = {}
MAX_TEXT = 6000
MAX_FILL = 4000
SENSITIVE = ("password","passwd","pwd","mot de passe","motdepasse","secret","token",
             "api_key","apikey","authorization","otp","2fa","verification code",
             "card","creditcard","cvv","cvc","iban","bic")
DANGEROUS = ("acheter","achat","payer","paiement","purchase","buy","checkout",
             "subscribe","abonner","supprimer","delete","remove","effacer",
             "destroy","publier","publish","envoyer","send","transfer","virement")

class BrowserPolicyError(RuntimeError): pass
class BrowserUnavailable(RuntimeError): pass

@dataclass(frozen=True)
class BrowserPolicy:
    allowed_domains: tuple[str,...]
    @classmethod
    def from_env(cls):
        raw=os.getenv("BLOCKUS_BROWSER_ALLOWED_DOMAINS","")
        return cls(tuple(sorted({x.strip().lower().lstrip(".") for x in raw.split(",") if x.strip()})))
    def enabled(self):
        return os.getenv("BLOCKUS_BROWSER","0")=="1" and bool(self.allowed_domains)
    def host_allowed(self, host):
        h=(host or "").lower().rstrip(".")
        return any(h==d or h.endswith("."+d) for d in self.allowed_domains)
    def url_allowed(self,url):
        p=urllib.parse.urlparse(url)
        return p.scheme in ("http","https") and self.host_allowed(p.hostname)
    def assert_url_allowed(self,url):
        if not self.url_allowed(url):
            raise BrowserPolicyError("navigation refusée : domaine absent de BLOCKUS_BROWSER_ALLOWED_DOMAINS")
    def assert_action_safe(self,text):
        low=text.lower()
        hit=next((x for x in DANGEROUS if x in low),None)
        if hit: raise BrowserPolicyError(f"action refusée par sécurité : « {hit} »")

def robots_allowed(url):
    p=urllib.parse.urlparse(url)
    if not p.hostname: return False
    key=(p.scheme.lower(), p.netloc.lower())
    cached=_ROBOTS_CACHE.get(key)
    if cached and (time.monotonic()-cached[0]) < ROBOTS_CACHE_TTL:
        rp=cached[1]
        return rp.can_fetch(UA,url)
    robots=urllib.parse.urlunparse((p.scheme,p.netloc,"/robots.txt","","",""))
    req=urllib.request.Request(robots,headers={"User-Agent":UA})
    try:
        with urllib.request.urlopen(req,timeout=5) as r:
            raw=r.read(256*1024).decode("utf-8","replace")
            if getattr(r,"status",200)>=400: return False
    except urllib.error.HTTPError as e:
        return e.code==404
    except Exception:
        return False
    rp=robotparser.RobotFileParser()
    rp.parse(raw.splitlines())
    _ROBOTS_CACHE[key]=(time.monotonic(),rp)
    return rp.can_fetch(UA,url)

def assert_field_safe(page,selector):
    loc=page.locator(selector).first
    attrs={k:(loc.get_attribute(k) or "").lower()
           for k in ("type","name","autocomplete","aria-label","placeholder")}
    hay=" ".join(attrs.values())
    if attrs["type"] in ("password","file") or any(x in hay for x in SENSITIVE):
        raise BrowserPolicyError("remplissage refusé : champ sensible, authentification ou paiement détecté")

class BrowserSession:
    def __init__(self):
        self.policy=BrowserPolicy.from_env(); self.pw=None; self.browser=None; self.context=None; self.page=None
    def _ensure(self):
        if not self.policy.enabled():
            raise BrowserPolicyError("navigateur désactivé : active BLOCKUS_BROWSER=1 et définis BLOCKUS_BROWSER_ALLOWED_DOMAINS")
        if self.page: return
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as e:
            raise BrowserUnavailable("Playwright n'est pas installé") from e
        self.pw=sync_playwright().start()
        exe=os.getenv("BLOCKUS_CHROMIUM_PATH","/usr/bin/chromium")
        try:
            self.browser=self.pw.chromium.launch(headless=True,executable_path=exe,
                args=["--no-sandbox","--disable-dev-shm-usage"])
        except Exception as e:
            self.pw.stop(); self.pw=None
            raise BrowserUnavailable(f"Chromium introuvable ou impossible à démarrer : {e}") from e
        self.context=self.browser.new_context(user_agent=UA,viewport={"width":1365,"height":768},accept_downloads=False)
        self.page=self.context.new_page(); self.page.set_default_timeout(15000)
    def close(self):
        for obj in (self.context,self.browser):
            try:
                if obj: obj.close()
            except Exception: pass
        try:
            if self.pw: self.pw.stop()
        except Exception: pass
        self.pw=self.browser=self.context=self.page=None
    def _guard(self):
        self.policy.assert_url_allowed(self.page.url)
        if not robots_allowed(self.page.url): raise BrowserPolicyError("navigation refusée par robots.txt")
    def snapshot(self):
        self._ensure()
        text=re.sub(r"\\s+"," ",self.page.locator("body").inner_text(timeout=5000)).strip()[:MAX_TEXT]
        return f"Page: {self.page.title() or '(sans titre)'}\\nURL: {self.page.url}\\nTexte: {text}"
    def navigate(self,url):
        self._ensure(); self.policy.assert_url_allowed(url)
        if not robots_allowed(url): raise BrowserPolicyError("navigation refusée par robots.txt")
        self.page.goto(url,wait_until="domcontentloaded"); self._guard(); return self.snapshot()
    def click(self,selector):
        self._ensure()
        loc=self.page.locator(selector).first
        details=" ".join((loc.inner_text(timeout=3000), loc.get_attribute("aria-label") or "", loc.get_attribute("title") or "", selector))
        self.policy.assert_action_safe(details)
        loc.click(); time.sleep(.15); self._guard(); return self.snapshot()
    def fill(self,selector,value):
        self._ensure(); value=str(value)
        if len(value)>MAX_FILL: raise BrowserPolicyError(f"texte trop long (limite {MAX_FILL} caractères)")
        assert_field_safe(self.page,selector)
        self.page.locator(selector).first.fill(value); self._guard(); return self.snapshot()
    def press(self,selector,key):
        self._ensure(); key=key.strip()
        allowed={"ArrowUp","ArrowDown","ArrowLeft","ArrowRight","Enter","Space","Escape","Tab","KeyW","KeyA","KeyS","KeyD","w","a","s","d"}
        if key not in allowed: raise BrowserPolicyError("touche refusée par la politique du navigateur")
        if selector:
            self.page.locator(selector).first.press(key)
        else:
            self.page.keyboard.press(key)
        time.sleep(.05); self._guard(); return self.snapshot()
    def wait(self,ms):
        self._ensure(); self.page.wait_for_timeout(max(50,min(int(ms),10000))); self._guard(); return self.snapshot()

SESSION=BrowserSession()

def executer_navigateur(arg):
    raw=(arg or "").strip()
    if not raw: return "erreur : action navigateur vide"
    cmd,_,rest=raw.partition(" "); cmd=cmd.lower(); rest=rest.strip()
    try:
        if cmd in ("go","navigate"): return SESSION.navigate(rest)
        if cmd in ("click","clic"): return SESSION.click(rest)
        if cmd in ("fill","saisie"):
            sel,sep,val=rest.partition("|")
            return SESSION.fill(sel.strip(),val) if sep else "erreur : fill attend SELECTEUR | TEXTE"
        if cmd in ("press","touche"):
            sel=None; key=rest
            if "|" in rest: sel,key=rest.split("|",1); sel=sel.strip() or None
            return SESSION.press(sel,key.strip())
        if cmd in ("wait","attendre"): return SESSION.wait(int(rest or "500"))
        if cmd in ("snapshot","page"): return SESSION.snapshot()
        if cmd=="close": SESSION.close(); return "navigateur fermé"
        return "erreur : commande navigateur inconnue"
    except (BrowserPolicyError,BrowserUnavailable,ValueError) as e:
        return f"erreur : {e}"
    except Exception as e:
        return f"erreur : navigateur indisponible ({type(e).__name__})"
