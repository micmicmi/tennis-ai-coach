# Code Map

מפה זו מתארת את מבנה המערכת, כולל שילוב משקלי `v2` + תיקוני הקיר (`01.12.2026`) והתאמת הפריסה המקוונת ב־GitHub וב־Hugging Face Spaces (`02.12.2026`): מנוע המחקר והאירועים, שרת ה־Web, הממשק הקדמי, הבדיקות והדוחות.

## מבנה תיקיות ראשי

| נתיב | תפקיד | הערות מבניות |
|---|---|---|
| `src/tennis_ai_coach/` | ליבת המערכת (מנוע, API ו־Pipeline) | חבילת Python ראשית המורצת מ־`.venv`. |
| `web/` | ממשק המשתמש הראשי | מוגש מ־FastAPI ללא מערכת build; קובצי `classic/` חסרים בעותק הנוכחי והנתיב הישן אינו תקין. |
| `configs/` | קונפיגורציות ניסויים והגדרות | שמירה על שחזור הרצות. |
| `data/` | סרטוני מקור ונתונים מעובדים, `manifests/`, `splits/`, `annotations/`, `calibration/` | `session05` שימש מבחן עיוור היסטורי, אך תוצאותיו נחשפו בהערכות מאוחרות. |
| `artifacts/` | תוצרי אימון, הרצות מחקר, מסגרות ביקורת ומדיה לדוח | מוגש גם סטטית בנתיב `/artifacts` עבור דוח המחקר. |
| `outputs/` | פלטי סשנים חיים ותוצרי ניסויים | כולל תוצאות אפליקציה, פרוטוקולים, מדדים ומשקלי מודלים מניסויים. |
| `reports/process/` | דוח התהליך הרשמי (`index_new.html` + `index_new_en.js`), נכסי מדיה (`assets/media/`), דוח `index.html`, ראיות `stages/` ו־`archive/` | `index_new.html` הוא הדוח הרשמי המקושר מהאפליקציה (`TENNIS_AI_COACH_PROCESS_REPORT.pdf` מיוצא ממנו). |
| `hf_space/` | נקודת הכניסה לפריסת Hugging Face Spaces (`app.py`, `requirements.txt`, `packages.txt`) | עוטף את נתב `FastAPI` תחת `Gradio + ZeroGPU` עם `DETECTOR_MODE=local` ו־`LOCAL_DETECTOR_DEVICE=cpu`. |
| `demo/session/` | סשן דמו מנותח מראש (`video.mp4`, `overlay.json`, `result.json`, `calibration.json`, `session.json`) | `597` פריימים, `9` חבטות, `4` זוגות; משוכפל ע"י `POST /demo/session`. |
| `models/` | משקלי `rfdetr_small_hard_frames_v2/weights.pt` (`2fed23dd...`), משקלי המקור וה־`pose_landmarker_full.task` | בענן יורד `weights.pt` על פי דרישה דרך `DETECTOR_WEIGHTS_URL`. |
| `scripts/` | סקריפטי מחקר, הגלאי המקומי (`local_detector_worker.py`), אריזת `prepare_release_repo.py` והדוחות | קוד תפעולי ומחקרי, מופרד מקוד הייצור. |
| `tests/` | בדיקות יחידה (`tests/unit/`), בדיקות דוח (`test_process_report.py`) ובדיקות JS (`*.cjs`) | רצות ב־`.venv\Scripts\python.exe -m pytest` וב־`node`. |
| `docs/` | מסמכי מדיניות, סטטוס, ADR ותוכניות עבודה (`docs/superpowers/`) | תוכניות עתידיות ורשומות החלטה. |

## מיפוי החבילה `src/tennis_ai_coach/`

