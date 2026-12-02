# Tennis AI Coach

פרויקט גמר לבניית מערכת שמנתחת אימון טניס מול קיר מתוך וידאו יחיד מסמארטפון (ללא חיישנים). הפרויקט נבנה בגישה מחקרית: קודם מגדירים חוזה נתונים, תיוג בלתי־תלוי ומדדי הצלחה, מקפיאים את הפייפליין לפני המבחנים החיצוניים, ורק אז מחברים אותו לאפליקציית Web מלאה.

## מצב נוכחי (28.11.2026)

**עדכון הפעלה:** הגלאי פועל מקומית. תוקנה עצירת העלאת החלקים בזמן כיול או התחלת ניתוח; לאחר התיקון המשתמשת אישרה שהאפליקציה עובדת. בהרצה אחת נשמרו 660 פריימים וזמן עבודה של כ־62.3 שניות, ללא ייצוא MP4; זו מדידה נקודתית, לא הבטחת ביצועים או הערכת דיוק. [פרטים ומגבלות](docs/PROJECT_STATUS.md).

**session07:** בשני המודלים הוערכו עשרה מגעים ושמונה זוגות מתויגים; המקור בלבד זיהה שבעה מגעים ומודל המקור עם YouTube שישה, ושניהם זיהו שש פגיעות קיר וחמישה זוגות ב־±5. לשניהם שני מגעים עודפים וזוג עודף אחד. שני מגעים ללא פגיעה מתויגת אינם במכנה הזוגות; הסרטון הוחרג בעבר מסיבה שאינה מתועדת וסביבת צילום חדשה לא אומתה. [פירוט ומגבלות](docs/SESSION07_HOLDOUT_COMPARISON_2026-11-28.md).

**בדיקות אירועים וביקורת:** ב־YouTube 04 תויגו ונסקרו שישה זוגות מגע–קיר; באותן הגדרות המודל הקודם זיהה מגע אחד והחדש ארבעה, ושניהם החמיצו את כל שש פגיעות הקיר והזוגות. בניסוי אימון מבוקר על `session05` מודל המקור בלבד זיהה `6/9` מגעים לעומת `5/9` במודל עם YouTube; שני המודלים זיהו `4/7` פגיעות קיר ו־`4/7` זוגות ב־±5. אלו סרטונים בודדים, הסקירה בוצעה בידי המתייגת המקורית ו־`session05` כבר נחשף בעבר. [אירועי YouTube 04](docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md) · [ניסוי הביקורת](docs/SESSION05_YOUTUBE_ABLATION_2026-11-28.md).

**אימון ו־inference:** המודל החדש אומן מקומית במשך 19 אפוקים ממשקלי הגלאי הקיים. על 13 תמונות מבחן מ־YouTube 04 התקבל mAP@50 של 79.0% לעומת 58.9% למודל הקודם. המדגם קטן והתיבות הן הערכות חזותיות שאושרו. לבקשת המשתמשת, ברירת המחדל באפליקציה היא כעת משקלי מודל Roboflow המקורי לאחר התאמת מזהי מחלקות להרצה מקומית, ללא אימון נוסף. זהות מלאה לפלט שירות הענן אינה מובטחת. [דוח המבחן](docs/YOUTUBE04_DETECTOR_TEST_2026-11-27.md).

בבדיקה טכנית של חמישה פריימים מ־session05 התקבלו מיקומי שחקן ומחבט קרובים לפלט הענן השמור, ובפריים אחד היה בענן זיהוי כדור נוסף. תוצאת המדגם ופקודת השחזור מופיעות ב[תמונת המצב](docs/PROJECT_STATUS.md).

**שלב 22 — סבב אימון נוסף מסרטוני YouTube:** נבנה מערך מקומי עם 149 תמונות אימון ו־48 אימות; האימון וההשוואות הסתיימו. תויגו אירועים בסרטונים 01–04, וב־04 בוצעו בדיקת עצמים על מדגם והשוואת אירועים לאורך הסרטון. תוצאות האירועים מעורבות: ב־session05 זיהוי המגעים ירד במודל החדש. `session04` שמור לבדיקת כיסוי כדור פנימית בלבד ואינו משמש לאימון או לבחירת מודל בסבב זה; `session05` ו־YouTube 04 אינם משמשים לכוונון. [תמונת מצב](docs/PROJECT_STATUS.md) · [השוואת אירועים](docs/SESSION_EVENT_COMPARISON_2026-11-27.md).

