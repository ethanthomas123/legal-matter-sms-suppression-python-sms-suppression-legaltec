from src.legal_sms import InfraiSmsClient, LegalSmsService, MatterIntake


class RecordingClient(InfraiSmsClient):
    def __init__(self):
        self.sent = []

    def send(self, phone, message):
        self.sent.append((phone, message))
        return {"message_id": "m-1"}


def test_opted_out_matter_is_not_sent():
    client = RecordingClient()
    service = LegalSmsService(client, suppressed=set())
    intake = MatterIntake("matter-7", "Sam", "+15550102")

    decision = service.send_matter_intake(intake, opted_out=True)

    assert decision.allowed is False
    assert decision.reason == "recipient opted out"
    assert client.sent == []


def test_suppressed_matter_is_not_sent():
    client = RecordingClient()
    service = LegalSmsService(client, suppressed={"+15550103"})
    intake = MatterIntake("matter-8", "Lee", "+15550103")

    decision = service.send_matter_intake(intake, opted_out=False)

    assert decision.allowed is False
    assert decision.reason == "recipient is suppressed"
    assert client.sent == []
