import streamlit as st
import requests
import numpy as np
from datetime import datetime

# ------------------------------------------------------------------
# [보안 및 데이터 저장] 가상 데이터베이스 (앱이 켜져 있는 동안 메모리에 유지)
# ------------------------------------------------------------------
if "use_count" not in st.session_state:
    st.session_state.use_count = 0  # 사용자의 무료 사용 횟수 카운트
if "is_premium" not in st.session_state:
    st.session_state.is_premium = False  # 유료 회원 가입 여부
if "monthly_fee" not in st.session_state:
    st.session_state.monthly_fee = 5500  # [관리자 설정] 기본 월 결제 금액

# ------------------------------------------------------------------
# 앱 상단 디자인 구성
# ------------------------------------------------------------------
st.set_page_config(page_title="명리·주역 프리미엄 로또 AI", page_icon="🔮", layout="wide")

# 사이드바 (왼쪽 메뉴 공간) - 일반 사용자와 관리자 기능 분리
st.sidebar.title("⚙️ 메뉴 및 설정")
menu_choice = st.sidebar.radio("원하는 기능을 선택하세요", ["🔮 로또 번호 추출기", "👑 관리자 전용 모드"])

# ==================================================================
# [메뉴 1] 로또 번호 추출기 화면 (일반 사용자 화면)
# ==================================================================
if menu_choice == "🔮 로또 번호 추출기":
    st.title("🔮 명리 · 주역 로또 프리미엄 매칭 시스템")
    st.write("최근 12회차 데이터와 주역 64괘 수리를 융합하여 기세가 강한 조합을 추출합니다.")
    
    # 상단에 사용자의 현재 이용 상태 표시 바
    if st.session_state.is_premium:
        st.success("👑 프리미엄 정기구독 회원입니다. 무제한 이용이 가능합니다!")
    else:
        left_uses = max(0, 5 - st.session_state.use_count)
        st.warning(f"📢 현재 무료 체험 중입니다. (남은 무료 횟수: {left_uses}회 / 5회)")

    st.write("---")

    # 5회 무료 사용이 끝났고, 아직 결제를 안 한 경우 -> 결제 유도 화면 강제 고정
    if st.session_state.use_count >= 5 and not st.session_state.is_premium:
        st.error("🚫 무료 체험 5회를 모두 사용하셨습니다! 지속적인 이용을 위해 회원가입 및 구독이 필요합니다.")
        st.subheader(f"💳 프리미엄 가입 안내 (월 {st.session_state.monthly_fee:,}원)")
        st.write("아래 원하시는 간편결제 수단을 선택하여 결제하시면 즉시 자동 회원가입 및 승인이 완료됩니다.")
        
        pay_col1, pay_col2 = st.columns(2)
        with pay_col1:
            # 실무에서는 카카오페이/네이버페이 비즈니스 신청 후 받은 결제 주소(URL)를 적어 넣는 곳입니다.
            if st.button("💛 카카오 Pay로 1초 결제하기", use_container_width=True):
                st.session_state.is_premium = True
                st.toast("카카오페이 결제가 완료되어 프리미엄 회원으로 전환되었습니다!")
                st.rerun()
        with pay_col2:
            if st.button("💚 네이버 Pay로 안전 결제하기", use_container_width=True):
                st.session_state.is_premium = True
                st.toast("네이버페이 결제가 완료되어 프리미엄 회원으로 전환되었습니다!")
                st.rerun()

    # 이용 권한이 있는 경우 (5회 미만 사용했거나 유료 회원인 경우) -> 정상 서비스 노출
    else:
        col1, col2 = st.columns(2)
        with col1:
            selected_date = st.date_input("📅 추첨 일자를 선택해 주세요.")
        with col2:
            st.text_input("⏰ 추첨 예정 시각 (고정)", value="20:35", disabled=True)

        # 로또 핵심 연산 함수들 내부 정의
        def get_lotto_numbers(draw_no):
            try:
                res = requests.get(f"https://www.dhlottery.co.kr/common.do?method=getLottoNumber&drwNo={draw_no}").json()
                if res.get("returnValue") == "success":
                    return [res["drwtNo1"], res["drwtNo2"], res["drwtNo3"], res["drwtNo4"], res["drwtNo5"], res["drwtNo6"]]
            except: pass
            return None

        def analyze_recent_draws(current_draw):
            frequency = {i: 0 for i in range(1, 46)}
            for draw in range(max(1, current_draw - 12 + 1), current_draw + 1):
                numbers = get_lotto_numbers(draw)
                if numbers:
                    for num in numbers: frequency[num] += 1
            return [n for n, c in frequency.items() if c == 0], [n for n, c in frequency.items() if c == 1], [n for n, c in frequency.items() if c == 2]

        def extract_7_strong_energies(target_date):
            fixed_hour, fixed_minute = 20, 35
            y, m, d = target_date.year % 10, target_date.month, target_date.day
            upper = (y + m + d) % 8 or 8
            lower = (y + m + d + fixed_hour + fixed_minute) % 8 or 8
            gwe_64 = ((upper - 1) * 8) + lower
            dong_hyo = (y + m + d + fixed_hour + fixed_minute) % 6 or 6
            hyo_384 = ((gwe_64 - 1) * 6) + dong_hyo
            base_num = (gwe_64 + hyo_384) % 45 + 1
            
            strong_7 = []
            seed = base_num
            while len(strong_7) < 7:
                calc = (seed * gwe_64 + hyo_384) % 45 + 1
                if calc not in strong_7: strong_7.append(calc)
                seed += 1
            return gwe_64, hyo_384, base_num, sorted(strong_7)

        def match_and_replace(strong_7, p0, p1, p2):
            valid_pool = sorted(list(set(p0 + p1 + p2)))
            final_matched = []
            for target in strong_7:
                if target in valid_pool:
                    final_matched.append(target)
                else:
                    closest = min(valid_pool, key=lambda x: abs(x - target))
                    final_matched.append(closest)
            return sorted(list(set(final_matched)))

        # [번호 추출 버튼 클릭 작동]
        if st.button("🔮 프리미엄 명리·주역 10세트 조합 추출", type="primary"):
            # 무료 사용자일 때만 카운트 1씩 증가
            if not st.session_state.is_premium:
                st.session_state.use_count += 1
            
            with st.spinner("최신 데이터 및 주역 괘상을 융합하는 중..."):
                p0, p1, p2 = analyze_recent_draws(1220) # 1220회 예시 기준 데이터 로드
                gwe, hyo, base, raw_strong_7 = extract_7_strong_energies(selected_date)
                refined_core_pool = match_and_replace(raw_strong_7, p0, p1, p2)
                
                st.success("우주의 수리 기운 매칭 완료!")
                st.info(f"✨ **주역 분석:** 제 {gwe}괘상 / 제 {hyo}효수 연동 \n\n🎯 **0·1·2회차 풀 동조화 수리:** {', '.join(map(str, refined_core_pool))}")
                
                st.write("### 🍀 명리·주역 최종 융합 추천 10세트")
                for i in range(1, 11):
                    game_set = set()
                    available_core = [n for n in refined_core_pool if n not in game_set]
                    if len(available_core) >= 4:
                        game_set.update(np.random.choice(available_core, 4, replace=False))
                    else:
                        game_set.update(available_core)
                    
                    total_valid = p0 + p1 + p2
                    while len(game_set) < 6:
                        remains = [x for x in total_valid if x not in game_set]
                        game_set.add(int(np.random.choice(remains)))
                        
                    balls = " ".join([f"[{num}]" for num in sorted(list(game_set))])
                    st.write(f"**진(珍) 세트 {i:02d} :** {balls}")

