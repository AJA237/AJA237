class NotificationService:
    async def send_multicast_notification(self, **kwargs):
        print(f"Mock send_multicast_notification: {kwargs}")
        return {"message": "Success"}

    async def send_intelligent_notification(self, **kwargs):
        print(f"Mock send_intelligent_notification: {kwargs}")
        return {"message": "Success"}