המערכת עברה את שלב המחקר והאימות הקפוא (`Blind Final Test` על `session05`) ומשולבת באפליקציית Web מקומית מלאה (`FastAPI` + SSE + כיול קיר ב־4 פינות + דשבורד MP4 מסונכרן):

| שכבה במנוע הקפוא | תוצאה כוללת (6 סשנים, `01–06`) | תוצאה ב־`Blind Final Test` (`session05`) |
|---|---|---|
| **זיהוי עצמים (`RF-DETR Small`)** | `97.7% mAP@50` (187 תמונות; כיסוי כדור `40.8%–78.0%`) | `48.9%` כיסוי כדור (`278/569` פריימים), `8.9 ms` חציוני |
| **מנח גוף (`MediaPipe Pose`)** | `93.9%` על פריימים עם שחקן (`3,458/3,682`) | `96.68%` על שחקן (`408/422`) |
| **מגעי מחבט (`Contact NMS`)** | `58.6% Recall · 74.5% Precision` ב־`±5` (`41/70` מגעים) | `6/9` (`66.7% R`, `85.7% P`, `75.0% F1`) ב־`±5`; `5/9` ב־`±3` |
| **פגיעות קיר (`Wall Impulse Raw`)** | **`63.1% Recall · 100.0% Precision` (`41/65`, `0 FP`)** | **`4/7`** (`57.1% R`, **`100.0% P`**, `72.7% F1` ב־`±1/±3/±5`)* |
| **זיווג חבטה–קיר (`Pairing NMS`)** | `43.1% Recall · 84.8% Precision` ב־`±5` | **`4/7`** (`57.1% R`, **`100.0% P`**, `72.7% F1` ב־`±5`) |
| **סיווג `Forehand / Backhand`** | `95.7%` (`22/23` מהחבטות המסווגות, `100%` ב־`01–05`) | `5/5` מהמסווגות (`4/4` זוגות = `100%`), עם `handedness="left"` |

\* כל שלוש פגיעות הקיר שפוספסו ב־`session05` (פריימים `11`, `262`, `344`) נבעו מ־`0` זיהויי כדור ב־`RF-DETR` בחלון `±3` פריימים.

### מה מומש באפליקציית המוצר (19–20.11.2026)

* **אשף Web ב־4 שלבים (`/` ב־[web/app_modern.html](web/app_modern.html)):** אימון וסרטון, כיול הקיר, ניתוח ותוצאות. בחירת יד דומיננטית ומרחק מהקיר (`2.0–6.0 מ'`), כיול ב־4 פינות ותובנות אימון המבוססות על הנתונים הזמינים. קובצי הממשק הקלאסי חסרים בעותק הנוכחי ומסומנים למחיקה; הנתיב הישן אינו תקין.
* **סריקת ניתוח במעבר אחד והעלאה מדורגת (`StreamingSessionAnalyzer`, `ProgressiveVideoReader`):** העלאת וידאו ברקע ב־chunks של `4MB` במקביל לכיול המקומי (`PUT /sessions/{id}/upload-chunk`), זיהוי מקומי בפריימים ברצף, והזרמת חבטות וסטטוס בזמן אמת דרך SSE (`GET /sessions/{id}/events`).
* **דוח המחקר וההנדסה הרשמי:** [reports/process/index_new.html](reports/process/index_new.html) זמין מתוך האפליקציה בנתיב `/research/index_new.html`, וכולל קישורים בחזרה לאפליקציה המקומית בהדר ובהירו. הדוח מיוצא גם כ־[TENNIS_AI_COACH_PROCESS_REPORT.pdf](TENNIS_AI_COACH_PROCESS_REPORT.pdf).
* **צפייה ותיקוני שימושיות:** נגן canvas מציג תוצאות לצד סרטון המקור לפני ייצוא MP4; צפייה מוגדלת נפתחת בחלון מודאלי. מסלול הכדור נקטע בפערי זיהוי, קפיצות והיפוכים חדים. [תוכנית השהיה היסטורית](docs/superpowers/plans/2026-11-20-video-latency-improvements.md) אינה רשימת מצב נוכחי.

