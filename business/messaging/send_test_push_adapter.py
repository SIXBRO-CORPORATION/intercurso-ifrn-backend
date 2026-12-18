from uuid import UUID

from core.business.messaging.send_test_push_port import SendTestPushPort
from core.context import Context
from core.messaging.push_sender_port import PushSenderPort
from core.persistence.messaging.device_token_repository_port import DeviceTokenRepositoryPort
from domain.enums.device_platform import DevicePlatform
from domain.exceptions.business_exception import BusinessException


class SendTestPushAdapter(SendTestPushPort):
    def __init__(self, device_token_repository: DeviceTokenRepositoryPort, push_sender: PushSenderPort):
        self.device_token_repository = device_token_repository
        self.push_sender = push_sender

    async def execute(self, context: Context) -> bool:
        devices = await self.device_token_repository.find_active_by_user(context.get_property("user_id", UUID))
        tokens = [d.token for d in devices if d.platform == DevicePlatform.WEB]
        if not tokens:
            raise BusinessException("Ative os avisos neste navegador antes de mandar um teste")
        result = await self.push_sender.send(tokens, "Aviso de teste", "Os avisos do Intercurso estão funcionando.")
        if not result.success_count:
            raise BusinessException("O teste não foi entregue. Desligue os avisos e ligue de novo")
        return True
