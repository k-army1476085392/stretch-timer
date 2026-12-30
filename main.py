# 스트레칭·눈 휴식 타이머를 움직이는 Python 코드
#
# VS Code에서 아래 pyscript에 노란 줄이 보여도 괜찮다.
# pyscript는 내 PC가 아니라 브라우저 안에서만 쓰는 모듈이다.

import math
import time

from pyscript import document, when, window

from moves import MOVES


# ----- 1. 타이머가 기억하는 것 -----

# 여러 값을 timer라는 상자 하나에 담아 둔다. timer.left처럼 꺼내 쓴다.
class timer:
    phase = "focus"    # 지금 화면: focus(집중), rest(휴식), done(휴식 끝)
    running = False    # 시간이 흐르는 중이면 True
    total = 0          # 이번 시간의 전체 길이(초)
    left = 0           # 남은 시간(초)
    end_at = 0         # 끝나는 시각(초)
    move = 0           # 이번 휴식에 보여 줄 동작 번호 (0이 첫 번째)
    can_notify = True  # 화면 알림을 띄울 수 있는 브라우저면 True


# ----- 2. 자주 쓰는 작은 함수 -----

def find(name):
    """화면에서 id가 name인 것을 찾는다."""
    return document.getElementById(name)


def read_minutes(name):
    """숫자 칸에 적힌 분을 읽는다. 쓸 수 없는 값이면 고쳐 적는다."""
    box = find(name)
    try:
        minutes = int(float(box.value))
    except ValueError:
        minutes = int(box.defaultValue)  # 비어 있으면 처음 값으로 돌린다
    minutes = max(int(box.min), min(minutes, int(box.max)))
    box.value = str(minutes)
    return minutes


