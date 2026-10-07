"""Fixture data for the spec-tree experiment: a study-room booking app.

Each rule lives in exactly one feature spec; other specs link to it instead of
repeating it. Screen docs only link to the feature specs they use.
"""

FEATURES = {
    "auth": {
        "title": "인증",
        "summary": "로그인 방식, 세션 유지, 결제 전 재인증, 로그인 잠금",
        "related": ["payment"],
        "screens": ["payment", "profile"],
        "rules": [
            "로그인은 이메일과 소셜 계정을 지원한다.",
            "세션은 30일간 유지된다.",
            "결제 시 최근 10분 안에 인증한 기록이 없으면 재인증을 요구한다.",
            "로그인에 5회 연속 실패하면 10분간 잠근다.",
        ],
        "history": ["2026-06-02 로그인 잠금 시간을 30분에서 10분으로 줄임 (문의 증가)"],
    },
    "search": {
        "title": "검색",
        "summary": "방 검색 필터, 정렬, 페이지 크기",
        "related": ["booking", "penalty"],
        "screens": ["home", "room-detail"],
        "rules": [
            "필터는 지역, 인원, 시간대, 가격대, 시설이다.",
            "기본 정렬은 거리순이며, 선택한 시간대에 예약 가능한 방을 먼저 보여준다.",
            "결과는 20개씩 불러온다.",
            "예약 제한 상태인 사용자도 검색은 할 수 있다. 제한의 정의는 penalty를 따른다.",
        ],
        "history": ["2026-05-11 시설 필터 추가"],
    },
    "booking": {
        "title": "예약",
        "summary": "예약 단위와 길이, 예약 가능 시점, 동시 보유 건수, 예약 상태",
        "related": ["pricing", "payment", "membership", "penalty", "checkin"],
        "screens": ["room-detail", "booking-form", "my-bookings"],
        "rules": [
            "예약은 30분 단위이며 최소 1시간, 최대 4시간이다.",
            "이용 시작 10분 전까지 예약할 수 있다.",
            "동시에 보유할 수 있는 예약은 3건이다. 등급에 따른 예외는 membership을 따른다.",
            "예약 제한 상태인 사용자는 예약을 만들 수 없다. 제한의 정의는 penalty를 따른다.",
            "상태는 대기, 확정, 이용완료, 취소, 노쇼다. 대기는 결제 전 상태다.",
            "대기 상태의 결제 기한과 자동 취소는 payment를 따른다.",
            "금액 계산은 pricing을 따른다.",
        ],
        "history": [
            "2026-04-20 최대 예약 길이를 6시간에서 4시간으로 줄임",
            "2026-07-01 예약 가능 시점을 30분 전에서 10분 전으로 변경",
        ],
    },
    "pricing": {
        "title": "가격 계산",
        "summary": "기본 금액, 할인 적용 순서, 최소 결제 금액, 절사",
        "related": ["membership", "coupon", "points"],
        "screens": ["booking-form", "payment"],
        "rules": [
            "기본 금액은 방의 시간당 요금에 이용 시간을 곱한 값이다.",
            "할인은 멤버십 할인, 쿠폰, 포인트 순서로 적용한다. 각 할인은 앞 단계가 적용된 금액을 기준으로 계산한다.",
            "최종 결제 금액은 1,000원 미만이 될 수 없다.",
            "각 단계의 계산 결과는 10원 단위로 절사한다.",
            "멤버십 할인율과 제외 조건은 membership, 쿠폰 한도는 coupon, 포인트 사용 한도는 points를 따른다.",
        ],
        "history": ["2026-06-15 할인 적용 순서를 쿠폰 우선에서 멤버십 우선으로 변경"],
    },
    "membership": {
        "title": "멤버십",
        "summary": "등급 기준, 등급별 할인율과 제외 시간, 등급 혜택, 재산정 주기",
        "related": ["pricing", "booking", "cancellation", "notification"],
        "screens": ["home", "booking-form", "profile"],
        "rules": [
            "등급은 일반, 실버, 골드다. 실버는 최근 90일 이용 5회 이상, 골드는 12회 이상이다.",
            "할인율은 실버 5%, 골드 10%다.",
            "토요일과 일요일 13시부터 18시까지는 피크 시간으로, 멤버십 할인을 적용하지 않는다.",
            "골드는 동시에 5건까지 예약을 보유할 수 있다.",
            "골드는 한 달에 2회까지 취소 수수료가 면제된다. 면제가 적용되는 구간은 cancellation을 따른다.",
            "등급은 매월 1일에 다시 산정한다.",
        ],
        "history": [
            "2026-05-01 피크 시간 할인 제외 도입",
            "2026-08-01 골드 기준을 10회에서 12회로 상향",
        ],
    },
    "coupon": {
        "title": "쿠폰",
        "summary": "쿠폰 종류와 한도, 적용 기준 금액, 취소 시 복원",
        "related": ["pricing", "cancellation"],
        "screens": ["booking-form"],
        "rules": [
            "쿠폰은 예약 한 건에 한 장만 쓸 수 있다.",
            "쿠폰은 정액과 정률이 있다. 정률 쿠폰의 할인액은 최대 5,000원이다.",
            "쿠폰은 멤버십 할인이 적용된 금액을 기준으로 계산한다. 적용 순서는 pricing을 따른다.",
            "예약을 이용 시작 24시간 전까지 취소하면 쿠폰을 복원한다. 그 이후 취소는 쿠폰이 소멸한다.",
            "복원 시점에 유효기간이 지난 쿠폰은 복원하지 않는다.",
        ],
        "history": ["2026-07-10 정률 쿠폰 최대 할인액을 3,000원에서 5,000원으로 상향"],
    },
    "points": {
        "title": "포인트",
        "summary": "포인트 적립 기준, 사용 단위와 한도, 유효기간",
        "related": ["pricing", "review", "payment"],
        "screens": ["booking-form", "profile"],
        "rules": [
            "결제 시 실제 결제 금액의 1%를 적립한다. 할인이 모두 적용된 뒤의 금액이 기준이다.",
            "포인트는 1,000포인트 이상 보유했을 때부터 100포인트 단위로 쓸 수 있다.",
            "한 번의 결제에서 포인트로 낼 수 있는 금액은 결제 금액의 30%까지다.",
            "포인트의 유효기간은 적립일부터 12개월이다.",
            "후기 작성 보상은 review를 따른다.",
        ],
        "history": ["2026-03-18 사용 한도를 50%에서 30%로 낮춤"],
    },
    "payment": {
        "title": "결제",
        "summary": "결제 수단, 결제 기한, 결제 실패 처리, 환불 방식과 기간",
        "related": ["booking", "cancellation", "points", "auth"],
        "screens": ["payment"],
        "rules": [
            "결제 수단은 카드와 간편결제다.",
            "대기 상태의 예약은 15분 안에 결제해야 한다. 지나면 자동으로 취소한다.",
            "결제가 3회 실패하면 예약을 자동으로 취소한다.",
            "환불은 원래 결제 수단으로 하며 영업일 기준 3일에서 5일이 걸린다.",
            "포인트로 낸 금액은 포인트로 즉시 돌려준다.",
            "환불 비율은 cancellation을 따른다.",
        ],
        "history": ["2026-04-02 결제 기한을 10분에서 15분으로 늘림"],
    },
    "cancellation": {
        "title": "취소와 환불",
        "summary": "취소 시점별 환불 비율, 늦은 취소의 정의, 수수료 면제, 운영자 취소",
        "related": ["payment", "coupon", "penalty", "membership", "notification"],
        "screens": ["my-bookings"],
        "rules": [
            "이용 시작 24시간 전까지 취소하면 전액 환불한다.",
            "이용 시작 24시간 전부터 2시간 전 사이에 취소하면 50%를 환불한다.",
            "이용 시작 2시간 이내에 취소하면 환불하지 않는다. 이 구간의 취소를 늦은 취소라고 한다.",
            "골드 등급의 수수료 면제는 50% 환불 구간에 적용되어 전액을 환불한다. 늦은 취소에는 적용되지 않는다. 면제 횟수는 membership을 따른다.",
            "운영자 사유로 취소하면 전액 환불하고 쿠폰을 복원하며 보상 포인트 2,000포인트를 지급한다.",
            "늦은 취소에 대한 패널티는 penalty를 따른다.",
        ],
        "history": [
            "2026-05-20 50% 환불 구간의 끝을 1시간 전에서 2시간 전으로 변경",
            "2026-07-22 운영자 취소 보상 포인트를 1,000에서 2,000으로 상향",
        ],
    },
    "checkin": {
        "title": "체크인",
        "summary": "체크인 방법과 가능 시간, 노쇼 판정, 조기 퇴실",
        "related": ["booking", "penalty"],
        "screens": ["my-bookings"],
        "rules": [
            "체크인은 방 입구의 QR 코드를 앱으로 읽어서 한다.",
            "체크인은 이용 시작 10분 전부터 시작 후 20분까지 할 수 있다.",
            "시작 후 20분이 지날 때까지 체크인하지 않으면 예약을 노쇼로 처리한다.",
            "일찍 퇴실해도 남은 시간에 대한 환불은 없다.",
            "노쇼에 대한 패널티는 penalty를 따른다.",
        ],
        "history": ["2026-06-30 노쇼 판정 시간을 15분에서 20분으로 늘림"],
    },
    "penalty": {
        "title": "패널티",
        "summary": "패널티 점수, 예약 제한 조건과 기간, 점수 소멸",
        "related": ["cancellation", "checkin", "booking", "notification"],
        "screens": ["booking-form", "profile"],
        "rules": [
            "노쇼는 2점, 늦은 취소는 1점이다. 노쇼의 판정은 checkin, 늦은 취소의 정의는 cancellation을 따른다.",
            "최근 60일간 누적 점수가 3점 이상이 되면 그 시점부터 14일간 예약을 제한한다.",
            "예약 제한 중에도 이미 확정된 예약은 유지된다.",
            "점수는 부여된 날부터 60일이 지나면 소멸한다.",
            "운영자 사유로 취소된 예약에는 점수를 부여하지 않는다.",
        ],
        "history": ["2026-07-05 예약 제한 기간을 7일에서 14일로 늘림"],
    },
    "notification": {
        "title": "알림",
        "summary": "알림이 발송되는 모든 시점, 야간 발송 규칙, 발송 채널",
        "related": ["booking", "cancellation", "payment", "penalty", "membership", "review"],
        "screens": ["profile"],
        "rules": [
            "발송 시점은 다음과 같다: 예약 확정 즉시, 이용 24시간 전, 이용 1시간 전, 취소 완료, 환불 완료, 패널티 점수 부여, 예약 제한 시작, 예약 제한 해제, 등급 변경, 후기 요청.",
            "후기 요청은 이용 완료 2시간 뒤에 보낸다.",
            "22시부터 8시 사이에는 마케팅 알림을 보내지 않는다. 거래와 관련된 알림은 시간과 상관없이 보낸다.",
            "기본 채널은 푸시다. 결제와 취소 알림은 푸시가 실패하면 문자로 다시 보낸다.",
            "알림 종류별 수신 여부는 사용자가 설정할 수 있다. 거래와 관련된 알림은 끌 수 없다.",
        ],
        "history": ["2026-06-08 이용 1시간 전 알림 추가"],
    },
    "review": {
        "title": "후기",
        "summary": "후기 작성 조건과 기한, 수정 기한, 작성 보상",
        "related": ["booking", "points", "notification"],
        "screens": ["room-detail", "my-bookings"],
        "rules": [
            "후기는 이용완료 상태의 예약에만 쓸 수 있다. 취소되거나 노쇼 처리된 예약에는 쓸 수 없다.",
            "후기는 이용 완료 후 14일 안에 쓸 수 있으며 예약 한 건에 하나만 쓸 수 있다.",
            "후기는 작성 후 48시간 안에만 수정할 수 있다.",
            "후기를 쓰면 300포인트를 지급한다. 사진을 포함하면 500포인트를 지급한다.",
        ],
        "history": ["2026-05-27 사진 후기 보상 추가"],
    },
}

