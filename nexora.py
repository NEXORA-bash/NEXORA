#!/usr/bin/env python3
# NEXORA TERMINAL — local multi-user CLI for Termux
# Safe by design: no arbitrary shell execution or security-tool downloader.

import os, sys, json, ast, operator, socket, platform, getpass, hashlib, secrets
import urllib.request, urllib.error
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.prompt import Prompt, Confirm
from rich import box

APP = "NEXORA"
VERSION = "3.0"
ROOT = Path.home() / ".nexora"
DB = ROOT / "database.json"
console = Console()
ROOT.mkdir(parents=True, exist_ok=True)

DEFAULT = {
    "users": {}, "messages": [], "groups": {"general": []},
    "settings": {"touch": True, "model": "gpt-4o-mini", "api_base": "https://api.openai.com/v1"},
    "ignored": {}
}
SAFE_PACKAGES = {
    "python": "Python programming language",
    "git": "Version control",
    "nano": "Terminal text editor",
    "nodejs": "JavaScript runtime",
    "figlet": "ASCII text banners",
    "toilet": "Styled terminal text",
    "clang": "C/C++ compiler",
    "cmake": "Build system",
    "jq": "JSON command-line processor",
    "openssh": "SSH client tools",
    "curl": "URL transfer utility",
    "wget": "File retrieval utility",
    "tree": "Directory tree viewer"
}
SAFE_DEV_TOOLS = [
    ("git", "Version control"),
    ("python", "Python programming"),
    ("nodejs", "JavaScript runtime"),
    ("nano", "Code editor"),
    ("jq", "JSON utility"),
    ("clang", "C/C++ compiler"),
    ("cmake", "Build automation"),
    ("figlet", "ASCII banners"),
    ("tree", "Folder visualization")
]

def load_db():
    if DB.exists():
        try:
            obj = json.loads(DB.read_text())
            for k, v in DEFAULT.items():
                obj.setdefault(k, v.copy() if isinstance(v, dict) else [])
            return obj
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT))

db = load_db()
current = None

def save():
    DB.write_text(json.dumps(db, indent=2, ensure_ascii=False))

def stamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex()
    return salt, digest

def verify_password(password, user):
    salt, digest = hash_password(password, user["salt"])[0], None
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex()
    return secrets.compare_digest(digest, user["password"])

def role():
    return db["users"][current]["rank"]

def is_owner():
    return role() == "owner"

def can_admin():
    return role() in ("owner", "admin")

def banner():
    console.clear()
    logo = Text()
    logo.append("NEXORA", style="bold bright_green")
    console.print(Align.center(logo))
    console.print(Align.center(Text("N E X T  G E N  T E R M I N A L", style="grey70")))
    console.print(Align.center(Text("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", style="green")))
    if current:
        u = db["users"][current]
        t = Table.grid(padding=(0, 2))
        t.add_column(style="grey70"); t.add_column(style="white"); t.add_column(style="bright_green")
        t.add_row("User", ":", u["name"])
        t.add_row("Logged", ":", u["last_login"])
        t.add_row("Access", ":", u["rank"].upper())
        t.add_row("Group", ":", u.get("group") or "none")
        t.add_row("Users", ":", str(len(db["users"])))
        t.add_row("Status", ":", "● ONLINE")
        console.print(Panel(t, title="[bold bright_green]INFORMATION[/]", border_style="green", box=box.DOUBLE))
    console.print(Align.center(Text("Ketik /help untuk melihat command", style="grey70")))
    console.print()