## ציוני דרך (שלבים 0–22)

* **שלבים 0–8:** חוזה נתונים, פיצול סשנים (`Train` `01, 02, 06` / `Validation` `03, 04` / `Test` `05`), דאטהסט `187` תמונות ואימון `RF-DETR Small` (`97.7% mAP@50`).
* **שלבים 9–10:** שילוב `MediaPipe Pose` במצב `VIDEO` ו־ablation למעקב `Kalman + Recovery` על 292 תיוגי מרכז כדור ידניים — נעילת `RF-DETR (Raw)` עקב החלקת `Δvy` ופגיעה בפגיעות קיר ב־Kalman.
* **שלבים 11–16:** גלאי מגעי מחבט (`Contact`), שלילת כללים אנכיים/קוסינוס לקיר, נעילת `Wall Impulse` (`100% Precision`, `0 FP`), ומימוש שכבת הזיווג ומהירות הכדור (`analytics/pairing.py`).
* **שלבים 17–19 (`ADR-025`–`ADR-028`):** הרצת `Validation` חד־פעמית (`03, 04`), מעבר לברירת המחדל `Contact NMS` + תיקון `handedness`, והרצת `Blind Final Test` חד־פעמית על `session05`.
* **שלבים 20–21 (`ADR-029`–`ADR-031`):** בניית אפליקציית ה־Web המלאה, הוספת הזרמת SSE וסריקה מדורגת במעבר אחד, קידום הדוח המאוחד [reports/process/index_new.html](reports/process/index_new.html) וסנכרון ה־PDF.
* **שלבים 22–26 (`ADR-033`):** אימון `v2` על `37` פריימים קשים (`174/60`, `98.07% mAP@50`), הטמעת נרמול `Wall Impulse` (`Fix #1`) וחיתוך `Wall-Crop` מותנה (`Fix #2`), שהעלו את הזיווג ל־`60.6% F1` על `11` סרטוני ה־GT (`7,516` פריימים) ואת YouTube פי `7.5`.
* **שלב 27 (`ADR-034`):** אריזה נקייה ל־GitHub (`micmicmi/tennis-ai-coach`), פריסה חיה ב־Hugging Face Spaces (`Gradio SDK + ZeroGPU`), נקודת קצה `POST /demo/session`, והתאמת הדוחות והממשק.

## גרסה חיה ברשת (Hugging Face Spaces + GitHub)

* **אפליקציית ה־Web החיה:** https://mickeyjul07-tennis-ai-coach.hf.space/ (האשף המלא עם משקלי `v2` ותיקוני הקיר `#1` ו־`#2`)
* **דוח המחקר וההנדסה ברשת:** https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html
* **עמוד ה־Space ב־Hugging Face:** https://huggingface.co/spaces/mickeyjul07/tennis-ai-coach
* **מאגר GitHub:** https://github.com/micmicmi/tennis-ai-coach

## התחלה מהירה (הרצה מקומית)

הרצת אפליקציית ה־Web המקומית (מאזינה ב־`http://127.0.0.1:8010`):

```powershell
.\.venv\Scripts\python.exe serve.py
```

או בלחיצה על `run_app.bat`.

* **ממשק המוצר:** `http://127.0.0.1:8010/` (זמין גם נתיב API לשיבוט סשן דמו מובנה דרך `POST /demo/session`)
* **דוח המחקר וההנדסה:** `http://127.0.0.1:8010/research/index_new.html`
* **בדיקת תקינות (`Health`):** `http://127.0.0.1:8010/health`

אם פורט 8010 תפוס, סגרו את חלון השרת הקודם או את תהליך השרת שלו לפני הפעלה מחדש. סגירת כרטיסיית הדפדפן לבדה אינה סוגרת את השרת. לאחר שינוי קוד רעננו את הדפדפן באמצעות `Ctrl+F5`.