| מודול / קובץ | אחריות עיקרית |
|---|---|
| `config.py` | `AppSettings` — קריאת משתני סביבה (`.env`), ברירת המחדל `DETECTOR_MODE=local`, `LOCAL_DETECTOR_DEVICE=auto`, ונתיב משקל `v2` עם חזרה ל־`sys.executable` בהיעדר `.venv-rfdetr-train`. |
| `pipeline.py` | תזמור הפייפליין מקצה לקצה (`analyze_video`, `_run_live_scan`), שילוב מטמון `detections.json`, תיקון #2 (`Wall-Crop` מותנה), חישוב אירועים ורינדור MP4. |
| `streaming.py` | `StreamingSessionAnalyzer` — מנוע זיהוי אירועים בחלון מתגלגל במעבר אחד עם תיקון #2 (`Wall-Crop < 0.42`) והזרמת חבטות בזמן אמת. |
| `video/io.py` | `VideoReader`, `ProgressiveVideoReader`, `GrowingFileIO` (קריאה מדורגת בזמן העלאת chunks) ו־`VideoWriter` (קידוד H.264 עם `PyAV`). |
| `api/app.py` | שרת `FastAPI` — הגשת UI ודוחות (`/`, `/research`, `/report_assets`, `/artifacts`) ו־API לסשנים, `/health`, `POST /demo/session`, העלאה רגילה ו־chunked (`PUT /upload-chunk`, `DELETE /upload`), כיול, SSE (`/events`) ו־MP4. |
| `api/schemas.py` | מודלי `Pydantic` לבקשות ותגובות API, כולל `LiveShotEvent`, `LiveSummary` ו־`JobProgress`. |
| `api/store.py` | `SessionStore` ו־`UploadState` — ניהול thread-safe של סשנים וזרימת העלאות מתמשכות בדיסק. |
| `api/worker.py` | `AnalysisWorker` — תור עובד רקע בודד עם ביטול מבוקר, בחירת גלאי (`_create_detector`), הורדת משקלים על פי דרישה (`_ensure_local_weights`) ושידור SSE. |
| `detection/{local,cloud,models,roboflow}.py` | הגלאי המקומי (`LocalDetector` ← `scripts/local_detector_worker.py` עם תמיכת CUDA/CPU וסף חיתוך), וגלאי הענן (`RoboflowCloudDetector`). |
| `tracking/{kalman,evaluation}.py` | מסנן Kalman + Recovery (נשמר לניסויים; המוצר נשען על `Raw`) והערכת שגיאת מיקום בפיקסלים. |
| `pose/{mediapipe_estimator,geometry,coverage,drawing,models,serialization}.py` | מעטפת `MediaPipe Tasks` במצב `VIDEO`, 6 מדדי זווית ב־2D עם מדיניות `abstain`, חישוב כיסוי וציור שלד. |
| `calibration/wall_homography.py` | `WallHomography` מכיול 4 פינות והמרה למערכת הקואורדינטות של הקיר (`(u, v)` במטרים). |
| `events/contact.py` | גילוי מגעי מחבט בקרבת כדור–מחבט ב־`Contact NMS` (`suppression="nms"`) לצד שימור `"legacy"` לשחזור מחקרי. |
| `events/wall_impact.py` | גילוי פגיעות קיר בשיטת `Wall Impulse` (`detect_wall_impulses`) עם נרמול FPS/רזולוציה וגיבוי 2D (`Fix #1`) והפרדה מרצפה, מחבט והכנה. |
| `analytics/pairing.py` | זיווג אוטומטי חבטה–קיר בחלון מעוף, אומדן מהירות (`km/h`), סיווג `Forehand/Backhand` תלוי `handedness` ו־`quality_score`. |
| `coaching/rules.py` | `technique_flags` ו־`summarize_coaching_context` — תגיות אימון שמרניות מבוססות מדידות תקפות בלבד. |
| `reporting/overlay.py` | ציור שכבות על הווידאו (`render_annotated_frame`) ולוח דשבורד חי לצד הפריים (`render_dashboard_frame`). |

## ממשק המשתמש (`web/`) ונקודות כניסה

| קובץ | תפקיד |
|---|---|
| `serve.py` / `run_app.bat` / `hf_space/app.py` | הפעלת שרת `uvicorn` (מקומי ב־`127.0.0.1:8010` / `HOST`/`PORT`) או עטיפת Hugging Face `Gradio + ZeroGPU`. |
| `web/app_modern.html`, `web/app_wizard.{js,css}`, `web/design_system.css` | אשף בן 4 שלבים, כפתור הדגמה מוכנה (`loadDemoSession()`), העלאת 4 MiB ברקע, SSE וקישור ישיר לדוח המחקר (`#research-nav-link`). |
| `web/canvas_player.js` | נגן מקור עם שכבות מסונכרנות ומסלול כדור שנקטע בזיהוי לא רציף; חלון ההגדלה מנוהל באשף. |
| `web/coach_insights.js` | לוגיקת הצגת המלצות אימון ב־UI מוגבלות בראיות (`evidence-gated`). |
| `web/classic/` | קובצי הממשק הקלאסי חסרים ומסומנים למחיקה ב־Git, אך נתיבים ישנים עדיין מפנים אליהם. |

## סקריפטים ובדיקות מרכזיים

| נתיב | תפקיד |
|---|---|
| `scripts/verify_dataset.py` | בדיקת שלמות חוזה הנתונים, ה־split והגיבובים. |
| `scripts/build_process_report.py` / `scripts/generate_index_new.py` | מחוללי דוחות היסטוריים; אין להריץ את מחולל `index_new` על הדוח הרשמי לפני יישורו עם העריכות הידניות. |
| `tests/unit/` | בדיקות יחידה לכל מודולי הליבה (`api`, `streaming`, `progressive_video_reader`, `wall_homography`, `contact_events`, `wall_impact_events`, `analytics_pairing`, `pose_*`, `dataset_contract`). |
| `tests/test_process_report.py` | הגנת רגרסיה על `reports/process/index_new.html`, `reports/process/index.html` וה־artifacts המצוטטים. |
| `tests/wizard_upload_checks.cjs`, `tests/coach_insights_checks.cjs` | בדיקות Node על לוגיקת ה־Wizard ותובנות האימון ב־JS. |
