import streamlit as st
import pandas as pd
import math

st.set_page_config(
    page_title="TeamRole AI Dashboard",
    page_icon="🎓",
    layout="wide"
)

ROLES_BY_PROJECT = {
    "발표형 과제": ["자료조사", "문서작성", "PPT/디자인", "발표", "총괄"],
    "보고서형 과제": ["자료조사", "문서작성", "편집/검토", "총괄"],
    "개발형 과제": ["기획", "자료조사", "UI/디자인", "개발", "발표", "총괄"],
    "혼합형 과제": ["기획", "자료조사", "문서작성", "PPT/디자인", "발표", "개발", "총괄"]
}

ROLE_DESCRIPTIONS = {
    "기획": "전체 방향 설정, 일정 정리, 산출물 구조 설계",
    "자료조사": "선행사례 탐색, 근거 수집, 참고자료 정리",
    "문서작성": "보고서 초안 작성, 본문 구조화, 문장 정리",
    "편집/검토": "오탈자 수정, 형식 통일, 최종 점검",
    "PPT/디자인": "슬라이드 제작, 시각 자료 구성, 디자인 정리",
    "발표": "최종 발표 진행, 발표문 준비, 질의응답 대응",
    "개발": "기능 구현, 코드 정리, 오류 수정",
    "UI/디자인": "화면 구성, 사용자 경험 개선, 시각 요소 제작",
    "총괄": "역할 조율, 일정 관리, 제출물 최종 취합"
}

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
h1, h2, h3 {
    letter-spacing: -0.02em;
}
.metric-card {
    background-color: #f6f8fb;
    border: 1px solid #d9e2ec;
    border-radius: 14px;
    padding: 1rem 1.2rem;
}
.small-note {
    color: #5b6573;
    font-size: 0.92rem;
}
div[data-testid="stDataFrame"] {
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    overflow: hidden;
}
</style>
""", unsafe_allow_html=True)

st.title("🎓 팀플 역할 분담기")
st.caption("팀원 정보와 선호도를 바탕으로 균형 잡힌 역할 분담안을 자동으로 제안하는 학술형 대시보드")

with st.sidebar:
    st.header("설정")
    project_type = st.selectbox(
        "과제 유형",
        list(ROLES_BY_PROJECT.keys()),
        index=0
    )
    team_size = st.slider("팀원 수", min_value=2, max_value=8, value=4)
    selected_roles = st.multiselect(
        "사용할 역할 선택",
        ROLES_BY_PROJECT[project_type],
        default=ROLES_BY_PROJECT[project_type]
    )
    st.markdown("---")
    st.markdown("### 안내")
    st.markdown(
        "- 선호 역할은 가산점\n"
        "- 비선호 역할은 감점\n"
        "- 업무량이 적게 배정된 팀원을 우선 고려\n"
        "- 결과는 자동 배정안이며, 팀 내 합의로 조정 가능"
    )

if not selected_roles:
    st.warning("왼쪽 사이드바에서 최소 1개 이상의 역할을 선택해주세요.")
    st.stop()

st.subheader("1) 팀원 정보 입력")

members = []
with st.form("team_form", clear_on_submit=False):
    for i in range(team_size):
        st.markdown(f"### 팀원 {i+1}")
        c1, c2 = st.columns([1, 1])

        with c1:
            name = st.text_input(f"이름", key=f"name_{i}", placeholder=f"예: 팀원{i+1}")
            preferred = st.multiselect(
                f"선호 역할",
                selected_roles,
                key=f"preferred_{i}"
            )

        with c2:
            avoided = st.multiselect(
                f"비선호 역할",
                selected_roles,
                key=f"avoided_{i}"
            )
            capacity = st.number_input(
                f"가능 업무량 (1~5)",
                min_value=1,
                max_value=5,
                value=3,
                step=1,
                key=f"capacity_{i}"
            )

        members.append({
            "name": name.strip() if name else f"팀원{i+1}",
            "preferred": preferred,
            "avoided": avoided,
            "capacity": capacity
        })

    submitted = st.form_submit_button("역할 자동 배정하기")

def calculate_score(member, role, current_load, max_load):
    score = 0

    if role in member["preferred"]:
        score += 4
    if role in member["avoided"]:
        score -= 4

    score += max(0, 3 - current_load.get(member["name"], 0)) * 1.5

    remaining_capacity = member["capacity"] - current_load.get(member["name"], 0)
    score += remaining_capacity * 1.2

    if current_load.get(member["name"], 0) >= member["capacity"]:
        score -= 3

    return score

def assign_roles(members, roles):
    assignments = []
    current_load = {m["name"]: 0 for m in members}
    member_task_map = {m["name"]: [] for m in members}

    for role in roles:
        scored = []
        for member in members:
            score = calculate_score(member, role, current_load, max_load=5)
            scored.append((member, score))

        scored.sort(key=lambda x: (-x[1], current_load[x[0]["name"]], x[0]["name"]))
        chosen_member, best_score = scored[0]

        reason_parts = []
        if role in chosen_member["preferred"]:
            reason_parts.append("선호 역할 반영")
        if role in chosen_member["avoided"]:
            reason_parts.append("비선호이지만 대체 인원 부족")
        if current_load[chosen_member["name"]] == 0:
            reason_parts.append("현재 업무량이 낮음")
        elif current_load[chosen_member["name"]] < chosen_member["capacity"]:
            reason_parts.append("업무량 여유가 있음")
        else:
            reason_parts.append("전체 균형을 고려한 배정")

        current_load[chosen_member["name"]] += 1
        member_task_map[chosen_member["name"]].append(role)

        assignments.append({
            "역할": role,
            "담당자": chosen_member["name"],
            "배정 이유": ", ".join(reason_parts),
            "세부 설명": ROLE_DESCRIPTIONS.get(role, "-")
        })

    member_rows = []
    for m in members:
        assigned_roles = member_task_map[m["name"]]
        load = len(assigned_roles)
        member_rows.append({
            "이름": m["name"],
            "맡은 역할": ", ".join(assigned_roles) if assigned_roles else "-",
            "업무량": load,
            "업무량 한도": m["capacity"],
            "선호 반영 수": sum(1 for r in assigned_roles if r in m["preferred"])
        })

    return pd.DataFrame(assignments), pd.DataFrame(member_rows), current_load, member_task_map

def generate_summary(member_task_map):
    parts = []
    for name, roles in member_task_map.items():
        if roles:
            parts.append(f"{name}은(는) {', '.join(roles)} 역할을 맡습니다")
        else:
            parts.append(f"{name}은(는) 현재 배정된 역할이 없습니다")
    return " / ".join(parts) + "."

if submitted:
    duplicate_names = [m["name"] for m in members]
    if len(set(duplicate_names)) != len(duplicate_names):
        st.error("팀원 이름이 중복되었습니다. 각 팀원의 이름을 다르게 입력해주세요.")
        st.stop()

    role_df, member_df, current_load, member_task_map = assign_roles(members, selected_roles)

    st.markdown("---")
    st.subheader("2) 역할 분담 결과")

    total_roles = len(selected_roles)
    max_load = max(current_load.values()) if current_load else 0
    min_load = min(current_load.values()) if current_load else 0
    balance_score = round(100 - ((max_load - min_load) / max(1, total_roles)) * 100, 1)
    preferred_hits = int(member_df["선호 반영 수"].sum())

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("총 팀원 수", f"{team_size}명")
    m2.metric("배정된 역할 수", f"{total_roles}개")
    m3.metric("최대 개인 업무량", f"{max_load}개")
    m4.metric("역할 균형 점수", f"{max(balance_score, 0)}점")

    st.markdown("### 역할별 배정표")
    st.dataframe(role_df, use_container_width=True, hide_index=True)

    st.markdown("### 팀원별 업무 현황")
    st.dataframe(member_df, use_container_width=True, hide_index=True)

    st.markdown("### 업무량 분포")
    chart_df = member_df[["이름", "업무량"]].set_index("이름")
    st.bar_chart(chart_df)

    st.markdown("### 해석")
    st.info(
        f"총 {total_roles}개의 역할이 배정되었고, 선호 역할 반영 횟수는 {preferred_hits}회입니다. "
        f"가장 바쁜 팀원은 {max_load}개의 역할을 맡았으며, 현재 계산 기준 역할 균형 점수는 {max(balance_score, 0)}점입니다."
    )

    st.markdown("### 공유용 요약문")
    summary_text = generate_summary(member_task_map)
    st.text_area("복사해서 단톡방/노션에 공유하세요", value=summary_text, height=120)

    st.markdown("### 활용 팁")
    st.markdown(
        "- 발표형 과제라면 `발표`, `PPT/디자인`, `자료조사` 역할의 선호도를 더 중요하게 입력하세요.\n"
        "- 개발형 과제라면 `개발`, `기획`, `발표` 역할을 중심으로 나누는 것이 좋습니다.\n"
        "- 결과가 마음에 들지 않으면 선호/비선호 역할을 조금 수정해 다시 배정해보세요."
    )

else:
    st.markdown("---")
    st.subheader("2) 미리보기")
    col1, col2 = st.columns([1.2, 1])

    with col1:
        st.markdown(
            """
            이 앱은 팀원별 선호 역할과 업무 가능량을 입력받아 자동으로 역할을 배정합니다.

            **대시보드에서 확인할 수 있는 정보**
            - 역할별 담당자
            - 팀원별 업무량
            - 역할 균형 점수
            - 공유용 요약 문장
            """
        )

    with col2:
        preview_df = pd.DataFrame({
            "역할": selected_roles[:min(4, len(selected_roles))],
            "예시 담당자": [f"팀원{i+1}" for i in range(min(4, len(selected_roles)))]
        })
        st.dataframe(preview_df, use_container_width=True, hide_index=True)