def register():
    console.print(Panel("[bold bright_green]NEXORA — CREATE ACCOUNT[/]", border_style="green"))
    username = Prompt.ask("Username").strip().lower()
    if not username or not username.replace("_", "").isalnum() or len(username) > 20:
        console.print("[red]Username tidak valid. Gunakan huruf, angka, atau underscore (maks. 20).[/]")
        return False
    if username in db["users"]:
        console.print("[red]Username sudah digunakan.[/]")
        return False
    name = Prompt.ask("Nama tampilan", default=username).strip()[:32]
    password = Prompt.ask("Password")
    if len(password) < 6:
        console.print("[red]Password minimal 6 karakter.[/]")
        return False
    salt, digest = hash_password(password)
    first = len(db["users"]) == 0
    db["users"][username] = {
        "name": name, "salt": salt, "password": digest,
        "rank": "member",
        "group": "general", "created": stamp(), "last_login": stamp(),
        "touch": True, "api_key": ""
    }
    db["groups"].setdefault("general", [])
    if username not in db["groups"]["general"]:
        db["groups"]["general"].append(username)
    save()
    console.print("[green]Akun berhasil dibuat.[/]")
    if first:
        console.print("[yellow]Akun pertama otomatis menjadi OWNER.[/]")
    return True

def login():
    global current
    if not db["users"]:
        console.print("[yellow]Belum ada akun. Buat akun pertama terlebih dahulu.[/]")
        if not register():
            return False
    for _ in range(3):
        username = Prompt.ask("Username").strip().lower()
        password = Prompt.ask("Password")
        user = db["users"].get(username)
        if user and verify_password(password, user):
            current = username
            user["last_login"] = stamp()
            save()
            return True
        console.print("[red]Username atau password salah.[/]")
    return False

def help_cmd():
    rows = [
        ("/help", "Menu command"), ("/info", "Informasi NEXORA"),
        ("/whoami", "Informasi akun aktif"), ("/users", "Daftar akun lokal"),
        ("/ranks", "Daftar rank"), ("/access USER RANK", "Ubah rank (owner)"),
        ("/group", "Kelola grup lokal"), ("/chat [pesan]", "Chat grup lokal"),
        ("/msg USER PESAN", "Kirim pesan lokal"), ("/inbox", "Kotak pesan"),
        ("/ignore USER", "Abaikan user"), ("/unignore USER", "Buka abaikan"),
        ("/ping", "Cek koneksi internet"), ("/sysinfo", "Info perangkat"),
        ("/calc EKSPRESI", "Kalkulator aman"), ("/note", "Catatan pribadi"),
        ("/todo", "Daftar tugas"), ("/app", "Daftar paket Termux aman"),
        ("/app install NAMA", "Install paket dari daftar aman"),
        ("/auto-install", "Install paket rekomendasi aman"),
        ("/mytools", "Katalog alat pengembangan"), ("/playmarket", "Katalog paket"),
        ("/setname NAMA", "Ubah nama tampilan"), ("/passwd", "Ganti password"),
        ("/touch", "Aktif/nonaktifkan efek prompt"), ("/mykey", "Atur API key AI"),
        ("/ai PERTANYAAN", "Chat AI (perlu API key)"),
        ("/clear", "Bersihkan layar"), ("/reload", "Muat ulang tampilan"),
        ("/exit", "Keluar dari NEXORA")
    ]
    table = Table(title="LIST COMMAND", box=box.DOUBLE, border_style="green", header_style="bold bright_green")
    table.add_column("COMMAND", style="bold white")
    table.add_column("DESCRIPTION", style="grey70")
    for a, b in rows:
        table.add_row(a, b)
    console.print(table)

def info():
    console.print(Panel(
        f"[bold bright_green]NEXORA TERMINAL {VERSION}[/]\n"
        "Custom local command-line environment\n"
        "Python + Rich • Android / Termux\n"
        "Local accounts, groups, chat, notes and tasks\n"
        "No arbitrary shell command execution",
        title="ABOUT", border_style="green"
    ))

def whoami():
    u = db["users"][current]
    t = Table(box=box.ROUNDED, border_style="green")
    t.add_column("PROPERTY", style="grey70"); t.add_column("VALUE", style="bright_green")
    for k, v in [("Username", current), ("Display name", u["name"]), ("Rank", u["rank"]), ("Group", u.get("group") or "none"), ("Created", u["created"]), ("Last login", u["last_login"])]:
        t.add_row(k, str(v))
    console.print(t)

