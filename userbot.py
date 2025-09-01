# userbot.py
# ✨ Telegram UserBot Profesional ✨
# Dibuat dengan cinta oleh Alvin ❤️

from telethon import TelegramClient, events
import os
import asyncio
from datetime import datetime
from colorama import Fore, Style, init

# ─── Setup Colorama ───────────────────────────
init(autoreset=True)

# ─── Konfigurasi ──────────────────────────────
API_ID = 24700541
API_HASH = "b67332e45b7196059bf27c3bc36cb5e6"
SESSION_NAME = "userbot"

QR_CODE_DIR = "qr_codes"
BLACKLISTED_GROUPS = []
WATERMARK_TEXT = ""

client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

device_owner_id = None
afk_reason = None

# Pastikan folder QR tersedia
os.makedirs(QR_CODE_DIR, exist_ok=True)


# ─── Fungsi Logging ───────────────────────────
def log_info(msg: str):
    print(f"{Fore.GREEN}[INFO]{Style.RESET_ALL} {msg}")

def log_warning(msg: str):
    print(f"{Fore.YELLOW}[WARN]{Style.RESET_ALL} {msg}")

def log_error(msg: str):
    print(f"{Fore.RED}[ERROR]{Style.RESET_ALL} {msg}")

def log_success(msg: str):
    print(f"{Fore.CYAN}[SUCCESS]{Style.RESET_ALL} {msg}")


# ─── Fungsi Utilitas ──────────────────────────
def append_watermark(msg: str) -> str:
    return f"{msg}\n\n{WATERMARK_TEXT}"

def is_device_owner(sender_id):
    return sender_id == device_owner_id


# ─── Main Start ───────────────────────────────
async def main():
    await client.start()
    log_success("Client Created")

    global device_owner_id

    if not await client.is_user_authorized():
        phone_number = input(f"{Fore.CYAN}[?]{Style.RESET_ALL} Masukkan nomor HP (+62...): ")
        try:
            await client.send_code_request(phone_number)
            log_success("Kode OTP berhasil dikirim!")
        except Exception as e:
            log_error(f"Gagal minta kode OTP: {e}")
            return

        code = input(f"{Fore.CYAN}[?]{Style.RESET_ALL} Masukkan kode OTP: ")
        try:
            await client.sign_in(phone_number, code=code)
            log_success("Berhasil login!")
        except Exception as e:
            log_error(f"Gagal login: {e}")
            return

    log_success("Client Authenticated ✅")

    device_owner = await client.get_me()
    device_owner_id = device_owner.id
    log_info(f"Device Owner: {Fore.MAGENTA}{device_owner.first_name} ({device_owner_id})")


