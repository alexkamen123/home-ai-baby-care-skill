"""Offline examples only. No media, network, credentials or device access."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    urgent: bool = False
    home: bool = False
    cry_seconds: int = 0
    response: str = "未知"
    phone_seconds: int = 0
    awake_total: int = 0


def decide(event):
    """Illustrate precedence for a subset of already reviewed observations."""
    if event.urgent:
        return "红灯"
    if event.cry_seconds >= 150 or (
        event.cry_seconds >= 3 and event.response == "未回应"
    ) or event.phone_seconds >= 300 or event.awake_total >= 1800:
        return "蓝灯" if event.home else "橙灯"
    if event.cry_seconds and event.response == "及时":
        return "蓝灯"
    return "待核"


def route(*, allowed=False, audio=False, private=True, free=False, reserved=False):
    """Simulate a route after policy checks. This does not reserve any funds."""
    if allowed and not audio and not private and free:
        return "免费"
    return "付费" if allowed and reserved else "本地"


def main():
    cases = [
        ("未授权", route(free=True, reserved=True), "本地"),
        ("无声合成图", route(allowed=True, private=False, free=True), "免费"),
        ("私密图拒绝免费", route(allowed=True, free=True), "本地"),
        ("声音不可转免费", route(allowed=True, audio=True, free=True), "本地"),
        ("声音已获预留", route(allowed=True, audio=True, reserved=True), "付费"),
        ("家庭模式高危", decide(Event(urgent=True, home=True)), "红灯"),
        ("高危且熔断", (decide(Event(urgent=True)), route(allowed=True)), ("红灯", "本地")),
        ("及时安抚", decide(Event(cry_seconds=4, response="及时")), "蓝灯"),
        ("未见回应", decide(Event(cry_seconds=3, response="未回应")), "橙灯"),
        ("家人在场普通提醒", decide(Event(home=True, phone_seconds=300)), "蓝灯"),
        ("连续看手机达线", decide(Event(phone_seconds=300)), "橙灯"),
        ("累计看手机达线", decide(Event(awake_total=1800)), "橙灯"),
        ("证据不足", decide(Event()), "待核"),
    ]
    for label, actual, expected in cases:
        if actual != expected:
            raise SystemExit(f"{label} 期望 {expected}，实际 {actual}")
        print(label, actual)
    print(f"离线示例通过 {len(cases)}/{len(cases)}")


if __name__ == "__main__":
    main()