def users():
    t = Table(title="REGISTERED LOCAL USERS", box=box.DOUBLE, border_style="green")
    t.add_column("USERNAME", style="bright_green"); t.add_column("NAME")
    t.add_column("RANK", style="yellow"); t.add_column("GROUP")
    for name, u in db["users"].items():
        t.add_row(name, u["name"], u["rank"], u.get("group") or "none")
    console.print(t)

def ranks():
    console.print(Panel(
        "[bold yellow]OWNER[/] — full local administration\n"
        "[bright_cyan]ADMIN[/] — group and moderation tools\n"
        "[bright_green]MEMBER[/] — normal commands",
        title="RANK SYSTEM", border_style="green"
    ))

def access(args):
    if not is_owner():
        console.print("[red]Hanya owner yang dapat mengubah rank.[/]"); return
    if len(args) != 2 or args[0] not in db["users"] or args[1] not in ("admin", "member"):
        console.print("[yellow]Format: /access USER admin|member[/]"); return
    if args[0] == current:
        console.print("[red]Rank owner tidak dapat diubah sendiri.[/]"); return
    db["users"][args[0]]["rank"] = args[1]
    save(); console.print("[green]Rank diperbarui.[/]")

def group(args):
    if not args or args[0] == "list":
        t = Table(title="LOCAL GROUPS", box=box.ROUNDED, border_style="green")
        t.add_column("GROUP"); t.add_column("MEMBERS")
        for g, members in db["groups"].items():
            t.add_row(g, ", ".join(members))
        console.print(t); return
    action = args[0].lower()
    if action == "create" and len(args) >= 2:
        name = args[1].lower()
        if not name.isalnum() or len(name) > 20:
            console.print("[red]Nama grup tidak valid.[/]"); return
        if name in db["groups"]:
            console.print("[red]Grup sudah ada.[/]"); return
        db["groups"][name] = [current]
        db["users"][current]["group"] = name
        save(); console.print(f"[green]Grup {name} dibuat.[/]")
    elif action == "join" and len(args) == 2:
        name = args[1].lower()
        if name not in db["groups"]:
            console.print("[red]Grup tidak ditemukan.[/]"); return
        old = db["users"][current].get("group")
        if old in db["groups"] and current in db["groups"][old]:
            db["groups"][old].remove(current)
        db["groups"][name].append(current)
        db["users"][current]["group"] = name
        save(); console.print(f"[green]Bergabung ke {name}.[/]")
    elif action == "leave":
        old = db["users"][current].get("group")
        if old in db["groups"] and current in db["groups"][old]:
            db["groups"][old].remove(current)
        db["users"][current]["group"] = None
        save(); console.print("[green]Keluar dari grup.[/]")
    else:
        console.print("[yellow]Gunakan /group list|create NAMA|join NAMA|leave[/]")

def ignored(sender):
    return sender in db.get("ignored", {}).get(current, [])

def chat(args):
    u = db["users"][current]
    g = u.get("group")
    if not g:
        console.print("[yellow]Kamu belum bergabung ke grup. Gunakan /group join general[/]"); return
    if args:
        message = " ".join(args)[:500]
        db["messages"].append({"type":"group", "group":g, "from":current, "text":message, "time":stamp()})
        save()
        console.print("[green]Pesan dikirim ke grup lokal.[/]")
    else:
        t = Table(title=f"CHAT — {g}", box=box.ROUNDED, border_style="green")
        t.add_column("TIME", style="grey70"); t.add_column("USER", style="bright_green"); t.add_column("MESSAGE")
        for m in db["messages"][-100:]:
            if m["type"] == "group" and m["group"] == g and not ignored(m["from"]):
                t.add_row(m["time"], m["from"], m["text"])
        console.print(t)

def send_msg(args):
    if len(args) < 2:
        console.print("[yellow]Format: /msg USER PESAN[/]"); return
    target = args[0].lower()
    if target not in db["users"]:
        console.print("[red]User tidak ditemukan.[/]"); return
    if target == current:
        console.print("[yellow]Tidak perlu mengirim pesan ke diri sendiri.[/]"); return
    db["messages"].append({"type":"private", "to":target, "from":current, "text":" ".join(args[1:])[:500], "time":stamp()})
    save(); console.print("[green]Pesan lokal terkirim.[/]")

