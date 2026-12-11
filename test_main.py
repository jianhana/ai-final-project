from pathlib import Path

import pytest

import config
import main


공부시간_설정 = {
    "이름": "공부시간",
    "날짜열": "날짜",
    "분류열": "과목",
    "수치열": "시간",
    "최댓값": 600,
    "단위": "분",
}


def 섹션_행(output, 제목):
    섹션 = output.split(제목, 1)[1].split("\n\n", 1)[0]
    return [line.split() for line in 섹션.splitlines() if line.strip()]


def 값_내림차순인지_확인(rows, 단위):
    값들 = [int(row[1].replace(",", "")) for row in rows]
    assert all(row[2] == 단위 for row in rows)
    assert 값들 == sorted(값들, reverse=True)


def test_존재하지_않는_파일은_예외를_전달한다(tmp_path):
    경로 = tmp_path / "없는파일.csv"

    with pytest.raises(FileNotFoundError):
        main.읽기(경로)


def test_헤더만_있는_csv는_빈_행_목록을_반환한다(tmp_path):
    경로 = tmp_path / "빈파일.csv"
    경로.write_text("날짜,과목,시간\n", encoding="utf-8")

    assert main.읽기(경로) == []


def test_정상값_경계값_빈값_문자열_및_범위초과를_구분한다():
    값들 = [120, 0, 600, -1, 601, "", "   ", "abc"]
    행들 = [
        {"날짜": "2026-01-01", "과목": "수학", "시간": str(값)}
        for 값 in 값들
    ]

    남김, 버림 = main.정제(행들, 공부시간_설정)

    assert [행[2] for 행 in 남김] == [120, 0, 600]
    assert 버림 == {
        "수치가 비어 있음": 2,
        "숫자가 아님": 1,
        "범위 밖": 2,
    }


@pytest.mark.parametrize(
    ("원래_과목명", "정규_과목명"),
    [
        ("영어", "영어"),
        (" 영 어 ", "영어"),
        ("English", "영어"),
        ("수학", "수학"),
        ("수학 ", "수학"),
        (" 수 학 ", "수학"),
        ("Math", "수학"),
        ("물리", "물리"),
        (" 물 리 ", "물리"),
        ("프로그래밍", "프로그래밍"),
        ("프로그래밍 ", "프로그래밍"),
        ("Programming", "프로그래밍"),
    ],
)
def test_공부시간_과목명을_정규화한다(원래_과목명, 정규_과목명):
    행들 = [{"날짜": "2026-01-01", "과목": 원래_과목명, "시간": "120"}]

    남김, 버림 = main.정제(행들, 공부시간_설정)

    assert 남김 == [("2026-01-01", 정규_과목명, 120)]
    assert 버림 == {
        "수치가 비어 있음": 0,
        "숫자가 아님": 0,
        "범위 밖": 0,
    }


def test_실제_csv의_집계와_출력결과를_검증한다(capsys):
    csv_경로 = Path(__file__).resolve().parent / "data" / "공부시간.csv"
    행들 = main.읽기(csv_경로)

    assert len(행들) == 102

    남김, 버림 = main.정제(행들, 공부시간_설정)

    assert len(남김) == 98
    assert 버림 == {
        "수치가 비어 있음": 4,
        "숫자가 아님": 0,
        "범위 밖": 0,
    }

    assert {분류 for _, 분류, _ in 남김} == {
        "영어",
        "수학",
        "물리",
        "프로그래밍",
    }
    assert sum(값 for _, _, 값 in 남김) == 14091

    main.분석하고_출력하기(남김, 공부시간_설정)
    output = capsys.readouterr().out

    합계_행 = 섹션_행(output, "[분류별 합계]")
    건수_행 = 섹션_행(output, "[분류별 건수]")
    최댓값_행 = 섹션_행(output, "[분류별 최댓값]")

    assert len(합계_행) == len(건수_행) == len(최댓값_행) == 4

    assert {
        row[0]: int(row[1].replace(",", ""))
        for row in 합계_행
    } == {
        "영어": 4556,
        "수학": 4019,
        "프로그래밍": 3383,
        "물리": 2133,
    }
    assert {
        row[0]: int(row[1].replace(",", ""))
        for row in 건수_행
    } == {
        "영어": 30,
        "수학": 31,
        "프로그래밍": 22,
        "물리": 15,
    }
    assert {
        row[0]: int(row[1].replace(",", ""))
        for row in 최댓값_행
    } == {
        "영어": 239,
        "수학": 231,
        "프로그래밍": 600,
        "물리": 600,
    }

    값_내림차순인지_확인(합계_행, "분")
    값_내림차순인지_확인(건수_행, "건")
    값_내림차순인지_확인(최댓값_행, "분")
    assert "전체 평균: 143.8 분" in output


def test_다른_도메인의_분류명은_정규화하지_않는다():
    행들 = [{"날짜": "2026-01-01", "항목": " 수 학 ", "금액": "120"}]

    남김, 버림 = main.정제(행들, config.DOMAINS["가계부"])

    assert 남김 == [("2026-01-01", " 수 학 ", 120)]
    assert 버림 == {
        "수치가 비어 있음": 0,
        "숫자가 아님": 0,
        "범위 밖": 0,
    }