def to_clock(seconds):
    """초를 시계 모양으로 바꾼다. 예: 125 -> 02:05"""
    seconds = math.ceil(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def today():
    """오늘 날짜를 적는다. 예: 2026-12-30"""
    # 이 Python의 시계는 한국 시간이 아니어서 브라우저에게 물어본다.
    now = window.Date.new()
    return f"{now.getFullYear()}-{now.getMonth() + 1:02d}-{now.getDate():02d}"


# ----- 3. 기기에 저장하기 -----

# localStorage는 브라우저가 이 기기에만 두는 저장 공간이다. 서버로 보내지 않는다.
# 저장을 막아 둔 브라우저에서는 이것을 꺼내기만 해도 오류가 난다. 브라우저가 낸 오류는
# Python이 잡지 못하므로, 이 한 줄은 JavaScript로 쓰고 오류가 나면 null(None)을 받는다.
storage = window.Function.new("try { return localStorage } catch (error) { return null }")()

# 저장을 막아 둔 브라우저에서는 탭을 닫을 때까지만 이 상자에 담아 둔다.
box = {}


def save(name, value):
    """이름을 붙여 값을 저장한다."""
    if storage is None:
        box[name] = str(value)
    else:
        # 내 GitHub Pages 사이트들은 저장 공간을 함께 쓴다. 섞이지 않게 stretch-를 붙인다.
        storage.setItem(f"stretch-{name}", str(value))


def load(name, default):
    """저장해 둔 값을 꺼낸다. 없으면 default를 쓴다."""
    if storage is None:
        return box.get(name, default)
    return storage.getItem(f"stretch-{name}") or default


# ----- 4. 기억한 것을 화면에 보여 주기 -----

def show():
    """남은 시간, 탭 제목, 블라인드, 버튼을 바꾼다."""
    minutes_left = math.ceil(timer.left / 60)
    state = ""

    if timer.phase == "rest":
        title = f"휴식 {minutes_left}분 남음"
    elif timer.phase == "done":
        title = "휴식 끝! 다시 집중"
    elif timer.running:
        state = "running"
        title = f"집중 {minutes_left}분 남음"
    elif timer.left < timer.total:
        state = "paused"
        title = f"멈춤, 집중 {minutes_left}분 남음"
    else:
        state = "ready"
        title = "스트레칭·눈 휴식 타이머"

    document.title = title
    document.body.className = f"{timer.phase} {state}"
    find("focus-time").innerText = to_clock(timer.left)
    find("rest-time").innerText = to_clock(timer.left)
    find("blind").style.setProperty("--left", str(timer.left / timer.total))

    # 지금 쓸 수 없는 버튼과 숫자 칸은 흐리게 한다.
    find("start").disabled = (state == "running")
    find("pause").disabled = (state != "running")
    find("reset").disabled = (state == "ready")
    find("focus-minutes").disabled = (state != "ready")
    find("rest-minutes").disabled = (state != "ready")


def show_move():
    """이번 휴식에 할 동작의 글과 그림을 휴식 화면에 넣는다."""
    move = MOVES[timer.move]
    find("move-name").innerText = move["name"]
    find("move-time").innerText = move["time"]
    find("move-text").innerText = move["text"]
    find("move-care").innerText = move["care"]
    find("move-picture").src = move["picture"]
    find("move-picture").alt = move["alt"]


def show_count():
    """오늘 휴식 횟수를 보여 준다. 날짜마다 따로 저장하므로 날이 바뀌면 0이 된다."""
    find("count").innerText = str(load(f"rest-{today()}", 0))


def show_alarm():
    """화면 알림 상태에 맞는 안내를 보여 준다."""
    find("alarm-box").className = f"alarm {alarm_state()}"


# ----- 5. 화면 알림 -----

# 안드로이드 휴대폰의 브라우저는 웹페이지가 이 방식으로 알림을 띄우지 못하게 한다.
if not hasattr(window, "Notification") or "Android" in window.navigator.userAgent:
    timer.can_notify = False

# 알림을 만드는 한 줄도 같은 까닭으로 JavaScript다. 만들지 못하면 null(None)을 받는다.
make_note = window.Function.new(
    "title", "options",
    "try { return new Notification(title, options) } catch (error) { return null }")


def alarm_state():
    """default(아직 안 물어봄), granted(허용), denied(막음), none(쓸 수 없음)"""
    return window.Notification.permission if timer.can_notify else "none"


def notify(title, body):
    """화면 알림을 띄운다. 허용하지 않았으면 아무 일도 하지 않는다."""
    if alarm_state() != "granted":
        return
    note = make_note(title, {
        "body": body,
        "icon": "images/icon.png",
        "tag": "stretch-timer",  # 이름표가 같으면 알림이 쌓이지 않고 바뀐다
        "renotify": True,        # 바뀔 때도 다시 화면에 띄운다
        "silent": True,          # 종소리를 따로 내므로 알림 소리는 끈다
    })
    if note is None:
        timer.can_notify = False
    else:
        note.onclick = lambda event: window.focus()  # 누르면 타이머 탭으로 온다


# ----- 6. 시간이 흐르고 끝나는 과정 -----

def get_ready():
    """집중 시간을 처음 상태로 맞춘다."""
    timer.phase = "focus"
    timer.running = False
    timer.total = read_minutes("focus-minutes") * 60
    timer.left = timer.total
    show()


def run():
    """지금부터 남은 시간이 줄어들게 한다."""
    # 1초씩 빼지 않고 '끝나는 시각'을 정해 둔다. 그래야 늦어지지 않는다.
    timer.end_at = time.time() + timer.left
    timer.running = True
    show()


def update_left():
    """끝나는 시각까지 얼마나 남았는지 다시 계산한다."""
    timer.left = max(0, timer.end_at - time.time())


def tick():
    """1초에 네 번 불린다."""
    show_count()
    show_alarm()
    if timer.running:
        update_left()
        if timer.left == 0:
            finish()
        show()


def finish():
    """집중이 끝나면 휴식을, 휴식이 끝나면 마무리를 시작한다."""
    if timer.phase == "focus":
        start_rest()
    else:
        end_rest()


def start_rest():
    """휴식 시간을 흐르게 하고 이번 동작을 알린다."""
    timer.phase = "rest"
    timer.total = read_minutes("rest-minutes") * 60
    timer.left = timer.total
    run()

    move = MOVES[timer.move]
    find("rest-sound").play()
    notify("쉬는 시간이에요", f"{move['name']} ({move['time']})")


def end_rest():
    """휴식 횟수를 1 늘리고, 다음 휴식에 할 동작을 준비한다."""
    timer.phase = "done"
    timer.running = False

    count = int(load(f"rest-{today()}", 0))
    save(f"rest-{today()}", count + 1)
    show_count()

    # 마지막 동작 다음은 첫 번째 동작이다. %는 나눈 나머지를 구한다.
    timer.move = (timer.move + 1) % len(MOVES)
    save("move", timer.move)
    show_move()

    find("done-sound").play()
    notify("휴식을 마쳤어요", "준비되면 '다시 집중'을 눌러 주세요.")


# ----- 7. 버튼과 숫자 칸 -----

@when("click", "#start")
def press_start():
    # 사파리에서도 나중에 소리가 나도록, 버튼을 누른 순간에 미리 불러 둔다.
    find("rest-sound").load()
    find("done-sound").load()
    run()


@when("click", "#pause")
def press_pause():
    update_left()
    timer.running = False
    show()


@when("click", "#reset")
def press_reset():
    get_ready()


@when("click", "#again")
def press_again():
    get_ready()
    press_start()


@when("change", ".settings input")
def change_minutes():
    save("focus-minutes", read_minutes("focus-minutes"))
    save("rest-minutes", read_minutes("rest-minutes"))
    get_ready()


@when("click", "#alarm")
async def press_alarm():
    # 브라우저가 '알림을 허용할까요?' 하고 묻는다. 답할 때까지 기다린다(await).
    await window.Notification.requestPermission()
    notify("화면 알림을 켰어요", "쉬는 시간이 되면 이렇게 알려 드릴게요.")
    show_alarm()


# ----- 8. 시작 -----

# 지난번에 정한 시간과 동작 순서를 이어서 쓴다.
for name in ("focus-minutes", "rest-minutes"):
    find(name).value = load(name, find(name).defaultValue)
timer.move = int(load("move", 0)) % len(MOVES)

show_move()
show_count()
show_alarm()
get_ready()

# 브라우저는 가려진 탭의 시계를 1분에 한 번까지 늦춘다.
# 그래서 늦춰지지 않는 '일꾼(Worker)'에게 1초에 네 번 신호를 받는다.
# 따옴표 안은 일꾼에게 시키는 말이라 JavaScript로 쓴다.
worker = window.Worker.new("data:text/javascript,setInterval(()=>postMessage(0),250)")
worker.onmessage = lambda event: tick()

find("python-wait").remove()