def inbox():
    t = Table(title="INBOX", box=box.ROUNDED, border_style="green")
    t.add_column("TIME", style="grey70"); t.add_column("FROM", style="bright_green"); t.add_column("MESSAGE")
    for m in db["messages"][-200:]:
        if m["type"] == "private" and m["to"] == current and not ignored(m["from"]):
            t.add_row(m["time"], m["from"], m["text"])
    console.print(t)

def ignore(args, undo=False):
    if len(args) != 1 or args[0] not in db["users"]:
        console.print("[yellow]Format: /ignore USER atau /unignore USER[/]"); return
    target = args[0]
    db.setdefault("ignored", {}).setdefault(current, [])
    items = db["ignored"][current]
    if undo:
        if target in items: items.remove(target)
        console.print("[green]User tidak lagi diabaikan.[/]")
    else:
        if target != current and target not in items: items.append(target)
        console.print("[green]User diabaikan pada tampilan chat/inbox.[/]")
    save()

def sysinfo():
    t = Table(title="SYSTEM INFORMATION", box=box.DOUBLE, border_style="green")
    t.add_column("ITEM", style="grey70"); t.add_column("VALUE", style="bright_green")
    for k, v in [("OS", platform.system()), ("Release", platform.release()), ("Machine", platform.machine()), ("Python", platform.python_version()), ("Architecture", platform.architecture()[0]), ("Home", str(Path.home()))]:
        t.add_row(k, str(v))
    console.print(t)

def ping():
    console.print("[yellow]Memeriksa koneksi...[/]")
    import time
    try:
        start = time.time()
        socket.create_connection(("1.1.1.1", 443), timeout=5).close()
        console.print(f"[bold bright_green]● ONLINE[/]  {(time.time()-start)*1000:.0f} ms")
    except OSError:
        console.print("[bold red]● OFFLINE / CONNECTION FAILED[/]")

def safe_calc(expression):
    ops = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul, ast.Div:operator.truediv, ast.FloorDiv:operator.floordiv, ast.Mod:operator.mod, ast.Pow:operator.pow, ast.USub:operator.neg, ast.UAdd:operator.pos}
    if len(expression) > 100: raise ValueError("Ekspresi terlalu panjang")
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int,float): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            if isinstance(n.op, ast.Pow) and (not isinstance(n.right, ast.Constant) or abs(n.right.value) > 10): raise ValueError("Pangkat terlalu besar")
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in ops: return ops[type(n.op)](ev(n.operand))
        raise ValueError("Ekspresi tidak didukung")
    return ev(ast.parse(expression, mode="eval"))

def calc(args):
    try:
        result = safe_calc(" ".join(args))
        console.print(Panel(f"[white]{' '.join(args)}[/]\n[bold bright_green]= {result}[/]", title="CALCULATOR", border_style="green"))
    except Exception as e: console.print(f"[red]Error: {e}[/]")

def notes(args):
    u = db["users"][current]; u.setdefault("notes", [])
    if not args or args[0] == "list":
        t = Table(title="MY NOTES", box=box.ROUNDED, border_style="green")
        t.add_column("NO"); t.add_column("NOTE")
        for i, n in enumerate(u["notes"], 1): t.add_row(str(i), n)
        console.print(t); return
    if args[0] == "add" and len(args) > 1:
        u["notes"].append(" ".join(args[1:])[:500]); save(); console.print("[green]Catatan disimpan.[/]")
    elif args[0] == "delete" and len(args) == 2:
        try: u["notes"].pop(int(args[1])-1); save(); console.print("[green]Catatan dihapus.[/]")
        except Exception: console.print("[red]Nomor tidak valid.[/]")
    else: console.print("[yellow]/note add TEKS | /note list | /note delete NOMOR[/]")

