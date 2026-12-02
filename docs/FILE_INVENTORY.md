# מפת קבצים ומעמדם — 02.12.2026

המסמך מסביר כיצד לקרוא את תיקיות הפרויקט. תאריך ישן כשלעצמו אינו הופך תוצאת ניסוי, תיוג או ראיה למיותרת. תמונת המצב הנוכחית היא [PROJECT_STATUS.md](PROJECT_STATUS.md); דוח התהליך הפעיל הוא [index_new.html](../reports/process/index_new.html).

| אזור | מעמד ושימוש |
|---|---|
| `README.md`, `docs/PROJECT_STATUS.md`, `docs/CODE_MAP.md`, `web/README.md` | מסמכי כניסה ומצב נוכחיים. |
| `docs/PROJECT_CHARTER.md`, `DATA_PROTOCOL.md`, `ANNOTATION_GUIDE.md`, `LEARNING_GUIDE.md`, `YOUTUBE_VIDEO_INDEX.md` | מטרות, פרוטוקולים, מיפוי סרטוני YouTube וחומר לימוד. |
| `docs/DECISIONS.md` | יומן החלטות; החלטות מאוחרות עשויות לעדכן החלטות קודמות. |
| `docs/BALL_TRACKING.md`, `CONTACT_EVENTS.md`, `MEDIAPIPE_POSE.md`, `REFERENCE_PAIRING.md`, `WALL_IMPACT.md` | מסמכי ארכיטקטורה ומחקר של שכבות הליבה בפייפליין. |
| `docs/EXACT_ORIGINAL_RETRAIN_*.md`, `HARD_*.md`, `ONLINE_DEPLOYMENT_*.md`, `PAIRING_STAGE_DIAGNOSIS_*.md`, `SESSION*.md`, `TRACKNET_V1_*.md`, `WALL_PAIRING_FIX1_FIX2_*.md`, `YOLO_*.md`, `YOUTUBE*.md` | דוחות ניסויים, אבחון ופריסה פעילים המקושרים מתוך [index_new.html](../reports/process/index_new.html). |
| `docs/archive/` | `13` מסמכי אבחון וניסויי ביניים ישנים שהוחלפו על ידי הדוחות המאוחדים (`WALL_PAIRING_FIX1_FIX2_2026-12-01.md`, `HARD_FRAME_DIAGNOSIS_2026-11-30.md`, `TRACKNET_V1_DIAGNOSTIC_2026-11-29.md`) והועברו לארכיב. |
| `docs/superpowers/plans/`, `docs/superpowers/specs/` | תוכניות ומפרטים בנקודת זמן, לא תיאור מחייב של המימוש כיום. |
| `src/`, `web/`, `scripts/`, `tests/`, `configs/` | קוד פעיל, כלי מחקר, הגדרות ובדיקות; תפקידים מרכזיים ב־[CODE_MAP.md](CODE_MAP.md). אין לארכב כלי לפי שם בלבד: סקריפטים ישנים עשויים לשחזר ראיות. |
| `hf_space/`, `Dockerfile`, `requirements-prod.txt`, `SPACE_README.md` | תצורת הפריסה ל־Hugging Face Spaces (`Gradio + ZeroGPU`) ו־Docker. |
| `demo/session/` | סשן דמו מנותח מראש (`597` פריימים, `9` חבטות, `4` זוגות) המשמש את `POST /demo/session`. |
| `reports/process/index_new.html`, `index_new_en.js` | הדוח הראשי (עברית + מילון תרגום מלא באנגלית ומודאלי `DOC_REPORTS_EN`), כולל עריכות ידניות. |
| `reports/process/index.html`, `report_data.json`, `scripts/build_process_report.py` | דוח היסטורי ונתוניו; `report_data.json` אינו מקור יחיד לדוח הראשי. מחולל `scripts/generate_index_new.py` אינו מסונכרן לעריכות הידניות ואין להריצו על הדוח הראשי. |
| `reports/process/stages/`, `assets/media/`, `vendor/` | ראיות, נכסי מדיה עצמאיים בדוח (`tennis-analysis.mp4`, `pose_frame0.png`, `session01_wall_overlay.jpg`, `tennis-analysis-poster.jpg`) ותלויות תצוגה. `reports/process/archive/` מכיל גרסאות דוח היסטוריות. |
| `data/`, `artifacts/`, `outputs/`, `models/` | סרטונים, תיוגים, משקלים (`models/rfdetr_small_hard_frames_v2/`) וראיות ניסוי או סשנים. חלקם פעילים בזמן ריצה; אין להזיזם בלי בדיקת התלויות. |
| `.venv*`, `.pytest_cache`, `.ruff_cache`, `graphify-out/` | סביבות וכלי פיתוח או מטמונים; הגלאי המקומי משתמש ב־`.venv-rfdetr-train` כשהוא קיים או חוזר אוטומטית ל־`sys.executable` בענן. |
| `TENNIS_AI_COACH_PROCESS_REPORT.pdf` | עותק ההדפסה של הדוח הרשמי שהופק מחדש מ־`index_new.html` ב־`02.12.2026`. |

הסקירה הנוכחית מתמקדת במסמכי הכניסה, בדוח הפעיל, בממשק ובנתיבי האפליקציה. היא אינה אימות תוכן פרטני של כל סרטון, קובץ בינארי, משקל מודל, סשן או תוצר ניסוי. עותק ה־PDF הקודם נשמר בארכיון; קובצי נתונים וראיות לא הועברו.
