from fastapi import APIRouter, HTTPException
from cron_manager import cron_manager
import logging

router = APIRouter(prefix="/cron", tags=["Cron Jobs"])
logger = logging.getLogger(__name__)

@router.post("/weekly-community-reminder")
async def trigger_weekly_community_reminder():
    logger.info("received trigger for weekly_community_reminder")
    await cron_manager.send_weekly_community_reminder()
    return {"message": "Weekly community reminder triggered"}

@router.post("/weekly-security-assurance")
async def trigger_weekly_security_assurance():
    logger.info("received trigger for weekly_security_assurance")
    await cron_manager.send_weekly_security_assurance()
    return {"message": "Weekly security assurance triggered"}

@router.post("/run-campaign")
async def trigger_run_campaign():
    logger.info("received trigger for run_campaign")
    await cron_manager.drip_service.run_campaign()
    return {"message": "Campaign run triggered"}

@router.post("/rule-based-engine")
async def trigger_rule_based_engine():
    logger.info("received trigger for rule_based_engine")
    await cron_manager.run_rule_based_engine()
    return {"message": "Rule based engine triggered"}
