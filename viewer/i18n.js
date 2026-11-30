// Interface strings. The two Chinese interfaces are named by script only
// (简化字 / 傳統字), without regional or political labels.

export const LANGS = [
  ['ko', '한국어'],
  ['zh-Hans', '中文（简化字）'],
  ['zh-Hant', '中文（傳統字）'],
  ['ja', '日本語'],
  ['en', 'English'],
];

const ko = {
  toc: '목차', view: '시점', sound: '소리', full: '전체', pdf: 'PDF', help: '?',
  t_toc: '목차 (T)', t_view: '시점 초기화 (R)', t_sound: '넘기는 소리 (M)', t_full: '전체 화면 (F)', t_pdf: 'PDF 원본 내려받기', t_help: '도움말 (?)',
  next: '◀ 다음', prev: '이전 ▶', t_next: '다음 장 (←)', t_prev: '이전 장 (→)', t_first: '처음으로 (Home)', t_last: '끝으로 (End)',
  go: '가기', of: '/ {n} 쪽', t_page: '쪽 번호 입력 후 Enter (G)', slider: '위치',
  right: '오른쪽', left: '왼쪽', page: '{n}쪽', front: '앞면', back: '뒷면',
  coverF: '앞표지', coverFin: '앞표지 안쪽', coverBin: '뒤표지 안쪽', coverB: '뒤표지', phCover: '표지', phEnd: '끝',
  ld_paper: '한지를 뜨는 중…', ld_cover: '표지를 꾸미는 중…', ld_plates: '판을 앉히는 중…', carving: '판각 {a}/{b}', ld_edition: '판본을 바꾸는 중…',
  fb_gpu: '이 브라우저에서는 WebGPU를 사용할 수 없습니다. 최신 Chrome·Edge·Safari(17.4 이상) 또는 WebGPU를 켠 Firefox에서 열어 주세요.',
  fb_pdf: 'PDF를 불러오지 못했습니다: ', fb_link: 'PDF로 바로 보기',
  ed_label: '판본', ed_orig: '원문', ed_hans: '간화자', t_ed_orig: '원문 (전통자)', t_ed_hans: '간화자판',
  lang: '언어', contents: '목차', close: '닫기', stage: '3D 선장본 뷰어',
  help_title: '읽는 법',
  help_intro: '오른쪽을 묶은 선장본(線裝本)입니다. 한 장(張)은 PDF 한 쪽을 판심(版心)에서 접은 것이며, 앞면은 왼쪽에, 뒷면은 넘긴 뒤 오른쪽에 보입니다.',
  help_rows: [
    ['← · PageDown · Space', '다음 장'],
    ['→ · PageUp · Shift+Space', '이전 장'],
    ['Home / End', '앞표지 / 뒤표지'],
    ['G', '쪽 번호로 가기'],
    ['T', '목차'],
    ['휠 · + / −', '커서 위치를 중심으로 확대 / 축소'],
    ['오른쪽 끌기 · Shift+끌기', '시점 돌리기 (↑↓ 기울이기, Q/E 회전)'],
    ['가운데 끌기 · Ctrl+끌기', '화면 옮기기'],
    ['R · 시점 버튼', '시점 초기화'],
    ['클릭 · 탭', '책등 왼쪽 = 다음, 오른쪽 = 이전'],
    ['두 번 클릭 · 두 번 탭', '그 자리 확대 / 원래대로'],
    ['옆으로 밀기', '오른쪽으로 = 다음, 왼쪽으로 = 이전 (확대 중에는 빠르게 튕기기)'],
    ['확대 중 한 손가락 끌기', '화면 옮기기'],
    ['두 손가락', '벌리기·오므리기 = 확대, 끌기 = 옮기기, 비틀기 = 회전'],
    ['세 손가락 위아래', '기울이기'],
    ['F · M', '전체 화면 · 소리'],
  ],
  hint_title: '손가락으로 보기',
  hint: ['탭·밀기 = 넘기기', '두 번 탭 = 확대', '두 손가락 = 확대·이동·회전', '세 손가락 위아래 = 기울이기'],
};

