import asyncio, os, sys
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.types import DocumentAttributeVideo
load_dotenv("/opt/telegram-api-engine/.env")
async def main():
    c = TelegramClient(StringSession(os.environ["SESSION_STRING"]), int(os.environ["TELEGRAM_API_ID"]), os.environ["TELEGRAM_API_HASH"])
    await c.connect()
    m = await c.send_file("me", sys.argv[1], video_note=True,
                          attributes=[DocumentAttributeVideo(duration=int(float(sys.argv[2])), w=640, h=640, round_message=True)])
    print("sent", m.id, "video_note:", bool(m.video_note))
    await c.disconnect()
asyncio.run(main())
