import asyncio
import time
from typing import Dict, List, Optional, Union, Any
from pyrogram import Client
from pyrogram.errors import (
    FloodWait,
    RPCError,
    MessageNotModified,
    MessageIdInvalid,
    ChatAdminRequired,
    ChatWriteForbidden,
    PeerIdInvalid
)
from pyrogram.types import Message
from bot.services.replace_engine import ReplaceEngine
from bot.utils.helpers import render_progress_bar, format_time
from bot.utils.logger import logger

class BatchJob:
    def __init__(
        self,
        job_id: str,
        user_id: int,
        chat_id: Union[int, str],
        start_id: int,
        end_id: int,
        targets: List[str],
        replacement: str,
        status_chat_id: int,
        status_message_id: int,
        current_id: Optional[int] = None
    ):
        self.job_id = job_id
        self.user_id = user_id
        self.chat_id = chat_id
        self.start_id = start_id
        self.end_id = end_id
        self.current_id = current_id if current_id is not None else start_id
        self.targets = targets
        self.replacement = replacement
        self.status_chat_id = status_chat_id
        self.status_message_id = status_message_id

        self.processed = 0
        self.edited = 0
        self.skipped = 0
        self.failed = 0

        self.is_cancelled = False
        self.start_time: float = 0.0
        self.last_update_time: float = 0.0

