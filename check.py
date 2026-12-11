import json, os, re, sys, urllib.request

URL = "https://event.kyobobook.co.kr/funding/detail/748"
TOPIC = os.environ["NTFY_TOPIC"]
DROP = 20000
STATE = "state.json"


def notify(msg, priority="5"):
    req = urllib.request.Request(
        "https://ntfy.sh/" + TOPIC,
        data=msg.encode("utf-8"),
        headers={"Priority": priority, "Click": URL, "Tags": "bell"},
    )
    urllib.request.urlopen(req, timeout=20)


req = urllib.request.Request(URL, headers={
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1",
    "Accept-Language": "ko-KR,ko;q=0.9",
})
html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
html = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", html)
text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))

m = re.search(r"혜택\s*2([\s\S]*?)(혜택\s*3|총 참여 금액)", text)
sec = m.group(1) if m else ""
left = re.search(r"현재\s*(\d+)\s*개\s*남음", sec)
amt = re.search(r"(\d+)\s*%\s*달성\s*([\d,]+)\s*원", text)
cur = {
    "stock": int(left.group(1)) if left else None,
    "soldout": "선착순 마감" in sec,
    "amount": int(amt.group(2).replace(",", "")) if amt else None,
}
print("현재 상태:", cur)
prev = json.load(open(STATE)) if os.path.exists(STATE) else {}

if cur["stock"] is None and cur["amount"] is None:
    if not prev.get("parse_failed"):
        notify("교보 펀딩 감시: 페이지 해석 실패. 차단되었거나 구조가 바뀌었을 수 있어요.", "3")
    cur = dict(prev)
    cur["parse_failed"] = True
else:
    if cur["stock"] is not None:
        was = prev.get("stock", 0) or 0
        if cur["stock"] > was or (prev.get("soldout") and not cur["soldout"]):
            notify("혜택2 재입고! 현재 %s개 남음. 눌러서 바로 구매하세요." % cur["stock"])
    if cur["amount"] is not None and prev.get("amount"):
        if prev["amount"] - cur["amount"] >= DROP:
            notify("달성금액 {:,}원 → {:,}원 감소. 주문취소로 재고가 생겼을 수 있어요.".format(prev["amount"], cur["amount"]))

if cur != prev:
    json.dump(cur, open(STATE, "w"), ensure_ascii=False)
