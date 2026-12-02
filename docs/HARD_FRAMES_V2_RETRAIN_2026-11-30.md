# תיוג 37 הפריימים הקשים, מערך v2 ואימון מקומי — 30.11.2026

## 1. תיוג ואישור 37 הפריימים הקשים (שלב 1)

כל 37 המועמדים מ־[מניפסט הפריימים הקשים](../outputs/hard_frame_review_20261129/manifest.json) תויגו בפורמט `xyxy_pixels` ונבדקו חזותית:
- **YouTube 01 (`train`):** ‏`12/12` פריימים מאושרים (`player`, `tennis_racket`, ו־`tennis_ball` רק היכן שהכדור נראה בוודאות; ללא כדור נראה בפריימים `569`, `582`, וללא מחבט בפריים `667`).
- **YouTube 02 (`train`):** ‏`13/13` פריימים מאושרים (`player`, `tennis_racket`, `tennis_ball` בכל 13 הפריימים, כולל פריים `507`).
- **YouTube 03 (`validation`):** ‏`12/12` פריימים מאושרים (`player`, `tennis_racket` למעט פריים `267`, ו־`tennis_ball` למעט פריים `40`; סימוני הקיר הבהירים לא סומנו ככדור).
- כל 37 הקבצים סומנו `approved_by_user` עם `reviewer: "מיכל"` ותועדו ב־[annotation_progress.json](../data/annotations/youtube_hard_frames_v1/annotation_progress.json).

## 2. מערך הנתונים הגרסתי `youtube_hard_frames_combined_v2` (שלב 2)

המערך נבנה מקומית באמצעות [`scripts/build_hard_frames_dataset_v2.py`](../scripts/build_hard_frames_dataset_v2.py) משילוב המערך הקודם `data/processed/youtube_round_combined_v1` (`149` אימון, `48` אימות) עם 37 הפריימים המאושרים, תוך שמירה על הפרדת סרטונים ובדיקת התנגשויות SHA256 בין `train` ל־`valid`:

| Split | תמונות | תיבות | פירוט מחלקות | SHA256 של `_annotations.coco.json` |
|---|---:|---:|---|---|
| `train` | `174` (`149 + 25`) | `371` | `player: 138`, `tennis_ball: 113`, `tennis_racket: 120` | `355c71b0aac2c117e4be7f351a212c0381907049d73c4cd22684bb86423d16ff` |
| `valid` | `60` (`48 + 12`) | `159` | `player: 59`, `tennis_ball: 46`, `tennis_racket: 54` | `9e96506f52357ed15732d32ef41ca6138afbb47b7439d13be7a5d5f49cced07d` |

- **מניפסט וגיבובים:** [`data/manifests/youtube_hard_frames_combined_v2_manifest.json`](../data/manifests/youtube_hard_frames_combined_v2_manifest.json).
- **מבחן עצמאי שמור מחוץ לאימון ולבחירה:** [`data/incoming/youtube_additional/youtube_07.mp4`](../data/incoming/youtube_additional/youtube_07.mp4) (מזהה `-0DjP200EAw`, SHA256 `8b6ada85173a231d1af4f434ef61f9a34080d11b42eb97f696b4ad0a81c0e473`).

## 3. אימון מקומי ממשקלי המקור המדויקים (שלב 3)

האימון הורץ מקומית במצב לא מקוון (`HF_HUB_OFFLINE=1`, `DO_NOT_TRACK=1`) באמצעות [`scripts/train_hard_frames_v2.py`](../scripts/train_hard_frames_v2.py) מתוך `models/roboflow_existing_rfdetr_small/weights.pt` (SHA256 `71f7d65cae32ef0f3175e7dc1134de89607aef9487345a860cf647cfd51351a9`, מזהי מחלקות `1–3`; כל 487 הטנזורים אומתו לפני ואחרי האימון ללא שינוי מקור).

- **תיקיית פלט:** `outputs/exact_original_hard_frames_v2_train_20261130/`
- **עצירה וסיכום אימון:** עצירה מוקדמת לאחר אפוק `17/20` (`patience=5`), שיא EMA `mAP@50:95 = 0.7729` (באפוק 17: `mAP@50 = 0.9807`, `F1 = 0.9689`, `Precision = 0.9922`, `Recall = 0.9468`; באפוקים 14–16: `F1 = 0.9721`, `Recall = 0.9530`).
- **גיבובי המשקלים והפרוטוקול:**
  - `checkpoint_best_total.pth`: `2fed23ddff4db64403989c41e98253287b2bf83b99cef913a6484e3defd39336`
  - `checkpoint_best_ema.pth`: `5c73e906af9328e5049f496cf6a6486b3d2ebde14f30cea9528768c71fb90619`
  - `source_protocol.json`: `ba8d17cfe9ef78ca98b8cd82b84c3dd3c30426fad734e786a08ec73cf8995823`