const zhHans = {
  toc: '目录', view: '视角', sound: '声音', full: '全屏', pdf: 'PDF', help: '?',
  t_toc: '目录 (T)', t_view: '重置视角 (R)', t_sound: '翻页声 (M)', t_full: '全屏 (F)', t_pdf: '下载原始 PDF', t_help: '说明 (?)',
  next: '◀ 下一页', prev: '上一页 ▶', t_next: '下一页 (←)', t_prev: '上一页 (→)', t_first: '回到开头 (Home)', t_last: '跳到末尾 (End)',
  go: '跳转', of: '/ 共 {n} 页', t_page: '输入页码后按 Enter (G)', slider: '位置',
  right: '右', left: '左', page: '第{n}页', front: '正面', back: '背面',
  coverF: '封面', coverFin: '封面内侧', coverBin: '封底内侧', coverB: '封底', phCover: '封面', phEnd: '末',
  ld_paper: '正在抄造韩纸…', ld_cover: '正在装裱封面…', ld_plates: '正在上版…', carving: '刻版 {a}/{b}', ld_edition: '正在切换版本…',
  fb_gpu: '此浏览器无法使用 WebGPU。请使用最新版 Chrome、Edge、Safari（17.4 及以上），或已启用 WebGPU 的 Firefox。',
  fb_pdf: '无法载入 PDF：', fb_link: '直接查看 PDF',
  ed_label: '版本', ed_orig: '原文', ed_hans: '简化字', t_ed_orig: '原文（传统字）', t_ed_hans: '简化字版',
  lang: '语言', contents: '目录', close: '关闭', stage: '3D 线装书阅读器',
  help_title: '阅读方法',
  help_intro: '本书为右侧装订的线装本。每一张由 PDF 的一页在版心处对折而成：正面显示在左侧，翻过之后背面显示在右侧。',
  help_rows: [
    ['← · PageDown · Space', '下一页'],
    ['→ · PageUp · Shift+Space', '上一页'],
    ['Home / End', '封面 / 封底'],
    ['G', '按页码跳转'],
    ['T', '目录'],
    ['滚轮 · + / −', '以光标为中心放大 / 缩小'],
    ['右键拖动 · Shift+拖动', '旋转视角（↑↓ 倾斜，Q/E 转动）'],
    ['中键拖动 · Ctrl+拖动', '平移画面'],
    ['R · 视角按钮', '重置视角'],
    ['点击 · 轻触', '书脊左侧 = 下一页，右侧 = 上一页'],
    ['双击 · 双触', '放大该处 / 还原'],
    ['横向滑动', '向右 = 下一页，向左 = 上一页（放大时快速轻扫）'],
    ['放大时单指拖动', '平移画面'],
    ['双指', '张合 = 缩放，拖动 = 平移，扭转 = 旋转'],
    ['三指上下', '倾斜'],
    ['F · M', '全屏 · 声音'],
  ],
  hint_title: '手势操作',
  hint: ['轻触·滑动 = 翻页', '双触 = 放大', '双指 = 缩放·平移·旋转', '三指上下 = 倾斜'],
};

const zhHant = {
  toc: '目錄', view: '視角', sound: '聲音', full: '全屏', pdf: 'PDF', help: '?',
  t_toc: '目錄 (T)', t_view: '重設視角 (R)', t_sound: '翻頁聲 (M)', t_full: '全屏 (F)', t_pdf: '下載原始 PDF', t_help: '說明 (?)',
  next: '◀ 下一頁', prev: '上一頁 ▶', t_next: '下一頁 (←)', t_prev: '上一頁 (→)', t_first: '回到開頭 (Home)', t_last: '跳到末尾 (End)',
  go: '跳轉', of: '/ 共 {n} 頁', t_page: '輸入頁碼後按 Enter (G)', slider: '位置',
  right: '右', left: '左', page: '第{n}頁', front: '正面', back: '背面',
  coverF: '封面', coverFin: '封面內側', coverBin: '封底內側', coverB: '封底', phCover: '封面', phEnd: '末',
  ld_paper: '正在抄造韓紙…', ld_cover: '正在裝裱封面…', ld_plates: '正在上版…', carving: '刻版 {a}/{b}', ld_edition: '正在切換版本…',
  fb_gpu: '此瀏覽器無法使用 WebGPU。請使用最新版 Chrome、Edge、Safari（17.4 以上），或已啟用 WebGPU 的 Firefox。',
  fb_pdf: '無法載入 PDF：', fb_link: '直接檢視 PDF',
  ed_label: '版本', ed_orig: '原文', ed_hans: '簡化字', t_ed_orig: '原文（傳統字）', t_ed_hans: '簡化字版',
  lang: '語言', contents: '目錄', close: '關閉', stage: '3D 線裝書閱讀器',
  help_title: '閱讀方法',
  help_intro: '本書為右側裝訂的線裝本。每一張由 PDF 的一頁在版心處對摺而成：正面顯示在左側，翻過之後背面顯示在右側。',
  help_rows: [
    ['← · PageDown · Space', '下一頁'],
    ['→ · PageUp · Shift+Space', '上一頁'],
    ['Home / End', '封面 / 封底'],
    ['G', '按頁碼跳轉'],
    ['T', '目錄'],
    ['滾輪 · + / −', '以游標為中心放大 / 縮小'],
    ['右鍵拖動 · Shift+拖動', '旋轉視角（↑↓ 傾斜，Q/E 轉動）'],
    ['中鍵拖動 · Ctrl+拖動', '平移畫面'],
    ['R · 視角按鈕', '重設視角'],
    ['點擊 · 輕觸', '書脊左側 = 下一頁，右側 = 上一頁'],
    ['雙擊 · 雙觸', '放大該處 / 還原'],
    ['橫向滑動', '向右 = 下一頁，向左 = 上一頁（放大時快速輕掃）'],
    ['放大時單指拖動', '平移畫面'],
    ['雙指', '張合 = 縮放，拖動 = 平移，扭轉 = 旋轉'],
    ['三指上下', '傾斜'],
    ['F · M', '全屏 · 聲音'],
  ],
  hint_title: '手勢操作',
  hint: ['輕觸·滑動 = 翻頁', '雙觸 = 放大', '雙指 = 縮放·平移·旋轉', '三指上下 = 傾斜'],
};

