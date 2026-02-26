---
title: "Python 기초 강의"
theme: "default"
author: "강사"
date: "2026-02-23"
---

# Python 기초 강의

프로그래밍의 첫 걸음

---

# 목차

- Python 소개
- 변수와 자료형
- 조건문과 반복문
- 함수
- 실습

---

# Python이란?

Python은 **간결하고 읽기 쉬운** 프로그래밍 언어입니다.

- 1991년 귀도 반 로섬이 개발
- 다양한 분야에서 활용
  - 웹 개발
  - 데이터 분석
  - 인공지능

---

# 변수와 자료형

```python
# 정수
age = 25

# 문자열
name = "홍길동"

# 리스트
scores = [90, 85, 95]

# 딕셔너리
student = {"name": "홍길동", "age": 25}
```

---

# 자료형 비교

| 자료형 | 예시 | 특징 |
|--------|------|------|
| int | 42 | 정수 |
| float | 3.14 | 실수 |
| str | "hello" | 문자열 |
| list | [1,2,3] | 변경 가능 |
| tuple | (1,2,3) | 변경 불가 |

---

# 조건문

```python
score = 85

if score >= 90:
    grade = "A"
elif score >= 80:
    grade = "B"
else:
    grade = "C"

print(f"학점: {grade}")
```

---

# 반복문

```python
# for 반복문
for i in range(5):
    print(f"반복 {i}")

# while 반복문
count = 0
while count < 3:
    print(f"count: {count}")
    count += 1
```

---

<!-- notes: 함수의 기본 구조를 설명하고, 매개변수와 반환값의 개념을 강조할 것 -->
# 함수 정의

```python
def greet(name, greeting="안녕하세요"):
    """인사 함수"""
    return f"{greeting}, {name}님!"

message = greet("홍길동")
print(message)  # 안녕하세요, 홍길동님!
```

---

# 정리

1. Python은 **배우기 쉽고 강력한** 언어
2. 변수, 자료형, 조건문, 반복문은 기본 중의 기본
3. 함수를 활용하면 코드를 *재사용*할 수 있음

다음 시간: **클래스와 객체지향 프로그래밍**
