import logging
from app.utils.rule_based_engine import RuleBasedEngine
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timedelta
from app.services.campaign_service import DripNotificationService

from app.services.notification_service1 import NotificationService
from app.core.config import get_db

logger = logging.getLogger(__name__)

class CronManager:
    def __init__(self):
        # Use AsyncIOScheduler instead of BackgroundScheduler
        self.drip_service = DripNotificationService()
        self.scheduler = AsyncIOScheduler()
        self._is_running = False
        logger.info("🔄 CronManager initialized with AsyncIOScheduler")

    async def _initialize_services(self):
        """Initialize services in the current async context"""
        try:
            # These will be created in the same event loop as the cron job
            notification_service = NotificationService()
            db = get_db()
            alerts_collection = db.collection("alerts")
            users_collection = db.collection("users")

            logger.info("✅ Services initialized in cron context")
            return notification_service, alerts_collection, users_collection

        except Exception as e:
            logger.error(f"❌ Failed to initialize services: {e}")
            raise

    async def send_weekly_community_reminder(self):
        """Send weekly community safety reminder - runs in main event loop"""
        try:
            notification_service, alerts_collection, users_collection = await self._initialize_services()
            logger.info("📅 Running weekly community reminder cron job...")

            # Your existing business logic here
            today = datetime.now()
            start_of_week = today - timedelta(days=today.weekday())
            start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)

            all_alerts = await alerts_collection.get()

            user_ids = set()
            total_alerts_this_week = 0

            for alert_doc in all_alerts:
                alert_data = alert_doc.to_dict()
                created_at_str = alert_data.get("created_at", "")

                try:
                    created_at = datetime.strptime(created_at_str, "%B %d, %Y at %I:%M:%S %p")

                    if start_of_week <= created_at <= datetime.now():
                        created_by = alert_data.get("created_by")
                        if created_by:
                            user_ids.add(created_by)
                        total_alerts_this_week += 1

                except ValueError as e:
                    logger.warning(f"⚠️ Could not parse date: {created_at_str} - {e}")
                    continue

            user_ids = list(user_ids)
            logger.info(f"📊 Found {total_alerts_this_week} alerts from {len(user_ids)} unique users this week")

            if not user_ids:
                logger.info("👥 No users found to notify")
                return

            # Send notification
            notification_result = await notification_service.send_multicast_notification(
                sender_id="system",
                user_ids=user_ids,
                title="Thanks for keeping Alertz alive",
                body="Thanks for reporting. Accurate posts help protect everyone.",
                notification_type="app",
                image_url="Your reports help your neighbors stay safe. Keep sharing accurate updates, it truly makes a difference.",
                extra_data={"deeplink": "/notifications"}
            )

            logger.info(f"✅ Weekly community reminder sent: {notification_result['message']}")

        except Exception as e:
            logger.error(f"❌ Error in weekly community reminder: {e}")

    async def send_weekly_security_assurance(self):
        """Send weekly security assurance to ALL users - runs in main event loop"""
        try:
            notification_service, alerts_collection, users_collection = await self._initialize_services()
            logger.info("🛡️ Running weekly security assurance cron job...")

            # Your existing business logic here
            all_users = await users_collection.get()

            if not all_users:
                logger.info("📭 No users found in the system")
                return

            user_ids = []
            users_without_tokens = 0

            for user_doc in all_users:
                user_data = user_doc.to_dict()
                if user_data.get("device").get('fcm_token'):
                    user_ids.append(user_doc.id)
                else:
                    users_without_tokens += 1

            logger.info(f"📊 Found {len(user_ids)} users with tokens, {users_without_tokens} without tokens")

            if not user_ids:
                logger.info("👥 No users with FCM tokens found")
                return

            notification_result = await notification_service.send_multicast_notification(
                sender_id="system",
                user_ids=user_ids,
                title="Your privacy is always protected",
                body="Reminder: Alertz never tracks your location or personal data, your safety stays yours.",
                notification_type="security_reminder",
                image_url="",
                extra_data={
                    "deeplink": "/settings/privacy",
                    "reminder_type": "weekly_security_assurance"
                }
            )

            logger.info(f"✅ Weekly security assurance sent: {notification_result['message']}")

        except Exception as e:
            logger.error(f"❌ Error in weekly security assurance: {e}")

    async def run_rule_based_engine(self):
        """Run the RuleBasedEngine periodically"""
        try:
            logger.info("⚙️ Running scheduled RuleBasedEngine...")

            # Initialize and run engine
            from app.utils.rule_based_engine import RuleBasedEngine
            engine = RuleBasedEngine()   # ✅ No argument needed
            await engine.run()

            logger.info("✅ RuleBasedEngine completed successfully")

        except Exception as e:
            logger.error(f"❌ Error in RuleBasedEngine job: {e}")


    def setup_cron_jobs(self):
        """Setup cron jobs - NOW WE CAN USE ASYNC FUNCTIONS DIRECTLY!"""
        try:
            # Weekly community reminder - Every Monday at 9 AM
            self.scheduler.add_job(
                self.send_weekly_community_reminder,  # Direct async function!
                trigger=CronTrigger(hour=9, minute=0, day_of_week='mon'),
                id="weekly_community_reminder"
            )

            # Weekly security assurance - Every Monday at 10 AM
            self.scheduler.add_job(
                self.send_weekly_security_assurance,  # Direct async function!
                trigger=CronTrigger(hour=10, minute=0, day_of_week='mon'),
                id="weekly_security_assurance"
            )

            # 52 Weeks Notifications Sending
            self.scheduler.add_job(
                self.drip_service.run_campaign,
                trigger=CronTrigger(day_of_week='*', hour="*", minute="*/30", timezone='UTC'),
                id="safety_tip_campaign",
                replace_existing=True,
                misfire_grace_time=3600 # If server is down at 10:00, run if up by 11:00
            )

            # # Frequent community reminder - Every 5 minutes
            # self.scheduler.add_job(
            #     self.send_weekly_community_reminder,  # Direct async function!
            #     trigger=CronTrigger(minute="*/5"),
            #     id="community_reminder_every_5_min"
            # )

            # # Frequent security assurance - Every 7 minutes
            # self.scheduler.add_job(
            #     self.send_weekly_security_assurance,  # Direct async function!
            #     trigger=CronTrigger(minute="*/7"),
            #     id="security_assurance_every_10_min"
            # )
             # Added RuleBasedEngine job - every 2 minutes
            self.scheduler.add_job(
                self.run_rule_based_engine,
                trigger=CronTrigger(minute="*/5"),
                id="rule_based_engine"
            )

            logger.info("✅ Production cron jobs setup successfully")

        except Exception as e:
            logger.error(f"❌ Error setting up cron jobs: {e}")

    async def start(self):
        """Start the cron scheduler - NOW ASYNC!"""
        if self._is_running:
            logger.warning("⚠️ Cron scheduler is already running")
            return

        try:
            self.setup_cron_jobs()
            self.scheduler.start()
            self._is_running = True
            logger.info("🚀 Cron job scheduler started")

            # Log job info
            self._log_scheduled_jobs()

        except Exception as e:
            logger.error(f"❌ Failed to start cron scheduler: {e}")

    def _log_scheduled_jobs(self):
        """Log all scheduled jobs with their next run times"""
        try:
            jobs = self.scheduler.get_jobs()
            logger.info(f"📋 Total scheduled jobs: {len(jobs)}")

            for job in jobs:
                next_run = getattr(job, 'next_run_time', 'Not scheduled yet')
                logger.info(f"   🕐 Job '{job.id}': Next run at {next_run}")

        except Exception as e:
            logger.error(f"❌ Error logging scheduled jobs: {e}")

    def shutdown(self):
        """Shutdown the cron scheduler"""
        if not self._is_running:
            logger.warning("⚠️ Cron scheduler is not running")
            return

        try:
            self.scheduler.shutdown()
            self._is_running = False
            logger.info("🛑 Cron job scheduler stopped")
        except Exception as e:
            logger.error(f"❌ Error shutting down cron scheduler: {e}")

    def is_running(self):
        """Check if cron scheduler is running"""
        return self._is_running

# Global instance
cron_manager = CronManager()