- **סטטוס שילוב:** נכון ל־30.11–01.12 (קודם לתיקון 1+2) המשקל הוערך בשלב 4 וטרם שולב; מיד לאחר הוספת Fix #1 ו־Fix #2 שולב משקל `v2` כברירת המחדל באפליקציה (ראו [`WALL_PAIRING_FIX1_FIX2_2026-12-01.md`](WALL_PAIRING_FIX1_FIX2_2026-12-01.md) ו־[`ONLINE_DEPLOYMENT_2026-12-02.md`](ONLINE_DEPLOYMENT_2026-12-02.md)).

## 4. הערכה בשלבים על משקל `v2` (שלב 4 — 01.12.2026)

ההערכה הורצה באמצעות [`scripts/run_stage4_v2_eval.py`](../scripts/run_stage4_v2_eval.py) על משקל `v2` (`2fed23dd...`, סף `0.50`, מזהי `1–3`, ללא Pose) ושמרה ראיות ב־[`reports/process/stages/25-exact-original-retrain/stage4-v2-eval.json`](../reports/process/stages/25-exact-original-retrain/stage4-v2-eval.json). המבחן העצמאי `youtube_07.mp4` ו־`session05` לא נפתחו.

- **פריימי האימות הקשים (`YouTube 03`, `12` פריימים):** `ball_tp = 9`, **`ball_fp = 0`**, **`wall_mark_fp = 0`**, `ball_fn = 2` (אפס זיהויי שווא של סימון הקיר).
- **אי־רגרסיה על הסשנים המקוריים (`StreamingSessionAnalyzer`, ללא Pose):**
  - `session01` (`±3`): מגעים `3/2/1`, קיר `2/0/1`, זוגות `2/0/0` (זהה ל־`c294220b...` ולמקור).
  - `session02` (`±3`): מגעים `5/3/3`, קיר `3/0/3`, זוגות `2/0/4` (זהה ל־`c294220b...`).
  - `session03` (`±3` / `±5`): קיר `8/0/7` (`0 FP`), זוגות `3/2/12` (`±3`) ו־`4/1/11` (`±5`) (זהה ל־`c294220b...`).
- **השוואת `Raw` מול `Kalman` ו־`Kalman + Recovery`:**
  - **`YouTube 04` (`381` פ׳):** זמינות `270/381` (`Raw`) ← `322/381` (`Kalman`) ← `329/381` (`Recovery`); מגעים `4/1/2` (`Raw`) ← `4/0/2` (`Kalman` ו־`Recovery`, `P 100%`, `F1 80.0%`); פגיעות קיר וזוגות נותרו `0/0/6`.
  - **`YouTube 01–03` (`1,916` פ׳):** זמינות `1,499/1,916` (`Raw`) ← `1,745/1,916` (`Kalman`) ← `1,750/1,916` (`Recovery`); מגעים ב־`Raw` השתפרו ל־`22/5/4` (לעומת `21/6/5` ב־`c294220b...`) וירדו ל־`18/4/8` ב־`Kalman`/`Recovery`; קיר `3/0/24` (`Raw`) ← `0/1/27` (`Recovery`); זוגות `2/0/23` (`Raw`) ← `0/0/25` (`Recovery`).
- **`YouTube 06` (`412` פ׳, ללא תיוג אמת):** פריימים עם ריבוי מועמדים ירדו מ־`112` ל־`87` (`no_ball`: `169/412`, מגעים משוערים: `8`, קיר: `0`, זוגות: `0`).

**מסקנה (שלב 4 ההיסטורי לפני Fix #1/#2):** האימון על 37 הפריימים הקשים ניקה לחלוטין את זיהוי השווא של סימון הקיר ב־`YouTube 03`, הפחית ריבוי מועמדים ב־`YouTube 06`, שיפר מגעי `Raw` ב־`YouTube 01–03` (`22/5/4`) ושמר על אפס רגרסיה בסשנים המקוריים. בשלב זה פגיעות הקיר ב־YouTube נותרו החסם (`0/0/6` ב־`04`); מיד לאחר מכן נפתר החסם באמצעות `Fix #1` (נרמול + 2D) ו־`Fix #2` (`Wall-Crop`), ומשקל `v2` שולב כברירת המחדל באפליקציה המקומית וב־Hugging Face Spaces (`02.12.2026`).