# ─── Event Handlers ──────────────────────────
@client.on(events.NewMessage(pattern='/promote', outgoing=True))
async def promote(event):
    sender = await event.get_sender()
    if not is_device_owner(sender.id):
        await event.respond(append_watermark("❌ Kamu tidak punya akses."))
        log_warning("Unauthorized access attempt blocked.")
        return

    reply_message = await event.get_reply_message()
    if not reply_message:
        await event.respond(append_watermark("❌ Reply ke pesan/gambar untuk promosi."))
        return

    groups = [d for d in await client.get_dialogs() if d.is_group and d.id not in BLACKLISTED_GROUPS]
    total_groups = len(groups)
    sent, failed = 0, 0

    status = await event.respond("📤 Mulai promosi...")

    for idx, dialog in enumerate(groups, start=1):
        try:
            if reply_message.media:
                media_path = await client.download_media(reply_message.media)
                await client.send_file(dialog.id, media_path, caption=append_watermark(reply_message.message))
            else:
                await client.send_message(dialog.id, append_watermark(reply_message.message))

            sent += 1
            progress = (idx / total_groups) * 100
            bar = "█" * int(progress // 5) + "░" * (20 - int(progress // 5))
            await status.edit(f"📢 Promosi: {sent}/{total_groups}\n✅ Sent: {sent} | ❌ Failed: {failed}\n{bar} {progress:.2f}%")
            await asyncio.sleep(1)
        except Exception as e:
            failed += 1
            log_error(f"Gagal kirim ke {dialog.title}: {e}")

    await status.edit(f"✅ Selesai!\nTotal Grup: {total_groups}\nTerkirim: {sent}\nGagal: {failed}")


@client.on(events.NewMessage(pattern='/blacklist', outgoing=True))
async def blacklist_group(event):
    sender = await event.get_sender()
    if not is_device_owner(sender.id):
        await event.respond(append_watermark("❌ Kamu tidak punya akses."))
        return

    group_id = event.chat_id
    if group_id not in BLACKLISTED_GROUPS:
        BLACKLISTED_GROUPS.append(group_id)
        await event.respond(append_watermark("🚫 Grup berhasil di-blacklist."))
    else:
        await event.respond(append_watermark("⚠️ Grup sudah di-blacklist."))


@client.on(events.NewMessage(pattern='/addqr', outgoing=True))
async def add_qr(event):
    sender = await event.get_sender()
    if not is_device_owner(sender.id):
        await event.respond(append_watermark("❌ Kamu tidak punya akses."))
        return

    reply_message = await event.get_reply_message()
    if not reply_message or not reply_message.media:
        await event.respond(append_watermark("❌ Reply ke gambar QR."))
        return

    try:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        file_path = os.path.join(QR_CODE_DIR, f"qr_{timestamp}.jpg")
        await client.download_media(reply_message.media, file_path)
        await event.respond(append_watermark("✅ QR Code disimpan!"))
        log_success(f"QR code disimpan: {file_path}")
    except Exception as e:
        await event.respond(append_watermark("❌ Gagal simpan QR Code."))
        log_error(f"Gagal simpan QR: {e}")


@client.on(events.NewMessage(pattern='/getqr', outgoing=True))
async def get_qr(event):
    qr_files = sorted(os.listdir(QR_CODE_DIR))
    if not qr_files:
        await event.respond(append_watermark("❌ Tidak ada QR Code tersimpan."))
        return

    for qr in qr_files:
        path = os.path.join(QR_CODE_DIR, qr)
        await client.send_file(event.chat_id, path, caption=append_watermark(f"🖼 QR Code: {qr}"))
        await asyncio.sleep(1)


@client.on(events.NewMessage(pattern='/afk', outgoing=True))
async def afk(event):
    global afk_reason
    afk_reason = event.message.message[len('/afk '):].strip() or "AFK"
    await event.respond(append_watermark(f"💤 AFK mode aktif: {afk_reason}"))
    log_info(f"AFK aktif: {afk_reason}")


@client.on(events.NewMessage(incoming=True))
async def handle_incoming(event):
    global afk_reason
    if afk_reason and event.mentioned:
        await event.reply(append_watermark(f"🤖 Lagi AFK. Alasan: {afk_reason}"))


@client.on(events.NewMessage(pattern='/back', outgoing=True))
async def back(event):
    global afk_reason
    afk_reason = None
    await event.respond(append_watermark("👋 AFK mode dimatikan."))
    log_info("AFK mode dimatikan.")


@client.on(events.NewMessage(pattern='/help', outgoing=True))
async def show_help(event):
    help_text = (
        f"{Fore.CYAN}🛠 Command List:{Style.RESET_ALL}\n\n"
        "📢 /promote → Kirim promosi ke semua grup\n"
        "🚫 /blacklist → Blacklist grup\n"
        "🖼 /addqr → Simpan QR Code (reply gambar)\n"
        "📂 /getqr → Ambil semua QR Code\n"
        "💤 /afk <alasan> → Aktifkan AFK mode\n"
        "👋 /back → Matikan AFK mode\n"
        "🏓 /ping → Cek kecepatan respon\n"
        f"\n{WATERMARK_TEXT}"
    )
    await event.respond(help_text)


@client.on(events.NewMessage(pattern='/ping', outgoing=True))
async def ping(event):
    start = datetime.now()
    msg = await event.respond("🏓 Pong...")
    end = datetime.now()
    latency = (end - start).total_seconds() * 1000
    await msg.edit(append_watermark(f"📈 Ping: {latency:.2f} ms"))


# ─── Run Bot ─────────────────────────────────
async def run_bot():
    banner = f"""
{Fore.CYAN}╔══════════════════════════════╗
║     🚀 Alvin UserBot Aktif!   ║
╚══════════════════════════════╝{Style.RESET_ALL}
    """
    print(banner)
    await main()
    log_info("Bot is running...")
    await client.run_until_disconnected()


if __name__ == '__main__':
    client.loop.run_until_complete(run_bot())