# ==================================================================
# [메뉴 2] 관리자 전용 모드 화면 (어드민 패널)
# ==================================================================
elif menu_choice == "👑 관리자 전용 모드":
    st.title("👑 앱 관리자 시스템 패널")
    st.write("앱의 결제 조건 및 요금을 실시간으로 변경하고 모니터링할 수 있는 백오피스 공간입니다.")
    st.write("---")
    
    # 보안을 위한 비밀번호 입력창 설치
    admin_password = st.text_input("🔑 관리자 암호를 입력하세요.", type="password")
    
    # 비밀번호가 일치할 때만 관리자 기능 활성화 (초기 비밀번호: 1234)
    if admin_password == "1234":
        st.success("🔓 관리자 인증에 성공했습니다.")
        
        st.subheader("📊 실시간 매출 및 결제 조건 수정")
        # 1. 결제 금액 수정 기능
        new_fee = st.number_input("💰 월 정기구독 결제 금액 설정 (원 단위)", value=st.session_state.monthly_fee, step=500)
        
        if st.button("💾 변경된 결제 조건 적용하기"):
            st.session_state.monthly_fee = new_fee
            st.success(f"결제 조건이 월 {new_fee:,}원으로 즉시 변경 적용되었습니다!")
            
        st.write("---")
        st.subheader("👥 시뮬레이션 데이터 초기화 (테스트용)")
        # 무료 횟수나 회원 상태를 강제로 리셋하는 기능 (관리자용)
        if st.button("🔄 전체 무료 사용 카운트 초기화 (0회로 리셋)"):
            st.session_state.use_count = 0
            st.session_state.is_premium = False
            st.toast("이용 기록이 정상적으로 초기화되었습니다.")
            st.rerun()
            
    elif admin_password != "":
        st.error("❌ 비밀번호가 올바르지 않습니다. 접근 권한이 거부되었습니다.")