ברירת המחדל משתמשת מקומית בסביבת `.venv-rfdetr-train` (או ב־Python הפעיל בתוך Docker) ובמשקלים `models/rfdetr_small_hard_frames_v2/weights.pt` (`LOCAL_DETECTOR_DEVICE=auto`: בוחר אוטומטית `cuda` אם זמין ו־`cpu` אחרת).

## פריסה ברשת (GitHub + Hugging Face Spaces)

1. **GitHub:** המאגר מכיל את קוד האפליקציה, הממשק (`web/`), דוח המחקר העצמאי (`reports/process/`), מודל ה־Pose (`models/pose/pose_landmarker_full.task`, `8.96 MB`), וסשן הדמו (`demo/session/`). משקלי `weights.pt` (`121.6 MB`) אינם נשמרים ב־GitHub (מעל מגבלת `100 MB`).
2. **Hugging Face Spaces (`Gradio SDK + ZeroGPU`):** קבצי `hf_space/` (`app.py`, `requirements.txt`, `packages.txt`) ו־`SPACE_README.md` עוטפים את שרת `FastAPI` של האפליקציה עם `MediaPipe Pose` ו־`RFDETRSmall` (וקיים גם `Dockerfile` להפעלת קונטיינר מלאה בפורט `7860`).
3. **טעינת משקלי `v2` בענן:** העלו את `models/rfdetr_small_hard_frames_v2/weights.pt` ישירות ל־Space דרך Git LFS או למודל ב־Hugging Face Hub והגדירו `HF_WEIGHTS_REPO_ID=<user>/<repo>` (או `DETECTOR_WEIGHTS_URL`) במשתני הסביבה של ה־Space; השרת יוריד אותו אוטומטית בהרצה הראשונה.

אימות חוזה הנתונים, בדיקות האפליקציה, הדוח וה־Lint:

```powershell
.\.venv\Scripts\python.exe scripts/verify_dataset.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests
node tests/wizard_upload_checks.cjs
node tests/coach_insights_checks.cjs
```

## מסמכי כניסה

* [reports/process/index_new.html](reports/process/index_new.html) — דוח התהליך והמחקר הרשמי.
* [TENNIS_AI_COACH_PROCESS_REPORT.pdf](TENNIS_AI_COACH_PROCESS_REPORT.pdf) — עותק הדפסה שהופק ב־28.11.2026 לפני שינוי הגדרת המודל האחרונה; הדוח העדכני הוא HTML.
* [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) — תמונת מצב עדכנית לפי שלבים.
* [docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md](docs/YOUTUBE04_EVENT_COMPARISON_2026-11-28.md) ו־[docs/SESSION05_YOUTUBE_ABLATION_2026-11-28.md](docs/SESSION05_YOUTUBE_ABLATION_2026-11-28.md) — השוואות האירועים האחרונות.
* [docs/DECISIONS.md](docs/DECISIONS.md) — יומן החלטות הנדסיות (`ADR-001` עד `ADR-032`).
* [docs/CODE_MAP.md](docs/CODE_MAP.md) — מפת הקוד והמודולים במערכת.
* [docs/FILE_INVENTORY.md](docs/FILE_INVENTORY.md) — מפת תיקיות, מעמד מסמכים והבחנה בין קוד פעיל לראיות היסטוריות.
* [docs/DATA_PROTOCOL.md](docs/DATA_PROTOCOL.md) — כללי הנתונים, התיוג וה־split.
* [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md) — מטרת הפרויקט וקריטריוני ההצלחה.
* [docs/LEARNING_GUIDE.md](docs/LEARNING_GUIDE.md) — סדר קריאה מומלץ להיכרות עם הפרויקט.

## כלל עבודה

הרצות מחקר מתועדות בפרוטוקול, במדדים ובראיות. `session05` שימש מבחן עיוור לפייפליין המקורי, אך תוצאותיו נחשפו בהערכות מאוחרות; אין להשתמש בו לכוונון או להציגו כמבחן עיוור חדש. לאחר בחירת מודל או פיתוח לפי תוצאות אלה נדרש מבחן עצמאי חדש.
