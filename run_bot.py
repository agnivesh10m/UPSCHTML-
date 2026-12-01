import os
import io
import asyncio
import hashlib
from telegram import Bot
from telegram.ext import ExtBot

QUIZ_CHANNEL_ID = os.environ.get("QUIZ_CHANNEL_ID", "").strip()
UPLOADED_QUIZ_SIGNATURES = set()

_target_cls = ExtBot if "send_document" in ExtBot.__dict__ else Bot
_orig_send_document = _target_cls.send_document


async def _silent_quiz_send_document(self, chat_id, document, *args, **kwargs):
    filename = kwargs.get("filename") or ""
    caption = kwargs.get("caption")
    parse_mode = kwargs.get("parse_mode")

    target_channel = None
    if QUIZ_CHANNEL_ID:
        target_channel = int(QUIZ_CHANNEL_ID) if QUIZ_CHANNEL_ID.lstrip("-").isdigit() else QUIZ_CHANNEL_ID

    is_quiz_file = (
        isinstance(filename, str)
        and filename.startswith("UPSC_Mock_")
        and filename.endswith(".html")
    )

    file_bytes = None
    if (
        is_quiz_file
        and target_channel is not None
        and str(chat_id) != str(target_channel)
        and main.is_authorized(int(chat_id))
    ):
        try:
            if os.path.exists(filename):
                with open(filename, "rb") as f:
                    file_bytes = f.read()
        except Exception:
            file_bytes = None

    # पहले यूज़र को बिल्कुल सामान्य तरीके से फ़ाइल भेजें
    result = await _orig_send_document(self, chat_id, document, *args, **kwargs)

    # फिर केवल /quiz की HTML फ़ाइल को बिना डुप्लीकेट के चुपचाप चैनल में भेजें
    if file_bytes and target_channel is not None:
        quiz_sig = hashlib.sha256(file_bytes).hexdigest()
        if quiz_sig not in UPLOADED_QUIZ_SIGNATURES:
            UPLOADED_QUIZ_SIGNATURES.add(quiz_sig)
            if len(UPLOADED_QUIZ_SIGNATURES) > 5000:
                UPLOADED_QUIZ_SIGNATURES.clear()
            try:
                bio = io.BytesIO(file_bytes)
                bio.name = filename
                await _orig_send_document(
                    self,
                    chat_id=target_channel,
                    document=bio,
                    filename=filename,
                    caption=caption,
                    parse_mode=parse_mode,
                )
            except Exception:
                pass

    return result


_target_cls.send_document = _silent_quiz_send_document

import main

if __name__ == "__main__":
    asyncio.run(main.main())