class BatchProcessor:
    def __init__(self, db_client: Any):
        self.db = db_client
        self.active_jobs: Dict[int, BatchJob] = {}  # user_id -> BatchJob

    def is_running(self, user_id: int) -> bool:
        return user_id in self.active_jobs and not self.active_jobs[user_id].is_cancelled

    def cancel_job(self, user_id: int) -> bool:
        if user_id in self.active_jobs:
            self.active_jobs[user_id].is_cancelled = True
            logger.info(f"Cancellation requested for job of user {user_id}")
            return True
        return False

    async def run_batch(self, client: Client, job: BatchJob):
        user_id = job.user_id
        self.active_jobs[user_id] = job
        job.start_time = time.time()
        job.last_update_time = time.time()

        total_messages = abs(job.end_id - job.start_id) + 1
        step = 1 if job.end_id >= job.start_id else -1
        current = job.current_id

        logger.info(
            f"Starting batch job {job.job_id} for user {user_id} on chat {job.chat_id} "
            f"range {job.start_id}->{job.end_id} (total {total_messages})"
        )

        try:
            while True:
                if job.is_cancelled:
                    logger.info(f"Batch job {job.job_id} was cancelled.")
                    await self._send_status_update(client, job, total_messages, cancelled=True)
                    break

                # Stop condition
                if (step == 1 and current > job.end_id) or (step == -1 and current < job.end_id):
                    break

                job.current_id = current

                # Process single message
                await self._process_single_message(client, job, current)

                job.processed += 1
                current += step

                # Periodically update progress status on Telegram
                now = time.time()
                if now - job.last_update_time >= 3.0 or job.processed == total_messages:
                    job.last_update_time = now
                    await self._send_status_update(client, job, total_messages)
                    await self.db.save_resume_state(user_id, {
                        "job_id": job.job_id,
                        "chat_id": job.chat_id,
                        "start_id": job.start_id,
                        "end_id": job.end_id,
                        "current_id": current,
                        "targets": job.targets,
                        "replacement": job.replacement,
                        "processed": job.processed,
                        "edited": job.edited,
                        "skipped": job.skipped,
                        "failed": job.failed
                    })

            # Batch Finished
            if not job.is_cancelled:
                elapsed = time.time() - job.start_time
                avg_speed = round(job.processed / elapsed if elapsed > 0 else 0, 1)

                completion_text = (
                    "<b>✅ Batch Completed Successfully</b>\n\n"
                    f"<b>Range:</b> {job.start_id} → {job.end_id}\n"
                    f"<b>Processed:</b> {job.processed}\n"
                    f"<b>Edited:</b> {job.edited}\n"
                    f"<b>Skipped:</b> {job.skipped}\n"
                    f"<b>Failed:</b> {job.failed}\n"
                    f"<b>Elapsed:</b> {format_time(elapsed)}\n"
                    f"<b>Average Speed:</b> {avg_speed} edits/sec"
                )
                try:
                    await client.edit_message_text(
                        job.status_chat_id,
                        job.status_message_id,
                        completion_text
                    )
                except Exception as e:
                    logger.error(f"Error sending final completion report: {e}")

                # Save history and clear resume state
                await self.db.record_batch_history({
                    "job_id": job.job_id,
                    "user_id": user_id,
                    "chat_id": job.chat_id,
                    "start_id": job.start_id,
                    "end_id": job.end_id,
                    "processed": job.processed,
                    "edited": job.edited,
                    "skipped": job.skipped,
                    "failed": job.failed,
                    "elapsed": elapsed,
                    "created_at": time.time()
                })
                await self.db.delete_resume_state(user_id)

        finally:
            self.active_jobs.pop(user_id, None)

    async def _process_single_message(self, client: Client, job: BatchJob, msg_id: int):
        retries = 3
        while retries > 0:
            if job.is_cancelled:
                return

            try:
                message: Message = await client.get_messages(job.chat_id, msg_id)
                if not message or message.empty:
                    job.skipped += 1
                    return

                # Check if message has caption or text
                text_content = message.caption or message.text
                if not text_content:
                    job.skipped += 1
                    return

                # Process replacement
                has_changed, new_text, new_entities = ReplaceEngine.process_message_caption(
                    message, job.targets, job.replacement
                )

                if not has_changed:
                    job.skipped += 1
                    return

                # Apply edit based on media type or text
                if message.caption is not None:
                    await client.edit_message_caption(
                        chat_id=job.chat_id,
                        message_id=msg_id,
                        caption=new_text,
                        caption_entities=new_entities
                    )
                else:
                    await client.edit_message_text(
                        chat_id=job.chat_id,
                        message_id=msg_id,
                        text=new_text,
                        entities=new_entities,
                        disable_web_page_preview=True
                    )

                job.edited += 1
                await asyncio.sleep(0.1)  # small safety delay
                return

            except FloodWait as e:
                logger.warning(f"FloodWait of {e.value}s encountered for msg_id {msg_id}. Sleeping...")
                await asyncio.sleep(e.value + 1)
                retries -= 1

            except MessageNotModified:
                job.skipped += 1
                return

            except (MessageIdInvalid, PeerIdInvalid, ChatAdminRequired, ChatWriteForbidden) as e:
                logger.error(f"Telegram API permission or message invalid error on msg_id {msg_id}: {e}")
                job.failed += 1
                return

            except RPCError as e:
                logger.error(f"Pyrogram RPCError on msg {msg_id}: {e}")
                retries -= 1
                await asyncio.sleep(1.0)

            except Exception as e:
                logger.error(f"Unexpected error processing msg {msg_id}: {e}")
                job.failed += 1
                return

        job.failed += 1

    async def _send_status_update(self, client: Client, job: BatchJob, total: int, cancelled: bool = False):
        bar = render_progress_bar(job.processed, total, length=12)
        elapsed = max(time.time() - job.start_time, 0.001)
        speed = round(job.processed / elapsed, 1) if elapsed > 0 else 0.0
        remaining = max(total - job.processed, 0)
        eta = remaining / speed if speed > 0 else 0

        header = "<b>❌ Batch Processing Cancelled</b>\n\n" if cancelled else "<b>🔄 Replacing Captions in Progress...</b>\n\n"

        status_text = (
            f"{header}"
            f"<code>{bar}</code>\n\n"
            f"<b>Processed:</b> {job.processed} / {total}\n"
            f"<b>Edited:</b> {job.edited}\n"
            f"<b>Skipped:</b> {job.skipped}\n"
            f"<b>Failed:</b> {job.failed}\n\n"
            f"<b>Speed:</b> {speed} edits/sec\n"
            f"<b>Elapsed:</b> {format_time(elapsed)}\n"
            f"<b>ETA:</b> {format_time(eta)}"
        )

        try:
            await client.edit_message_text(
                job.status_chat_id,
                job.status_message_id,
                status_text
            )
        except MessageNotModified:
            pass
        except Exception as e:
            logger.debug(f"Failed to update progress status message: {e}")
