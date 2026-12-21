/* NOAH Daily — data.js
 * 앱 전반의 상수와 기본 데이터(캐릭터, 상점, 업적, 보상, 레벨, 기분, 카테고리, 설정 기본값)
 * 빌드 도구 없이 동작하도록 전역 네임스페이스(ND)에 붙입니다.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};

  ND.APP = {
    name: 'NOAH Daily',
    shortName: 'NOAH',
    tagline: '오늘의 작은 실천이 나와 캐릭터를 함께 성장시킨다',
    version: '1.27.0',
    schemaVersion: 2,
    storageKey: 'noah-daily.state.v1',
    backupKey: 'noah-daily.backup.v1',
    backupMetaKey: 'noah-daily.backup-meta.v1',
    fontKey: 'noah-daily.font.v1',   // 1.24.0 글자 크기 — 상태·백업과 별도 키(기기 화면 설정)
    tmpKey: 'noah-daily.state.tmp',
    backupTag: 'noah-daily-backup',
    backupFormat: 1
  };

  /* ── 컬러 팔레트 (앱 테마) ───────────────────────────── */
  ND.PALETTES = {
    peach: {
      id: 'peach', name: '웜 피치', desc: '따뜻하고 포근한 기본 테마',
      light: { brand: '#E8927C', strong: '#D0705A', soft: '#FBE6DC', tint: '#FFF4EE', ink: '#7A4A3B', onBrand: '#FFFFFF' },
      dark: { brand: '#F0A891', strong: '#F5BCA9', soft: 'rgba(240,168,145,0.18)', tint: 'rgba(240,168,145,0.10)', ink: '#FFD9C9', onBrand: '#3A241D' }
    },
    mint: {
      id: 'mint', name: '민트 브리즈', desc: '맑고 산뜻한 민트 테마',
      light: { brand: '#5FB394', strong: '#3F9A7B', soft: '#DCF1E8', tint: '#F0FAF5', ink: '#2F5E4D', onBrand: '#FFFFFF' },
      dark: { brand: '#79C7A9', strong: '#9BD9C1', soft: 'rgba(121,199,169,0.18)', tint: 'rgba(121,199,169,0.10)', ink: '#CCEEDF', onBrand: '#173A2E' }
    },
    lavender: {
      id: 'lavender', name: '라벤더 꿈', desc: '은은하고 차분한 라벤더 테마',
      light: { brand: '#9A8CD8', strong: '#7C6CC2', soft: '#E9E3F9', tint: '#F5F2FD', ink: '#4C4278', onBrand: '#FFFFFF' },
      dark: { brand: '#B0A3E8', strong: '#C4B9F2', soft: 'rgba(176,163,232,0.18)', tint: 'rgba(176,163,232,0.10)', ink: '#DDD5FB', onBrand: '#2A2350' }
    },
    sky: {
      id: 'sky', name: '스카이 블루', desc: '깨끗하고 시원한 하늘 테마',
      light: { brand: '#6BA3DA', strong: '#4885C2', soft: '#DEEBF8', tint: '#F0F6FC', ink: '#32536F', onBrand: '#FFFFFF' },
      dark: { brand: '#8AB9E8', strong: '#A6CCF1', soft: 'rgba(138,185,232,0.18)', tint: 'rgba(138,185,232,0.10)', ink: '#D3E7F9', onBrand: '#15324B' }
    },
    rose: {
      id: 'rose', name: '로즈 티', desc: '부드럽고 사랑스러운 로즈 테마',
      light: { brand: '#E2839A', strong: '#C9637C', soft: '#FBDEE5', tint: '#FFF1F4', ink: '#783848', onBrand: '#FFFFFF' },
      dark: { brand: '#EF9CAF', strong: '#F5B4C3', soft: 'rgba(239,156,175,0.18)', tint: 'rgba(239,156,175,0.10)', ink: '#FFD8E1', onBrand: '#3D1B24' }
    },
    christmas: {
      id: 'christmas', name: '크리스마스', desc: '홀리 레드와 눈 내린 12월',
      light: { brand: '#C8485C', strong: '#A83345', soft: '#FBE0E4', tint: '#FFF1F3', ink: '#7A2534', onBrand: '#FFFFFF' },
      dark: { brand: '#E48A98', strong: '#EFA9B4', soft: 'rgba(228,138,152,0.18)', tint: 'rgba(228,138,152,0.10)', ink: '#FFD7DD', onBrand: '#3A121A' }
    },
    winter: {
      id: 'winter', name: '한겨울', desc: '눈과 얼음빛의 차분한 겨울',
      light: { brand: '#6C8FAE', strong: '#4C7091', soft: '#DEE9F2', tint: '#F1F6FA', ink: '#2F4A61', onBrand: '#FFFFFF' },
      dark: { brand: '#9BBCD6', strong: '#B8D3E8', soft: 'rgba(155,188,214,0.18)', tint: 'rgba(155,188,214,0.10)', ink: '#DCEBF7', onBrand: '#16303F' }
    },
    blossom: {
      id: 'blossom', name: '벚꽃', desc: '꽃잎이 흩날리는 봄빛',
      light: { brand: '#E07C9E', strong: '#C25E81', soft: '#FBDCE6', tint: '#FFF0F5', ink: '#7B2E48', onBrand: '#FFFFFF' },
      dark: { brand: '#EA9DB5', strong: '#F2B6C8', soft: 'rgba(234,157,181,0.18)', tint: 'rgba(234,157,181,0.10)', ink: '#FFD9E4', onBrand: '#3D1725' }
    },
    sea: {
      id: 'sea', name: '바다', desc: '파도와 모래빛의 여름',
      light: { brand: '#3C9EB0', strong: '#2A7F8F', soft: '#D8F0F4', tint: '#EFFAFB', ink: '#1E5560', onBrand: '#FFFFFF' },
      dark: { brand: '#63BCC9', strong: '#8ED3DD', soft: 'rgba(99,188,201,0.18)', tint: 'rgba(99,188,201,0.10)', ink: '#CFF0F5', onBrand: '#0C2E34' }
    },
    starnight: {
      id: 'starnight', name: '별밤', desc: '깊은 남색 밤하늘',
      light: { brand: '#5B5AA6', strong: '#434187', soft: '#E1E0F6', tint: '#F3F3FC', ink: '#33326A', onBrand: '#FFFFFF' },
      dark: { brand: '#9A97DC', strong: '#B4B1EA', soft: 'rgba(154,151,220,0.18)', tint: 'rgba(154,151,220,0.10)', ink: '#DEDCFA', onBrand: '#1D1B45' }
    }
  };

  /* ── 연말 시즌 상수 ─────────────────────────────────── */
  /* 12월~1월에만 결산 카드가 보입니다. 해가 바뀌면 이 두 값만 고치면 돼요. */
  ND.SEASON = {
    reviewYear: 2026,
    goalYear: 2027,
    fromMonth: 12,
    toMonth: 1
  };

  /* ── 2027 목표 ─────────────────────────────────────── */
  ND.GOAL_LIMIT = 3;
  ND.GOAL_DEFAULT_DUE = '2027-12-31';

  /* ── 습관 반복 요일 프리셋 ─────────────────────────── */
  ND.HABIT_PRESETS = [
    { id: 'daily', label: '매일', days: [0, 1, 2, 3, 4, 5, 6], desc: '매일 챙겨요' },
    { id: 'weekday', label: '평일', days: [1, 2, 3, 4, 5], desc: '월~금만' },
    { id: 'weekend', label: '주말', days: [0, 6], desc: '토·일만' }
  ];

  /* ── 쓰다듬기·가구 터치 반응 대사 ──────────────────── */
  ND.PAT_LINES = {
    hint: '저를 쓰다듬거나 방의 가구를 눌러 보세요.',
    char: [
      '히히, 간지러워요!',
      '조금 더 쓰다듬어 주세요.',
      '기분이 몽글몽글해졌어요.',
      '오늘도 제가 옆에 있을게요.',
      '따뜻한 손길, 최고예요!',
      '머리카락이 복슬복슬해졌어요.'
    ],
    bed: ['폭신폭신, 여기서 낮잠 자고 싶어요.', '이불 냄새가 좋아요.', '밤에 푹 자고 일어났어요!'],
    desk: ['책상 위가 반짝반짝 정리됐어요.', '여기 앉으면 집중이 잘 돼요.', '오늘 할 일을 여기에 적어 둘까요?'],
    chair: ['의자가 몸에 쏙 맞아요.', '앉아서 잠깐 쉬어갈까요?'],
    light: ['불을 켜니 방이 포근해졌어요.', '은은한 빛이 좋아요.', '밤에도 이 정도면 충분해요.'],
    decorA: ['초록이가 오늘도 쑥쑥 자랐어요.', '잎에 물방울이 맺혔어요.', '방에 생기가 돌아요!'],
    decorB: ['이 친구는 항상 여기 있어요.', '살짝 안아 봤어요.', '귀여운 친구를 만지작만지작.'],
    generic: ['방이 아늑해요.', '여기도 마음에 들어요!']
  };

  /* 추천 습관 템플릿 (한 탭으로 습관에 추가) */
  ND.HABIT_TEMPLATES = [
    { id: 'water', title: '물 2L 마시기', category: 'health', days: [0, 1, 2, 3, 4, 5, 6], emoji: '💧', desc: '하루 두 리터, 조금씩 나눠서' },
    { id: 'walk30', title: '30분 걷기', category: 'health', days: [0, 1, 2, 3, 4, 5, 6], emoji: '🚶', desc: '짧아도 매일 밖으로' },
    { id: 'read10', title: '책 10쪽 읽기', category: 'self', days: [0, 1, 2, 3, 4, 5, 6], emoji: '📖', desc: '10쪽이면 충분해요' },
    { id: 'diary', title: '한 줄 일기 쓰기', category: 'self', days: [0, 1, 2, 3, 4, 5, 6], emoji: '✍️', desc: '한 줄이면 오늘을 붙잡을 수 있어요' },
    { id: 'sleep12', title: '12시 전에 잠들기', category: 'health', days: [0, 1, 2, 3, 4, 5, 6], emoji: '🌙', desc: '잠이 제일 좋은 회복' },
    { id: 'stretch', title: '아침 스트레칭', category: 'health', days: [1, 2, 3, 4, 5], emoji: '🧘', desc: '일어나서 5분이면 충분해요' },
    { id: 'thanks', title: '감사 한 줄 남기기', category: 'self', days: [0, 1, 2, 3, 4, 5, 6], emoji: '🙏', desc: '작은 것 하나에 고마움' },
    { id: 'vitamin', title: '영양제 챙겨 먹기', category: 'health', days: [0, 1, 2, 3, 4, 5, 6], emoji: '💊', desc: '잊지 않게 두고 보이게' },
    { id: 'tidy10', title: '10분 정리 정돈', category: 'home', days: [0, 1, 2, 3, 4, 5, 6], emoji: '🧺', desc: '한 곳씩만 정리해도 좋아요' },
    { id: 'study30', title: '30분 공부하기', category: 'work', days: [1, 2, 3, 4, 5], emoji: '📚', desc: '매일 같은 시간에' },
    { id: 'sun15', title: '햇빛 15분 쬐기', category: 'health', days: [0, 1, 2, 3, 4, 5, 6], emoji: '☀️', desc: '낮에 잠깐 바깥 공기' },
    { id: 'noscreen', title: '자기 전 화면 줄이기', category: 'health', days: [0, 1, 2, 3, 4, 5, 6], emoji: '📵', desc: '잠들기 30분은 쉬어가요' }
  ];

  /* ── 5종 캐릭터 ─────────────────────────────────────── */
  ND.CHARACTERS = [
    {
      id: 'rabbit',
      species: '토끼',
      defaultName: '몽글',
      personality: '밝고 긍정적',
      feature: '긴 귀, 둥근 얼굴, 활발한 움직임',
      emotion: '기쁨과 설렘',
      colors: {
        fur: '#FFF2E9', furShade: '#F3DED1', earInner: '#F8C4C9', belly: '#FFFBF7',
        nose: '#E88E9C', line: '#7A5A4C', cheek: '#F7B3B8'
      },
      lines: {
        greet: ['오늘도 만나서 반가워요!', '기다리고 있었어요, 기헌님!', '새로운 하루가 시작됐어요!'],
        done: ['우와, 해냈어요! 최고예요!', '하나씩 쌓이고 있어요!', '짜잔! 또 해냈네요!'],
        levelup: ['어? 몸이 반짝반짝해요!', '함께 자라는 중이에요!'],
        idle: ['오늘의 작은 실천, 같이 해봐요.', '물 한 잔 마시고 시작할까요?'],
        comfort: ['괜찮아요. 천천히 해도 돼요.', '오늘은 조금 쉬어가도 괜찮아요.'],
        empty: ['오늘은 아직 비어 있어요. 하나만 적어볼까요?'],
        shop: ['이거 정말 잘 어울릴 것 같아요!'],
        review: ['한 해 동안 쌓인 실천이 반짝반짝 빛나요!', '2026년의 우리, 정말 잘했어요. 2027년도 함께해요!']
      }
    },
    {
      id: 'cat',
      species: '고양이',
      defaultName: '나비',
      personality: '차분하고 독립적',
      feature: '작은 귀, 긴 꼬리, 여유로운 표정',
      emotion: '만족과 휴식',
      colors: {
        fur: '#F4E6D8', furShade: '#E3CDBA', earInner: '#F2BFC0', belly: '#FFF9F2',
        nose: '#DE9AA0', line: '#6F5646', cheek: '#F1BFC2'
      },
      lines: {
        greet: ['어서 와요. 오늘도 조용히 함께해요.', '기다렸어요. 햇살이 좋네요.', '안녕. 오늘은 어떤 하루예요?'],
        done: ['잘했어요. 아주 느긋하게요.', '해내는 모습, 보기 좋아요.', '흠, 꽤 멋진걸요?'],
        levelup: ['조금 더 자랐네요. 나쁘지 않아요.'],
        idle: ['창밖 잠깐 보고, 다시 해볼까요.', '서두르지 않아도 괜찮아요.'],
        comfort: ['오늘은 아무것도 안 해도 괜찮아요.', '옆에 있어줄게요.'],
        empty: ['비어 있는 하루도 괜찮아요. 하나만 골라볼까요?'],
        shop: ['이건 좀 마음에 드네요.'],
        review: ['조용히 쌓인 하루들이 모여 한 해가 됐네요.', '잘 쉬고 잘 해낸 한 해였어요.']
      }
    },
    {
      id: 'dog',
      species: '강아지',
      defaultName: '콩이',
      personality: '친근하고 열정적',
      feature: '흔들리는 꼬리, 밝은 미소',
      emotion: '응원과 행복',
      colors: {
        fur: '#F3D3B2', furShade: '#DFB68C', earInner: '#E9B79A', belly: '#FFF4E6',
        nose: '#7B5A45', line: '#6B4A35', cheek: '#F3A99E', muzzle: '#FFF8F0'
      },
      lines: {
        greet: ['기헌님! 왔어요! 기다렸어요!', '오늘도 같이 힘내봐요!', '안녕안녕! 꼬리가 멈추질 않아요!'],
        done: ['와! 해냈다! 진짜 멋져요!', '멍! 축하해요!', '하나 더 해볼까요?'],
        levelup: ['우리 엄청 자랐어요! 멍!'],
        idle: ['오늘의 첫 할 일, 같이 가요!'],
        comfort: ['괜찮아요! 제가 옆에 있을게요.', '토닥토닥. 힘내요!'],
        empty: ['오늘 할 일을 하나 적어볼까요? 기다릴게요!'],
        shop: ['우와, 이거 사요?! 좋아요!'],
        review: ['한 해 동안 같이 많이 뛰었어요! 최고예요!', '2027년에도 꼬리 흔들며 기다릴게요!']
      }
    },
    {
      id: 'bear',
      species: '곰',
      defaultName: '곰탱',
      personality: '따뜻하고 든든함',
      feature: '둥근 몸, 포근한 이미지',
      emotion: '안정과 위로',
      colors: {
        fur: '#DEBB98', furShade: '#C9A17C', earInner: '#E7BFA4', belly: '#F7E6D2',
        nose: '#6B4B38', line: '#5E4230', cheek: '#E8A593', muzzle: '#F9EADB'
      },
      lines: {
        greet: ['어서 오세요. 따뜻하게 맞아줄게요.', '오늘도 잘 지냈어요?', '천천히 와도 괜찮아요.'],
        done: ['잘했어요. 정말 든든해요.', '한 걸음 더 나아갔네요.', '포옹해드릴게요!'],
        levelup: ['우리가 함께 자랐어요. 고마워요.'],
        idle: ['한숨 고르고, 하나씩 해봐요.'],
        comfort: ['괜찮아요. 여기 앉아서 쉬어요.', '다 잘될 거예요.'],
        empty: ['아무것도 없으면, 오늘 하나만 골라볼까요?'],
        shop: ['이거 참 포근해 보이네요.'],
        review: ['한 해를 무사히 보냈어요. 정말 든든한 일이에요.', '천천히 걸어온 길이 참 길고 따뜻했어요.']
      }
    },
    {
      id: 'fox',
      species: '여우',
      defaultName: '여울',
      personality: '호기심 많고 영리함',
      feature: '뾰족한 귀, 풍성한 꼬리',
      emotion: '자신감과 집중',
      colors: {
        fur: '#F3AE78', furShade: '#DE9155', earInner: '#F7C9A4', belly: '#FFF7EC',
        nose: '#5C4033', line: '#5C4033', cheek: '#F29B87', tip: '#5E463A', muzzle: '#FFF8EE'
      },
      lines: {
        greet: ['왔네요! 오늘은 뭘 해볼까요?', '흥미로운 하루가 될 것 같아요.', '준비됐어요? 저는 준비됐어요!'],
        done: ['완벽해요. 아주 영리하네요.', '이 속도라면 금방이에요!', '해냈네요. 박수!'],
        levelup: ['성장했어요! 다음 목표도 보여요.'],
        idle: ['가장 중요한 하나부터 시작해요.'],
        comfort: ['잠깐 쉬어요. 머리가 복잡할 땐 그래요.', '괜찮아요. 제가 도울게요.'],
        empty: ['오늘의 목표가 없네요. 하나 정해볼까요?'],
        shop: ['이 정도면 충분히 값어치 있어요.'],
        review: ['한 해의 기록을 보니 다음 목표가 벌써 보여요!', '2027년엔 더 멀리 가볼까요? 준비됐어요!']
      }
    }
  ];

  ND.characterById = function (id) {
    for (var i = 0; i < ND.CHARACTERS.length; i++) {
      if (ND.CHARACTERS[i].id === id) return ND.CHARACTERS[i];
    }
    return ND.CHARACTERS[0];
  };

  /* ── 기분 5단계 ─────────────────────────────────────── */
  ND.MOODS = [
    { value: 5, label: '매우 좋음', short: '최고', emoji: '😄', color: '#F2B45F', face: 'joy' },
    { value: 4, label: '좋음', short: '좋음', emoji: '🙂', color: '#8FC7A4', face: 'happy' },
    { value: 3, label: '보통', short: '보통', emoji: '😐', color: '#9FB6C9', face: 'calm' },
    { value: 2, label: '나쁨', short: '나쁨', emoji: '🙁', color: '#B7A7C9', face: 'sad' },
    { value: 1, label: '매우 나쁨', short: '힘듦', emoji: '😢', color: '#9C8FA8', face: 'down' }
  ];

  ND.moodByValue = function (v) {
    for (var i = 0; i < ND.MOODS.length; i++) if (ND.MOODS[i].value === Number(v)) return ND.MOODS[i];
    return null;
  };

  /* ── 중요도 ─────────────────────────────────────────── */
  ND.PRIORITIES = [
    { id: 'normal', label: '보통', xp: 10, points: 5, color: '#9FB6C9' },
    { id: 'important', label: '중요', xp: 20, points: 8, color: '#F2B45F' },
    { id: 'hard', label: '어려움', xp: 30, points: 12, color: '#E8927C' }
  ];

  ND.priorityById = function (id) {
    for (var i = 0; i < ND.PRIORITIES.length; i++) if (ND.PRIORITIES[i].id === id) return ND.PRIORITIES[i];
    return ND.PRIORITIES[0];
  };

  /* ── 카테고리 ───────────────────────────────────────── */
  ND.CATEGORIES = [
    { id: 'work', label: '일·공부', icon: '📚' },
    { id: 'health', label: '건강', icon: '🌿' },
    { id: 'home', label: '집안일', icon: '🧺' },
    { id: 'self', label: '자기계발', icon: '✨' },
    { id: 'social', label: '약속', icon: '💌' },
    { id: 'etc', label: '기타', icon: '🫧' }
  ];

  ND.categoryById = function (id) {
    for (var i = 0; i < ND.CATEGORIES.length; i++) if (ND.CATEGORIES[i].id === id) return ND.CATEGORIES[i];
    return ND.CATEGORIES[ND.CATEGORIES.length - 1];
  };

  /* ── 집중 타이머 프리셋 ──────────────────────────────── */
  ND.FOCUS_PRESETS = [
    { id: 'focus25', min: 25, kind: 'focus', label: '25분 집중', short: '25분' },
    { id: 'focus15', min: 15, kind: 'focus', label: '15분 집중', short: '15분' },
    { id: 'break5', min: 5, kind: 'break', label: '5분 휴식', short: '5분' }
  ];

  ND.focusPresetById = function (id) {
    for (var i = 0; i < ND.FOCUS_PRESETS.length; i++) if (ND.FOCUS_PRESETS[i].id === id) return ND.FOCUS_PRESETS[i];
    return ND.FOCUS_PRESETS[0];
  };

  ND.FOCUS_LINES = {
    focus: ['집중 완료! 스스로 약속을 지켰어요.', '집중한 시간을 통째로 채웠어요. 멋져요!', '집중력이 반짝였어요. 잘했어요!'],
    break: ['휴식 완료! 다시 힘내 볼까요?', '잠깐 쉬었으니 머리가 맑아졌어요.', '쉬는 것도 실천이에요. 좋아요!']
  };

  /* ── 집중 기록 (1.17.0) — 완료한 집중 세션만 state.focusLog에 최근 500개까지 ── */
  ND.FOCUS_LOG_LIMIT = 500;
  ND.FOCUS_LOG_MINUTES_MAX = 1440;

  /* ── 기록 검색 (1.18.0) — 일기(log.note)·할 일(제목·단계·메모)·습관 이름을 최신 날짜순으로 찾기 ── */
  ND.SEARCH_LIMIT = 100;       // 한 번에 보여 주는 최대 결과 수 (개수는 전체를 셈)
  ND.SEARCH_SNIPPET = 72;      // 일기·메모에서 일치 부분이 드러나게 잘라 보여 줄 글자 수

  /* ── 추천 루틴 팩 (한 번 탭하면 3종을 한꺼번에) ─────── */
  ND.ROUTINE_PACKS = [
    {
      id: 'morning', icon: '☀️', name: '모닝 루틴', desc: '하루를 여는 3가지',
      items: [
        { title: '물 한 잔 마시기', category: 'health', priority: 'normal', time: '07:00' },
        { title: '5분 스트레칭', category: 'health', priority: 'normal', time: '07:10' },
        { title: '오늘 할 일 3개 정하기', category: 'self', priority: 'important', time: '07:20' }
      ]
    },
    {
      id: 'health', icon: '💪', name: '건강·물마시기', desc: '몸을 챙기는 3가지',
      items: [
        { title: '물 1L 마시기', category: 'health', priority: 'normal', time: '10:00' },
        { title: '20분 산책하기', category: 'health', priority: 'important', time: '18:30' },
        { title: '자기 전 스트레칭', category: 'health', priority: 'normal', time: '22:00' }
      ]
    },
    {
      id: 'focus', icon: '📚', name: '집중·정리', desc: '머리와 공간을 비우는 3가지',
      items: [
        { title: '책상 10분 정리', category: 'home', priority: 'normal', time: '09:30' },
        { title: '25분 집중 2회', category: 'work', priority: 'important', time: '10:00' },
        { title: '내일 할 일 정리', category: 'self', priority: 'normal', time: '21:30' }
      ]
    }
  ];

  ND.packById = function (id) {
    for (var i = 0; i < ND.ROUTINE_PACKS.length; i++) if (ND.ROUTINE_PACKS[i].id === id) return ND.ROUTINE_PACKS[i];
    return null;
  };

  /* ── 연속 달성 마일스톤 (배지 + 보너스 별, 1회씩) ──── */
  ND.STREAK_MILESTONES = [
    { days: 3, points: 15, icon: '🌱', name: '사흘의 시작', desc: '3일 연속으로 루틴을 지켰어요' },
    { days: 7, points: 30, icon: '🔥', name: '일주일의 힘', desc: '7일 연속으로 루틴을 지켰어요' },
    { days: 14, points: 60, icon: '💫', name: '2주의 습관', desc: '14일 연속으로 루틴을 지켰어요' },
    { days: 30, points: 120, icon: '👑', name: '한 달의 왕관', desc: '30일 연속으로 루틴을 지켰어요' }
  ];

  /* ── 반복 유형 ──────────────────────────────────────── */
  ND.REPEAT_TYPES = [
    { id: 'daily', label: '매일' },
    { id: 'weekly', label: '매주' },
    { id: 'weekdays', label: '특정 요일' },
    { id: 'monthly', label: '매월' },
    { id: 'custom', label: 'N일마다' }
  ];

  ND.REPEAT_NONE = null;

  ND.WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];
  ND.WEEKDAYS_FULL = ['일요일', '월요일', '화요일', '수요일', '목요일', '금요일', '토요일'];
  ND.WEEKDAYS_MON_FIRST = [1, 2, 3, 4, 5, 6, 0];

  /* ── 보상 설정값 ────────────────────────────────────── */
  ND.REWARDS = {
    taskNormal: { xp: 10, points: 5 },
    taskImportant: { xp: 20, points: 8 },
    taskHard: { xp: 30, points: 12 },
    habit: { xp: 10, points: 5 },
    dailyGoal: { xp: 20, points: 15 },
    weeklyGoal: { xp: 50, points: 30 },
    pat: { xp: 5, points: 0 },
    focus: { xp: 5, points: 0 },
    levelUpPoints: 20,
    welcomeStars: 50,
    streakMilestoneBonus: true,
    weeklyGoalRate: 0.8,
    weeklyGoalMinTasks: 3
  };

  /* ── 레벨 테이블 ────────────────────────────────────── */
  ND.LEVEL = { max: 50, baseNeed: 60, step: 45, cap: 600 };

  ND.levelNeed = function (level) {
    if (level >= ND.LEVEL.max) return 0;
    return Math.min(ND.LEVEL.cap, ND.LEVEL.baseNeed + (level - 1) * ND.LEVEL.step);
  };

  /* 누적 경험치 → 레벨 정보 */
  ND.levelInfo = function (xp) {
    var total = Math.max(0, Math.floor(Number(xp) || 0));
    var level = 1;
    var rest = total;
    while (level < ND.LEVEL.max) {
      var need = ND.levelNeed(level);
      if (rest < need) break;
      rest -= need;
      level++;
    }
    var need = ND.levelNeed(level);
    return {
      level: level,
      total: total,
      into: level >= ND.LEVEL.max ? 0 : rest,
      need: need,
      remain: level >= ND.LEVEL.max ? 0 : Math.max(0, need - rest),
      ratio: level >= ND.LEVEL.max ? 1 : (need > 0 ? Math.min(1, rest / need) : 1),
      maxed: level >= ND.LEVEL.max
    };
  };

  /* 특정 레벨까지 필요한 누적 경험치 */
  ND.xpForLevel = function (target) {
    var sum = 0;
    for (var l = 1; l < target; l++) sum += ND.levelNeed(l);
    return sum;
  };

  /* ── 상점 아이템 ────────────────────────────────────── */
  /* cat: hat | glasses | top | accessory | furniture | wallpaper | floor | background | theme */
  ND.SHOP = [
    /* 모자 */
    { id: 'ht_ribbon', cat: 'hat', slot: 'hat', name: '포근 리본', price: 40, unlockLevel: 1, desc: '머리에 살짝 얹은 작은 리본', art: 'ribbon', tint: '#F08C9B' },
    { id: 'ht_straw', cat: 'hat', slot: 'hat', name: '밀짚모자', price: 60, unlockLevel: 1, desc: '볕 좋은 날에 어울리는 모자', art: 'straw', tint: '#E8C98A' },
    { id: 'ht_beanie', cat: 'hat', slot: 'hat', name: '니트 모자', price: 70, unlockLevel: 2, desc: '귀까지 덮는 포근한 니트', art: 'beanie', tint: '#B4A0D8' },
    { id: 'ht_catband', cat: 'hat', slot: 'hat', name: '고양이 귀 밴드', price: 80, unlockLevel: 2, desc: '말랑한 귀가 달린 밴드', art: 'catband', tint: '#F0B9C0' },
    { id: 'ht_crown', cat: 'hat', slot: 'hat', name: '작은 왕관', price: 150, unlockLevel: 5, desc: '오늘의 주인공에게', art: 'crown', tint: '#F2C75C' },
    { id: 'ht_starcrown', cat: 'hat', slot: 'hat', name: '별빛 왕관', price: 220, unlockLevel: 8, desc: '별을 이어 만든 반짝 왕관', art: 'starcrown', tint: '#F7D774' },

    /* 안경 */
    { id: 'gl_round', cat: 'glasses', slot: 'glasses', name: '동글 안경', price: 40, unlockLevel: 1, desc: '동그란 테가 귀여운 안경', art: 'round', tint: '#8A6B57' },
    { id: 'gl_sun', cat: 'glasses', slot: 'glasses', name: '선글라스', price: 70, unlockLevel: 2, desc: '분위기 있어 보이는 선글라스', art: 'sun', tint: '#4A4550' },
    { id: 'gl_heart', cat: 'glasses', slot: 'glasses', name: '하트 안경', price: 80, unlockLevel: 3, desc: '하트 모양 렌즈', art: 'heart', tint: '#E2728E' },
    { id: 'gl_star', cat: 'glasses', slot: 'glasses', name: '별 안경', price: 100, unlockLevel: 4, desc: '별이 반짝이는 렌즈', art: 'star', tint: '#D9B44A' },

    /* 상의 */
    { id: 'tp_knit', cat: 'top', slot: 'top', name: '니트 스웨터', price: 60, unlockLevel: 1, desc: '보들보들한 크림 니트', art: 'knit', tint: '#F0DCC4' },
    { id: 'tp_hoodie', cat: 'top', slot: 'top', name: '후드티', price: 70, unlockLevel: 2, desc: '편안한 연카키 후드', art: 'hoodie', tint: '#A8B79A' },
    { id: 'tp_overall', cat: 'top', slot: 'top', name: '멜빵바지', price: 80, unlockLevel: 2, desc: '데님 멜빵과 흰 티', art: 'overall', tint: '#8FA9C9' },
    { id: 'tp_hanbok', cat: 'top', slot: 'top', name: '한복 조끼', price: 160, unlockLevel: 5, desc: '고운 빛깔의 조끼', art: 'hanbok', tint: '#E0A0A8' },
    { id: 'tp_space', cat: 'top', slot: 'top', name: '우주복', price: 180, unlockLevel: 6, desc: '먼 별로 떠나는 옷', art: 'space', tint: '#D8DEE9' },

    /* 액세서리 */
    { id: 'ac_scarf', cat: 'accessory', slot: 'accessory', name: '목도리', price: 50, unlockLevel: 1, desc: '목을 감싸는 포근한 목도리', art: 'scarf', tint: '#E8A59A' },
    { id: 'ac_bowtie', cat: 'accessory', slot: 'accessory', name: '나비넥타이', price: 50, unlockLevel: 1, desc: '단정한 나비넥타이', art: 'bowtie', tint: '#C98C7A' },
    { id: 'ac_backpack', cat: 'accessory', slot: 'accessory', name: '미니 백팩', price: 70, unlockLevel: 2, desc: '작은 가방을 메고 외출', art: 'backpack', tint: '#A9BFA6' },
    { id: 'ac_wand', cat: 'accessory', slot: 'accessory', name: '마법 지팡이', price: 120, unlockLevel: 4, desc: '반짝이는 별이 달린 지팡이', art: 'wand', tint: '#C9B6E4' },
    { id: 'ac_wings', cat: 'accessory', slot: 'accessory', name: '천사 날개', price: 150, unlockLevel: 5, desc: '등 뒤에 살포시 달린 날개', art: 'wings', tint: '#EDE7FA' },

    /* 가구 · 침대 */
    { id: 'fd_bed_basic', cat: 'furniture', slot: 'bed', name: '포근 침대', price: 0, unlockLevel: 1, desc: '기본으로 주어진 몽글 침대', art: 'bedBasic', starter: true },
    { id: 'fd_bed_cloud', cat: 'furniture', slot: 'bed', name: '구름 침대', price: 120, unlockLevel: 3, desc: '구름처럼 몽실몽실한 침대', art: 'bedCloud' },
    { id: 'fd_bed_star', cat: 'furniture', slot: 'bed', name: '별빛 침대', price: 160, unlockLevel: 5, desc: '별이 수놓아진 침대', art: 'bedStar' },
    /* 가구 · 책상 */
    { id: 'fd_desk_basic', cat: 'furniture', slot: 'desk', name: '나무 책상', price: 0, unlockLevel: 1, desc: '기본 나무 책상', art: 'deskBasic', starter: true },
    { id: 'fd_desk_sky', cat: 'furniture', slot: 'desk', name: '하늘 책상', price: 110, unlockLevel: 2, desc: '하늘색 서랍이 달린 책상', art: 'deskSky' },
    { id: 'fd_desk_blossom', cat: 'furniture', slot: 'desk', name: '벚꽃 책상', price: 140, unlockLevel: 4, desc: '벚꽃잎이 흩날리는 책상', art: 'deskBlossom' },
    /* 가구 · 의자 */
    { id: 'fd_chair_basic', cat: 'furniture', slot: 'chair', name: '포근 의자', price: 0, unlockLevel: 1, desc: '기본 방석 의자', art: 'chairBasic', starter: true },
    { id: 'fd_chair_ribbon', cat: 'furniture', slot: 'chair', name: '리본 의자', price: 90, unlockLevel: 2, desc: '등받이에 리본이 달린 의자', art: 'chairRibbon' },
    { id: 'fd_chair_moon', cat: 'furniture', slot: 'chair', name: '달 의자', price: 130, unlockLevel: 4, desc: '초승달 모양 그네 의자', art: 'chairMoon' },
    /* 가구 · 조명 */
    { id: 'fd_light_basic', cat: 'furniture', slot: 'light', name: '전구 조명', price: 0, unlockLevel: 1, desc: '은은한 기본 전구', art: 'lightBasic', starter: true },
    { id: 'fd_light_star', cat: 'furniture', slot: 'light', name: '별 조명', price: 100, unlockLevel: 3, desc: '별 모양 전등', art: 'lightStar' },
    { id: 'fd_light_moon', cat: 'furniture', slot: 'light', name: '달 조명', price: 120, unlockLevel: 4, desc: '달 모양 전등', art: 'lightMoon' },
    /* 가구 · 벽 장식 */
    { id: 'fd_decor_plant', cat: 'furniture', slot: 'decorA', name: '벽걸이 화분', price: 0, unlockLevel: 1, desc: '벽에 매달린 작은 화분', art: 'decorPlant', starter: true },
    { id: 'fd_decor_frame', cat: 'furniture', slot: 'decorA', name: '무지개 액자', price: 60, unlockLevel: 1, desc: '무지개가 그려진 액자', art: 'decorFrame' },
    { id: 'fd_decor_clock', cat: 'furniture', slot: 'decorA', name: '둥근 시계', price: 70, unlockLevel: 2, desc: '조용히 흐르는 둥근 시계', art: 'decorClock' },
    /* 가구 · 바닥 장식 */
    { id: 'fd_decor_bear', cat: 'furniture', slot: 'decorB', name: '곰인형', price: 80, unlockLevel: 1, desc: '바닥에 앉은 곰인형', art: 'decorBear' },
    { id: 'fd_decor_rainbow', cat: 'furniture', slot: 'decorB', name: '무지개 조형물', price: 90, unlockLevel: 3, desc: '작게 빛나는 무지개', art: 'decorRainbow' },
    { id: 'fd_decor_cactus', cat: 'furniture', slot: 'decorB', name: '선인장 화분', price: 70, unlockLevel: 2, desc: '씨익 웃는 선인장', art: 'decorCactus' },

    /* 벽지 */
    { id: 'wp_cream', cat: 'wallpaper', slot: 'wallpaper', name: '크림 벽지', price: 0, unlockLevel: 1, desc: '포근한 크림색 벽', art: 'cream', starter: true },
    { id: 'wp_dots', cat: 'wallpaper', slot: 'wallpaper', name: '핑크 도트', price: 60, unlockLevel: 1, desc: '작은 물방울 무늬', art: 'dots', tint: '#F4C9CE' },
    { id: 'wp_stripe', cat: 'wallpaper', slot: 'wallpaper', name: '민트 스트라이프', price: 60, unlockLevel: 2, desc: '사선 줄무늬 벽지', art: 'stripe', tint: '#BFE3D4' },
    { id: 'wp_stars', cat: 'wallpaper', slot: 'wallpaper', name: '별밤 벽지', price: 90, unlockLevel: 4, desc: '별이 흩뿌려진 밤 벽', art: 'stars', tint: '#6E6B9E' },
    { id: 'wp_forest', cat: 'wallpaper', slot: 'wallpaper', name: '숲 벽지', price: 90, unlockLevel: 5, desc: '나무가 서 있는 벽', art: 'forest', tint: '#9CBC9C' },

    /* 바닥 */
    { id: 'fl_wood', cat: 'floor', slot: 'floor', name: '원목 바닥', price: 0, unlockLevel: 1, desc: '따뜻한 나무 바닥', art: 'wood', starter: true },
    { id: 'fl_tile', cat: 'floor', slot: 'floor', name: '타일 바닥', price: 50, unlockLevel: 1, desc: '단정한 체크 타일', art: 'tile' },
    { id: 'fl_sand', cat: 'floor', slot: 'floor', name: '모래 바닥', price: 60, unlockLevel: 2, desc: '사락사락 모래', art: 'sand', tint: '#EFD9B4' },
    { id: 'fl_grass', cat: 'floor', slot: 'floor', name: '잔디 바닥', price: 70, unlockLevel: 3, desc: '초록 잔디', art: 'grass', tint: '#B9D8A6' },
    { id: 'fl_marble', cat: 'floor', slot: 'floor', name: '별빛 대리석', price: 90, unlockLevel: 4, desc: '은은하게 빛나는 바닥', art: 'marble', tint: '#DCD6EE' },

    /* 방 배경 */
    { id: 'bg_room', cat: 'background', slot: 'background', name: '아늑한 방', price: 0, unlockLevel: 1, desc: '기본 방 배경', art: 'room', starter: true },
    { id: 'bg_blossom', cat: 'background', slot: 'background', name: '벚꽃 정원', price: 120, unlockLevel: 3, desc: '분홍 꽃잎이 흩날리는 정원', art: 'blossom' },
    { id: 'bg_night', cat: 'background', slot: 'background', name: '별이 빛나는 밤', price: 150, unlockLevel: 4, desc: '별이 쏟아지는 밤하늘', art: 'night' },
    { id: 'bg_forest', cat: 'background', slot: 'background', name: '숲속 오두막', price: 140, unlockLevel: 5, desc: '초록 숲의 작은 오두막', art: 'forest' },
    { id: 'bg_beach', cat: 'background', slot: 'background', name: '바닷가 일몰', price: 160, unlockLevel: 6, desc: '노을이 번지는 바다', art: 'beach' },

    /* 앱 컬러 테마 */
    { id: 'theme_peach', cat: 'theme', slot: 'theme', themeId: 'peach', name: '웜 피치', price: 0, unlockLevel: 1, desc: '따뜻한 기본 테마', starter: true },
    { id: 'theme_mint', cat: 'theme', slot: 'theme', themeId: 'mint', name: '민트 브리즈', price: 80, unlockLevel: 1, desc: '산뜻한 민트 컬러', tint: '#5FB394' },
    { id: 'theme_lavender', cat: 'theme', slot: 'theme', themeId: 'lavender', name: '라벤더 꿈', price: 90, unlockLevel: 2, desc: '차분한 라벤더 컬러', tint: '#9A8CD8' },
    { id: 'theme_sky', cat: 'theme', slot: 'theme', themeId: 'sky', name: '스카이 블루', price: 90, unlockLevel: 2, desc: '맑은 하늘 컬러', tint: '#6BA3DA' },
    { id: 'theme_rose', cat: 'theme', slot: 'theme', themeId: 'rose', name: '로즈 티', price: 80, unlockLevel: 1, desc: '사랑스러운 로즈 컬러', tint: '#E2839A' },

    /* ── 1.1.0 새 아이템: 모자 ───────────────────────── */
    { id: 'ht_santa', cat: 'hat', slot: 'hat', name: '산타 모자', price: 90, unlockLevel: 1, desc: '방울이 달린 빨간 모자', art: 'santa', tint: '#C8485C', isNew: true },
    { id: 'ht_reindeer', cat: 'hat', slot: 'hat', name: '루돌프 뿔', price: 110, unlockLevel: 2, desc: '반짝이는 코가 달린 뿔', art: 'reindeer', tint: '#8B5A3C', isNew: true },
    { id: 'ht_earmuff', cat: 'hat', slot: 'hat', name: '겨울 귀마개', price: 70, unlockLevel: 1, desc: '귀를 포근하게 감싸는 귀마개', art: 'earmuff', tint: '#9EBBD6', isNew: true },
    { id: 'ht_flowercrown', cat: 'hat', slot: 'hat', name: '벚꽃 화관', price: 100, unlockLevel: 2, desc: '분홍 꽃을 엮은 화관', art: 'flowercrown', tint: '#F2A7BC', isNew: true },
    { id: 'ht_beret', cat: 'hat', slot: 'hat', name: '카페 베레모', price: 80, unlockLevel: 2, desc: '따뜻한 커피색 베레모', art: 'beret', tint: '#C98C7A', isNew: true },
    { id: 'ht_nightcap', cat: 'hat', slot: 'hat', name: '별 잠옷 모자', price: 90, unlockLevel: 3, desc: '별이 수놓아진 긴 잠옷 모자', art: 'nightcap', tint: '#6C6BB0', isNew: true },

    /* 새 아이템: 안경 */
    { id: 'gl_snow', cat: 'glasses', slot: 'glasses', name: '눈꽃 안경', price: 70, unlockLevel: 2, desc: '눈꽃이 서린 렌즈', art: 'snow', tint: '#8FB8D8', isNew: true },
    { id: 'gl_ocean', cat: 'glasses', slot: 'glasses', name: '물안경', price: 80, unlockLevel: 2, desc: '바다에 어울리는 물안경', art: 'ocean', tint: '#3C9EB0', isNew: true },
    { id: 'gl_shooting', cat: 'glasses', slot: 'glasses', name: '별똥별 안경', price: 110, unlockLevel: 4, desc: '별이 지나가는 렌즈', art: 'shooting', tint: '#6C6BB0', isNew: true },

    /* 새 아이템: 상의 */
    { id: 'tp_santacoat', cat: 'top', slot: 'top', name: '산타 코트', price: 160, unlockLevel: 3, desc: '흰 털이 달린 빨간 코트', art: 'santacoat', tint: '#C8485C', isNew: true },
    { id: 'tp_padding', cat: 'top', slot: 'top', name: '패딩 점퍼', price: 120, unlockLevel: 2, desc: '한겨울에도 따뜻한 패딩', art: 'padding', tint: '#8FA9C9', isNew: true },
    { id: 'tp_swim', cat: 'top', slot: 'top', name: '줄무늬 스윔', price: 90, unlockLevel: 2, desc: '바다에 어울리는 줄무늬', art: 'swim', tint: '#3C9EB0', isNew: true },
    { id: 'tp_apron', cat: 'top', slot: 'top', name: '카페 앞치마', price: 80, unlockLevel: 2, desc: '커피 향이 나는 앞치마', art: 'apron', tint: '#A97C5B', isNew: true },
    { id: 'tp_cardigan', cat: 'top', slot: 'top', name: '가을 가디건', price: 100, unlockLevel: 3, desc: '단풍색이 도는 가디건', art: 'cardigan', tint: '#C9895A', isNew: true },

    /* 새 아이템: 액세서리 */
    { id: 'ac_bell', cat: 'accessory', slot: 'accessory', name: '방울 목걸이', price: 60, unlockLevel: 1, desc: '딸랑딸랑 작은 방울', art: 'bell', tint: '#E0B455', isNew: true },
    { id: 'ac_shell', cat: 'accessory', slot: 'accessory', name: '조개 목걸이', price: 70, unlockLevel: 2, desc: '바다에서 주운 조개', art: 'shell', tint: '#F0C8B4', isNew: true },
    { id: 'ac_halo', cat: 'accessory', slot: 'accessory', name: '천사 후광', price: 130, unlockLevel: 5, desc: '머리 위에 둥둥 뜬 빛', art: 'halo', tint: '#F7E7A8', isNew: true },
    { id: 'ac_starbrooch', cat: 'accessory', slot: 'accessory', name: '별 브로치', price: 90, unlockLevel: 3, desc: '가슴에 반짝이는 별', art: 'starbrooch', tint: '#F7D774', isNew: true },
    { id: 'ac_leafpin', cat: 'accessory', slot: 'accessory', name: '단풍잎 핀', price: 70, unlockLevel: 2, desc: '가을빛 단풍잎 장식', art: 'leafpin', tint: '#D9784E', isNew: true },

    /* 새 아이템: 가구 · 침대 */
    { id: 'fd_bed_xmas', cat: 'furniture', slot: 'bed', name: '크리스마스 침대', price: 170, unlockLevel: 4, desc: '빨간 담요와 눈송이 시트', art: 'bedXmas', isNew: true },
    { id: 'fd_bed_ocean', cat: 'furniture', slot: 'bed', name: '파도 침대', price: 150, unlockLevel: 4, desc: '파도가 일렁이는 침대', art: 'bedOcean', isNew: true },
    /* 새 아이템: 가구 · 책상 */
    { id: 'fd_desk_cafe', cat: 'furniture', slot: 'desk', name: '카페 책상', price: 140, unlockLevel: 3, desc: '머그컵이 놓인 나무 책상', art: 'deskCafe', isNew: true },
    { id: 'fd_desk_xmas', cat: 'furniture', slot: 'desk', name: '크리스마스 책상', price: 140, unlockLevel: 3, desc: '작은 트리가 놓인 책상', art: 'deskXmas', isNew: true },
    /* 새 아이템: 가구 · 의자 */
    { id: 'fd_chair_cafe', cat: 'furniture', slot: 'chair', name: '카페 의자', price: 100, unlockLevel: 2, desc: '쿠션 빵빵한 카페 의자', art: 'chairCafe', isNew: true },
    { id: 'fd_chair_maple', cat: 'furniture', slot: 'chair', name: '단풍 의자', price: 110, unlockLevel: 3, desc: '단풍색 쿠션 의자', art: 'chairMaple', isNew: true },
    /* 새 아이템: 가구 · 조명 */
    { id: 'fd_light_string', cat: 'furniture', slot: 'light', name: '전구 줄 조명', price: 90, unlockLevel: 2, desc: '늘어진 전구가 반짝반짝', art: 'lightString', isNew: true },
    { id: 'fd_light_candle', cat: 'furniture', slot: 'light', name: '캔들 조명', price: 80, unlockLevel: 2, desc: '은은한 촛불 한 자루', art: 'lightCandle', isNew: true },
    { id: 'fd_light_xmas', cat: 'furniture', slot: 'light', name: '크리스마스 스탠드', price: 110, unlockLevel: 3, desc: '별이 매달린 스탠드', art: 'lightXmas', isNew: true },
    /* 새 아이템: 가구 · 벽 장식 */
    { id: 'fd_decor_petal', cat: 'furniture', slot: 'decorA', name: '벽걸이 꽃가지', price: 70, unlockLevel: 1, desc: '벽에 매단 벚꽃 가지', art: 'decorPetal', isNew: true },
    { id: 'fd_decor_shellframe', cat: 'furniture', slot: 'decorA', name: '조개 액자', price: 70, unlockLevel: 2, desc: '조개와 파도를 담은 액자', art: 'decorShell', isNew: true },
    { id: 'fd_decor_mapleframe', cat: 'furniture', slot: 'decorA', name: '단풍 액자', price: 70, unlockLevel: 2, desc: '단풍잎을 눌러 담은 액자', art: 'decorMaple', isNew: true },
    { id: 'fd_decor_wreath', cat: 'furniture', slot: 'decorA', name: '크리스마스 화환', price: 90, unlockLevel: 2, desc: '문가에 걸어두는 초록 화환', art: 'decorWreath', isNew: true },
    { id: 'fd_decor_mobile', cat: 'furniture', slot: 'decorA', name: '별 모빌', price: 100, unlockLevel: 3, desc: '천장에서 흔들리는 별', art: 'decorMobile', isNew: true },
    { id: 'fd_decor_menuboard', cat: 'furniture', slot: 'decorA', name: '카페 메뉴판', price: 70, unlockLevel: 2, desc: '오늘의 메뉴가 적힌 판', art: 'decorMenu', isNew: true },
    /* 새 아이템: 가구 · 바닥 소품 */
    { id: 'fd_decor_tree', cat: 'furniture', slot: 'decorB', name: '크리스마스 트리', price: 150, unlockLevel: 3, desc: '전구를 두른 작은 트리', art: 'decorTree', isNew: true },
    { id: 'fd_decor_gift', cat: 'furniture', slot: 'decorB', name: '선물 상자', price: 60, unlockLevel: 1, desc: '리본이 묶인 선물 상자', art: 'decorGift', isNew: true },
    { id: 'fd_decor_snowman', cat: 'furniture', slot: 'decorB', name: '눈사람', price: 90, unlockLevel: 2, desc: '목도리 두른 작은 눈사람', art: 'decorSnowman', isNew: true },
    { id: 'fd_decor_surf', cat: 'furniture', slot: 'decorB', name: '서핑보드', price: 110, unlockLevel: 3, desc: '기대어 세운 서핑보드', art: 'decorSurf', isNew: true },
    { id: 'fd_decor_coffee', cat: 'furniture', slot: 'decorB', name: '커피 머신', price: 120, unlockLevel: 3, desc: '지글지글 커피 내리는 기계', art: 'decorCoffee', isNew: true },
    { id: 'fd_decor_lamp', cat: 'furniture', slot: 'decorB', name: '독서등', price: 90, unlockLevel: 2, desc: '책 옆을 밝히는 스탠드', art: 'decorLamp', isNew: true },
    { id: 'fd_decor_cherry', cat: 'furniture', slot: 'decorB', name: '벚꽃 화분', price: 70, unlockLevel: 1, desc: '분홍 꽃이 핀 작은 화분', art: 'decorCherry', isNew: true },

    /* 새 아이템: 벽지 */
    { id: 'wp_petal', cat: 'wallpaper', slot: 'wallpaper', name: '꽃잎 벽지', price: 80, unlockLevel: 2, desc: '꽃잎이 흩날리는 벽', art: 'petal', tint: '#F3B6C6', isNew: true },
    { id: 'wp_wave', cat: 'wallpaper', slot: 'wallpaper', name: '물결 벽지', price: 80, unlockLevel: 2, desc: '잔잔한 물결 무늬', art: 'wave', tint: '#8FCBD6', isNew: true },
    { id: 'wp_maple', cat: 'wallpaper', slot: 'wallpaper', name: '단풍 벽지', price: 80, unlockLevel: 2, desc: '단풍잎이 내려앉은 벽', art: 'maple', tint: '#D9995F', isNew: true },
    { id: 'wp_snow', cat: 'wallpaper', slot: 'wallpaper', name: '눈송이 벽지', price: 90, unlockLevel: 3, desc: '눈송이가 내리는 벽', art: 'snow', tint: '#BBD4E8', isNew: true },
    { id: 'wp_cafe', cat: 'wallpaper', slot: 'wallpaper', name: '카페 벽지', price: 80, unlockLevel: 2, desc: '벽돌과 타일이 섞인 벽', art: 'cafe', tint: '#C89B78', isNew: true },

    /* 새 아이템: 바닥 */
    { id: 'fl_snow', cat: 'floor', slot: 'floor', name: '눈밭 바닥', price: 80, unlockLevel: 3, desc: '사뿐사뿐 눈이 쌓인 바닥', art: 'snow', tint: '#F4F9FD', isNew: true },
    { id: 'fl_cafe', cat: 'floor', slot: 'floor', name: '카페 체크 바닥', price: 70, unlockLevel: 2, desc: '커피색 체크 타일', art: 'cafe', tint: '#D8BFA4', isNew: true },
    { id: 'fl_autumn', cat: 'floor', slot: 'floor', name: '낙엽 바닥', price: 70, unlockLevel: 2, desc: '낙엽이 흩어진 흙빛 바닥', art: 'autumn', tint: '#D5B98F', isNew: true },

    /* 새 아이템: 방 배경 */
    { id: 'bg_xmas', cat: 'background', slot: 'background', name: '크리스마스 방', price: 180, unlockLevel: 5, desc: '창밖에 눈이 내리는 방', art: 'xmas', isNew: true },
    { id: 'bg_sea', cat: 'background', slot: 'background', name: '여름 바다', price: 180, unlockLevel: 5, desc: '파도와 햇살이 가득한 바다', art: 'sea', isNew: true },
    { id: 'bg_autumn', cat: 'background', slot: 'background', name: '가을 단풍', price: 160, unlockLevel: 4, desc: '단풍잎이 흩날리는 마당', art: 'autumn', isNew: true },
    { id: 'bg_cafe', cat: 'background', slot: 'background', name: '아늑한 카페', price: 170, unlockLevel: 4, desc: '커피 향이 도는 작은 카페', art: 'cafe', isNew: true },

    /* 새 아이템: 앱 컬러 테마 */
    { id: 'theme_christmas', cat: 'theme', slot: 'theme', themeId: 'christmas', name: '크리스마스', price: 120, unlockLevel: 2, desc: '홀리 레드 컬러', tint: '#C8485C', isNew: true },
    { id: 'theme_winter', cat: 'theme', slot: 'theme', themeId: 'winter', name: '한겨울', price: 110, unlockLevel: 2, desc: '눈과 얼음빛 컬러', tint: '#6C8FAE', isNew: true },
    { id: 'theme_blossom', cat: 'theme', slot: 'theme', themeId: 'blossom', name: '벚꽃', price: 110, unlockLevel: 2, desc: '꽃잎이 흩날리는 컬러', tint: '#E07C9E', isNew: true },
    { id: 'theme_sea', cat: 'theme', slot: 'theme', themeId: 'sea', name: '바다', price: 110, unlockLevel: 2, desc: '파도빛 청록 컬러', tint: '#3C9EB0', isNew: true },
    { id: 'theme_starnight', cat: 'theme', slot: 'theme', themeId: 'starnight', name: '별밤', price: 120, unlockLevel: 3, desc: '밤하늘 남색 컬러', tint: '#5B5AA6', isNew: true }
  ];

  /* ── 방 테마 세트 ──────────────────────────────────── */
  /* 벽지·바닥·배경(+대표 소품)이 조화롭게 묶인 구성입니다. */
  ND.ROOM_SETS = [
    { id: 'spring', name: '봄 벚꽃', desc: '꽃잎이 흩날리는 포근한 봄방', items: { background: 'bg_blossom', wallpaper: 'wp_petal', floor: 'fl_grass', decorA: 'fd_decor_petal' } },
    { id: 'summer', name: '여름 바다', desc: '파도와 모래가 반짝이는 방', items: { background: 'bg_sea', wallpaper: 'wp_wave', floor: 'fl_sand', decorA: 'fd_decor_shellframe' } },
    { id: 'autumn', name: '가을 단풍', desc: '낙엽이 내려앉은 따뜻한 방', items: { background: 'bg_autumn', wallpaper: 'wp_maple', floor: 'fl_autumn', decorA: 'fd_decor_mapleframe' } },
    { id: 'winter', name: '겨울 크리스마스', desc: '눈과 전구가 반짝이는 방', items: { background: 'bg_xmas', wallpaper: 'wp_snow', floor: 'fl_snow', decorA: 'fd_decor_wreath' } },
    { id: 'starry', name: '별이 빛나는 밤', desc: '별이 쏟아지는 조용한 방', items: { background: 'bg_night', wallpaper: 'wp_stars', floor: 'fl_marble', decorA: 'fd_decor_mobile' } },
    { id: 'cafe', name: '아늑한 카페', desc: '커피 향과 독서등이 있는 방', items: { background: 'bg_cafe', wallpaper: 'wp_cafe', floor: 'fl_cafe', decorA: 'fd_decor_menuboard' } }
  ];

  ND.roomSetById = function (id) {
    for (var i = 0; i < ND.ROOM_SETS.length; i++) if (ND.ROOM_SETS[i].id === id) return ND.ROOM_SETS[i];
    return null;
  };

  ND.habitTemplateById = function (id) {
    for (var i = 0; i < ND.HABIT_TEMPLATES.length; i++) if (ND.HABIT_TEMPLATES[i].id === id) return ND.HABIT_TEMPLATES[i];
    return null;
  };

  ND.SHOP_CATS = [
    { id: 'hat', label: '모자' },
    { id: 'glasses', label: '안경' },
    { id: 'top', label: '상의' },
    { id: 'accessory', label: '액세서리' },
    { id: 'furniture', label: '가구' },
    { id: 'wallpaper', label: '벽지' },
    { id: 'floor', label: '바닥' },
    { id: 'background', label: '방 배경' },
    { id: 'theme', label: '테마' }
  ];

  ND.SHOP_GROUPS = [
    { id: 'wear', label: '의상', cats: ['hat', 'glasses', 'top', 'accessory'] },
    { id: 'room', label: '가구', cats: ['furniture', 'wallpaper', 'floor', 'background'] },
    { id: 'theme', label: '테마', cats: ['theme'] }
  ];

  ND.itemById = function (id) {
    for (var i = 0; i < ND.SHOP.length; i++) if (ND.SHOP[i].id === id) return ND.SHOP[i];
    return null;
  };

  ND.itemsByCat = function (cat) {
    return ND.SHOP.filter(function (it) { return it.cat === cat; });
  };

  ND.itemsBySlot = function (slot) {
    return ND.SHOP.filter(function (it) { return it.slot === slot; });
  };

  /* 방 슬롯 정의 (고정 배치) */
  ND.ROOM_SLOTS = [
    { id: 'light', label: '조명', icon: '💡' },
    { id: 'decorA', label: '벽 장식', icon: '🖼️' },
    { id: 'bed', label: '침대', icon: '🛏️' },
    { id: 'desk', label: '책상', icon: '🗄️' },
    { id: 'chair', label: '의자', icon: '🪑' },
    { id: 'decorB', label: '바닥 소품', icon: '🧸' },
    { id: 'wallpaper', label: '벽지', icon: '🎨' },
    { id: 'floor', label: '바닥재', icon: '🟫' },
    { id: 'background', label: '배경', icon: '🌅' }
  ];

  /* 내 방·내 코디 프리셋 (1.10.0) — 각 최대 ND.PRESET_LIMIT개 저장 */
  ND.PRESET_LIMIT = 3;
  ND.ROOM_PRESET_SLOTS = ['background', 'wallpaper', 'floor', 'light', 'decorA', 'bed', 'desk', 'chair', 'decorB'];
  ND.OUTFIT_SLOTS = ['hat', 'glasses', 'top', 'accessory'];
  ND.ROOM_PRESET_DEFAULTS = { background: 'bg_room', wallpaper: 'wp_cream', floor: 'fl_wood' };

  /* 내 루틴 팩 (1.14.0) — 사용자가 직접 만든 할 일 묶음, 최대 ND.ROUTINE_PACK_LIMIT개 */
  ND.ROUTINE_PACK_LIMIT = 5;
  ND.ROUTINE_PACK_ITEMS_MIN = 2;
  ND.ROUTINE_PACK_ITEMS_MAX = 8;
  ND.ROUTINE_PACK_NAME_MAX = 20;
  ND.ROUTINE_PACK_TITLE_MAX = 60;

  /* 할 일 하위 체크리스트 (1.15.0 · 순서 바꾸기·팩 단계 담기 1.16.0) — 할 일마다 steps: [{ id, text, done }] 0~10개 · 글자 최대 60자 */
  ND.TASK_STEPS_MAX = 10;
  ND.TASK_STEP_TEXT_MAX = 60;

  /* ── 업적 ───────────────────────────────────────────── */
  ND.ACHIEVEMENTS = [
    { id: 'first_task', name: '첫걸음', desc: '첫 번째 할 일을 완료했어요', icon: '🌱', points: 20, check: 'firstTask' },
    { id: 'tasks_10', name: '좋은 습관', desc: '할 일을 10개 완료했어요', icon: '🍀', points: 30, check: 'tasks10' },
    { id: 'tasks_50', name: '꾸준한 하루', desc: '할 일을 50개 완료했어요', icon: '🌈', points: 50, check: 'tasks50' },
    { id: 'tasks_100', name: '백 번의 실천', desc: '할 일을 100개 완료했어요', icon: '🏔️', points: 80, check: 'tasks100' },
    { id: 'habit_streak_7', name: '일주일의 힘', desc: '한 습관을 7일 연속 달성했어요', icon: '🔥', points: 60, check: 'habitStreak7' },
    { id: 'first_diary', name: '첫 일기', desc: '처음으로 한 줄 일기를 남겼어요', icon: '📖', points: 20, check: 'firstDiary' },
    { id: 'mood_7', name: '마음 기록가', desc: '기분을 7일 기록했어요', icon: '🫧', points: 30, check: 'mood7' },
    { id: 'perfect_day', name: '완벽한 하루', desc: '하루의 할 일을 모두 마쳤어요', icon: '✨', points: 30, check: 'perfectDay' },
    { id: 'level_5', name: '함께 자라기', desc: '레벨 5를 달성했어요', icon: '🌼', points: 40, check: 'level5' },
    { id: 'level_10', name: '든든한 친구', desc: '레벨 10을 달성했어요', icon: '🌳', points: 70, check: 'level10' },
    { id: 'first_purchase', name: '첫 선물', desc: '상점에서 첫 아이템을 샀어요', icon: '🎁', points: 20, check: 'firstPurchase' },
    { id: 'decorator', name: '방 꾸미기', desc: '방 소품을 5종 이상 모았어요', icon: '🏠', points: 40, check: 'decorator' },
    { id: 'star_collector', name: '별 수집가', desc: '별 포인트를 200개 모았어요', icon: '⭐', points: 50, check: 'starCollector' }
  ];
  /* 3일 연속 업적(streak_3)은 1.3.0부터 연속 달성 배지(ND.STREAK_MILESTONES)로 옮겼습니다.
     기존 저장분의 state.achievements.streak_3 기록은 그대로 두고 화면에서만 새 배지로 보여 줍니다. */

  ND.achievementById = function (id) {
    for (var i = 0; i < ND.ACHIEVEMENTS.length; i++) if (ND.ACHIEVEMENTS[i].id === id) return ND.ACHIEVEMENTS[i];
    return null;
  };

  /* ── 기본 설정 ──────────────────────────────────────── */
  ND.DEFAULT_SETTINGS = {
    mode: 'system',          // light | dark | system
    accent: 'peach',
    animations: 'full',      // full | reduced
    sound: true,
    notifications: false,
    weekStart: 1,            // 1 = 월요일
    showCompleted: true
  };

  /* ── 온보딩 문구 ────────────────────────────────────── */
  ND.ONBOARDING = {
    welcomeTitle: 'NOAH Daily',
    welcomeSub: '오늘의 작은 실천이\n나와 캐릭터를 함께 성장시킨다',
    intro: [
      { icon: '✅', title: '할 일과 습관을 한 곳에', desc: '오늘의 할 일, 반복 일정, 습관까지\n한 화면에서 가볍게 관리해요.' },
      { icon: '🌱', title: '실천하면 함께 자라요', desc: '할 일을 마치면 경험치와 별 포인트를 받아\n캐릭터와 방을 꾸밀 수 있어요.' },
      { icon: '🫧', title: '기분과 한 줄 일기', desc: '하루의 마음을 남겨두면\n캐릭터가 조용히 곁에 있어줘요.' }
    ]
  };

  /* ── 기본 상태 생성 ─────────────────────────────────── */
  ND.createState = function (nowISO) {
    var now = nowISO || new Date().toISOString();
    var starterIds = ND.SHOP.filter(function (it) { return it.starter; }).map(function (it) { return it.id; });
    return {
      app: ND.APP.name,
      schemaVersion: ND.APP.schemaVersion,
      createdAt: now,
      updatedAt: now,
      onboarded: false,
      profile: {
        nickname: '',
        characterId: 'rabbit',
        characterName: '몽글'
      },
      settings: Object.assign({}, ND.DEFAULT_SETTINGS),
      progress: {
        xp: 0,
        points: 0,
        lifetimePoints: 0,
        bestLevel: 1
      },
      tasks: [],           // { ..., steps: [{ id, text, done }] } — 1.15.0 하위 체크리스트 (0~10개)
      occurrences: {},     // 반복 회차별 덮어쓰기 — steps가 있으면 그 회차만의 단계 목록
      habits: [],
      habitLog: {},
      goals: [],           // 2027 목표 (최대 ND.GOAL_LIMIT개)
      roomPresets: [],     // 1.10.0 내 방 프리셋 (최대 ND.PRESET_LIMIT개) — { id, name, room, createdAt, updatedAt }
      outfitPresets: [],   // 1.10.0 내 코디 프리셋 (최대 ND.PRESET_LIMIT개) — { id, name, equipped, createdAt, updatedAt }
      routinePacks: [],    // 1.14.0 내 루틴 팩 (최대 ND.ROUTINE_PACK_LIMIT개) — { id, name, items: [{ title, category, priority, steps }], createdAt, updatedAt } · 1.16.0: 항목에 steps 담기
      focusLog: [],        // 1.17.0 집중 기록 — 완료한 집중 세션만 { id, date, at, taskId, taskTitle, minutes, kind:'focus' } 최근 ND.FOCUS_LOG_LIMIT개
      logs: {},          // date -> { mood, note, updatedAt }
      ledger: {},        // 보상 지급 원장 (중복 지급 방지)
      achievements: {},  // id -> { at, seen }
      inventory: {
        owned: starterIds.slice(),
        equipped: { hat: null, glasses: null, top: null, accessory: null },
        room: {
          background: 'bg_room',
          wallpaper: 'wp_cream',
          floor: 'fl_wood',
          light: 'fd_light_basic',
          decorA: 'fd_decor_plant',
          bed: 'fd_bed_basic',
          desk: 'fd_desk_basic',
          chair: 'fd_chair_basic',
          decorB: null
        },
        roomSet: null      // 마지막으로 적용한 방 테마 세트 id
      },
      meta: {
        notified: {},
        lastGreetDate: '',
        lastOpenDate: '',
        reviewSeen: {},    // 연도 -> 확인 시각
        counters: { purchases: 0, roomsChanged: 0 }
      }
    };
  };
})();
