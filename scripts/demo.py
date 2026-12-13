import os

from src.legal_sms import DeadlineFollowUp, InfraiSmsClient, LegalSmsService


def main() -> None:
    phone = os.environ.get("INFRAI_SMS_RECIPIENT")
    if not phone:
        raise SystemExit("Set INFRAI_SMS_RECIPIENT to an explicit recipient before running the demo.")
    follow_up = DeadlineFollowUp("matter-104", phone, "2026-11-03")
    service = LegalSmsService(InfraiSmsClient(), suppressed=set())
    decision = service.send_deadline_follow_up(follow_up, opted_out=False)
    print(f"deadline follow-up: {decision.reason}")


if __name__ == "__main__":
    main()
