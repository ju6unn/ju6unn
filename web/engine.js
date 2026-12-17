// 수학 인강 추천 엔진: lecture_rec의 slang.py · mock_ai.py · backend.py를 브라우저용으로 옮긴 것
// (외부 API 호출 없음. 키워드 분석 버전)
var Engine = (function () {
  // ---------- slang.py: 은어 → 표준어 ----------
  var SLANG = {
    "노베이스": "기초 없음", "노베": "기초 없음", "수포자": "수학 포기자", "현역": "고3 수험생",
    "1타": "인기 1위", "일타": "인기 1위", "쌤": "선생님", "현강": "현장 강의", "인강": "인터넷 강의",
    "풀커리": "전체 커리큘럼", "커리": "커리큘럼", "확통": "확률과 통계", "미적": "미적분", "준킬": "준킬러",
    "엔제": "N제", "n제": "N제", "실모": "실전 모의고사", "모고": "모의고사",
    "6평": "6월 모의평가", "9평": "9월 모의평가", "마이맥": "대성마이맥", "메가패스": "메가스터디 패스",
    "알텍": "알파테크닉", "기생집": "기출생각집", "4규": "4의 규칙", "킬캠": "킬링캠프",
    "스블": "Starting Block", "하사십": "하루4점10개", "엔티켓": "N티켓"
  };
  var PROTECTED = ["커리어", "일타쌍피"];
  var words = Object.keys(SLANG).concat(Object.values(SLANG), PROTECTED)
    .filter(function (w, i, a) { return a.indexOf(w) === i; })
    .sort(function (a, b) { return b.length - a.length; });  // 긴 단어부터
  var slangRe = new RegExp(words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|"), "g");
  function normalize(text) {
    return text.replace(slangRe, function (m) { return SLANG[m] !== undefined ? SLANG[m] : m; });
  }

  // ---------- backend.py: 강사·강의 목록 ----------
  var STAGES = ["기초", "개념", "기출", "N제", "실전"];
  var TEACHERS = {
    "현우진": { platform: "메가스터디", fit: "최상위권까지 갈 학생", note: "시발점에서 뉴런이 벅차면 수분감 STEP 1로 3점~쉬운 4점을 먼저 푸세요." },
    "김기현": { platform: "메가스터디", fit: "4점에서 막히는 학생", note: "공식보다 문제를 보고 무엇을 떠올릴지 훈련합니다." },
    "김성은": { platform: "메가스터디", fit: "노베이스, 확통 보강", note: "1등급이 목표라면 무기백 뒤에 다른 강사의 고난도 N제를 더하는 편이 안전합니다." },
    "엄소연": { platform: "메가스터디", fit: "풀이 기준을 하나로 잡고 싶은 학생", note: "3점과 4점을 같은 방법으로 풉니다. .ZERO100 이후는 세부 정보가 아직 적습니다." },
    "이미지": { platform: "대성마이맥", fit: "쉬운 시작과 촘촘한 단계", note: "미친개념 수2, N티켓 시즌2, 하루4점10개는 어렵다는 후기가 많습니다." },
    "김범준": { platform: "대성마이맥", fit: "고난도를 뚫으려는 상위권", note: "업로드 지연·폐강 비판이 있으니 결제 전에 완강 일정을 확인하세요." },
    "한석원": { platform: "대성마이맥", fit: "정석 풀이를 원하는 학생", note: "커리큘럼은 이전 연도 기준이며 2028 구성은 확인되지 않았습니다." }
  };
  // [강사, 강의명, 단계, 난이도(추정), 확통 전용] — 강사별로 듣는 순서대로
  var RAW = [
    ["현우진", "노베", "기초", 1.0], ["현우진", "시발점", "개념", 2.0], ["현우진", "수분감", "기출", 2.5],
    ["현우진", "뉴런", "개념", 4.0], ["현우진", "드릴제로", "N제", 3.5], ["현우진", "드릴", "N제", 4.5],
    ["현우진", "킬링캠프", "실전", 5.0],
    ["김기현", "파운데이션", "기초", 1.5], ["김기현", "킥오프", "개념", 2.0], ["김기현", "기출생각집 2·3점", "기출", 2.0],
    ["김기현", "아이디어", "개념", 3.0], ["김기현", "기출생각집 4점", "기출", 3.5], ["김기현", "싱글커넥션", "N제", 3.0],
    ["김기현", "커넥션", "N제", 3.5], ["김기현", "더블커넥션", "N제", 4.0], ["김기현", "컬렉션", "실전", 4.0],
    ["김기현", "파이널", "실전", 4.0],
    ["김성은", "시불개", "기초", 1.0], ["김성은", "무불개", "개념", 1.5], ["김성은", "시기백", "기출", 2.0],
    ["김성은", "무기백", "기출", 3.0], ["김성은", "확통 전용 N제", "N제", 2.5, true],
    ["엄소연", "MONO", "기초", 2.0], ["엄소연", "TRI", "개념", 2.5], ["엄소연", ".ZERO100", "기출", 3.0],
    ["엄소연", "HEXA", "N제", 4.0], ["엄소연", "DECA", "실전", 4.5],
    ["이미지", "세젤쉬", "기초", 1.0], ["이미지", "미친개념", "개념", 2.0], ["이미지", "미친기분", "기출", 2.5],
    ["이미지", "N티켓", "N제", 3.5], ["이미지", "하루4점10개", "N제", 4.0], ["이미지", "파이널", "실전", 4.0],
    ["김범준", "Starting Block", "개념", 3.5], ["김범준", "KICE Anatomy", "기출", 4.0],
    ["김범준", "The Hurdling", "N제", 5.0], ["김범준", "모의고사", "실전", 5.0],
    ["한석원", "생각의 질서", "개념", 3.0], ["한석원", "알파테크닉", "개념", 4.0], ["한석원", "4의 규칙 시즌1", "N제", 4.0],
    ["한석원", "4의 규칙 시즌2", "N제", 5.0], ["한석원", "화룡점정", "실전", 5.0], ["한석원", "모의고사", "실전", 5.0]
  ];
  var orders = {};
  var CATALOG = RAW.map(function (r) {
    orders[r[0]] = (orders[r[0]] || 0) + 1;
    return { teacher: r[0], platform: TEACHERS[r[0]].platform, title: r[1], stage: r[2],
             difficulty: r[3], probOnly: !!r[4], order: orders[r[0]] };
  });
  // 자료에 나온 등급별 추천 강의
  var GRADE_PICKS = {
    "1": ["현우진|드릴", "김범준|The Hurdling"], "2": ["현우진|뉴런", "한석원|알파테크닉"],
    "3~4": ["김기현|아이디어", "엄소연|TRI"], "5이하": ["김성은|시불개", "이미지|세젤쉬"]
  };
  function gradeBand(g) { if (!g) return null; if (g === 1) return "1"; if (g === 2) return "2"; return g <= 4 ? "3~4" : "5이하"; }
  function targetDifficulty(c) {
    var table = { 1: 4.75, 2: 4.0, 3: 3.0, 4: 2.5 };
    if (c.noBase) return 1.0;
    if (c.current) return table[c.current] || 1.0;
    if (c.target) return table[Math.min(c.target + 1, 9)] || 1.0;
    return 2.5;
  }
  function scoreLecture(l, c, t) {
    var score = 10 - 3 * Math.abs(l.difficulty - t);
    var reasons = ["난이도 " + l.difficulty + " (맞는 난이도 " + t + ")"];
    if (c.stage && l.stage === c.stage) { score += 5; reasons.push("원하는 단계(" + c.stage + ")"); }
    var band = gradeBand(c.current);
    if (band && GRADE_PICKS[band].indexOf(l.teacher + "|" + l.title) >= 0) { score += 2; reasons.push(band + "등급 추천 강의"); }
    if (c.teacher && l.teacher === c.teacher) { score += 5; reasons.push("원하는 강사"); }
    if (c.focusProb && l.probOnly) { score += 3; reasons.push("확통 보강"); }
    if (c.senior && (l.stage === "개념" || l.stage === "기출")) { score += 2; reasons.push("현역: 개념·기출 우선"); }
    return { score: Math.round(score * 100) / 100, reasons: reasons };
  }
  function recommend(c, topN) {
    topN = topN || 3;
    var t = targetDifficulty(c);
    var cands = CATALOG.filter(function (l) { return !c.platform || l.platform === c.platform; });
    if (c.stageOnly && c.stage) {  // 콕 집은 요청이면 그 단계만 (개념 요청에는 기초 포함)
      var allowed = c.stage === "개념" ? ["기초", "개념"] : [c.stage];
      var only = cands.filter(function (l) { return allowed.indexOf(l.stage) >= 0; });
      if (only.length) cands = only;
    }
    var scored = cands.map(function (l) { var s = scoreLecture(l, c, t); return Object.assign({}, l, s); });
    scored.sort(function (a, b) { return b.score - a.score || a.order - b.order; });
    var picked = [], used = {};
    for (var i = 0; i < scored.length && picked.length < topN; i++) {
      if (used[scored[i].teacher]) continue;
      used[scored[i].teacher] = true;
      picked.push(scored[i]);
    }
    return picked;
  }
  function curriculum(teacher) {
    return CATALOG.filter(function (l) { return l.teacher === teacher; }).map(function (l) { return l.title; });
  }

  // ---------- mock_ai.py: 키워드 분석 ----------
  var STAGE_KEYWORDS = [
    ["실전", ["파이널", "실전", "수능 직전", "막판", "모의고사 추천", "모의고사 풀", "모의고사 강의"]],
    ["N제", ["N제", "문제집", "고난도", "준킬러", "킬러", "4점 연습", "문제 많이"]],
    ["기출", ["기출", "평가원 문제"]],
    ["기초", ["기초", "처음", "입문", "수학 포기자"]],
    ["개념", ["개념", "공식", "원리", "막혀", "막히", "안 풀려", "못 풀"]]
  ];
  var REQUEST_KEYWORDS = [
    ["실전", ["실전 모의고사", "모의고사 추천", "모의고사 강의", "파이널 추천"]],
    ["N제", ["N제 추천", "N제 뭐", "N제 골라", "문제집 추천"]],
    ["기출", ["기출문제 분석", "기출 분석", "기출 강의", "기출 추천", "기출문제 추천"]],
    ["개념", ["개념 인터넷 강의", "개념 강의", "개념강", "개념 추천"]]
  ];
  var PLATFORM_KEYWORDS = [["메가스터디", ["메가", "메가스터디"]], ["대성마이맥", ["대성", "마이맥"]]];
  var NO_BASE = ["기초 없음", "수학 포기자", "처음부터", "하나도 모르", "아무것도 모르", "기본도 몰"];
  var PROB = ["확률과 통계", "확률", "통계", "경우의 수"];
  var SENIOR = ["고3", "고삼"];
  var STUCK = ["막혀", "막히", "안 풀려", "못 풀"];
  var TARGET_SUFFIXES = ["목표", "까지", "가", "받", "올리", "찍", "만들", "되", "따", "이 목표"];
  var KNUM = { "일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9 };

  function has(text, list) { return list.some(function (k) { return text.indexOf(k) >= 0; }); }
  function firstMatch(text, table) {
    for (var i = 0; i < table.length; i++) if (has(text, table[i][1])) return table[i][0];
    return null;
  }
  function findGrades(text) {
    var current = null, target = null, m, re = /([1-9]|[일이삼사오육칠팔구])\s*등급/g;
    while ((m = re.exec(text))) {
      var g = /\d/.test(m[1]) ? +m[1] : KNUM[m[1]];
      var before = text.slice(Math.max(0, m.index - 4), m.index);
      var after = text.slice(re.lastIndex, re.lastIndex + 4).replace(/^\s+/, "");
      var isTarget = before.indexOf("목표") >= 0
        || TARGET_SUFFIXES.some(function (s) { return after.indexOf(s) === 0; })
        || (current !== null && (before.indexOf("에서") >= 0 || before.indexOf("→") >= 0));
      if (isTarget) target = target || g; else current = current || g;
    }
    return [current, target];
  }
  function makeAdvice(c) {
    var tips = [];
    if (c.noBase) tips.push("기초가 없다면 진도를 서두르기보다 한 강사의 기초 강의를 끝까지 듣는 게 먼저예요.");
    if (c.senior) tips.push("현역이라면 내신과 병행해야 하니 개념·기출을 한 강사로 빠르게 끝내는 게 좋아요.");
    if (c.current && c.target && c.target < c.current) {
      var gap = c.current - c.target;
      tips.push(gap >= 3 ? gap + "등급을 올려야 하니 개념부터 기출까지 한 강사 커리큘럼을 꾸준히 따라가 보세요."
                         : c.current + "등급에서 " + c.target + "등급은 충분히 노려볼 만해요. 약한 단원 위주로 기출을 반복해 보세요.");
    }
    if (c.stage === "N제" && c.current && c.current >= 4) tips.push("4등급 아래라면 N제보다 기출을 먼저 끝내는 편이 효율적일 수 있어요.");
    else if (c.stage === "실전") tips.push("실전 단계에서는 시간을 재고 푸는 연습과 오답 정리가 가장 중요해요.");
    else if (c.stage === "기출") tips.push("기출은 한 번 풀고 끝내지 말고 2~3번 반복하며 풀이 과정을 정리해 보세요.");
    else if (c.stage === "개념" && c.stuck) tips.push("4점에서 막힌다면 개념을 문제에 적용하는 연습을 해 주는 강의가 잘 맞아요.");
    if (c.focusProb) tips.push("확률과 통계는 범위가 짧아서 전용 강의로 빠르게 보강하기 좋아요.");
    if (c.teacher) tips.push(c.teacher + " 선생님 강의를 먼저 골랐어요. 같은 단원 맛보기 강의를 비교해 보세요.");
    if (!c.current && !c.target && !c.noBase) tips.push("지금 등급과 목표 등급을 알려 주시면 더 정확하게 추천해 드릴게요.");
    if (!tips.length) tips.push("추천 강의의 맛보기 강의를 먼저 들어 보고 결정해 보세요.");
    return tips.slice(0, 2).join(" ");
  }
  function ask(question) {
    var q = normalize(question).trim();
    var g = findGrades(q);
    var request = firstMatch(q, REQUEST_KEYWORDS);
    var teacher = Object.keys(TEACHERS).filter(function (n) { return q.indexOf(n) >= 0; })[0] || null;
    var c = {
      current: g[0], target: g[1],
      stage: request || firstMatch(q, STAGE_KEYWORDS), stageOnly: !!request,
      platform: firstMatch(q, PLATFORM_KEYWORDS), teacher: teacher,
      noBase: has(q, NO_BASE), focusProb: has(q, PROB), stuck: has(q, STUCK), senior: has(q, SENIOR)
    };
    c.advice = makeAdvice(c);
    return c;
  }

  return { normalize: normalize, ask: ask, recommend: recommend, curriculum: curriculum,
           TEACHERS: TEACHERS, CATALOG: CATALOG, STAGES: STAGES };
})();
if (typeof module !== "undefined") module.exports = Engine;
