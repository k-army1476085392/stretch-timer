# 스트레칭·눈 휴식 타이머를 움직이는 Python 코드
#
# VS Code에서 아래 pyscript에 노란 줄이 보여도 괜찮다.
# pyscript는 내 PC가 아니라 브라우저 안에서만 쓰는 모듈이다.

import math
import time

from pyscript import document, when, window


# ----- 1. 타이머가 기억하는 것 -----

# 여러 값을 timer라는 상자 하나에 담아 둔다. timer.left처럼 꺼내 쓴다.
class timer:
    phase = "focus"  # 지금 화면: focus(집중), rest(휴식), done(휴식 끝)
    running = False  # 시간이 흐르는 중이면 True
    total = 0        # 이번 시간의 전체 길이(초)
    left = 0         # 남은 시간(초)
    end_at = 0       # 끝나는 시각(초)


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


# ----- 3. 기억한 것을 화면에 보여 주기 -----

def show():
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


# ----- 4. 시간이 흐르고 끝나는 과정 -----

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
    if timer.running:
        update_left()
        if timer.left == 0:
            finish()
        show()


def finish():
    """집중이 끝나면 휴식을 시작한다. 휴식이 끝나면 버튼을 기다린다."""
    if timer.phase == "focus":
        find("rest-sound").play()
        timer.phase = "rest"
        timer.total = read_minutes("rest-minutes") * 60
        timer.left = timer.total
        run()
    else:
        find("done-sound").play()
        timer.phase = "done"
        timer.running = False


# ----- 5. 버튼과 숫자 칸 -----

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
    read_minutes("rest-minutes")
    get_ready()


# ----- 6. 시작 -----

# 브라우저는 가려진 탭의 시계를 1분에 한 번까지 늦춘다.
# 그래서 늦춰지지 않는 '일꾼(Worker)'에게 1초에 네 번 신호를 받는다.
# 따옴표 안은 일꾼에게 시키는 말이고, 여기만 JavaScript다.
worker = window.Worker.new("data:text/javascript,setInterval(()=>postMessage(0),250)")
worker.onmessage = lambda event: tick()

get_ready()
find("python-wait").remove()