def todos(args):
    u = db["users"][current]; u.setdefault("todos", [])
    if not args or args[0] == "list":
        t = Table(title="MY TODO", box=box.ROUNDED, border_style="green")
        t.add_column("NO"); t.add_column("TASK"); t.add_column("STATUS")
        for i, x in enumerate(u["todos"], 1):
            t.add_row(str(i), x["text"], "[green]DONE[/]" if x["done"] else "[yellow]PENDING[/]")
        console.print(t); return
    if args[0] == "add" and len(args) > 1:
        u["todos"].append({"text":" ".join(args[1:])[:200], "done":False}); save(); console.print("[green]Task ditambahkan.[/]")
    elif args[0] == "done" and len(args) == 2:
        try: u["todos"][int(args[1])-1]["done"] = True; save(); console.print("[green]Task selesai.[/]")
        except Exception: console.print("[red]Nomor tidak valid.[/]")
    elif args[0] == "delete" and len(args) == 2:
        try: u["todos"].pop(int(args[1])-1); save(); console.print("[green]Task dihapus.[/]")
        except Exception: console.print("[red]Nomor tidak valid.[/]")
    else: console.print("[yellow]/todo add TEKS | /todo list | /todo done NOMOR | /todo delete NOMOR[/]")

def app_catalog():
    t = Table(title="TERMUX PACKAGE CATALOG — SAFE DEV UTILITIES", box=box.DOUBLE, border_style="green")
    t.add_column("PACKAGE", style="bright_green"); t.add_column("DESCRIPTION")
    for p, d in SAFE_PACKAGES.items(): t.add_row(p, d)
    console.print(t)
    console.print("[grey70]Install: /app install NAMA. Paket di luar daftar ini tidak dijalankan.[/]")

def install_pkg(name):
    if name not in SAFE_PACKAGES:
        console.print("[red]Paket tidak ada di daftar aman NEXORA.[/]"); return
    if not Confirm.ask(f"Install paket {name} menggunakan pkg?"):
        return
    import subprocess
    console.print(f"[yellow]Menjalankan pkg install {name}...[/]")
    result = subprocess.run(["pkg", "install", name, "-y"])
    console.print("[green]Selesai.[/]" if result.returncode == 0 else "[red]Instalasi gagal. Periksa koneksi/repository Termux.[/]")

def mytools():
    t = Table(title="DEVELOPER TOOLBOX", box=box.ROUNDED, border_style="green")
    t.add_column("TOOL", style="bright_green"); t.add_column("PURPOSE")
    for a,b in SAFE_DEV_TOOLS: t.add_row(a,b)
    console.print(t)
    console.print("[grey70]Gunakan /app install NAMA untuk memasang paket yang tersedia.[/]")

def playmarket():
    console.print(Panel(
        "[bold bright_green]NEXORA PACKAGE MARKET[/]\n"
        "Katalog lokal utilitas pemrograman Termux.\n"
        "Tidak mengunduh APK atau tools keamanan dari sumber tidak dikenal.\n\n"
        "Gunakan /app untuk melihat katalog dan /app install NAMA untuk memasang.",
        border_style="green"
    ))

def setname(args):
    if not args: console.print("[yellow]Format: /setname NAMA[/]"); return
    db["users"][current]["name"] = " ".join(args)[:32]
    save(); console.print("[green]Nama tampilan diperbarui.[/]")

def passwd():
    old = Prompt.ask("Password lama")
    if not verify_password(old, db["users"][current]):
        console.print("[red]Password lama salah.[/]"); return
    new = Prompt.ask("Password baru")
    if len(new) < 6:
        console.print("[red]Minimal 6 karakter.[/]"); return
    salt, digest = hash_password(new)
    db["users"][current]["salt"] = salt
    db["users"][current]["password"] = digest
    save(); console.print("[green]Password berhasil diganti.[/]")

def touch():
    u = db["users"][current]
    u["touch"] = not u.get("touch", True)
    save()
    console.print("[green]Prompt effects: " + ("ON" if u["touch"] else "OFF") + "[/]")

