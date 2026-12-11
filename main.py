# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv

import config
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

공부시간_과목명 = {
    "영어": "영어",
    "English": "영어",
    "수학": "수학",
    "Math": "수학",
    "물리": "물리",
    "프로그래밍": "프로그래밍",
    "Programming": "프로그래밍",
}
def 공부시간_과목명_정규화하기(과목명):
    """공부시간 과목명의 공백과 영문 표기를 정규화한다."""
    if isinstance(과목명, str):
        과목명 = "".join(과목명.split())
        과목명 = 공부시간_과목명.get(과목명, 과목명)
    return 과목명

def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]

        if 설정["이름"] == "공부시간":
            분류 = 공부시간_과목명_정규화하기(분류)

        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림

def 분류별_집계(남김, 집계방식):
    """분류별 합계, 건수 또는 최댓값을 계산한다."""
    if 집계방식 not in ("합계", "건수", "최댓값"):
        raise ValueError("지원하지 않는 집계 방식입니다: %s" % 집계방식)

    집계 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 집계:
            if 집계방식 == "최댓값":
                집계[분류] = 값
            else:
                집계[분류] = 0

        if 집계방식 == "합계":
            집계[분류] += 값
        elif 집계방식 == "건수":
            집계[분류] += 1
        elif 값 > 집계[분류]:
            집계[분류] = 값

    return 집계

def 과목별_그래프_저장하기(남김, 설정, 저장경로="study_summary.png"):
    """과목별 총 공부시간 막대그래프를 저장한다."""
    합계 = 분류별_집계(남김, "합계")

    if len(합계) == 0:
        print("그래프로 표시할 데이터가 없습니다.")
        return

    과목들 = sorted(합계, key=lambda 과목: -합계[과목])
    총시간들 = [합계[과목] for 과목 in 과목들]

    폰트 = FontProperties(fname=r"C:\Windows\Fonts\malgun.ttf")
    그림, 축 = plt.subplots()

    막대들 = 축.bar(과목들, 총시간들)
    축.set_title("과목별 총 공부시간", fontproperties=폰트)
    축.set_xlabel("과목", fontproperties=폰트)
    축.set_ylabel("총 공부시간 (%s)" % 설정["단위"], fontproperties=폰트)

    for 눈금 in 축.get_xticklabels():
        눈금.set_fontproperties(폰트)

    for 막대, 총시간 in zip(막대들, 총시간들):
        축.text(
            막대.get_x() + 막대.get_width() / 2,
            막대.get_height(),
            format(총시간, ","),
            ha="center",
            va="bottom",
            fontproperties=폰트,
        )

    그림.tight_layout()
    그림.savefig(저장경로)
    plt.close(그림)
    print("그래프 저장 완료: %s" % 저장경로)

def 과목별_검색하고_출력하기(남김, 검색어, 설정):
    """검색한 과목의 합계, 건수, 최댓값과 평균을 출력한다."""
    if 검색어.strip() == "":
        return

    과목 = 공부시간_과목명_정규화하기(검색어)
    과목_행들 = [
        행 for 행 in 남김
        if 행[1] == 과목
    ]

    print()
    if len(과목_행들) == 0:
        print("검색 결과가 없습니다: %s" % 과목)
        return

    합계 = 분류별_집계(과목_행들, "합계")[과목]
    건수 = 분류별_집계(과목_행들, "건수")[과목]
    최댓값 = 분류별_집계(과목_행들, "최댓값")[과목]
    평균 = 합계 / 건수
    단위 = 설정["단위"]

    print("[과목 검색 결과]")
    print("과목: %s" % 과목)
    print("합계: %s %s" % (format(합계, ","), 단위))
    print("건수: %s 건" % format(건수, ","))
    print("최댓값: %s %s" % (format(최댓값, ","), 단위))
    print("평균: %.1f %s" % (평균, 단위))

def 분류별_집계_출력하기(제목, 집계, 단위):
    """집계 결과를 값의 내림차순으로 출력한다."""
    print()
    print(제목)

    for 분류 in sorted(집계, key=lambda k: -집계[k]):
        print("  %-12s %10s %s" % (
            분류, format(집계[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    합계 = 분류별_집계(남김, "합계")
    분류별_집계_출력하기("[분류별 합계]", 합계, 단위)

    건수 = 분류별_집계(남김, "건수")
    분류별_집계_출력하기("[분류별 건수]", 건수, "건")

    최대 = 분류별_집계(남김, "최댓값")
    분류별_집계_출력하기("[분류별 최댓값]", 최대, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    if 설정["이름"] == "공부시간":
        검색어 = input("검색할 과목명을 입력하세요 (건너뛰려면 Enter): ")
        과목별_검색하고_출력하기(남김, 검색어, 설정)
        과목별_그래프_저장하기(남김, 설정)


if __name__ == "__main__":
    main()
