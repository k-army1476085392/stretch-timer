# 화면을 움직이는 Python 코드
#
# VS Code에서 아래 pyscript에 노란 줄이 보여도 괜찮다.
# pyscript는 내 PC가 아니라 브라우저 안에서만 쓰는 모듈이다.

from pyscript import document, when


# Python이 시작되었으므로 '아직 시작되지 않았어요' 안내를 지운다.
document.getElementById("python-wait").remove()


# 2주차 확인용: 맨 아래 버튼을 누르면 화면을 바꾼다.
# 3주차에는 이 부분을 지우고, 시간이 다 되면 화면이 저절로 바뀌게 만든다.
@when("click", "#preview button")
def change_screen(event):
    # 버튼의 value는 focus, rest, done 중 하나다.
    document.body.className = event.target.value