def mykey(args):
    u = db["users"][current]
    if not args:
        console.print("[yellow]/mykey set | /mykey show | /mykey delete[/]")
    elif args[0] == "set":
        key = Prompt.ask("Tempel API key Groq").strip()
        if not key:
            console.print("[red]API key kosong.[/]")
            return
        u["api_key"] = key
        save()
        console.print("[green]API key berhasil disimpan.[/]")
    elif args[0] == "show":
        console.print("[grey70]API key:[/] " + ("*" * 8 + u["api_key"][-4:] if u.get("api_key") else "[yellow]Belum diatur[/]"))
    elif args[0] == "delete":
        u["api_key"] = ""
        save()
        console.print("[green]API key dihapus.[/]")


def ai(args):
    key = db["users"][current].get("api_key", "")
    if not key:
        console.print("[yellow]Atur API key terlebih dahulu: /mykey set API_KEY[/]"); return
    if not args:
        console.print("[yellow]Format: /ai tulis pertanyaan[/]"); return
    base = db["settings"].get("api_base", "https://api.openai.com/v1").rstrip("/")
    model = db["settings"].get("model", "gpt-4o-mini")
    payload = json.dumps({"model":model, "messages":[{"role":"user","content":" ".join(args)}]}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=payload, headers={"Authorization":"Bearer "+key, "Content-Type":"application/json", "User-Agent":"NEXORA-Terminal/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            result = json.loads(response.read().decode())
        answer = result["choices"][0]["message"]["content"]
        console.print(Panel(answer, title=f"AI — {model}", border_style="green"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        console.print(f"[red]API error: HTTP {e.code}[/]")
        console.print(detail)
    except Exception as e:
        console.print(f"[red]Gagal menghubungi AI: {e}[/]")

def execute(raw):
    parts = raw.strip().split()
    if not parts: return
    cmd, args = parts[0].lower(), parts[1:]
    actions = {
        "/help": lambda: help_cmd(), "/info": info, "/whoami": whoami,
        "/users": users, "/ranks": ranks, "/access": lambda: access(args),
        "/group": lambda: group(args), "/chat": lambda: chat(args),
        "/msg": lambda: send_msg(args), "/inbox": inbox,
        "/ignore": lambda: ignore(args), "/unignore": lambda: ignore(args, True),
        "/ping": ping, "/sysinfo": sysinfo, "/calc": lambda: calc(args),
        "/note": lambda: notes(args), "/todo": lambda: todos(args),
        "/app": lambda: install_pkg(args[1]) if len(args)==2 and args[0]=="install" else app_catalog(),
        "/mytools": mytools, "/playmarket": playmarket,
        "/setname": lambda: setname(args), "/passwd": passwd,
        "/touch": touch, "/mykey": lambda: mykey(args),
        "/ai": lambda: ai(args), "/clear": lambda: console.clear(),
        "/reload": banner
    }
    if cmd == "/exit":
        console.print("[bright_green]Session NEXORA ditutup.[/]"); raise SystemExit
    if cmd == "/auto-install":
        for p in ("python", "git", "nano", "figlet"):
            install_pkg(p)
        return
    if cmd in actions:
        actions[cmd]()
    else:
        console.print(f"[red]Command tidak dikenal: {cmd}[/] [grey70]Ketik /help[/]")

def main():
    global current
    console.clear()
    console.print(Panel("[bold bright_green]N E X O R A   T E R M I N A L[/]\n[grey70]Secure local CLI environment[/]", border_style="green"))
    while True:
        console.print("\n[bright_green]1[/] Login    [bright_green]2[/] Register    [bright_green]3[/] Exit")
        choice = Prompt.ask("Pilih", choices=["1","2","3"], default="1")
        if choice == "3": return
        if choice == "2":
            register()
            continue
        if login():
            break
    banner()
    while True:
        try:
            u = db["users"][current]
            prompt = f"[bold bright_green][{u['name']}@nexora]~ $ [/]" if u.get("touch", True) else "[green]$ [/]"
            raw = console.input(prompt)
            execute(raw)
        except KeyboardInterrupt:
            console.print("\n[yellow]Gunakan /exit untuk keluar.[/]")
        except EOFError:
            return

if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
