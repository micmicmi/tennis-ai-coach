/* English i18n dictionary & language switcher for reports/process/index_new.html */
(function (root) {
  'use strict';

  const LANG_KEY = 'tennis-coach-lang';
  const heRe = /[\u0590-\u05FF]/;
  const inlineOnly = new Set([
    'A', 'B', 'BDI', 'BDO', 'BR', 'CODE', 'EM', 'I', 'KBD', 'MARK', 'Q',
    'S', 'SAMP', 'SMALL', 'SPAN', 'STRONG', 'SUB', 'SUP', 'U', 'VAR', 'TSPAN'
  ]);
  const attrNames = ['alt', 'aria-label', 'data-caption', 'data-summary-meta', 'data-title', 'data-video-title', 'title'];
  const norm = s => String(s || '').replace(/\s+/g, ' ').trim();

  const META_EN = {
    title: 'Tennis AI Coach | Research & Engineering Report',
    description: 'Tennis AI Coach - Computer Vision & Deep Learning'
  };

  // Normalized innerHTML (as serialized by browser DOM) -> English innerHTML
  const HTML_EN = {
    'דוח מחקר והנדסה · ראייה ממוחשבת מונוקולרית בסמארטפון': 'Research & Engineering Report · Monocular Smartphone Computer Vision',
    '▶ וידאו מנותח MP4': '▶ Analyzed Video MP4',
    'מעבר לאפליקציה': 'Open App',
    '<span class="subnav-idx">01</span> מטרה ומחקר': '<span class="subnav-idx">01</span> Goal & Research',
    '<span class="subnav-idx">02</span> סטטוס רכיבים': '<span class="subnav-idx">02</span> Components',
    '<span class="subnav-idx">03</span> דאטה וארכיטקטורה': '<span class="subnav-idx">03</span> Architecture',
    '<span class="subnav-idx">04</span> אירועים ופיזיקה': '<span class="subnav-idx">04</span> Events & Physics',
    '<span class="subnav-idx">05</span> תוצאות': '<span class="subnav-idx">05</span> Results',
    '<span class="subnav-idx">06</span> אבחון כשלים': '<span class="subnav-idx">06</span> Diagnostics',
    '<span class="subnav-idx">07</span> תקציר ממצאים': '<span class="subnav-idx">07</span> Key Findings',
    '<span class="subnav-idx">08</span> סבב נוסף': '<span class="subnav-idx">08</span> Retrain',
    '<span class="subnav-idx">09</span> זיהוי בסביבות': '<span class="subnav-idx">09</span> Environments',
    '<span class="subnav-idx">10</span> המשך עבודה': '<span class="subnav-idx">10</span> Future Work',
    '<span class="subnav-idx">A</span> יומן 27 שלבים': '<span class="subnav-idx">A</span> Stage Log',
    'העדכון האחרון · 02.12.2026': 'Latest Update · 02.12.2026',
    'העדכון האחרון · 01.12.2026': 'Latest Update · 01.12.2026',
    'העדכון האחרון · 30.11.2026': 'Latest Update · 30.11.2026',
    'ממצאי המחקר ההיסטוריים והמשך בדיקת זיהוי הכדור': 'Historical Research Findings &amp; Ongoing Ball Detection Diagnostics',
    'בבדיקה ההיסטורית של ששת הסשנים דווחו <strong>0 פגיעות קיר עודפות</strong> במדגם שנבדק; אין להכליל את התוצאה לכל סרטון או לכל גרסה של האפליקציה. בבדיקות מאוחרות יותר נמצאו החמצות בסביבות צילום חדשות, ולכן נמשכת בדיקת זיהוי הכדור, האירועים והזיווג. <a href="#tracknet-experiment">ניסוי TrackNet</a> מציג כיוון מבטיח לצד המגבלות שנמצאו, ואינו משנה את המודל הפעיל באפליקציה.': 'Across the historical evaluation of the six sessions, <strong>0 false-positive wall impacts</strong> were reported on the tested sample; this cannot be assumed for every video or app version. Subsequent checks in new filming environments revealed misses, prompting deeper diagnostics of ball detection, events, and pairing. <a href="#tracknet-experiment">The TrackNet experiment</a> shows promising proximity near the wall alongside domain limitations, without altering the active app model.',
    '<span class="kicker-dot"></span> <span>מחקר הנדסי · Computer Vision &amp; Deep Learning · פרויקט גמר 2026</span>': '<span class="kicker-dot"></span> <span>Engineering Research · Computer Vision &amp; Deep Learning · Capstone Project 2026</span>',
    'מאימון מודל <br> למאמן טניס ויזואלי <span class="hero-highlight">מצלמה אחת. אפס חיישנים. 100% ראייה ממוחשבת.</span>': 'From Model Training <br> to a Visual Tennis Coach <span class="hero-highlight">One Camera. Zero Sensors. 100% Computer Vision.</span>',
    'מערכת ראייה ממוחשבת מונוקולרית שמנתחת סרטון סמארטפון של אימון טניס מול קיר — בלי חיישני מהירות או עומק — ומפיקה תצוגה חיה על הווידאו וסיכום אימון לשיפור ביצועים: ספירת חבטות, סיווג Forehand / Backhand, מפת פגיעות בקיר (הומוגרפיה דו־ממדית) ואומדן מהירות מעוף.': 'A monocular computer vision system that analyzes smartphone wall-tennis videos—without speed or depth sensors—producing live on-video analytics and a post-session coaching summary: stroke count, Forehand / Backhand classification, 2D homography wall impact map, and flight speed estimation.',
    'דוח זה מדגים בניית פתרון טכנולוגי משלב הדאטה ועד לאפליקציה בענן תוך חשיפה מלאה של הדרך ההנדסית, כולל תיקונים, כשלים ופריצות דרך.': 'This report demonstrates building an end-to-end engineering solution from data to a cloud application—with full transparency into fixes, failures, and breakthroughs.',
    'תוצאות ומדדים': 'Results & Metrics',
    '<span>▶</span><span>צפייה בווידאו המנותח</span>': '<span>▶</span><span>Watch Analyzed Video</span>',
    '<span>RF-DETR Small + MediaPipe Pose + Wall Impulse · לחצו להפעלת הווידאו המנותח</span>': '<span>RF-DETR Small + MediaPipe Pose + Wall Impulse · Click to play analyzed video</span>',
    '<span>פגיעות קיר (Wall Impulse)</span><span class="badge badge-ok" dir="ltr">0 FP</span>': '<span>Wall Impacts (Wall Impulse)</span><span class="badge badge-ok" dir="ltr">0 FP</span>',
    'Recall <strong class="mono">63.1%</strong> ו־Precision <strong class="mono">100%</strong> (<span class="mono">41/65</span>). <span style="white-space:nowrap;">ב־<bdi dir="ltr">Final Test</bdi>:</span> <span class="mono">4/7</span> בלי אף טעות.': 'Recall <strong class="mono">63.1%</strong> &amp; Precision <strong class="mono">100%</strong> (<span class="mono">41/65</span>). <span style="white-space:nowrap;">In <bdi dir="ltr">Final Test</bdi>:</span> <span class="mono">4/7</span> with 0 errors.',
    '<span>מגעי מחבט (Contact NMS)</span><span class="badge badge-info"><bdi dir="ltr">±5</bdi> פריימים</span>': '<span>Racket Contacts (Contact NMS)</span><span class="badge badge-info"><bdi dir="ltr">±5</bdi> frames</span>',
    '<span class="mono">41/70</span> חבטות ב־Precision של <strong class="mono">74.5%</strong>. <span style="white-space:nowrap;">ב־<bdi dir="ltr">Session 05</bdi>:</span> <strong class="mono">66.7% R</strong> (<span class="mono">F1 75.0%</span>).': '<span class="mono">41/70</span> strokes at <strong class="mono">74.5%</strong> Precision. <span style="white-space:nowrap;">In <bdi dir="ltr">Session 05</bdi>:</span> <strong class="mono">66.7% R</strong> (<span class="mono">F1 75.0%</span>).',
    '<span>סיווג FH / BH וזיווג</span><span class="badge badge-ok">מותנה יד</span>': '<span>FH / BH &amp; Pairing</span><span class="badge badge-ok">Hand-conditioned</span>',
    '<span class="mono">22/23</span> סיווגים נכונים (<strong class="mono">100%</strong> ב־<bdi dir="ltr">01-05</bdi>). בזיווג חבטה-קיר: <strong class="mono">43.1% R</strong> ו־<span class="mono">84.8% P</span> (<span class="mono">100%</span> ב־05).': '<span class="mono">22/23</span> correct (<strong class="mono">100%</strong> in <bdi dir="ltr">01-05</bdi>). Stroke-wall pairing: <strong class="mono">43.1% R</strong> &amp; <span class="mono">84.8% P</span> (<span class="mono">100%</span> in 05).',
    '<span>גלאי עצמים (RF-DETR)</span><span class="badge badge-neutral" dir="ltr">8.9 ms</span>': '<span>Object Detector (RF-DETR)</span><span class="badge badge-neutral" dir="ltr">8.9 ms</span>',
    'אומן על <span class="mono">187</span> תמונות (<span class="mono">38</span> ב־Test פנימי). כיסוי כדור בווידאו מלא: <span class="mono">40.8%-78.0%</span>.': 'Trained on <span class="mono">187</span> images (<span class="mono">38</span> internal Test). Full-video ball coverage: <span class="mono">40.8%-78.0%</span>.',
    'השורה התחתונה: זיהוי הקיר והאפליקציה מוכנים לעבודה, אבל כיסוי הכדור מגביל את ה-Recall': 'Bottom Line: Wall Detection and the App Are Production-Ready, While Ball Coverage Limits Recall',
    'הקפאנו את הפייפליין, בדקנו אותו פעם אחת על <code>session05</code> (<bdi dir="ltr">Blind Final Test</bdi>), וחיברנו אותו מקצה לקצה לאפליקציית Web חיה. הלוגיקה הפיזיקלית עובדת מצוין (<strong>0 False Positives</strong> בקיר בכל 6 הסרטונים), הזיווג מדויק והסיווג אמין כשהמשתמש בוחר יד דומיננטית. הפער היחיד שנשאר הוא בגלאי: כשהכדור נמרח במהירות גבוהה או עובר מול המראה, <strong>RF-DETR</strong> פשוט לא רואה אותו.': 'We froze the pipeline, evaluated it once on <code>session05</code> (<bdi dir="ltr">Blind Final Test</bdi>), and connected it end-to-end to a live web application. The physics logic works cleanly (<strong>0 False Positives</strong> on wall impacts across all 6 videos), pairing is accurate, and stroke classification is reliable when the user selects their dominant hand. The remaining bottleneck is the detector: when the ball blurs at high speed or crosses the mirror background, <strong>RF-DETR</strong> misses it.',
    '01 · הגדרת בעיה': '01 · Problem Definition',
    'מטרת המוצר ושאלת המחקר': 'Product Goal & Research Question',
    'הגדרת בעיה מצומצמת ובת-ביצוע: שחקן יחיד, קיר יחיד, טלפון חכם סטנדרטי וסרטון אימון קצר.': 'A focused, tractable problem scope: single player, single wall, standard smartphone, and a short practice video.',
    'שאלת המחקר': 'Research Question',
    'שאלת המחקר המרכזית': 'Core Research Question',
    'האם מצלמת סמארטפון אחת יכולה להפיק מדדי אימון אמינים על קיר טניס - <br> <strong>ספירת חבטות</strong>, <strong>סיווג (כף יד / גב יד)</strong>, <strong>מיקום פגיעה בקיר</strong> ו<strong>מהירות מעוף ממוצעת</strong> <br> בלי להסתיר את מגבלות הדיוק?': 'Can a single smartphone camera produce reliable wall-tennis practice metrics - <br> <strong>stroke count</strong>, <strong>Forehand / Backhand classification</strong>, <strong>wall impact location</strong>, and <strong>average flight speed</strong> <br> without hiding accuracy limits?',
    'נמדד ישירות · נתוני גלם וחיזויי גלאים': 'Directly Measured · Raw Data &amp; Detector Predictions',
    'פריימים, FPS וחותמות זמן ישירות מהווידאו': 'Frames, FPS, and timestamps directly from video',
    'תיבות זיהוי (שחקן, כדור, מחבט), 33 נקודות שלד ופריימי מגע/קיר': 'Detection boxes (player, ball, racket), 33 pose landmarks, and contact/wall frames',
    'בקרה: סף ביטחון גלאי (<bdi dir="ltr">&gt; 0.50</bdi>) והשוואה מול תיוג אמת.': 'Control: detector confidence threshold (&gt; 0.50) and comparison against ground-truth labels.',
    'מוערך בקירוב · חישוב פיזיקלי': 'Approximated · Computed Physics',
    'זמן מעוף בין מגע לפגיעה ומהירות ממוצעת (מרחק ÷ זמן)': 'Flight time between contact and impact, plus average speed (distance ÷ time)',
    'אומדן מסלול, כבידה ווקטורי תנועה -לא מהירות רגעית': 'Trajectory estimate, gravity braking, and motion vectors - not instantaneous velocity',
    'בקרה: פסילה אוטומטית מעל 250 קמ״ש (חריג פיזיקלי).': 'Control: automatic rejection above 250 km/h (non-physical outlier).',
    'מוסק · היוריסטיקה וספים אלגוריתמיים': 'Inferred · Heuristics &amp; Algorithmic Thresholds',
    'סיווג כף יד / גב יד וזוויות כתפיים ואגן': 'Forehand / Backhand classification plus shoulder and hip angles',
    'דגלי טכניקה והמלצות האימון הסופיות': 'Technique flags and conservative coaching cues',
    'בקרה: באי־ודאות המערכת נמנעת מסיווג (unknown).': 'Control: on uncertainty, the system abstains (unknown).',
    'האפליקציה המחוברת': 'Connected Web App',
    'חוויית המוצר שמומשה מקצה לקצה': 'End-to-End Product Experience',
    'התהליך הפעיל באפליקציה: <strong>העלאת סרטון אימון + בחירת יד וכיול קיר ← ניתוח אוטומטי אסינכרוני (FastAPI + SSE) ← צפייה בנגן או בחלון מוגדל עם דשבורד ותובנות אימון</strong>, כאשר המדדים מתעדכנים מסונכרנים לציר הזמן של הסרטון תוך הצגת ספי אמינות ברורים לכל ערך.': 'The live workflow in the app: <strong>Upload practice video + select hand &amp; calibrate wall → Asynchronous automated analysis (FastAPI + SSE) → Watch in the player or expanded modal with live dashboard &amp; coaching insights</strong>, with metrics synchronized to the video timeline and explicit reliability thresholds for every value.',
    'הפרדה קפדנית בין נמדד, מוערך ומוסק': 'Strict Separation Between Measured, Estimated, and Inferred',
    '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--court-emerald); flex-shrink:0;"></span> <strong style="color:var(--court-emerald); font-size:0.9rem;">נמדד ישירות · (100% ודאות במקור)</strong>': '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--court-emerald); flex-shrink:0;"></span> <strong style="color:var(--court-emerald); font-size:0.9rem;">Directly Measured · (100% Source Certainty)</strong>',
    'פריימים, קצב FPS וחותמות זמן הם נתוני מקור. תיבות הזיהוי של השחקן, הכדור והמחבט (BBoxes), 33 נקודות השלד (Landmarks) ופריימי אירועי המגע והפגיעה בקיר הם חיזויים אוטומטיים הניתנים להשוואה מול תיוג אנושי.': 'Frames, FPS, and timestamps are source data. Player, ball, and racket bounding boxes (BBoxes), 33 skeletal landmarks, and contact/wall-impact event frames are automated predictions directly comparable against human labels.',
    'בקרת שגיאה: בדיקת ביטחון הגלאי (מעל 0.50).': 'Error control: detector confidence threshold (&gt; 0.50).',
    '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--sky-blue); flex-shrink:0;"></span> <strong style="color:var(--sky-blue); font-size:0.9rem;">מוערך בקירוב · פיזיקה מחושבת (90% ודאות)</strong>': '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--sky-blue); flex-shrink:0;"></span> <strong style="color:var(--sky-blue); font-size:0.9rem;">Approximated · Computed Physics (90% Certainty)</strong>',
    'זמן המעוף (flight time) בין מגע לפגיעה ומהירות המעוף הממוצעת (מרחק ידני לקיר חלקי זמן הטיסה), וכן בלימת הכבידה ווקטורי התנועה במסלול הכדור. זהו אומדן ממוצע, לא מדידת מהירות רגעית.': 'Flight time between contact and wall impact, average flight speed (user-entered wall distance divided by flight time), gravity deceleration, and ball trajectory motion vectors. This is an average estimate, not instantaneous speed.',
    'בקרת שגיאה: פסילה אוטומטית מעל 250 קמ״ש (חריג פיזיקלי).': 'Error control: automatic rejection above 250 km/h (non-physical outlier).',
    '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--amber-warn); flex-shrink:0;"></span> <strong style="color:var(--amber-warn); font-size:0.9rem;">מוסק· הסקה היוריסטית (ע"פ סף ביטחון) </strong>': '<span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--amber-warn); flex-shrink:0;"></span> <strong style="color:var(--amber-warn); font-size:0.9rem;">Inferred · Heuristic Rules (Confidence-Gated)</strong>',
    'סיווג צד החבטה (Forehand / Backhand), דגלי טכניקה, זוויות מפרקי הכתפיים והאגן והמלצות האימון של המאמן האוטונומי מבוססים על יחס גיאומטרי וספים אלגוריתמיים.': 'Stroke side classification (Forehand / Backhand), technique flags, shoulder/hip joint angles, and autonomous coaching cues are derived from geometric ratios and algorithmic thresholds.',
    'בקרת שגיאה: באי-ודאות המערכת נמנעת מסיווג (unknown / Abstain).': 'Error control: on uncertainty, the system abstains (unknown / Abstain).',
    '02 · סטטוס רכיבים': '02 · Component Status',
    'מוכן לעבודה, תלוי בקלט, או חסום': 'Production-Ready, Input-Dependent, or Blocked',
    'מיפוי יבש של שבעת רכיבי המערכת. אפשר לסנן לפי סטטוס כדי לראות מיד איפה הסיכון.': 'An objective audit of the seven system components. Filter by status to see immediately where risk lies.',
    'כל הרכיבים (7)': 'All Components (7)',
    'מוכן (3)': 'Ready (3)',
    'תלוי קלט (2)': 'Input-Dependent (2)',
    'חסם פעיל (2)': 'Active Blocker (2)',
    'רכיב': 'Component',
    'סטטוס': 'Status',
    'מה אומת בפועל': 'Verified Evidence',
    'המגבלה הפעילה': 'Active Limitation',
    '<strong>חלוקת הדאטה (Data Split)</strong>': '<strong>Data Split</strong>',
    '<span class="badge badge-ok">הושלם</span>': '<span class="badge badge-ok">Complete</span>',
    '<span class="mono">111 / 38 / 38</span> לפי סשנים שלמים; <code>session05</code> נשמר אטום מבחוץ.': '<span class="mono">111 / 38 / 38</span> split by full sessions; <code>session05</code> remained sealed.',
    'המבחן נקי מכוונון, אבל כל הסרטונים צולמו בסצנת פנים דומה.': 'The test is free of tuning, though all videos were filmed in a similar indoor room.',
    '<strong>Ground Truth ותיוג ידני בלתי-תלוי</strong>': '<strong>Ground Truth &amp; Independent Manual Labeling</strong>',
    '<span class="mono">70</span> מגעים, <span class="mono">67</span> פגיעות קיר (<span class="mono">65</span> ודאיות בגרסת <code>r3</code>), <span class="mono">6</span> כיולי קיר ואימות Hash.': '<span class="mono">70</span> contacts, <span class="mono">67</span> wall impacts (<span class="mono">65</span> high-certainty in <code>r3</code>), <span class="mono">6</span> wall calibrations, and hash verification.',
    'פריים 613 הוכרע ידנית כרצפה; סקירת תיוג שנייה עדיין פתוחה.': 'Frame 613 was adjudicated as floor bounce; second-pass annotation audit remains open.',
    '<strong>גלאי עצמים (RF-DETR Small)</strong>': '<strong>Object Detector (RF-DETR Small)</strong>',
    '<span class="badge badge-err">צוואר בקבוק</span>': '<span class="badge badge-err">Bottleneck</span>',
    '<span class="mono">97.7% mAP@50</span> (מקורי) + אימון <code dir="ltr">v2</code> (<span class="mono">37</span> פריימים קשים, <span class="mono">98.07% mAP@50</span>) וחיתוך <code dir="ltr">Wall-Crop</code> (<span class="mono">&lt;42%</span>).': '<span class="mono">97.7% mAP@50</span> (original) + <code dir="ltr">v2</code> training (<span class="mono">37</span> hard frames, <span class="mono">98.07% mAP@50</span>) &amp; conditional <code dir="ltr">Wall-Crop</code> (<span class="mono">&lt;42%</span>).',
    'דיוק גבוה בתמונות עודנו מוגבל בווידאו רחוק ומהיר (<span class="mono">58.1%</span> Recall בקיר); טשטוש תנועה.': 'High still-image accuracy remains bounded on distant fast video (<span class="mono">58.1%</span> wall Recall); motion blur.',
    '<strong>בדיקת וידאו חיצונית (05)</strong>': '<strong>External Video Run (05)</strong>',
    '<span class="badge badge-err">חסם כיסוי</span>': '<span class="badge badge-err">Coverage Blocker</span>',
    'כל <span class="mono">569/569</span> הפריימים עובדו ב-12:48 דקות, וה-overlay נבדק חזותית.': 'All <span class="mono">569/569</span> frames processed in 12:48 min, and overlay was visually verified.',
    '<span class="mono">48.9%</span> כיסוי כדור אינו Recall כי אין תיבות GT לכל פריים.': '<span class="mono">48.9%</span> ball coverage is not Recall because per-frame GT boxes do not exist.',
    '<strong>מנח גוף (MediaPipe Pose)</strong>': '<strong>Body Pose (MediaPipe Pose)</strong>',
    '<span class="badge badge-warn">תלוי קלט</span>': '<span class="badge badge-warn">Input-Dependent</span>',
    'כיסוי כולל <span class="mono">93.9%</span> (<span class="mono">3,458/3,682</span>); ב-05: <span class="mono">96.7%</span>; <span class="mono">100%</span> סיווג ב-01-05.': 'Overall coverage <span class="mono">93.9%</span> (<span class="mono">3,458/3,682</span>); in 05: <span class="mono">96.7%</span>; <span class="mono">100%</span> classification in 01-05.',
    'הפלט הוא 2D בלי ולידציה ביומכנית, והזנת יד שגויה הופכת את הסיווג.': 'Output is 2D without biomechanical validation, and wrong handedness flips classification.',
    '<strong>אירועים וזיווג (NMS + Wall)</strong>': '<strong>Events &amp; Pairing (NMS + Wall)</strong>',
    '<span class="badge badge-ok">אומת ושודרג</span>': '<span class="badge badge-ok">Verified &amp; Upgraded</span>',
    'בסיס: <span class="mono">41/65, 0 FP</span> בקיר ו־<span class="mono">P 100%</span> בזיווג <span class="mono">05</span>; לאחר תיקון <span class="mono">1+2</span> על <span class="mono">11</span> סרטוני GT: קיר <span class="mono">F1 71.8%</span>, זיווג <span class="mono">F1 60.6%</span> (פי <span class="mono">7.5</span> ב־YouTube).': 'Baseline: <span class="mono">41/65, 0 FP</span> wall &amp; <span class="mono">100% P</span> pairing on <span class="mono">05</span>; after Fix <span class="mono">1+2</span> on <span class="mono">11</span> GT videos: wall <span class="mono">F1 71.8%</span>, pairing <span class="mono">F1 60.6%</span> (<span class="mono">7.5×</span> on YouTube).',
    'ההחמצות הנותרות (<span class="mono">41.9%</span> בקיר) מגיעות מהיעלמות הכדור בגלאי, ולא מכלל הזיווג.': 'Remaining misses (<span class="mono">41.9%</span> wall) stem from missed ball detections, not pairing rules.',
    '<strong>אפליקציית Web (FastAPI + SSE)</strong>': '<strong>Web Application (FastAPI + SSE)</strong>',
    '<span class="badge badge-warn">חיה ברשת · תלוית קלט</span>': '<span class="badge badge-warn">Live Online · Input-Dependent</span>',
    'אשף 4 שלבים, העלאה מדורגת ב־4 MiB, סריקה במעבר אחד, גלאי <code dir="ltr">v2</code> (<code dir="ltr">local/auto</code> + הורדת משקלים בענן), סשן דמו מוכן (<span class="mono">597</span> פ׳, <span class="mono">9</span> חבטות) ופריסה חיה ב־Hugging Face Spaces.': '4-step wizard, 4 MiB chunked upload, single-pass scan, <code dir="ltr">v2</code> detector (<code dir="ltr">local/auto</code> + on-demand weights), bundled Demo session (<span class="mono">597</span>f, <span class="mono">9</span> strokes), and live Hugging Face Spaces hosting.',
    'אמינות התובנות תלויה בבחירת יד נכונה, במרחק שהוזן ובכיסוי הכדור; ריצה בענן על CPU איטית מ־GPU מקומי.': 'Insight reliability depends on handedness, entered wall distance, and ball coverage; cloud CPU runtime is slower than local GPU.',
    '03 · דאטה וארכיטקטורה': '03 · Data & Architecture',
    'איך מנענו Data Leakage, ומה קורה לכל פריים במנוע': 'Preventing Data Leakage & Per-Frame Engine Pipeline',
    'פיצול לפי סשן שלם, סריקה במעבר אחד ומבנה צינור העיבוד בן 7 השלבים.': 'Whole-session splitting, single-pass scanning, and the 7-stage processing pipeline.',
    '187 תמונות במערך (111 אימון, 38 אימות, 38 מבחן פנימי; Roboflow v2) + Session 05 שמור ל־<bdi dir="ltr">Blind Final Test</bdi>': '187 Dataset Images (111 Train, 38 Validation, 38 Internal Test; Roboflow v2) + Session 05 Reserved for <bdi dir="ltr">Blind Final Test</bdi>',
    'Auto-Orient בלבד · בלי Augmentation שמעוות קנה מידה': 'Auto-Orient only · No scale-distorting augmentation',
    'חלוקה אקראית הייתה מפזרת פריימים כמעט זהים (בהפרש 33ms) בין Train ל-Test ומנפחת את הדיוק. לכן פיצלנו לפי סשן שלם ושמרנו את <strong>Session 05</strong> (<span class="mono">569</span> פריימים) סגור עד לריצת המבחן. הערת מדידה: בתיוג ה-GT (גרסת <code>r3</code>) נרשמו 67 אירועי קיר, ומתוכם <strong>65 פגיעות ודאיות</strong> משמשות להערכת הדיוק (2 אירועים לא-ודאיים/מחוץ לפריים הוחרגו).': 'Random frame splitting would scatter near-identical frames (33 ms apart) across Train and Test, inflating accuracy. We therefore split by whole session and kept <strong>Session 05</strong> (<span class="mono">569</span> frames) sealed until evaluation. Measurement note: GT (<code>r3</code>) lists 67 wall events, of which <strong>65 high-certainty impacts</strong> are scored (2 uncertain/off-frame events excluded).',
    'סשן': 'Session',
    'תפקיד': 'Split Role',
    'יד דומיננטית': 'Dominant Hand',
    'פריימים': 'Frames',
    'כיסוי כדור (<bdi dir="ltr">RF-DETR ≥0.50</bdi>)': 'Ball Coverage (RF-DETR ≥0.50)',
    'מגעים (GT)': 'Contacts (GT)',
    'פגיעות קיר (זוהו מתוך GT)': 'Wall Impacts (Detected / GT)',
    'טווח מהירות (2.0m)': 'Speed Range (2.0m)',
    'ימין': 'Right',
    'שמאל': 'Left',
    'סה״כ': 'Total',
    '6 סשנים': '6 Sessions',
    '2 ימין · 4 שמאל': '2 Right · 4 Left',
    'שבעת שלבי הפייפליין: מווידאו גולמי לדשבורד חי': 'The 7-Stage Pipeline: From Raw Video to Live Dashboard',
    'שלב 4 (Kalman) נשאר לבדיקת זמינות בלבד. זיהוי האירועים בשלב 5 רץ ישירות על תצפיות <strong>RF-DETR</strong> כדי לשמור על חדות דחף הבלימה.': 'Stage 4 (Kalman) remains for availability monitoring only. Stage 5 event detection runs directly on <strong>RF-DETR</strong> observations to preserve sharp impact deceleration.',
    'קלט וכיול': 'Input & Calibration',
    'קריאת וידאו (4MB) + כיול קיר (4 פינות), מרחק ויד': 'Video ingestion (4MB) + wall calibration (4 corners), distance & hand',
    'זיהוי עצמים': 'Object Detection',
    'RF-DETR Small (v2) + Wall-Crop מותנה': 'RF-DETR Small (v2) + Conditional Wall-Crop',
    'Contact NMS + Wall Impulse מנורמל (2D)': 'Contact NMS + Normalized Wall Impulse (2D)',
    'שלד ומנח': 'Body Pose',
    'MediaPipe Pose (33 נק׳)': 'MediaPipe Pose (33 pts)',
    'מעקב כדור': 'Ball Tracking',
    'Kalman (רציפות בלבד · לא לאירועים)': 'Kalman (continuity only · not for events)',
    'זיהוי אירועים': 'Event Detection',
    'פיזיקה וסיווג': 'Physics & Classification',
    'פלט מסונכרן': 'Synchronized Output',
    'SSE Live + Canvas + ייצוא MP4': 'SSE Live + Canvas + MP4 Export',
    '<strong>סריקה במעבר אחד:</strong> אוספים זיהויים ו-Pose תוך כדי קריאת הפריימים, ללא שמירת כל פריימי הווידאו בזיכרון.': '<strong>Single-pass scan:</strong> Detections and pose landmarks are collected as frames stream in, without holding the entire video in memory.',
    '<strong>Cache מקומי (<code>detections.json</code>):</strong> משנים לוגיקת אירועים ומריצים מחדש (<code>reuse_detections=true</code>) כאשר גיבובי המודל והווידאו תואמים למטמון.': '<strong>Local cache (<code>detections.json</code>):</strong> Adjust event rules and re-run (<code>reuse_detections=true</code>) whenever the model and video hashes match.',
    '<strong>הזרמת SSE בזמן אמת:</strong> חבטות זורמות לדפדפן תוך כדי סריקה, ו-<code>results_ready</code> מאפשר להציג תוצאות לפני סיום קידוד ה-MP4, כשנדרש רינדור.': '<strong>Real-time SSE streaming:</strong> Strokes stream to the browser mid-scan, and <code>results_ready</code> lets users inspect results before MP4 rendering finishes.',
    '04 · זיהוי אירועים ופיזיקה': '04 · Event Detection & Physics',
    '<strong>עדכון ייצור (<span class="mono">01.12.2026</span> · Fix #1):</strong> במנוע האפליקציה הנוכחי ספי הדחף מנורמלים אוטומטית ל־<code>FPS</code> (בסיס <span class="mono">30</span>) ולגובה הפריים (<span class="mono">1920px</span>), בתוספת גיבוי דחף דו־ממדי (<span class="mono">|Δv| ≥ 3.5</span>) להפרדה במצלמות רחוקות ב־YouTube (<a href="#youtube-training">ראו פרק 08</a>).': '<strong>Production Update (<span class="mono">01.12.2026</span> · Fix #1):</strong> In the current production engine, impulse thresholds auto-normalize by <code>FPS</code> (base <span class="mono">30</span>) and frame height (<span class="mono">1920px</span>), with a 2D impulse fallback (<span class="mono">|Δv| ≥ 3.5</span>) for distant YouTube walls (<a href="#youtube-training">see Chapter 08</a>).',
    'איך פיקסלים הופכים לחבטות, פגיעות קיר ומהירות': 'How Pixels Become Strokes, Wall Impacts, and Speed',
    'המתמטיקה והכללים שמאחורי המנוע: כיול הקיר ב־2D, סימולטורים למהירות ולסיווג החבטה, והפרדת פגיעות אמיתיות מרעש ומכפילויות.': 'The math and rules behind the engine: 2D wall calibration, interactive speed and stroke simulators, and separating true impacts from noise and duplicates.',
    '1. כיול קיר וסימולטור מהירות': '1. Wall Calibration & Speed Simulator',
    '2. סימולטור Forehand / Backhand': '2. Forehand / Backhand Simulator',
    '3. איך מבדילים קיר מרצפה ומחבט': '3. Separating Wall from Floor & Racket',
    '4. פתרון בעיית שרשור המגעים': '4. Solving Contact Chaining',
    'פריים כיול מקורי מול מיפוי הומוגרפי מנורמל': 'Original Calibration Frame vs. Normalized Homography Map',
    '6 מתוך 6 Sessions מכוילים': '6 of 6 Sessions Calibrated',
    'לחיצה להגדלה ⤢': 'Click to enlarge ⤢',
    'קלט: פריים כיול פינות הקיר <code>Session 01</code>': 'Input: <code>Session 01</code> wall corner calibration frame',
    'מסמנים את 4 פינות הקיר בתמונה (TL, TR, BR, BL), ופונקציית ההומוגרפיה מיישרת את המרובע המשופע לריבוע יחידה מנורמל (<span class="mono">0..1</span>) ללא תלות בזווית הצילום.': 'Mark the 4 wall corners in the image (TL, TR, BR, BL), and the homography warps the skewed quad into a normalized unit square (<span class="mono">0..1</span>) regardless of camera angle.',
    'פגיעה מנורמלת': 'Normalized Impact',
    'קואורדינטות מנורמלות (u, v):': 'Normalized coordinates (u, v):',
    'כל נקודת פגיעה נשמרת הן בפיקסלים (<code>image_point</code>) והן במיקום יחסי במישור הקיר (<code>wall_point</code> בטווח <span class="mono">0..1</span>).': 'Each impact point is stored both in pixels (<code>image_point</code>) and in normalized wall-plane coordinates (<code>wall_point</code> in <span class="mono">0..1</span>).',
    'נוסחת המהירות הממוצעת <bdi dir="ltr">(Estimated Speed)</bdi>': 'Average Speed Formula <bdi dir="ltr">(Estimated Speed)</bdi>',
    'החישוב מבוסס על המרחק שהוזן בין השחקן לקיר ועל מספר הפריימים בין מגע המחבט לפגיעה בקיר. בסרטון של 30 פריימים לשנייה, כל פריים נמשך כ־0.033 שניות. <strong style="color: var(--text-primary); background: rgba(5, 150, 105, 0.14); padding: 0.1rem 0.35rem; border-radius: 4px;">מחלקים את המרחק בזמן ומכפילים ב־3.6 לקבלת מהירות משוערת בקמ״ש. זו הערכה לפי מרחק שהוזן, ולא מדידת מסלול תלת־ממדי.</strong> הסימולטור מדגים את הנוסחה.': 'Calculation uses the user-entered player-to-wall distance and frame count between racket contact and wall impact. At 30 FPS, each frame spans ~0.033 s. <strong style="color: var(--text-primary); background: rgba(5, 150, 105, 0.14); padding: 0.1rem 0.35rem; border-radius: 4px;">Divide distance by flight time and multiply by 3.6 to obtain estimated speed in km/h. This is an estimate from entered distance, not a 3D trajectory measurement.</strong> Try the simulator below.',
    'סימולטור אינטראקטיבי: קביעת מהירות המעוף לפי מרחק וזמן': 'Interactive Simulator: Flight Speed from Distance & Frame Delta',
    'מרחק השחקן מהקיר (d):': 'Player distance from wall (d):',
    '4.0 מטר': '4.0 m',
    "<span>2.0 מ' (מינימום)</span> <span>4.0 מ' (ברירת מחדל)</span> <span>6.0 מ' (מקסימום)</span>": '<span>2.0 m (min)</span> <span>4.0 m (default)</span> <span>6.0 m (max)</span>',
    'פריימים בין מגע לפגיעה (Δf ב-30 FPS):': 'Frames between contact & impact (Δf at 30 FPS):',
    "18 פריימים (0.60 שנ')": '18 frames (0.60 s)',
    '<span>6 פריימים (0.20s - חבטה מהירה)</span> <span>18 פריימים (0.60s)</span> <span>36 פריימים (1.20s - קשת גבוהה)</span>': '<span>6 frames (0.20s - fast shot)</span> <span>18 frames (0.60s)</span> <span>36 frames (1.20s - high arc)</span>',
    'מהירות מעוף מחושבת (Estimated Speed)': 'Computed Flight Speed (Estimated Speed)',
    '24.0 <span style="font-size:1.1rem; font-weight:600;">קמ״ש</span>': '24.0 <span style="font-size:1.1rem; font-weight:600;">km/h</span>',
    'טווח תקין · חבטת אימון מבוקרת': 'Normal range · Controlled practice shot',
    'חישוב: <bdi id="speedCalcFormula" dir="ltr">4.0 m / 0.60 s × 3.6 = 24.0 km/h</bdi>': 'Formula: <bdi id="speedCalcFormula" dir="ltr">4.0 m / 0.60 s × 3.6 = 24.0 km/h</bdi>',
    'למה בחירת היד הדומיננטית היא שדה חובה': 'Why Dominant Hand Selection Is Mandatory',
    'הפונקציה <code>classify_stroke()</code> בודקת באיזה צד של הכתפיים נמצא הכדור ברגע המגע (<code>dx</code>), ומשאירה רצועת הימנעות במרכז (<code>|dx| &lt; 0.15</code>).': '<code>classify_stroke()</code> checks which side of the shoulders the ball is on at contact (<code>dx</code>), leaving a central abstain band (<code>|dx| &lt; 0.15</code>).',
    'סשנים <strong>01-02</strong> צולמו ביד ימין ו-<strong>03-06</strong> ביד שמאל. בחירה שגויה של היד הופכת כל Forehand ל-Backhand. הזיזו את הכדור והחליפו יד כדי לראות את ההשפעה:': 'Sessions <strong>01-02</strong> were filmed right-handed and <strong>03-06</strong> left-handed. Selecting the wrong hand flips every Forehand to Backhand. Drag the slider and toggle hand to see:',
    'בחירת יד דומיננטית:': 'Dominant hand:',
    'יד ימין (Right)': 'Right-handed',
    'יד שמאל (Left)': 'Left-handed',
    '<span>היסט כדור ממרכז הכתפיים (dx)</span><span class="mono" id="dxVal">+0.45</span>': '<span>Ball offset from shoulder center (dx)</span><span class="mono" id="dxVal">+0.45</span>',
    'Forehand (כף יד)': 'Forehand',
    'יד ימין + כדור בצד הדומיננטי ← סיווג כף יד ברור.': 'Right hand + ball on dominant side → clear Forehand.',
    '<span style="font-weight: 800;">איך מוצאים פגיעת קיר בווידאו </span>? הכלל פשוט: במעוף חופשי באוויר כוח המשיכה תמיד מושך את הכדור כלפי מטה, כך שרק פגיעה פיזית במשהו יכולה לעצור או להאט לו פתאום את הנפילה. לכן נוסחת פגיעת הקיר היא: תמצא איפה הכדור קיבל מכה שעצרה לו את הנפילה החופשית, בתנאי שהוא קטן ורחוק (ליד הקיר), לא בגובה הרצפה, ולא קיבל זינוק מהירות של מחבט. כדי לוודא שהגלאי לא יתבלבל בין פגיעת קיר לבין אירועים דומים בווידאו, בדקנו את 65 פגיעות הקיר הוודאיות מכל 6 הסרטונים (34 ב־Train, 24 ב־Validation ו־7 ב־Final Test). כך הגדרנו כללי הפרדה ברורים בין 4 מצבים שונים- בלי לייצר אפילו התראת שווא אחת:': '<span style="font-weight: 800;">How do we find a wall impact in video?</span> The rule is simple: during free flight, gravity continuously pulls the ball downward, so only a physical impact can abruptly halt or reverse its drop. Thus the wall-impact rule looks for a sudden upward impulse stopping free fall-provided the ball is small and far away (near the wall), above floor height, and without a racket-swing speed spike. Across all 65 high-certainty wall impacts in the 6 videos (34 Train, 24 Validation, 7 Final Test), these four separation rules produced zero false positives:',
    '0 FP בכל 6 הסשנים': '0 FP across all 6 sessions',
    '<span class="concept-num">1</span> בלימה אנכית חדה (פגיעה בקיר)': '<span class="concept-num">1</span> Sharp Vertical Impulse (Wall Impact)',
    'ההפרש בין המהירות האנכית אחרי הפגיעה (<span class="mono">vy,out</span>) למהירות לפניה (<span class="mono">vy,in</span>) חייב להיות <span class="mono">≤ -4.0 px/frame</span> -כלומר בלימה חדה או שינוי כיוון מהיר מעלה.': 'The change between post-impact vertical velocity (<span class="mono">vy,out</span>) and pre-impact velocity (<span class="mono">vy,in</span>) must satisfy <span class="mono">≤ -4.0 px/frame</span>-a sharp upward deceleration or reversal.',
    '<strong>מפריד מ:</strong> מעוף חופשי באוויר, נפילה חופשי תחת כבידה, או תנועה רציפה ללא פגיעה חדה.': '<strong>Separates from:</strong> free flight, gravity drop, or smooth motion without sudden impact.',
    '<strong>מפריד מ:</strong> מעוף חופשי באוויר, נפילה חופשית תחת כבידה, או תנועה רציפה ללא פגיעה חדה.': '<strong>Separates from:</strong> free flight, gravity drop, or smooth motion without sudden impact.',
    'בלימת כדור': 'Ball Deceleration',
    '<span class="concept-num">2</span> גובה מנורמל על הקיר וסינון רצפה ומחבט': '<span class="concept-num">2</span> Normalized Wall Height &amp; Floor/Racket Filtering',
    'הקואורדינטה האנכית המנורמלת בקיר המכויל (<span class="mono">v_wall</span>) חייבת להיות בטווח <span class="mono">[0, 0.85]</span> -מעל תפר הרצפה, ותוך חסימת האצת מחבט (<span class="mono">s2 ≤ 2.3·s1</span> וגם <span class="mono">s2 &lt; 40 px/fr</span>).': 'The normalized vertical coordinate on the calibrated wall (<span class="mono">v_wall</span>) must lie in <span class="mono">[0, 0.85]</span>-above the floor seam-while blocking racket acceleration (<span class="mono">s2 ≤ 2.3·s1</span> and <span class="mono">s2 &lt; 40 px/fr</span>).',
    '<strong>מפריד מ:</strong> פגיעות רצפה בתחתית המסגרת (<span class="mono">v &gt; 0.85</span>, כולל פריים 613) ומגעי מחבט שמאיצים את הכדור בחדות.': '<strong>Separates from:</strong> floor bounces near the bottom edge (<span class="mono">v &gt; 0.85</span>, including frame 613) and racket hits that sharply accelerate the ball.',
    'קיר תקין · v ∈ [0, 0.85]': 'Valid Wall · v ∈ [0, 0.85]',
    '✕ רצפה (<tspan direction="ltr" unicode-bidi="isolate">v &gt; 0.85</tspan>)': '✕ Floor (v &gt; 0.85)',
    '✕ האצת מחבט': '✕ Racket Acceleration',
    '<span class="concept-num">3</span> גודל הכדור לפי חציון של 5 פריימים': '<span class="concept-num">3</span> 5-Frame Median Ball Size',
    'החציון של המימד הקטן בתיבת הזיהוי (<span class="mono">min(w, h)</span>) על פני חלון של 5 פריימים (<span class="mono">k-2</span> עד <span class="mono">k+2</span>) חייב להישאר <span class="mono">≤ 45 px</span>.': 'The median of the smaller bounding-box dimension (<span class="mono">min(w, h)</span>) across a 5-frame window (<span class="mono">k-2</span> to <span class="mono">k+2</span>) must remain <span class="mono">≤ 45 px</span>.',
    '<strong>מפריד מ:</strong> כדרור והכנה קרוב למצלמה (קוטר <span class="mono">52-62 px</span>) ורעשי רקע גדולים, בלי להיכשל מטשטוש רגעי בפריים יחיד.': '<strong>Separates from:</strong> close-to-camera dribbling/prep (<span class="mono">52-62 px</span> diameter) and large background artifacts without failing on single-frame blur.',
    '<span class="concept-num">4</span> כדרור והכנה': '<span class="concept-num">4</span> Dribbling &amp; Prep',
    'הכדור קרוב למצלמה: קוטר חציוני של <span class="mono">52-62 px</span>. מסננים כל כדור שגדול מסף הקיר הרחוק (<span class="mono">≤ 45 px</span>).': 'Ball is close to the camera: median diameter <span class="mono">52-62 px</span>. Any ball larger than the far-wall threshold (<span class="mono">≤ 45 px</span>) is filtered out.',
    '<strong>תוצאה בכל 6 הסשנים:</strong> כל אירועי ההכנה סוננו בלי לפסול פגיעות קיר מטושטשות.': '<strong>Result across all 6 sessions:</strong> all prep events filtered out without rejecting motion-blurred wall hits.',
    '✕ כדרור והכנה': '✕ Dribbling &amp; Prep',
    '✓ פגיעת קיר': '✓ Wall Impact',
    'פתרון בעיית שרשור המגעים — שרשור טרנזיטיבי מול Contact NMS (±25 פריימים)': 'Solving Contact Chaining — Transitive Chaining vs. Contact NMS (±25 frames)',
    '<strong>במילים פשוטות:</strong> בכל חבטה הכדור נמצא ליד המחבט במשך כמה פריימים רצופים, ולכן המערכת חייבת לבחור פריים אחד שמייצג את המכה ולא לספור אותה שוב ושוב. ב<strong>שרשור טרנזיטיבי</strong>, כל מועמד מחק את שכנו בתגובת שרשרת כמו אבני דומינו — ולעיתים בלע גם את החבטה הבאה. ב־<code>Contact NMS</code>, לעומת זאת, נבחר פריים המגע המדויק ביותר וסביבו מנוקה חלון קבוע של <span class="mono">±25</span> פריימים בלבד, בלי לפגוע בחבטות הבאות.': '<strong>In plain terms:</strong> on every stroke the ball stays near the racket for several consecutive frames, so the system must pick one frame to represent the hit rather than counting it over and over. With <strong>transitive chaining</strong>, each candidate suppressed its neighbor in a domino chain reaction — sometimes swallowing the next stroke as well. With <code>Contact NMS</code>, by contrast, the sharpest contact frame is selected and only a fixed <span class="mono">±25</span>-frame window around it is cleared, without affecting subsequent strokes.',
    '<span style="font-size:0.8rem; color:var(--text-muted);\">האתגר: ריבוי מועמדים סמוכים למגע כדור-מחבט (Contact) לאורך ציר הזמן</span>': '<span style="font-size:0.8rem; color:var(--text-muted);">Challenge: multiple adjacent ball-racket contact candidates along the timeline</span>',
    '<span style="font-size:0.8rem; color:var(--text-muted);">האתגר: ריבוי מועמדים סמוכים למגע כדור-מחבט (Contact) לאורך ציר הזמן</span>': '<span style="font-size:0.8rem; color:var(--text-muted);">Challenge: multiple adjacent ball-racket contact candidates along the timeline</span>',
    'שרשור טרנזיטיבי': 'Transitive Chaining',
    'איחוד מועמדים בשרשרת (א׳→ב׳→ג׳) ללא גבול': 'Unbounded chain merging (A→B→C)',
    'אם פריים א׳ קרוב לפריים ב׳, ופריים ב׳ קרוב לפריים ג׳ — שלושתם מאוחדים לאותה חבטה גם כשפריים ג׳ כבר רחוק מפריים א׳. כך נוצרים אשכולות של 86–101 פריימים שבולעים בטעות חבטות נפרדות.': 'If frame A is close to frame B, and B is close to C, all three merge into a single stroke even when C is far from A — creating 86–101 frame clusters that accidentally swallow separate strokes.',
    'מחיקה': 'Suppressed',
    'מעל 25 פריימים (שרשור דומינו)': '> 25 frames (domino chaining)',
    'מגע ראשון': 'First Contact',
    'חבטה שנייה שנבלעה': '2nd Stroke Swallowed',
    'תוצאה: 7 מתוך 13 החמצות מגע ב-Validation נבלעו בגלל שרשור יתר.': 'Outcome: 7 of 13 missed contacts in Validation were swallowed by over-chaining.',
    'הגישה החדשה · Contact NMS (contact-nms-v1)': 'New Approach · Contact NMS (contact-nms-v1)',
    'דיכוי לא-מקסימום (Non-Maximum Suppression) ממוקד': 'Targeted Non-Maximum Suppression (NMS)',
    'בחירת המועמד בעל ציון הקרבה הגבוה ביותר (פסגת המגע החזקה).': 'Select the candidate with the strongest proximity score (peak contact).',
    'מחיקת שכנים ישירים בלבד בתוך חלון קבוע של <span class="mono">±25</span> פריימים.': 'Suppress direct neighbors only within a fixed <span class="mono">±25</span> frame window.',
    'ללא שרשור הלאה -כל מגע אמיתי מחוץ לחלון נשמר.': 'No transitive cascading - every real contact outside the window is preserved.',
    'מגע חזק ביותר': 'Peak Contact',
    '±25 פריימים': '±25 frames',
    'מגע שנשמר': 'Preserved Contact',
    'תוצאה: מניעת שרשור יתר -שיפור F1 ב-Train ל-63.6%, בזיווג 04 ל-75.0% וב-Final Test 05 ל-75.0% (±5).': 'Outcome: prevented over-chaining - improved Train F1 to 63.6%, Pairing 04 to 75.0%, and Final Test 05 to 75.0% (±5).',
    '05 · תוצאות המדידה': '05 · Measured Results',
    'דיוק מלא בקיר, פער בכיסוי הכדור': 'Full Wall Precision, Gap in Ball Coverage',
    'כל המדדים מול תיוג ידני עצמאי (לפני הרצת המודל), השוואת RF-DETR מול Kalman ומפת הפגיעות המנורמלת לכל 6 הסשנים.': 'All metrics scored against independent pre-run manual labels, RF-DETR vs. Kalman comparison, and normalized impact maps across all 6 sessions.',
    'לוח תוצאות (±3 / ±5)': 'Scoreboard (±3 / ±5)',
    'RF-DETR מול Kalman': 'RF-DETR vs. Kalman',
    'מפת פגיעות בקיר (6 סשנים)': 'Wall Impact Map (6 Sessions)',
    'Pose וזמינות תפיסה (6 סשנים)': 'Pose & Perception Availability (6 Sessions)',
    'מדד (6 סשנים)': 'Metric (6 Sessions)',
    'אמת (<span dir="ltr">GT</span>)': 'Ground Truth (<span dir="ltr">GT</span>)',
    'סבילות <span dir="ltr">±3</span> פריימים': '<span dir="ltr">±3</span> Frame Tolerance',
    'סבילות <span dir="ltr">±5</span> פריימים': '<span dir="ltr">±5</span> Frame Tolerance',
    'שורה תחתונה': 'Takeaway',
    '<span class="metric-title">מגעי מחבט</span><span class="metric-sub">Contact NMS</span>': '<span class="metric-title">Racket Contacts</span><span class="metric-sub">Contact NMS</span>',
    'NMS שיפר את ה-F1 מול שרשור טרנזיטיבי; הכיסוי עדיין מוגבל על ידי הגלאי.': 'NMS improved F1 over transitive chaining; coverage remains detector-limited.',
    '<span class="metric-title">פגיעות קיר</span><span class="metric-sub">Wall Impulse</span>': '<span class="metric-title">Wall Impacts</span><span class="metric-sub">Wall Impulse</span>',
    '0 התראות שווא ותוצאה זהה ב-<span dir="ltr">±3</span> וב-<span dir="ltr">±5</span> (דיוק של <span dir="ltr">0-1</span> פריים).': '0 false positives and identical scores at <span dir="ltr">±3</span> and <span dir="ltr">±5</span> (<span dir="ltr">0-1</span> frame timing precision).',
    '<span class="metric-title">זיווג חבטה-קיר</span><span class="metric-sub">Pairing</span>': '<span class="metric-title">Stroke-Wall Pairing</span><span class="metric-sub">Pairing</span>',
    'תלוי בזיהוי המגע; כששני האירועים קיימים, השיוך מדויק.': 'Depends on contact detection; when both events exist, pairing is exact.',
    '<span class="metric-title">סיווג חבטה</span><span class="metric-sub">Forehand / Backhand</span>': '<span class="metric-title">Stroke Classification</span><span class="metric-sub">Forehand / Backhand</span>',
    '<span class="metric-primary is-emerald">100%</span> <span class="metric-breakdown-he">4/4 זוגות · 5/5 חבטות</span>': '<span class="metric-primary is-emerald">100%</span> <span class="metric-breakdown-he">4/4 pairs · 5/5 strokes</span>',
    '100% ב-01-05 עם יד נכונה; בחוסר Pose מחזיר <code>unknown</code>.': '100% across 01-05 with correct hand; missing Pose returns <code>unknown</code>.',
    '<strong style="color:var(--court-emerald-dark);">*</strong> כל שלוש פגיעות הקיר שפוספסו ב־<code>session05</code> (פריימים 11, 262 ו־344) קרו בגלל 0 זיהויי כדור ב־RF-DETR.': '<strong style="color:var(--court-emerald-dark);">*</strong> All three missed wall impacts in <code>session05</code> (frames 11, 262, and 344) occurred due to 0 RF-DETR ball detections.',
    'RF-DETR Small · דיוק mAP@50 לפי מחלקה (Test פנימי)': 'RF-DETR Small · Per-Class mAP@50 (Internal Test)',
    '<span>player (שחקן)</span><span class="mono">100.0%</span>': '<span>player</span><span class="mono">100.0%</span>',
    '<span>tennis_racket (מחבט)</span><span class="mono">100.0%</span>': '<span>tennis_racket</span><span class="mono">100.0%</span>',
    '<span>tennis_ball (3 החמצות ב-Motion Blur)</span><span class="mono">93.0%</span>': '<span>tennis_ball (3 Motion-Blur misses)</span><span class="mono">93.0%</span>',
    'אימות <span class="mono">99.0%</span> ← מבחן פנימי <span class="mono">97.7%</span> (<span class="mono">Δ -1.3%</span>) · 27 אפוקים, 512×512, השהיה <span class="mono">8.9 ms</span>.': 'Val <span class="mono">99.0%</span> → Internal Test <span class="mono">97.7%</span> (<span class="mono">Δ -1.3%</span>) · 27 epochs, 512×512, latency <span class="mono">8.9 ms</span>.',
    'Wall Impulse · יציבות בין Train, Val ו-Final Test': 'Wall Impulse · Stability Across Train, Val & Final Test',
    '21 מ-22 הפגיעות ב-Train זוהו בסטייה של 0 פריימים; כל 3 ההחמצות ב-05 היו בלי זיהוי כדור.': '21 of 22 Train impacts were detected at 0-frame offset; all 3 misses in 05 had zero ball detections.',
    'זמינות גבוהה יותר לא אומרת מיקום מדויק יותר': 'Higher Availability Does Not Mean Higher Position Accuracy',
    'מדדנו ידנית <span class="mono">292</span> פריימים ב-3 סשני האימון (71 ב-01, 79 ב-02, 142 ב-06). בכל מדגם, <strong>RF-DETR</strong> היה מדויק בהרבה:': 'We manually measured <span class="mono">292</span> frames across the 3 training sessions (71 in 01, 79 in 02, 142 in 06). In every stratum, <strong>RF-DETR</strong> was far more accurate:',
    'סשן ומדגם': 'Session & Stratum',
    '01 · מדגם אחיד (8)': '01 · Uniform Sample (8)',
    '01 · מקרי אי-שיוך (22)': '01 · Unassociated Cases (22)',
    '02 · מדגם אחיד (14)': '02 · Uniform Sample (14)',
    '02 · מקרי אי-שיוך (31)': '02 · Unassociated Cases (31)',
    '06 · מדגם אחיד (20)': '06 · Uniform Sample (20)',
    '06 · מקרי אי-שיוך (86)': '06 · Unassociated Cases (86)',
    '<strong>המחיר בפגיעות קיר:</strong> RF-DETR תפס <span class="mono">63.1%</span> (41/65, 0 FP), בזמן ש-Kalman ירד ל-<span class="mono">55.9%</span> ב-Train, <span class="mono">50.0%</span> ב-Val ו-<span class="mono">42.9%</span> ב-05.': '<strong>Wall impact cost:</strong> RF-DETR captured <span class="mono">63.1%</span> (41/65, 0 FP), whereas Kalman dropped to <span class="mono">55.9%</span> in Train, <span class="mono">50.0%</span> in Val, and <span class="mono">42.9%</span> in 05.',
    'זיהוי אירועים: השוואת <bdi dir="ltr">RF-DETR</bdi> ו־<bdi dir="ltr">Kalman</bdi>': 'Event Detection: <bdi dir="ltr">RF-DETR</bdi> vs. <bdi dir="ltr">Kalman</bdi>',
    'אירועים שזוהו מתוך אירועי האמת בקבוצת הוולידציה. כל פס מייצג שיעור מתוך 100%.': 'Detected events out of validation ground truth. Each bar represents a percentage out of 100%.',
    'פגיעות בקיר': 'Wall Impacts',
    '<span>ללא קלמן · <bdi dir="ltr">RF-DETR</bdi></span><strong><bdi dir="ltr">15/24 · 62.5%</bdi></strong>': '<span>Without Kalman · <bdi dir="ltr">RF-DETR</bdi></span><strong><bdi dir="ltr">15/24 · 62.5%</bdi></strong>',
    '<span>עם קלמן</span><strong><bdi dir="ltr">12/24 · 50%</bdi></strong>': '<span>With Kalman</span><strong><bdi dir="ltr">12/24 · 50%</bdi></strong>',
    'ירידה של 12.5 נקודות אחוז עם קלמן': 'Drop of 12.5 percentage points with Kalman',
    'מגעי מחבט': 'Racket Contacts',
    '<span>ללא קלמן · <bdi dir="ltr">RF-DETR</bdi></span><strong><bdi dir="ltr">11/24 · 45.8%</bdi></strong>': '<span>Without Kalman · <bdi dir="ltr">RF-DETR</bdi></span><strong><bdi dir="ltr">11/24 · 45.8%</bdi></strong>',
    '<span>עם קלמן</span><strong><bdi dir="ltr">3/24 · 12.5%</bdi></strong>': '<span>With Kalman</span><strong><bdi dir="ltr">3/24 · 12.5%</bdi></strong>',
    'ירידה של 33.3 נקודות אחוז עם קלמן': 'Drop of 33.3 percentage points with Kalman',
    'מסלול חלק יותר אינו בהכרח שימושי יותר לזיהוי אירועים; התוצאות תומכות בבחירה ב־RF-DETR, אך אינן מוכיחות לבדן את הסיבה לירידה.': 'A smoother trajectory is not necessarily more useful for event detection; results support choosing RF-DETR, though they do not alone prove the cause of the drop.',
    'מה קורה למסלול בפועל?': 'What Happens to the Trajectory?',
    'Frame 590 · לחצו להגדלה': 'Frame 590 · Click to enlarge',
    'למה נשארנו עם הזיהוי הישיר (<bdi dir="ltr">RF-DETR</bdi>) ולא עם <bdi dir="ltr">Kalman + Recovery</bdi>:': 'Why we kept direct detections (<bdi dir="ltr">RF-DETR</bdi>) over <bdi dir="ltr">Kalman + Recovery</bdi>:',
    'מנגנון <bdi dir="ltr">Recovery</bdi> אמנם משלים פריימים חסרים (כיסוי שעלה מ־<bdi dir="ltr">48.9%</bdi> ל־<bdi dir="ltr">60.8%</bdi> ב־<bdi dir="ltr">session05</bdi>) ועוצר את הסטיות החריגות של <bdi dir="ltr">Kalman</bdi> (מעל <bdi dir="ltr" style="white-space:nowrap;">500 px</bdi>).': 'While <bdi dir="ltr">Recovery</bdi> fills missing frames (raising coverage from <bdi dir="ltr">48.9%</bdi> to <bdi dir="ltr">60.8%</bdi> in <bdi dir="ltr">session05</bdi>) and stops <bdi dir="ltr">Kalman</bdi> runaway drift (&gt; <bdi dir="ltr" style="white-space:nowrap;">500 px</bdi>),',
    'מנגד, החלקת המסלול של <bdi dir="ltr">Kalman</bdi> משטחת את הקפיצה החדה במהירות (<code dir="ltr" style="padding:0.05rem 0.3rem;">Δvy</code>) ברגע הפגיעה בקיר ומאחרת אותה בפריים, וזה בדיוק האות שגלאי הקיר מחפש.': 'smoothing flattens the sharp velocity jump (<code dir="ltr" style="padding:0.05rem 0.3rem;">Δvy</code>) at wall impact and delays it by a frame-the exact signal the wall detector relies on.',
    'לכן המנוע נשען על הזיהויים הישירים של <bdi dir="ltr">RF-DETR</bdi> בלבד, ו־<bdi dir="ltr">Recovery</bdi> נשאר כבוי כברירת מחדל.': 'Hence the engine uses direct <bdi dir="ltr">RF-DETR</bdi> detections only, with <bdi dir="ltr">Recovery</bdi> disabled by default.',
    'תרשים הסבר: איך עובד חיזוי והתאוששות (Kalman Recovery) ↗': 'Diagram: How Kalman Prediction &amp; Recovery Works ↗',
    'מפת קיר מנורמלת (u, v)': 'Normalized Wall Map (u, v)',
    '<strong style="color:#34d399;">מפת קיר מנורמלת (u, v)</strong> <span class="mono" id="wallSessionMeta" style="color:#94a3b8;">session05 · Final Test · 2.0m · 5 ממופים</span>': '<strong style="color:#34d399;">Normalized Wall Map (u, v)</strong> <span class="mono" id="wallSessionMeta" style="color:#94a3b8;">session05 · Final Test · 2.0m · 5 mapped</span>',
    'אזור סינון רצפה (<tspan direction="ltr" unicode-bidi="isolate">v &gt; 0.85</tspan>)': 'Floor Filter Zone (v &gt; 0.85)',
    '<span><span style="color:#34d399;">●</span> Forehand</span> <span><span style="color:#38bdf8;">●</span> Backhand</span> <span>לחצו על נקודה להדגשה</span>': '<span><span style="color:#34d399;">●</span> Forehand</span> <span><span style="color:#38bdf8;">●</span> Backhand</span> <span>Click a point to highlight</span>',
    'זוג / חבטה': 'Pair / Stroke',
    'סוג': 'Type',
    'מגע ← קיר': 'Contact → Wall',
    'זמן מעוף (Δt)': 'Flight Time (Δt)',
    'מהירות משוערת': 'Est. Speed',
    'מיקום (u, v)': 'Coords (u, v)',
    '<strong>זוג 1</strong>': '<strong>Pair 1</strong>',
    'ללא מיקום': 'No coords',
    '<strong>זוג 2</strong>': '<strong>Pair 2</strong>',
    '<strong>זוג 3</strong>': '<strong>Pair 3</strong>',
    '<strong>זוג 4</strong>': '<strong>Pair 4</strong>',
    '<strong>זוג 5</strong>': '<strong>Pair 5</strong>',
    '<strong>זוג 7</strong>': '<strong>Pair 7</strong>',
    '<strong>זוג 8</strong>': '<strong>Pair 8</strong>',
    'כיסוי MediaPipe Pose על פריימים עם שחקן (93.9% בממוצע)': 'MediaPipe Pose Coverage on Player Frames (93.9% Avg)',
    'כשמפרק מוסתר או מתחת ל-<code>0.65</code>, המערכת שומרת <code>null</code> ולא מנחשת (ב-01 מרפק ימין זמין רק ב-24.6%). ב-05, מגע 206 קיבל <code>unknown</code> (<code>0.320</code>) בדיוק מהסיבה הזו.': 'When a joint is occluded or below <code>0.65</code>, the system stores <code>null</code> instead of guessing (in 01, right elbow is available in only 24.6%). In 05, contact 206 received <code>unknown</code> (<code>0.320</code>) for this exact reason.',
    'איך מחושב ציון האמינות (45 / 35 / 20)': 'How Reliability Score Is Computed (45 / 35 / 20)',
    'בזוג משויך: 45% למגע, 35% לפגיעה בקיר ו-20% לביטחון הצד (במגע בלי קיר: 65%/35%). ב-05 חבטות מדודות קיבלו <strong class="mono">0.726-0.874</strong> לעומת <span class="mono">0.320</span> בחוסר Pose.': 'In a paired stroke: 45% contact, 35% wall impact, 20% side confidence (unpaired contact: 65%/35%). In 05, measured strokes scored <strong class="mono">0.726-0.874</strong> vs. <span class="mono">0.320</span> when Pose was missing.',
    'MediaPipe Pose 2D · לחצו להגדלה': 'MediaPipe Pose 2D · Click to enlarge',
    'זמינות שכבת התפיסה (כדור, מחבט ושלד) בששת סשני המחקר': 'Perception Layer Availability (Ball, Racket & Pose) Across All 6 Study Sessions',
    '<span><i class="availability-key" style="--key-color: var(--amber-warn);"></i>כיסוי כדור (<bdi dir="ltr">RF-DETR ≥ 0.50</bdi>)</span> <span><i class="availability-key" style="--key-color: var(--sky-blue);"></i>כיסוי מחבט</span> <span><i class="availability-key" style="--key-color: var(--court-emerald);"></i>כיסוי Pose (כשזוהה שחקן)</span>': '<span><i class="availability-key" style="--key-color: var(--amber-warn);"></i>Ball Coverage (RF-DETR ≥ 0.50)</span> <span><i class="availability-key" style="--key-color: var(--sky-blue);"></i>Racket Coverage</span> <span><i class="availability-key" style="--key-color: var(--court-emerald);"></i>Pose Coverage (when player detected)</span>',
    'זמינות שכבת התפיסה באחוזים לפי סשן': 'Perception availability (%) by session',
    'כדור': 'Ball',
    'מחבט': 'Racket',
    'Pose כאשר זוהה שחקן': 'Pose (when player detected)',
    'כיסוי הוא שיעור הפריימים שבהם הרכיב היה זמין לצינור העיבוד- לא Recall מול תיבות אמת.': 'Coverage is the fraction of frames where the component was available to the pipeline - not Recall against GT bounding boxes.',
    'בדיקות מגעי מחבט': 'Racket Contact Tests',
    'בדקנו קרבת כדור למחבט עד 120 פיקסלים וסינון כפילויות בחלון 25 פריימים (Contact NMS: Non-Maximum Suppression שבוחר את פסגת השיא ומדכא שכנים ישירים בטווח ±25 פריימים ללא שרשור), עם תצפיות שכנות ב־±4 פריימים. הריצות בוצעו על שלושת סרטוני האימון (01 r3, 02, 06), שני סשני ה־Validation (03, 04) וסרטון ה־Final Test (session05) בתצורת Contact NMS הנעולה.': 'We evaluated ball-racket proximity up to 120 px and deduplication within a 25-frame window (Contact NMS: picks the peak and suppresses direct neighbors within ±25 frames without chaining), with ±4 frame neighbor observations, across all 3 Train (01 r3, 02, 06), 2 Validation (03, 04), and Final Test (session05) videos using the frozen Contact NMS configuration.',
    'ציר זמן: תיוג מול תוצאת הניסוי': 'Timeline: Ground Truth vs. Experiment Output',
    'סרטון להצגה': 'Session to display',
    '<span><b class="event-timeline-match">●</b> התאמה בטווח ±3 פריימים</span><span><b class="event-timeline-extra">■</b> אירוע ללא התאמה</span><span><b class="event-timeline-miss">×</b> אירוע מתויג שהוחמץ</span>': '<span><b class="event-timeline-match">●</b> Match within ±3 frames</span><span><b class="event-timeline-extra">■</b> Unmatched event (FP)</span><span><b class="event-timeline-miss">×</b> Missed GT event (FN)</span>',
    'השוואת אירועי מגע ופגיעה בקיר לאורך הסרטון': 'Comparison of contact and wall-impact events along the video',
    'עיגול מסמן התאמה, ריבוע מסמן אירוע ללא התאמה, ואיקס מסמן תיוג שהוחמץ.': 'Circle marks a match, square marks an unmatched prediction, and cross marks a missed GT event.',
    'מגע מחבט · תיוג': 'Contact · Ground Truth',
    'מגע מחבט · Kalman': 'Contact · Kalman',
    'פגיעה בקיר · תיוג': 'Wall · Ground Truth',
    'פגיעת קיר · Wall Impulse (RF-DETR)': 'Wall · Wall Impulse (RF-DETR)',
    'מגעי המחבט ופגיעות הקיר (Wall Impulse) מוצגים לפי זמן על סשני האימון (01, 02, 06), Validation (03, 04) ו-Final Test (05). סשני האימון מציגים היסטורית את ריצת הבסיס (Kalman), בעוד 03-05 וטבלת הסשנים המלאה מציגים את תצורת RF-DETR / NMS הנעולה.': 'Racket contacts and wall impacts (Wall Impulse) plotted over time across Train (01, 02, 06), Validation (03, 04), and Final Test (05). Train timelines historically show the Kalman baseline run, while 03-05 and the full session table reflect the frozen RF-DETR / NMS configuration.',
    'מגע מחבט · RF-DETR': 'Contact · RF-DETR',
    'מגע מחבט · RF-DETR (NMS)': 'Contact · RF-DETR (NMS)',
    '<a href="#event-session-results-dialog" id="event-session-results-link" aria-haspopup="dialog" aria-controls="event-session-results-dialog">פתיחת תוצאות לפי סשן</a>': '<a href="#event-session-results-dialog" id="event-session-results-link" aria-haspopup="dialog" aria-controls="event-session-results-dialog">Open per-session results</a>',
    '<a href="#contact-error-review-dialog" id="contact-error-review-link" aria-haspopup="dialog" aria-controls="contact-error-review-dialog" data-bound="true">פתיחת סקירת השגיאות · 4 מקרים</a>': '<a href="#contact-error-review-dialog" id="contact-error-review-link" aria-haspopup="dialog" aria-controls="contact-error-review-dialog" data-bound="true">Open Error Review · 4 Cases</a>',
    '<a href="#contact-error-review-dialog" id="contact-error-review-link" aria-haspopup="dialog" aria-controls="contact-error-review-dialog">פתיחת סקירת השגיאות · 4 מקרים</a>': '<a href="#contact-error-review-dialog" id="contact-error-review-link" aria-haspopup="dialog" aria-controls="contact-error-review-dialog">Open Error Review · 4 Cases</a>',
    'סקירת שגיאות · Session01': 'Error Review · Session01',
    'סגירה ×': 'Close ×',
    'קיבוץ טרנזיטיבי עשוי להימשך יותר מ־25 פריימים: בגרסאות קלמן התחברו המועמדים 472, 493 ו־509 לקבוצה באורך 37 פריימים, ונשמר 509. לכן ההבדל במספר האירועים תלוי גם בקיבוץ. לאחר הצגת הפריימים, מיכל הבהירה: מבין 320, 472, 493 ו־509 רק 509 שייך לזוג חבטה-פגיעה בקיר. מועמד קרבה אינו אישור לחבטה מזווגת; זו אינה קביעה לגבי כל מגע פיזי אפשרי במחבט.': 'Transitive grouping can span more than 25 frames: under Kalman, candidates 472, 493, and 509 merged into a 37-frame cluster keeping 509. After reviewing the frames, Michal clarified that among 320, 472, 493, and 509, only 509 belongs to a stroke-wall pair. A proximity candidate alone does not confirm a paired stroke.',
    'סקירת שגיאות · Error Review': 'Error Review',
    'פריים וראיה': 'Frame & Evidence',
    'מה מצאנו': 'What Was Observed',
    'מה המשמעות': 'Implication',
    'אין זיהוי כדור ב־396-401; ב־402 וב־404 יש כדור ללא מחבט. בתמונות נראית הסתרה חלקית ליד הגוף.': 'No ball detection in 396-401; 402 and 404 have ball without racket. Frames show partial occlusion near the body.',
    'חסר זוג כדור-מחבט לפני הקיבוץ; שינוי חלון הקיבוץ לבדו לא יחזיר את המגע.': 'Missing ball-racket pair prior to grouping; changing the grouping window alone will not recover the contact.',
    'אין זיהוי כדור ב־549-559; בפריים 554 גם אין מחבט מזוהה.': 'No ball detection in 549-559; frame 554 also has no detected racket.',
    'חסרים קלטים ליצירת מועמד. היעדר זיהוי אינו היעדר כדור; תחזית לבדה אינה מאשרת מגע.': 'Inputs are missing to form a candidate. Missing detection does not mean the ball is absent.',
    'מרחק מרכזים 85.8px ומינימום מקומי; נראית הכנה עם הכדור ליד היד והמחבט.': 'Center distance 85.8px at a local minimum; visual shows prep motion with the ball near hand and racket.',
    'לפי הבהרת מיכל, אינו חלק מזוג חבטה-קיר. קרבה למחבט לבדה אינה מספיקה לאישור חבטה מזווגת.': 'Per Michal\'s review, not part of a stroke-wall pair. Proximity to the racket alone does not confirm a paired stroke.',
    'מרחק 60.1px; נראית פעולת הכנה. קלמן יוצר מועמד אך מקבץ אותו עם 493 ו־509 ושומר את 509.': 'Distance 60.1px during prep motion. Kalman forms a candidate but clusters it with 493 and 509, keeping 509.',
    'לפי הבהרת מיכל, אינו חלק מזוג חבטה-קיר. המועמד נעלם בגלל קיבוץ, ולא בעקבות אימות פגיעה בקיר.': 'Per Michal\'s review, not part of a stroke-wall pair. The candidate disappeared due to clustering, not wall verification.',
    'הבהרת השייכות לזיווג התקבלה ממיכל. אין שינוי בתיוגים, בספים או במדדים; ביקורת התיוג המלאה עדיין פתוחה. לחיצה על מספר פריים פותחת ראיות מקור מול תיבות זיהוי.': 'Pairing clarifications were provided by Michal. Labels, thresholds, and metrics remain unchanged; full label audit is still open. Clicking a frame number opens source frames with detection boxes.',
    'מסקנות בדיקת המגעים': 'Contact Test Takeaways',
    'Train · Session01 (5 מגעים) ו־Session02 (8 מגעים): ב־01 נמצאו 3/5 (Precision 60% ב־RF-DETR, 75% בקלמן וב־Recovery); ב־02 נמצאו 5/8 (62.5% ב־RF-DETR, 71.4% בקלמן/Recovery). התוצאות ב־NMS זהות ל־legacy.': 'Train · Session01 (5 contacts) &amp; Session02 (8 contacts): 01 found 3/5 (60% Precision RF-DETR, 75% Kalman/Recovery); 02 found 5/8 (62.5% RF-DETR, 71.4% Kalman/Recovery). NMS matches legacy.',
    'Train · Session06 (24 מגעים): ב־legacy נמצאו 11/24 ב־RF-DETR (Precision 91.7%, Recall 45.8%), 7/24 בקלמן ו־9/24 ב־Recovery. מעבר ל־Contact NMS העלה את RF-DETR ל־13/24 (Recall 54.2%, F1 65.0%, Precision 81.2%).': 'Train · Session06 (24 contacts): legacy found 11/24 RF-DETR (91.7% P, 45.8% R), 7/24 Kalman, 9/24 Recovery. Switching to Contact NMS raised RF-DETR to 13/24 (54.2% R, 65.0% F1, 81.2% P).',
    'Validation · Session03 (15 מגעים): RF-DETR השיג 5/15 (Precision 71.4% ב־legacy ו־55.6% ב־NMS), בעוד Kalman נפל ל־2/15 (28.6%) ו־Recovery ל־4/15 (66.7%). עיקר ההחמצות ב־03 נבע מחוסר כדור/מחבט ב־RF-DETR ומקבוצות מועמדים.': 'Validation · Session03 (15 contacts): RF-DETR scored 5/15 (71.4% P legacy, 55.6% NMS), while Kalman fell to 2/15 (28.6%) and Recovery to 4/15 (66.7%). Most misses in 03 stemmed from missing ball/racket detections and candidate clustering.',
    'Validation · Session04 (9 מגעים): RF-DETR השיג 6/9 (Precision 75.0%, F1 70.6%) ב־legacy ועלה ל־7/9 (Recall 77.8%, F1 73.7%, Precision 70.0%) ב־Contact NMS, בעוד Kalman השיג 1/9 ו־Recovery ‏5/9.': 'Validation · Session04 (9 contacts): RF-DETR scored 6/9 (75.0% P, 70.6% F1) in legacy and rose to 7/9 (77.8% R, 73.7% F1, 70.0% P) with Contact NMS, while Kalman hit 1/9 and Recovery 5/9.',
    'Final Test · Session05 (9 מגעים, ללא כוונון): Contact NMS הנעול השיג ב־RF-DETR 5/9 TP ב־±3 (Precision 71.4%, Recall 55.6%, F1 62.5%) ו־6/9 TP ב־±5 (Precision 85.7%, Recall 66.7%, F1 75.0%), מול legacy שנותר ב־4/9 TP (F1 57.1%) בשני הטווחים; Kalman ירד ל־4/9 ו־Recovery ל־3/9.': 'Final Test · Session05 (9 contacts, zero tuning): frozen Contact NMS scored 5/9 TP at ±3 (71.4% P, 55.6% R, 62.5% F1) and 6/9 TP at ±5 (85.7% P, 66.7% R, 75.0% F1) on RF-DETR, vs. legacy at 4/9 TP (57.1% F1); Kalman dropped to 4/9 and Recovery to 3/9.',
    'התוצאות מבוססות על Train (01, 02, 06), Validation (03, 04) ו־Final Test החד־פעמי (session05) ללא כוונון על תוצאות Test.': 'Results are based on Train (01, 02, 06), Validation (03, 04), and the one-shot Final Test (session05) with zero tuning on Test.',
    'תוצאות פגיעה בקיר לפי סשן': 'Wall Impact Results by Session',
    'סרטון': 'Session',
    'אירוע': 'Event',
    'חלופה': 'Method',
    'אמת': 'GT',
    'מועמדים לפני קיבוץ': 'Candidates before grouping',
    'חיזוי אחרי קיבוץ': 'Predictions after grouping',
    'פגיעה בקיר': 'Wall Impact',
    'אמת: אירועים שסומנו כוודאיים בתיוגי הטיוטה; ביקורת תיוג מלאה עדיין פתוחה. TP: התאמות, FP: חיזויים ללא התאמה, FN: אירועים שהוחמצו. שדות שלא נבדקו מסומנים בטקסט ואינם אפס. ניסויי הקיר ההיסטוריים נשמרים בראיות בלבד.': 'GT: high-certainty events marked in draft labels; full audit remains open. TP: matches, FP: unmatched predictions, FN: missed events. Unchecked fields are labeled explicitly. Historical wall experiments are preserved in evidence only.',
    'אפשר לגלול את טבלאות המספרים הצידה כדי לראות את כל ההשוואה.': 'Scroll the numeric tables horizontally to view the full comparison.',
    '06 · אבחון כשלים (Session 05)': '06 · Failure Diagnostics (Session 05)',
    'ארבעה פריימים שמסבירים את כל הפער': 'Four Frames That Explain the Entire Gap',
    'פריימים אמיתיים מתוך ה־<bdi dir="ltr">Blind Final Test</bdi> עם תיבות RF-DETR הגולמיות. לחיצה על כל תמונה פותחת הגדלה.': 'Real frames from the <bdi dir="ltr">Blind Final Test</bdi> with raw RF-DETR boxes. Click any image to enlarge.',
    'פגיעה בול (סטייה 0)': 'Direct Hit (0-Frame Offset)',
    'כדור (<span class="mono">0.83</span>) ומחבט (<span class="mono">0.95</span>) במרחק <span class="mono">19.7px</span>. המנגנון ננעל בדיוק על הפריים המתויג.': 'Ball (<span class="mono">0.83</span>) and racket (<span class="mono">0.95</span>) at <span class="mono">19.7px</span> distance. Locked onto the exact labeled frame.',
    'חפיפה מוקדמת שבלעה חבטה': 'Early Overlap Swallowed a Stroke',
    'הכדור חלף ליד המחבט עוד בהכנה (<span class="mono">20.8px</span>) ויצר שיא שווא שדיכא ב-NMS את המגע האמיתי ב-252.': 'Ball passed near the racket during prep (<span class="mono">20.8px</span>), creating a false peak that suppressed frame 252 under NMS.',
    'המראה העלימה את הכדור': 'Mirror Background Hid the Ball',
    'המחבט זוהה (<span class="mono">0.90</span>), אבל הכדור נמרח מול המראה (<strong>0 תיבות</strong>). יחד עם הדיכוי מ-240, המגע אבד.': 'Racket detected (<span class="mono">0.90</span>), but the ball blurred over the mirror (<strong>0 boxes</strong>). Combined with 240 suppression, contact was lost.',
    'פגיעת קיר בלי כדור': 'Wall Impact Without Ball Detection',
    '0 זיהויי כדור בטווח ±3 ליד הקיר. Wall Impulse החמיץ את האירוע, אבל שמר על <strong>Precision 100%</strong>.': '0 ball detections within ±3 frames near the wall. Wall Impulse missed the impact while preserving <strong>100% Precision</strong>.',
    'סוג הכשל': 'Failure Mode',
    'איפה ראינו את זה': 'Where Observed',
    'מה עושים הלאה': 'Next Step',
    '<span class="badge badge-err">טשטוש והיעלמות כדור</span>': '<span class="badge badge-err">Blur &amp; Missing Ball</span>',
    '05: מגעים <span class="mono">252, 361</span> (0 כדור ב-358-364), קיר <span class="mono">11, 262, 344</span>; 01: <span class="mono">401, 554</span>.': '05: contacts <span class="mono">252, 361</span> (0 ball in 358-364), wall <span class="mono">11, 262, 344</span>; 01: <span class="mono">401, 554</span>.',
    'מוסיפים לדאטהסט פריימים מטושטשים ורקע מחזיר אור, ובודקים צילום ב-60fps.': 'Add motion-blurred frames and reflective backgrounds to the dataset, and test 60fps capture.',
    '<span class="badge badge-warn">חפיפה דו-ממדית ו-NMS</span>': '<span class="badge badge-warn">2D Overlap &amp; NMS</span>',
    '05: פריים <span class="mono">240</span> (FP, 20.8px) לפני <span class="mono">252</span> (FN); פריים <span class="mono">71</span> הקדים ב-4 פריימים את <span class="mono">75</span>.': '05: frame <span class="mono">240</span> (FP, 20.8px) before <span class="mono">252</span> (FN); frame <span class="mono">71</span> preceded <span class="mono">75</span> by 4 frames.',
    'מוסיפים תנאי קפיצת מהירות/היפרדות לפני שיא NMS, או מצמצמים את חלון הדיכוי.': 'Add velocity-jump / separation check before NMS peak selection, or narrow the suppression window.',
    '<span class="badge badge-ok">הפרדת קיר מרצפה</span>': '<span class="badge badge-ok">Wall vs. Floor Separation</span>',
    '01: פריים <span class="mono">613</span> הוכרע כרצפה (<span class="mono">v=0.988</span>); בכל 6 הסשנים <span class="mono">41/41 TP</span> ו-0 FP.': '01: frame <span class="mono">613</span> adjudicated as floor (<span class="mono">v=0.988</span>); across all 6 sessions <span class="mono">41/41 TP</span> &amp; 0 FP.',
    'משאירים את גבולות Wall Impulse (<code>Δvy ≤ -4.0</code>, <code>v ≤ 0.85</code>) כמו שהם.': 'Keep Wall Impulse thresholds (<code>Δvy ≤ -4.0</code>, <code>v ≤ 0.85</code>) unchanged.',
    '<span class="badge badge-info">חוסר Pose / יד שגויה</span>': '<span class="badge badge-info">Missing Pose / Wrong Hand</span>',
    '05: מגע <span class="mono">206</span> קיבל <code>unknown</code> (<code>missing_pose</code>, 0.320); סשנים 03-06 תלויי <code>left</code>.': '05: contact <span class="mono">206</span> got <code>unknown</code> (<code>missing_pose</code>, 0.320); sessions 03-06 depend on <code>left</code>.',
    'שומרים על בחירת יד כשדה חובה בהעלאה ועל מנגנון ה-<code>Abstain</code>.': 'Keep handedness as a required upload field and preserve the <code>Abstain</code> mechanism.',
    '<strong>מהאבחון לניסוי ההמשך:</strong> כדי לפתור את צוואר הבקבוק של היעלמות הכדור בטשטוש ובסביבה חדשה, יצאנו לסבב אימון מקומי נוסף על סרטוני קיר מ־YouTube ← <a href="#youtube-training"><strong>לפרק 08: סבב אימון נוסף</strong></a>.': '<strong>From diagnostics to follow-up training:</strong> To tackle missing balls under motion blur and unseen environments, we ran a local training round on YouTube wall-tennis videos → <a href="#youtube-training"><strong>Chapter 08: YouTube Training Round</strong></a>.',
    'נספח · יומן המחקר': 'Appendix · Research Log',
    'יומן 33 השלבים, למי שרוצה את הפירוט המלא': '33-Stage Log, for the Full Detail',
    'כל שלב הוא ניסוי עם תוצאה, החלטה וגבול. הפרקים מסוכמים כאן; המשך הפירוט נפתח בלחיצה.': 'Each stage is an experiment with a result, a decision, and a limit. Summaries are shown here; expand for the full detail.',
    'פתיחת היומן המלא · שלבים 01–33': 'Open the full log · stages 01–33',
    'החלטה 1 · ארכיטקטורה': 'Decision 1 · Architecture',
    'תצפיות Raw עדיפות על החלקה': 'Raw Detections Beat Smoothing',
    'Kalman שיפר את שיעור הפריימים עם מיקום (<span class="mono">48.9%</span> ← <span class="mono">59.2%</span> ב-05), אבל ריכך את רגע הפגיעה והוריד את ה-Recall בקיר מ-63.1% ל-55.9%. באירועים חדים, החלקה פוגעת בדיוק.': 'Kalman increased position availability (<span class="mono">48.9%</span> → <span class="mono">59.2%</span> in 05), but damped the impact impulse and lowered wall Recall from 63.1% to 55.9%. For sharp impacts, smoothing hurts accuracy.',
    'החלטה 2 · מתודולוגיה': 'Decision 2 · Methodology',
    'ביקורת אנושית מנעה טעויות מערכתיות': 'Human Audit Prevented Systemic Errors',
    'כשעצרנו לבדוק את פריים 613 והגדרנו אותו כרצפה (גרסת <code>r3</code>), נולדה נוסחת בלימת הכבידה שהביאה ל-0 FP. בלי בידוד הסשנים ותיוג האמת העצמאי (לפני הרצת המודל) היינו משלים את עצמנו.': 'Stopping to inspect frame 613 and reclassifying it as floor (<code>r3</code>) led directly to the gravity-impulse rule with 0 FP. Without session isolation and pre-run blind labeling, we would have misled ourselves.',
    'החלטה 3 · מוצר ו-UX': 'Decision 3 · Product & UX',
    'הקשר השחקן קובע אם הנתון נכון': 'Player Context Determines Correctness',
    'בלי בחירת יד דומיננטית (<code>handedness</code>), סיווג ה-2D פשוט מתהפך. לכן בחירת היד היא שדה חובה בהעלאה, ובחוסר Pose המערכת מדווחת <code>unknown</code> במקום להמציא.': 'Without selecting dominant <code>handedness</code>, 2D stroke classification flips. Hand selection is therefore mandatory on upload, and missing Pose reports <code>unknown</code> instead of guessing.',
    '<span class="acc-left"><span class="acc-stage">שלבים 01-05</span><span class="acc-title">נעילת חוזה הנתונים, תיוג ידני בלתי-תלוי והפרדת סשנים</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 01-05</span><span class="acc-title">Data Contract Lock, Blind Manual Labeling &amp; Session Split</span></span> <span class="acc-chevron">▾</span>',
    'הגדרנו חוזה נתונים קשיח (MP4, 30/60 FPS, אימות Hash ל-6/6 סרטונים). תייגנו ידנית בלי לראות את פלט המודל (<bdi dir="ltr">Blind Labeling</bdi>) 70 מגעים, 67 אירועי קיר (מהם 65 ודאיים להערכה) ו-6 כיולי ROI, ובנינו דאטהסט של 187 תמונות ל-3 מחלקות (<code>player, tennis_ball, tennis_racket</code>).': 'Defined a strict data contract (MP4, 30/60 FPS, hash verification across 6/6 videos). Performed <bdi dir="ltr">Blind Labeling</bdi> of 70 contacts, 67 wall events (65 high-certainty for scoring), and 6 wall ROIs, and built a 187-image dataset across 3 classes (<code>player, tennis_ball, tennis_racket</code>).',
    '<strong>ההחלטה:</strong> גרסה v2 (<span class="mono">111/38/38</span>) שהעבירה את 04 למבחן פנימי נקי ונעלה את 05 בחוץ.': '<strong>Decision:</strong> v2 split (<span class="mono">111/38/38</span>) moving 04 to internal test and sealing 05.',
    '<strong>הגבול:</strong> 187 תמונות שצולמו בסצנת פנים אחידה יחסית.': '<strong>Boundary:</strong> 187 images captured in a relatively uniform indoor room.',
    '<span class="acc-left"><span class="acc-stage">שלבים 06-08</span><span class="acc-title">אימון RF-DETR Small והפער בין תמונות לווידאו</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 06-08</span><span class="acc-title">RF-DETR Small Training &amp; Image-vs-Video Gap</span></span> <span class="acc-chevron">▾</span>',
    'אימון של 27 אפוקים (512×512, Early Stopping=15) הגיע ל-<span class="mono">97.7% mAP@50</span> והשהיה חציונית של <span class="mono">8.9 ms</span>. בהרצה מלאה על 569 פריימים ב-05 (12:48 דקות) כיסוי הכדור עמד על <span class="mono">48.9%</span> בביטחון חציוני של <span class="mono">0.857</span>.': '27 epochs (512×512, early stopping=15) reached <span class="mono">97.7% mAP@50</span> at <span class="mono">8.9 ms</span> median latency. On full 569-frame video 05 (12:48 min), ball coverage was <span class="mono">48.9%</span> at <span class="mono">0.857</span> median confidence.',
    '<strong>התגלית:</strong> <code>player</code> ו-<code>racket</code> ב-100%, בזמן ש-<code>tennis_ball</code> יורד ל-93% בטשטוש תנועה.': '<strong>Finding:</strong> <code>player</code> and <code>racket</code> at 100%, while <code>tennis_ball</code> drops to 93% under motion blur.',
    '<strong>הגבול:</strong> כיסוי פלט בווידאו אינו Recall כי אין תיבות GT לכל פריים.': '<strong>Boundary:</strong> video output coverage is not Recall because per-frame GT boxes do not exist.',
    '<span class="acc-left"><span class="acc-stage">שלבים 09-10</span><span class="acc-title">MediaPipe Pose ומבחן המיקום של Kalman</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 09-10</span><span class="acc-title">MediaPipe Pose &amp; Kalman Localization Benchmark</span></span> <span class="acc-chevron">▾</span>',
    'MediaPipe Pose הגיע לכיסוי של <span class="mono">88.3%-99.3%</span> על שחקן, עם מדיניות <code>null</code> מתחת ל-0.65. במעקב כדור (Kalman 4-מצבים + Recovery, Gate 180px, Coasting 8fr), מדידה ידנית של 292 פריימים הראתה ש-RF-DETR מדויק בהרבה.': 'MediaPipe Pose reached <span class="mono">88.3%-99.3%</span> player coverage with a <code>null</code> policy below 0.65. In ball tracking (4-state Kalman + Recovery, 180px gate, 8fr coasting), manual review of 292 frames showed RF-DETR is far more accurate.',
    '<strong>ההחלטה:</strong> אירועים רצים על RF-DETR בלבד; Recovery נשאר ניסויי וכבוי.': '<strong>Decision:</strong> events run on RF-DETR only; Recovery remains experimental and off.',
    '<strong>הגבול:</strong> הפלט הוא 2D וזוויות המפרקים עדיין מחכות לתיקוף ביומכני.': '<strong>Boundary:</strong> output is 2D and joint angles await biomechanical validation.',
    '<span class="acc-left"><span class="acc-stage">שלבים 11-18</span><span class="acc-title">הכרעת פריים 613, נוסחת Wall Impulse ומעבר ל-Contact NMS</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 11-18</span><span class="acc-title">Frame 613 Adjudication, Wall Impulse &amp; Contact NMS</span></span> <span class="acc-chevron">▾</span>',
    'כללי היפוך אנכי וקוסינוס 0.55 נכשלו (0/4 ב-01). אחרי שזיהינו ידנית שפריים 613 הוא רצפה (<code>r3</code>), ניסחנו את <strong>Wall Impulse</strong> (0 FP ב-Train וב-Val). בשלב 18 גילינו ששרשור טרנזיטיבי בלע 7 מ-13 החמצות מגע, ועברנו ל-<strong>Contact NMS</strong> שמדכא רק שכנים ישירים ב-±25.': 'Vertical-reversal and 0.55-cosine rules failed (0/4 in 01). After adjudicating frame 613 as floor (<code>r3</code>), we formulated <strong>Wall Impulse</strong> (0 FP in Train &amp; Val). In Stage 18 we found transitive chaining swallowed 7/13 missed contacts and switched to <strong>Contact NMS</strong> suppressing direct neighbors within ±25 frames.',
    '<strong>ההחלטה:</strong> פריים 613 = רצפה + נעילת <code>contact-nms-v1</code> וזיווג בחלון 0.20-1.50s.': '<strong>Decision:</strong> frame 613 = floor + lock <code>contact-nms-v1</code> and 0.20-1.50s pairing window.',
    '<strong>התוצאה:</strong> 100% P בקיר ב-Train וב-Val, ו-100% P בזיווג Val ב-±5 (8/8).': '<strong>Outcome:</strong> 100% Wall P in Train &amp; Val, and 100% Pairing P at ±5 in Val (8/8).',
    '<span class="acc-left"><span class="acc-stage">שלבים 19-20</span><span class="acc-title"><bdi dir="ltr">Blind Final Test</bdi> (Session 05) וחיבור אפליקציית ה-Web</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 19-20</span><span class="acc-title"><bdi dir="ltr">Blind Final Test</bdi> (Session 05) &amp; Live Web App Integration</span></span> <span class="acc-chevron">▾</span>',
    'פתחנו את <code>session05</code> פעם אחת עם <code>--allow-test</code> בלי לשנות אף פרמטר: קיר 4/7 (P 100%), מגעים 6/9 ב-±5 (F1 75.0%), זיווג 4/4 ב-±5 (P 100%), סיווג 100% (5/5) ושגיאת מהירות של 0.00-1.20 קמ״ש. אחר כך חיברנו הכול ל-FastAPI + SSE, אשף 4 שלבים, העלאה מדורגת ווידאו מסונכרן.': 'Unsealed <code>session05</code> once with <code>--allow-test</code> without changing any parameters: wall 4/7 (100% P), contacts 6/9 at ±5 (75.0% F1), pairing 4/4 at ±5 (100% P), 100% stroke classification (5/5), and 0.00-1.20 km/h speed error. Then wired everything into FastAPI + SSE, 4-step wizard, chunked upload, and synced video.',
    '<strong>ההישג:</strong> אימות מלא מקצה לקצה ומוצר Web עובד בלייב.': '<strong>Achievement:</strong> full end-to-end validation and live working web product.',
    '<span>מפל התפשטות השגיאות ב־6 סרטוני החדר (שלבים 01-20) · תפיסה <span class="arrow-rtl">←</span> תובנות אימון</span>': '<span>Error Propagation Cascade Across the 6 Room Videos (Stages 01-20) · Perception <span class="arrow-rtl">→</span> Coaching Insights</span>',
    'בנתוני 6 סרטוני החדר (70 מגעים ו־65 פגיעות קיר, לפני סבב ההרחבה בפרק 08), זמינות נמוכה בשכבת התפיסה צמצמה את האירועים השורדים עד לזיווג, לסיווג ולהמלצה - גם כשכל שלב פעל באופן שמרני.': 'In the 6 indoor-room videos (70 contacts &amp; 65 wall impacts, before Chapter 08 expansion), low perception availability shrinks surviving events all the way through pairing, classification, and coaching cues-even when every stage operates conservatively.',
    '<strong>הגבול:</strong> עיבוד Batch לאחר העלאה וכיסוי הכדור בטשטוש תנועה.': '<strong>Boundary:</strong> post-upload batch processing and ball coverage under motion blur.',
    '<span class="acc-left"><span class="acc-stage">שלבים 21-22</span><span class="acc-title">סריקה במעבר אחד (SSE) וסבב אימון YouTube מקומי</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 21-22</span><span class="acc-title">Single-Pass Streaming (SSE) &amp; Local YouTube Training Round</span></span> <span class="acc-chevron">▾</span>',
    'בשלב 21 אוחדה הסריקה למעבר יחיד (<code>StreamingSessionAnalyzer</code>) עם העלאה מדורגת ב־<code>4MB chunks</code> והזרמת חבטות ב־SSE. בשלב 22 אומן מקומית גלאי <code>RF-DETR Small</code> חדש (19 אפוקים) על מערך משולב של <span class="mono">149</span> תמונות אימון ו־<span class="mono">48</span> אימות עם סרטוני YouTube.': 'Stage 21 unified scanning into a single pass (<code>StreamingSessionAnalyzer</code>) with <code>4MB chunks</code> upload and SSE stroke streaming. Stage 22 locally trained a new <code>RF-DETR Small</code> detector (19 epochs) on a combined <span class="mono">149</span> train / <span class="mono">48</span> val YouTube dataset.',
    '<strong>ההישג:</strong> זינוק בזיהוי הכדור ב־<code>YouTube 04</code> (<span class="mono">31.9%</span> ← <span class="mono">82.9% AP@50</span>).': '<strong>Achievement:</strong> ball detection surge on <code>YouTube 04</code> (<span class="mono">31.9%</span> → <span class="mono">82.9% AP@50</span>).',
    '<strong>הגבול:</strong> בבדיקת אירועי <code>YouTube 04</code> שניהם החמיצו את כל פגיעות הקיר; נדרש מבחן נוסף לפני החלטת שילוב.': '<strong>Boundary:</strong> in <code>YouTube 04</code> event tests both models missed all wall impacts; further testing needed before deployment.',
    '<strong>הגבול בשלב 22:</strong> הוחמצו פגיעות הקיר (0/6); הצעד הבא תועד והושלם בשלבים 23-26.': '<strong>Boundary at Stage 22:</strong> wall impacts were missed (0/6); resolved in Stages 23–26.',
    '<span class="acc-left"><span class="acc-stage">שלבים 23-26</span><span class="acc-title">אבחון מסיחים, אימון v2 (37 פריימים קשים) ותיקוני קיר 1+2</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stages 23-26</span><span class="acc-title">Distractor Audit, v2 Training (37 Hard Frames) &amp; Wall Fixes 1+2</span></span> <span class="acc-chevron">▾</span>',
    'אבחון מדורג בודד את צוואר הבקבוק (הזיווג עצמו 31/31 תקין;TrackNet/YOLO נפסלו כחלופה ישירה) ומיפה מסיחי נעליים וסימוני קיר. אושרו <span class="mono">37</span> פריימים קשים למערך <code>v2</code> (<span class="mono">174</span> אימון / <span class="mono">60</span> אימות, <span class="mono">17/20</span> אפוקים, <span class="mono">98.07% mAP@50</span>), והוטמעו נרמול FPS/רזולוציה + גיבוי 2D (תיקון #1) ו־<code>Wall-Crop</code> מותנה בקירות רחוקים (<code>coverage &lt; 0.42</code>, תיקון #2).': 'Staged isolation pinned down the bottleneck (pairing itself was 31/31; TrackNet/YOLO rejected as direct drop-ins) and mapped shoe/wall-mark distractors. Approved <span class="mono">37</span> hard frames into dataset <code>v2</code> (<span class="mono">174</span> train / <span class="mono">60</span> val, <span class="mono">17/20</span> epochs, <span class="mono">98.07% mAP@50</span>), then shipped FPS/resolution normalization + 2D fallback (Fix #1) and conditional <code>Wall-Crop</code> on distant walls (<code>coverage &lt; 0.42</code>, Fix #2).',
    '<strong>ההישג (11 סרטוני GT):</strong> זיווג עלה מ־<span class="mono">46.5%</span> ל־<span class="mono">60.6% F1</span> (פי <span class="mono">7.5</span> ב־YouTube), עם <span class="mono">0 FP</span> בקיר ב־Holdout.': '<strong>Achievement (11 GT videos):</strong> pairing rose from <span class="mono">46.5%</span> to <span class="mono">60.6% F1</span> (<span class="mono">7.5×</span> on YouTube), keeping <span class="mono">0 FP</span> wall errors in Holdout.',
    '<strong>הגבול:</strong> <span class="mono">58.1% Recall</span> בקיר במגרשים רחבים נותר צוואר הבקבוק הפעיל (פרק 10).': '<strong>Boundary:</strong> <span class="mono">58.1%</span> wall Recall in wide courts remains the active ceiling (Chapter 10).',
    '<span class="acc-left"><span class="acc-stage">שלב 27</span><span class="acc-title">מאגר GitHub עצמאי, פריסת Hugging Face Spaces וסשן דמו מוכן</span></span> <span class="acc-chevron">▾</span>': '<span class="acc-left"><span class="acc-stage">Stage 27</span><span class="acc-title">Standalone GitHub Repo, Hugging Face Spaces Deployment &amp; Demo Session</span></span> <span class="acc-chevron">▾</span>',
    'המערכת נארזה לתוך מאגר GitHub עצמאי (<code>micmicmi/tennis-ai-coach</code>) ונפרסה אונליין ב־Hugging Face Spaces (<code>mickeyjul07/tennis-ai-coach</code>, Gradio SDK + ZeroGPU). נוספו התאמת גלאי <code>local/auto</code>, הורדת משקל <code>v2</code> על פי דרישה (<code>DETECTOR_WEIGHTS_URL</code>), סשן דמו מנותח מראש (<code>POST /demo/session</code>: <span class="mono">597</span> פ׳, <span class="mono">9</span> חבטות, <span class="mono">4</span> זוגות), ונכסי מדיה עצמאיים בדוח המחקר.': 'Packaged cleanly into standalone GitHub repo (<code>micmicmi/tennis-ai-coach</code>) and deployed live on Hugging Face Spaces (<code>mickeyjul07/tennis-ai-coach</code>, Gradio SDK + ZeroGPU). Added <code>local/auto</code> detector mode, on-demand <code>v2</code> weight fetch (<code>DETECTOR_WEIGHTS_URL</code>), bundled Demo session (<code>POST /demo/session</code>: <span class="mono">597</span>f, <span class="mono">9</span> strokes, <span class="mono">4</span> pairs), and self-contained report media assets.',
    '<strong>ההישג:</strong> אפליקציה ודוח מחקר חיים ברשת בלחיצת כפתור, עם דוגמה מוכנה לצפייה מיידית.': '<strong>Achievement:</strong> live web app &amp; research report accessible online with an instant pre-analyzed demo.',
    '<strong>הגבול:</strong> עיבוד וידאו חדש על CPU בענן איטי מעיבוד GPU מקומי, ונדרשת הורדת משקל <span class="mono">127.5 MB</span> בהרצה ראשונה.': '<strong>Boundary:</strong> running new uploads on cloud CPU is slower than local GPU and requires a first-run <span class="mono">127.5 MB</span> weight fetch.',
    '07 · תקציר ממצאים · שלב החדר (6 סרטונים)': '07 · Executive Summary · Room Phase (6 Videos)',
    'מה הוכח ב־6 סרטוני החדר, ואיפה המספרים נעצרים': 'What Was Proven in the 6 Room Videos, and Where the Numbers Stop',
    'חמש מסקנות מעשיות וארבע מגבלות משלב המחקר הראשון על 6 סרטוני החדר (4,752 פריימים, שלבים 01-20) - נקודת המוצא להרחבת הדאטה לסביבות חדשות בפרק 08.': 'Five practical findings and four limitations from Phase 1 on the 6 indoor-room videos (4,752 frames, Stages 01-20)-the launching point for Chapter 08 dataset expansion.',
    'אפליקציית אימון עובדת מקצה לקצה על סרטוני החדר': 'End-to-End Working Training App on the Room Videos',
    'המנוע חובר לשרת FastAPI עם הזרמת SSE ואשף 4 שלבים: העלאה מדורגת ב־4 MiB chunks (<code>ProgressiveVideoReader</code>), כיול קיר ב־4 פינות, ניתוח במעבר אחד ונגן <code>&lt;canvas&gt;</code> מסונכרן להצגת תוצאות לפני סיום הכנת MP4 (בהמשך נפרסה האפליקציה גם אונליין ב־Hugging Face Spaces, ראו פרק 08).': 'Engine wired to FastAPI with SSE streaming and a 4-step wizard: 4 MiB chunked upload (<code>ProgressiveVideoReader</code>), 4-corner wall calibration, single-pass analysis, and a synced <code>&lt;canvas&gt;</code> preview before MP4 rendering completes (later deployed online on Hugging Face Spaces, see Chapter 08).',
    '<strong>תנאי בדיקה בשלב זה:</strong> הממצאים בפרק זה נבחנו על 6 סרטוני פנים בחדר אחד (4,752 פריימים) בלבד; הרחבת הבדיקה ל־11 סרטוני GT (7,516 פריימים כולל YouTube), זיהוי ב־6 סביבות ופריסה ברשת מוצגים בפרקים 08-09, וסטרימינג חי במצלמת שטח עדיין מתוכנן (פרק 10).': '<strong>Testing Scope in This Phase:</strong> findings here were evaluated on 6 indoor videos from one room (4,752 frames); dataset expansion to 11 GT videos (7,516 frames including YouTube), 6-environment proof, and cloud hosting appear in Chapters 08-09, while live outdoor streaming remains planned (Chapter 10).',
    // ===== CHAPTER 08 (01.12–02.12 Storytelling, v2 + Fix #1/#2 + 11 GT Videos + Deployment) =====
    '08 · סבב אימון נוסף': '08 · Additional Training Round',
    'הרחבת הדאטה ואימון לסביבות חדשות': 'Expanding the Dataset &amp; Training for New Environments',
    '<strong>השורה התחתונה:</strong> במגרשי YouTube רחבים זיווג חבטה–קיר צנח ל־<span class="mono">6.5%</span> בגלל כדור קטן (<span class="mono">4×6px</span>), מסיחים וסף מהירות מחמיר -בעוד אלגוריתם הזיווג עצמו פעל ב־<span class="mono">100%</span> (<span class="mono">31/31</span>). אימון <code>v2</code> (<span class="mono">37</span> פריימים קשים) ושני תיקונים באפליקציה העלו את הזיווג ל־<strong class="mono">60.6% F1</strong> (<span class="mono">11</span> סרטוני GT, <span class="mono">7,516</span> פריימים) והזניקו את YouTube פי <strong class="mono">7.5</strong>, עם <strong class="mono">0</strong> רגרסיה בחדר הבית.': '<strong>Bottom Line:</strong> On wide YouTube courts, stroke–wall pairing collapsed to <span class="mono">6.5%</span> due to tiny ball size (<span class="mono">4×6px</span>), background distractors, and an indoor-tuned threshold-even though the pairing rule itself worked at <span class="mono">100%</span> (<span class="mono">31/31</span>). Hard-frame retraining <code>v2</code> (<span class="mono">37</span> hard frames) plus two production fixes lifted pairing to <strong class="mono">60.6% F1</strong> (<span class="mono">11</span> GT videos, <span class="mono">7,516</span> frames) and boosted YouTube pairing <strong class="mono">7.5×</strong> with <strong class="mono">0</strong> home-room regression.',
    'שלבים 22–27 · הוטמע באפליקציה וב־HF Spaces': 'Stages 22–27 · Shipped in App &amp; HF Spaces',
    '<span>זיהוי כדור · YouTube 04</span> <span class="badge badge-ok" dir="ltr">+51.1 נק׳ AP@50</span>': '<span>Ball Detection · YouTube 04</span> <span class="badge badge-ok" dir="ltr">+51.1 pts AP@50</span>',
    'ב־<span class="mono">13</span> תמונות מבחן (<span class="mono">12</span> תיבות אמת). זיהוי העצמים הכולל עלה מ־<span class="mono">58.9%</span> ל־<strong class="mono">79.0% mAP@50</strong>.': 'Across <span class="mono">13</span> test frames (<span class="mono">12</span> GT boxes). Overall object <span class="mono">mAP@50</span> climbed from <span class="mono">58.9%</span> to <strong class="mono">79.0%</strong>.',
    '<span>אירועים וזיווג · 11 סרטוני GT</span> <span class="badge badge-info">פי 7.5 ב־YT</span>': '<span>Events &amp; Pairing · 11 GT Videos</span> <span class="badge badge-info">7.5× on YT</span>',
    '<span class="mono">46.5%</span> <span class="arrow-rtl">←</span> <span class="mono">60.6%</span> <span class="fact-unit">F1</span>': '<span class="mono">46.5%</span> <span class="arrow-rtl">→</span> <span class="mono">60.6%</span> <span class="fact-unit">F1</span>',
    '<strong class="mono">47/102</strong> זוגות (<span class="mono">P 88.7%</span>); מגעים עלו ל־<strong class="mono">72.5% F1</strong>, קיר ל־<strong class="mono">71.8% F1</strong>, וזוגות YT ל־<strong class="mono">15/31</strong>.': '<strong class="mono">47/102</strong> pairs (<span class="mono">88.7% P</span>); contacts reached <strong class="mono">72.5% F1</strong>, wall reached <strong class="mono">71.8% F1</strong>, and YT pairs hit <strong class="mono">15/31</strong>.',
    '<span>זיווג בחדר המקורי · 7 סשנים</span> <span class="badge badge-ok">0 רגרסיה · <bdi dir="ltr">0 FP</bdi></span>': '<span>Original Room Pairing · 7 Sessions</span> <span class="badge badge-ok">0 Regression · <bdi dir="ltr">0 FP</bdi></span>',
    '<span class="mono">57.4%</span> <span class="arrow-rtl">←</span> <span class="mono">59.3%</span> <span class="fact-unit">F1</span>': '<span class="mono">57.4%</span> <span class="arrow-rtl">→</span> <span class="mono">59.3%</span> <span class="fact-unit">F1</span>',
    'עלייה מ־<span class="mono">31/71</span> ל־<span class="mono">32/71</span> זוגות (<span class="mono">0</span> חיתוכי קיר), ושמירה על <strong class="mono">0 FP</strong> בקיר בסרטוני ה־Holdout.': 'Rose from <span class="mono">31/71</span> to <span class="mono">32/71</span> pairs (<span class="mono">0</span> wall crops), keeping <strong class="mono">0 FP</strong> on Holdout walls.',
    '<span>שורש הכשל · מסיחי רקע</span> <span class="badge badge-warn">100% אלגוריתם זיווג</span>': '<span>Root Cause · Distractors</span> <span class="badge badge-warn">100% Pairing Rule</span>',
    'פריימי מסיחים ב־YouTube 06 (<span class="mono">37</span> פריימים קשים ל־v2); עם זמני אמת הזיווג משיג <strong class="mono">31/31</strong> (<span class="mono">100% Recall</span>).': 'Distractor frames in YouTube 06 (<span class="mono">37</span> hard frames curated for v2); with GT times pairing gets <strong class="mono">31/31</strong> (<span class="mono">100% Recall</span>).',
    'סיכום תוצאות הפייפליין המלא: לפני השינוי מול אחרי השינוי (11 סרטוני Ground Truth · 7,516 פריימים)': 'Full Pipeline Summary: Before vs. After Upgrade (11 Ground Truth Videos · 7,516 Frames)',
    'מודל <code>v2</code> + תיקון <span class="mono">#1</span> (נרמול סף) + תיקון <span class="mono">#2</span> (<code>Wall-Crop</code>) · סבילות <span class="mono">±5</span> ו־<span class="mono">±3</span> פריימים · Holdout: <code>s05</code>, <code>s07</code>, <code>YT04</code>': 'Model <code>v2</code> + Fix <span class="mono">#1</span> (Threshold Norm) + Fix <span class="mono">#2</span> (<code>Wall-Crop</code>) · <span class="mono">±5</span> &amp; <span class="mono">±3</span> frame tol · Holdout: <code>s05</code>, <code>s07</code>, <code>YT04</code>',
    'מדד (11 סרטוני GT)': 'Metric (11 GT Videos)',
    'אמת (<span dir="ltr">GT</span>)': 'Ground Truth (<span dir="ltr">GT</span>)',
    'שינוי <span dir="ltr">F1</span> (לפני <span class="arrow-rtl">←</span> אחרי, <span dir="ltr">±5</span>)': '<span dir="ltr">F1</span> Change (Before → After, <span dir="ltr">±5</span>)',
    'סבילות <span dir="ltr">±3</span> (אחרי)': '<span dir="ltr">±3</span> Tolerance (After)',
    'סרטוני <span dir="ltr">Holdout</span>': '<span dir="ltr">Holdout</span> Clips',
    'שורה תחתונה': 'Key Takeaway',
    '<span class="metric-title">מגעי מחבט</span><span class="metric-sub">Contact NMS</span>': '<span class="metric-title">Racket Contacts</span><span class="metric-sub">Contact NMS</span>',
    '<strong class="mono">+11</strong> מגעים אמיתיים (YT: מ־<span class="mono">46.9%</span> ל־<strong class="mono">81.3% R</strong>) ללא התראות שווא.': '<strong class="mono">+11</strong> true contacts (YT: <span class="mono">46.9%</span> → <strong class="mono">81.3% R</strong>) with zero extra false alarms.',
    '<span class="metric-title">פגיעות קיר</span><span class="metric-sub">Wall Impulse</span>': '<span class="metric-title">Wall Impacts</span><span class="metric-sub">Wall Impulse</span>',
    'זינוק מ־<span class="mono">3/33</span> ל־<strong class="mono">17/33</strong> ב־YT ושמירה על <strong class="mono">0 FP</strong> בכל סרטוני ה־Holdout.': 'Jumped from <span class="mono">3/33</span> to <strong class="mono">17/33</strong> on YT while keeping <strong class="mono">0 FP</strong> across all Holdout videos.',
    '<span class="metric-title">זיווג חבטה–קיר</span><span class="metric-sub">Pairing</span>': '<span class="metric-title">Stroke–Wall Pairing</span><span class="metric-sub">Pairing</span>',
    'עלייה מ־<span class="mono">33</span> ל־<strong class="mono">47</strong> זוגות נכונים; פי <strong class="mono">7.5</strong> זוגות ב־YT (מ־<span class="mono">2/31</span> ל־<strong class="mono">15/31</strong>).': 'Rose from <span class="mono">33</span> to <strong class="mono">47</strong> valid pairs; <strong class="mono">7.5×</span> YT pairs (<span class="mono">2/31</span> → <strong class="mono">15/31</strong>).',
    '<span class="metric-title">סיווג חבטה</span><span class="metric-sub">Forehand / Backhand</span>': '<span class="metric-title">Stroke Classification</span><span class="metric-sub">Forehand / Backhand</span>',
    '<strong class="mono">65/66</strong> מגעים · <strong class="mono">42/43</strong> זוגות': '<strong class="mono">65/66</strong> contacts · <strong class="mono">42/43</strong> pairs',
    '<strong class="mono">62/63</strong> · <strong class="mono">39/40</strong> זוגות': '<strong class="mono">62/63</strong> · <strong class="mono">39/40</strong> pairs',
    '<strong class="mono">15/15</strong> מגעים · <strong class="mono">10/10</strong> זוגות': '<strong class="mono">15/15</strong> contacts · <strong class="mono">10/10</strong> pairs',
    '<strong class="mono">100%</strong> ב־YT וב־Holdout; בחוסר שלד מחזיר <code>unknown</code>.': '<strong class="mono">100%</strong> on YT &amp; Holdout; returns <code>unknown</code> on missing pose.',
    '<span class="metric-title">כיסוי שלד</span><span class="metric-sub">MediaPipe Pose</span>': '<span class="metric-title">Skeleton Coverage</span><span class="metric-sub">MediaPipe Pose</span>',
    '<strong>6,102</strong> / 6,367 (68/75 במגע)': '<strong>6,102</strong> / 6,367 (68/75 at contact)',
    '<strong>65/72</strong> כתפיים במגע': '<strong>65/72</strong> shoulders at contact',
    '<strong class="mono">84.7%</strong> זיהוי שחקן (<strong class="mono">99.4%</strong> ב־YT); כתפיים תקינות ב־<strong class="mono">90.7%</strong>.': '<strong class="mono">84.7%</strong> player rate (<strong class="mono">99.4%</strong> on YT); valid shoulders in <strong class="mono">90.7%</strong>.',
    '<strong>פיצול לפי סביבה:</strong> במגרשי YouTube (<span class="mono">01–04</span>) זיווג חבטה–קיר זינק מ־<span class="mono">2/31</span> ל־<strong class="mono">15/31</strong> (<span class="mono">63.8% F1</span>, <span class="mono">P 93.8%</span>), ובחדר המקורי (<span class="mono">7</span> סשנים) עלה מ־<span class="mono">57.4%</span> ל־<strong class="mono">59.3% F1</strong> עם <span class="mono">0</span> חיתוכי קיר. <strong>סטטוס אפליקציה ופריסה (02.12.2026):</strong> המערכת המשודרגת (<code>rfdetr_small_hard_frames_v2</code> + תיקון #1 + <code>Wall-Crop</code>) פעילה הן בשרת המקומי (CUDA/CPU) והן באפליקציה המקוונת ב־<a href="https://mickeyjul07-tennis-ai-coach.hf.space/" target="_blank" rel="noopener noreferrer">Hugging Face Spaces ↗</a> (<a href="https://github.com/micmicmi/tennis-ai-coach" target="_blank" rel="noopener noreferrer">מאגר GitHub ↗</a>), כולל סשן דמו מובנה (<span class="mono">597</span> פריימים, <span class="mono">9</span> חבטות, <span class="mono">4</span> זוגות) והורדת משקל <span class="mono">v2</span> על פי דרישה.': '<strong>Environment Breakdown:</strong> On YouTube courts (<span class="mono">01–04</span>), pairing jumped from <span class="mono">2/31</span> to <strong class="mono">15/31</strong> (<span class="mono">63.8% F1</span>, <span class="mono">93.8% P</span>), while the home indoor room (<span class="mono">7</span> sessions) improved from <span class="mono">57.4%</span> to <strong class="mono">59.3% F1</strong> with <span class="mono">0</span> wall crops. <strong>App &amp; Cloud Deployment Status (02.12.2026):</strong> The upgraded system (<code>rfdetr_small_hard_frames_v2</code> + Fix #1 + <code>Wall-Crop</code>) runs both locally (CUDA/CPU) and publicly on <a href="https://mickeyjul07-tennis-ai-coach.hf.space/" target="_blank" rel="noopener noreferrer">Hugging Face Spaces ↗</a> (<a href="https://github.com/micmicmi/tennis-ai-coach" target="_blank" rel="noopener noreferrer">GitHub Repo ↗</a>), featuring a built-in Demo session (<span class="mono">597</span> frames, <span class="mono">9</span> strokes, <span class="mono">4</span> pairs) and on-demand <span class="mono">v2</span> weight downloads.',
    'איך גלאי הכדור התבלבל: ראיות מתוך הפריימים': 'How the Ball Detector Got Confused: Evidence from Video Frames',
    'במגרשים הרחבים הכדור מצטמצם ל־<span class="mono">4×6 px</span>, והגלאי נתן ביטחון גבוה (<span class="mono">0.65–0.94</span>) למסיחי רקע דמויי כדור. מכיוון שצינור המעקב בוחר את הזיהוי בעל הביטחון הגבוה ביותר בפריים, המסיח דחק החוצה את הכדור האמיתי וייצר אירועי שווא.': 'On wide courts, the ball shrinks to <span class="mono">4×6 px</span>, and the detector assigned high confidence (<span class="mono">0.65–0.94</span>) to ball-like background distractors. Because tracking picks the highest-confidence box per frame, distractors displaced the real ball and triggered false events.',
    'YouTube Outdoor · 6 פריימים מתוך 412': 'YouTube Outdoor · 6 of 412 Frames',
    '1. נעליים וסוליות בהירות (<span class="mono">0.65–0.94</span>)': '1. Bright Shoes &amp; Soles (<span class="mono">0.65–0.94</span>)',
    'בכל ששת הפריימים (כולל לצד זיהויי אמת בפריימים <span class="mono">6</span> ו־<span class="mono">31</span>), הגלאי סימן את נעלי השחקן ככדור בביטחון גבוה (<span class="mono">0.91–0.94</span>).': 'Across all six frames (including alongside true detections at frames <span class="mono">6</span> and <span class="mono">31</span>), the detector flagged the player&#39;s shoes as a ball with high confidence (<span class="mono">0.91–0.94</span>).',
    '2. פרק יד וסרט זיעה (<span class="mono">0.91–0.93</span>)': '2. Wrist &amp; Sweatband (<span class="mono">0.91–0.93</span>)',
    'בפריימים <span class="mono">814</span> ו־<span class="mono">897</span> (<code>FALSE contact</code>), היד והרצועה הלבנה בסמוך למחבט זוהו ככדור בביטחון <span class="mono">0.91–0.93</span> ויצרו מגע מדומה.': 'At frames <span class="mono">814</span> and <span class="mono">897</span> (<code>FALSE contact</code>), the wrist and white band near the racket scored <span class="mono">0.91–0.93</span> and caused phantom contacts.',
    '3. כתמי קיר וצווארון חולצה (<span class="mono">0.74–0.79</span>)': '3. Wall Marks &amp; Shirt Collar (<span class="mono">0.74–0.79</span>)',
    'בפריים <span class="mono">835</span> צווארון החולצה (<span class="mono">0.74</span>) ובפריים <span class="mono">932</span> כתם על הקיר (<span class="mono">0.79</span>) זוהו ככדור ויצרו <code>FALSE wall</code>.': 'In frame <span class="mono">835</span> the shirt collar (<span class="mono">0.74</span>) and in frame <span class="mono">932</span> a wall mark (<span class="mono">0.79</span>) triggered <code>FALSE wall</code> events.',
    '4. היקף התופעה והפיכתה לדאטה (<span class="mono">191/412</span> ← <span class="mono">37</span>)': '4. Scale of Distractors &amp; Hard-Frame Cure (<span class="mono">191/412</span> → <span class="mono">37</span>)',
    'ב־<span class="mono">191/412</span> פריימים הופיעו מסיחים וב־<span class="mono">92</span> מהם המסיח ניצח את הכדור. <span class="mono">37</span> פריימים קשים הוזנו כדוגמאות תיקון לאימון <code>v2</code>.': 'Distractors appeared in <span class="mono">191/412</span> frames and outranked the ball in <span class="mono">92</span>. <span class="mono">37</span> curated hard frames trained model <code>v2</code>.',
    'איך פיצחנו את צוואר הבקבוק , ושני התיקונים': 'How We Cracked the Bottleneck &amp; Both Surgical Fixes',
    '1. שורש הכשל (מ־<span class="mono">31</span> ל־<span class="mono">2</span>)': '1. Root Cause (<span class="mono">31</span> → <span class="mono">2</span>)',
    '2. שני התיקונים ו־v2': '2. Fix #1, Fix #2 &amp; v2',
    '3. מודלים חלופיים (TrackNet ו־YOLO)': '3. Alternative Models (TrackNet &amp; YOLO)',
    'למה רק <span class="mono">2</span> מתוך <span class="mono">25</span> זוגות נסגרו בהצלחה? הרצנו שלוש בדיקות בידוד: אלגוריתם הזיווג עצמו תקין ב־<span class="mono">100%</span>, והבעיה היא בשלב הקודם — ב־<span class="mono">22/25</span> מקרים לא הגיעה אליו פגיעת קיר מזוהה:': 'Why did only <span class="mono">2</span> of <span class="mono">25</span> pairs close end-to-end? Three isolation checks proved the pairing rule works <span class="mono">100%</span>, while <span class="mono">22/25</span> misses received no wall impact upstream:',
    'זוגות אמת מתויגים<small>כלל הנתונים: YouTube 01–04</small>': 'Labeled GT Pairs<small>Full YouTube 01–04 set</small>',
    'זיווגים נכונים עם זמני אמת<small>כשהתזמון מדויק, האלגוריתם מצליח ב־100%</small>': 'Valid Pairs Given GT Times<small>100% accuracy with clean timestamps</small>',
    'זוגות במדגם האירועים שנבדק<small>YouTube 01–03</small>': 'Pairs in Tested Event Sample<small>YouTube 01–03</small>',
    'זוגות שנסגרו מקצה לקצה<small>ב־22/25 חסרה פגיעת קיר</small>': 'Closed End-to-End Pairs<small>22/25 lacked a detected wall impact</small>',
    '1. אלגוריתם הזיווג': '1. Pairing Rule',
    'נמצא תקין': 'Verified Healthy',
    'כשקיבל זמני אמת נקיים, שייך נכון את כל <span class="mono">31/31</span> הזוגות. הוא לא מקור הכשל.': 'Given clean GT timestamps, correctly matched all <span class="mono">31/31</span> pairs. Not the failure source.',
    '2. החלפת גלאי הכדור': '2. Swapping the Detector',
    'נכשל כחלופה': 'Rejected Drop-In',
    'בדקנו מודלים חלופיים: <code>TrackNet</code> קרס בחדר (<span class="mono">2.0%</span>) ו־<code>YOLO11n</code> זיהה רק <span class="mono">1/27</span> פגיעות קיר.': 'Alternative benchmarks: <code>TrackNet</code> collapsed indoors (<span class="mono">2.0%</span>) and <code>YOLO11n</code> hit only <span class="mono">1/27</span> wall impacts.',
    'TrackNet 2.0% · YOLO 1/27 קיר': 'TrackNet 2.0% · YOLO 1/27 wall',
    '3. זיהוי הכדור וסף הפגיעה': '3. Ball Scale &amp; Wall Threshold',
    'מקור הכשל': 'Root Bottleneck',
    'הכדור זעיר (<span class="mono">4×6px</span>) ונבלע ב־<span class="mono">191/412</span> מסיחי רקע, וסף <span class="mono">-4.0 px/fr</span> מסנן פגיעות אמת ב־<span class="mono">-2.65…-3.14</span>.': 'Tiny ball (<span class="mono">4×6px</span>) lost amid <span class="mono">191/412</span> distractors, while <span class="mono">-4.0 px/fr</span> rejects real hits at <span class="mono">-2.65…-3.14</span>.',
    '19/33 בלי כדור · 12/33 נפסלו בסף': '19/33 no ball · 12/33 threshold-rejected',
    '<span class="badge badge-err">1</span> הכדור קטן מדי ונעלם ברעש (<span class="mono" dir="ltr">4×6 px</span> בפריים <span class="mono" dir="ltr">512×512</span>)': '<span class="badge badge-err">1</span> Ball Shrinks &amp; Disappears (<span class="mono" dir="ltr">4×6 px</span> inside <span class="mono" dir="ltr">512×512</span>)',
    '3/33 → 17/33 ב־YT': '3/33 → 17/33 on YT',
    'הקטנת הפריים לגלאי מעלימה את הכדור: <strong>19/33</strong> פגיעות קיר הגיעו בלי זיהוי כדור. בנוסף, ב־<strong>92</strong> פריימים עצמים ברקע (נעליים, פרק יד) קיבלו ציון גבוה מהכדור המטושטש.': 'Downscaling erases the distant ball: <strong>19/33</strong> wall impacts lacked detections, and background objects (shoes, wrist) outscored the blurred ball in <strong>92</strong> frames.',
    'מסיח 0.92': 'Distractor 0.92',
    '<span class="badge badge-warn">2</span> סף בלימה מחמיר מדי (<span class="mono" dir="ltr">−4.0 px/fr</span>)': '<span class="badge badge-warn">2</span> Unnormalized Impulse Threshold (<span class="mono" dir="ltr">−4.0 px/fr</span>)',
    'כדי לזהות פגיעה בקיר נדרשה ירידת מהירות חדה שהותאמה לחדר קטן. במגרש רחב פגיעות האמת נמדדו רק ב־<strong>−2.65</strong> עד <strong>−3.14 px/fr</strong> -ולכן <strong>12/33</strong> פגיעות אמיתיות נפסלו.': 'The indoor-calibrated vertical braking threshold rejected wider-court wall impacts measured at only <strong>−2.65</strong> to <strong>−3.14 px/fr</strong>-discarding <strong>12/33</strong> real wall hits.',
    '−4.0 סף': '−4.0 thresh',
    '−2.65…−3.14 אמת': '−2.65…−3.14 GT',
    'מתקבל': 'Accepted',
    'פגיעות אמת שנדחו (12/33)': 'Rejected GT hits (12/33)',
    'נפסל': 'Rejected',
    'דוחות אבחון: <a href="../../docs/PAIRING_STAGE_DIAGNOSIS_2026-11-29.md">אבחון זיווג ↗</a> · <a href="../../docs/HARD_FRAME_DIAGNOSIS_2026-11-30.md">אבחון מסיחים ↗</a> · <a href="stages/24-ball-diagnostics/hard-frames-manifest.json">מניפסט 37 פריימים</a> · <a href="stages/24-ball-diagnostics/nms-diagnostic.json">בדיקת NMS</a>': 'Diagnostic reports: <a href="../../docs/PAIRING_STAGE_DIAGNOSIS_2026-11-29.md">Pairing Audit ↗</a> · <a href="../../docs/HARD_FRAME_DIAGNOSIS_2026-11-30.md">Distractor Audit ↗</a> · <a href="stages/24-ball-diagnostics/hard-frames-manifest.json">37-Frame Manifest</a> · <a href="stages/24-ball-diagnostics/nms-diagnostic.json">NMS Check</a>',
    'תיקון #1 · נרמול גלאי הקיר + 2D': 'Fix #1 · Normalized Wall Impulse + 2D',
    'נרמול סף הדחף לפי <code>FPS</code> ורזולוציה (במקום <span class="mono">-4.0 px/fr</span> הקשיח) + גיבוי היפוך תנועה דו־ממדי בקיר, תוך שמירה על <span class="mono">0 FP</span> בכל סרטוני ה־Holdout.': 'Normalized braking threshold to <code>FPS</code> and resolution (replacing rigid <span class="mono">-4.0 px/fr</span>) plus a 2D motion-reversal fallback while keeping <span class="mono">0 FP</span> on all Holdout videos.',
    'תיקון #2 · Wall-Crop מותנה': 'Fix #2 · Conditional Wall-Crop',
    '0 חיתוכים בחדר': '0 crops indoors',
    'חיתוך אזור הקיר ברזולוציה מלאה <em>רק</em> בקיר רחוק (<span class="mono">coverage &lt; 42%</span>) ובחלון <span class="mono">0.20s–1.50s</span> אחרי מגע (שחקן ומחבט מוחרגים).': 'Full-res wall cropping runs <em>only</em> on distant walls (<span class="mono">coverage &lt; 42%</span>) inside the <span class="mono">0.20s–1.50s</span> post-contact window (excluding player/racket).',
    'אזור קיר · רזולוציה מלאה': 'Wall ROI · Full Resolution',
    'שחקן ומחבט -מוחרגים': 'Player &amp; Racket Excluded',
    '<b>✓</b> חלון 0.20s–1.50s': '<b>✓</b> 0.20s–1.50s window',
    '<b>✓</b> 0 חיתוכים בחדר קטן': '<b>✓</b> 0 crops in small room',
    '<strong>אימון <code>v2</code> ויציבות בחדר הבית:</strong> בהמשך לאימון הביניים המדויק (<span class="mono">149</span> תמ׳ אימון, <span class="mono">48</span> אימות, <span class="mono">13</span> אפוקים, <span class="mono">99.12% mAP@50</span>), אושררו <span class="mono">37</span> פריימים קשים נגד מסיחים למערך <code>v2</code> (<span class="mono">174</span> אימון / <span class="mono">60</span> אימות, עצירה מוקדמת באפוק <span class="mono">17/20</span>, שיא EMA <span class="mono">mAP@50:95 = 0.7729</span> ו־<strong class="mono">98.07% mAP@50</strong>, משקל <code>2fed23dd</code>). בחדר המקורי נשמרו תוצאות ה־Holdout ללא רגרסיה (<code>s05</code>: <span class="mono">4/0/3</span>, <code>s07</code>: <span class="mono">6/0/2</span>), וב־<code>YouTube 04</code> זיהוי הכדור עלה ל־<strong class="mono">82.9% AP@50</strong>.': '<strong><code>v2</code> Training &amp; Home-Room Stability:</strong> Following the intermediate exact-source run (<span class="mono">149</span> train, <span class="mono">48</span> val, <span class="mono">13</span> epochs, <span class="mono">99.12% mAP@50</span>), <span class="mono">37</span> distractor hard frames were approved into dataset <code>v2</code> (<span class="mono">174</span> train / <span class="mono">60</span> val, early stop epoch <span class="mono">17/20</span>, peak EMA <span class="mono">mAP@50:95 = 0.7729</span> &amp; <strong class="mono">98.07% mAP@50</strong>, weights <code>2fed23dd</code>). Holdout scores in the home room kept zero regression (<code>s05</code>: <span class="mono">4/0/3</span>, <code>s07</code>: <span class="mono">6/0/2</span>), and <code>YouTube 04</code> ball detection hit <strong class="mono">82.9% AP@50</strong>.',
    'דוחות: <a href="../../docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md">תיקון 1+2 והמבחן המלא ↗</a> · <a href="../../docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md">אימון v2 ↗</a> · <a href="../../docs/EXACT_ORIGINAL_RETRAIN_2026-11-29.md">אי־רגרסיה בחדר המקורי ↗</a> · <a href="../../docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md">מבחן YouTube 04 ↗</a>': 'Reports: <a href="../../docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md">Fix 1+2 &amp; Full Eval ↗</a> · <a href="../../docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md">v2 Training ↗</a> · <a href="../../docs/EXACT_ORIGINAL_RETRAIN_2026-11-29.md">Home Non-Regression ↗</a> · <a href="../../docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md">YouTube 04 Test ↗</a>',
    'מסקנה': 'Verdict',
    'RF-DETR Small (פעיל)': 'RF-DETR Small (Active)',
    'יציב בחדר הבית ומזהה שחקן+מחבט+כדור יחד -נשאר ותוקן מבפנים': 'Stable indoors and detects player+racket+ball together - retained and fixed internally',
    'חזק מרחוק אך כושל בחדר הקרוב; מסומן כגלאי משלים עתידי (פרק 10)': 'Strong at distance but fails close indoors; slated as future auxiliary tracker (Ch. 10)',
    '<span class="mono">90.3% AP@50</span> (<code>s03</code>)': '<span class="mono">90.3% AP@50</span> (<code>s03</code>)',
    'זיהה <span class="mono">1/27</span> פגיעות קיר בווידאו ונפסל': 'Matched only <span class="mono">1/27</span> wall impacts in video and was rejected',
    'ראיות: <a href="../../docs/TRACKNET_V1_DIAGNOSTIC_2026-11-29.md">דוח TrackNet ↗</a> · <a href="../../docs/YOLO_3YOUTUBE_EXPERIMENT_2026-11-29.md">דוח YOLO11n ↗</a> · <a href="stages/23-tracknet/summary.json">נתוני מיקום</a> · <a href="stages/23-tracknet/pairing_fusion_summary.json">נתוני שילוב</a>': 'Evidence: <a href="../../docs/TRACKNET_V1_DIAGNOSTIC_2026-11-29.md">TrackNet Report ↗</a> · <a href="../../docs/YOLO_3YOUTUBE_EXPERIMENT_2026-11-29.md">YOLO11n Report ↗</a> · <a href="stages/23-tracknet/summary.json">Localization Data</a> · <a href="stages/23-tracknet/pairing_fusion_summary.json">Fusion Data</a>',
    'מתודולוגיה ונספח ראיות מלא (19 דוחות וקובצי נתונים)': 'Methodology &amp; Full Evidence Appendix (19 Reports &amp; Data Files)',
    '<strong>פרוטוקול המערך (סבב 1: <span class="mono">149/48</span> ← <span class="mono">v2</span>: <span class="mono">174/60</span>):</strong> תחילה אוחדו <span class="mono">111</span> תמונות מהחדר המקורי עם <span class="mono">38</span> מ־<code>YouTube 01–02</code> (אימות: <span class="mono">38</span> מ־<code>s03</code> + <span class="mono">10</span> מ־<code>YT03</code>; <span class="mono">13</span> אפוקים). בהמשך הורחב המערך ל־<code>v2</code> עם <span class="mono">37</span> פריימים קשים (<span class="mono">174</span> אימון / <span class="mono">60</span> אימות, <span class="mono">17/20</span> אפוקים). סרטוני המבחן (<code>s04</code>, <code>s05</code>, <code>s07</code>, <code>YT04</code>, ו־<code>YT07</code> השמור) הוחרגו במלואם למניעת דליפה, והאימון רץ מקומית על <code>GTX 1660 SUPER</code> (<span class="mono">487</span> טנזורים).': '<strong>Dataset Protocol (Round 1: <span class="mono">149/48</span> → <span class="mono">v2</span>: <span class="mono">174/60</span>):</strong> Initially merged <span class="mono">111</span> home-room images with <span class="mono">38</span> from <code>YouTube 01–02</code> (Val: <span class="mono">38</span> <code>s03</code> + <span class="mono">10</span> <code>YT03</code>; <span class="mono">13</span> epochs). Later expanded to <code>v2</code> with <span class="mono">37</span> hard frames (<span class="mono">174</span> train / <span class="mono">60</span> val, <span class="mono">17/20</span> epochs). Test clips (<code>s04</code>, <code>s05</code>, <code>s07</code>, <code>YT04</code>, plus reserved <code>YT07</code>) remained isolated against leakage; trained locally on <code>GTX 1660 SUPER</code> (<span class="mono">487</span> tensors).',
    'סרטון': 'Clip',
    'שימוש במחקר': 'Research Role',
    'אימון (<span class="mono">18 + 20</span> תמונות, תיוג אירועים ו־<span class="mono">25</span> פריימים קשים)': 'Train (<span class="mono">18 + 20</span> images, event labels &amp; <span class="mono">25</span> hard frames)',
    'אימות (<span class="mono">10</span> תמונות, <span class="mono">4</span> פגיעות קיר ו־<span class="mono">12</span> פריימים קשים)': 'Validation (<span class="mono">10</span> images, <span class="mono">4</span> wall impacts &amp; <span class="mono">12</span> hard frames)',
    'מבחן עצמאי (<span class="mono">13</span> תמ׳, <span class="mono">6</span> זוגות)': 'Held-out Test (<span class="mono">13</span> imgs, <span class="mono">6</span> pairs)',
    'אבחון מסיחים ו־NMS (ללא תיוג אמת) · <code>07–12</code> שמורים כמאגר עתידי': 'Distractor &amp; NMS audit (unlabeled) · <code>07–12</code> reserved for future evaluation',
    'אימון והערכה': 'Training &amp; Evaluation',
    'בדיקת גלאי ב־YouTube 04 ↗': 'YouTube 04 Detector Test ↗',
    'השוואת אירועים ב־YouTube 04 ↗': 'YouTube 04 Event Comparison ↗',
    'אימון חוזר על החדר המקורי ↗': 'Home-Room Retrain Non-Regression ↗',
    'ביקורת Session 05 ↗': 'Session 05 Ablation ↗',
    'השוואת Holdout - session07 ↗': 'Holdout Comparison - session07 ↗',
    'אימון v2 על 37 פריימים קשים ↗': 'v2 Training on 37 Hard Frames ↗',
    'אבחון': 'Diagnostics',
    'אבחון שלב הזיווג ↗': 'Pairing Stage Diagnosis ↗',
    'אבחון מסיחים ופריימים קשים ↗': 'Distractors &amp; Hard Frames Audit ↗',
    'אבחון TrackNet V1 ↗': 'TrackNet V1 Diagnostic ↗',
    'ניסוי YOLO11n ↗': 'YOLO11n Experiment ↗',
    'נתוני בדיקת NMS ↗': 'NMS Diagnostic Data ↗',
    'התיקון, הפייפליין והפריסה': 'Fixes, Pipeline &amp; Deployment',
    'דוח תיקון 1+2 והמבחן המלא ↗': 'Fix 1+2 &amp; Full Eval Report ↗',
    'פריסת Hugging Face, דמו ו־GitHub ↗': 'Hugging Face, Demo &amp; GitHub Deployment ↗',
    'מוכנות נתוני YouTube ↗': 'YouTube Data Readiness ↗',
    'הנחיות תיוג והכנה ↗': 'Labeling &amp; Prep Guide ↗',
    'תוצאות 11 סרטוני GT ↗': '11 GT Videos Results ↗',
    'ניסוי בידוד תיקון 1+2 ↗': 'Fix 1+2 Windowed Ablation ↗',
    'מניפסט 37 הפריימים ↗': '37 Hard-Frames Manifest ↗',
    'החלטת שילוב, פריסה מקוונת ותובנה הנדסית (הוטמע באפליקציה)': 'Integration Verdict, Cloud Deployment &amp; Engineering Insight (Live in App)',
    'משקלי <code>v2</code> (<span class="mono">37</span> פריימים קשים) + <strong>תיקון #1</strong> (נרמול גלאי הדחף + <span class="mono">2D</span>) + <strong>תיקון #2</strong> (<code>Wall-Crop</code> בקירות רחוקים) פעילים כעת הן בשרת המקומי והן באפליקציה הציבורית ב־<strong>Hugging Face Spaces</strong> (כולל סשן דמו מובנה, הורדת משקלים על פי דרישה ומאגר GitHub עצמאי). <strong>השיעור המרכזי:</strong> פירוק לשלבים הוכיח שאלגוריתם הזיווג כבר עבד ב־<span class="mono">100%</span>, והכשל נבע מכדור של <span class="mono">4×6px</span> ומסף של חדר אחר.': 'Weights <code>v2</code> (<span class="mono">37</span> hard frames) + <strong>Fix #1</strong> (normalized impulse + <span class="mono">2D</span>) + <strong>Fix #2</strong> (conditional <code>Wall-Crop</code> on distant walls) are live both locally and on public <strong>Hugging Face Spaces</strong> (with a bundled Demo session, on-demand weights, and standalone GitHub repo). <strong>Key Lesson:</strong> Stage decomposition proved pairing already worked at <span class="mono">100%</span>, while failure came from a <span class="mono">4×6px</span> ball and an indoor threshold.',
    // ===== CHAPTER 09 (Multi-Environment Detection Proof) =====
    '09 · זיהוי רב־סביבות': '09 · Multi-Environment Proof',
    'הוכחת זיהוי רב־סביבתית מתוך סרטוני המערכת': 'Multi-Environment Detection Proof from Real App Outputs',
    'פריימים נבחרים מתוצרי האפליקציה על סרטונים מהאינטרנט (YouTube) ומהסשן הביתי -במצלמות, תאורה ורקעים שונים.': 'Selected frames from live app outputs across internet clips (YouTube) and the home session-spanning cameras, lighting, and backgrounds.',
    '6 סביבות שונות': '6 Environments',
    'מגרש חוץ · קיר חום ומשטח ירוק': 'Outdoor Court · Tan Wall &amp; Green Surface',
    'זיהוי שלד יציב תוך כדי תנועת Backhand מלאה, סיווג מדויק לשני הצדדים ומפת פגיעות מבוזרת על הקיר הרחב.': 'Stable skeleton through a full Backhand swing, accurate bilateral classification, and a distributed wall-impact map across the wide wall.',
    'מגרש חוץ · קיר ירוק וסימוני מטרה': 'Outdoor Court · Green Wall &amp; Target Markings',
    'הפרדה נקייה בין כדור המשחק לבין סימוני מטרה עגולים קבועים על הקיר, עם זיווג מלא ומדידת מהירות עקבית.': 'Clean separation between the live ball and painted circular wall targets, achieving full stroke-wall pairing and consistent speed readouts.',
    'הסשן הביתי': 'Home Session',
    'חדר ביתי · קיר לבן ומראה': 'Home Room · White Wall &amp; Mirror',
    'זיהוי רצף מגעים ונתיב כדור מלא בחדר ביתי צפוף, בלי להטעות משלד חלקי או מהשתקפות המראה שברקע.': 'Detects contact rallies and full ball trajectory in a tight home room without being misled by partial pose or the background mirror reflection.',
    'אולם פנים · ירוק': 'Indoor Hall · Green',
    'אולם סגור · קיר ירוק עם טקסט': 'Indoor Hall · Green Wall with Text',
    'התמודדות מוצלחת עם תאורת פנים ותפאורת טקסט ומסכים על הקיר, כולל לכידת מסלול ה־V בין המגע לקיר.': 'Handles indoor lighting, wall text, and screens cleanly while capturing the sharp V-trajectory between racket contact and wall rebound.',
    'אולם פנים · כחול': 'Indoor Hall · Blue',
    'אולם סגור · קיר כחול וצורות': 'Indoor Hall · Blue Wall &amp; Shapes',
    'זיהוי עקבי של שחקן מאחור ומיקום פגיעות על קיר כחול עתיר עיטורים (עיגול, משולש ומשושה) ללא זיהויי שווא.': 'Consistent back-view pose tracking and impact placement on a patterned blue wall (circle, triangle, hexagon) with zero false positives.',
    'חוץ · צילום רחוק': 'Outdoor · Wide Shot',
    'מגרש חוץ רחב · קיר אדום ומשטח כחול': 'Wide Outdoor Court · Red Wall &amp; Blue Surface',
    'הוכחת פעולה בצילום רוחבי רחוק: שילוב <code>Wall-Crop</code> ו־<code>v2</code> מזהה שחקן, שלד ופגיעות קיר בלי להטעות מכדור רזרבי בצד המגרש.': 'Proves performance on wide landscape footage: <code>Wall-Crop</code> + <code>v2</code> tracks the player, skeleton, and wall hits without false triggers from a spare ball on the sideline.',
    // ===== CHAPTER 10 (Updated Vision & Personal Insight) =====
    '10 · המשך עבודה': '10 · Future Work',
    'הפער שנשאר, המשך העבודה והחזון למימוש': 'Remaining Gap, Next Steps &amp; Product Vision',
    'אחרי שהזיווג ב־YouTube קפץ פי 7.5 והמערכת נפרסה אונליין ב־Hugging Face Spaces (עם סשן דמו מוכן), שלושת צעדי ההמשך נגזרים ישירות ממה שעדיין מגביל אותנו כיום - תקרת הכדור הקטן בקיר (<span class="mono">58.1% Recall</span>) ועיבוד בזמן אמת.': 'Now that YouTube pairing jumped 7.5× and the system is live online on Hugging Face Spaces (with a bundled Demo session), the next three steps address our two remaining limits: small-ball wall Recall (<span class="mono">58.1%</span>) and real-time edge inference.',
    'Phase A · פריצת תקרת הקיר (58%)': 'Phase A · Breaking the 58% Wall Ceiling',
    'כדי לפרוץ את תקרת ה־<span class="mono">58.1%</span> בפגיעות קיר מהירות, נשלב אותות קול (<code>Audio Peaks</code>) לאימות המגע ונאמן רשת רצף (<code>TrackNet</code>, שהראתה <span class="mono">63.0%</span> בקיר <a href="#tracknet-experiment">בניסוי ההשוואה</a>) כגלאי משלים ל־<code>RF-DETR</code>.': 'To break the <span class="mono">58.1%</span> ceiling on fast wall impacts, fuse <code>Audio Peaks</code> for impact verification and domain-train a sequence tracker (<code>TrackNet</code>, which hit <span class="mono">63.0%</span> near YouTube walls in <a href="#tracknet-experiment">benchmarks</a>) alongside <code>RF-DETR</code>.',
    'Phase B · יעד מרכזי בחזון': 'Phase B · Core Vision Target',
    'Phase C · חזון מוצר': 'Phase C · Product Vision',
    'שלושה דברים מרכזיים שאקח מהפרויקט': 'Three Key Takeaways From This Project',
    'ראשית, חשוב למדוד כל שלב בצינור בנפרד, כי החוליה החלשה נמצאת לרוב עוד לפני הנקודה שבה אנחנו בודקים. שנית, כשדאטה מתויג הוא מצרך נדיר, כלל שמבוסס על פיזיקה יכול לנצח מודל מאומן – ובנוסף הוא קל הרבה יותר לבקרה. שלישית, כדאי לעצב את הפלט כך שאי-הוודאות תהיה גלויה; מאמן תמיד ייתן אמון במערכת שיודעת להגיד "לא ידוע", הרבה יותר מאשר במערכת שטועה בביטחון מוחלט.': 'First, it is important to measure each stage of the pipeline separately, because the weakest link usually sits upstream of where we are checking. Second, when labeled data is scarce, a physics-based rule can outperform a trained model — and it is far easier to audit. Third, design the output so uncertainty stays visible; a coach will always trust a system that knows how to say "unknown" far more than one that is wrong with total confidence.',
    'מקורות: נתוני הדוח ההיסטורי ו־<code>artifacts/</code> · <a href="stages/23-tracknet/summary.json">נתוני ניסוי TrackNet</a> · <a href="#top">חזרה למעלה ↑</a>': 'Sources: historical report data &amp; <code>artifacts/</code> · <a href="stages/23-tracknet/summary.json">TrackNet Experiment Data</a> · <a href="#top">Back to top ↑</a>',
    // ===== STAGE 28 (Audio Peaks v3-E7 + Adjacent Pose v3-E4) =====
    'שלב 28': 'Stage 28',
    'היתוך אודיו (Audio Peaks · <span class="mono">v3-E7</span>) לשחזור פגיעות קיר ו־Pose סמוך (<span class="mono">v3-E4</span>)': 'Audio Fusion (Audio Peaks · <span class="mono">v3-E7</span>) for Wall-Impact Recovery &amp; Adjacent Pose (<span class="mono">v3-E4</span>)',
    '<strong>איך הניסוי עבד:</strong> לאחר שסדרת ניסויי Ablation (<code>v3-E1</code>, <code>E2</code>, <code>E3</code>, <code>E6</code>) הראתה ש־<span class="mono">66.7%</span> מהחמצות הקיר ב־YouTube הן פערי זיהוי כדור מוחלטים שתיקונים היוריסטיים ו־TrackNet אינם פותרים, נבחן מקור אות שני בלתי־תלוי בפיקסלים — <strong>פיקים חדים בפס הקול (Audio Peaks)</strong>. באמצעות <code>ffmpeg</code> + <code>numpy</code> בלבד (פחות מ־<span class="mono">0.2</span> שניות לסרטון, ללא GPU וללא ספריות נוספות) חולצה עקומת התקף־אודיו (<bdi dir="ltr">Positive Spectral Flux</bdi>) בתדרי פגיעת כדור (<span class="mono">300–4500 Hz</span>) עם חיסור רקע מתגלגל (<span class="mono">160 ms</span>) לדיכוי דיבור ומוזיקה. המנגנון (<code>src/tennis_ai_coach/events/audio_wall.py</code>) מופעל <strong>רק תחת שער הגנה לקירות מרוחקים</strong> (<code>wall_coverage_ratio &lt; 0.42</code> - אפס הרצה ואפס שינוי בבית), ורק עבור חבטות שנותרו ללא פגיעת קיר חזותית: בחלון המעוף שאחרי המגע (<span class="mono">0.20–0.75 s</span> ועד <span class="mono">0.15 s</span> לפני החבטה הבאה) מאותר פיק האודיו החד ביותר שעובר <code>z &gt;= 2.0</code>, בכפוף לשני שערי הקשחה למניעת זיהויי שווא ממגע מחבט על כדור חוזר: פסילת כדור היורד מטה מיד אחרי המגע (<code>dy &gt; 0</code> בחלון <span class="mono">0.12 s</span>) ואימות קיום פיק אודיו ברגע המגע עצמו (<code>z_contact &gt;= 1.2</code> בטווח <code>[c-2, c+5]</code>). במקביל הוטמע <code>v3-E4</code> (גיבוי חלון Pose סמוך <code>c_frame ± 3</code> ל־<code>missing_pose</code> / <code>narrow_shoulders</code>, שהעלה את סיווג החבטות ב־GT ל־<span class="mono">68/69</span>, <span class="mono">98.6%</span> ו־<span class="mono">100%</span> ב־<code>session07</code> וב־YouTube).': '<strong>How the experiment worked:</strong> After the <code>v3</code> ablation series (<code>v3-E1</code>, <code>E2</code>, <code>E3</code>, <code>E6</code>) proved that <span class="mono">66.7%</span> of YouTube wall misses are complete ball-detection gaps unsolvable by heuristics or TrackNet, we tested a pixel-independent second modality — <strong>sharp acoustic transients (Audio Peaks)</strong>. Using only <code>ffmpeg</code> + <code>numpy</code> (&lt; <span class="mono">0.2 s</span> per video, no GPU, no extra packages), we extract a <bdi dir="ltr">Positive Spectral Flux</bdi> onset curve in the ball-impact band (<span class="mono">300–4500 Hz</span>) with rolling background subtraction (<span class="mono">160 ms</span>) to suppress speech and music. The detector (<code>src/tennis_ai_coach/events/audio_wall.py</code>) runs <strong>only under the distant-wall gate</strong> (<code>wall_coverage_ratio &lt; 0.42</code> — zero execution and zero change indoors) and only for strokes still lacking a visual wall impact: within the post-contact flight window (<span class="mono">0.20–0.75 s</span>, capped <span class="mono">0.15 s</span> before the next stroke) it picks the sharpest peak above <code>z &gt;= 2.0</code>, guarded by two anti-FP hardening gates against false contacts on returning balls: rejecting downward ball motion right after contact (<code>dy &gt; 0</code> in <span class="mono">0.12 s</span>) and requiring an acoustic peak at contact itself (<code>z_contact &gt;= 1.2</code> within <code>[c-2, c+5]</code>). In parallel, <code>v3-E4</code> added an adjacent Pose window fallback (<code>c_frame ± 3</code> for <code>missing_pose</code> / <code>narrow_shoulders</code>), lifting GT stroke classification to <span class="mono">68/69</span> (<span class="mono">98.6%</span>; <span class="mono">100%</span> on <code>session07</code> and YouTube).',
    'קבוצת מבחן (<bdi dir="ltr" class="mono">±5</bdi> פ׳)': 'Benchmark Split (<bdi dir="ltr" class="mono">±5</bdi> fr)',
    'לפני · וידאו בלבד (<bdi dir="ltr" class="mono">v2</bdi>)': 'Before · Video Only (<bdi dir="ltr" class="mono">v2</bdi>)',
    'אחרי · וידאו + אודיו (<bdi dir="ltr" class="mono">v3-E7</bdi>)': 'After · Video + Audio (<bdi dir="ltr" class="mono">v3-E7</bdi>)',
    'השינוי': 'Delta',
    'סשנים בבית': 'Indoor Sessions',
    '7 סרטונים · פגיעות קיר (שער הגנה)': '7 videos · Wall impacts (safety gate)',
    '<bdi dir="ltr">44</bdi> אמת · <bdi dir="ltr">2</bdi> שווא': '<bdi dir="ltr">44</bdi> TP · <bdi dir="ltr">2</bdi> FP',
    '0 רגרסיה': '0 Regression',
    '<bdi dir="ltr" class="mono">session07</bdi> (ביתי שמור)': '<bdi dir="ltr" class="mono">session07</bdi> (Indoor Holdout)',
    'Holdout · פגיעות קיר': 'Holdout · Wall impacts',
    '<bdi dir="ltr">6/8</bdi> אמת · <bdi dir="ltr">0</bdi> שווא': '<bdi dir="ltr">6/8</bdi> TP · <bdi dir="ltr">0</bdi> FP',
    '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · פגיעות קיר': '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · Wall Impacts',
    '33 פגיעות מתויגות': '33 labeled impacts',
    '<bdi dir="ltr">19/33</bdi> (<bdi dir="ltr">57.6%</bdi>) · <bdi dir="ltr">2</bdi> שווא': '<bdi dir="ltr">19/33</bdi> (<bdi dir="ltr">57.6%</bdi>) · <bdi dir="ltr">2</bdi> FP',
    '<bdi dir="ltr">27/33</bdi> (<bdi dir="ltr">81.8%</bdi>) · <bdi dir="ltr">4</bdi> שווא': '<bdi dir="ltr">27/33</bdi> (<bdi dir="ltr">81.8%</bdi>) · <bdi dir="ltr">4</bdi> FP',
    '<bdi dir="ltr">+8</bdi> פגיעות אמת': '<bdi dir="ltr">+8</bdi> true impacts',
    '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · זיווג חבטה–קיר': '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · Shot–Wall Pairing',
    '31 זוגות מתויגים': '31 labeled pairs',
    '<bdi dir="ltr">16/31</bdi> (<bdi dir="ltr">51.6%</bdi>) · <bdi dir="ltr">1</bdi> שווא': '<bdi dir="ltr">16/31</bdi> (<bdi dir="ltr">51.6%</bdi>) · <bdi dir="ltr">1</bdi> FP',
    '<bdi dir="ltr">23/31</bdi> (<bdi dir="ltr">74.2%</bdi>) · <bdi dir="ltr">4</bdi> שווא': '<bdi dir="ltr">23/31</bdi> (<bdi dir="ltr">74.2%</bdi>) · <bdi dir="ltr">4</bdi> FP',
    '<bdi dir="ltr">+7</bdi> זוגות אמת': '<bdi dir="ltr">+7</bdi> true pairs',
    '<bdi dir="ltr" class="mono">YouTube 04</bdi> (מבחן שמור!)': '<bdi dir="ltr" class="mono">YouTube 04</bdi> (Holdout!)',
    'Holdout · קיר וזיווג (6 פגיעות)': 'Holdout · Wall &amp; Pairing (6 impacts)',
    '<bdi dir="ltr">2/6</bdi> (<bdi dir="ltr">33.3%</bdi>) · <bdi dir="ltr">0</bdi> שווא': '<bdi dir="ltr">2/6</bdi> (<bdi dir="ltr">33.3%</bdi>) · <bdi dir="ltr">0</bdi> FP',
    '<bdi dir="ltr">4/6</bdi> (<bdi dir="ltr">66.7%</bdi>) · <bdi dir="ltr">0</bdi> שווא': '<bdi dir="ltr">4/6</bdi> (<bdi dir="ltr">66.7%</bdi>) · <bdi dir="ltr">0</bdi> FP',
    'פי 2 זיהוי · <bdi dir="ltr">0</bdi> שווא': '2× Recall · <bdi dir="ltr">0</bdi> FP',
    'סה״כ כל 11 סרטוני ה־GT': 'All 11 GT Videos Total',
    'פגיעות קיר · זיווג חבטה–קיר': 'Wall impacts · Shot–wall pairing',
    '<bdi dir="ltr">63</bdi> קיר · <bdi dir="ltr">48</bdi> זוגות': '<bdi dir="ltr">63</bdi> walls · <bdi dir="ltr">48</bdi> pairs',
    '<bdi dir="ltr">71</bdi> קיר · <bdi dir="ltr">55</bdi> זוגות': '<bdi dir="ltr">71</bdi> walls · <bdi dir="ltr">55</bdi> pairs',
    '<bdi dir="ltr">+8</bdi> קיר · <bdi dir="ltr">+7</bdi> זוגות': '<bdi dir="ltr">+8</bdi> walls · <bdi dir="ltr">+7</bdi> pairs',
    '<strong>שקיפות ומגבלות:</strong> אות האודיו מספק את <strong>התזמון המדויק של הפגיעה בקיר</strong> ואת <strong>חישוב מהירות הכדור (<span class="mono">km/h</span>)</strong> — המאפשרים זיווג מלא של החבטה (<code>wall_impact_source = "audio_peak"</code>). לגבי מיקום הפגיעה על מפת החום (<code>wall_x, wall_y</code>): המערכת משתמשת במיקום כדור חזותי אמיתי רק אם קיימת תצפית כדור בתוך הקיר המכויל בטווח <code>±3</code> פריימים ומעל גבול הפרדת הרצפה (<code>v &lt;= 0.85</code>); אם הכדור נעלם לגמרי בווידאו או נמצא בשולי הרצפה/מחבט, <code>wall_x, wall_y</code> נשארים <code>None</code> כדי שלא תצויר נקודה מומצאת על מפת החום. בסרטון ללא פס קול (או עם מוזיקת רקע חזקה), המנגנון מדלג בצורה חלקה וחוזר להתנהגות הווידאו הרגילה.': '<strong>Transparency &amp; Limits:</strong> The audio signal provides <strong>exact wall-impact timing</strong> and <strong>ball speed (<span class="mono">km/h</span>)</strong> — enabling full stroke pairing (<code>wall_impact_source = "audio_peak"</code>). For heatmap coordinates (<code>wall_x, wall_y</code>), the system uses a real visual ball observation inside the calibrated wall within <code>±3</code> frames and above the floor boundary (<code>v &lt;= 0.85</code>); if the ball is completely missing or near the floor/racket edge, <code>wall_x, wall_y</code> remain <code>None</code> so no fabricated point is plotted. On silent clips (or loud background music), the module gracefully falls back to video-only behavior.',
    '<strong>השורה התחתונה (ההישג):</strong> <span class="mono">v3-E7</span> הוא הניסוי היחיד בסדרת v3 שעבר את כל קריטריוני ה־Go/No-Go בהפרש גדול — קפיצה של <span class="mono">+14.0% F1</span> בפגיעות קיר ב־YouTube ו־<span class="mono">+30.0% F1</span> במבחן השמור <code>youtube_04</code> עם <span class="mono">0 FP</span> ו־<span class="mono">0</span> רגרסיה בסשן הביתי.': '<strong>Bottom Line (Achievement):</strong> <span class="mono">v3-E7</span> is the only experiment in the v3 series to pass every Go/No-Go gate by a wide margin — jumping <span class="mono">+14.0% F1</span> on YouTube wall impacts and <span class="mono">+30.0% F1</span> on the held-out <code>youtube_04</code> clip with <span class="mono">0 FP</span> and <span class="mono">0</span> indoor regression.',
    '<strong>הגבול:</strong> דורש פס קול עם צליל פגיעה מובחן; אינו מספק קואורדינטת <code>(x, y)</code> למפת החום כאשר הכדור נעדר לחלוטין מהווידאו סביב רגע הפגיעה.': '<strong>Boundary:</strong> Requires an audio track with a distinct impact transient; does not provide heatmap <code>(x, y)</code> coordinates when the ball is completely absent from video around impact.',
    // ===== STAGE 29 (ONNX Runtime Edge ML + Sequence Coaching) =====
    '<span class="subnav-idx">A</span> יומן 33 שלבים': '<span class="subnav-idx">A</span> 33-Stage Log',
    'שלב 29': 'Stage 29',
    'מעבר לתשתית <span class="mono">ONNX Runtime</span> (Edge ML) ומאמן חכם מבוסס רצפים': 'Migration to <span class="mono">ONNX Runtime</span> (Edge ML) &amp; Sequence-Based AI Coach',
    '<strong>למה עברנו לתשתית ONNX Runtime:</strong> במבנה הקודם (<code>LocalDetector</code>), כל פריים ווידאו נשלח כבייט־מערך BGR גולמי על גבי IPC pipe לתהליך PyTorch משנה נפרד — תקורה שגזלה כ־<span class="mono">24 ms</span> בכל פריים (מעל שליש מזמן ההסקה ב־GPU) ודרשה טעינת PyTorch מלאה גם בענן. כדי לקרב את המערכת לעיבוד מהיר וקל יותר הן בחומרת קצה מקומית והן בענן, יוצא המודל המאומן <code>rfdetr_small_hard_frames_v2</code> לקובץ <code>rfdetr_small_v2.onnx</code> (<span class="mono">124.1 MB</span>, opset 17) ונבנה <code>OnnxDetector</code> (<code>src/tennis_ai_coach/detection/onnx_detector.py</code>) שרץ ישירות בתוך תהליך השרת עם בחירת Provider אוטומטית (<code>TensorRT → CUDA → CPU</code>), תמיכה ב־<code>threshold</code> override ל־<code>Wall-Crop</code>, והורדה לפי דרישה בענן (<code>DETECTOR_MODE=onnx</code> ב־Hugging Face Spaces). במקביל נוסף מודול <strong>מאמן מבוסס רצפים</strong> (<code>src/tennis_ai_coach/coaching/sequence.py</code>) המפלח אוטומטית את הסשן לראלים ומפיק מגמות קצב, עקביות פגיעות על הקיר (מפגיעות חזותיות בלבד) ומגמות יציבה מבוססות Pose.': '<strong>Why we migrated to ONNX Runtime:</strong> In the previous setup (<code>LocalDetector</code>), every video frame was serialized as raw BGR bytes over an IPC pipe to a separate PyTorch subprocess — adding ~<span class="mono">24 ms</span> overhead per frame (over a third of GPU inference time) and requiring full PyTorch loading in the cloud. To move toward lightweight, low-latency inference both locally and in the cloud, we exported the trained <code>rfdetr_small_hard_frames_v2</code> model to <code>rfdetr_small_v2.onnx</code> (<span class="mono">124.1 MB</span>, opset 17) and built <code>OnnxDetector</code> (<code>src/tennis_ai_coach/detection/onnx_detector.py</code>) running in-process with automatic provider selection (<code>TensorRT → CUDA → CPU</code>), <code>Wall-Crop</code> threshold overrides, and on-demand cloud weight loading (<code>DETECTOR_MODE=onnx</code> on Hugging Face Spaces). In parallel, we added a <strong>sequence-based AI coaching module</strong> (<code>src/tennis_ai_coach/coaching/sequence.py</code>) for rally segmentation, tempo drift, visual wall-placement consistency, and pose-gated posture trends.',
    'תצורת הרצה (<code>home-session.mp4</code>)': 'Runtime Config (<code>home-session.mp4</code>)',
    'זמן לפריים (<bdi dir="ltr" class="mono">p50</bdi>)': 'Frame Latency (<bdi dir="ltr" class="mono">p50</bdi>)',
    'קצב (<bdi dir="ltr" class="mono">FPS</bdi>)': 'Throughput (<bdi dir="ltr" class="mono">FPS</bdi>)',
    'שיפור מהירות ושקילות': 'Speedup &amp; Equivalence',
    'קו בסיס מקומי · GTX 1660 SUPER': 'Local baseline · GTX 1660 SUPER',
    'קו בסיס': 'Baseline',
    'הרצה ישירה ללא IPC · 30 פריימים': 'In-process without IPC · 30 frames',
    '1.59× מהיר יותר': '1.59× faster',
    'הפרש ממוצע: <bdi dir="ltr" class="mono">0.067</bdi>': 'Mean delta: <bdi dir="ltr" class="mono">0.067</bdi>',
    'מול <bdi dir="ltr">373.0 ms</bdi> ב־PyTorch CPU · 20 פריימים': 'vs. <bdi dir="ltr">373.0 ms</bdi> PyTorch CPU · 20 frames',
    '1.14× מהיר יותר': '1.14× faster',
    'הפרש ממוצע: <bdi dir="ltr" class="mono">0.100</bdi>': 'Mean delta: <bdi dir="ltr" class="mono">0.100</bdi>',
    '<strong>השורה התחתונה (ההישג):</strong> מעבר ל־<code>ONNX Runtime</code> קיצץ <span class="mono">~37%</span> מזמן ההסקה ב־GPU מקומי (<span class="mono">1.59×</span>, עד <span class="mono">24.3 FPS</span>) ו־<span class="mono">1.14×</span> ב־CPU ללא פגיעה בזיהוי, והופעל כברירת המחדל בענן ב־Hugging Face Spaces לצד שכבת האימון מבוססת הרצפים.': '<strong>Bottom Line (Achievement):</strong> Migrating to <code>ONNX Runtime</code> cut local GPU latency by <span class="mono">~37%</span> (<span class="mono">1.59×</span>, reaching <span class="mono">24.3 FPS</span>) and sped up CPU inference by <span class="mono">1.14×</span> with minimal detection delta, and is now enabled by default on Hugging Face Spaces alongside sequence-based coaching.',
    '<strong>הגבול:</strong> ב־<code>Python 3.14</code> המקומי <code>onnxruntime-gpu 1.32</code> דורש <code>CUDA 13</code>; הרצת ה־GPU המואצת ב־<code>CUDA 12</code> דורשת <code>Python 3.11</code> (<code>onnxruntime-gpu 1.20.2</code>), ולכן מקומית נשמר גיבוי <code>local</code> זמין.': '<strong>Boundary:</strong> On local <code>Python 3.14</code>, <code>onnxruntime-gpu 1.32</code> requires <code>CUDA 13</code>; accelerated <code>CUDA 12</code> GPU inference uses <code>Python 3.11</code> (<code>onnxruntime-gpu 1.20.2</code>), so local <code>local</code> mode remains available as a safe fallback.',
    // ===== STAGE 30 (Pipeline Overlap + POSE_STRIDE=3 + Contact Pose Backfill) =====
    'שלב 30': 'Stage 30',
    'האצת פייפליין מקצה לקצה: חפיפת <bdi dir="ltr">GPU/CPU</bdi>, <span class="mono">POSE_STRIDE=3</span> והשלמת מגע מדויקת': 'End-to-End Pipeline Speedup: <bdi dir="ltr">GPU/CPU</bdi> Overlap, <span class="mono">POSE_STRIDE=3</span> &amp; Exact Contact Backfill',
    '<strong>אבחון צוואר הבקבוק המקומי:</strong> במדידת הרצה מלאה על <code>GTX 1660 SUPER</code> (<span class="mono">1,035</span> פריימים ב־<span class="mono">219</span> שניות, <span class="mono">211 ms/frame</span>), כרטיס המסך היה בניצולת של <span class="mono">37%</span> בלבד. פירוק הזמנים חשף שתי סיבות: (א) <code>MediaPipe Pose</code> רץ על ה־CPU בכל פריים (<span class="mono">~145 ms</span>); (ב) התנאי <code>video_reader is None</code> ב־<code>pipeline.py</code> השבית את חפיפת ה־<code>ThreadPoolExecutor</code> בהעלאות וידאו מהאפליקציה (<code>ProgressiveVideoReader</code>), כך ש־GPU ו־CPU רצו בטור.': '<strong>Local Bottleneck Diagnosis:</strong> Full-pipeline profiling on <code>GTX 1660 SUPER</code> (<span class="mono">1,035</span> frames in <span class="mono">219s</span>, <span class="mono">211 ms/frame</span>) showed only <span class="mono">37%</span> GPU utilization due to two causes: (a) <code>MediaPipe Pose</code> ran on CPU every single frame (<span class="mono">~145 ms</span>), and (b) the <code>video_reader is None</code> guard in <code>pipeline.py</code> disabled <code>ThreadPoolExecutor</code> overlap during uploaded video streams (<code>ProgressiveVideoReader</code>), forcing GPU &amp; CPU execution into serial order.',
    '<strong>הפתרון ההנדסי:</strong> (1) הופעלה חפיפה בטוחה בין קריאת הפריימים ב־thread הראשי להרצת הגלאי ב־worker thread יחיד גם בהעלאות וידאו; (2) הוגדרה דגימת שלד <span class="mono">POSE_STRIDE=3</span> (כל 3 פריימים, עם שמירת שלד רציף על ה־overlay למניעת ריצוד); (3) נוספה השלמה נקודתית (<code>_backfill_contact_poses</code> + <code>predict_image</code> במצב <code>IMAGE</code>) אך ורק בפריימי המגע שדולגו לפני סיווג <bdi dir="ltr">FH/BH</bdi> ו־<code>sequence_coaching</code>.': '<strong>Engineering Fix:</strong> (1) Enabled safe overlap between main-thread sequential frame decoding and single-worker detector inference for <code>ProgressiveVideoReader</code> uploads; (2) introduced <span class="mono">POSE_STRIDE=3</span> sampling (running CPU Pose every 3rd frame while reusing the last pose on intermediate overlay frames); (3) added exact contact-frame Pose backfill (<code>_backfill_contact_poses</code> + <code>predict_image</code> in <code>IMAGE</code> mode) before <bdi dir="ltr">FH/BH</bdi> classification and <code>sequence_coaching</code>.',
    '<strong>התוצאה (597 פריימי 1080×1920):</strong> הרצות ה־Pose ירדו מ־<span class="mono">597</span> ל־<strong class="mono">204</strong> (<span class="mono">13.3s</span> בלבד שחופפות מאחורי הגלאי), עם <strong>אפס רגרסיה</strong> בכל <span class="mono">9/9</span> החבטות, סיווג ה־<bdi dir="ltr">FH/BH</bdi> ופגיעות הקיר (<code>test_pipeline_pose_stride.py</code>).': '<strong>Result (597 frames · 1080×1920):</strong> Pose inferences dropped from <span class="mono">597</span> to <strong class="mono">204</strong> (<span class="mono">13.3s</span> total, overlapped behind the detector), with <strong>zero regression</strong> across all <span class="mono">9/9</span> strokes, <bdi dir="ltr">FH/BH</bdi> labels, and wall impacts (<code>test_pipeline_pose_stride.py</code>).',
    '<strong>הגבול:</strong> בהשוואה ל־<code>POSE_STRIDE=1</code>, שלד התצוגה החזותי בפריימי ביניים שאינם רגע מגע ממוחזר מ־<span class="mono">1–2</span> פריימים קודמים (~<span class="mono">66 ms</span>), אך מדידות הביומכניקה ברגעי החבטה מדויקות לחלוטין.': '<strong>Boundary:</strong> Visual skeleton overlays on non-contact intermediate frames reuse the pose from <span class="mono">1–2</span> frames earlier (~<span class="mono">66 ms</span>), while contact-moment biomechanics remain 100% measured.',
    // ===== STAGE 31 (TensorRT FP16 + LUT Preprocess + Live Camera WebSocket Beta) =====
    'שלב 31': 'Stage 31',
    'אופטימיזציית <span class="mono">TensorRT FP16</span> וקדם־עיבוד <span class="mono">LUT</span>': '<span class="mono">TensorRT FP16</span> Optimization &amp; Fast <span class="mono">LUT</span> Preprocessing',
    '<strong>האצת <bdi dir="ltr">GPU</bdi> ב־<code>TensorRT FP16</code> וטבלת חיפוש מהירה (<span class="mono">LUT</span>):</strong> הותקנו ספריות <code>tensorrt-cu12-libs</code> ב־<code>.venv-rfdetr-train</code>, והגלאי (<code>OnnxDetector</code>) שודרג לעבודה עם מנוע <code>TensorRT</code> בחצי־דיוק (<code>FP16</code>) שמבצע חישובים קצרים ומהירים יותר על כרטיס המסך. בהפעלה הראשונה נבנה ונשמר מטמון מנוע חד־פעמי המותאם לכרטיס (<code>trt_cache</code> לדגם <code>sm75</code>), ובסביבות ללא תמיכה מתאימה קיים <bdi dir="ltr">soft fallback</bdi> אוטומטי (<code>TensorRT → CUDA → CPU</code>). במקביל, במקום לחשב מחדש את המרת הצבע והנרמול ב־CPU בכל פריים, שילבנו טבלת חיפוש מוכנה מראש (<code>_RGB_NORM_LUTS</code>) שקיצרה את הכנת התמונה מ־<span class="mono">14.6 ms</span> ל־<strong class="mono">6.86 ms</strong> — בדיוק זהה (הפרש נומרי <span class="mono">0.0</span>).': '<strong><code>TensorRT FP16</code> GPU Acceleration &amp; Fast <span class="mono">LUT</span> Preprocessing:</strong> Installed <code>tensorrt-cu12-libs</code> in <code>.venv-rfdetr-train</code> and upgraded <code>OnnxDetector</code> to run on <code>TensorRT</code> in half precision (<code>FP16</code>) for faster GPU compute. On first run, a one-time device-tuned engine cache (<code>trt_cache</code> for <code>sm75</code>) is saved, with an automatic soft fallback (<code>TensorRT → CUDA → CPU</code>) on unsupported machines or cloud servers. Meanwhile, replacing per-frame CPU color conversion and normalization with a precomputed lookup table (<code>_RGB_NORM_LUTS</code>) halved frame prep from <span class="mono">14.6 ms</span> to <strong class="mono">6.86 ms</strong> with identical accuracy (<span class="mono">0.0</span> numerical delta).',
    '<strong>התוצאה (60 פריימים מ־<code>home-session.mp4</code>):</strong> <code>TensorRT FP16</code> הגיע ל־<strong class="mono">36.3 ms</strong> (<strong class="mono">27.1 FPS</strong>, <code>p95: 42.8 ms</code>, <span class="mono">9/9</span> כדורים, <code>delta = 0.000</code>) — פי <strong class="mono">1.21×</strong> מ־CUDA FP32 (<span class="mono">44.1 ms</span>) ופי <strong class="mono">1.86×</strong> מ־<code>LocalDetector</code> IPC (<span class="mono">67.7 ms</span>).': '<strong>Result (60 frames · <code>home-session.mp4</code>):</strong> <code>TensorRT FP16</code> achieved <strong class="mono">36.3 ms</strong> (<strong class="mono">27.1 FPS</strong>, <code>p95: 42.8 ms</code>, <span class="mono">9/9</span> ball frames, <code>delta = 0.000</code>) — <strong class="mono">1.21×</strong> faster than CUDA FP32 (<span class="mono">44.1 ms</span>) and <strong class="mono">1.86×</strong> faster than <code>LocalDetector</code> IPC (<span class="mono">67.7 ms</span>).',
    '<strong>הגבול החומרתי:</strong> כרטיס <code>GTX 1660 SUPER</code> (ארכיטקטורת Turing ללא ליבות Tensor) נעצר בתקרת <span class="mono">~27 FPS</span> (לעומת <span class="mono">45–60 FPS</span> בכרטיסי <code>RTX</code>), והפעלה חי של <code>RF-DETR + Pose</code> על CPU בענן נותרת למצב הדגמה איטי (~<span class="mono">2–4 FPS</span>).': '<strong>Hardware Boundary:</strong> <code>GTX 1660 SUPER</code> (Turing without Tensor Cores) saturates around <span class="mono">~27 FPS</span> (vs. <span class="mono">45–60 FPS</span> on <code>RTX</code> GPUs), and live <code>RF-DETR + Pose</code> on cloud CPU remains a low-FPS preview (~<span class="mono">2–4 FPS</span>).',
    // ===== STAGE 32 (Near-Wall ByteTrack-2Stage Raw) =====
    'שלב 32': 'Stage 32',
    'ניסוי והטמעת <span class="mono">ByteTrack-2Stage (Raw)</span> המותנה לקירות קרובים (<span class="mono">coverage &gt;= 0.42</span>)': 'Near-Wall <span class="mono">ByteTrack-2Stage (Raw)</span> Ablation &amp; Production Integration (<span class="mono">coverage &gt;= 0.42</span>)',
    'קבוצת מבחן (<code>tol=5</code>, ויזואלי)': 'Test Group (<code>tol=5</code>, Visual)',
    '<code>Baseline</code> (<code>RF-DETR</code> בלבד)': '<code>Baseline</code> (<code>RF-DETR</code> only)',
    '<code>ByteTrack + RF-DETR</code> (קיר קרוב)': '<code>ByteTrack + RF-DETR</code> (Near Wall)',
    'שינוי': 'Delta',
    'סשנים ביתיים · <code>indoor_all_7</code>': 'Indoor Sessions · <code>indoor_all_7</code>',
    'מבחן שמור ביתי · <code>session07_holdout</code>': 'Indoor Holdout · <code>session07_holdout</code>',
    'קירות רחוקים · <code>youtube_all_4</code>': 'Distant Walls · <code>youtube_all_4</code>',
    '0 שינוי (מוגן)': '0 change (protected)',
    'מגעים · פגיעות קיר · זיווג': 'Contacts · Wall Impacts · Pairing',
    'פגיעות קיר (TP/FP/FN)': 'Wall Impacts (TP/FP/FN)',
    'שער הגנה מונע רגרסיה': 'Guard prevents regression',
    '<strong>למה הוספנו שכבת מעקב מעל <code>RF-DETR</code> ואיזו בעיה היא פתרה?</strong> גלאי <code>RF-DETR</code> לבדו בודק כל פריים בנפרד ונעול על סף ביטחון <span class="mono">0.50</span> — ולכן כשכדור מהיר נמרח בתנועה (<code>motion blur</code>) וביטחון הזיהוי שלו יורד ל־<span class="mono">0.15–0.49</span>, הגלאי זורק אותו ונוצרים "חורים" במסלול שגורמים להחמצת מגעים ופגיעות קיר. המטרה של <code>ByteTrack</code> מעל <code>RF-DETR</code> היא לחבר פריימים עוקבים ולאסוף את הזיהויים החלשים האלה <em>רק</em> כשהם ממשיכים מסלול כדור קיים, תוך שמירה על קואורדינטות <strong>Raw</strong> (ללא החלקת <code>Δvy</code>). בניסוי על 11 סרטוני ה־GT התגלה שב<strong>קירות רחוקים (<code>YouTube</code>)</strong> טווח הביטחון הנמוך רווי ברעש רקע (<strong>NO-GO</strong>), ולכן השכבה הופעלה רק ב<strong>קירות קרובים (<code>Indoor</code>, <code>coverage &gt;= 0.42</code>)</strong> — ופתרה את פערי הטשטוש בבית עם <strong>0 רגרסיה בחוץ</strong>.': '<strong>Why add a tracking layer above <code>RF-DETR</code> and what problem did it solve?</strong> Standalone <code>RF-DETR</code> inspects each frame independently at a <span class="mono">0.50</span> threshold—when a fast ball suffers <code>motion blur</code> and drops to <span class="mono">0.15–0.49</span>, it is discarded, leaving trajectory gaps that miss contacts and wall impacts. <code>ByteTrack</code> links consecutive frames and recovers those weak detections <em>only</em> when they continue an active ball track, while keeping <strong>Raw</strong> coordinates (no <code>Δvy</code> smoothing). Across all 11 GT videos, low-conf bands on <strong>distant walls (<code>YouTube</code>)</strong> proved too noisy (<strong>NO-GO</strong>), so the layer is gated strictly to <strong>near walls (<code>Indoor</code>, <code>coverage &gt;= 0.42</code>)</strong>—closing indoor motion-blur gaps with <strong>0 outdoor regression</strong>.',
    '<strong>הטמעה בייצור (<code>bytetrack_ball.py</code> + <code>pipeline.py</code>):</strong> <code>ByteTrackBallFilter</code> מופעל רק כאשר <code>wall_coverage_ratio &gt;= 0.42</code> באותו מעבר גלאי יחיד (<span class="mono">0 ms</span> תקורת GPU) — משלים סימטרי ל־<code>Wall-Crop</code> ו־<code>Audio Peaks</code> (<code>&lt; 0.42</code>).': '<strong>Production Integration (<code>bytetrack_ball.py</code> + <code>pipeline.py</code>):</strong> <code>ByteTrackBallFilter</code> activates only when <code>wall_coverage_ratio &gt;= 0.42</code> within the same single detector pass (<span class="mono">0 ms</span> GPU overhead)—a symmetric counterpart to <code>Wall-Crop</code> &amp; <code>Audio Peaks</code> (<code>&lt; 0.42</code>).',
    '<strong>אימות מלא:</strong> <span class="mono">20/20</span> בדיקות יחידה (<code>test_bytetrack_ball.py</code>) ו־<code>ruff</code> עברו; סך ה־GT (<code>all_11</code>) עלה ל־<span class="mono">C 74.6% · W 75.7% · P 64.1%</span>.': '<strong>Full Verification:</strong> <span class="mono">20/20</span> unit tests (<code>test_bytetrack_ball.py</code>) and <code>ruff</code> passed; overall visual GT (<code>all_11</code>) rose to <span class="mono">C 74.6% · W 75.7% · P 64.1%</span>.',
    // ===== STAGE 33 (Data-Centric RF-DETR Small v3 & Zero-Regression Gate) =====
    'שלב 33': 'Stage 33',
    'סבב אימון <span class="mono">RF-DETR Small v3</span> מונחה־נתונים (<span class="mono">68</span> פריימים קשים) והערכת <span class="mono">Zero-Regression Gate</span>': 'Data-Centric <span class="mono">RF-DETR Small v3</span> Retrain (<span class="mono">68</span> Hard Frames) &amp; <span class="mono">Zero-Regression Gate</span> Evaluation',
    '<strong>למה אימנו את <code>v3</code> ומה נבדק?</strong> כדי להעלים זיהויי שווא של נעליים, מטרות קיר סטטיות וכדורים כפולים בסרטונים חדשים ובצילום רוחב מבלי לשבור סשנים קיימים. מתוך סרטוני אימון ייעודיים נכרו ואושרו <span class="mono">68</span> פריימים קשים (<span class="mono">48</span> אימון / <span class="mono">20</span> אימות) שאוחדו למערך <code>youtube_hard_frames_combined_v3</code> (<span class="mono">222</span> תמונות אימון / <span class="mono">80</span> אימות), תוך שמירת המבחנים השמורים <code>session05</code>, <code>session07</code>, <code>youtube_04_test</code> ו־<code>youtube_07</code> נעולים לחלוטין. האימון ממשקלי Roboflow המקוריים (<code>v0</code>) עצר מוקדם באפוק <span class="mono">13/20</span> (<span class="mono">96.47% EMA mAP@50</span>), אך נמדד מול <code>v2</code> על כל 11 סרטוני ה־GT ועל 4 סרטוני עומס מסיחים.': '<strong>Why did we train <code>v3</code> and what was evaluated?</strong> To eliminate false-positive shoes, static wall targets, and duplicate balls in new and landscape clips without regressing existing sessions. From targeted training clips, <span class="mono">68</span> hard frames (<span class="mono">48</span> train / <span class="mono">20</span> val) were mined, approved, and merged into <code>youtube_hard_frames_combined_v3</code> (<span class="mono">222</span> train / <span class="mono">80</span> val), while keeping <code>session05</code>, <code>session07</code>, <code>youtube_04_test</code>, and <code>youtube_07</code> strictly sealed. Training from original Roboflow weights (<code>v0</code>) stopped early at epoch <span class="mono">13/20</span> (<span class="mono">96.47% EMA mAP@50</span>) and was benchmarked against <code>v2</code> across all 11 GT clips plus 4 decoy-stress videos.',
    '<strong>מקרא מדדי <bdi dir="ltr">F1</bdi> בטבלה (טווח <bdi dir="ltr" class="mono">±5</bdi> פריימים):</strong> <strong class="mono">C</strong> = מגעי מחבט · <strong class="mono">W</strong> = פגיעות קיר · <strong class="mono">P</strong> = זיווג חבטה–קיר.': '<strong><bdi dir="ltr">F1</bdi> Legend (<bdi dir="ltr" class="mono">±5</bdi> frames tolerance):</strong> <strong class="mono">C</strong> = Racket Contacts · <strong class="mono">W</strong> = Wall Impacts · <strong class="mono">P</strong> = Stroke–Wall Pairing.',
    'קבוצת מבחן (<code>tol=5</code>, מלא + אודיו)': 'Test Group (<code>tol=5</code>, Full + Audio)',
    '<code>v2</code> (ייצור פעיל)': '<code>v2</code> (Active Prod)',
    '<code>v3</code> (מועמד)': '<code>v3</code> (Candidate)',
    'שורה תחתונה': 'Bottom Line',
    'סשנים ביתיים · <code>indoor_all_7</code>': 'Indoor Sessions · <code>indoor_all_7</code>',
    'מגעים · פגיעות קיר · זיווג': 'Contacts · Wall Impacts · Pairing',
    'פגיעות קיר · זיווג': 'Wall Impacts · Pairing',
    '<bdi dir="ltr">0</bdi> שינוי (אפס רגרסיה)': '<bdi dir="ltr">0</bdi> change (Zero Regression)',
    'מבחן שמור YouTube · <code>youtube_04_test</code>': 'YouTube Holdout · <code>youtube_04_test</code>',
    '<strong>מבחן עומס מסיחים (ללא GT, סף <bdi dir="ltr" class="mono">conf &gt;= 0.50</bdi>, פחות = טוב יותר):</strong> <strong>נעליים</strong> = נעל שחקן שזוהתה ככדור · <strong>כדורים כפולים</strong> = פריימים שבהם זוהו <bdi dir="ltr">2+</bdi> כדורים יחד · <strong>נקודות קבועות</strong> = זיהויים חוזרים על אותה נקודה סטטית בקיר/ברקע.': '<strong>Decoy Stress Check (No GT, <bdi dir="ltr" class="mono">conf &gt;= 0.50</bdi>, lower = better):</strong> <strong>Shoes</strong> = player shoe misdetected as ball · <strong>Double balls</strong> = frames with <bdi dir="ltr">2+</bdi> balls detected · <strong>Static points</strong> = repeated false hits fixed on wall/background.',
    'סרטון מבחן (ללא GT)': 'Test Clip (No GT)',
    'שיפור': 'Improvement',
    'מסיחי קיר וגדר': 'Wall &amp; fence decoys',
    'רוחב חדש · לא נראה באימון': 'Unseen landscape · held out of train',
    '<code>YouTube 10 · ראלי 01</code> (רוחב)': '<code>YouTube 10 · Rally 01</code> (Landscape)',
    '<code>YouTube 10 · ראלי 08</code> (רוחב)': '<code>YouTube 10 · Rally 08</code> (Landscape)',
    '<code>YouTube 10 · ראלי 14</code> (רוחב)': '<code>YouTube 10 · Rally 14</code> (Landscape)',
    'כדורים כפולים: <bdi dir="ltr" class="mono">86</bdi>': 'Double balls: <bdi dir="ltr" class="mono">86</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">164</bdi>': 'Static points: <bdi dir="ltr" class="mono">164</bdi>',
    'כדורים כפולים: <strong class="mono"><bdi dir="ltr">3</bdi></strong>': 'Double balls: <strong class="mono"><bdi dir="ltr">3</bdi></strong>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">45</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">45</bdi></strong>',
    '<span class="badge badge-ok">כפולים <bdi dir="ltr">-96.5%</bdi></span><span class="badge badge-ok">קבועות <bdi dir="ltr">-72.6%</bdi></span>': '<span class="badge badge-ok">Double <bdi dir="ltr">-96.5%</bdi></span><span class="badge badge-ok">Static <bdi dir="ltr">-72.6%</bdi></span>',
    'נעליים: <bdi dir="ltr" class="mono">114</bdi>': 'Shoes: <bdi dir="ltr" class="mono">114</bdi>',
    'כדורים כפולים: <bdi dir="ltr" class="mono">144</bdi>': 'Double balls: <bdi dir="ltr" class="mono">144</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">175</bdi>': 'Static points: <bdi dir="ltr" class="mono">175</bdi>',
    'נעליים: <strong class="mono"><bdi dir="ltr">0</bdi></strong>': 'Shoes: <strong class="mono"><bdi dir="ltr">0</bdi></strong>',
    'כדורים כפולים: <strong class="mono"><bdi dir="ltr">65</bdi></strong>': 'Double balls: <strong class="mono"><bdi dir="ltr">65</bdi></strong>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">108</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">108</bdi></strong>',
    '<span class="badge badge-ok">נעליים <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">כפולים <bdi dir="ltr">-54.9%</bdi></span>': '<span class="badge badge-ok">Shoes <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">Double <bdi dir="ltr">-54.9%</bdi></span>',
    'נעליים: <bdi dir="ltr" class="mono">148</bdi>': 'Shoes: <bdi dir="ltr" class="mono">148</bdi>',
    'כדורים כפולים: <bdi dir="ltr" class="mono">103</bdi>': 'Double balls: <bdi dir="ltr" class="mono">103</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">127</bdi>': 'Static points: <bdi dir="ltr" class="mono">127</bdi>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">22</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">22</bdi></strong>',
    '<span class="badge badge-ok">נעליים <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">כפולים <bdi dir="ltr">-97.1%</bdi></span>': '<span class="badge badge-ok">Shoes <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">Double <bdi dir="ltr">-97.1%</bdi></span>',
    'נעליים: <bdi dir="ltr" class="mono">27</bdi>': 'Shoes: <bdi dir="ltr" class="mono">27</bdi>',
    'כדורים כפולים: <bdi dir="ltr" class="mono">164</bdi>': 'Double balls: <bdi dir="ltr" class="mono">164</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">291</bdi>': 'Static points: <bdi dir="ltr" class="mono">291</bdi>',
    'כדורים כפולים: <strong class="mono"><bdi dir="ltr">5</bdi></strong>': 'Double balls: <strong class="mono"><bdi dir="ltr">5</bdi></strong>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">28</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">28</bdi></strong>',
    '<span class="badge badge-ok">נעליים <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">קבועות <bdi dir="ltr">-90.4%</bdi></span>': '<span class="badge badge-ok">Shoes <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">Static <bdi dir="ltr">-90.4%</bdi></span>',
    '<strong>מסקנות מסבב האימון <code>v3</code>:</strong> הנתונים החדשים פתרו את בעיית המסיחים בצורה דרמטית — ניקוי מוחלט של זיהויי נעליים בסרטוני רוחב שלא נראו באימון (<bdi dir="ltr" class="mono">114 / 148 / 27 → 0</bdi>) והפחתה של <bdi dir="ltr" class="mono">72%–97%</bdi> בנקודות קבועות ברקע ובכדורים כפולים, תוך שיפור בבית (<bdi dir="ltr" class="mono">+1.8% Pairs</bdi>) ואפס רגרסיה ב־<code>session07_holdout</code>. עם זאת, אימון מחדש מנקודת האפס (<code>v0</code>) כשחלק ניכר מהפריימים החדשים הם צילום רוחב <bdi dir="ltr" class="mono">1920×1080</bdi> הטה את העצירה המוקדמת לטובת ניקוי מסיחי רוחב, והוסיף <bdi dir="ltr" class="mono">+4 FP</bdi> מגעים בסרטוני האורך של YouTube (בעיקר <code>youtube_01b</code>), שגררו ירידת זיווג ב־<code>youtube_all_4</code>.': '<strong>Conclusions from <code>v3</code> Training:</strong> The new hard frames solved decoy interference dramatically—wiping out shoe false positives in unseen landscape clips (<bdi dir="ltr" class="mono">114 / 148 / 27 → 0</bdi>) and cutting static wall/background points and double balls by <bdi dir="ltr" class="mono">72%–97%</bdi>, while improving indoor pairing (<bdi dir="ltr" class="mono">+1.8%</bdi>) with zero regression on <code>session07_holdout</code>. However, retraining from scratch (<code>v0</code>) with a large share of <bdi dir="ltr" class="mono">1920×1080</bdi> landscape frames skewed early stopping toward landscape/decoy suppression and introduced <bdi dir="ltr" class="mono">+4 FP</bdi> contacts in portrait YouTube clips (mainly <code>youtube_01b</code>), pulling down <code>youtube_all_4</code> pairing.',
    '<strong>השורה התחתונה (<code>REVIEW / NO-GO</code>):</strong> שער אפס־הרגרסיה עצר קידום מיידי — <strong><code>v2</code> נשאר מודל הייצור הפעיל</strong> עד לשחזור דיוק סרטוני האורך ב־YouTube.': '<strong>Bottom Line (<code>REVIEW / NO-GO</code>):</strong> The Zero-Regression Gate halted immediate promotion — <strong><code>v2</code> remains active in production</strong> until portrait YouTube contact precision is restored.',
    '<strong>תוכנית ההמשך (אפשרויות 2 + 1):</strong> אבחון ללא <bdi dir="ltr">GPU</bdi> של <code>youtube_01b</code> (<span class="mono">+3 FP</span>) ובדיקת סף ביטחון (<span class="mono">0.55/0.60</span>) על מטמון <code>v3</code>, ולאחר מכן אימון המשך עדין <code>v3b</code> ישירות ממשקלי <strong><code>v2</code></strong> (<code>lr=2e-5</code>) לשילוב שני היתרונות.': '<strong>Continuation Plan (Options 2 + 1):</strong> Zero-GPU root-cause check of <code>youtube_01b</code> (<span class="mono">+3 FP</span>) plus a confidence threshold sweep (<span class="mono">0.55/0.60</span>) on cached <code>v3</code> outputs, followed by a gentle <code>v3b</code> fine-tune directly from <strong><code>v2</code></strong> weights (<code>lr=2e-5</code>) to combine both gains.',
    // ===== PHASE A & STAGE 33 (Running-Median Ball-Size Gate 2.2x on v2) =====
    'שלושת צירי החזון שהוגדרו בתחילת המחקר הוטמעו ונמדדו במלואם בשלבים <span class="mono">28–33</span> (היתוך אודיו, מעקב <code>ByteTrack</code> לקיר קרוב, שער גודל כדור חציוני רץ, תשתית <code>ONNX / TensorRT FP16</code> ומאמן מבוסס רצפים). בכל כרטיסייה מוצג מה שכבר עובד היום לצד צעד ההמשך הטבעי הבא.': 'All three vision pillars defined at the start of the research were shipped and measured across Stages <span class="mono">28–33</span> (audio fusion, near-wall <code>ByteTrack</code>, running-median ball-size gate, <code>ONNX / TensorRT FP16</code> infrastructure, and sequence-based coaching). Each card shows what runs in production today alongside the natural next step.',
    'Phase A · ✓ הוטמע בשלבים 28, 32 ו־33': 'Phase A · ✓ Shipped in Stages 28, 32 &amp; 33',
    'היתוך אודיו, <code>ByteTrack</code> ושער גודל כדור': 'Audio Fusion, <code>ByteTrack</code> &amp; Ball-Size Gate',
    'שחזור פגיעות קיר מאותות קול (<code>v3-E7</code>) הקפיץ את YouTube ל־<span class="mono">84.4% F1</span> בקיר ו־<span class="mono">79.3% F1</span> בזיווג, שכבת <code>ByteTrack-2Stage (Raw)</code> לקירות קרובים (<code>coverage &gt;= 0.42</code>) העלתה את הבית ל־<span class="mono">63.1%</span> זיווג ו־<span class="mono">93.3%</span> ב־<code>session07</code>, ושער גודל הכדור החציוני הרץ (<span class="mono">2.2×</span> על <code>conf &gt;= 0.50</code>) צמצם ב־<span class="mono">63.0%</span> זיהויי נעליים על גבי <code>v2</code> עם <span class="mono">0</span> רגרסיה ב־GT. <strong>המשך:</strong> בחינת שילוב <code>Depth Anything 3 (DA3)</code> לאומדן עומק מונוקולרי — להחלפת הזנת מרחק הקיר הידנית, שיפור הפרדת פגיעת קיר מרצפה ושדרוג אומדן מהירות הכדור בתלת־ממד (תחת שער אפס־רגרסיה ותקציב השהיית קצה).': 'Audio wall recovery (<code>v3-E7</code>) boosted YouTube walls to <span class="mono">84.4% F1</span> and pairing to <span class="mono">79.3% F1</span>; near-wall <code>ByteTrack-2Stage (Raw)</code> (<code>coverage &gt;= 0.42</code>) raised indoor pairing to <span class="mono">63.1%</span> and <code>session07</code> to <span class="mono">93.3%</span>; and the running-median ball-size gate (<span class="mono">2.2×</span> on <code>conf &gt;= 0.50</code>) cut shoe false positives by <span class="mono">63.0%</span> over <code>v2</code> with <span class="mono">0</span> GT regression. <strong>Next:</strong> evaluate integrating <code>Depth Anything 3 (DA3)</code> for monocular depth estimation—to replace manual wall-distance input, sharpen wall-vs-floor impact separation, and upgrade 3D ball-speed estimation (under the zero-regression gate and edge latency budget).',
    'שלב 33': 'Stage 33',
    'הטמעת שער גודל כדור חציוני רץ (<span class="mono">2.2×</span> על <span class="mono">conf &gt;= 0.50</span>) על גבי <code>v2</code>': 'Running-Median Ball-Size Gate (<span class="mono">2.2×</span> on <span class="mono">conf &gt;= 0.50</span>) on <code>v2</code>',
    '<strong>למה השער הוטמע ומה רצינו לפתור?</strong> בסרטוני מגרש רחבים ובצילום מזוויות חדשות (כגון <code>YouTube 10</code>), מודל <code>v2</code> מסווג לעיתים נעליים או עצמים גדולים בביטחון גבוה (<span class="mono">&gt;= 0.50</span>) ככדור, מה שיוצר התראות כדור כפולות ומסיחי מסלול - בעוד שמודלי האימון החלופיים פגעו בזיהוי כדורי הקיר הרחוקים בסרטוני YouTube. כדי לפתור את מסיחי הנעליים והעצמים הגדולים ישירות בזמן אמת (גם בהעלאת וידאו וגם במצלמה חיה) מבלי לפגוע בדיוק הקיים ובלי לאמן מחדש, הוטמע פילטר סטרימינג סיבתי (<code>BallSizeGateFilter</code> ב־<code>ball_size_gate.py</code>, <code>config.py</code>, <code>pipeline.py</code> ו־<code>live_session.py</code>). הפילטר מחשב חציון רץ של הצד הקטן בתיבת הכדור (<code>min(width, height)</code>, החסין למריחה חד־ממדית של תנועה מהירה) מתוך זיהויי <span class="mono">&gt;= 0.50</span> לאחר כיול של <span class="mono">15</span> דגימות (חלון של עד <span class="mono">250</span> דגימות), ודוחה כל זיהוי <span class="mono">&gt;= 0.50</span> שחורג מ־<span class="mono">2.2×</span> החציון הרץ מבלי לזהם את ההיסטוריה ומבלי לחסום את טווח <span class="mono">0.15–0.49</span> של שכבת <code>ByteTrack</code>.': '<strong>Why this gate was integrated &amp; what it solved:</strong> In wide-court and unseen-angle clips (such as <code>YouTube 10</code>), <code>v2</code> sometimes misclassifies shoes or large objects as balls at <span class="mono">&gt;= 0.50</span> confidence, causing duplicate-ball alerts and trajectory distractions—while alternative retrained weights regressed distant wall recall on portrait YouTube clips. To eliminate oversized decoy detections in real time (across both uploaded video and live camera streams) with zero event-accuracy regression and zero retraining, we deployed a causal streaming filter (<code>BallSizeGateFilter</code> in <code>ball_size_gate.py</code>, <code>config.py</code>, <code>pipeline.py</code>, and <code>live_session.py</code>). After a <span class="mono">15</span>-sample warmup (sliding window up to <span class="mono">250</span>), it tracks the running median of minor box side (<code>min(width, height)</code>, invariant to 1D motion-blur elongation) on <span class="mono">&gt;= 0.50</span> detections and rejects any <span class="mono">&gt;= 0.50</span> ball exceeding <span class="mono">2.2×</span> the running median without polluting history or blocking <code>ByteTrack</code> <span class="mono">0.15–0.49</span> candidates.',
    '<strong>תוצאות (אימות מלא על גבי <code>v2</code>):</strong> נשמר <strong class="mono">0.0%</strong> רגרסיה בכל <span class="mono">11</span> סרטוני ה־GT (אודיו + ויזואלי, <code>all_11</code>: <span class="mono">C 74.6% · W 80.2% · P 68.6%</span>) ובכל המבחנים השמורים; במבחן המסיחים (<code>YouTube 10</code>) זיהויי נעליים צנחו ב־<strong class="mono">63.0%</strong> (<span class="mono">289 → 107</span>: <span class="mono">114→25</span>, <span class="mono">148→77</span>, <span class="mono">27→5</span>) ופריימי כדורים כפולים ירדו ב־<strong class="mono">33.6%</strong> (<span class="mono">411 → 273</span>).': '<strong>Results (Full Verification on <code>v2</code>):</strong> <strong class="mono">0.0%</strong> regression across all <span class="mono">11</span> GT videos (full + audio and visual-only, <code>all_11</code>: <span class="mono">C 74.6% · W 80.2% · P 68.6%</span>) and all held-out clips; on the decoy stress clips (<code>YouTube 10</code>), shoe false positives dropped by <strong class="mono">63.0%</strong> (<span class="mono">289 → 107</span>: <span class="mono">114→25</span>, <span class="mono">148→77</span>, <span class="mono">27→5</span>) and multi-ball frames fell by <strong class="mono">33.6%</strong> (<span class="mono">411 → 273</span>).',
    '<strong>מסקנות וגבול:</strong> אילוץ גאומטרי פשוט בזמן ריצה פותר חלק משמעותי מזיהויי השווא של עצמים גדולים על גבי <code>v2</code> בעלות זניחה וללא פגיעה בריקול; <strong><code>v2</code> + <code>BallSizeGateFilter</code> פעיל כעת בייצור</strong>, בעוד מסיחים סטטיים קטנים הדומים בגודלם לכדור (<span class="mono">~16–18px</span>) אינם מסוננים על ידי שער גודל.': '<strong>Conclusions &amp; Boundary:</strong> A simple causal size constraint removes most oversized decoy detections on <code>v2</code> at negligible cost and zero recall loss; <strong><code>v2</code> + <code>BallSizeGateFilter</code> is now active in production</strong>, while small ball-sized static background decoys (<span class="mono">~16–18px</span>) remain unaffected by size gating.',
    'אפליקציית אימון עובדת מקצה לקצה': 'End-to-End Working Training App',
    'המנוע מחובר לשרת FastAPI עם הזרמת SSE ואשף 4 שלבים: העלאה מדורגת ב־4 MiB chunks (<code>ProgressiveVideoReader</code>), כיול קיר ב־4 פינות, וניתוח במעבר אחד. נגן <code>&lt;canvas&gt;</code> מסונכרן מאפשר צפייה בתוצאות לפני השלמת הכנת MP4, כאשר סרטון המקור נתמך בדפדפן.': 'Engine wired to FastAPI with SSE streaming and a 4-step wizard: 4 MiB chunked upload (<code>ProgressiveVideoReader</code>), 4-corner wall calibration, and single-pass analysis. A synced <code>&lt;canvas&gt;</code> player previews results before MP4 rendering finishes when the browser supports the source codec.',
    '569/569 פריימים': '569/569 frames',
    'פגיעות קיר מזוהות בדיוק מלא (0 FP)': 'Wall Impacts Detected with Full Precision (0 FP)',
    'ב־6 סרטוני החדר המקוריים, כלל בלימת הכבידה (<code>Δvy ≤ -4.0 px/fr</code>) וסינון הרצפה (<code>v ≤ 0.85</code>) תפסו 41 מתוך 65 פגיעות בלי אף התראת שווא. תוספת Onset Snap מוגן (<code>0.60</code>) שיפרה את דיוק התזמון ב־Train+Val מ־30/37 ל־32/37 (שגיאת MAE ירדה מ־<span class="mono">0.216</span> ל־<span class="mono">0.162</span> פריימים).': 'Across the 6 original indoor-room videos, the gravity-impulse rule (<code>Δvy ≤ -4.0 px/fr</code>) and floor filtering (<code>v ≤ 0.85</code>) captured 41 of 65 impacts with 0 false positives. Guarded Onset Snap (<code>0.60</code>) improved Train+Val timing from 30/37 to 32/37 (MAE dropped from <span class="mono">0.216</span> to <span class="mono">0.162</span> frames).',
    'החמצות קורות בקלט, לא באלגוריתם': 'Misses Happen in Input Perception, Not Rules',
    'כל שלוש פגיעות הקיר שפוספסו ב-<code>session05</code> (פריימים 11, 262 ו-344) קרו בגלל 0 זיהויי כדור ב-RF-DETR. משחק בספים לא יתקן זאת - מסקנה שהובילה להרחבת הדאטהסט לסביבות חדשות ופריימים מטושטשים בפרק 08.': 'All three missed wall impacts in <code>session05</code> (frames 11, 262, and 344) happened due to 0 RF-DETR ball detections. Threshold tweaking cannot fix missing inputs-a finding that motivated expanding the dataset with blurred frames and new environments in Chapter 08.',
    'כיסוי 40.8%-78.0%': '40.8%-78.0% coverage',
    'ויתרנו על Kalman בזיהוי אירועים': 'Dropped Kalman for Event Detection',
    'המסנן העלה את זמינות מיקום הכדור ל-60.8% ב-05, אבל שגיאת המיקום שלו קפצה ל-20.8-595.4px (מול 4.0-6.3px ב-RF-DETR) וההחלקה מחקה פגיעות חדות. כל האירועים רצים על תצפיות RF-DETR.': 'The filter raised ball availability to 60.8% in 05, but localization error jumped to 20.8-595.4px (vs. 4.0-6.3px in RF-DETR) and smoothing erased sharp impacts. All events run on RF-DETR detections.',
    'אין דליפת מידע בין האימון למבחן': 'Zero Data Leakage Between Train & Test',
    'פיצלנו את הדאטה לפי סשן שלם, תייגנו ידנית בלי לראות את פלט המודל, הכרענו ידנית על פריים 613 כרצפה, ושמרנו את <code>session05</code> נעול עד להקפאת הספים.': 'We split by whole session, labeled blindly without seeing model outputs, adjudicated frame 613 manually as floor, and kept <code>session05</code> sealed until all thresholds were frozen.',
    '0 כוונון על Test': '0 Tuning on Test',
    '⚠ איפה המספרים נעצרים (שלב החדר)': '⚠ Where the Numbers Stop (Room Phase)',
    '<strong>כיסוי כדור (48.9% ב-05) אינו Recall:</strong> אין תיוג תיבות (GT BBoxes) לכל פריים בווידאו, ולכן פריים בלי זיהוי לא מעיד בהכרח על החמצה.': '<strong>Ball coverage (48.9% in 05) is not Recall:</strong> per-frame GT bounding boxes do not exist, so a frame without detection is not necessarily a miss.',
    '<strong>מהירות המעוף היא הערכה ממוצעת:</strong> מחושבת ממרחק קבוע שהמשתמש מזין (לדוגמה <span class="mono">2.0 m</span> בסשני החדר) חלקי זמן הטיסה. זו לא מדידת עומק ולא מהירות רגעית.': '<strong>Flight speed is an average estimate:</strong> computed from user-entered wall distance (e.g., <span class="mono">2.0 m</span> in the room sessions) divided by flight time-neither a depth measurement nor instantaneous speed.',
    '<strong>מנח הגוף הוא 2D בלבד:</strong> שש זוויות המפרקים ב-MediaPipe Pose טרם תוקפו ביומכנית ומשמשות רק כעזר לסיווג ולציון אמינות.': '<strong>Body pose is 2D only:</strong> the six MediaPipe Pose joint angles are not biomechanically validated and serve only as classification and confidence aids.',
    '<strong>תנאי מעבדה מבוקרים:</strong> המחקר נבחן על 6 סרטוני פנים בעיבוד Batch לאחר העלאה, ולא בסטרימינג חי במגרש פתוח.': '<strong>Controlled indoor conditions:</strong> evaluated on 6 indoor videos processed post-upload, not live outdoor court streaming.',
    'מפל התפשטות השגיאות בין שכבות המערכת': 'Error Propagation Cascade Across System Layers',
    'במערכת רב־שכבתית, זמינות נמוכה בשכבת התפיסה מצמצמת את מספר האירועים שיכולים לשרוד עד לזיווג, לסיווג ולהמלצה- גם כאשר כל שלב בהמשך פועל באופן שמרני.': 'In a multi-layer pipeline, low availability in perception shrinks the number of events surviving to pairing, classification, and coaching cues-even when downstream stages are conservative.',
    'תפיסה ← תובנות אימון': 'Perception → Coaching Cues',
    'תפיסה וזיהוי<br>RF-DETR': 'Perception &amp; Detection<br>RF-DETR',
    'כיסוי כדור בווידאו<br><span class="mono">40.8%-78.0%</span>': 'Video Ball Coverage<br><span class="mono">40.8%-78.0%</span>',
    'טשטוש תנועה מוריד ביטחון מתחת ל־<span class="mono">0.50</span>': 'Motion blur drops confidence below <span class="mono">0.50</span>',
    'הסתרת מחבט וכדור בגב יד (BH)': 'Racket/ball occlusion on Backhand (BH)',
    'כדור רזרבי ברקע עלול לגנוב <span class="mono">max(conf)</span>': 'Spare background ball can steal <span class="mono">max(conf)</span>',
    '70 מגעי אמת<br>65 פגיעות קיר': '70 GT Contacts<br>65 GT Wall Impacts',
    'זיהוי אירועים<br>מגע וקיר': 'Event Detection<br>Contact &amp; Wall',
    'מגעים <span class="mono">R: 58.6%</span><br>קיר <span class="mono">R: 63.1%</span>': 'Contacts <span class="mono">R: 58.6%</span><br>Wall <span class="mono">R: 63.1%</span>',
    'דורש 3 דגימות כדור+מחבט סמוכות': 'Requires 3 nearby ball+racket samples',
    'חפיפת הכנה עלולה לגנוב שיא ב־NMS': 'Prep overlap can steal the NMS peak',
    'בקיר <span class="mono">v≤0.85</span> שומר על <span class="mono">100% P (0 FP)</span>': 'Wall <span class="mono">v≤0.85</span> preserves <span class="mono">100% P (0 FP)</span>',
    '41/70 מגעים<br>41/65 פגיעות קיר': '41/70 Contacts<br>41/65 Wall Impacts',
    'זיווג דו־צדדי<br>חבטה-קיר': 'Two-Sided Pairing<br>Stroke–Wall',
    'שרידות משותפת<br><span class="mono">43.1% (28/65)</span>': 'Joint Survival<br><span class="mono">43.1% (28/65)</span>',
    'מכפלת שרידות שתי השכבות': 'Product of both layers\' survival',
    'חוסם רצפה מונע זיווגי שווא': 'Floor gate blocks false pairings',
    '28 זוגות נכונים<br><span class="mono">84.8% P (±5)</span>': '28 Valid Pairs<br><span class="mono">84.8% P (±5)</span>',
    'מהירות וסיווג<br>צד חבטה': 'Speed &amp; Stroke<br>Side Classification',
    'כף יד: <span class="mono">22/22</span><br>גב יד: <span class="mono">0/16</span>': 'Forehand: <span class="mono">22/22</span><br>Backhand: <span class="mono">0/16</span>',
    'סטיית <span class="mono">±3</span> פריימים ← <span class="mono">±22%</span> בקמ״ש': '<span class="mono">±3</span> frame shift → <span class="mono">±22%</span> km/h',
    'הזנת יד שגויה הופכת את הסיווג': 'Wrong handedness flips classification',
    '<span class="mono">|dx|&lt;0.15</span> או <span class="mono">vis&lt;0.65</span> ← <code>unknown</code>': '<span class="mono">|dx|&lt;0.15</span> or <span class="mono">vis&lt;0.65</span> → <code>unknown</code>',
    'מנגנון Abstain<br>מגן על הדיוק': 'Abstain Guard<br>Protects Precision',
    'תובנות אימון<br>Coaching Cues': 'Coaching Insights<br>Coaching Cues',
    'עד 4 דגשים<br>שמרניים בלבד': 'Up to 4 Conservative<br>Cues Only',
    'דורש <span class="mono">N≥3</span> מפרקים תקפים': 'Requires <span class="mono">N≥3</span> valid joints',
    'החמצת מגעים מטה את מדד הקצב': 'Missed contacts skew rhythm metric',
    'היעדר גב יד יוצר הטיה לכף יד': 'Missing backhands skew toward forehand',
    'ברירת מחדל בטוחה:<br>דגשים כלליים': 'Safe Fallback:<br>General Cues',
    '<strong>מעדיפים זיהוי מדויק:</strong> כשאין מספיק מידע כדי להתאים אירוע בביטחון, המערכת מסמנת אותו כלא משויך (<span class="mono">unpaired</span>) או כלא ידוע (<span class="mono">unknown</span>), ולא קובעת תוצאה על סמך ניחוש. כך עשויים להישאר אירועים שלא זוהו, אך מצמצמים את הסיכון לזיהויים שגויים.': '<strong>Precision over guessing:</strong> when evidence is insufficient to match an event confidently, the system marks it <span class="mono">unpaired</span> or <span class="mono">unknown</span> instead of guessing-leaving some events undetected while minimizing false claims.',
    '08 · סבב אימון נוסף': '08 · Additional Training Round',
    'הרחבת גלאי RF-DETR לסביבות חדשות באמצעות סרטוני YouTube': 'Extending RF-DETR to New Environments with YouTube Videos',
    'מענה לצוואר הבקבוק מהחדר המקורי: הוספת סביבות ושחקנים מגוונים, אימון מקומי והערכה מבוקרת ב־4 צירי בדיקה (עצמים ואירועים בסביבה חדשה, ביקורת Ablation ומבחני Holdout).': 'Addressing the original indoor-room bottleneck: diverse scenes and players, local fine-tuning, and controlled 4-axis evaluation (unseen-scene objects & events, Ablation, and Holdout).',
    'שלב 22 · תוצאות מעודכנות · 28.11.2026': 'Stage 22 · Updated Results · 28.11.2026',
    'תהליך תיוג, כיולי קיר ופרוטוקול הנתונים (YouTube 01-04 ו־session07)': 'Labeling, Wall Calibrations & Data Protocol (YouTube 01-04 & session07)',
    '01 · קליטה, חלוקה וכיול': '01 · Ingestion, Split & Calibration',
    '4 סרטוני YouTube (עד 20 שנ׳)': '4 YouTube Videos (up to 20 s)',
    'חלוקה לפי סרטון שלם: <code>01, 02</code> לאימון (<span class="mono">38</span> תמ׳), <code>03</code> לאימות (<span class="mono">10</span>), ו־<code>04</code> נעול למבחן (<span class="mono">13</span> תמ׳ + <span class="mono">6</span> זוגות אירועים).': 'Split by whole video: <code>01, 02</code> Train (<span class="mono">38</span> imgs), <code>03</code> Val (<span class="mono">10</span>), and <code>04</code> sealed Test (<span class="mono">13</span> imgs + <span class="mono">6</span> event pairs).',
    '02 · מערך משולב וביקורת': '02 · Combined Dataset & Audit',
    '149 אימון · 48 אימות (COCO)': '149 Train · 48 Val (COCO)',
    'איחוד <span class="mono">111</span> תמונות מקור עם <span class="mono">38</span> מ־YouTube. הוחרגו: <code>session04</code>, <code>session05</code>, <code>session07</code> ו־<code>YouTube 04</code>.': 'Merged <span class="mono">111</span> original images with <span class="mono">38</span> YouTube frames. Excluded: <code>session04</code>, <code>session05</code>, <code>session07</code>, and <code>YouTube 04</code>.',
    '03 · אימון מקומי ו־Ablation': '03 · Local Training & Ablation',
    'התאמת מזהי מחלקות (<span class="mono">1-3</span> ← <span class="mono">0-2</span>) ואימון ב־2 זרועות מבוקרות (<span class="mono">111</span> מקור מול <span class="mono">111+38</span>, <span class="mono">seed=42</span>).': 'Remapped class IDs (<span class="mono">1-3</span> → <span class="mono">0-2</span>) and trained 2 controlled arms (<span class="mono">111</span> original vs. <span class="mono">111+38</span>, <span class="mono">seed=42</span>).',
    '04 · הערכה ב־4 צירים': '04 · 4-Axis Evaluation',
    'סביבה חדשה מול החדר המקורי': 'Unseen Scene vs. Original Room',
    '(1) עצמים ואירועים ב־<code>YouTube 04</code>, (2) ביקורת ב־<code>session05</code>, (3) Holdout ב־<code>session07</code>, (4) סשני פיתוח (<span class="mono">Kalman</span>).': '(1) Objects &amp; events on <code>YouTube 04</code>, (2) Ablation on <code>session05</code>, (3) Holdout on <code>session07</code>, (4) Dev sessions (<span class="mono">Kalman</span>).',
    'אימון 01 · מופרד ל־2 מקטעי כיול': 'Train 01 · Split into 2 Calibration Segments',
    'קוצר ל־1,035 פריימים (לפני תרגיל Volleys). מעבר בפריים 543 מפריד בין שני מקטעים עם כיול קיר נפרד לכל מקטע ו־<span class="mono">6+6</span> זוגות אירועים מתויגים.': 'Trimmed to 1,035 frames (before volleys). A cut at frame 543 separates two segments, each with its own wall calibration and <span class="mono">6+6</span> labeled event pairs.',
    'אימון 02 · תיקון פריים 390 וכיול רחב': 'Train 02 · Frame 390 Fix & Wide Calibration',
    'אושר כיול קיר רחב קבוע (<code>fixed_wide</code>) ותויגו במעבר שני <span class="mono">11</span> מגעי מחבט ו־<span class="mono">11</span> פגיעות קיר (מגע אחד לא ודאי).': 'Approved fixed wide wall calibration (<code>fixed_wide</code>) and second-pass labeled <span class="mono">11</span> contacts and <span class="mono">11</span> wall impacts (1 contact uncertain).',
    'אימות 03 · סביבת פנים נפרדת': 'Validation 03 · Separate Indoor Scene',
    'תויגו במעבר שני <span class="mono">5</span> מגעי מחבט ו־<span class="mono">4</span> פגיעות קיר ודאיות (החבטה האחרונה בפריים 274 מסתיימת לפני פגיעת הקיר).': 'Second-pass labeled <span class="mono">5</span> contacts and <span class="mono">4</span> high-certainty wall impacts (final stroke at frame 274 ends before wall hit).',
    '<strong>מסמכי תיעוד מלאים ב־<code>docs/</code>:</strong> <a href="../../docs/YOUTUBE_DATA_READINESS_2026-11-27.md">מוכנות נתוני YouTube</a> · <a href="../../docs/YOUTUBE_TRAINING_PREPARATION.md">הכנה והנחיות תיוג</a> · <a href="../../docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md">מבחן עצמים YouTube 04</a> · <a href="../../docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md">אירועי YouTube 04</a> · <a href="../../docs/SESSION_EVENT_COMPARISON_2026-11-27.md">השוואת אירועים לפי סשן</a> · <a href="../../docs/SESSION05_NEW_MODEL_EVALUATION_2026-11-27.md">בדיקת session05 עם המודל החדש</a> · <a href="../../docs/SESSION05_YOUTUBE_ABLATION_2026-11-28.md">ניסוי ביקורת session05</a> · <a href="../../docs/SESSION07_HOLDOUT_COMPARISON_2026-11-28.md">מבחן Holdout session07</a>': '<strong>Full documentation in <code>docs/</code>:</strong> <a href="../../docs/YOUTUBE_DATA_READINESS_2026-11-27.md">YouTube Data Readiness</a> · <a href="../../docs/YOUTUBE_TRAINING_PREPARATION.md">Prep &amp; Labeling Guide</a> · <a href="../../docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md">YouTube 04 Object Test</a> · <a href="../../docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md">YouTube 04 Events</a> · <a href="../../docs/SESSION_EVENT_COMPARISON_2026-11-27.md">Per-Session Events</a> · <a href="../../docs/SESSION05_NEW_MODEL_EVALUATION_2026-11-27.md">session05 New Model Eval</a> · <a href="../../docs/SESSION05_YOUTUBE_ABLATION_2026-11-28.md">session05 Ablation</a> · <a href="../../docs/SESSION07_HOLDOUT_COMPARISON_2026-11-28.md">session07 Holdout</a>',
    '<span>זיהוי עצמים · YouTube 04</span><span class="badge badge-ok">+51.1 נק׳ כדור</span>': '<span>Object Detection · YouTube 04</span><span class="badge badge-ok">+51.1 pts Ball</span>',
    '<span class="mono">AP@50</span> כדור · <span class="mono">mAP@50</span> כללי <span class="mono">58.9%</span> ← <span class="mono">79.0%</span> · אימות (<span class="mono">48</span>): <span class="mono">96.4%</span> ← <span class="mono">98.4%</span>.': 'Ball <span class="mono">AP@50</span> · Overall <span class="mono">mAP@50</span> <span class="mono">58.9%</span> → <span class="mono">79.0%</span> · Val (<span class="mono">48</span>): <span class="mono">96.4%</span> → <span class="mono">98.4%</span>.',
    '<span>אירועים · YouTube 04</span><span class="badge badge-info">מגעים +47.7 נק׳ · קיר 0/6</span>': '<span>Events · YouTube 04</span><span class="badge badge-info">Contacts +47.7 pts · Wall 0/6</span>',
    '<span class="mono">F1</span> מגעי מחבט (<span class="mono">1/6</span> ← <span class="mono">4/6</span>) · קיר וזיווג <span class="mono">0/6</span> בשני המודלים (קיר רחוק <span class="mono">7.8%</span> מהפריים).': 'Contact <span class="mono">F1</span> (<span class="mono">1/6</span> → <span class="mono">4/6</span>) · Wall &amp; pairing <span class="mono">0/6</span> in both models (distant wall <span class="mono">7.8%</span> of frame).',
    '<span>רגרסיה וביקורת · session05</span><span class="badge badge-warn">0 FP · מגע 1−</span>': '<span>Regression &amp; Ablation · session05</span><span class="badge badge-warn">0 FP · -1 Contact</span>',
    '<span class="mono">F1</span> קיר וזיווג ב־<span class="mono">±5</span> (<span class="mono">4/0/3</span> זהה בביקורת <span class="mono">111</span> מול <span class="mono">149</span>) · מגעים: <span class="mono">75.0%</span> ← <span class="mono">66.7%</span> (<span class="mono">5/9</span>).': 'Wall &amp; pairing <span class="mono">F1</span> at <span class="mono">±5</span> (identical <span class="mono">4/0/3</span> in <span class="mono">111</span> vs. <span class="mono">149</span>) · Contacts: <span class="mono">75.0%</span> → <span class="mono">66.7%</span> (<span class="mono">5/9</span>).',
    '<span>מבחן Holdout · session07</span><span class="badge badge-warn">0 FP בקיר · מגע 1−</span>': '<span>Holdout Test · session07</span><span class="badge badge-warn">0 Wall FP · -1 Contact</span>',
    '<span class="mono">F1</span> קיר (<span class="mono">6/0/2</span>) וזיווג (<span class="mono">5/1/3</span>, <span class="mono">71.4%</span>) זהים בשתי זרועות הביקורת · מגעים: <span class="mono">73.7%</span> ← <span class="mono">66.7%</span>.': 'Wall <span class="mono">F1</span> (<span class="mono">6/0/2</span>) &amp; pairing (<span class="mono">5/1/3</span>, <span class="mono">71.4%</span>) identical across arms · Contacts: <span class="mono">73.7%</span> → <span class="mono">66.7%</span>.',
    '1. סביבה חדשה: YouTube 04 ואימות (עצמים + אירועים)': '1. New Scene: YouTube 04 & Val (Objects + Events)',
    '2. החדר המקורי: session05 ו־session07 (ביקורת Ablation ורגרסיה)': '2. Original Room: session05 & session07 (Ablation & Regression)',
    '3. סשני פיתוח (01, 02, 06, 03)': '3. Dev Sessions (01, 02, 06, 03)',
    'מבחן זיהוי עצמים · YouTube 04 (13 פריימים)': 'Object Detection Test · YouTube 04 (13 Frames)',
    'סרטון שמור לאחר הקפאה': 'Held-out post-freeze video',
    'מחלקה': 'Class',
    'תיבות אמת': 'GT Boxes',
    'מודל קודם': 'Previous Model',
    'מודל חדש': 'New Model',
    'שינוי': 'Delta',
    '<strong>כדור</strong> <code>tennis_ball</code>': '<strong>Ball</strong> <code>tennis_ball</code>',
    '<span class="badge badge-ok" dir="ltr">+51.1 נק׳</span>': '<span class="badge badge-ok" dir="ltr">+51.1 pts</span>',
    'מחבט <code>tennis_racket</code>': 'Racket <code>tennis_racket</code>',
    '<span class="badge badge-info" dir="ltr">+9.1 נק׳</span>': '<span class="badge badge-info" dir="ltr">+9.1 pts</span>',
    'שחקן <code>player</code>': 'Player <code>player</code>',
    'ממוצע mAP@50': 'Mean mAP@50',
    '38 תיבות': '38 boxes',
    '+20.1 נק׳ אחוז': '+20.1 percentage pts',
    'מבחן אירועים · YouTube 04 (381 פריימים · Raw)': 'Event Test · YouTube 04 (381 Frames · Raw)',
    'TP / FP / FN ב־±3 וגם ±5': 'TP / FP / FN at ±3 and ±5',
    'שכבת אירוע': 'Event Layer',
    '<strong>מגעי מחבט</strong>': '<strong>Racket Contacts</strong>',
    'פגיעות קיר': 'Wall Impacts',
    'זיווג מגע–קיר': 'Contact–Wall Pairing',
    '<strong>אבחון YouTube 04 (כיול 4.5 מ׳, שטח קיר ~7.8% מהפריים):</strong> זיהוי המגעים קפץ מ־<span class="mono">1/6</span> ל־<span class="mono">4/6</span>, אך סביב 4 מ־6 פגיעות הקיר (<span class="mono">94, 249, 292, 342</span>) לא זוהה כדור בחלון <span class="mono">±3</span> (כשאין תחזיות קיר, Precision אינו מוגדר). <a href="../../docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md">מבחן עצמים ↗</a> · <a href="../../docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md">מבחן אירועים ↗</a>': '<strong>YouTube 04 Diagnosis (4.5 m calibration, wall ROI ~7.8% of frame):</strong> contact detection jumped from <span class="mono">1/6</span> to <span class="mono">4/6</span>, but around 4 of 6 wall impacts (<span class="mono">94, 249, 292, 342</span>) no ball was detected in the <span class="mono">±3</span> window (Precision undefined with 0 predictions). <a href="../../docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md">Object Test ↗</a> · <a href="../../docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md">Event Test ↗</a>',
    'קבוצת האימות ומערך האימון · mAP@50 לפי סשן': 'Validation Set & Training Split · mAP@50 by Session',
    '149 אימון · 48 אימות': '149 Train · 48 Val',
    'סשן / קבוצה': 'Session / Split',
    'תמונות': 'Images',
    'אימות חדש': 'New Val',
    '<span class="badge badge-ok" dir="ltr">+7.8 נק׳</span>': '<span class="badge badge-ok" dir="ltr">+7.8 pts</span>',
    'session03 המקורי': 'Original session03',
    'אימות מקורי': 'Original Val',
    '1.0− נק׳': '-1.0 pt',
    '<strong>אימות משולב</strong>': '<strong>Combined Val</strong>',
    'שני הסשנים': 'Both sessions',
    '<span class="badge badge-ok" dir="ltr">+2.0 נק׳</span>': '<span class="badge badge-ok" dir="ltr">+2.0 pts</span>',
    'אימון משולב': 'Combined Train',
    'סט אימון': 'Train set',
    '<strong>פילוח מחלקות במודל החדש על 48 תמונות האימות:</strong> שחקן <span class="mono">99.9%</span> (<span class="mono">47</span> תיבות), מחבט <span class="mono">99.6%</span> (<span class="mono">43</span>), כדור <span class="mono">95.7%</span> (<span class="mono">35</span>). קבוצת האימות שימשה לבחירת ה־checkpoint ואינה מבחן בלתי־תלוי.': '<strong>Per-class breakdown on 48 validation images (new model):</strong> player <span class="mono">99.9%</span> (<span class="mono">47</span> boxes), racket <span class="mono">99.6%</span> (<span class="mono">43</span>), ball <span class="mono">95.7%</span> (<span class="mono">35</span>). Val set was used for checkpoint selection and is not an independent test.',
    'ניסוי ביקורת (Ablation) · session05 (569 פריימים)': 'Controlled Ablation · session05 (569 Frames)',
    'ערכי <span class="mono">TP / FP / FN</span> · שתי זרועות מאותם משקלי התחלה ו־<span class="mono">seed=42</span>': '<span class="mono">TP / FP / FN</span> · Two arms from identical init weights &amp; <span class="mono">seed=42</span>',
    'דוח הביקורת ↗': 'Ablation Report ↗',
    'אירוע וטולרנס': 'Event & Tolerance',
    'מקור בלבד (111)': 'Original Only (111)',
    'מקור + YouTube (149)': 'Original + YouTube (149)',
    'מגעי מחבט (<span class="mono">±5</span>)': 'Racket Contacts (<span class="mono">±5</span>)',
    'מגעי מחבט (<span class="mono">±3</span>)': 'Racket Contacts (<span class="mono">±3</span>)',
    '<strong>פגיעת קיר (<span class="mono">±3 / ±5</span>)</strong>': '<strong>Wall Impact (<span class="mono">±3 / ±5</span>)</strong>',
    'זיווג מגע–קיר (<span class="mono">±5</span>)': 'Contact–Wall Pairing (<span class="mono">±5</span>)',
    'זיווג מגע–קיר (<span class="mono">±3</span>)': 'Contact–Wall Pairing (<span class="mono">±3</span>)',
    'כיסוי כדור זהה (<span class="mono">274/569</span> במקור מול <span class="mono">273/569</span> במשולב). קיר וזיווג זהים לחלוטין עם <span class="mono">0 FP</span>; מגע מותאם אחד פחות בזרוע המשולבת.': 'Virtually identical ball coverage (<span class="mono">274/569</span> original vs. <span class="mono">273/569</span> combined). Wall &amp; pairing identical with <span class="mono">0 FP</span>; 1 fewer matched contact in the combined arm.',
    'מבחן Holdout נפרד · session07 (467 פריימים)': 'Separate Holdout Test · session07 (467 Frames)',
    'ערכי <span class="mono">TP / FP / FN</span> ב־<span class="mono">±3</span> וגם <span class="mono">±5</span> · כיול <span class="mono">2.0 מ׳</span>, יד שמאל': '<span class="mono">TP / FP / FN</span> at both <span class="mono">±3</span> and <span class="mono">±5</span> · <span class="mono">2.0 m</span> calibration, left hand',
    'דוח session07 ↗': 'session07 Report ↗',
    '<strong>פגיעת קיר</strong>': '<strong>Wall Impact</strong>',
    'כיסוי כדור: <span class="mono">289/467</span> מול <span class="mono">291/467</span>. שני מגעים (<span class="mono">19, 328</span>) ללא פגיעת קיר מתויגת אינם במכנה <span class="mono">8</span> הזוגות. שתי הזרועות החמיצו רק את פגיעות הקיר <span class="mono">171, 309</span> (<span class="mono">0 FP</span>).': 'Ball coverage: <span class="mono">289/467</span> vs. <span class="mono">291/467</span>. Two contacts (<span class="mono">19, 328</span>) without labeled wall impacts are excluded from the <span class="mono">8</span>-pair denominator. Both arms missed only wall hits <span class="mono">171, 309</span> (<span class="mono">0 FP</span>).',
    'פירוט 5 השכבות ב־session05: מודל הענן הקודם מול המודל המקומי החדש (כולל Pose וסיווג חבטה)': '5-Layer Breakdown on session05: Previous Cloud Model vs. New Local Model (incl. Pose & Stroke Classification)',
    'השוואה מקצה לקצה על אותם תיוגים, כיול קיר ונתוני Pose היסטוריים ב־<code>session05</code> (<span class="mono">569</span> פריימים, מעקב <span class="mono">Raw</span>, סף <span class="mono">0.50</span> נעול).': 'End-to-end comparison on identical labels, wall calibration, and historical Pose data in <code>session05</code> (<span class="mono">569</span> frames, <span class="mono">Raw</span> tracking, locked <span class="mono">0.50</span> threshold).',
    'דוח בדיקת session05 ↗': 'session05 Eval Report ↗',
    'שכבה / מדד (session05)': 'Layer / Metric (session05)',
    'אמת (GT)': 'Ground Truth (GT)',
    'מודל קודם (Roboflow Cloud)': 'Previous Model (Roboflow Cloud)',
    'מודל חדש (RF-DETR מקומי)': 'New Model (Local RF-DETR)',
    'משמעות והבדל': 'Interpretation & Delta',
    '<span class="metric-title">כיסוי פריימים</span><span class="metric-sub">Frame Coverage</span>': '<span class="metric-title">Frame Coverage</span><span class="metric-sub">Output Availability</span>',
    '<span class="metric-primary">כדור 48.86% (278)</span><span class="metric-breakdown">שחקן 74.17% · מחבט 72.93%</span>': '<span class="metric-primary">Ball 48.86% (278)</span><span class="metric-breakdown">Player 74.17% · Racket 72.93%</span>',
    '<span class="metric-primary">כדור 48.33% (275)</span><span class="metric-breakdown">שחקן 74.87% · מחבט 72.76%</span>': '<span class="metric-primary">Ball 48.33% (275)</span><span class="metric-breakdown">Player 74.87% · Racket 72.76%</span>',
    'כיסוי זהה כמעט לחלוטין (3− פריימי כדור); כיסוי פלט אינו Recall.': 'Nearly identical coverage (-3 ball frames); coverage is not Recall.',
    'מגע נכון אחד פחות במודל החדש בשתי רמות הסבילות (<span class="mono">TP/FP/FN</span>).': 'One fewer true-positive contact in the new model at both tolerances (<span class="mono">TP/FP/FN</span>).',
    'תוצאה זהה לחלוטין; <span class="mono">0</span> התראות שווא בשני המודלים.': 'Identical result; <span class="mono">0</span> false positives in both models.',
    'תוצאה זהה בשתי הסבילויות (<span class="mono">100% Precision</span> ב־<span class="mono">±5</span>).': 'Identical at both tolerances (<span class="mono">100% Precision</span> at <span class="mono">±5</span>).',
    '<span class="gt-pill">5 מותאמות</span>': '<span class="gt-pill">5 matched</span>',
    '<span class="metric-primary is-emerald">100% (5/5)</span><span class="metric-breakdown-he">4 זוגות + מגע לא מזווג</span>': '<span class="metric-primary is-emerald">100% (5/5)</span><span class="metric-breakdown-he">4 pairs + 1 unpaired</span>',
    'זהה; נמדד על חבטות שהותאמו לאמת ב־<span class="mono">±5</span> עם Pose היסטורי.': 'Identical; measured on strokes matched to GT at <span class="mono">±5</span> with historical Pose.',
    'השוואת אירועים בסשני האימון והאימות (01, 02, 06, 03)': 'Event Comparison Across Train & Val Sessions (01, 02, 06, 03)',
    'ריצה על כלל פריימי הווידאו של <code>01, 02, 06</code> (אימון) ו־<code>03</code> (אימות) מול ריצות הייחוס ההיסטוריות. סשנים אלו שימשו לפיתוח ואינם מבחן בלתי־תלוי. (הפייפליין הייצורי ומבחני ההכללה פועלים על מעקב Raw ישיר).': 'Run across all frames of <code>01, 02, 06</code> (Train) and <code>03</code> (Val) against historical reference runs. These sessions were used in development and are not an independent test. (Production and generalization tests use direct Raw tracking).',
    'דוח השוואת אירועים ↗': 'Event Comparison Report ↗',
    'סשן וחלוקה': 'Session & Split',
    'מגעי מחבט · F1 (±5 / ±3)': 'Racket Contacts · F1 (±5 / ±3)',
    'פגיעות קיר · F1 (±5 / ±3)': 'Wall Impacts · F1 (±5 / ±3)',
    'זיווג חבטה-קיר · F1 (±5 / ±3)': 'Stroke-Wall Pairing · F1 (±5 / ±3)',
    'סיווג חבטה נכון (±5)': 'Correct Stroke Class (±5)',
    '<strong>session01</strong> · אימון': '<strong>session01</strong> · Train',
    '<span class="mono">66.7%</span> ← <span class="mono">66.7%</span> <span style="color:var(--text-muted);">(±3 זהה)</span>': '<span class="mono">66.7%</span> → <span class="mono">66.7%</span> <span style="color:var(--text-muted);">(±3 same)</span>',
    '<strong>session02</strong> · אימון': '<strong>session02</strong> · Train',
    '<span class="mono">62.5%</span> ← <span class="mono">62.5%</span> <span style="color:var(--text-muted);">(±3 זהה)</span>': '<span class="mono">62.5%</span> → <span class="mono">62.5%</span> <span style="color:var(--text-muted);">(±3 same)</span>',
    '<strong>session03</strong> · אימות': '<strong>session03</strong> · Val',
    '<strong>session06</strong> · אימון': '<strong>session06</strong> · Train',
    '<strong>סיכום פגיעות קיר (Wall Impulse ב־±3, 0 התראות שווא בכל הסשנים):</strong> באימון (<span class="mono">01, 02, 06</span>) זוהו <span class="mono">18/33</span> (<span class="mono">R 54.5%</span> לעומת <span class="mono">57.6%</span> במודל הקודם); באימות (<span class="mono">03</span>) נשמר <span class="mono">8/15</span> (<span class="mono">R 53.3%</span>); וב־<code>session05</code> (<span class="mono">Raw</span>) נשמר <span class="mono">4/7</span> (<span class="mono">R 57.1%</span>).': '<strong>Wall Impact Summary (Wall Impulse at ±3, 0 FP across all sessions):</strong> Train (<span class="mono">01, 02, 06</span>) detected <span class="mono">18/33</span> (<span class="mono">R 54.5%</span> vs. <span class="mono">57.6%</span> previous); Val (<span class="mono">03</span>) held <span class="mono">8/15</span> (<span class="mono">R 53.3%</span>); <code>session05</code> (<span class="mono">Raw</span>) held <span class="mono">4/7</span> (<span class="mono">R 57.1%</span>).',
    'החלטת שילוב: הרצה מקומית באפליקציה והמשך הבדיקות': 'Integration Decision: Local App Execution & Ongoing Testing',
    'בסביבה החדשה (<code>YouTube 04</code>) תוספת סרטוני YouTube הקפיצה את זיהוי הכדור (<span class="mono">31.9%</span> ← <span class="mono">82.9%</span>) ואת זיהוי מגעי המחבט (<span class="mono">1/6</span> ← <span class="mono">4/6</span>), אך שני המודלים החמיצו את כל פגיעות הקיר (<span class="mono">0/6</span>). במודל החדש לא דווח זיהוי כדור סביב ארבע משש הפגיעות; היעדר זיהוי אינו מסביר לבדו את כל ההחמצות. בניסוי הביקורת המבוקר על החדר המקורי (<code>session05</code> ו־<code>session07</code>) פגיעות הקיר והזיווג נותרו זהים לחלוטין עם <span class="mono">0 FP</span> בקיר, לצד מגע מותאם אחד פחות בזרוע המשולבת. <strong>שרת האפליקציה מריץ כעת מקומית את מודל המקור בלבד</strong>, כבחירה זמנית לפיתוח. האפליקציה השלימה גם ניתוח של סרטון אימון; עדיין נדרש מבחן עצמאי חדש להערכת איכות לאחר בחירת המודל. בסרטון YouTube 04 נמצאה גם באפליקציה החמצה של פגיעות הקיר.': 'In the unseen scene (<code>YouTube 04</code>), adding YouTube data boosted ball detection (<span class="mono">31.9%</span> → <span class="mono">82.9%</span>) and contact detection (<span class="mono">1/6</span> → <span class="mono">4/6</span>), yet both models missed all wall impacts (<span class="mono">0/6</span>). In the new model, no ball was detected around four of the six impacts; missing detections alone do not explain every miss. In controlled ablation on the original room (<code>session05</code> &amp; <code>session07</code>), wall and pairing metrics remained identical with <span class="mono">0 FP</span>, with 1 fewer matched contact in the combined arm. <strong>The app server currently runs the original-arm model locally</strong> as an interim development choice. The app also completed analysis on practice videos; a fresh independent test is still required after final model selection. On YouTube 04, the app likewise missed wall impacts.',
    'בדיקה משלימה העלתה כי בששת פריימי הפגיעה המתויגים, מרכז תיבת הכדור הקרובה במודל הקודם מרוחק בכ־461–956 פיקסלים מנקודת הפגיעה (בתמונה 1080×1920). נקודת הפגיעה אינה תיבת אמת למרכז הכדור, אך הפערים מחייבים בדיקת זיהוי ושיוך; עצם קיומה של תיבת כדור אינו מוכיח זיהוי נכון. גלאי האירועים מוסיף תנאי מסלול וסינון, ולכן אין לייחס את כל ההחמצות לסיבה יחידה ללא בדיקה נוספת.': 'A follow-up check found that across the 6 labeled impact frames, the nearest predicted ball box in the previous model was 461–956 px away from the impact point (1080×1920). Impact coordinates are not GT ball centers, but the gap warrants reviewing detection and association; having any ball box does not guarantee accuracy.',
    '10 · המשך עבודה': '10 · Future Work',
    'מה משפרים קודם': 'What to Improve Next',
    'האימון המקומי (`149/48`), ניסוי הביקורת (`111` מול `149`) ובדיקות האירועים ב־<code>YouTube 04</code>, <code>session05</code> ו־<code>session07</code> הושלמו. מודל רובפלואו המקורי חובר זמנית להרצה מקומית בשרת האפליקציה, וכעת מתמקדים באימות על סרטוני אימון אמיתיים ובשיפור רגישות זיהוי הכדור סביב הקיר.': 'Local training (<code>149/48</code>), controlled ablation (<code>111</code> vs. <code>149</code>), and event tests on <code>YouTube 04</code>, <code>session05</code>, and <code>session07</code> are complete. The original Roboflow model is temporarily wired locally in the app server; focus now shifts to real practice video validation and wall-region ball sensitivity.',
    'שלב 22 · מעודכן ל־28.11.2026': 'Stage 22 · Updated 28.11.2026',
    'P0 · דחוף ביותר': 'P0 · Highest Priority',
    'אימות המודל המקומי באפליקציה וחקירת החמצות הקיר': 'Validate Local App Model & Investigate Wall Misses',
    '<strong>בדיקה על סרטוני אימון אמיתיים:</strong> השרת חובר זמנית להרצה מקומית של מודל רובפלואו המקורי בתהליך Python נפרד (במקום Roboflow Cloud) ונותחו גם סרטוני אימון; כעת נדרש אימות איכות וזמני ריצה על סרטוני אימון מלאים.': '<strong>Real practice video testing:</strong> The server now runs the original Roboflow weights locally in a dedicated Python worker (instead of Roboflow Cloud); next is verifying quality and runtime across full practice videos.',
    '<strong>אבחון החמצות הכדור סביב הקיר (בנתוני פיתוח בלבד):</strong> לחקור מדוע הוחמצו פגיעות הקיר ב־<code>YouTube 04</code> (<span class="mono">0/6</span> באזור קיר מרוחק <span class="mono">~7.8%</span> מהפריים) ולתייג פריימים קשים מנתוני הפיתוח לאימון המשך.': '<strong>Diagnose wall-area misses (dev data only):</strong> investigate why <code>YouTube 04</code> missed wall impacts (<span class="mono">0/6</span> in a distant wall ROI ~<span class="mono">7.8%</span> of frame) and label hard dev frames for follow-up training.',
    '<strong>שמירת סרטון מבחן עצמאי חדש:</strong> מאחר ש־<code>session05</code>, <code>session07</code> ו־<code>YouTube 04</code> כבר נחשפו בהערכות, כל כוונון ספים או בחירת מודל מחייבים סרטון מבחן חדש ושמור.': '<strong>Reserve a fresh independent test video:</strong> since <code>session05</code>, <code>session07</code>, and <code>YouTube 04</code> have been exposed in evaluations, any further tuning requires a new sealed test video.',
    'P1 · שלב הבא': 'P1 · Next Phase',
    'שיפורי חוויית וידאו (Latency &amp; Overlay) ובקרת כיול': 'Video UX Improvements (Latency & Overlay) & Calibration Checks',
    '<strong>נגן <code>&lt;canvas&gt;</code> ודיוק תזמון:</strong> הנגן ותיקון onset כבר קיימים; נדרש להמשיך לבדוק סנכרון, רציפות מסלול הכדור והצגת אירועים שלא זווּגו בסרטונים נוספים.': '<strong><code>&lt;canvas&gt;</code> player &amp; timing precision:</strong> player and onset snap are live; continue validating sync, trail continuity, and unpaired event markers on additional videos.',
    '<strong>בדיקת תקפות כיול לאורך מקטעים ו־60fps:</strong> אימות התאמת הכיול אחרי מעברי מקטע (<code>YouTube 01</code> מפריים <span class="mono">543</span> וכיול <code>fixed_wide</code> ב־<code>02</code>) ובחינת רגישות חלונות הפריימים בין <span class="mono">30fps</span> ל־<span class="mono">60fps</span>.': '<strong>Calibration validity across cuts &amp; 60fps:</strong> verify calibration across scene cuts (<code>YouTube 01</code> at frame <span class="mono">543</span>, <code>fixed_wide</code> in <code>02</code>) and frame-window sensitivity between <span class="mono">30fps</span> and <span class="mono">60fps</span>.',
    '<strong>הגנה משגיאת הזנת יד דומיננטית (<code>handedness</code>):</strong> הוספת בדיקת שפיות מול תנועת המפרקים (<code>Pose</code>) למניעת היפוך סיווג <code>Forehand/Backhand</code>.': '<strong>Guard against wrong <code>handedness</code> input:</strong> add a sanity check against <code>Pose</code> joint motion to prevent inverted <code>Forehand/Backhand</code> labels.',
    'P2 · טווח ארוך': 'P2 · Long Term',
    'האצת Inference מקומי וסטרימינג חי': 'Local Inference Acceleration & Live Streaming',
    '<strong>אופטימיזציית זמן ריצה מקומי (<code>ONNX / TrackNet</code>):</strong> קיצור זמן העיבוד המקומי באמצעות ייצוא <code>ONNX</code> או בחינת רשת ייעודית למעקב כדור מהיר (<code>TrackNet</code>) ללא תלות בענן.': '<strong>Local runtime optimization (<code>ONNX / TrackNet</code>):</strong> reduce local inference time via <code>ONNX</code> export or a dedicated fast-ball tracker (<code>TrackNet</code>) with zero cloud dependency.',
    '<strong>פידבק חי בין ראלים מהמצלמה:</strong> הרחבת <code>StreamingSessionAnalyzer</code> מעיבוד קובץ מועלה לעיבוד חלונות בזמן אמת מהמצלמה ומתן דגשי אימון שמרניים בין ראלים.': '<strong>Live between-rally camera feedback:</strong> extend <code>StreamingSessionAnalyzer</code> from file upload to real-time windowed camera inference with conservative between-rally cues.',
    '<strong>Tennis AI Coach</strong> · דוח מחקר והנדסה AI Engineering 2026': '<strong>Tennis AI Coach</strong> · AI Engineering Research Report 2026',
    'מקור הנתונים: <code>report_data.json</code> ו-<code>artifacts/</code> · <a href="#top">חזרה למעלה ↑</a>': 'Data source: <code>report_data.json</code> &amp; <code>artifacts/</code> · <a href="#top">Back to top ↑</a>',
    'מסמך תיעוד מחקרי': 'Research Document',
    'דוח ניסוי': 'Experiment Report',
    'תצוגת פריים': 'Frame Viewer',
    '← חזרה ×': '← Back ×',
    'כיול קיר': 'Wall Calibration',
    'וידאו מנותח · analytics_preview.mp4': 'Analyzed Video · analytics_preview.mp4',
    // SVG Wall Map labels & legends
    'זוג 2 · Forehand · 10.80 km/h': 'Pair 2 · Forehand · 10.80 km/h',
    'זוג 3 · Forehand · 14.40 km/h': 'Pair 3 · Forehand · 14.40 km/h',
    'זוג 4 · Forehand · 9.82 km/h': 'Pair 4 · Forehand · 9.82 km/h',
    'זוג 5 · Forehand · 16.61 km/h': 'Pair 5 · Forehand · 16.61 km/h',
    'זוג 7 · Forehand · 21.60 km/h ★': 'Pair 7 · Forehand · 21.60 km/h ★',
    // Arrow flip in Session03/06 comparison cells
    '<span class="mono">66.7%</span> ← <span class="mono">66.7%</span>': '<span class="mono">66.7%</span> → <span class="mono">66.7%</span>',
    // Session table rows inside #architecture
    '<span class="badge badge-info">Train</span>': '<span class="badge badge-info">Train</span>',
    // Keep English items inside mixed cells accurate
    // ===== CHAPTER 09 (Simplified Empirical Generalization, Diagnostics & Alternatives) =====
    '08 · סבב אימון נוסף': '08 · Additional Training Round',
    'הרחבת גלאי RF-DETR לסביבות חדשות באמצעות סרטוני YouTube': 'Extending the RF-DETR Detector to New Environments Using YouTube Clips',
    'השוואה אמפירית של מודל מקורי אל מול מודל חדש (Recall, דיוק ו־TP/FP/FN), בידוד שורש החמצות הקיר בווידאו ובחינת מודלים חלופיים (TrackNet ו־YOLO11n). האפליקציה ממשיכה להריץ מקומית את <strong>המודל המקורי</strong> המאומת (<code>RF-DETR Small</code>, סף <span class="mono">0.50</span>, מעקב <code>Raw</code>, ללא תלות בענן), בעוד <strong>המודל החדש</strong> מוקפא במחקר עד לניקוי מסיחי הרקע שבודדו באבחון.': 'Empirical comparison of the Original Model vs. the New Model (Recall, accuracy, and TP/FP/FN), isolating video wall-impact misses and testing alternative models (TrackNet & YOLO11n). The app continues running the verified <strong>Original Model</strong> locally (<code>RF-DETR Small</code>, threshold <span class="mono">0.50</span>, <code>Raw</code> tracking, zero cloud dependency), while the <strong>New Model</strong> stays frozen in research until the diagnosed background distractors are cleaned.',
    'שלבים 22–25 · מעודכן 30.11.2026': 'Stages 22–25 · Updated 30.11.2026',
    '<span>זיהוי כדור בתמונות · YouTube 04</span><span class="badge badge-ok" dir="ltr">+51.1 נק׳ AP@50</span>': '<span>Image Ball Detection · YouTube 04</span><span class="badge badge-ok" dir="ltr">+51.1 pts AP@50</span>',
    '<span class="mono">31.9%</span> ← <span class="mono">82.9%</span>': '<span class="mono">31.9%</span> → <span class="mono">82.9%</span>',
    'מודל מקורי אל מול מודל חדש ב־<span class="mono">13</span> תמונות שמורות (<span class="mono">mAP@50</span> כללי: <span class="mono">58.9%</span> ← <span class="mono">79.0%</span>).': 'Original Model vs. New Model on <span class="mono">13</span> held-out frames (overall <span class="mono">mAP@50</span>: <span class="mono">58.9%</span> → <span class="mono">79.0%</span>).',
    '<span>זיהוי אירועים · YouTube 04</span><span class="badge badge-info">מגעים +50 נק׳</span>': '<span>Event Detection · YouTube 04</span><span class="badge badge-info">Contacts +50 pts</span>',
    '<span class="mono">16.7%</span> ← <span class="mono">66.7%</span>': '<span class="mono">16.7%</span> → <span class="mono">66.7%</span>',
    'Recall מגעי המחבט עלה מ־<span class="mono">1/6</span> ל־<strong class="mono">4/6</strong>; פגיעות קיר וזיווג נותרו <strong class="mono">0/6</strong> בשני המודלים.': 'Racket contact Recall rose from <span class="mono">1/6</span> to <strong class="mono">4/6</strong>; wall impacts and pairing stayed at <strong class="mono">0/6</strong> in both models.',
    '<span>החדר המקורי · 0 FP בקיר</span><span class="badge badge-ok" dir="ltr">100% Precision</span>': '<span>Original Room · 0 Wall FP</span><span class="badge badge-ok" dir="ltr">100% Precision</span>',
    'ב־<span class="mono">48</span> תמונות האימות (<span class="mono">79.17% mAP@50:95</span>); נשמרו <span class="mono">0</span> התראות שווא בקיר בכל הסשנים.': 'On <span class="mono">48</span> validation images (<span class="mono">79.17% mAP@50:95</span>); maintained <span class="mono">0</span> false-positive wall impacts across all sessions.',
    '<span>שורש הכשל שבודד · מסיחים</span><span class="badge badge-warn">100% אלגוריתם זיווג</span>': '<span>Isolated Root Cause · Distractors</span><span class="badge badge-warn">100% Pairing Rule</span>',
    'פריימים ב־<code>YouTube 06</code> עם זיהוי שווא קבוע; עם זמני אמת אלגוריתם הזיווג משיג <strong class="mono">100% Recall</strong> (<span class="mono">31/31</span>).': 'Frames in <code>YouTube 06</code> with a static false-positive ball; given GT timestamps, the pairing algorithm achieves <strong class="mono">100% Recall</strong> (<span class="mono">31/31</span>).',
    '1. סביבה חדשה (YouTube 04)': '1. Unseen Scene (YouTube 04)',
    '2. החדר המקורי (סשנים 01–07)': '2. Original Room (Sessions 01–07)',
    '3. אבחון שורש הכשל והמסיחים': '3. Root-Cause & Distractor Diagnosis',
    '4. מודלים חלופיים (TrackNet ו־YOLO)': '4. Alternative Models (TrackNet & YOLO)',
    'מודל מקורי אל מול מודל חדש בסרטון השמור YouTube 04': 'Original Model vs. New Model on Held-Out YouTube 04',
    'בדיקה על סרטון שלא שימש לאימון או לבחירת המודל (<span class="mono">13</span> תמונות מתויגות לעצמים ו־<span class="mono">381</span> פריימי וידאו לאירועים, מרחק <span class="mono">4.5 מ׳</span>).': 'Evaluated on an unseen video excluded from training and checkpoint selection (<span class="mono">13</span> object-labeled frames and <span class="mono">381</span> video frames for events, <span class="mono">4.5 m</span> distance).',
    'דוח העצמים ↗': 'Objects Report ↗',
    'דוח האירועים ↗': 'Events Report ↗',
    'Kalman + Recovery ↗': 'Kalman + Recovery ↗',
    'השוואת מודל מקורי אל מול מודל חדש על YouTube 04 (עצמים ואירועים)': 'Original Model vs. New Model Comparison on YouTube 04 (Objects & Events)',
    'מדד בסרטון השמור': 'Held-Out Metric',
    'מודל מקורי': 'Original Model',
    'מודל חדש': 'New Model',
    'פער': 'Delta',
    'תובנה מרכזית': 'Key Takeaway',
    'זיהוי כדור בתמונות (AP@50)': 'Image Ball Detection (AP@50)',
    '+51.1 נק׳': '+51.1 pts',
    'קפיצה חדה בזיהוי הכדור בסביבת צילום חדשה (<span class="mono">12</span> תיבות אמת)': 'Sharp jump in ball detection in an unseen filming scene (<span class="mono">12</span> GT boxes)',
    'זיהוי עצמים כולל (mAP@50)': 'Overall Object Detection (mAP@50)',
    '+20.1 נק׳': '+20.1 pts',
    'שחקן נשמר על <span class="mono">100%</span> ומחבט עלה מ־<span class="mono">45.0%</span> ל־<span class="mono">54.1%</span>': 'Player remained at <span class="mono">100%</span> and racket rose from <span class="mono">45.0%</span> to <span class="mono">54.1%</span>',
    'Recall מגעי מחבט (±3/±5)': 'Racket Contact Recall (±3/±5)',
    '+50.0 נק׳': '+50.0 pts',
    'המודל החדש מזהה פי 4 יותר חבטות אמיתיות (<span class="mono">F1</span> עלה ל־<span class="mono">72.7%</span>)': 'New model detects 4× more real strokes (<span class="mono">F1</span> rose to <span class="mono">72.7%</span>)',
    'Recall פגיעות קיר (±3/±5)': 'Wall Impact Recall (±3/±5)',
    'ללא שינוי': 'No change',
    'הקיר רחוק (<span class="mono">~7.8%</span> מהפריים); סביב 4 מ־6 פגיעות לא זוהה כדור': 'Distant wall (<span class="mono">~7.8%</span> of frame); 0 ball boxes near 4 of 6 impacts',
    'Recall זיווג חבטה–קיר': 'Stroke–Wall Pairing Recall',
    'ללא זיהוי פגיעת הקיר לא ניתן לסגור זוג חבטה–קיר': 'Without wall impact detection, stroke–wall pairs cannot close',
    '<strong>בדיקת <bdi dir="ltr">Kalman + Recovery</bdi> על פלטי המודל החדש:</strong> הפעלת <code>Kalman + Recovery</code> ב־<code>YouTube 04</code> העלתה את זמינות המסלול (<span class="mono">278/381</span> ← <span class="mono">329/381</span>) וביטלה את מגע השווא בפריים <span class="mono">376</span> (<span class="mono">4/1/2</span> ← <strong class="mono">4/0/2</strong>, <strong class="mono">P 100%</strong>, <span class="mono">F1</span>: <span class="mono">72.7%</span> ← <strong class="mono">80.0%</strong>), אך פגיעות הקיר נותרו <span class="mono">0/0/6</span> (וב־<code>YouTube 01–03</code> ירדו מ־<span class="mono">4/0/23</span> ל־<span class="mono">0/1/27</span>). ראיות: <a href="stages/25-exact-original-retrain/youtube-kalman-recovery.json">נתוני הניסוי</a>.': '<strong><bdi dir="ltr">Kalman + Recovery</bdi> Check on New Model Outputs:</strong> Enabling <code>Kalman + Recovery</code> on <code>YouTube 04</code> raised track availability (<span class="mono">278/381</span> → <span class="mono">329/381</span>) and eliminated the false-positive contact at frame <span class="mono">376</span> (<span class="mono">4/1/2</span> → <strong class="mono">4/0/2</strong>, <strong class="mono">100% P</strong>, <span class="mono">F1</span>: <span class="mono">72.7%</span> → <strong class="mono">80.0%</strong>), while wall impacts remained <span class="mono">0/0/6</span> (and dropped from <span class="mono">4/0/23</span> to <span class="mono">0/1/27</span> on <code>YouTube 01–03</code>). Evidence: <a href="stages/25-exact-original-retrain/youtube-kalman-recovery.json">Experiment Data</a>.',
    'מודל מקורי אל מול מודל חדש בחדר המקורי (בדיקת יציבות ואי־רגרסיה)': 'Original Model vs. New Model in the Original Room (Stability & Non-Regression)',
    'בדיקת האימון החוזר (<span class="mono">149</span> תמונות אימון, <span class="mono">48</span> אימות, <span class="mono">487</span> טנזורים) וניסוי הביקורת ב־<code>session05</code> ו־<code>session07</code>.': 'Evaluation of the retrained model (<span class="mono">149</span> train, <span class="mono">48</span> val images, <span class="mono">487</span> tensors) plus controlled checks on <code>session05</code> and <code>session07</code>.',
    'אימון חוזר 01–03 ↗': 'Retrain 01–03 ↗',
    'ביקורת s05 ↗': 's05 Ablation ↗',
    'Holdout s07 ↗': 's07 Holdout ↗',
    'השוואת מודל מקורי אל מול מודל חדש בסשנים המקוריים (Recall ו־TP/FP/FN)': 'Original Model vs. New Model Across Original Sessions (Recall & TP/FP/FN)',
    'מדגם ובדיקה': 'Sample & Check',
    'אימות תמונות (48 תמ׳, mAP@50)': 'Image Validation (48 imgs, mAP@50)',
    'התכנסות מלאה בתמונות (<span class="mono">79.17% mAP@50:95</span>); החסם אינו באימון הסטטי': 'Full static convergence (<span class="mono">79.17% mAP@50:95</span>); bottleneck is not image training',
    'session01 · זיווג חבטה–קיר': 'session01 · Stroke–Wall Pairing',
    'יציבות מלאה ואפס התראות שווא בקיר (<span class="mono">2/3</span> פגיעות קיר)': 'Full stability and zero wall false positives (<span class="mono">2/3</span> wall impacts)',
    'session02 · זיווג חבטה–קיר': 'session02 · Stroke–Wall Pairing',
    'החמצת מגע אחד בפריים <span class="mono">195</span> הורידה זוג אחד; הקיר נשמר ללא <span class="mono">FP</span>': 'Missing 1 contact at frame <span class="mono">195</span> dropped 1 pair; wall kept <span class="mono">0 FP</span>',
    'session03 · זיווג באימות (±5)': 'session03 · Validation Pairing (±5)',
    'שיפור של <span class="mono">+6.7 נק׳</span> בזיווג ובמגעים (ב־±3: <span class="mono">2/2/13</span> ← <span class="mono">3/2/12</span>)': '<span class="mono">+6.7 pts</span> gain in pairing and contacts (at ±3: <span class="mono">2/2/13</span> → <span class="mono">3/2/12</span>)',
    'session05 · קיר וזיווג (Ablation)': 'session05 · Wall & Pairing (Ablation)',
    '<span class="mono">0 FP</span> בקיר; הוספת YouTube החסירה מגע אחד בלבד (<span class="mono">6/9</span> ← <span class="mono">5/9</span>)': '<span class="mono">0 FP</span> on wall; adding YouTube missed just 1 contact (<span class="mono">6/9</span> → <span class="mono">5/9</span>)',
    'session07 · פגיעות קיר (Holdout)': 'session07 · Wall Impacts (Holdout)',
    'דיוק <span class="mono">100%</span> בקיר ו־<span class="mono">62.5% Recall</span> בזיווג (<span class="mono">5/8</span>) בשני המודלים': '<span class="mono">100%</span> wall Precision and <span class="mono">62.5%</span> pairing Recall (<span class="mono">5/8</span>) in both models',
    '<strong>בדיקה על 2 סרטוני YouTube נוספים (ללא תיוג אמת):</strong> ב־<code>YouTube 05</code> שני המודלים זיהו את אותו זוג (<span class="mono">177</span> ← <span class="mono">194</span>); ב־<code>YouTube 06</code> (<span class="mono">412</span> פריימים) הופקו <span class="mono">8</span> מגעים משוערים ו־<span class="mono">0</span> פגיעות קיר. <a href="../../docs/SESSION05_NEW_MODEL_EVALUATION_2026-11-27.md">פירוט שכבות ב־s05 ↗</a>': '<strong>Check on 2 additional YouTube clips (unlabeled):</strong> On <code>YouTube 05</code> both models detected the same pair (<span class="mono">177</span> → <span class="mono">194</span>); on <code>YouTube 06</code> (<span class="mono">412</span> frames) <span class="mono">8</span> estimated contacts and <span class="mono">0</span> wall impacts were reported. <a href="../../docs/SESSION05_NEW_MODEL_EVALUATION_2026-11-27.md">s05 Layer Breakdown ↗</a>',
    'מדוע שיפור התמונות עוד לא העלה את Recall הזיווג בווידאו?': 'Why Have Image Gains Not Yet Lifted Video Pairing Recall?',
    'בידוד כמותי של כל שלב בשרשרת הזיהוי על <span class="mono">31</span> זוגות מתויגים ב־<code>YouTube 01–04</code> ובדיקת מסיחים ב־<code>YouTube 06</code>.': 'Quantitative stage isolation across <span class="mono">31</span> labeled pairs in <code>YouTube 01–04</code> plus distractor checks on <code>YouTube 06</code>.',
    'אבחון זיווג ↗': 'Pairing Audit ↗',
    'אבחון מסיחים ↗': 'Distractor Audit ↗',
    'סיכום 4 בדיקות הבידוד לאיתור צוואר הבקבוק בסרטוני YouTube': 'Summary of the 4 Bottleneck Isolation Checks on YouTube Clips',
    'בדיקת בידוד': 'Isolation Check',
    'תוצאה שנמדדה': 'Measured Result',
    'ממצא מרכזי': 'Core Finding',
    'מסקנה הנדסית': 'Engineering Conclusion',
    'אלגוריתם הזיווג לבדו (עם זמני אמת)': 'Pairing Rule Alone (Given GT Times)',
    'שייך נכון <span class="mono">25/25</span> זוגות ב־<code>YT 01–03</code> ו־<span class="mono">6/6</span> ב־<code>YT 04</code>': 'Correctly paired <span class="mono">25/25</span> in <code>YT 01–03</code> and <span class="mono">6/6</span> in <code>YT 04</code>',
    'לוגיקת חלון המעוף תקינה לחלוטין ואינה צוואר הבקבוק': 'Flight-window pairing logic is sound and not the bottleneck',
    'זיווג מקצה לקצה ב־YouTube 01–03': 'End-to-End Pairing on YouTube 01–03',
    'ב־<strong class="mono">22 מ־25</strong> זוגות חסרה פגיעת קיר תואמת': '<strong class="mono">22 of 25</strong> pairs lacked a matched wall impact',
    'הכשל מרוכז בזיהוי הכדור בסמוך לקיר': 'Failure is concentrated in ball detection near the wall',
    'גניבת הכדור על ידי מסיחי רקע': 'Ball Selection Hijacked by Distractors',
    '<span class="mono">191</span> / <span class="mono">412</span> פריימים': '<span class="mono">191</span> / <span class="mono">412</span> frames',
    'עצם קבוע נבחר ב־<span class="mono">92</span> פריימים ב־<code>YT 06</code>; אותרו <span class="mono">37</span> פריימים קשים (<span class="mono">12</span>, <span class="mono">13</span>, <span class="mono">12</span>)': 'Static object chosen in <span class="mono">92</span> frames on <code>YT 06</code>; <span class="mono">37</span> hard frames curated (<span class="mono">12</span>, <span class="mono">13</span>, <span class="mono">12</span>)',
    'נעליים וסימוני קיר מקבלים ציון גבוה מהכדור המטושטש': 'Shoes and wall targets outscore the motion-blurred ball',
    'ביטול NMS והגמשת ספי הקיר': 'Disabling NMS & Loosening Thresholds',
    '<span class="mono">0</span> פגיעות חדשות': '<span class="mono">0</span> new impacts',
    'בלימת הקיר מרחוק (<bdi dir="ltr">-2.65</bdi> עד <bdi dir="ltr">-3.14 px/fr</bdi>) חלשה מסף הבלימה (<bdi dir="ltr">-4.0</bdi>)': 'Far-camera wall deceleration (<bdi dir="ltr">-2.65</bdi> to <bdi dir="ltr">-3.14 px/fr</bdi>) fell short of threshold (<bdi dir="ltr">-4.0</bdi>)',
    'הגמשת ספים הקפיצה זוגות שווא (<span class="mono">1</span> ← <span class="mono">7</span>); נדרש ניקוי מסיחים ונרמול מרחק': 'Loosening rules jumped FP pairs (<span class="mono">1</span> → <span class="mono">7</span>); clean distractors & normalize distance instead',
    'קבצי ראיות: <a href="stages/24-ball-diagnostics/hard-frames-manifest.json">מניפסט 37 הפריימים הקשים</a> · <a href="stages/24-ball-diagnostics/nms-diagnostic.json">נתוני בדיקת NMS</a>': 'Evidence files: <a href="stages/24-ball-diagnostics/hard-frames-manifest.json">37 Hard-Frames Manifest</a> · <a href="stages/24-ball-diagnostics/nms-diagnostic.json">NMS Diagnostic Data</a>',
    'בדיקת מודלים חלופיים: RF-DETR אל מול TrackNet V1 ו־YOLO11n': 'Alternative Models Benchmark: RF-DETR vs. TrackNet V1 & YOLO11n',
    'השוואת הגלאי הקיים לרשת מעקב רצף תלת־פריימית (<code>TrackNet V1</code>) ולגלאי <code>YOLO11n</code> שאומן מקומית (<span class="mono">40</span> אפוקים על <span class="mono">159</span> תמונות).': 'Comparing the current detector against a 3-frame sequence tracker (<code>TrackNet V1</code>) and a locally trained <code>YOLO11n</code> (<span class="mono">40</span> epochs on <span class="mono">159</span> images).',
    'דוח TrackNet ↗': 'TrackNet Report ↗',
    'דוח YOLO11n ↗': 'YOLO11n Report ↗',
    'השוואת RF-DETR אל מול TrackNet V1 ו־YOLO11n בזיהוי כדור וזיווג': 'Comparing RF-DETR vs. TrackNet V1 & YOLO11n on Ball Localization and Pairing',
    'מודל שנבדק': 'Tested Model',
    'קירבה לפגיעה ב־YT (<bdi dir="ltr">≤30px</bdi>)': 'YT Wall Proximity (≤30px)',
    'כדור בחדר המקורי': 'Original Room Ball',
    'זיווג ב־YT 01–03': 'YT 01–03 Pairing',
    'RF-DETR Small (מודל מקורי)': 'RF-DETR Small (Original Model)',
    'יציב בחדר המקורי ומזהה שחקן, מחבט וכדור בריצה אחת': 'Stable in the original room and detects player, racket, and ball in one pass',
    'TrackNet V1 (רצף 3 פריימים)': 'TrackNet V1 (3-Frame Sequence)',
    '<span class="mono">8.0% R</span> (<span class="mono">2/25</span> בשילוב)': '<span class="mono">8.0% R</span> (<span class="mono">2/25</span> fused)',
    'חזק בכדור מהיר מרחוק, אך ללא אימון מותאם כושל בחדר הקרוב': 'Strong on fast distant balls, but fails close indoors without domain fine-tuning',
    'YOLO11n מקומי (40 אפוקים)': 'Local YOLO11n (40 Epochs)',
    '<span class="mono">90.3% AP@50</span> (ב־<code>s03</code>)': '<span class="mono">90.3% AP@50</span> (on <code>s03</code>)',
    'זיהה רק <span class="mono">1/27</span> פגיעות קיר בווידאו ונפסל להחלפת הגלאי': 'Matched only <span class="mono">1/27</span> wall impacts in video and was rejected',
    '<strong>סטטוס:</strong> לא אומן TrackNet מחדש והוא אינו מחובר לאפליקציה; התוצאה מצדיקה אימון ממוקד עתידי כגלאי כדור משלים. ראיות: <a href="stages/23-tracknet/summary.json">נתוני מיקום</a> · <a href="stages/23-tracknet/pairing_fusion_summary.json">נתוני שילוב</a> · <a href="stages/23-tracknet/point_adapter_summary.json">נתוני נקודות</a>.': '<strong>Status:</strong> TrackNet has not been retrained and is not wired into the app; results motivate future domain fine-tuning as an auxiliary ball tracker. Evidence: <a href="stages/23-tracknet/summary.json">Localization Data</a> · <a href="stages/23-tracknet/pairing_fusion_summary.json">Fusion Data</a> · <a href="stages/23-tracknet/point_adapter_summary.json">Point Adapter Data</a>.',
    'פרוטוקול המערך (149/48), דוגמאות תיוג ומיפוי סרטוני YouTube 01–12': 'Dataset Protocol (149/48), Labeling Samples & YouTube 01–12 Video Index',
    '01 · קליטה וחלוקה': '01 · Ingestion & Split',
    'חלוקה קשיחה לפי סרטון': 'Strict Per-Video Split',
    '<code>YouTube 01–02</code> לאימון (<span class="mono">38</span> תמונות), <code>03</code> לאימות (<span class="mono">10</span> תמונות) ו־<code>04</code> שמור למבחן (<span class="mono">13</span> תמונות).': '<code>YouTube 01–02</code> for Train (<span class="mono">38</span> imgs), <code>03</code> for Val (<span class="mono">10</span> imgs), and <code>04</code> held out (<span class="mono">13</span> imgs).',
    '02 · מערך COCO משולב': '02 · Combined COCO Set',
    '149 אימון · 48 אימות': '149 Train · 48 Val',
    'איחוד <span class="mono">111</span> תמונות מקור עם <span class="mono">38</span> מ־YouTube; הוחרגו במלואם <code>session04</code>, <code>session05</code>, <code>session07</code> ו־<code>YouTube 04</code>.': 'Merges <span class="mono">111</span> original images with <span class="mono">38</span> YouTube frames; excludes <code>session04</code>, <code>session05</code>, <code>session07</code>, and <code>YouTube 04</code>.',
    '03 · אימות משקלים ואימון': '03 · Weights Audit & Train',
    '487 טנזורים · 13 אפוקים': '487 Tensors · 13 Epochs',
    'אימות SHA256 למשקלי המקור (<code>weights.pt</code>) ואימון מקומי על <code>GTX 1660 SUPER</code> ללא דריסת המודל המקורי.': 'SHA256 verification of original weights (<code>weights.pt</code>) and local training on <code>GTX 1660 SUPER</code> without overwriting the Original Model.',
    '04 · בקרת איכות ואינדקס': '04 · QA & Source Index',
    '12 סרטוני מקור ממופים': '12 Mapped Source Clips',
    'שמירת מזהי מקור וגיבובים לשחזור מלא; סימון קפדני ללא הכללת צללים או מטרות קיר ככדור.': 'Preserves YouTube IDs and SHA256 hashes for full reproducibility; strict labeling excluding shadows and wall targets.',
    'אימון 01 · שני מקטעי כיול': 'Train 01 · Two Calibration Segments',
    'מופרד בפריים <span class="mono">543</span> לשני מקטעים מכוילים (<span class="mono">5.5 מ׳</span>) לפני תרגיל Volleys.': 'Split at frame <span class="mono">543</span> into two calibrated segments (<span class="mono">5.5 m</span>) prior to volley drills.',
    'אימון 02 · תיקון פריים 390': 'Train 02 · Frame 390 Fix',
    'כיול רחב קבוע (<code>fixed_wide</code>, <span class="mono">3.7 מ׳</span>) והפרדת הכדור מסימוני המטרה על הקיר.': 'Fixed wide wall ROI (<code>fixed_wide</code>, <span class="mono">3.7 m</span>) separating the ball from painted wall targets.',
    'אימות 03 · סביבת פנים נפרדת': 'Val 03 · Separate Indoor Scene',
    'שימש לבחירת checkpoint לצד <code>session03</code> (<span class="mono">4.5 מ׳</span>) ואינו מבחן עצמאי.': 'Used alongside <code>session03</code> (<span class="mono">4.5 m</span>) for checkpoint selection; not an independent test.',
    'שימוש סרטוני YouTube 01–12 במחקר': 'Usage of YouTube 01–12 Clips in Research',
    'למה שומש': 'Used For',
    'אימון (<span class="mono">18 + 20</span> תמונות, תיוג אירועים ו־<span class="mono">25</span> פריימים קשים)': 'Train (<span class="mono">18 + 20</span> images, event labels & <span class="mono">25</span> hard frames)',
    'אימות (<span class="mono">10</span> תמונות, <span class="mono">4</span> פגיעות קיר ו־<span class="mono">12</span> פריימים קשים לסקירה)': 'Validation (<span class="mono">10</span> images, <span class="mono">4</span> wall impacts & <span class="mono">12</span> hard frames for review)',
    'נחשף בבדיקת עצמים (<span class="mono">13</span> תמ׳) ואירועים (<span class="mono">6</span> זוגות)': 'Evaluated in object (<span class="mono">13</span> imgs) & event (<span class="mono">6</span> pairs) benchmarks',
    'אבחון הרצה מקומית ובדיקת מסיחים/NMS (ללא תיוג אמת)': 'Local inference & distractor/NMS diagnostics (unlabeled)',
    'מאגר מועמדים שמור לבחירת סרטון Holdout עצמאי חדש': 'Reserved candidate pool for selecting a fresh sealed Holdout clip',
    '<strong>מסמכי פרוטוקול וראיות:</strong> <a href="../../docs/YOUTUBE_DATA_READINESS_2026-11-27.md">מוכנות נתוני YouTube</a> · <a href="../../docs/YOUTUBE_TRAINING_PREPARATION.md">הנחיות תיוג והכנה</a> · <a href="stages/25-exact-original-retrain/source-protocol.json">פרוטוקול האימון החוזר</a> · <a href="stages/25-exact-original-retrain/completed.json">גיבוב המשקל הנבחר</a> · <a href="stages/25-exact-original-retrain/exact-original-events.json">תוצאות מודל מקורי</a> · <a href="stages/25-exact-original-retrain/retrained-results.json">תוצאות מודל חדש</a>': '<strong>Protocol &amp; Evidence Files:</strong> <a href="../../docs/YOUTUBE_DATA_READINESS_2026-11-27.md">YouTube Data Readiness</a> · <a href="../../docs/YOUTUBE_TRAINING_PREPARATION.md">Labeling &amp; Prep Guide</a> · <a href="stages/25-exact-original-retrain/source-protocol.json">Retrain Protocol</a> · <a href="stages/25-exact-original-retrain/completed.json">Selected Checkpoint Hash</a> · <a href="stages/25-exact-original-retrain/exact-original-events.json">Original Model Results</a> · <a href="stages/25-exact-original-retrain/retrained-results.json">New Model Results</a>',
    'שורה תחתונה והחלטת שילוב הנדסית': 'Bottom Line & Engineering Integration Verdict',
    'המודל החדש שיפר בחדות את זיהוי הכדור בתמונות בסביבה חדשה (<span class="mono">31.9%</span> ← <span class="mono">82.9% AP@50</span> למחלקת הכדור בלבד ב־<code>YouTube 04</code>, ו־<span class="mono">99.12% mAP@50</span> ממוצע ל־3 המחלקות באימות), אך האבחון הוכיח שמסיחי רקע קבועים וספי מרחק לקיר מונעים תרגום של השיפור ל־<code>Recall</code> הזיווג בווידאו. לכן האפליקציה ממשיכה להריץ מקומית את <strong>המודל המקורי</strong> היציב עד להשלמת אימון ממוקד נגד מסיחים, בדיקת <code>Kalman + Recovery</code> על פלטי המודל החדש באחד מסרטוני <code>YouTube</code> ומעבר מבחן <code>Holdout</code> חדש.': 'The New Model sharply improved static-image ball detection in an unseen scene (<span class="mono">31.9%</span> → <span class="mono">82.9% AP@50</span> for the ball class alone on <code>YouTube 04</code>, and <span class="mono">99.12% mAP@50</span> mean across all 3 classes on Val), while the <code>Kalman + Recovery</code> check eliminated a false contact (<span class="mono">4/0/2</span>, <span class="mono">F1 80.0%</span> on <code>YouTube 04</code>). Still, wall impacts stayed at <span class="mono">0/0/6</span> (and <span class="mono">0/1/27</span> on <code>01–03</code>) due to distractors and camera distance. The app therefore keeps the stable <strong>Original Model</strong> locally on <code>Raw</code> until the 37 hard frames are annotated, distractor-focused retraining finishes, and a fresh <code>Holdout</code> test passes.',
    'המודל החדש שיפר בחדות את זיהוי הכדור בתמונות בסביבה חדשה (<span class="mono">31.9%</span> ← <span class="mono">82.9% AP@50</span> למחלקת הכדור בלבד ב־<code>YouTube 04</code>, ו־<span class="mono">99.12% mAP@50</span> ממוצע ל־3 המחלקות באימות), ובדיקת <code>Kalman + Recovery</code> עליו ביטלה מגע שווא (<span class="mono">4/0/2</span>, <span class="mono">F1 80.0%</span> ב־<code>YouTube 04</code>), אך פגיעות הקיר נותרו <span class="mono">0/0/6</span> (וב־<code>01–03</code> ירדו ל־<span class="mono">0/1/27</span>) עקב מסיחי רקע וספי מרחק לקיר. לכן האפליקציה ממשיכה להריץ מקומית את <strong>המודל המקורי</strong> היציב עם <code>Raw</code> עד להשלמת תיוג 37 הפריימים הקשים, אימון ממוקד נגד מסיחים ומעבר מבחן <code>Holdout</code> חדש.': 'The New Model sharply improved static-image ball detection in an unseen scene (<span class="mono">31.9%</span> → <span class="mono">82.9% AP@50</span> for the ball class alone on <code>YouTube 04</code>, and <span class="mono">99.12% mAP@50</span> mean across all 3 classes on Val), while the <code>Kalman + Recovery</code> check eliminated a false contact (<span class="mono">4/0/2</span>, <span class="mono">F1 80.0%</span> on <code>YouTube 04</code>). Still, wall impacts stayed at <span class="mono">0/0/6</span> (and <span class="mono">0/1/27</span> on <code>01–03</code>) due to distractors and camera distance. The app therefore keeps the stable <strong>Original Model</strong> locally on <code>Raw</code> until the 37 hard frames are annotated, distractor-focused retraining finishes, and a fresh <code>Holdout</code> test passes.',
    // ===== CHAPTER 10 (Next Steps & Product Vision) =====
    '10 · סיכום ביצוע וחזון המשך': '10 · Delivered Vision & Next Horizon',
    'החזון שהפך למימוש — והשלב הבא': 'Vision Delivered — And What Comes Next',
    'שלושת צירי החזון שהוגדרו בתחילת המחקר הוטמעו ונמדדו במלואם בשלבים <span class="mono">28–29</span> (היתוך אודיו, תשתית <code>ONNX Runtime</code> ומאמן מבוסס רצפים). בכל כרטיסייה מוצג מה שכבר עובד היום לצד צעד ההמשך הטבעי הבא.': 'All three vision pillars defined earlier in the research have now been implemented and benchmarked in Stages <span class="mono">28–29</span> (audio fusion, <code>ONNX Runtime</code>, and sequence-based coaching). Each card summarizes what is live today alongside the next natural horizon.',
    'Phase A · ✓ הוטמע בשלב 28': 'Phase A · ✓ Shipped in Stage 28',
    'היתוך אודיו (<code>Audio Peaks</code>) ופריצת תקרת הקיר': 'Audio Fusion (<code>Audio Peaks</code>) &amp; Wall Ceiling Breakthrough',
    'שחזור פגיעות קיר מאותות קול (<code>v3-E7</code>) הוטמע עם 3 שערי הקשחה והקפיץ את YouTube ל־<span class="mono">84.4% F1</span> בקיר ו־<span class="mono">79.3% F1</span> בזיווג (<span class="mono">0</span> רגרסיה בבית). <strong>המשך:</strong> סבב אימון <code>v3</code> על פריימים קשים, כדורים קטנים ואוגמנטציות.': 'Acoustic wall-impact recovery (<code>v3-E7</code>) shipped with 3 anti-FP gates, lifting YouTube to <span class="mono">84.4% F1</span> on walls and <span class="mono">79.3% F1</span> on pairing (<span class="mono">0</span> indoor regression). <strong>Next:</strong> data-driven <code>v3</code> retrain on hard frames, small balls, and augmentations.',
    'Phase B · ✓ הוטמע בשלבים 29–31': 'Phase B · ✓ Shipped in Stages 29–31',
    'תשתית <code>ONNX / TensorRT FP16</code> והאצת קצה (Edge ML)': '<code>ONNX / TensorRT FP16</code> &amp; Edge ML Acceleration',
    'הגלאי יוצא ל־<code>ONNX</code> ו־<code>TensorRT FP16</code> עם קדם־עיבוד <span class="mono">LUT</span> וחפיפת פייפליין + <span class="mono">POSE_STRIDE=3</span>: עד <span class="mono">36.3 ms</span> (<span class="mono">27.1 FPS</span>, פי <span class="mono">1.86×</span> מ־<code>LocalDetector</code>). <strong>המשך:</strong> הטמעת מצלמת אימון חיה מעל <bdi dir="ltr">WebSocket</bdi>, מצב <bdi dir="ltr">RTX Tensor Cores</bdi> והקלטת סשן חי לניתוח עומק.': 'Exported to <code>ONNX</code> &amp; <code>TensorRT FP16</code> with fast <span class="mono">LUT</span> preprocessing, pipeline overlap, and <span class="mono">POSE_STRIDE=3</span>: down to <span class="mono">36.3 ms</span> (<span class="mono">27.1 FPS</span>, <span class="mono">1.86×</span> faster than <code>LocalDetector</code>). <strong>Next:</strong> Live Camera Coach over <bdi dir="ltr">WebSocket</bdi>, <bdi dir="ltr">RTX Tensor Core</bdi> mode &amp; live session recording.',
    'Phase C · ✓ הוטמע בשלב 29': 'Phase C · ✓ Shipped in Stage 29',
    'מאמן טניס חכם מבוסס רצפים (AI Coaching)': 'Sequence-Based AI Tennis Coach (AI Coaching)',
    'הוטמע מנוע ניתוח רצפים (<code>coaching/sequence.py</code>) המפלח אוטומטית לראלים ומודד יציבות קצב, עקביות פגיעות בקיר (חזותיות בלבד) ומגמות יציבה מבוססות Pose. <strong>המשך:</strong> תיוג מאמני טניס ומעקב התקדמות לאורך אימונים.': 'Shipped deterministic sequence analytics (<code>coaching/sequence.py</code>) for rally segmentation, tempo stability, visual wall-placement consistency, and pose-gated posture trends. <strong>Next:</strong> coach-annotated drills and multi-session progress tracking.',
    '10 · המשך הפיתוח וחזון המוצר': '10 · Next Steps & Product Vision',
    'מהמעבדה למגרש: המשך העבודה והחזון למימוש': 'From Lab to Court: Next Steps & Product Vision',
    'כיווני הפיתוח הבאים של המערכת לאחר ייצוב הגלאי: בראשם האצת קצה לעיבוד חי בזמן האימון, ולצדה שילוב אותות קול ומעקב רצף לכדורים מהירים ומאמן טניס חכם מבוסס רצפים.': 'Next engineering directions after detector stabilization: led by real-time edge acceleration during live practice, alongside acoustic impact fusion and sequence tracking for fast balls and a sequence-based AI tennis coach.',
    'חזון למימוש': 'Product Vision',
    'Phase D · מולטי־מודאלי': 'Phase D · Multimodal',
    'איחוד שמע ואימות TrackNet': 'Audio Peak Fusion & TrackNet',
    'היתוך אותות קול (<code>Audio Peaks</code>) לאימות מדויק של פגיעת הכדור במחבט ובקיר, ואימון רשת רצף (<code>TrackNet</code>) לכדורים מהירים לצד זיהוי השחקן והמחבט.': 'Fuse acoustic impact peaks (<code>Audio Peaks</code>) to verify racket and wall contact timing, paired with a domain-trained <code>TrackNet</code> sequence tracker for fast balls alongside player and racket detection.',
    'Phase E · יעד מרכזי בחזון': 'Phase E · Primary Vision Target',
    'עיבוד קצה ומצלמת אימון חיה (Edge ML)': 'Edge Processing & Live Practice Camera (Edge ML)',
    'המרת הגלאי המקומי ל־<code>TensorRT / ONNX Runtime</code> על חומרת הקצה (<code>GPU/NPU</code>) ב־<span class="mono">30–60 FPS</span>, לעיבוד חלונות זמן תוך כדי צילום חי ומשוב מיידי בין ראלים.': 'Compile the local detector to <code>TensorRT / ONNX Runtime</code> on edge hardware (<code>GPU/NPU</code>) at <span class="mono">30–60 FPS</span>, processing sliding windows during live camera capture for instant between-rally feedback.',
    'Phase F · חזון מוצר': 'Phase F · Product Vision',
    'מאמן טניס אישי חכם מבוסס רצפים (AI Coaching)': 'Sequence-Based Personal AI Tennis Coach (AI Coaching)',
    'תיוג מקצועי של מאמני טניס ומודל משוב טמפורלי על רצף התנועה לשיפור טכניקת החבטה, יציבות הרגליים, עקביות אזורי הפגיעה בקיר וקצב הראלי.': 'Professional tennis-coach annotations and a temporal sequence feedback model analyzing stroke mechanics, footwork stability, wall-placement consistency, and rally tempo.',
    'מקורות: נתוני הדוח ההיסטורי ו־<code>artifacts/</code> · <a href="stages/23-tracknet/summary.json">נתוני ניסוי TrackNet</a> · <a href="#top">חזרה למעלה ↑</a>': 'Sources: historical report data &amp; <code>artifacts/</code> · <a href="stages/23-tracknet/summary.json">TrackNet Experiment Data</a> · <a href="#top">Back to top ↑</a>',
    // ===== STAGE 28 (Audio Peaks v3-E7 + Adjacent Pose v3-E4) =====
    'שלב 28': 'Stage 28',
    'היתוך אודיו (Audio Peaks · <span class="mono">v3-E7</span>) לשחזור פגיעות קיר ו־Pose סמוך (<span class="mono">v3-E4</span>)': 'Audio Fusion (Audio Peaks · <span class="mono">v3-E7</span>) for Wall-Impact Recovery &amp; Adjacent Pose (<span class="mono">v3-E4</span>)',
    '<strong>איך הניסוי עבד:</strong> לאחר שסדרת ניסויי Ablation (<code>v3-E1</code>, <code>E2</code>, <code>E3</code>, <code>E6</code>) הראתה ש־<span class="mono">66.7%</span> מהחמצות הקיר ב־YouTube הן פערי זיהוי כדור מוחלטים שתיקונים היוריסטיים ו־TrackNet אינם פותרים, נבחן מקור אות שני בלתי־תלוי בפיקסלים — <strong>פיקים חדים בפס הקול (Audio Peaks)</strong>. באמצעות <code>ffmpeg</code> + <code>numpy</code> בלבד (פחות מ־<span class="mono">0.2</span> שניות לסרטון, ללא GPU וללא ספריות נוספות) חולצה עקומת התקף־אודיו (<bdi dir="ltr">Positive Spectral Flux</bdi>) בתדרי פגיעת כדור (<span class="mono">300–4500 Hz</span>) עם חיסור רקע מתגלגל (<span class="mono">160 ms</span>) לדיכוי דיבור ומוזיקה. המנגנון (<code>src/tennis_ai_coach/events/audio_wall.py</code>) מופעל <strong>רק תחת שער הגנה לקירות מרוחקים</strong> (<code>wall_coverage_ratio &lt; 0.42</code> - אפס הרצה ואפס שינוי בבית), ורק עבור חבטות שנותרו ללא פגיעת קיר חזותית: בחלון המעוף שאחרי המגע (<span class="mono">0.20–0.75 s</span> ועד <span class="mono">0.15 s</span> לפני החבטה הבאה) מאותר פיק האודיו החד ביותר שעובר <code>z &gt;= 2.0</code>, בכפוף לשני שערי הקשחה למניעת זיהויי שווא ממגע מחבט על כדור חוזר: פסילת כדור היורד מטה מיד אחרי המגע (<code>dy &gt; 0</code> בחלון <span class="mono">0.12 s</span>) ואימות קיום פיק אודיו ברגע המגע עצמו (<code>z_contact &gt;= 1.2</code> בטווח <code>[c-2, c+5]</code>). במקביל הוטמע <code>v3-E4</code> (גיבוי חלון Pose סמוך <code>c_frame ± 3</code> ל־<code>missing_pose</code> / <code>narrow_shoulders</code>, שהעלה את סיווג החבטות ב־GT ל־<span class="mono">68/69</span>, <span class="mono">98.6%</span> ו־<span class="mono">100%</span> ב־<code>session07</code> וב־YouTube).': '<strong>How the experiment worked:</strong> After the <code>v3</code> ablation series (<code>v3-E1</code>, <code>E2</code>, <code>E3</code>, <code>E6</code>) proved that <span class="mono">66.7%</span> of YouTube wall misses are complete ball-detection gaps unsolvable by heuristics or TrackNet, we tested a pixel-independent second modality — <strong>sharp acoustic transients (Audio Peaks)</strong>. Using only <code>ffmpeg</code> + <code>numpy</code> (&lt; <span class="mono">0.2 s</span> per video, no GPU, no extra packages), we extract a <bdi dir="ltr">Positive Spectral Flux</bdi> onset curve in the ball-impact band (<span class="mono">300–4500 Hz</span>) with rolling background subtraction (<span class="mono">160 ms</span>) to suppress speech and music. The detector (<code>src/tennis_ai_coach/events/audio_wall.py</code>) runs <strong>only under the distant-wall gate</strong> (<code>wall_coverage_ratio &lt; 0.42</code> — zero execution and zero change indoors) and only for strokes still lacking a visual wall impact: within the post-contact flight window (<span class="mono">0.20–0.75 s</span>, capped <span class="mono">0.15 s</span> before the next stroke) it picks the sharpest peak above <code>z &gt;= 2.0</code>, guarded by two anti-FP hardening gates against false contacts on returning balls: rejecting downward ball motion right after contact (<code>dy &gt; 0</code> in <span class="mono">0.12 s</span>) and requiring an acoustic peak at contact itself (<code>z_contact &gt;= 1.2</code> within <code>[c-2, c+5]</code>). In parallel, <code>v3-E4</code> added an adjacent Pose window fallback (<code>c_frame ± 3</code> for <code>missing_pose</code> / <code>narrow_shoulders</code>), lifting GT stroke classification to <span class="mono">68/69</span> (<span class="mono">98.6%</span>; <span class="mono">100%</span> on <code>session07</code> and YouTube).',
    'קבוצת מבחן (<bdi dir="ltr" class="mono">±5</bdi> פ׳)': 'Benchmark Split (<bdi dir="ltr" class="mono">±5</bdi> fr)',
    'לפני · וידאו בלבד (<bdi dir="ltr" class="mono">v2</bdi>)': 'Before · Video Only (<bdi dir="ltr" class="mono">v2</bdi>)',
    'אחרי · וידאו + אודיו (<bdi dir="ltr" class="mono">v3-E7</bdi>)': 'After · Video + Audio (<bdi dir="ltr" class="mono">v3-E7</bdi>)',
    'השינוי': 'Delta',
    'סשנים בבית': 'Indoor Sessions',
    '7 סרטונים · פגיעות קיר (שער הגנה)': '7 videos · Wall impacts (safety gate)',
    '<bdi dir="ltr">44</bdi> אמת · <bdi dir="ltr">2</bdi> שווא': '<bdi dir="ltr">44</bdi> TP · <bdi dir="ltr">2</bdi> FP',
    '0 רגרסיה': '0 Regression',
    '<bdi dir="ltr" class="mono">session07</bdi> (ביתי שמור)': '<bdi dir="ltr" class="mono">session07</bdi> (Indoor Holdout)',
    'Holdout · פגיעות קיר': 'Holdout · Wall impacts',
    '<bdi dir="ltr">6/8</bdi> אמת · <bdi dir="ltr">0</bdi> שווא': '<bdi dir="ltr">6/8</bdi> TP · <bdi dir="ltr">0</bdi> FP',
    '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · פגיעות קיר': '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · Wall Impacts',
    '33 פגיעות מתויגות': '33 labeled impacts',
    '<bdi dir="ltr">19/33</bdi> (<bdi dir="ltr">57.6%</bdi>) · <bdi dir="ltr">2</bdi> שווא': '<bdi dir="ltr">19/33</bdi> (<bdi dir="ltr">57.6%</bdi>) · <bdi dir="ltr">2</bdi> FP',
    '<bdi dir="ltr">27/33</bdi> (<bdi dir="ltr">81.8%</bdi>) · <bdi dir="ltr">4</bdi> שווא': '<bdi dir="ltr">27/33</bdi> (<bdi dir="ltr">81.8%</bdi>) · <bdi dir="ltr">4</bdi> FP',
    '<bdi dir="ltr">+8</bdi> פגיעות אמת': '<bdi dir="ltr">+8</bdi> true impacts',
    '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · זיווג חבטה–קיר': '<bdi dir="ltr" class="mono">YouTube 01–04</bdi> · Shot–Wall Pairing',
    '31 זוגות מתויגים': '31 labeled pairs',
    '<bdi dir="ltr">16/31</bdi> (<bdi dir="ltr">51.6%</bdi>) · <bdi dir="ltr">1</bdi> שווא': '<bdi dir="ltr">16/31</bdi> (<bdi dir="ltr">51.6%</bdi>) · <bdi dir="ltr">1</bdi> FP',
    '<bdi dir="ltr">23/31</bdi> (<bdi dir="ltr">74.2%</bdi>) · <bdi dir="ltr">4</bdi> שווא': '<bdi dir="ltr">23/31</bdi> (<bdi dir="ltr">74.2%</bdi>) · <bdi dir="ltr">4</bdi> FP',
    '<bdi dir="ltr">+7</bdi> זוגות אמת': '<bdi dir="ltr">+7</bdi> true pairs',
    '<bdi dir="ltr" class="mono">YouTube 04</bdi> (מבחן שמור!)': '<bdi dir="ltr" class="mono">YouTube 04</bdi> (Holdout!)',
    'Holdout · קיר וזיווג (6 פגיעות)': 'Holdout · Wall &amp; Pairing (6 impacts)',
    '<bdi dir="ltr">2/6</bdi> (<bdi dir="ltr">33.3%</bdi>) · <bdi dir="ltr">0</bdi> שווא': '<bdi dir="ltr">2/6</bdi> (<bdi dir="ltr">33.3%</bdi>) · <bdi dir="ltr">0</bdi> FP',
    '<bdi dir="ltr">4/6</bdi> (<bdi dir="ltr">66.7%</bdi>) · <bdi dir="ltr">0</bdi> שווא': '<bdi dir="ltr">4/6</bdi> (<bdi dir="ltr">66.7%</bdi>) · <bdi dir="ltr">0</bdi> FP',
    'פי 2 זיהוי · <bdi dir="ltr">0</bdi> שווא': '2× Recall · <bdi dir="ltr">0</bdi> FP',
    'סה״כ כל 11 סרטוני ה־GT': 'All 11 GT Videos Total',
    'פגיעות קיר · זיווג חבטה–קיר': 'Wall impacts · Shot–wall pairing',
    '<bdi dir="ltr">63</bdi> קיר · <bdi dir="ltr">48</bdi> זוגות': '<bdi dir="ltr">63</bdi> walls · <bdi dir="ltr">48</bdi> pairs',
    '<bdi dir="ltr">71</bdi> קיר · <bdi dir="ltr">55</bdi> זוגות': '<bdi dir="ltr">71</bdi> walls · <bdi dir="ltr">55</bdi> pairs',
    '<bdi dir="ltr">+8</bdi> קיר · <bdi dir="ltr">+7</bdi> זוגות': '<bdi dir="ltr">+8</bdi> walls · <bdi dir="ltr">+7</bdi> pairs',
    '<strong>שקיפות ומגבלות:</strong> אות האודיו מספק את <strong>התזמון המדויק של הפגיעה בקיר</strong> ואת <strong>חישוב מהירות הכדור (<span class="mono">km/h</span>)</strong> — המאפשרים זיווג מלא של החבטה (<code>wall_impact_source = "audio_peak"</code>). לגבי מיקום הפגיעה על מפת החום (<code>wall_x, wall_y</code>): המערכת משתמשת במיקום כדור חזותי אמיתי רק אם קיימת תצפית כדור בתוך הקיר המכויל בטווח <code>±3</code> פריימים ומעל גבול הפרדת הרצפה (<code>v &lt;= 0.85</code>); אם הכדור נעלם לגמרי בווידאו או נמצא בשולי הרצפה/מחבט, <code>wall_x, wall_y</code> נשארים <code>None</code> כדי שלא תצויר נקודה מומצאת על מפת החום. בסרטון ללא פס קול (או עם מוזיקת רקע חזקה), המנגנון מדלג בצורה חלקה וחוזר להתנהגות הווידאו הרגילה.': '<strong>Transparency &amp; Limits:</strong> The audio signal provides <strong>exact wall-impact timing</strong> and <strong>ball speed (<span class="mono">km/h</span>)</strong> — enabling full stroke pairing (<code>wall_impact_source = "audio_peak"</code>). For heatmap coordinates (<code>wall_x, wall_y</code>), the system uses a real visual ball observation inside the calibrated wall within <code>±3</code> frames and above the floor boundary (<code>v &lt;= 0.85</code>); if the ball is completely missing or near the floor/racket edge, <code>wall_x, wall_y</code> remain <code>None</code> so no fabricated point is plotted. On silent clips (or loud background music), the module gracefully falls back to video-only behavior.',
    '<strong>השורה התחתונה (ההישג):</strong> <span class="mono">v3-E7</span> הוא הניסוי היחיד בסדרת v3 שעבר את כל קריטריוני ה־Go/No-Go בהפרש גדול — קפיצה של <span class="mono">+14.0% F1</span> בפגיעות קיר ב־YouTube ו־<span class="mono">+30.0% F1</span> במבחן השמור <code>youtube_04</code> עם <span class="mono">0 FP</span> ו־<span class="mono">0</span> רגרסיה בסשן הביתי.': '<strong>Bottom Line (Achievement):</strong> <span class="mono">v3-E7</span> is the only experiment in the v3 series to pass every Go/No-Go gate by a wide margin — jumping <span class="mono">+14.0% F1</span> on YouTube wall impacts and <span class="mono">+30.0% F1</span> on the held-out <code>youtube_04</code> clip with <span class="mono">0 FP</span> and <span class="mono">0</span> indoor regression.',
    '<strong>הגבול:</strong> דורש פס קול עם צליל פגיעה מובחן; אינו מספק קואורדינטת <code>(x, y)</code> למפת החום כאשר הכדור נעדר לחלוטין מהווידאו סביב רגע הפגיעה.': '<strong>Boundary:</strong> Requires an audio track with a distinct impact transient; does not provide heatmap <code>(x, y)</code> coordinates when the ball is completely absent from video around impact.',
    // ===== STAGE 29 (ONNX Runtime Edge ML + Sequence Coaching) =====
    '<span class="subnav-idx">A</span> יומן 33 שלבים': '<span class="subnav-idx">A</span> 33-Stage Log',
    'שלב 29': 'Stage 29',
    'מעבר לתשתית <span class="mono">ONNX Runtime</span> (Edge ML) ומאמן חכם מבוסס רצפים': 'Migration to <span class="mono">ONNX Runtime</span> (Edge ML) &amp; Sequence-Based AI Coach',
    '<strong>למה עברנו לתשתית ONNX Runtime:</strong> במבנה הקודם (<code>LocalDetector</code>), כל פריים ווידאו נשלח כבייט־מערך BGR גולמי על גבי IPC pipe לתהליך PyTorch משנה נפרד — תקורה שגזלה כ־<span class="mono">24 ms</span> בכל פריים (מעל שליש מזמן ההסקה ב־GPU) ודרשה טעינת PyTorch מלאה גם בענן. כדי לקרב את המערכת לעיבוד מהיר וקל יותר הן בחומרת קצה מקומית והן בענן, יוצא המודל המאומן <code>rfdetr_small_hard_frames_v2</code> לקובץ <code>rfdetr_small_v2.onnx</code> (<span class="mono">124.1 MB</span>, opset 17) ונבנה <code>OnnxDetector</code> (<code>src/tennis_ai_coach/detection/onnx_detector.py</code>) שרץ ישירות בתוך תהליך השרת עם בחירת Provider אוטומטית (<code>TensorRT → CUDA → CPU</code>), תמיכה ב־<code>threshold</code> override ל־<code>Wall-Crop</code>, והורדה לפי דרישה בענן (<code>DETECTOR_MODE=onnx</code> ב־Hugging Face Spaces). במקביל נוסף מודול <strong>מאמן מבוסס רצפים</strong> (<code>src/tennis_ai_coach/coaching/sequence.py</code>) המפלח אוטומטית את הסשן לראלים ומפיק מגמות קצב, עקביות פגיעות על הקיר (מפגיעות חזותיות בלבד) ומגמות יציבה מבוססות Pose.': '<strong>Why we migrated to ONNX Runtime:</strong> In the previous setup (<code>LocalDetector</code>), every video frame was serialized as raw BGR bytes over an IPC pipe to a separate PyTorch subprocess — adding ~<span class="mono">24 ms</span> overhead per frame (over a third of GPU inference time) and requiring full PyTorch loading in the cloud. To move toward lightweight, low-latency inference both locally and in the cloud, we exported the trained <code>rfdetr_small_hard_frames_v2</code> model to <code>rfdetr_small_v2.onnx</code> (<span class="mono">124.1 MB</span>, opset 17) and built <code>OnnxDetector</code> (<code>src/tennis_ai_coach/detection/onnx_detector.py</code>) running in-process with automatic provider selection (<code>TensorRT → CUDA → CPU</code>), <code>Wall-Crop</code> threshold overrides, and on-demand cloud weight loading (<code>DETECTOR_MODE=onnx</code> on Hugging Face Spaces). In parallel, we added a <strong>sequence-based AI coaching module</strong> (<code>src/tennis_ai_coach/coaching/sequence.py</code>) for rally segmentation, tempo drift, visual wall-placement consistency, and pose-gated posture trends.',
    'תצורת הרצה (<code>home-session.mp4</code>)': 'Runtime Config (<code>home-session.mp4</code>)',
    'זמן לפריים (<bdi dir="ltr" class="mono">p50</bdi>)': 'Frame Latency (<bdi dir="ltr" class="mono">p50</bdi>)',
    'קצב (<bdi dir="ltr" class="mono">FPS</bdi>)': 'Throughput (<bdi dir="ltr" class="mono">FPS</bdi>)',
    'שיפור מהירות ושקילות': 'Speedup &amp; Equivalence',
    'קו בסיס מקומי · GTX 1660 SUPER': 'Local baseline · GTX 1660 SUPER',
    'קו בסיס': 'Baseline',
    'הרצה ישירה ללא IPC · 30 פריימים': 'In-process without IPC · 30 frames',
    '1.59× מהיר יותר': '1.59× faster',
    'הפרש ממוצע: <bdi dir="ltr" class="mono">0.067</bdi>': 'Mean delta: <bdi dir="ltr" class="mono">0.067</bdi>',
    'מול <bdi dir="ltr">373.0 ms</bdi> ב־PyTorch CPU · 20 פריימים': 'vs. <bdi dir="ltr">373.0 ms</bdi> PyTorch CPU · 20 frames',
    '1.14× מהיר יותר': '1.14× faster',
    'הפרש ממוצע: <bdi dir="ltr" class="mono">0.100</bdi>': 'Mean delta: <bdi dir="ltr" class="mono">0.100</bdi>',
    '<strong>השורה התחתונה (ההישג):</strong> מעבר ל־<code>ONNX Runtime</code> קיצץ <span class="mono">~37%</span> מזמן ההסקה ב־GPU מקומי (<span class="mono">1.59×</span>, עד <span class="mono">24.3 FPS</span>) ו־<span class="mono">1.14×</span> ב־CPU ללא פגיעה בזיהוי, והופעל כברירת המחדל בענן ב־Hugging Face Spaces לצד שכבת האימון מבוססת הרצפים.': '<strong>Bottom Line (Achievement):</strong> Migrating to <code>ONNX Runtime</code> cut local GPU latency by <span class="mono">~37%</span> (<span class="mono">1.59×</span>, reaching <span class="mono">24.3 FPS</span>) and sped up CPU inference by <span class="mono">1.14×</span> with minimal detection delta, and is now enabled by default on Hugging Face Spaces alongside sequence-based coaching.',
    '<strong>הגבול:</strong> ב־<code>Python 3.14</code> המקומי <code>onnxruntime-gpu 1.32</code> דורש <code>CUDA 13</code>; הרצת ה־GPU המואצת ב־<code>CUDA 12</code> דורשת <code>Python 3.11</code> (<code>onnxruntime-gpu 1.20.2</code>), ולכן מקומית נשמר גיבוי <code>local</code> זמין.': '<strong>Boundary:</strong> On local <code>Python 3.14</code>, <code>onnxruntime-gpu 1.32</code> requires <code>CUDA 13</code>; accelerated <code>CUDA 12</code> GPU inference uses <code>Python 3.11</code> (<code>onnxruntime-gpu 1.20.2</code>), so local <code>local</code> mode remains available as a safe fallback.',
    // ===== STAGE 30 (Pipeline Overlap + POSE_STRIDE=3 + Contact Pose Backfill) =====
    'שלב 30': 'Stage 30',
    'האצת פייפליין מקצה לקצה: חפיפת <bdi dir="ltr">GPU/CPU</bdi>, <span class="mono">POSE_STRIDE=3</span> והשלמת מגע מדויקת': 'End-to-End Pipeline Speedup: <bdi dir="ltr">GPU/CPU</bdi> Overlap, <span class="mono">POSE_STRIDE=3</span> &amp; Exact Contact Backfill',
    '<strong>אבחון צוואר הבקבוק המקומי:</strong> במדידת הרצה מלאה על <code>GTX 1660 SUPER</code> (<span class="mono">1,035</span> פריימים ב־<span class="mono">219</span> שניות, <span class="mono">211 ms/frame</span>), כרטיס המסך היה בניצולת של <span class="mono">37%</span> בלבד. פירוק הזמנים חשף שתי סיבות: (א) <code>MediaPipe Pose</code> רץ על ה־CPU בכל פריים (<span class="mono">~145 ms</span>); (ב) התנאי <code>video_reader is None</code> ב־<code>pipeline.py</code> השבית את חפיפת ה־<code>ThreadPoolExecutor</code> בהעלאות וידאו מהאפליקציה (<code>ProgressiveVideoReader</code>), כך ש־GPU ו־CPU רצו בטור.': '<strong>Local Bottleneck Diagnosis:</strong> Full-pipeline profiling on <code>GTX 1660 SUPER</code> (<span class="mono">1,035</span> frames in <span class="mono">219s</span>, <span class="mono">211 ms/frame</span>) showed only <span class="mono">37%</span> GPU utilization due to two causes: (a) <code>MediaPipe Pose</code> ran on CPU every single frame (<span class="mono">~145 ms</span>), and (b) the <code>video_reader is None</code> guard in <code>pipeline.py</code> disabled <code>ThreadPoolExecutor</code> overlap during uploaded video streams (<code>ProgressiveVideoReader</code>), forcing GPU &amp; CPU execution into serial order.',
    '<strong>הפתרון ההנדסי:</strong> (1) הופעלה חפיפה בטוחה בין קריאת הפריימים ב־thread הראשי להרצת הגלאי ב־worker thread יחיד גם בהעלאות וידאו; (2) הוגדרה דגימת שלד <span class="mono">POSE_STRIDE=3</span> (כל 3 פריימים, עם שמירת שלד רציף על ה־overlay למניעת ריצוד); (3) נוספה השלמה נקודתית (<code>_backfill_contact_poses</code> + <code>predict_image</code> במצב <code>IMAGE</code>) אך ורק בפריימי המגע שדולגו לפני סיווג <bdi dir="ltr">FH/BH</bdi> ו־<code>sequence_coaching</code>.': '<strong>Engineering Fix:</strong> (1) Enabled safe overlap between main-thread sequential frame decoding and single-worker detector inference for <code>ProgressiveVideoReader</code> uploads; (2) introduced <span class="mono">POSE_STRIDE=3</span> sampling (running CPU Pose every 3rd frame while reusing the last pose on intermediate overlay frames); (3) added exact contact-frame Pose backfill (<code>_backfill_contact_poses</code> + <code>predict_image</code> in <code>IMAGE</code> mode) before <bdi dir="ltr">FH/BH</bdi> classification and <code>sequence_coaching</code>.',
    '<strong>התוצאה (597 פריימי 1080×1920):</strong> הרצות ה־Pose ירדו מ־<span class="mono">597</span> ל־<strong class="mono">204</strong> (<span class="mono">13.3s</span> בלבד שחופפות מאחורי הגלאי), עם <strong>אפס רגרסיה</strong> בכל <span class="mono">9/9</span> החבטות, סיווג ה־<bdi dir="ltr">FH/BH</bdi> ופגיעות הקיר (<code>test_pipeline_pose_stride.py</code>).': '<strong>Result (597 frames · 1080×1920):</strong> Pose inferences dropped from <span class="mono">597</span> to <strong class="mono">204</strong> (<span class="mono">13.3s</span> total, overlapped behind the detector), with <strong>zero regression</strong> across all <span class="mono">9/9</span> strokes, <bdi dir="ltr">FH/BH</bdi> labels, and wall impacts (<code>test_pipeline_pose_stride.py</code>).',
    '<strong>הגבול:</strong> בהשוואה ל־<code>POSE_STRIDE=1</code>, שלד התצוגה החזותי בפריימי ביניים שאינם רגע מגע ממוחזר מ־<span class="mono">1–2</span> פריימים קודמים (~<span class="mono">66 ms</span>), אך מדידות הביומכניקה ברגעי החבטה מדויקות לחלוטין.': '<strong>Boundary:</strong> Visual skeleton overlays on non-contact intermediate frames reuse the pose from <span class="mono">1–2</span> frames earlier (~<span class="mono">66 ms</span>), while contact-moment biomechanics remain 100% measured.',
    // ===== STAGE 31 (TensorRT FP16 + LUT Preprocess + Live Camera WebSocket Beta) =====
    'שלב 31': 'Stage 31',
    'אופטימיזציית <span class="mono">TensorRT FP16</span> וקדם־עיבוד <span class="mono">LUT</span>': '<span class="mono">TensorRT FP16</span> Optimization &amp; Fast <span class="mono">LUT</span> Preprocessing',
    '<strong>האצת <bdi dir="ltr">GPU</bdi> ב־<code>TensorRT FP16</code> וטבלת חיפוש מהירה (<span class="mono">LUT</span>):</strong> הותקנו ספריות <code>tensorrt-cu12-libs</code> ב־<code>.venv-rfdetr-train</code>, והגלאי (<code>OnnxDetector</code>) שודרג לעבודה עם מנוע <code>TensorRT</code> בחצי־דיוק (<code>FP16</code>) שמבצע חישובים קצרים ומהירים יותר על כרטיס המסך. בהפעלה הראשונה נבנה ונשמר מטמון מנוע חד־פעמי המותאם לכרטיס (<code>trt_cache</code> לדגם <code>sm75</code>), ובסביבות ללא תמיכה מתאימה קיים <bdi dir="ltr">soft fallback</bdi> אוטומטי (<code>TensorRT → CUDA → CPU</code>). במקביל, במקום לחשב מחדש את המרת הצבע והנרמול ב־CPU בכל פריים, שילבנו טבלת חיפוש מוכנה מראש (<code>_RGB_NORM_LUTS</code>) שקיצרה את הכנת התמונה מ־<span class="mono">14.6 ms</span> ל־<strong class="mono">6.86 ms</strong> — בדיוק זהה (הפרש נומרי <span class="mono">0.0</span>).': '<strong><code>TensorRT FP16</code> GPU Acceleration &amp; Fast <span class="mono">LUT</span> Preprocessing:</strong> Installed <code>tensorrt-cu12-libs</code> in <code>.venv-rfdetr-train</code> and upgraded <code>OnnxDetector</code> to run on <code>TensorRT</code> in half precision (<code>FP16</code>) for faster GPU compute. On first run, a one-time device-tuned engine cache (<code>trt_cache</code> for <code>sm75</code>) is saved, with an automatic soft fallback (<code>TensorRT → CUDA → CPU</code>) on unsupported machines or cloud servers. Meanwhile, replacing per-frame CPU color conversion and normalization with a precomputed lookup table (<code>_RGB_NORM_LUTS</code>) halved frame prep from <span class="mono">14.6 ms</span> to <strong class="mono">6.86 ms</strong> with identical accuracy (<span class="mono">0.0</span> numerical delta).',
    '<strong>התוצאה (60 פריימים מ־<code>home-session.mp4</code>):</strong> <code>TensorRT FP16</code> הגיע ל־<strong class="mono">36.3 ms</strong> (<strong class="mono">27.1 FPS</strong>, <code>p95: 42.8 ms</code>, <span class="mono">9/9</span> כדורים, <code>delta = 0.000</code>) — פי <strong class="mono">1.21×</strong> מ־CUDA FP32 (<span class="mono">44.1 ms</span>) ופי <strong class="mono">1.86×</strong> מ־<code>LocalDetector</code> IPC (<span class="mono">67.7 ms</span>).': '<strong>Result (60 frames · <code>home-session.mp4</code>):</strong> <code>TensorRT FP16</code> achieved <strong class="mono">36.3 ms</strong> (<strong class="mono">27.1 FPS</strong>, <code>p95: 42.8 ms</code>, <span class="mono">9/9</span> ball frames, <code>delta = 0.000</code>) — <strong class="mono">1.21×</strong> faster than CUDA FP32 (<span class="mono">44.1 ms</span>) and <strong class="mono">1.86×</strong> faster than <code>LocalDetector</code> IPC (<span class="mono">67.7 ms</span>).',
    '<strong>הגבול החומרתי:</strong> כרטיס <code>GTX 1660 SUPER</code> (ארכיטקטורת Turing ללא ליבות Tensor) נעצר בתקרת <span class="mono">~27 FPS</span> (לעומת <span class="mono">45–60 FPS</span> בכרטיסי <code>RTX</code>), והפעלה חי של <code>RF-DETR + Pose</code> על CPU בענן נותרת למצב הדגמה איטי (~<span class="mono">2–4 FPS</span>).': '<strong>Hardware Boundary:</strong> <code>GTX 1660 SUPER</code> (Turing without Tensor Cores) saturates around <span class="mono">~27 FPS</span> (vs. <span class="mono">45–60 FPS</span> on <code>RTX</code> GPUs), and live <code>RF-DETR + Pose</code> on cloud CPU remains a low-FPS preview (~<span class="mono">2–4 FPS</span>).',
    // ===== STAGE 32 (Near-Wall ByteTrack-2Stage Raw) =====
    'שלב 32': 'Stage 32',
    'ניסוי והטמעת <span class="mono">ByteTrack-2Stage (Raw)</span> המותנה לקירות קרובים (<span class="mono">coverage &gt;= 0.42</span>)': 'Near-Wall <span class="mono">ByteTrack-2Stage (Raw)</span> Ablation &amp; Production Integration (<span class="mono">coverage &gt;= 0.42</span>)',
    'קבוצת מבחן (<code>tol=5</code>, ויזואלי)': 'Test Group (<code>tol=5</code>, Visual)',
    '<code>Baseline</code> (<code>RF-DETR</code> בלבד)': '<code>Baseline</code> (<code>RF-DETR</code> only)',
    '<code>ByteTrack + RF-DETR</code> (קיר קרוב)': '<code>ByteTrack + RF-DETR</code> (Near Wall)',
    'שינוי': 'Delta',
    'סשנים ביתיים · <code>indoor_all_7</code>': 'Indoor Sessions · <code>indoor_all_7</code>',
    'מבחן שמור ביתי · <code>session07_holdout</code>': 'Indoor Holdout · <code>session07_holdout</code>',
    'קירות רחוקים · <code>youtube_all_4</code>': 'Distant Walls · <code>youtube_all_4</code>',
    '0 שינוי (מוגן)': '0 change (protected)',
    'מגעים · פגיעות קיר · זיווג': 'Contacts · Wall Impacts · Pairing',
    'פגיעות קיר (TP/FP/FN)': 'Wall Impacts (TP/FP/FN)',
    'שער הגנה מונע רגרסיה': 'Guard prevents regression',
    '<strong>למה הוספנו שכבת מעקב מעל <code>RF-DETR</code> ואיזו בעיה היא פתרה?</strong> גלאי <code>RF-DETR</code> לבדו בודק כל פריים בנפרד ונעול על סף ביטחון <span class="mono">0.50</span> — ולכן כשכדור מהיר נמרח בתנועה (<code>motion blur</code>) וביטחון הזיהוי שלו יורד ל־<span class="mono">0.15–0.49</span>, הגלאי זורק אותו ונוצרים "חורים" במסלול שגורמים להחמצת מגעים ופגיעות קיר. המטרה של <code>ByteTrack</code> מעל <code>RF-DETR</code> היא לחבר פריימים עוקבים ולאסוף את הזיהויים החלשים האלה <em>רק</em> כשהם ממשיכים מסלול כדור קיים, תוך שמירה על קואורדינטות <strong>Raw</strong> (ללא החלקת <code>Δvy</code>). בניסוי על 11 סרטוני ה־GT התגלה שב<strong>קירות רחוקים (<code>YouTube</code>)</strong> טווח הביטחון הנמוך רווי ברעש רקע (<strong>NO-GO</strong>), ולכן השכבה הופעלה רק ב<strong>קירות קרובים (<code>Indoor</code>, <code>coverage &gt;= 0.42</code>)</strong> — ופתרה את פערי הטשטוש בבית עם <strong>0 רגרסיה בחוץ</strong>.': '<strong>Why add a tracking layer above <code>RF-DETR</code> and what problem did it solve?</strong> Standalone <code>RF-DETR</code> inspects each frame independently at a <span class="mono">0.50</span> threshold—when a fast ball suffers <code>motion blur</code> and drops to <span class="mono">0.15–0.49</span>, it is discarded, leaving trajectory gaps that miss contacts and wall impacts. <code>ByteTrack</code> links consecutive frames and recovers those weak detections <em>only</em> when they continue an active ball track, while keeping <strong>Raw</strong> coordinates (no <code>Δvy</code> smoothing). Across all 11 GT videos, low-conf bands on <strong>distant walls (<code>YouTube</code>)</strong> proved too noisy (<strong>NO-GO</strong>), so the layer is gated strictly to <strong>near walls (<code>Indoor</code>, <code>coverage &gt;= 0.42</code>)</strong>—closing indoor motion-blur gaps with <strong>0 outdoor regression</strong>.',
    '<strong>הטמעה בייצור (<code>bytetrack_ball.py</code> + <code>pipeline.py</code>):</strong> <code>ByteTrackBallFilter</code> מופעל רק כאשר <code>wall_coverage_ratio &gt;= 0.42</code> באותו מעבר גלאי יחיד (<span class="mono">0 ms</span> תקורת GPU) — משלים סימטרי ל־<code>Wall-Crop</code> ו־<code>Audio Peaks</code> (<code>&lt; 0.42</code>).': '<strong>Production Integration (<code>bytetrack_ball.py</code> + <code>pipeline.py</code>):</strong> <code>ByteTrackBallFilter</code> activates only when <code>wall_coverage_ratio &gt;= 0.42</code> within the same single detector pass (<span class="mono">0 ms</span> GPU overhead)—a symmetric counterpart to <code>Wall-Crop</code> &amp; <code>Audio Peaks</code> (<code>&lt; 0.42</code>).',
    '<strong>אימות מלא:</strong> <span class="mono">20/20</span> בדיקות יחידה (<code>test_bytetrack_ball.py</code>) ו־<code>ruff</code> עברו; סך ה־GT (<code>all_11</code>) עלה ל־<span class="mono">C 74.6% · W 75.7% · P 64.1%</span>.': '<strong>Full Verification:</strong> <span class="mono">20/20</span> unit tests (<code>test_bytetrack_ball.py</code>) and <code>ruff</code> passed; overall visual GT (<code>all_11</code>) rose to <span class="mono">C 74.6% · W 75.7% · P 64.1%</span>.',
    // ===== STAGE 33 (Data-Centric RF-DETR Small v3 & Zero-Regression Gate) =====
    'שלב 33': 'Stage 33',
    'סבב אימון <span class="mono">RF-DETR Small v3</span> מונחה־נתונים (<span class="mono">68</span> פריימים קשים) והערכת <span class="mono">Zero-Regression Gate</span>': 'Data-Centric <span class="mono">RF-DETR Small v3</span> Retrain (<span class="mono">68</span> Hard Frames) &amp; <span class="mono">Zero-Regression Gate</span> Evaluation',
    '<strong>למה אימנו את <code>v3</code> ומה נבדק?</strong> כדי להעלים זיהויי שווא של נעליים, מטרות קיר סטטיות וכדורים כפולים בסרטונים חדשים ובצילום רוחב מבלי לשבור סשנים קיימים. מתוך סרטוני אימון ייעודיים נכרו ואושרו <span class="mono">68</span> פריימים קשים (<span class="mono">48</span> אימון / <span class="mono">20</span> אימות) שאוחדו למערך <code>youtube_hard_frames_combined_v3</code> (<span class="mono">222</span> תמונות אימון / <span class="mono">80</span> אימות), תוך שמירת המבחנים השמורים <code>session05</code>, <code>session07</code>, <code>youtube_04_test</code> ו־<code>youtube_07</code> נעולים לחלוטין. האימון ממשקלי Roboflow המקוריים (<code>v0</code>) עצר מוקדם באפוק <span class="mono">13/20</span> (<span class="mono">96.47% EMA mAP@50</span>), אך נמדד מול <code>v2</code> על כל 11 סרטוני ה־GT ועל 4 סרטוני עומס מסיחים.': '<strong>Why did we train <code>v3</code> and what was evaluated?</strong> To eliminate false-positive shoes, static wall targets, and duplicate balls in new and landscape clips without regressing existing sessions. From targeted training clips, <span class="mono">68</span> hard frames (<span class="mono">48</span> train / <span class="mono">20</span> val) were mined, approved, and merged into <code>youtube_hard_frames_combined_v3</code> (<span class="mono">222</span> train / <span class="mono">80</span> val), while keeping <code>session05</code>, <code>session07</code>, <code>youtube_04_test</code>, and <code>youtube_07</code> strictly sealed. Training from original Roboflow weights (<code>v0</code>) stopped early at epoch <span class="mono">13/20</span> (<span class="mono">96.47% EMA mAP@50</span>) and was benchmarked against <code>v2</code> across all 11 GT clips plus 4 decoy-stress videos.',
    '<strong>מקרא מדדי <bdi dir="ltr">F1</bdi> בטבלה (טווח <bdi dir="ltr" class="mono">±5</bdi> פריימים):</strong> <strong class="mono">C</strong> = מגעי מחבט · <strong class="mono">W</strong> = פגיעות קיר · <strong class="mono">P</strong> = זיווג חבטה–קיר.': '<strong><bdi dir="ltr">F1</bdi> Legend (<bdi dir="ltr" class="mono">±5</bdi> frames tolerance):</strong> <strong class="mono">C</strong> = Racket Contacts · <strong class="mono">W</strong> = Wall Impacts · <strong class="mono">P</strong> = Stroke–Wall Pairing.',
    'קבוצת מבחן (<code>tol=5</code>, מלא + אודיו)': 'Test Group (<code>tol=5</code>, Full + Audio)',
    '<code>v2</code> (ייצור פעיל)': '<code>v2</code> (Active Prod)',
    '<code>v3</code> (מועמד)': '<code>v3</code> (Candidate)',
    'שורה תחתונה': 'Bottom Line',
    'סשנים ביתיים · <code>indoor_all_7</code>': 'Indoor Sessions · <code>indoor_all_7</code>',
    'מגעים · פגיעות קיר · זיווג': 'Contacts · Wall Impacts · Pairing',
    'פגיעות קיר · זיווג': 'Wall Impacts · Pairing',
    '<bdi dir="ltr">0</bdi> שינוי (אפס רגרסיה)': '<bdi dir="ltr">0</bdi> change (Zero Regression)',
    'מבחן שמור YouTube · <code>youtube_04_test</code>': 'YouTube Holdout · <code>youtube_04_test</code>',
    '<strong>מבחן עומס מסיחים (ללא GT, סף <bdi dir="ltr" class="mono">conf &gt;= 0.50</bdi>, פחות = טוב יותר):</strong> <strong>נעליים</strong> = נעל שחקן שזוהתה ככדור · <strong>כדורים כפולים</strong> = פריימים שבהם זוהו <bdi dir="ltr">2+</bdi> כדורים יחד · <strong>נקודות קבועות</strong> = זיהויים חוזרים על אותה נקודה סטטית בקיר/ברקע.': '<strong>Decoy Stress Check (No GT, <bdi dir="ltr" class="mono">conf &gt;= 0.50</bdi>, lower = better):</strong> <strong>Shoes</strong> = player shoe misdetected as ball · <strong>Double balls</strong> = frames with <bdi dir="ltr">2+</bdi> balls detected · <strong>Static points</strong> = repeated false hits fixed on wall/background.',
    'סרטון מבחן (ללא GT)': 'Test Clip (No GT)',
    'שיפור': 'Improvement',
    'מסיחי קיר וגדר': 'Wall &amp; fence decoys',
    'רוחב חדש · לא נראה באימון': 'Unseen landscape · held out of train',
    '<code>YouTube 10 · ראלי 01</code> (רוחב)': '<code>YouTube 10 · Rally 01</code> (Landscape)',
    '<code>YouTube 10 · ראלי 08</code> (רוחב)': '<code>YouTube 10 · Rally 08</code> (Landscape)',
    '<code>YouTube 10 · ראלי 14</code> (רוחב)': '<code>YouTube 10 · Rally 14</code> (Landscape)',
    'כדורים כפולים: <bdi dir="ltr" class="mono">86</bdi>': 'Double balls: <bdi dir="ltr" class="mono">86</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">164</bdi>': 'Static points: <bdi dir="ltr" class="mono">164</bdi>',
    'כדורים כפולים: <strong class="mono"><bdi dir="ltr">3</bdi></strong>': 'Double balls: <strong class="mono"><bdi dir="ltr">3</bdi></strong>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">45</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">45</bdi></strong>',
    '<span class="badge badge-ok">כפולים <bdi dir="ltr">-96.5%</bdi></span><span class="badge badge-ok">קבועות <bdi dir="ltr">-72.6%</bdi></span>': '<span class="badge badge-ok">Double <bdi dir="ltr">-96.5%</bdi></span><span class="badge badge-ok">Static <bdi dir="ltr">-72.6%</bdi></span>',
    'נעליים: <bdi dir="ltr" class="mono">114</bdi>': 'Shoes: <bdi dir="ltr" class="mono">114</bdi>',
    'כדורים כפולים: <bdi dir="ltr" class="mono">144</bdi>': 'Double balls: <bdi dir="ltr" class="mono">144</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">175</bdi>': 'Static points: <bdi dir="ltr" class="mono">175</bdi>',
    'נעליים: <strong class="mono"><bdi dir="ltr">0</bdi></strong>': 'Shoes: <strong class="mono"><bdi dir="ltr">0</bdi></strong>',
    'כדורים כפולים: <strong class="mono"><bdi dir="ltr">65</bdi></strong>': 'Double balls: <strong class="mono"><bdi dir="ltr">65</bdi></strong>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">108</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">108</bdi></strong>',
    '<span class="badge badge-ok">נעליים <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">כפולים <bdi dir="ltr">-54.9%</bdi></span>': '<span class="badge badge-ok">Shoes <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">Double <bdi dir="ltr">-54.9%</bdi></span>',
    'נעליים: <bdi dir="ltr" class="mono">148</bdi>': 'Shoes: <bdi dir="ltr" class="mono">148</bdi>',
    'כדורים כפולים: <bdi dir="ltr" class="mono">103</bdi>': 'Double balls: <bdi dir="ltr" class="mono">103</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">127</bdi>': 'Static points: <bdi dir="ltr" class="mono">127</bdi>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">22</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">22</bdi></strong>',
    '<span class="badge badge-ok">נעליים <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">כפולים <bdi dir="ltr">-97.1%</bdi></span>': '<span class="badge badge-ok">Shoes <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">Double <bdi dir="ltr">-97.1%</bdi></span>',
    'נעליים: <bdi dir="ltr" class="mono">27</bdi>': 'Shoes: <bdi dir="ltr" class="mono">27</bdi>',
    'כדורים כפולים: <bdi dir="ltr" class="mono">164</bdi>': 'Double balls: <bdi dir="ltr" class="mono">164</bdi>',
    'נקודות קבועות: <bdi dir="ltr" class="mono">291</bdi>': 'Static points: <bdi dir="ltr" class="mono">291</bdi>',
    'כדורים כפולים: <strong class="mono"><bdi dir="ltr">5</bdi></strong>': 'Double balls: <strong class="mono"><bdi dir="ltr">5</bdi></strong>',
    'נקודות קבועות: <strong class="mono"><bdi dir="ltr">28</bdi></strong>': 'Static points: <strong class="mono"><bdi dir="ltr">28</bdi></strong>',
    '<span class="badge badge-ok">נעליים <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">קבועות <bdi dir="ltr">-90.4%</bdi></span>': '<span class="badge badge-ok">Shoes <bdi dir="ltr">-100%</bdi></span><span class="badge badge-ok">Static <bdi dir="ltr">-90.4%</bdi></span>',
    '<strong>מסקנות מסבב האימון <code>v3</code>:</strong> הנתונים החדשים פתרו את בעיית המסיחים בצורה דרמטית — ניקוי מוחלט של זיהויי נעליים בסרטוני רוחב שלא נראו באימון (<bdi dir="ltr" class="mono">114 / 148 / 27 → 0</bdi>) והפחתה של <bdi dir="ltr" class="mono">72%–97%</bdi> בנקודות קבועות ברקע ובכדורים כפולים, תוך שיפור בבית (<bdi dir="ltr" class="mono">+1.8% Pairs</bdi>) ואפס רגרסיה ב־<code>session07_holdout</code>. עם זאת, אימון מחדש מנקודת האפס (<code>v0</code>) כשחלק ניכר מהפריימים החדשים הם צילום רוחב <bdi dir="ltr" class="mono">1920×1080</bdi> הטה את העצירה המוקדמת לטובת ניקוי מסיחי רוחב, והוסיף <bdi dir="ltr" class="mono">+4 FP</bdi> מגעים בסרטוני האורך של YouTube (בעיקר <code>youtube_01b</code>), שגררו ירידת זיווג ב־<code>youtube_all_4</code>.': '<strong>Conclusions from <code>v3</code> Training:</strong> The new hard frames solved decoy interference dramatically—wiping out shoe false positives in unseen landscape clips (<bdi dir="ltr" class="mono">114 / 148 / 27 → 0</bdi>) and cutting static wall/background points and double balls by <bdi dir="ltr" class="mono">72%–97%</bdi>, while improving indoor pairing (<bdi dir="ltr" class="mono">+1.8%</bdi>) with zero regression on <code>session07_holdout</code>. However, retraining from scratch (<code>v0</code>) with a large share of <bdi dir="ltr" class="mono">1920×1080</bdi> landscape frames skewed early stopping toward landscape/decoy suppression and introduced <bdi dir="ltr" class="mono">+4 FP</bdi> contacts in portrait YouTube clips (mainly <code>youtube_01b</code>), pulling down <code>youtube_all_4</code> pairing.',
    '<strong>השורה התחתונה (<code>REVIEW / NO-GO</code>):</strong> שער אפס־הרגרסיה עצר קידום מיידי — <strong><code>v2</code> נשאר מודל הייצור הפעיל</strong> עד לשחזור דיוק סרטוני האורך ב־YouTube.': '<strong>Bottom Line (<code>REVIEW / NO-GO</code>):</strong> The Zero-Regression Gate halted immediate promotion — <strong><code>v2</code> remains active in production</strong> until portrait YouTube contact precision is restored.',
    '<strong>תוכנית ההמשך (אפשרויות 2 + 1):</strong> אבחון ללא <bdi dir="ltr">GPU</bdi> של <code>youtube_01b</code> (<span class="mono">+3 FP</span>) ובדיקת סף ביטחון (<span class="mono">0.55/0.60</span>) על מטמון <code>v3</code>, ולאחר מכן אימון המשך עדין <code>v3b</code> ישירות ממשקלי <strong><code>v2</code></strong> (<code>lr=2e-5</code>) לשילוב שני היתרונות.': '<strong>Continuation Plan (Options 2 + 1):</strong> Zero-GPU root-cause check of <code>youtube_01b</code> (<span class="mono">+3 FP</span>) plus a confidence threshold sweep (<span class="mono">0.55/0.60</span>) on cached <code>v3</code> outputs, followed by a gentle <code>v3b</code> fine-tune directly from <strong><code>v2</code></strong> weights (<code>lr=2e-5</code>) to combine both gains.',
    // ===== PHASE A & STAGE 33 (Running-Median Ball-Size Gate 2.2x on v2) =====
    'שלושת צירי החזון שהוגדרו בתחילת המחקר הוטמעו ונמדדו במלואם בשלבים <span class="mono">28–33</span> (היתוך אודיו, מעקב <code>ByteTrack</code> לקיר קרוב, שער גודל כדור חציוני רץ, תשתית <code>ONNX / TensorRT FP16</code> ומאמן מבוסס רצפים). בכל כרטיסייה מוצג מה שכבר עובד היום לצד צעד ההמשך הטבעי הבא.': 'All three vision pillars defined at the start of the research were shipped and measured across Stages <span class="mono">28–33</span> (audio fusion, near-wall <code>ByteTrack</code>, running-median ball-size gate, <code>ONNX / TensorRT FP16</code> infrastructure, and sequence-based coaching). Each card shows what runs in production today alongside the natural next step.',
    'Phase A · ✓ הוטמע בשלבים 28, 32 ו־33': 'Phase A · ✓ Shipped in Stages 28, 32 &amp; 33',
    'היתוך אודיו, <code>ByteTrack</code> ושער גודל כדור': 'Audio Fusion, <code>ByteTrack</code> &amp; Ball-Size Gate',
    'שחזור פגיעות קיר מאותות קול (<code>v3-E7</code>) הקפיץ את YouTube ל־<span class="mono">84.4% F1</span> בקיר ו־<span class="mono">79.3% F1</span> בזיווג, שכבת <code>ByteTrack-2Stage (Raw)</code> לקירות קרובים (<code>coverage &gt;= 0.42</code>) העלתה את הבית ל־<span class="mono">63.1%</span> זיווג ו־<span class="mono">93.3%</span> ב־<code>session07</code>, ושער גודל הכדור החציוני הרץ (<span class="mono">2.2×</span> על <code>conf &gt;= 0.50</code>) צמצם ב־<span class="mono">63.0%</span> זיהויי נעליים על גבי <code>v2</code> עם <span class="mono">0</span> רגרסיה ב־GT. <strong>המשך:</strong> בחינת שילוב <code>Depth Anything 3 (DA3)</code> לאומדן עומק מונוקולרי — להחלפת הזנת מרחק הקיר הידנית, שיפור הפרדת פגיעת קיר מרצפה ושדרוג אומדן מהירות הכדור בתלת־ממד (תחת שער אפס־רגרסיה ותקציב השהיית קצה).': 'Audio wall recovery (<code>v3-E7</code>) boosted YouTube walls to <span class="mono">84.4% F1</span> and pairing to <span class="mono">79.3% F1</span>; near-wall <code>ByteTrack-2Stage (Raw)</code> (<code>coverage &gt;= 0.42</code>) raised indoor pairing to <span class="mono">63.1%</span> and <code>session07</code> to <span class="mono">93.3%</span>; and the running-median ball-size gate (<span class="mono">2.2×</span> on <code>conf &gt;= 0.50</code>) cut shoe false positives by <span class="mono">63.0%</span> over <code>v2</code> with <span class="mono">0</span> GT regression. <strong>Next:</strong> evaluate integrating <code>Depth Anything 3 (DA3)</code> for monocular depth estimation—to replace manual wall-distance input, sharpen wall-vs-floor impact separation, and upgrade 3D ball-speed estimation (under the zero-regression gate and edge latency budget).',
    'שלב 33': 'Stage 33',
    'הטמעת שער גודל כדור חציוני רץ (<span class="mono">2.2×</span> על <span class="mono">conf &gt;= 0.50</span>) על גבי <code>v2</code>': 'Running-Median Ball-Size Gate (<span class="mono">2.2×</span> on <span class="mono">conf &gt;= 0.50</span>) on <code>v2</code>',
    '<strong>למה השער הוטמע ומה רצינו לפתור?</strong> בסרטוני מגרש רחבים ובצילום מזוויות חדשות (כגון <code>YouTube 10</code>), מודל <code>v2</code> מסווג לעיתים נעליים או עצמים גדולים בביטחון גבוה (<span class="mono">&gt;= 0.50</span>) ככדור, מה שיוצר התראות כדור כפולות ומסיחי מסלול - בעוד שמודלי האימון החלופיים פגעו בזיהוי כדורי הקיר הרחוקים בסרטוני YouTube. כדי לפתור את מסיחי הנעליים והעצמים הגדולים ישירות בזמן אמת (גם בהעלאת וידאו וגם במצלמה חיה) מבלי לפגוע בדיוק הקיים ובלי לאמן מחדש, הוטמע פילטר סטרימינג סיבתי (<code>BallSizeGateFilter</code> ב־<code>ball_size_gate.py</code>, <code>config.py</code>, <code>pipeline.py</code> ו־<code>live_session.py</code>). הפילטר מחשב חציון רץ של הצד הקטן בתיבת הכדור (<code>min(width, height)</code>, החסין למריחה חד־ממדית של תנועה מהירה) מתוך זיהויי <span class="mono">&gt;= 0.50</span> לאחר כיול של <span class="mono">15</span> דגימות (חלון של עד <span class="mono">250</span> דגימות), ודוחה כל זיהוי <span class="mono">&gt;= 0.50</span> שחורג מ־<span class="mono">2.2×</span> החציון הרץ מבלי לזהם את ההיסטוריה ומבלי לחסום את טווח <span class="mono">0.15–0.49</span> של שכבת <code>ByteTrack</code>.': '<strong>Why this gate was integrated &amp; what it solved:</strong> In wide-court and unseen-angle clips (such as <code>YouTube 10</code>), <code>v2</code> sometimes misclassifies shoes or large objects as balls at <span class="mono">&gt;= 0.50</span> confidence, causing duplicate-ball alerts and trajectory distractions—while alternative retrained weights regressed distant wall recall on portrait YouTube clips. To eliminate oversized decoy detections in real time (across both uploaded video and live camera streams) with zero event-accuracy regression and zero retraining, we deployed a causal streaming filter (<code>BallSizeGateFilter</code> in <code>ball_size_gate.py</code>, <code>config.py</code>, <code>pipeline.py</code>, and <code>live_session.py</code>). After a <span class="mono">15</span>-sample warmup (sliding window up to <span class="mono">250</span>), it tracks the running median of minor box side (<code>min(width, height)</code>, invariant to 1D motion-blur elongation) on <span class="mono">&gt;= 0.50</span> detections and rejects any <span class="mono">&gt;= 0.50</span> ball exceeding <span class="mono">2.2×</span> the running median without polluting history or blocking <code>ByteTrack</code> <span class="mono">0.15–0.49</span> candidates.',
    '<strong>תוצאות (אימות מלא על גבי <code>v2</code>):</strong> נשמר <strong class="mono">0.0%</strong> רגרסיה בכל <span class="mono">11</span> סרטוני ה־GT (אודיו + ויזואלי, <code>all_11</code>: <span class="mono">C 74.6% · W 80.2% · P 68.6%</span>) ובכל המבחנים השמורים; במבחן המסיחים (<code>YouTube 10</code>) זיהויי נעליים צנחו ב־<strong class="mono">63.0%</strong> (<span class="mono">289 → 107</span>: <span class="mono">114→25</span>, <span class="mono">148→77</span>, <span class="mono">27→5</span>) ופריימי כדורים כפולים ירדו ב־<strong class="mono">33.6%</strong> (<span class="mono">411 → 273</span>).': '<strong>Results (Full Verification on <code>v2</code>):</strong> <strong class="mono">0.0%</strong> regression across all <span class="mono">11</span> GT videos (full + audio and visual-only, <code>all_11</code>: <span class="mono">C 74.6% · W 80.2% · P 68.6%</span>) and all held-out clips; on the decoy stress clips (<code>YouTube 10</code>), shoe false positives dropped by <strong class="mono">63.0%</strong> (<span class="mono">289 → 107</span>: <span class="mono">114→25</span>, <span class="mono">148→77</span>, <span class="mono">27→5</span>) and multi-ball frames fell by <strong class="mono">33.6%</strong> (<span class="mono">411 → 273</span>).',
    '<strong>מסקנות וגבול:</strong> אילוץ גאומטרי פשוט בזמן ריצה פותר חלק משמעותי מזיהויי השווא של עצמים גדולים על גבי <code>v2</code> בעלות זניחה וללא פגיעה בריקול; <strong><code>v2</code> + <code>BallSizeGateFilter</code> פעיל כעת בייצור</strong>, בעוד מסיחים סטטיים קטנים הדומים בגודלם לכדור (<span class="mono">~16–18px</span>) אינם מסוננים על ידי שער גודל.': '<strong>Conclusions &amp; Boundary:</strong> A simple causal size constraint removes most oversized decoy detections on <code>v2</code> at negligible cost and zero recall loss; <strong><code>v2</code> + <code>BallSizeGateFilter</code> is now active in production</strong>, while small ball-sized static background decoys (<span class="mono">~16–18px</span>) remain unaffected by size gating.',
  };

  // Extra short phrases that appear in multiple places or slightly vary
  const EXTRA_HTML_EN = {
    '11/38/38': '111/38/38',
    'אימות': 'Val',
    'אימון': 'Train',
    'שמאל': 'Left',
    'ימין': 'Right',
    'בפיתוח': 'In Dev',
    'מבחן סופי': 'Final Test',
    'מגע מחבט': 'Racket Contact',
    'פגיעה בקיר': 'Wall Impact',
    'זיווג': 'Pairing',
    'סיווג': 'Classification',
  };

  // Regex for the 217 SVG timeline tooltips
  const TIMELINE_TIP_RE = /^(מגע מחבט|פגיעה בקיר|פגיעת קיר) · (תיוג|Kalman|RF-DETR|RF-DETR \(NMS\)|Wall Impulse \(RF-DETR\)): פריים (\d+) \(([0-9.]+) שניות\)$/;
  function translateTimelineTip(text) {
    const m = TIMELINE_TIP_RE.exec(text);
    if (!m) return null;
    const ev = m[1] === 'מגע מחבט' ? 'Racket Contact' : 'Wall Impact';
    const src = m[2] === 'תיוג' ? 'Ground Truth' : m[2];
    return `${ev} · ${src}: Frame ${m[3]} (${m[4]}s)`;
  }

  // Attributes (alt, aria-label, data-caption, data-summary-meta, data-title, data-video-title, title)
  const ATTR_EN = {
    '5 שכבות · ענן קודם מול מקומי חדש': '5 Layers · Previous Cloud vs. New Local',
    'Frame 111 (TP · 0 שגיאה): כדור (0.83) ומחבט (0.95) במרחק 19.7px -Contact NMS ננעל בדיוק על תיוג האמת.': 'Frame 111 (TP · 0 error): Ball (0.83) and racket (0.95) at 19.7px - Contact NMS locked onto exact GT.',
    'Frame 111 מגע מדויק': 'Frame 111 accurate contact',
    'Frame 240 (FP · NMS הקדים): הכדור חצה את קו המחבט בהכנה (20.8px) עם 2 תיבות כפולות, ויצר שיא שווא שדיכא את המגע האמיתי ב-252.': 'Frame 240 (FP · early NMS): Ball crossed racket line in prep (20.8px) with 2 duplicate boxes, suppressing frame 252.',
    'Frame 240 חפיפה מוקדמת': 'Frame 240 early overlap',
    'Frame 252 (FN · Blur & Mirror): ברגע המגע האמיתי המחבט זוהה (0.90), אך הכדור נמרח על רקע המראה ונעלם מהפלט (0 תיבות).': 'Frame 252 (FN · Blur & Mirror): Racket detected (0.90) at contact, but ball smeared over mirror background (0 boxes).',
    'Frame 252 טשטוש ומראה': 'Frame 252 blur and mirror',
    'Frame 262 (FN · Wall Miss): 0 תצפיות כדור בטווח ±3 ליד הקיר -Wall Impulse החמיץ את הפגיעה אך שמר על Precision 100%.': 'Frame 262 (FN · Wall Miss): 0 ball observations within ±3 near the wall - missed impact while keeping 100% Precision.',
    'Frame 262 פגיעת קיר ללא כדור': 'Frame 262 wall impact without ball',
    'Train + Validation + Final Test (6 סשנים)': 'Train + Validation + Final Test (6 sessions)',
    'דוגמת תיוג בסרטון אימון 1': 'Labeling sample in training video 1',
    'דוגמת תיוג בסרטון האימות': 'Labeling sample in validation video',
    'דיכוי לא-מקסימום בחלון קבוע של ±25 פריימים': 'Non-maximum suppression in a fixed ±25 frame window',
    'הפלט המנותח של המערכת: זיהוי שחקן, כדור, כיול קיר ודשבורד אנליטי מסונכרן': 'System analyzed output: player, ball, wall calibration, and synchronized analytics dashboard',
    'השוואת Kalman מול Recovery בפריים 590': 'Kalman vs. Recovery comparison at frame 590',
    'השוואת קוטר כדור בפגיעת קיר מול כדרור והכנה קרוב למצלמה': 'Ball diameter comparison: wall impact vs. close-to-camera dribbling and prep',
    'וידאו מנותח': 'Analyzed Video',
    'וידאו מנותח · analytics_preview.mp4': 'Analyzed Video · analytics_preview.mp4',
    'חמש שכבות המערכת': 'Five system layers',
    'כיול 4 נקודות ROI על גבי קיר האימון האמיתי': '4-point ROI calibration on the real practice wall',
    'כיול 4 פינות הקיר (Wall ROI) בסשן 01 -מיפוי הומוגרפי לקואורדינטות (u, v)': '4-corner Wall ROI calibration in Session 01 - homography mapping to (u, v) coordinates',
    'כיול קיר': 'Wall Calibration',
    'כל שלוש פגיעות הקיר שפוספסו ב-session05 (פריימים 11, 262 ו-344) קרו בגלל 0 זיהויי כדור ב-RF-DETR': 'All three missed wall impacts in session05 (frames 11, 262, and 344) occurred due to 0 RF-DETR ball detections',
    'מפל שגיאות בן חמישה שלבים; ניתן לגלול אופקית במסך צר': 'Five-stage error cascade; scroll horizontally on narrow screens',
    'מפת פגיעות כדור בקיר המנורמל': 'Normalized wall ball-impact map',
    'מקרא התרשים': 'Chart legend',
    'סגירה': 'Close',
    'סקירת שגיאות מגעים': 'Contact error review',
    'סרטון אימון 01: תיוג תיבות שחקן, מחבט וכדור (18 פריימים מאושרים).': 'Training video 01: player, racket, and ball bounding boxes (18 approved frames).',
    'סרטון אימון 02 (פריים 390 המתוקן): דיוק תיבת הכדור והמנעות מתיוג סימוני מטרה על הקיר (20 פריימים מאושרים).': 'Training video 02 (corrected frame 390): tight ball box excluding wall target markings (20 approved frames).',
    'סרטון אימות 03: סביבת פנים חדשה ונפרדת לבחירת המודל (10 פריימים מאושרים).': 'Validation video 03: separate unseen indoor scene for model selection (10 approved frames).',
    'פריים 390 המתוקן בסרטון אימון 2': 'Corrected frame 390 in training video 2',
    'פריים 590: Kalman רגיל (מימין) סוטה למטה; Recovery (משמאל) מחזיר את המעקב לאחר שני זיהויים עוקבים.': 'Frame 590: Standard Kalman (right) drifts downward; Recovery (left) re-acquires tracking after two consecutive detections.',
    'פרקי הדוח': 'Report Chapters',
    'פתיחת הווידאו המנותח analytics_preview.mp4': 'Open analyzed video analytics_preview.mp4',
    'ציר זמן להשוואת תיוגים ותוצאות ניסוי': 'Timeline comparing ground truth labels and experiment results',
    'שלד 33 נקודות מ-MediaPipe Pose (בווידאו המוצר) -סשן 01': '33-point MediaPipe Pose skeleton (in output video) - Session 01',
    'שלד MediaPipe Pose בסשן 01': 'MediaPipe Pose skeleton in Session 01',
    'שרשור טרנזיטיבי בגישת legacy': 'Transitive chaining in legacy approach',
    'תוצאות עבור session01': 'Results for session01',
    'תוצאות עבור session02': 'Results for session02',
    'תוצאות עבור session03': 'Results for session03',
    'תוצאות עבור session04': 'Results for session04',
    'תוצאות עבור session05': 'Results for session05',
    'זיהוי YouTube 01 במגרש חוץ עם 11 מגעים ומהירות 31 קמ״ש': 'YouTube 01 outdoor court detection with 11 contacts and 31 km/h speed',
    'YouTube 01 · מגרש חוץ (חבטות Forehand ו־Backhand)': 'YouTube 01 · Outdoor Court (Forehand & Backhand)',
    'פריים מתוך סרטון YouTube 01 (פריים 931 / 1,034): 11 מגעים מזוהים (5 Forehand / 6 Backhand), 6 זוגות מזווגים, מהירות 31 קמ״ש ומפת פגיעות דו־צדדית על הקיר.': 'Frame from YouTube 01 (frame 931 / 1,034): 11 contacts (5 Forehand / 6 Backhand), 6 paired impacts, 31 km/h speed, and bilateral wall placement.',
    'זיהוי YouTube 02 מול קיר ירוק כהה ומשטח אדום': 'YouTube 02 detection against dark green wall and red court',
    'YouTube 02 · מגרש חוץ (קיר ירוק כהה ומשטח אדום)': 'YouTube 02 · Outdoor Court (Dark Green Wall & Red Surface)',
    'פריים מתוך סרטון YouTube 02 (פריים 218 / 435): זיהוי כדור על רקע קיר ירוק כהה וסימוני מטרה מצוירים, 2 מגעים מזווגים (2/0 FH) ומהירות 21 קמ״ש.': 'Frame from YouTube 02 (frame 218 / 435): ball detection against dark green wall and painted targets, 2 paired contacts (2/0 FH), and 21 km/h speed.',
    'הסשן הביתי ברגע מגע מחבט מול קיר לבן ומראה': 'Home session at racket contact against white wall and mirror',
    'הסשן הביתי · רגע מגע מחבט מול קיר לבן ומראה': 'Home Session · Racket Contact Against White Wall & Mirror',
    'פריים מתוך הסשן הביתי (פריים 256 / 466): לכידת מגע המחבט והמסלול האנכי של הכדור, 6 מגעים (5 מזווגים, 5/0 FH) במהירות 13 קמ״ש (שיא 18 קמ״ש) גם מול השתקפות המראה.': 'Frame from Home Session (frame 256 / 466): racket contact and vertical ball path, 6 contacts (5 paired, 5/0 FH) at 13 km/h (peak 18 km/h) despite mirror reflection.',
    'זיהוי באולם אימון פנים עם קיר ירוק ומסכים': 'Indoor hall detection with green wall and screens',
    'אולם פנים · קיר ירוק עם כיתוב ומסכים': 'Indoor Hall · Green Wall with Text & Screens',
    'אולם אימון סגור (פריים 158 / 287): מעקב מסלול פגיעה והחזרה מהקיר בזווית חדה, 4 מגעי Forehand ומהירות 23 קמ״ש (שיא 27 קמ״ש).': 'Indoor training hall (frame 158 / 287): tracks incoming/rebound V-path against angled wall, 4 Forehand contacts and 23 km/h speed (peak 27 km/h).',
    'זיהוי באולם פנים מול קיר כחול וצורות גאומטריות': 'Indoor hall detection against blue wall with geometric shapes',
    'אולם פנים · קיר כחול עם צורות גאומטריות': 'Indoor Hall · Blue Wall with Geometric Shapes',
    'אולם סגור עם קיר כחול וצורות גאומטריות (פריים 572 / 650): 9 מגעי Forehand מזוהים, 5 פגיעות מזווגות ומהירות 27 קמ״ש (שיא 30 קמ״ש).': 'Indoor court with blue wall and geometric targets (frame 572 / 650): 9 Forehand contacts, 5 paired impacts, and 27 km/h speed (peak 30 km/h).',
    'זיהוי במגרש חוץ רחב בצילום רוחבי מול קיר אדום': 'Wide outdoor landscape detection against red wall',
    'מגרש חוץ רחב · צילום רוחבי מול קיר אדום': 'Wide Outdoor Court · Landscape Shot Against Red Wall',
    'מגרש חוץ רחב בצילום רוחבי (פריים 180 / 22,722): 4 מגעים מזוהים (2 Forehand / 2 Backhand), 4 פגיעות מזווגות ומהירות 16 קמ״ש (שיא 29 קמ״ש) כשהשחקן ונקודות הקיר מופרדים בבירור.': 'Wide landscape outdoor court (frame 180 / 22,722): 4 contacts (2 Forehand / 2 Backhand), 4 paired wall impacts, and 16 km/h speed (peak 29 km/h) with player and wall dots clearly separated.',
    'תוצאות עבור session06': 'Results for session06',
    'תוצאות פגיעה בקיר לפי סרטון': 'Wall impact results by video',
    'תמונה מוגדלת': 'Enlarged image',
    'תצוגת פריים': 'Frame viewer',
    'תרשים בלימה אנכית חדה של הכדור': 'Sharp vertical ball deceleration diagram',
    'תרשים גובה מנורמל בקיר וסינון רצפה ומחבט': 'Normalized wall height and floor/racket filter diagram',
    'תרשים חציון גודל כדור על פני 5 פריימים': '5-frame median ball size diagram',
    'תרשים עמודות; ניתן לגלול אופקית במסך צר': 'Bar chart; scroll horizontally on narrow screens',
    'מדדי הליבה של פרק 08 לאחר השינוי': 'Chapter 08 Core Post-Change Metrics',
    'YouTube Outdoor: זיהויי אמת (פריימים 6, 31) מול מסיחי רקע בביטחון גבוה (נעליים, פרק יד, צווארון וכתם קיר בפריימים 814, 835, 897, 932).': 'YouTube Outdoor: True ball detections (frames 6, 31) vs. high-confidence background distractors (shoes, wrist, collar, and wall mark in frames 814, 835, 897, 932).',
    'רצף של שישה פריימים מסרטון אימון חיצוני: שני פריימי אמת (contact 6, wall 31) מול ארבעה זיהויי שווא (814, 835, 897, 932) שבהם נעליים, פרק יד, צווארון וכתם קיר זוהו ככדור בביטחון גבוה': 'Sequence of six frames from an outdoor practice video: two true detections (contact 6, wall 31) vs. four false positives (814, 835, 897, 932) where shoes, wrist, shirt collar, and a wall mark were flagged as a ball',
    'משפך אובדן זוגות: 31 זוגות אמת, 31 זיווגים נכונים עם זמני אמת, 25 במדגם האירועים שנבדק, ו־2 שנסגרו מקצה לקצה': 'Pair attrition funnel: 31 GT pairs, 31 matched given GT times, 25 in tested sample, and 2 closed end-to-end',
    'השוואת גודל הכדור הזעיר 4×6 פיקסלים בתוך פריים 512×512 והגדלה פי 12 מול מסיח': 'Tiny 4×6 pixel ball inside 512×512 frame vs. 12× zoom and distractor',
    'ציר מהירות אנכית: הסף הישן −4.0 לעומת פגיעות האמת שנמדדו בין −2.65 ל־−3.14 ונדחו': 'Vertical speed axis: old threshold −4.0 vs. true impacts measured at −2.65 to −3.14 and rejected',
    'מפל התפשטות השגיאות בין שכבות המערכת': 'Error Propagation Cascade Across System Layers',
    'איך גלאי הכדור התבלבל: ראיות מתוך הפריימים': 'How the Ball Detector Got Confused: Frame Evidence'
  };

  // English DOC_REPORTS for the in-page markdown modal
  const DOC_REPORTS_EN = {
    'YOUTUBE_KALMAN_RECOVERY_2026-11-30.md': {
      badge: 'Tracking & Events · 30.11.2026',
      title: 'Kalman + Recovery vs. RF-DETR Evaluation on New Model YouTube Detections',
      path: 'docs/YOUTUBE_KALMAN_RECOVERY_2026-11-30.md',
      html: `
        <p>Controlled comparison of <code>RF-DETR</code> vs. <code>Kalman</code> vs. <code>Kalman + Recovery</code> (<span class="mono">recovery_enabled=True</span>) on the New Model outputs using the locked <code>Contact NMS</code>, <code>Wall Impulse</code>, and <code>Pairing</code> thresholds.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Video / Split</th><th>Track Avail · RF-DETR → Recovery</th><th>Contacts · RF-DETR → Recovery</th><th>Wall Impacts · RF-DETR → Recovery</th></tr>
            </thead>
            <tbody>
              <tr class="row-highlight"><td><strong>YouTube 04</strong> (<span class="mono">381</span>f)</td><td class="mono">278/381 → 329/381 (86.4%)</td><td class="mono">4/1/2 (F1 72.7%) → 4/0/2 (F1 80.0%)</td><td class="mono">0/0/6 → 0/0/6</td></tr>
              <tr><td><strong>YouTube 01–03</strong> (<span class="mono">1,916</span>f)</td><td class="mono">1,521/1,916 → 1,766/1,916</td><td class="mono">21/6/5 (80.8% R) → 17/6/9 (65.4% R)</td><td class="mono">4/0/23 → 0/1/27</td></tr>
              <tr><td><strong>YouTube 05</strong> (<span class="mono">199</span>f, <span class="mono">c294220b</span>)</td><td class="mono">155/199 → 195/199 (98.0%)</td><td class="mono">4 → 3 (unlabeled)</td><td class="mono">2 (1 pair) → 3 (0 pairs)</td></tr>
              <tr><td><strong>YouTube 06</strong> (<span class="mono">412</span>f, <span class="mono">c294220b</span>)</td><td class="mono">263/412 → 325/412 (78.9%)</td><td class="mono">8 → 5 (unlabeled)</td><td class="mono">0 → 0</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Conclusion:</strong> On <code>YouTube 04</code>, <code>Kalman + Recovery</code> improved track continuity and eliminated the false contact (<span class="mono">100% Precision</span>), yet without cleaning distractors and boosting ball observations near the wall it cannot replace <code>RF-DETR</code> for <code>Wall Impulse</code>.</p>
      `
    },
    'EXACT_ORIGINAL_RETRAIN_2026-11-29.md': {
      badge: 'Exact-Source Retraining · 29.11.2026',
      title: 'Exact Source Weights Audit (weights.pt) & 13-Epoch Retraining',
      path: 'docs/EXACT_ORIGINAL_RETRAIN_2026-11-29.md',
      html: `
        <p>The exact original checkpoint <code>models/roboflow_existing_rfdetr_small/weights.pt</code> (<span class="mono">487</span> tensors, class slots <span class="mono">1–3</span>) was verified by SHA256 before and after training without modification. Local retraining ran on <span class="mono">149</span> train and <span class="mono">48</span> validation images with early stopping at epoch 13 (selected EMA at epoch 8: <span class="mono">mAP@50 99.12%</span>, <span class="mono">mAP@50:95 79.17%</span>).</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Session (No Pose, ±3 / ±5)</th><th>Contacts · Orig → New</th><th>Wall · Orig → New</th><th>Pairing · Orig → New</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>session01</strong> · Train</td><td class="mono">3/2/1 → 3/2/1 (75.0% R)</td><td class="mono">2/0/1 → 2/0/1 (66.7% R)</td><td class="mono">2/0/0 → 2/0/0 (100% R)</td></tr>
              <tr><td><strong>session02</strong> · Train</td><td class="mono">6/3/2 → 5/3/3 (75% → 62.5% R)</td><td class="mono">3/0/3 → 3/0/3 (50.0% R)</td><td class="mono">3/0/3 → 2/0/4 (50% → 33.3% R)</td></tr>
              <tr class="row-highlight"><td><strong>session03</strong> · Val</td><td class="mono">±5: 6/3/9 → 7/3/8 (40% → 46.7% R)</td><td class="mono">8/0/7 → 8/0/7 (53.3% R, 0 FP)</td><td class="mono">±5: 3/1/12 → 4/1/11 (20% → 26.7% R)</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Status:</strong> On <code>YouTube 05</code> one pair was reported (<span class="mono">177→194</span>) and on <code>YouTube 06</code> 8 contacts and 0 wall impacts (unlabeled). This interim 13-epoch weight was not installed as default-it was subsequently replaced by the upgraded <code>v2</code> (<span class="mono">174/60</span>) checkpoint integrated with <span class="mono">Fix #1+#2</span>.</p>
      `
    },
    'HARD_FRAMES_V2_RETRAIN_2026-11-30.md': {
      badge: 'Stages 1–4 · 30.11–01.12.2026',
      title: '37 Hard Frames Labeling, Dataset v2, Local Training & Stage 4 Evaluation',
      path: 'docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md',
      html: `
        <p>All <strong class="mono">37/37</strong> hard frames were approved by Michal, merged into dataset <code>youtube_hard_frames_combined_v2</code> (<span class="mono">174</span> train / <span class="mono">60</span> val; <code>youtube_07.mp4</code> reserved as unseen test), and trained into checkpoint <code>v2</code> (<span class="mono">2fed23dd</span>, early stop epoch <span class="mono">17/20</span>, peak EMA <span class="mono">mAP@50:95 = 0.7729</span>, <span class="mono">mAP@50 = 98.07%</span>).</p>
        <p>Stage 4 evaluation reached <strong class="mono">0 FP</strong> on hard validation frames in <code>YouTube 03</code> and zero regression across <code>session01–03</code>, clearing the path to isolate and solve the wall-impact bottleneck in the <code>fix1+crop</code> experiment.</p>
      `
    },
    'WALL_PAIRING_FIX1_FIX2_2026-12-01.md': {
      badge: 'Bottleneck Solved & Deployed · 01.12.2026',
      title: 'Why Pairing Stalled, How It Was Fixed & 11-Video GT Full Pipeline Results',
      path: 'docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md',
      html: `
        <p><strong>Failure Root Cause:</strong> Racket contacts already worked (<span class="mono">81.3%</span> on YouTube), while wall detection failed due to: (1) an unnormalized <span class="mono">dvy &lt;= -4.0</span> single-axis rule blind to <code>FPS</code> and resolution, and (2) <span class="mono">512×512</span> frame downscaling shrinking distant balls to <span class="mono">~4×6px</span>.</p>
        <p><strong>Integration &amp; 11-Video GT Results (<span class="mono">7,516</span>f):</strong> Combining <code>v2</code> weights + Fix #1 + conditional <code>Wall-Crop</code> (<span class="mono">coverage &lt; 42%</span> in post-contact window) raised overall pairing <code>F1</code> from <span class="mono">46.5%</span> to <strong class="mono">60.6%</strong> (<span class="mono">47/102</span> pairs, <strong class="mono">88.7% P</strong>), surged YouTube from <span class="mono">2/31</span> to <strong class="mono">15/31 (93.8% P)</strong>, maintained <strong class="mono">0 FP</strong> wall errors across all three Holdouts (<code>s05</code>, <code>s07</code>, <code>YT04</code>), and reached <strong class="mono">98.5%</strong> stroke accuracy.</p>
      `
    },
    'ONLINE_DEPLOYMENT_2026-12-02.md': {
      badge: 'Cloud Deployment & Demo · 02.12.2026',
      title: 'Standalone GitHub Repo, Hugging Face Spaces Live App & Demo Session',
      path: 'docs/ONLINE_DEPLOYMENT_2026-12-02.md',
      html: `
        <p><strong>Packaging &amp; Cloud Hosting:</strong> Separated code and essentials from >1 GB raw videos and secrets into a standalone GitHub repo (<code>micmicmi/tennis-ai-coach</code>, <span class="mono">515</span> files, ~<span class="mono">47 MB</span>) and deployed live on <strong>Hugging Face Spaces</strong> (<code>mickeyjul07/tennis-ai-coach</code>, Gradio SDK + ZeroGPU) running the upgraded <code>v2</code> detector (<span class="mono">DETECTOR_MODE=local</span>, <code>auto</code> device, on-demand <span class="mono">127.5 MB</span> weight fetch).</p>
        <p><strong>API Demo Session &amp; Live Checks:</strong> <code>POST /demo/session</code> clones a pre-analyzed session (<span class="mono">597</span> frames, <span class="mono">9</span> strokes, <span class="mono">4</span> paired wall impacts, <span class="mono">31.45 km/h</span> peak) via API while keeping the opening upload wizard clean and gender-neutral. Live <code>/health</code>, <code>/demo/session</code>, and self-contained Research Report endpoints verified <span class="mono">HTTP 200/201/206</span>.</p>
      `
    },
    'HARD_FRAME_DIAGNOSIS_2026-11-30.md': {
      badge: 'Distractors & NMS Diagnosis · 30.11.2026',
      title: 'False-Positive Distractor Diagnosis, NMS Check & 37 Hard Frames',
      path: 'docs/HARD_FRAME_DIAGNOSIS_2026-11-30.md',
      html: `
        <p>Scanning all <span class="mono">412</span> frames of <code>YouTube 06</code> with the retrained checkpoint produced 8 estimated contacts and 0 wall impacts. A bright static object near the fence was predicted as a ball in <strong class="mono">191</strong> frames and selected via <code>max(conf)</code> in <strong class="mono">92</strong>. Disabling temporal wall NMS likewise yielded 0 impacts.</p>
        <p><strong class="mono">37</strong> hard-frame candidates were curated for clean labeling (<span class="mono">12</span> from <code>YouTube 01</code>, <span class="mono">13</span> from <code>02</code>, <span class="mono">12</span> from <code>03</code>) after confirming shoe false positives in 01/02 and a fixed wall marking in 03. Clip 03 remains reserved for validation.</p>
        <p><strong>Local <code>v2</code> Training &amp; App Integration:</strong> All <span class="mono">37/37</span> frames trained into <code>v2</code> (<span class="mono">174/60</span>, <span class="mono">2fed23dd</span>, <span class="mono">98.07% mAP@50</span>); Stage 4 cleared hard wall-mark false positives (<span class="mono">0 FP</span> on <code>YouTube 03</code>), and <code>v2</code> was then wired as the live app default together with <span class="mono">Fix #1</span> and <span class="mono">Fix #2</span>.</p>
      `
    },
    'PAIRING_STAGE_DIAGNOSIS_2026-11-29.md': {
      badge: 'Pairing Stage Diagnosis · 29.11.2026',
      title: 'Decoupling Pairing Rule from Event Detection on YouTube 01–04',
      path: 'docs/PAIRING_STAGE_DIAGNOSIS_2026-11-29.md',
      html: `
        <p>Out of <span class="mono">25</span> certain ground-truth pairs in <code>YouTube 01–03</code>, the system matched <span class="mono">2</span> pairs (<span class="mono">8.0% Recall</span>): <strong class="mono">22/25</strong> lacked a matched wall impact (<span class="mono">11</span> missed both, <span class="mono">11</span> matched contact without wall). On <code>YouTube 04</code> all <span class="mono">6/6</span> wall impacts were missed.</p>
        <p><strong>Ideal-Input Audit:</strong> Feeding the ground-truth contact and wall timestamps directly into the flight-window pairing rule matched <strong class="mono">25/25 (100%)</strong> in <code>YouTube 01–03</code> and <strong class="mono">6/6 (100%)</strong> in <code>YouTube 04</code>, proving the bottleneck is ball selection and wall-impact detection rather than pairing logic.</p>
      `
    },
    'YOLO_3YOUTUBE_EXPERIMENT_2026-11-29.md': {
      badge: 'Architecture Benchmark · 29.11.2026',
      title: 'Local YOLO11n Benchmark vs. RF-DETR (159 Train Images)',
      path: 'docs/YOLO_3YOUTUBE_EXPERIMENT_2026-11-29.md',
      html: `
        <p><code>YOLO11n</code> was trained locally for <span class="mono">40</span> epochs (<span class="mono">imgsz=640</span>) on <span class="mono">159</span> images. While <code>session03</code> validation reached <span class="mono">94.1% mAP@50</span> (<span class="mono">90.3%</span> ball), full-video evaluation on <code>YouTube 01–03</code> matched only <strong class="mono">1/27 (3.7% R)</strong> wall impacts vs. <strong class="mono">3/27 (11.1% R)</strong> for RF-DETR, and produced zero events on the two new shorts.</p>
      `
    },
    'TRACKNET_V1_DIAGNOSTIC_2026-11-29.md': {
      badge: 'Sequence Tracker · 29.11.2026',
      title: 'TrackNet V1 - Zero-Shot Localization & Fusion Summary',
      path: 'docs/TRACKNET_V1_DIAGNOSTIC_2026-11-29.md',
      html: `
        <p>A public pretrained <code>TrackNet V1</code> checkpoint (3-frame input, point output) was tested locally without fine-tuning. Across <span class="mono">27</span> labeled YouTube wall-impact frames, TrackNet landed within <span class="mono">30px</span> in <strong class="mono">17/27 (63.0%)</strong> cases vs. <strong class="mono">6/27 (22.2%)</strong> for top RF-DETR boxes, whereas on <span class="mono">200</span> original indoor ball-center samples it scored <span class="mono">4/200</span> vs. <span class="mono">198/200</span>.</p>
        <p><strong>Status:</strong> Direct box-selection fusion (<span class="mono">2/1/23</span> pairs) and proxy-box point events (<span class="mono">2/3/23</span> pairs) did not improve pairing. Retained as a future domain-trained research candidate; not active in the app.</p>
      `
    },
    'SESSION07_HOLDOUT_COMPARISON_2026-11-28.md': {
      badge: 'Separate Holdout Test · 28.11.2026',
      title: 'Event Test - session07 (467 Frames · RF-DETR)',
      path: 'docs/SESSION07_HOLDOUT_COMPARISON_2026-11-28.md',
      html: `
        <p>At the user's request, a copy of archive video <code>20261105_192357.mp4</code> was prepared as a separate holdout test without altering the historical split where <code>session07</code> was excluded. Both ablation models were frozen before labeling and run locally with identical settings (<code>RF-DETR</code>, threshold <span class="mono">0.50</span>, direct <span class="mono">RF-DETR</span> ball track, <code>Contact NMS</code>, <code>Wall Impulse</code>, and pairing). Estimated wall distance is <span class="mono">2.0 m</span> and dominant hand is left; Pose and stroke classification are not scored here.</p>
        <p><strong>10 racket contacts and 8 wall impacts</strong> were labeled and verified, all high-certainty. The 8 paired events serve as ground truth for pairing; contacts at frames <span class="mono">19</span> and <span class="mono">328</span> have no labeled wall impact and are counted in contact metrics only.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Metric (at ±3 and ±5 frames)</th><th>GT</th><th>Original Only (111) · TP/FP/FN</th><th>Original + YouTube (149) · TP/FP/FN</th></tr>
            </thead>
            <tbody>
              <tr><td>Racket Contacts</td><td class="mono">10</td><td class="mono">7 / 2 / 3 (F1 73.7%)</td><td class="mono">6 / 2 / 4 (F1 66.7%)</td></tr>
              <tr class="row-highlight"><td><strong>Wall Impacts</strong></td><td class="mono">8</td><td class="mono"><strong>6 / 0 / 2 (F1 85.7%)</strong></td><td class="mono"><strong>6 / 0 / 2 (F1 85.7%)</strong></td></tr>
              <tr><td>Contact–Wall Pairs</td><td class="mono">8</td><td class="mono">5 / 1 / 3 (F1 71.4%)</td><td class="mono">5 / 1 / 3 (F1 71.4%)</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Findings &amp; Limitations:</strong> Both models missed wall impacts at frames <span class="mono">171</span> and <span class="mono">309</span> (<span class="mono">0 FP</span>). Ball detections were reported in <span class="mono">289/467</span> frames (original) and <span class="mono">291/467</span> (combined); output coverage is not Recall. The original model matched one additional contact, while wall and pairing results were identical. Filmed near the original sessions, so scene independence is unproven; any further tuning requires a new sealed test video.</p>
        <p style="font-size:0.8rem; color:var(--text-muted);">Evidence: <code>data/incoming/session07_holdout_v1/protocol.json</code> · <code>data/calibration/sealed_test/session07.wall.v1.json</code> · <code>outputs/session07_holdout_v1/results.json</code></p>
      `
    },
    'SESSION05_YOUTUBE_ABLATION_2026-11-28.md': {
      badge: 'Controlled Ablation · 28.11.2026',
      title: 'YouTube Data Ablation on session05 (111 vs. 111+38)',
      path: 'docs/SESSION05_YOUTUBE_ABLATION_2026-11-28.md',
      html: `
        <p>To isolate the effect of adding YouTube frames, two <code>RF-DETR</code> models were trained from the exact same starting checkpoint, settings, and random seed (<span class="mono">42</span>): Original-only on <span class="mono">111</span> images from <code>01, 02, 06</code>, and Combined on those <span class="mono">111</span> plus <span class="mono">38</span> YouTube frames (<span class="mono">149</span> total). Both selected checkpoints on the same <span class="mono">48</span> validation images and were evaluated locally on <span class="mono">569</span> frames of <code>session05</code> at <span class="mono">0.50</span> confidence with direct <span class="mono">RF-DETR</span> tracking.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Metric on session05</th><th>GT</th><th>Original Only (111) · TP/FP/FN</th><th>Original + YouTube (149) · TP/FP/FN</th></tr>
            </thead>
            <tbody>
              <tr><td>Contacts (±3)</td><td class="mono">9</td><td class="mono">5 / 2 / 4</td><td class="mono">4 / 2 / 5</td></tr>
              <tr><td>Contacts (±5)</td><td class="mono">9</td><td class="mono">6 / 1 / 3</td><td class="mono">5 / 1 / 4</td></tr>
              <tr class="row-highlight"><td><strong>Wall Impacts (±3 &amp; ±5)</strong></td><td class="mono">7</td><td class="mono"><strong>4 / 0 / 3</strong></td><td class="mono"><strong>4 / 0 / 3</strong></td></tr>
              <tr><td>Pairs (±3)</td><td class="mono">7</td><td class="mono">3 / 1 / 4</td><td class="mono">3 / 1 / 4</td></tr>
              <tr><td>Pairs (±5)</td><td class="mono">7</td><td class="mono">4 / 0 / 3</td><td class="mono">4 / 0 / 3</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Findings &amp; Limitations:</strong> Ball coverage was <span class="mono">274/569</span> vs. <span class="mono">273/569</span>. Adding YouTube frames produced no gain on <code>session05</code>: 1 fewer matched contact, while wall and pairing metrics remained identical with <span class="mono">0 FP</span>. Because <code>session05</code> was previously used in experiments, it is no longer an unseen test.</p>
        <p style="font-size:0.8rem; color:var(--text-muted);">Evidence: <code>outputs/youtube_ablation_v1/protocol.json</code> · <code>outputs/youtube_ablation_v1/session05_evaluation/</code></p>
      `
    },
    'YOUTUBE04_EVENT_COMPARISON_2026-11-28.md': {
      badge: 'Unseen-Scene Event Test · 28.11.2026',
      title: 'Event Comparison - YouTube 04 (381 Frames · 4.5 m Calibration)',
      path: 'docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md',
      html: `
        <p>Both pre-frozen models were run locally on all <span class="mono">381</span> frames of <code>YouTube 04</code> at <span class="mono">0.50</span> confidence with identical settings (direct <span class="mono">RF-DETR</span> ball detection, <code>Contact NMS</code>, <code>Wall Impulse</code>, and pairing). Calibration used an estimated <span class="mono">4.5 m</span> distance, with <span class="mono">6</span> contacts and <span class="mono">6</span> wall impacts forming <span class="mono">6</span> ground-truth pairs (wall ROI ~<span class="mono">7.8%</span> of frame area).</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Event (at ±3 and ±5 frames)</th><th>GT</th><th>Previous Model · TP/FP/FN</th><th>New Model · TP/FP/FN</th></tr>
            </thead>
            <tbody>
              <tr class="row-highlight"><td><strong>Racket Contact</strong></td><td class="mono">6</td><td class="mono">1 / 1 / 5 (F1 25.0%)</td><td class="mono"><strong>4 / 1 / 2 (F1 72.7%)</strong></td></tr>
              <tr><td>Wall Impact</td><td class="mono">6</td><td class="mono">0 / 0 / 6</td><td class="mono">0 / 0 / 6</td></tr>
              <tr><td>Contact–Wall Pairing</td><td class="mono">6</td><td class="mono">0 / 0 / 6</td><td class="mono">0 / 0 / 6</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Diagnosis:</strong> Contact F1 rose from <span class="mono">25.0%</span> to <span class="mono">72.7%</span> (predicted frames: <span class="mono">82, 128, 185, 281, 376</span> vs. <span class="mono">182, 375</span>). Neither model produced wall impacts or pairs: in the new model, zero ball detections occurred in the <span class="mono">±3</span> window around 4 of 6 wall impacts (<span class="mono">94, 249, 292, 342</span>), 1 around <span class="mono">148</span>, and 6 around <span class="mono">200</span>. With zero predictions, Precision is undefined.</p>
        <p style="font-size:0.8rem; color:var(--text-muted);">Evidence: <code>outputs/youtube04_event_comparison_v1/protocol.json</code> · <code>outputs/youtube04_event_comparison_v1/results.json</code></p>
      `
    },
    'YOUTUBE04_DETECTOR_TEST_2026-11-27.md': {
      badge: 'Object Detection Test · 27.11.2026',
      title: 'Object Detection Test - YouTube 04 (13 Held-Out Frames)',
      path: 'docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md',
      html: `
        <p>Both pre-frozen checkpoints were evaluated on <span class="mono">13</span> evenly sampled frames from <code>YouTube 04</code> (unused in training or checkpoint selection) using identical local <code>RF-DETR</code> inference and <span class="mono">38</span> ground-truth boxes (<span class="mono">13</span> players, <span class="mono">12</span> balls, <span class="mono">13</span> rackets).</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Metric</th><th>GT Boxes</th><th>Previous Model</th><th>New Model</th><th>Delta (pts)</th></tr>
            </thead>
            <tbody>
              <tr class="row-highlight"><td><strong>AP@50 Ball</strong></td><td class="mono">12</td><td class="mono">31.9%</td><td class="mono"><strong>82.9%</strong></td><td class="mono">+51.1</td></tr>
              <tr><td>AP@50 Racket</td><td class="mono">13</td><td class="mono">45.0%</td><td class="mono"><strong>54.1%</strong></td><td class="mono">+9.1</td></tr>
              <tr><td>AP@50 Player</td><td class="mono">13</td><td class="mono">100.0%</td><td class="mono">100.0%</td><td class="mono">0.0</td></tr>
              <tr class="row-total"><td>Mean mAP@50</td><td class="mono">38</td><td class="mono">58.9%</td><td class="mono">79.0%</td><td class="mono">+20.1</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Measurement Scope:</strong> Boxes were labeled visually without model predictions and approved before running inference. Small single-video sample measuring image-level object detection only.</p>
        <p style="font-size:0.8rem; color:var(--text-muted);">Evidence: <code>data/manifests/youtube04_heldout_test_20261127.json</code> · <code>outputs/youtube04_heldout_test_20261127/</code></p>
      `
    },
    'SESSION05_NEW_MODEL_EVALUATION_2026-11-27.md': {
      badge: 'Regression Check · 27.11.2026',
      title: 'session05 Check: Previous Cloud Model vs. New Local Model',
      path: 'docs/SESSION05_NEW_MODEL_EVALUATION_2026-11-27.md',
      html: `
        <p>Regression test across <span class="mono">569</span> frames of <code>session05</code> with the frozen new local model (<span class="mono">149</span> training images) at <span class="mono">0.50</span> threshold, direct <span class="mono">RF-DETR</span> tracking, and existing event, calibration, and Pose data.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Metric on session05</th><th>Previous Model (Roboflow Cloud)</th><th>New Model (Local RF-DETR)</th></tr>
            </thead>
            <tbody>
              <tr><td>Frames with ball detection</td><td class="mono">278/569 (48.86%)</td><td class="mono">275/569 (48.33%)</td></tr>
              <tr><td>Frames with player detection</td><td class="mono">422/569 (74.17%)</td><td class="mono">426/569 (74.87%)</td></tr>
              <tr><td>Frames with racket detection</td><td class="mono">415/569 (72.93%)</td><td class="mono">414/569 (72.76%)</td></tr>
              <tr><td>Racket contacts (±3) · TP/FP/FN</td><td class="mono">5 / 2 / 4</td><td class="mono">4 / 2 / 5</td></tr>
              <tr><td>Racket contacts (±5) · TP/FP/FN</td><td class="mono">6 / 1 / 3</td><td class="mono">5 / 1 / 4</td></tr>
              <tr class="row-highlight"><td><strong>Wall impacts (±3 &amp; ±5) · TP/FP/FN</strong></td><td class="mono"><strong>4 / 0 / 3</strong></td><td class="mono"><strong>4 / 0 / 3</strong></td></tr>
              <tr><td>Stroke–wall pairing (±3) · TP/FP/FN</td><td class="mono">3 / 1 / 4</td><td class="mono">3 / 1 / 4</td></tr>
              <tr><td>Stroke–wall pairing (±5) · TP/FP/FN</td><td class="mono">4 / 0 / 3</td><td class="mono">4 / 0 / 3</td></tr>
              <tr><td>Correct stroke class (of ±5 matched)</td><td class="mono">5/5 (100%)</td><td class="mono">5/5 (100%)</td></tr>
            </tbody>
          </table>
        </div>
        <p style="font-size:0.8rem; color:var(--text-muted);">Evidence: <code>outputs/session05_new_detector_frozen_20261127/</code> · Model hash: <code>595f07e5...6b2e2</code></p>
      `
    },
    'SESSION_EVENT_COMPARISON_2026-11-27.md': {
      badge: 'Session Comparison · 27.11.2026',
      title: 'Per-Session Event Comparison (01, 02, 06, 03)',
      path: 'docs/SESSION_EVENT_COMPARISON_2026-11-27.md',
      html: `
        <p>Full-video runs on Train (<code>01, 02, 06</code>) and Val (<code>03</code>) comparing the frozen new model against historical reference runs using identical labels, calibrations, thresholds, and Pose data. (This point comparison used historical Kalman runs; production and generalization evaluations use direct RF-DETR tracking).</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Session &amp; Split</th><th>Contacts F1 (±5 / ±3)</th><th>Wall Impacts F1 (±5 / ±3)</th><th>Pairing F1 (±5 / ±3)</th><th>Stroke Class (±5)</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>session01</strong> · Train</td><td><span class="mono">66.7%</span> → <span class="mono">66.7%</span></td><td><span class="mono">80.0%</span> → <span class="mono">80.0%</span></td><td><span class="mono">100%</span> → <span class="mono">100%</span></td><td><span class="mono">3/3</span> → <span class="mono">3/3</span></td></tr>
              <tr><td><strong>session02</strong> · Train</td><td><span class="mono">62.5%</span> → <span class="mono">62.5%</span></td><td><span class="mono">66.7%</span> → <span class="mono">66.7%</span></td><td><span class="mono">50.0%</span> → <span class="mono">50.0%</span></td><td><span class="mono">5/5</span> → <span class="mono">5/5</span></td></tr>
              <tr class="row-highlight"><td><strong>session03</strong> · Val</td><td><strong>±5: <span class="mono">26.1%</span> → <span class="mono">34.8%</span></strong> (±3: <span class="mono">17.4%</span> → <span class="mono">26.1%</span>)</td><td><span class="mono">69.6%</span> → <span class="mono">69.6%</span></td><td><strong>±5: <span class="mono">12.5%</span> → <span class="mono">23.5%</span></strong> (±3: <span class="mono">0%</span> → <span class="mono">11.8%</span>)</td><td><strong><span class="mono">3/3</span> → <span class="mono">4/4</span></strong></td></tr>
              <tr><td><strong>session06</strong> · Train</td><td>±5: <span class="mono">50.0%</span> → <span class="mono">52.9%</span> (±3: <span class="mono">50.0%</span> → <span class="mono">47.1%</span>)</td><td><span class="mono">73.7%</span> → <span class="mono">70.3%</span></td><td>±5: <span class="mono">32.3%</span> → <span class="mono">33.3%</span> (±3: <span class="mono">32.3%</span> → <span class="mono">26.7%</span>)</td><td><span class="mono">5/9</span> → <span class="mono">5/9</span></td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Methodological Note:</strong> These sessions were used for training and model selection and are not an independent test. All sessions maintained <span class="mono">0 FP</span> on wall impacts.</p>
        <p style="font-size:0.8rem; color:var(--text-muted);">Evidence: <code>outputs/session_comparison_new_detector_20261127/summary.json</code></p>
      `
    },
    'YOUTUBE_DATA_READINESS_2026-11-27.md': {
      badge: 'Data Readiness & Protocol · 27-28.11.2026',
      title: 'YouTube Data Readiness & Combined Training Dataset (149/48)',
      path: 'docs/YOUTUBE_DATA_READINESS_2026-11-27.md',
      html: `
        <p><strong>Local COCO Dataset:</strong> <code>data/processed/youtube_round_combined_v1/</code> merges <span class="mono">149</span> train images (<span class="mono">111</span> original from <code>01, 02, 06</code> + <span class="mono">38</span> from <code>YouTube 01-02</code>) and <span class="mono">48</span> validation images (<span class="mono">38</span> from <code>session03</code> + <span class="mono">10</span> from <code>YouTube 03</code>). Fully excluded: <code>session04</code>, <code>session05</code>, <code>session07</code>, and <code>YouTube 04</code>.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>YouTube Split</th><th>Video</th><th>Approved Images</th><th>Player Boxes</th><th>Racket Boxes</th><th>Ball Boxes</th><th>Events &amp; Calibration</th></tr>
            </thead>
            <tbody>
              <tr><td>Train</td><td><code>YouTube 01</code></td><td class="mono">18</td><td class="mono" colspan="3">Train total (01+02): 38 player, 37 racket, 37 ball</td><td>2 calibration segments (cut at frame 543) · 6+6 pairs · 5.5 m</td></tr>
              <tr><td>Train</td><td><code>YouTube 02</code></td><td class="mono">20</td><td class="mono" colspan="3">Frame 390 fix approved (no wall targets labeled)</td><td>Fixed wide wall ROI (<code>fixed_wide</code>) · 11 contacts &amp; 11 impacts · 3.7 m</td></tr>
              <tr><td>Val</td><td><code>YouTube 03</code></td><td class="mono">10</td><td class="mono">9</td><td class="mono">9</td><td class="mono">8</td><td>Frame 0 empty · 5 contacts &amp; 4 impacts · 4.5 m</td></tr>
              <tr class="row-highlight"><td><strong>Held-out Test</strong></td><td><code>YouTube 04</code></td><td class="mono">13</td><td class="mono">13</td><td class="mono">13</td><td class="mono">12</td><td>Evaluated post-freeze · 6 contacts &amp; 6 wall impacts · 4.5 m</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Integrity &amp; Weights Checks:</strong> All 48 train/val annotations and 187 source images passed existence, SHA256 hash, dimension, box-bounds, and zero-leakage checks. Previous detector weights (<code>weights.pt</code>, <span class="mono">487</span> tensors) were class-remapped (<span class="mono">1-3 → 0-2</span>) and fine-tuned on <span class="mono">GTX 1660 SUPER (6GB)</span>.</p>
      `
    },
    'YOUTUBE_TRAINING_PREPARATION.md': {
      badge: 'Labeling & Prep Guide · Stage 22',
      title: 'Local Preparation & Labeling Guidelines for YouTube Training',
      path: 'docs/YOUTUBE_TRAINING_PREPARATION.md',
      html: `
        <p>This prep document defines sampling, clip trimming, and bounding-box labeling rules for the four YouTube wall-tennis videos (up to 20 s per clip, ~1 fps sampling for object detection, continuous playback for event labeling):</p>
        <ul style="padding-inline-start:1.2rem; display:grid; gap:0.4rem;">
          <li><strong>Visual inspection &amp; trimming:</strong> Clip <code>01</code> trimmed to <span class="mono">1,035</span> frames (before volleys) with 2 calibration segments split at frame <span class="mono">543</span>. Graphic wall targets in <code>02</code> and text overlays in <code>03</code> were excluded from ball labels.</li>
          <li><strong>Box rules (<code>player</code>, <code>tennis_ball</code>, <code>tennis_racket</code>):</strong> Tight boxes only for clearly visible objects. Shadows, wall targets, and motion artifacts are never labeled as balls, and occluded balls are not guessed.</li>
          <li><strong>Strict split isolation:</strong> Split by whole video only (<code>01, 02</code> Train, <code>03</code> Val, <code>04</code> post-freeze Test) to prevent temporal/visual leakage across frames of the same clip.</li>
        </ul>
        <p style="font-size:0.8rem; color:var(--text-muted);">Data paths: <code>data/processed/youtube_training_frames_v1/</code> · <code>data/annotations/youtube_training_v1/</code></p>
      `
    },
    'nms-diagnostic.json': {
      badge: 'NMS Diagnostic Data · 30.11.2026',
      title: 'NMS & Wall-Rejection Diagnostic Data (YouTube 06 · 412 Frames)',
      path: 'reports/process/stages/24-ball-diagnostics/nms-diagnostic.json',
      html: `
        <p>Audit of temporal <code>NMS</code> and wall-impact rejection gates on <code>YouTube 06</code> (<span class="mono">412</span> frames, <span class="mono">263</span> frames with observed ball). Ball detections per frame: <span class="mono">0</span> in <span class="mono">149</span> frames, <span class="mono">1</span> in <span class="mono">151</span>, <span class="mono">2</span> in <span class="mono">101</span>, <span class="mono">3</span> in <span class="mono">8</span>, and <span class="mono">4</span> in <span class="mono">3</span> frames.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Variant / Filter</th><th>Wall Candidates</th><th>Streaming Walls</th><th>Pairs</th><th>Main Rejections (no pos / no impulse / NMS / racket / ROI / floor)</th></tr>
            </thead>
            <tbody>
              <tr class="row-highlight"><td><strong>Default (<code>default</code>)</strong></td><td class="mono">0</td><td class="mono">0</td><td class="mono">0</td><td class="mono">149 / 186 / 36 / 12 / 6 / 4</td></tr>
              <tr><td>No temporal NMS (<code>no_temporal_nms</code>)</td><td class="mono">0</td><td class="mono">0</td><td class="mono">0</td><td class="mono">149 / 186 / 0 / 22 / 17 / 19</td></tr>
              <tr><td>Guard before NMS (<code>guard_before_nms</code>)</td><td class="mono">0</td><td class="mono">0</td><td class="mono">0</td><td class="mono">149 / 186 / 0 / 22 / 17 / 19</td></tr>
              <tr><td>Relax speed only (<code>relax_speed</code>)</td><td class="mono">0</td><td class="mono">0</td><td class="mono">0</td><td class="mono">149 / 186 / 36 / 2 / 11 / 9</td></tr>
              <tr><td>Relax wall ROI only (<code>relax_wall_roi</code>)</td><td class="mono">10</td><td class="mono">10</td><td class="mono">0</td><td class="mono">149 / 186 / 36 / 12 / 0 / 0</td></tr>
              <tr><td>Relax speed + ROI</td><td class="mono">20</td><td class="mono">20</td><td class="mono">0</td><td class="mono">149 / 186 / 36 / 2 / 0 / 0</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Conclusion:</strong> Even completely disabling <code>NMS</code> leaves <span class="mono">0</span> wall impacts and <span class="mono">0</span> pairs (alongside <span class="mono">8</span> streaming contacts). Relaxing the wall ROI yields <span class="mono">10–20</span> false wall candidates and still <span class="mono">0</span> pairs—proving the bottleneck is distractors and missing wall-side ball detections, not NMS.</p>
      `
    },
    'full-pipeline-all-gt.json': {
      badge: 'Full Benchmark · 01.12.2026',
      title: 'Full Pipeline Results Across 11 GT Videos (7,516 Frames · ±5)',
      path: 'reports/process/stages/25-exact-original-retrain/full-pipeline-all-gt.json',
      html: `
        <p>End-to-end comparison between <code>old_system</code>, <code>new_v2_detector_only</code>, and <code>new_system</code> (<code>v2</code> + Fix #1 2D normalization + Fix #2 conditional <code>Wall-Crop</code> on <span class="mono">1,048</span> frames) across all <span class="mono">11</span> GT videos (<span class="mono">7,516</span> frames).</p>
        <p style="margin:0.5rem 0 0.35rem; font-size:0.88rem; color:var(--text-muted);"><strong><bdi dir="ltr">F1</bdi> Legend (<bdi dir="ltr" class="mono">±5</bdi> frames tolerance):</strong> <strong class="mono">C</strong> = Racket Contacts · <strong class="mono">W</strong> = Wall Impacts · <strong class="mono">P</strong> = Stroke–Wall Pairing.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Split (GT: C/W/P)</th><th>Old System (F1)</th><th>v2 Detector Only (F1)</th><th>Full v2 + Fix #1+#2 (F1)</th></tr>
            </thead>
            <tbody>
              <tr class="row-highlight"><td><strong>All 11 Videos</strong> (<span class="mono">111/105/102</span>)</td><td class="mono">C 65.3% · W 61.9% · P 46.5%</td><td class="mono">C 72.5% · W 61.8% · P 48.2%</td><td class="mono"><strong>C 72.5% · W 71.8% · P 60.7%</strong></td></tr>
              <tr class="row-highlight"><td><strong>YouTube 01–04</strong> (<span class="mono">32/33/31</span>)</td><td class="mono">C 57.7% · W 15.8% · P 11.8%</td><td class="mono">C 81.2% · W 16.7% · P 12.1%</td><td class="mono"><strong>C 81.2% · W 65.4% · P 63.8%</strong></td></tr>
              <tr><td><strong>Indoor 01–07</strong> (<span class="mono">79/72/71</span>)</td><td class="mono">C 68.1% · W 76.9% · P 57.4%</td><td class="mono">C 68.5% · W 75.9% · P 59.3%</td><td class="mono">C 68.5% · W 74.6% · P 59.3%</td></tr>
              <tr><td><strong>YouTube 04 Holdout</strong> (<span class="mono">6/6/6</span>)</td><td class="mono">C 25.0% · W 0.0% · P 0.0%</td><td class="mono">C 72.7% · W 0.0% · P 0.0%</td><td class="mono"><strong>C 72.7% · W 50.0% · P 50.0%</strong></td></tr>
              <tr><td><strong>session05 Final Test</strong> (<span class="mono">9/7/7</span>)</td><td class="mono">C 75.0% · W 72.7% · P 72.7%</td><td class="mono">C 75.0% · W 72.7% · P 72.7%</td><td class="mono">C 75.0% · W 72.7% · P 72.7%</td></tr>
              <tr><td><strong>session07 Holdout</strong> (<span class="mono">10/8/8</span>)</td><td class="mono">C 73.7% · W 93.3% · P 71.4%</td><td class="mono">C 73.7% · W 85.7% · P 71.4%</td><td class="mono">C 73.7% · W 85.7% · P 71.4%</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Stroke Side Classification (Pose):</strong> <span class="mono">65/66</span> (<strong class="mono">98.5%</strong>) across all 11 videos, and <span class="mono">100.0%</span> on YouTube (<span class="mono">25/25</span>), <code>session05</code>, and <code>session07</code>.</p>
      `
    },
    'fix1-fix2-windowed.json': {
      badge: 'Ablation Study · 01.12.2026',
      title: 'Fix #1 (2D Normalization) & Fix #2 (Windowed Wall-Crop) Ablation',
      path: 'reports/process/stages/25-exact-original-retrain/fix1-fix2-windowed.json',
      html: `
        <p>Isolated impact of each fix on top of <code>v2</code> weights (<span class="mono">2fed23dd</span>). Post-contact windowed crop ratio: <span class="mono">36.0%–50.3%</span> on <code>YouTube 01–04</code> and <span class="mono">22.4%–40.3%</span> on indoor <code>sessions 01–03</code>.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Group</th><th>Baseline (<code>prod_baseline</code>) · W / P</th><th>Fix #1 Only · W / P</th><th>#1 + Crop (0.30) · W / P</th><th>#1 + Crop (0.25) · W / P</th></tr>
            </thead>
            <tbody>
              <tr class="row-highlight"><td><strong>YouTube 01–03</strong></td><td class="mono">3/0/24 · 2/0/23</td><td class="mono">11/0/16 · 9/1/16</td><td class="mono">13/3/14 · 11/2/14</td><td class="mono"><strong>14/3/13 · 12/2/13</strong></td></tr>
              <tr class="row-highlight"><td><strong>YouTube 04 (Holdout)</strong></td><td class="mono">0/0/6 · 0/0/6</td><td class="mono">0/0/6 · 0/0/6</td><td class="mono">1/0/5 · 1/0/5</td><td class="mono"><strong>2/0/4 · 2/0/4</strong></td></tr>
              <tr><td><strong>Sessions 01–03 (Indoor)</strong></td><td class="mono">13/0/11 · 7/2/16</td><td class="mono">13/1/11 · 7/2/16</td><td class="mono">14/2/10 · 6/4/17</td><td class="mono">14/2/10 · 6/4/17</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Conclusion:</strong> Fix #1 alone lifted <code>YouTube 01–03</code> walls from <span class="mono">3</span> to <span class="mono">11</span> (<span class="mono">0 FP</span>), while <code>YouTube 04</code> required <code>Wall-Crop</code> (Fix #2) to spot the tiny ball (<span class="mono">0/6 → 2/6</span>). Because cropping indoors added FPs and lost 1 pair (<span class="mono">7 → 6</span>), we gated <code>Wall-Crop</code> behind <code>wall_coverage &lt; 0.42</code> so it activates only for distant walls.</p>
      `
    },
    'hard-frames-manifest.json': {
      badge: 'Hard-Frames Manifest · 29–30.11.2026',
      title: '37 Hard-Frame Review & Labeling Manifest (YouTube 01–03)',
      path: 'reports/process/stages/24-ball-diagnostics/hard-frames-manifest.json',
      html: `
        <p>Manifest of <strong class="mono">37</strong> hard-frame candidates mined from original vs. previous YouTube model disagreements (confidence <span class="mono">0.50</span>) to eliminate recurring shoe and wall-mark false positives, all verified and labeled (<span class="mono">37/37</span>) for <code>v2</code> training.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Video</th><th>Frames (FPS)</th><th>Candidates</th><th>Selection Breakdown</th><th>Split Policy</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>YouTube 01</strong></td><td class="mono">1,032 (59.94)</td><td class="mono">12</td><td><span class="mono">4</span> multiple_balls · <span class="mono">4</span> persistent_location · <span class="mono">4</span> shoe_area</td><td>Training source (edited clip)</td></tr>
              <tr><td><strong>YouTube 02</strong></td><td class="mono">597 (29.95)</td><td class="mono">13</td><td><span class="mono">4</span> multiple_balls · <span class="mono">4</span> persistent_location · <span class="mono">4</span> shoe_area · <span class="mono">1</span> no_ball</td><td>Training source</td></tr>
              <tr class="row-highlight"><td><strong>YouTube 03</strong></td><td class="mono">287 (30.00)</td><td class="mono">12</td><td><span class="mono">4</span> persistent_location · <span class="mono">4</span> multiple_balls · <span class="mono">4</span> shoe_area</td><td><strong>Validation only (kept out of training)</strong></td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Methodological note:</strong> <code>YouTube 03</code> remained strictly out of training to validate distractor cleanup (<span class="mono">0 FP</span> in Stage 4), and <code>YouTube 04</code> was never touched by the manifest.</p>
      `
    },
    'summary.json': {
      badge: 'TrackNet V1 Localization · 29.11.2026',
      title: 'Ball Localization: Zero-Shot TrackNet V1 vs. RF-DETR (30px Tolerance)',
      path: 'reports/process/stages/23-tracknet/summary.json',
      html: `
        <p>Point localization check (<code>within 30px</code>, <code>letterbox</code>) of public pretrained <code>TrackNet V1</code> vs. <code>RF-DETR</code> across <span class="mono">27</span> YouTube wall-impact frames and <span class="mono">200</span> indoor ball-center samples.</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Clip / Split</th><th>Visible Samples</th><th>TrackNet V1 (≤30px)</th><th>RF-DETR (≤30px)</th><th>Absent Samples (FP)</th></tr>
            </thead>
            <tbody>
              <tr><td><code>YouTube 01</code> (wall impacts)</td><td class="mono">12</td><td class="mono"><strong>6 / 12</strong></td><td class="mono">0 / 12</td><td class="mono">0 (0 / 0)</td></tr>
              <tr><td><code>YouTube 02</code> (wall impacts)</td><td class="mono">11</td><td class="mono"><strong>7 / 11</strong></td><td class="mono">3 / 11</td><td class="mono">0 (0 / 0)</td></tr>
              <tr><td><code>YouTube 03</code> (wall impacts)</td><td class="mono">4</td><td class="mono"><strong>4 / 4</strong></td><td class="mono">3 / 4</td><td class="mono">0 (0 / 0)</td></tr>
              <tr class="row-highlight"><td><strong>Total YouTube (Wall)</strong></td><td class="mono">27</td><td class="mono"><strong>17 / 27 (63.0%)</strong></td><td class="mono">6 / 27 (22.2%)</td><td class="mono">—</td></tr>
              <tr><td><code>session01</code> (ball centers)</td><td class="mono">33</td><td class="mono">1 / 33</td><td class="mono"><strong>33 / 33</strong></td><td class="mono">15 (TN 0 / RF 1)</td></tr>
              <tr><td><code>session02</code> (ball centers)</td><td class="mono">50</td><td class="mono">2 / 50</td><td class="mono"><strong>50 / 50</strong></td><td class="mono">27 (TN 0 / RF 4)</td></tr>
              <tr><td><code>session06</code> (ball centers)</td><td class="mono">117</td><td class="mono">1 / 117</td><td class="mono"><strong>115 / 117</strong></td><td class="mono">20 (TN 1 / RF 1)</td></tr>
              <tr class="row-highlight"><td><strong>Total Indoor Room</strong></td><td class="mono">200</td><td class="mono">4 / 200 (2.0%)</td><td class="mono"><strong>198 / 200 (99.0%)</strong></td><td class="mono">—</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Unlabeled shorts:</strong> <code>ATrguZby6H4</code> (<span class="mono">134/199</span> positions in <span class="mono">22.3s</span>), <code>T1U_highres</code> (<span class="mono">310/412</span> in <span class="mono">43.7s</span>). TrackNet's distant-wall advantage (<span class="mono">63.0%</span>) does not generalize to the indoor room (<span class="mono">2.0%</span>) without domain fine-tuning.</p>
      `
    },
    'pairing_fusion_summary.json': {
      badge: 'TrackNet Fusion Study · 29.11.2026',
      title: 'TrackNet V1 Pairing Fusion Experiment Data (80px Gate)',
      path: 'reports/process/stages/23-tracknet/pairing_fusion_summary.json',
      html: `
        <p>Exploratory test of two <code>TrackNet V1</code> fusion modes over <code>RF-DETR</code> (<span class="mono">80px</span> max distance): <code>tracknet_fallback</code> (fill missing ball frames) and <code>tracknet_gated</code> (filter RF-DETR ball boxes by TrackNet proximity).</p>
        <div class="table-wrap">
          <table class="table-compact">
            <thead>
              <tr><th>Segment</th><th>Baseline · Pairs TP/FP/FN</th><th>Fallback · Pairs</th><th>Gated · Pairs</th></tr>
            </thead>
            <tbody>
              <tr><td><code>youtube01a</code></td><td class="mono">0 / 0 / 5</td><td class="mono">0 / 0 / 5</td><td class="mono">0 / 0 / 5</td></tr>
              <tr><td><code>youtube01b</code></td><td class="mono">0 / 0 / 6</td><td class="mono">0 / 0 / 6</td><td class="mono">0 / 0 / 6</td></tr>
              <tr><td><code>youtube02</code></td><td class="mono">2 / 1 / 8</td><td class="mono">2 / 1 / 8</td><td class="mono">1 / 0 / 9</td></tr>
              <tr><td><code>youtube03</code></td><td class="mono">0 / 0 / 4</td><td class="mono">0 / 0 / 4</td><td class="mono">0 / 0 / 4</td></tr>
              <tr class="row-highlight"><td><code>session01</code> (Indoor)</td><td class="mono"><strong>2 / 0 / 0</strong></td><td class="mono">2 / 0 / 0</td><td class="mono">0 / 0 / 2 (regression)</td></tr>
            </tbody>
          </table>
        </div>
        <p><strong>Decision:</strong> Neither fusion variant improved YouTube pairing (<span class="mono">2/1/23</span> fallback, <span class="mono">1/0/24</span> gated), and <code>gated</code> erased indoor pairs (<span class="mono">2/0/0 → 0/0/2</span>). Kept out of production.</p>
      `
    }
  };

  let currentLang = (() => {
    try {
      const q = new URLSearchParams(root.location.search).get('lang');
      if (q === 'en' || q === 'he') return q;
      const saved = root.localStorage.getItem(LANG_KEY);
      if (saved === 'en' || saved === 'he') return saved;
    } catch { /* ignore */ }
    return document.documentElement.lang?.toLowerCase().startsWith('en') ? 'en' : 'he';
  })();

  const origHtmlMap = new WeakMap();
  const origAttrMap = new WeakMap();
  const origDirAttrMap = new WeakMap();
  const origTextMap = new WeakMap();
  let origTitle = null;
  let origMetaDesc = null;

  function isEn() { return currentLang === 'en'; }
  function getLang() { return currentLang; }

  function hasBlockChild(el) {
    for (const c of el.children) {
      if (!inlineOnly.has(c.tagName) || hasBlockChild(c)) return true;
    }
    return false;
  }

  function hasHeText(el) {
    for (const n of el.childNodes) {
      if (n.nodeType === 3 && heRe.test(n.nodeValue)) return true;
      if (n.nodeType === 1 && n.tagName !== 'SCRIPT' && n.tagName !== 'STYLE' && hasHeText(n)) return true;
    }
    return false;
  }

  function translateElementTree(el) {
    if (!el || ['SCRIPT', 'STYLE', 'MJX-CONTAINER'].includes(el.tagName)) return;
    if (el.id === 'langToggle' || el.id === 'doc-viewer-body') return;

    for (const a of attrNames) {
      const v = el.getAttribute(a);
      if (v) {
        const key = norm(v);
        if (ATTR_EN[key]) {
          if (!origAttrMap.has(el)) origAttrMap.set(el, {});
          const saved = origAttrMap.get(el);
          if (!(a in saved)) saved[a] = v;
          el.setAttribute(a, ATTR_EN[key]);
        }
      }
    }

    if (
      el !== document.body &&
      !el.classList.contains('header-actions') &&
      !el.classList.contains('hero-actions') &&
      !el.classList.contains('subnav-inner') &&
      hasHeText(el) &&
      !hasBlockChild(el)
    ) {
      const key = norm(el.innerHTML);
      let translated = HTML_EN[key] || EXTRA_HTML_EN[key] || translateTimelineTip(key);
      if (!translated && el.id === 'contact-error-review-link') {
        translated = HTML_EN['<a href="#contact-error-review-dialog" id="contact-error-review-link" aria-haspopup="dialog" aria-controls="contact-error-review-dialog">פתיחת סקירת השגיאות · 4 מקרים</a>'];
      }
      if (translated) {
        if (!origHtmlMap.has(el)) origHtmlMap.set(el, el.innerHTML);
        el.innerHTML = translated;
        // Also translate any attributes on inline descendants that were replaced or preserved
        return;
      }
    }

    for (const n of el.childNodes) {
      if (n.nodeType === 3 && heRe.test(n.nodeValue)) {
        const k = norm(n.nodeValue);
        if (HTML_EN[k] || EXTRA_HTML_EN[k]) {
          if (!origTextMap.has(n)) origTextMap.set(n, n.nodeValue);
          n.nodeValue = HTML_EN[k] || EXTRA_HTML_EN[k];
        }
      } else if (n.nodeType === 1) {
        translateElementTree(n);
      }
    }
  }

  function restoreElementTree(el) {
    if (!el || ['SCRIPT', 'STYLE', 'MJX-CONTAINER'].includes(el.tagName)) return;
    if (el.id === 'langToggle' || el.id === 'doc-viewer-body') return;

    const savedAttrs = origAttrMap.get(el);
    if (savedAttrs) {
      for (const [a, v] of Object.entries(savedAttrs)) {
        el.setAttribute(a, v);
      }
    }
    if (origHtmlMap.has(el)) {
      el.innerHTML = origHtmlMap.get(el);
      return;
    }
    for (const n of el.childNodes) {
      if (n.nodeType === 3 && origTextMap.has(n)) {
        n.nodeValue = origTextMap.get(n);
      } else if (n.nodeType === 1) {
        restoreElementTree(n);
      }
    }
  }

  function syncAppLinks(en) {
    document.querySelectorAll('a[data-app-launch], a[href="/"], a[href="/?lang=en"]').forEach(a => {
      a.setAttribute('href', en ? '/?lang=en' : '/');
    });
  }

  function syncDirAttributes(en) {
    const ids = [
      'contact-event-review',
      'contact-error-review-dialog',
      'event-session-results-dialog',
      'doc-viewer-dialog',
      'image-viewer-dialog'
    ];
    ids.forEach(id => {
      const el = document.getElementById(id);
      if (!el) return;
      if (!origDirAttrMap.has(el)) origDirAttrMap.set(el, el.getAttribute('dir') || 'rtl');
      el.setAttribute('dir', en ? 'ltr' : origDirAttrMap.get(el));
    });
  }

  function applyReportLanguage(lang) {
    currentLang = lang === 'en' ? 'en' : 'he';
    try { root.localStorage.setItem(LANG_KEY, currentLang); } catch { /* ignore */ }
    const en = isEn();
    if (origTitle === null) origTitle = document.title;
    const metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc && origMetaDesc === null) origMetaDesc = metaDesc.getAttribute('content');

    document.documentElement.lang = en ? 'en' : 'he';
    document.documentElement.dir = en ? 'ltr' : 'rtl';
    document.title = en ? META_EN.title : origTitle;
    if (metaDesc) metaDesc.setAttribute('content', en ? META_EN.description : origMetaDesc);

    syncDirAttributes(en);
    if (en) translateElementTree(document.body);
    else restoreElementTree(document.body);
    syncAppLinks(en);

    const toggle = document.getElementById('langToggle');
    if (toggle) {
      toggle.textContent = en ? 'עברית' : 'EN';
      toggle.setAttribute('aria-label', en ? 'החלפת שפה לעברית' : 'Switch language to English');
    }

    if (typeof root.refreshReportI18n === 'function') {
      root.refreshReportI18n();
    }
  }

  root.REPORT_I18N = {
    isEn,
    getLang,
    applyReportLanguage,
    DOC_REPORTS_EN,
    HTML_EN,
    ATTR_EN
  };
})(typeof window !== 'undefined' ? window : globalThis);