SCREENS = {
    "home": {"title": "홈", "figma": "https://figma.example/file/app?node-id=10-1"},
    "room-detail": {"title": "방 상세", "figma": "https://figma.example/file/app?node-id=20-1"},
    "booking-form": {"title": "예약 폼", "figma": "https://figma.example/file/app?node-id=30-1"},
    "payment": {"title": "결제", "figma": "https://figma.example/file/app?node-id=40-1"},
    "my-bookings": {"title": "내 예약", "figma": "https://figma.example/file/app?node-id=50-1"},
    "profile": {"title": "프로필", "figma": "https://figma.example/file/app?node-id=60-1"},
}

SUFFIX = " 사양 문서에서 확인한 내용만 답하고, 근거가 된 문서 이름을 함께 적어라. 파일은 수정하지 마라."

# required: feature specs that must be read to answer correctly.
# facts: strings the answer must contain (compared with spaces and commas removed).
TASKS = [
    {
        "id": "T1-change-impact",
        "prompt": "취소 시 50% 환불 구간의 끝을 '이용 2시간 전'에서 '3시간 전'으로 바꾸려 한다. 구현 전에, 이 변경과 맞물려 함께 확인하거나 고쳐야 하는 사양 규칙을 모두 찾아 나열하라.",
        "required": ["cancellation", "penalty", "membership"],
        "facts": ["늦은취소", "1점", "골드"],
    },
    {
        "id": "T2-multi-hop",
        "prompt": "노쇼가 반복된 사용자는 어떤 조건에서 얼마 동안 예약이 제한되는가? 노쇼는 어떻게 판정하는가? 제한 사실과 관련된 화면은 어디인가?",
        "required": ["penalty", "checkin"],
        "facts": ["14일", "3점", "20분", "2점"],
    },
    {
        "id": "T3-calculation",
        "prompt": "골드 회원이 토요일 15시부터 시간당 12,000원인 방을 2시간 예약하면서 20% 정률 쿠폰을 쓴다. 포인트는 쓰지 않는다. 결제 금액은 얼마인가? 계산 과정을 보여라.",
        "required": ["pricing", "membership", "coupon"],
        "facts": ["19200"],
    },
    {
        "id": "T4-single-spec",
        "prompt": "후기는 언제까지 쓸 수 있고, 언제까지 고칠 수 있으며, 보상은 얼마인가?",
        "required": ["review"],
        "facts": ["14일", "48시간", "300", "500"],
    },
    {
        "id": "T5-screen-entry",
        "prompt": "예약 폼 화면을 새로 구현하려 한다. 이 화면이 지켜야 하는 동작 규칙을 문서별로 정리하라.",
        "required": ["booking", "pricing", "coupon", "points", "membership", "penalty"],
        "facts": ["30분", "4시간", "5000원", "30%", "14일"],
    },
    {
        "id": "T6-cross-cutting",
        "prompt": "사용자에게 알림이 발송되는 시점을 빠짐없이 나열하라.",
        "required": ["notification"],
        "facts": ["24시간전", "1시간전", "환불완료", "등급변경", "후기요청", "제한해제"],
    },
]

CLAUDE_COMMON = """# 스터디룸 예약 앱

스터디룸을 검색하고 예약하는 모바일 앱이다. 사양은 `docs/specs/`에 있다.

- 동작 규칙의 기준은 `docs/specs/features/`의 기능 사양이다. 코드에서 규칙을 추측하지 않는다.
"""

CLAUDE_TREE = CLAUDE_COMMON + """
## 사양 탐색

- 먼저 `docs/specs/INDEX.md`를 읽는다. 기능과 화면이 한 줄씩 정리되어 있다.
- 작업과 관련된 기능 사양만 골라 읽는다. 사양 전체를 한꺼번에 읽지 않는다.
- 규칙은 한 문서에만 적혀 있고 다른 문서는 그 문서를 가리킨다. 사양이 다른 문서를 "따른다"고 하면, 그 내용이 작업에 필요할 때 따라가서 읽는다.
- 화면 작업은 `docs/specs/screens/`의 화면 문서에서 시작해 연결된 기능 사양으로 간다.
"""