const ja = {
  toc: '目次', view: '視点', sound: '音', full: '全画面', pdf: 'PDF', help: '?',
  t_toc: '目次 (T)', t_view: '視点をリセット (R)', t_sound: 'めくる音 (M)', t_full: '全画面表示 (F)', t_pdf: '元の PDF をダウンロード', t_help: 'ヘルプ (?)',
  next: '◀ 次へ', prev: '前へ ▶', t_next: '次の丁 (←)', t_prev: '前の丁 (→)', t_first: '最初へ (Home)', t_last: '最後へ (End)',
  go: '移動', of: '/ {n} ページ', t_page: 'ページ番号を入力して Enter (G)', slider: '位置',
  right: '右', left: '左', page: '{n}ページ', front: '表', back: '裏',
  coverF: '表表紙', coverFin: '表表紙の裏', coverBin: '裏表紙の裏', coverB: '裏表紙', phCover: '表紙', phEnd: '終',
  ld_paper: '韓紙を漉いています…', ld_cover: '表紙を仕立てています…', ld_plates: '版を据えています…', carving: '彫版 {a}/{b}', ld_edition: '版を切り替えています…',
  fb_gpu: 'このブラウザでは WebGPU を利用できません。最新の Chrome・Edge・Safari（17.4 以降）、または WebGPU を有効にした Firefox で開いてください。',
  fb_pdf: 'PDF を読み込めませんでした：', fb_link: 'PDF を直接見る',
  ed_label: '版', ed_orig: '原文', ed_hans: '簡化字', t_ed_orig: '原文（伝統字体）', t_ed_hans: '簡化字版',
  lang: '言語', contents: '目次', close: '閉じる', stage: '3D 線装本ビューア',
  help_title: '読み方',
  help_intro: '右綴じの線装本です。一丁は PDF の 1 ページを版心で二つ折りにしたもので、表は左側に、めくった後の裏は右側に見えます。',
  help_rows: [
    ['← · PageDown · Space', '次の丁'],
    ['→ · PageUp · Shift+Space', '前の丁'],
    ['Home / End', '表表紙 / 裏表紙'],
    ['G', 'ページ番号へ移動'],
    ['T', '目次'],
    ['ホイール · + / −', 'カーソル位置を中心に拡大 / 縮小'],
    ['右ドラッグ · Shift+ドラッグ', '視点の回転（↑↓ 傾き、Q/E 回転）'],
    ['中ドラッグ · Ctrl+ドラッグ', '画面の移動'],
    ['R · 視点ボタン', '視点をリセット'],
    ['クリック · タップ', '背の左 = 次へ、右 = 前へ'],
    ['ダブルクリック · ダブルタップ', 'その場所を拡大 / 元に戻す'],
    ['横スワイプ', '右へ = 次へ、左へ = 前へ（拡大中はすばやくはじく）'],
    ['拡大中に 1 本指でドラッグ', '画面の移動'],
    ['2 本指', 'ピンチ = 拡大縮小、ドラッグ = 移動、ひねる = 回転'],
    ['3 本指で上下', '傾ける'],
    ['F · M', '全画面 · 音'],
  ],
  hint_title: '指での操作',
  hint: ['タップ・スワイプ = めくる', 'ダブルタップ = 拡大', '2 本指 = 拡大・移動・回転', '3 本指で上下 = 傾ける'],
};

