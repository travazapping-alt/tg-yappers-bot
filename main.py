import os
import re
import asyncio
import base64
from telethon import TelegramClient, events
from telethon.sessions import StringSession
import yt_dlp

API_ID = 37632730
API_HASH = "80f130fb215b4e36a44dd6e615f903aa"
_fallback_session = "".join(
    "1BJWap1wBu8YXLbzG5tN3bB2_M0lBYmvbgL0bo4XKo3r-xkIBjaZ0rSxWNVfiSoVblPoealmKpjSdSD6JeHxe-eEGqqmgkVSabuWs0hbqn520wf3VZmD_mzM5Neky3KArG-CfaltNP-fbz4DgmmConTBpqr7A_HS_uxMYD9MHGKCn0arXHV2ZS6-cc6ZVJjcbCwz_S5r8JF_nji6LRRc7dK4uMUn_kQXJ2Me6I1w848zfPJEzrP4BpflgMBQ_52JySBU2Zqdjk4cf5EWNmLBpMQNTvtazZ0LBbXAvZp7LpF3z-3-G1Ew5LBaI4I6tjS_fXfRTpRSsbNZ43dBAVuH8Xmwux4F8No=".split()
)
TARGET_GC_NAME = os.environ.get("TARGET_GC_NAME", "Yappers")


def normalize_session_string(raw: str) -> str:
    cleaned = "".join((raw or "").split()).rstrip("=")
    if not cleaned:
        return ""
    for pad_len in range(4):
        candidate = cleaned + ("=" * pad_len)
        try:
            base64.urlsafe_b64decode(candidate.encode("ascii"))
            return candidate
        except Exception:
            continue
    return ""


def build_session() -> StringSession:
    env_val = os.environ.get("SESSION_STRING", "")
    for source_str in (env_val, _fallback_session):
        norm = normalize_session_string(source_str)
        if norm:
            try:
                return StringSession(norm)
            except Exception:
                continue
    print("Warning: Valid SESSION_STRING nahi mili; Render env mein SESSION_STRING set karein.")
    return StringSession()


client = TelegramClient(build_session(), API_ID, API_HASH)

YT_REGEX = re.compile(
    r"(https?://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)[^\s]+)"
)


async def get_yappers_chat():
    async for dialog in client.iter_dialogs():
        if (
            dialog.is_group
            and dialog.name
            and dialog.name.strip().lower() == TARGET_GC_NAME.strip().lower()
        ):
            return dialog
    return None


def download_audio(yt_url: str, output_path: str = "stream_audio.mp3") -> str:
    if os.path.exists(output_path):
        os.remove(output_path)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": "stream_audio.%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.extract_info(yt_url, download=True)

    return output_path


@client.on(events.NewMessage(outgoing=True, pattern=r"^/attack\s+(.+)"))
async def attack_handler(event):
    if not event.is_reply:
        await event.edit("Kisi ke message ko slide (reply) karke command bhejein!")
        return

    raw_text = event.pattern_match.group(1)
    if ":" not in raw_text:
        await event.edit("Sahi format: /attack message : count")
        return

    msg_to_send, count_str = raw_text.rsplit(":", 1)
    msg_to_send = msg_to_send.strip()
    count_str = count_str.strip()

    if not count_str.isdigit():
        await event.edit("Count ek number hona chahiye!")
        return

    count = int(count_str)
    reply_msg_id = event.reply_to_msg_id

    await event.delete()

    for _ in range(count):
        await client.send_message(
            entity=event.chat_id,
            message=msg_to_send,
            reply_to=reply_msg_id,
        )
        await asyncio.sleep(0.5)


@client.on(events.NewMessage(incoming=False, outgoing=True, chats="me"))
async def saved_yt_handler(event):
    match = YT_REGEX.search(event.raw_text or "")
    if not match:
        return

    yt_url = match.group(1)
    print(f"Saved Messages mein YouTube link mila: {yt_url}")

    target_gc = await get_yappers_chat()
    if not target_gc:
        print(f"'{TARGET_GC_NAME}' naam ka group nahi mila.")
        return

    print(f"Target GC mil gaya: {target_gc.name} (ID: {target_gc.id})")

    try:
        audio_file = await asyncio.to_thread(download_audio, yt_url)
        print(f"Audio ready hai: {audio_file}")

        # Yahan voice chat call join karke audio_file stream karne ka call add hoga
    except Exception as e:
        print(f"Audio process karne mein error aaya: {e}")


async def main():
    await client.start()
    print("Main userbot active hai...")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
