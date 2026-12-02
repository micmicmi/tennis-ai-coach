# Tennis AI Coach

פרויקט גמר לבניית מערכת שמנתחת אימון טניס מול קיר מתוך וידאו יחיד מסמארטפון (ללא חיישנים). הפרויקט נבנה בגישה מחקרית: קודם מגדירים חוזה נתונים, תיוג בלתי־תלוי ומדדי הצלחה, מקפיאים את הפייפליין לפני המבחנים החיצוניים, ורק אז מחברים אותו לאפליקציית Web מלאה.

## מצב נוכחי (02.12.2026)

* **מנוע זיהוי ופיזיקה פעיל (`v2 + Fix #1 + Fix #2`):** ברירת המחדל באפליקציה ובשירות המארח היא גלאי מקומי/אוטומטי [`LocalDetector`](src/tennis_ai_coach/detection/local.py) עם משקלי `models/rfdetr_small_hard_frames_v2/weights.pt` (שנוצר מאימון מחדש של `37` פריימים קשים מאושרים במערך `174/60`, עצירה באפוק `17/20`, `98.07% Val mAP@50`, שיא EMA `0.7729 mAP@50:95`). על גבי הגלאי פועלים נרמול קצב ורזולוציה + גיבוי 2D (`Fix #1` ב־`wall_impact.py`) ומיקוד קיר מותנה `Wall-Crop` בחלונות פוסט־מגע כאשר `wall_coverage_ratio < 0.42` (`Fix #2`). [אימון v2](docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md) · [תיקוני קיר](docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md).
* **פריסה חיה ברשת (`02.12.2026`):** האפליקציה ודוח המחקר מפורסמים עצמאית ב־**GitHub** וב־**Hugging Face Spaces** (`Gradio SDK + ZeroGPU`, `DETECTOR_MODE=local`, `LOCAL_DETECTOR_DEVICE=auto`, טעינת משקלי `v2` לפי דרישה דרך `_ensure_local_weights`, `GET /health` ו־`POST /demo/session`). בממשק המשתמש הושאר מסך ההעלאה הנקי (ללא כפתור דמו גלוי ב־Step 1), הותאם הקופי ללשון רבים נייטרלית (`מקמו`, `בחרו`, `סמנו`), ותוקן יחס הגובה־רוחב בלייטבוקס של הדוח. [דוח הפריסה](docs/ONLINE_DEPLOYMENT_2026-12-02.md).
* **בנצ'מרק מלא מקצה לקצה על `11` סרטוני GT (`7,516` פריימים — `sessions 01–07` + `YouTube 01–04`, טולרנס `±5`):**

| קבוצת בדיקה (פריימים · GT מגע/קיר/זוג) | מדד במערכת הקודמת (`old_system`) | מדד בגרסה העדכנית (`v2 + Fix #1 + Fix #2`) |
|---|---|---|
| **כל `11` סרטוני GT** (`7,516` · `111/105/102`) | מגע `65.3% F1` · קיר `61.9% F1` · זיווג `46.5% F1` | מגע **`72.5% F1`** (`75/21/36`) · קיר **`71.8% F1`** (`61/4/44`) · זיווג **`60.6% F1`** (`47/6/55`, `88.7% P`) |
| **`YouTube 01–04`** (`2,297` · `32/33/31`) | מגע `57.7% F1` · קיר `3/33` (`15.8%`) · זיווג `2/31` (`11.8%`) | מגע **`81.3% F1`** (`26/6/6`) · קיר **`17/33`** (`65.4%`) · זיווג **`15/31`** (**`7.5×`**, `93.8% P`, `63.8% F1`) |
| **חדר מקורי `01–07`** (`5,219` · `79/72/71`) | מגע `68.1% F1` · קיר `76.9% F1` · זיווג `57.4% F1` | מגע `68.5% F1` · קיר `74.6% F1` · זיווג **`59.3% F1`** (`0` חיתוכי `Wall-Crop`) |
| **3 מבחני Holdout** (`s05+s07+YT04` · `25/21/21`) | מגע `65.1% F1` · קיר `68.8% F1` (`11/0/10`) · זיווג `58.1% F1` | מגע **`73.9% F1`** · קיר **`72.7% F1`** (**`12/0/9 · 0 FP`**) · זיווג **`66.7% F1`** (`11/1/10`, `91.7% P`) |
| **כיסוי שלד וצד חבטה (`MediaPipe + Side`)** | `Pose 95.8%` (`6,102/6,367` פריימי שחקן) · צד `98.2%` | **`98.5%`** דיוק צד (`65/66` מסווגים; **`100%`** ב־YouTube וב־Holdouts, `9` הימנעויות `unknown`) |

> **הקפאה היסטורית (`Frozen Baseline 01–06` + `session05` מנובמבר):** בנתוני המחקר הראשוניים (`4,752` פריימים, לפני `v2` ו־`onset_snap=0.60`), מנוע ה־Raw הקפוא השיג ב־`session05` (`569` פריימים) `6/9` מגעים (`85.7% P`), `4/7` פגיעות קיר (`100.0% P`, `0 FP`) ו־`4/7` זיווגים; `youtube_07.mp4` נשמר סגור מחוץ לאימון ולכוונון.