const en = {
  toc: 'Contents', view: 'View', sound: 'Sound', full: 'Full', pdf: 'PDF', help: '?',
  t_toc: 'Contents (T)', t_view: 'Reset view (R)', t_sound: 'Page-turn sound (M)', t_full: 'Full screen (F)', t_pdf: 'Download the original PDF', t_help: 'Help (?)',
  next: '◀ Next', prev: 'Prev ▶', t_next: 'Next leaf (←)', t_prev: 'Previous leaf (→)', t_first: 'To the start (Home)', t_last: 'To the end (End)',
  go: 'Go', of: '/ {n}', t_page: 'Type a page number, then Enter (G)', slider: 'Position',
  right: 'Right', left: 'Left', page: 'p. {n}', front: 'front', back: 'back',
  coverF: 'Front cover', coverFin: 'Inside front cover', coverBin: 'Inside back cover', coverB: 'Back cover', phCover: 'cover', phEnd: 'end',
  ld_paper: 'Making the hanji…', ld_cover: 'Binding the cover…', ld_plates: 'Setting the plates…', carving: 'Plates {a}/{b}', ld_edition: 'Switching edition…',
  fb_gpu: 'WebGPU is not available in this browser. Please open this page in a recent Chrome, Edge or Safari (17.4+), or in Firefox with WebGPU enabled.',
  fb_pdf: 'Could not load the PDF: ', fb_link: 'Open the PDF directly',
  ed_label: 'Edition', ed_orig: 'Original', ed_hans: 'Simplified', t_ed_orig: 'Original text (traditional characters)', t_ed_hans: 'Simplified-character edition',
  lang: 'Language', contents: 'Contents', close: 'Close', stage: '3D thread-bound book viewer',
  help_title: 'How to read',
  help_intro: 'A thread-bound book sewn on the right. Each leaf is one PDF page folded at its centre column (版心): its front shows on the left, and its back shows on the right once turned.',
  help_rows: [
    ['← · PageDown · Space', 'Next leaf'],
    ['→ · PageUp · Shift+Space', 'Previous leaf'],
    ['Home / End', 'Front cover / back cover'],
    ['G', 'Go to a page'],
    ['T', 'Contents'],
    ['Wheel · + / −', 'Zoom in / out around the cursor'],
    ['Right-drag · Shift+drag', 'Rotate the view (↑↓ tilt, Q/E turn)'],
    ['Middle-drag · Ctrl+drag', 'Pan'],
    ['R · View button', 'Reset the view'],
    ['Click · tap', 'Left of the spine = next, right = previous'],
    ['Double-click · double-tap', 'Zoom in here / back out'],
    ['Swipe sideways', 'Right = next, left = previous (flick while zoomed in)'],
    ['One-finger drag while zoomed', 'Pan'],
    ['Two fingers', 'Pinch = zoom, drag = pan, twist = rotate'],
    ['Three fingers up/down', 'Tilt'],
    ['F · M', 'Full screen · sound'],
  ],
  hint_title: 'Touch controls',
  hint: ['Tap · swipe = turn', 'Double-tap = zoom', 'Two fingers = zoom · pan · rotate', 'Three fingers up/down = tilt'],
};

export const STRINGS = { ko, 'zh-Hans': zhHans, 'zh-Hant': zhHant, ja, en };

export function detectLang() {
  const saved = localStorage.getItem('dxts-lang');
  const q = new URLSearchParams(location.search).get('lang');
  for (const c of [q, saved]) if (c && STRINGS[c]) return c;
  for (const l of navigator.languages || [navigator.language || 'en']) {
    const s = l.toLowerCase();
    if (s.startsWith('ko')) return 'ko';
    if (s.startsWith('ja')) return 'ja';
    if (s.startsWith('zh')) return /hant|-tw|-hk|-mo/.test(s) ? 'zh-Hant' : 'zh-Hans';
    if (s.startsWith('en')) return 'en';
  }
  return 'en';
}

export const fmt = (s, vars) => s.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');
