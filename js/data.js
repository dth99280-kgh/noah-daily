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
    version: '1.0.0',
    schemaVersion: 1,
    storageKey: 'noah-daily.state.v1',
    backupKey: 'noah-daily.backup.v1',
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
    }
  };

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
        shop: ['이거 정말 잘 어울릴 것 같아요!']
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
        shop: ['이건 좀 마음에 드네요.']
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
        shop: ['우와, 이거 사요?! 좋아요!']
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
        shop: ['이거 참 포근해 보이네요.']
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
        shop: ['이 정도면 충분히 값어치 있어요.']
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
    levelUpPoints: 20,
    welcomeStars: 50,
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
    { id: 'theme_rose', cat: 'theme', slot: 'theme', themeId: 'rose', name: '로즈 티', price: 80, unlockLevel: 1, desc: '사랑스러운 로즈 컬러', tint: '#E2839A' }
  ];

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
    { id: 'star_collector', name: '별 수집가', desc: '별 포인트를 200개 모았어요', icon: '⭐', points: 50, check: 'starCollector' },
    { id: 'streak_3', name: '3일 연속', desc: '3일 연속으로 할 일을 완료했어요', icon: '📅', points: 30, check: 'streak3' }
  ];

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
      tasks: [],
      occurrences: {},
      habits: [],
      habitLog: {},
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
        }
      },
      meta: {
        notified: {},
        lastGreetDate: '',
        lastOpenDate: '',
        counters: { purchases: 0, roomsChanged: 0 }
      }
    };
  };
})();