### מה מומש באפליקציית המוצר

* **אשף Web ב־4 שלבים (`/` ב־[web/app_modern.html](web/app_modern.html)):** אימון וסרטון, כיול הקיר, ניתוח ותוצאות בלשון רבים נייטרלית, בחירת יד דומיננטית ומרחק מהקיר (`2.0–6.0 מ'`), כיול ב־4 פינות ותובנות זהירות המבוססות על הנתונים הזמינים (ללא כפתור דמו גלוי ב־Step 1, תוך שמירת `POST /demo/session` ב־API).
* **סריקת ניתוח במעבר אחד והעלאה מדורגת (`StreamingSessionAnalyzer`, `ProgressiveVideoReader`):** העלאת וידאו ברקע ב־chunks של `4MB` במקביל לכיול (`PUT /sessions/{id}/upload-chunk`), זיהוי מקומי/אוטומטי עם `Wall-Crop` מותנה בסיום הסריקה, והזרמת חבטות בזמן אמת דרך SSE (`GET /sessions/{id}/events`).
* **דוח המחקר וההנדסה הרשמי:** [reports/process/index_new.html](reports/process/index_new.html) זמין מתוך האפליקציה בנתיב `/research/index_new.html` (ובאנגלית ב־`?lang=en` דרך [`index_new_en.js`](reports/process/index_new_en.js)), כולל נכסי מדיה פנימיים תחת `reports/process/assets/media/` וקישור דו־כיווני אל `/`. הדוח מיוצא גם כ־[TENNIS_AI_COACH_PROCESS_REPORT.pdf](TENNIS_AI_COACH_PROCESS_REPORT.pdf).
* **צפייה ותיקוני שימושיות:** נגן canvas מציג תוצאות לצד סרטון המקור לפני ייצוא MP4; צפייה מוגדלת נפתחת בחלון לייטבוקס השומר על יחס הממדים הטבעי של המדיה. מסלול הכדור נקטע בפערי זיהוי, קפיצות והיפוכים חדים (`Kalman` נשאר כבוי).

## ציוני דרך (שלבים 0–27)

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

* [reports/process/index_new.html](reports/process/index_new.html) — דוח התהליך והמחקר הרשמי (עברית + אנגלית דרך [index_new_en.js](reports/process/index_new_en.js)).
* [TENNIS_AI_COACH_PROCESS_REPORT.pdf](TENNIS_AI_COACH_PROCESS_REPORT.pdf) — עותק הדפסה מעודכן של הדוח הרשמי (סונכרן ל־`02.12.2026`).
* [docs/ONLINE_DEPLOYMENT_2026-12-02.md](docs/ONLINE_DEPLOYMENT_2026-12-02.md) — דוח הפריסה ל־GitHub ו־Hugging Face Spaces, הורדת משקלי `v2` וסשן הדמו.
* [docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md](docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md) ו־[docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md](docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md) — אימון `v2` (`174/60`), תיקוני הקיר `#1+#2` ומבחן 11 סרטוני GT.
* [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) — תמונת מצב עדכנית לפי שלבים.
* [docs/DECISIONS.md](docs/DECISIONS.md) — יומן החלטות הנדסיות (`ADR-001` עד `ADR-034`).
* [tennis_defense_audit/](tennis_defense_audit/) — דוחות ההגנה והפלייבוק (`CLEAR_EDITION`, `ENGINEERING_PLAYBOOK`, וסיכום עמוד אחד של `8_COMPONENTS`, מעודכנים ל־`02.12.2026`; מוחרגים מהייצוא הציבורי via `prepare_release_repo.py`).
* [docs/CODE_MAP.md](docs/CODE_MAP.md) — מפת הקוד והמודולים במערכת.
* [docs/FILE_INVENTORY.md](docs/FILE_INVENTORY.md) — מפת תיקיות, מעמד מסמכים והבחנה בין קוד פעיל לראיות היסטוריות.
* [docs/DATA_PROTOCOL.md](docs/DATA_PROTOCOL.md) — כללי הנתונים, התיוג וה־split.
* [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md) — מטרת הפרויקט וקריטריוני ההצלחה.
* [docs/LEARNING_GUIDE.md](docs/LEARNING_GUIDE.md) — סדר קריאה מומלץ להיכרות עם הפרויקט.

## כלל עבודה

הרצות מחקר מתועדות בפרוטוקול, במדדים ובראיות. `session05` שימש מבחן עיוור לפייפליין המקורי, אך תוצאותיו נחשפו בהערכות מאוחרות; אין להשתמש בו לכוונון או להציגו כמבחן עיוור חדש. לאחר בחירת מודל או פיתוח לפי תוצאות אלה נדרש מבחן עצמאי חדש.
