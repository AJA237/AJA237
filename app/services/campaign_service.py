import json
import logging
import asyncio
from datetime import datetime
from typing import List, Dict, Any

from app.core.config import get_db, Settings
from app.services.notification_service1 import NotificationService

logger = logging.getLogger(__name__)

class DripNotificationService:
    def __init__(self):
        self.db = get_db()
        self.notification_service = NotificationService()

        # Batch settings
        self.BATCH_SIZE = 500

        # Cache for the JSON content
        self._campaign_content: Dict[str, List[str]] | None = None

    def _load_campaign_content(self) -> Dict[str, List[str]]:
        """Loads the campaign content from the JSON file."""
        try:
            with open(Settings.CAMPAIGN_CONTENT_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.critical(f"Failed to load campaign content: {e}")
            return {}

    def get_campaign_content(self, *, force_reload: bool = False) -> Dict[str, List[str]]:
        """Returns cached campaign content, loading it if necessary."""
        if self._campaign_content is None or force_reload:
            self._campaign_content = self._load_campaign_content()
        return self._campaign_content

    async def run_campaign(self):
        """
        Executes the Strictly Sequential 52 Week Campaign.

        Logic:
        1. Iterates through all users.
        2. Determines the exact next message for each user based on their last received message.
        3. Groups users into batches to send notifications efficiently.
        4. Updates the database with the new position.
        """
        logger.info("Starting Batched Sequential 52 Week Campaign...")

        content = self.get_campaign_content()
        if not content:
            logger.error("Campaign content is empty. Aborting.")
            return

        users_ref = self.db.collection("users")
        batch_data: List[Dict[str, Any]] = []
        total_processed = 0

        # Stream all users
        async for doc in users_ref.stream():
            user_data = doc.to_dict()
            token = user_data.get("device", {}).get("fcm_token")

            # Skip if no token
            if not token:
                continue

            # --- 1. GET CURRENT STATE ---
            drip_info = user_data.get("week_notifs", {})
            last_week = drip_info.get("last_sent_week", 0)
            last_index = drip_info.get("last_sent_index", -1)

            # --- 2. CALCULATE NEXT STEP (SEQUENTIAL) ---
            # Logic:
            # - New User (0) -> Week 1, Index 0
            # - Saw Index 0 -> Same Week, Index 1
            # - Saw Index 1 -> Next Week, Index 0

            if last_week == 0:
                target_week = 1
                target_index = 0
            elif last_index == 0:
                target_week = last_week
                target_index = 1
            else:
                # last_index was 1 (or -1/invalid), move to next week
                target_week = last_week + 1
                target_index = 0

            # --- 3. CHECK VALIDITY ---
            # Ensure the target week exists in our content file
            if str(target_week) not in content:
                continue

            # Get the message text
            try:
                msg_text = content[str(target_week)][target_index]
            except (KeyError, IndexError):
                logger.warning(f"Content missing for Week {target_week} Index {target_index}")
                continue

            # --- 4. ADD TO BATCH ---
            batch_data.append({
                "user_id": doc.id,
                "doc_ref": doc.reference,
                "token": token,
                "target_week": target_week,
                "target_index": target_index,
                "msg_text": msg_text
            })

            # --- 5. PROCESS IF BATCH IS FULL ---
            if len(batch_data) >= self.BATCH_SIZE:
                await self._process_batch(batch_data)
                total_processed += len(batch_data)
                batch_data = [] # Reset batch

        # --- 6. PROCESS REMAINING USERS ---
        if batch_data:
            await self._process_batch(batch_data)
            total_processed += len(batch_data)

        logger.info(f"Campaign complete. Processed {total_processed} users.")

    async def _process_batch(self, batch_data: List[Dict[str, Any]]):
        """
        Helper to sort users by message content and send/update in bulk.
        """
        # 1. Group users by the specific message text they need.
        # This optimizes sending: if 50 people need "Tip #1", we send 1 request to FCM.
        groups: Dict[str, List[str]] = {}

        for item in batch_data:
            text = item["msg_text"]
            if text not in groups:
                groups[text] = []
            groups[text].append(item["user_id"])

        # 2. Send Notifications
        for msg_text, user_ids in groups.items():
            try:
                await self.notification_service.send_intelligent_notification(
                    sender_id="system",
                    user_ids=user_ids,
                    title="Alertz Safety Tip",
                    body=msg_text,
                    notification_type="app"
                )
            except Exception as e:
                logger.error(f"Error sending batch for message '{msg_text[:20]}...': {e}")

        # 3. Update Database (Parallel Execution)
        # Create a list of update tasks to run concurrently
        update_tasks = []
        for item in batch_data:
            task = item["doc_ref"].update({
                "week_notifs.last_sent_week": item["target_week"],
                "week_notifs.last_sent_index": item["target_index"],
                "week_notifs.last_sent_at": datetime.utcnow()
            })
            update_tasks.append(task)

        if update_tasks:
            try:
                await asyncio.gather(*update_tasks)
            except Exception as e:
                logger.error(f"Error updating database batch: {e}")
