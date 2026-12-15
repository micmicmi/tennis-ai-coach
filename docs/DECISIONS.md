# Decision Log

## ADR-042 — שלב 34 (סיום): הטמעת שער גודל כדור חציוני רץ (`2.2×` על `conf >= 0.50`) על גבי `v2` (`GO` והוטמע בייצור)

**תאריך:** 2026-12-15 · **סטטוס:** **GO** — הוטמע בייצור על גבי `RF-DETR Small v2` (`ball_size_gate.py`, `config.py`, `pipeline.py`, `live_session.py`, `tests/unit/test_ball_size_gate.py`).
1. **הבעיה שפתרנו:** סרטוני רוחב וזוויות חדשות (כגון `YouTube 10`) הכילו זיהויי שווא של נעליים ועצמים גדולים בביטחון `>= 0.50` (`min_side` גדול פי `2.5×` ומעלה מהכדור האמיתי), מבלי שמודלי `v3`/`v3b` עברו את שער אפס־הרגרסיה ב־`youtube_04_test`.
2. **אבחון סף נמוך (`[0.15, 0.50)` Scale-Aware Gating) — `NO-GO`:** בדיקת שער גודל יחסי למועמדי `ByteTrack` חלשים (`0.15–0.49`) נכשלה על `v2` (`youtube_all_4` זיווג ירד מ־`79.3%` ל־`69.0%`, `youtube_04_test` מ־`80.0%` ל־`66.7%`) ועל `v3b` (`63.2%` / `22.2%`), עקב שתי סיבות: קידום תצפיות חלשות מונע הפעלת `Wall-Crop` חלונאי, ורעש סטטי חלש תואם לגודל כדור.
3. **המנגנון שהוטמע (`BallSizeGateFilter`, `BALL_SIZE_GATE=1`):**
   - כיול סיבתי בזמן ריצה של החציון הרץ של `min(width, height)` (עמיד למתיחה חד־ממדית מטשטוש תנועה) מתוך זיהויי `tennis_ball` בביטחון `>= 0.50` (מינימום `15` דגימות כיול, חלון רץ עד `250`).
   - כל זיהוי `>= 0.50` שצידו הקטן חורג מ־`2.2×` החציון הרץ נדחה אינסטנטית **לפני** עדכון ההיסטוריה (כך שחריג אינו מזהם את הסף של עצמו), לפני `ByteTrack`, לפני חישוב ה־`Wall-Crop` ולפני שליחת התוצאות למנתח או למשתמש החי; זיהויים מתחת ל־`0.50` עוברים ללא שינוי.
4. **תוצאות אימות מלא על גבי `v2` (`scripts/eval_ball_size_gate_v2.py`, `outputs/stage34_ball_size_gate_v2_20261215/results.json`, `tol=5`):**
   - **אפס רגרסיה מוחלט (`0.0%` שינוי לרעה או לטובה) בכל `11` סרטוני ה־GT (אודיו + ויזואלי):** `indoor_all_7` (`C 71.2% · W 78.0% · P 63.1%`), `session05_test` (`C 75.0% · W 72.7% · P 72.7%`), `session07_holdout` (`C 73.7% · W 93.3% · P 71.4%`), `youtube_all_4` (`C 82.5% · W 84.4% · P 79.3%`, ויזואלי `70.4% / 66.7%`), `youtube_04_test` (`80.0% / 80.0% / 80.0%`), `all_11` (`74.6% / 80.2% / 68.6%`).
   - **מבחן מסיחים (`YouTube 10`):** צמצום של **`63.0%`** בזיהויי נעליים (`289 → 107`: `114→25` ב־`rally_01`, `148→77` ב־`rally_08`, `27→5` ב־`rally_14`) ושל **`33.6%`** בפריימי כדורים כפולים (`411 → 273`); מסיחים סטטיים הדומים בגודלם לכדור (`youtube_06_1024p`, `~16–18px`) אינם מושפעים (`156 → 156`).
5. **גבול והחלטה:** משקלי **`v2`** (`2fed23dd...`) + `BallSizeGateFilter` (`2.2×`) פעילים כעת בייצור; `youtube_07.mp4` נשאר נעול עד לקידום מודל חדש שיעבור את כל שערי ה־Zero-Regression Gate.

## ADR-041 — שלב 34 (המשך): אבחון שורש `v3` (`youtube_01b` + Threshold Sweep) וניסוי `v3b` ממשקלי `v2` (`REVIEW / NO-GO`)

**תאריך:** 2026-12-15 · **סטטוס:** הושלם והוערך — **`REVIEW / NO-GO`** לקידום ייצור (`v2` נשאר בייצור; `youtube_07.mp4` נשאר נעול).
1. **אפשרות 2 — אבחון שורש `v3` ו־Threshold Sweep על מטמון `outputs/stage34_v3_eval_20261214/` (`scripts/diagnose_v3_fp_and_sweep.py`, `fp_diagnosis_and_sweep.json`, ללא GPU):**
   - **שורש הכשל ב־`youtube_01b` (`v2: 6/1/0` ← `v3: 5/4/1`):** בפריים `354`, מודל `v3` זיהה מחבט שווא שני (`conf=0.514`, תיבה צרה `44.7×219.1px`) ליד הכדור (`dist=70.7px`), שגרם למגע שווא (`354`) שהתמזג בקיבוץ עם המגע האמיתי (`364`, GT `365`) וייצר בו־זמנית גם `+1 FP` וגם `+1 FN`. בנוסף הופיעו זיהויי כדור גבוליים מעל `0.50` בפריים `152` (`0.5297`) ובפריים `415` (`0.7093`, לעומת `0.4669` ב־`v2`), וב־`youtube_04` נוספה רצפיות כדור בפריים `377` (`0.6697` מול `0.4961` ב־`v2`) שיצרה מגע שווא ב־`376`.
   - **Threshold Sweep (`0.50–0.65`):** העלאת הסף ל־`conf >= 0.60` מחקה את מחבט השווא ואת `f=152`, והחזירה את `youtube_all_4` מגעים ל־`82.5% F1` (`youtube_01b` `[6, 2, 0]`) תוך שמירה על `0` זיהויי נעליים במסיחים; אך קירות `youtube_all_4` נותרו ב־`71.0%` וזיווגים ב־`67.9%` (לעומת `84.4%` ו־`79.3%` ב־`v2`). כלומר כוונון סף בלבד לא פתר את נסיגת `v3` בקיר.
2. **אפשרות 1 — אימון המשך עדין `v3b` ישירות ממשקלי `v2` (`scripts/train_hard_frames_v3b.py`, `2fed23dd...`):**
   - אומן מקומית על `GTX 1660 SUPER` מדאטהסט `youtube_hard_frames_combined_v3` (`222` אימון / `80` אימות) בקצב למידה נמוך (`lr=2e-5`, `lr_encoder=2e-6`, `patience=4`, מקסימום `15` אפוקים). עצירה מוקדמת באפוק `12/15`, שיא EMA `mAP@50:95 = 0.7541` באפוק `7`, באפוק `12` `mAP@50 = 96.84%`, `F1 = 0.9495`, `Precision = 99.35%`; יוצא ל־`outputs/v2_finetune_hard_frames_v3b_train_20261215/export/rfdetr_small_v3b.onnx` (`SHA256 9c61ac94e1ea...`).
3. **תוצאות Zero-Regression Gate (`scripts/eval_v3_vs_v2_all_gt.py`, `outputs/stage34_v3b_eval_20261215/results.json`, `tol=5`, מלא + אודיו):**
   - **`indoor_all_7` (שיפור בכל המדדים, `0` רגרסיה):** `C 71.2% → 71.7%` (`52/14/27`), `W 78.0% → 80.0%` (`50/3/22`, `+2 TP`), `P 63.1% → 64.3%` (`36/5/35`); `session05_test` עלה ב־`C 75.0% → 80.0%` (`0 FP`) וב־`W 72.7% → 83.3%`; `session07_holdout` שמר **`0.0%`** רגרסיה (`73.7% C / 93.3% W / 71.4% P`).
   - **מבחן עומס מסיחים ורוחב (`conf >= 0.50`):** תוצאות חזקות אף מ־`v3`: `youtube_06_1024p` ריבוי כדורים `86 → 3` וסטטי `164 → 35`; `youtube_10_rally_01/08/14` **זיהויי נעליים `114 / 148 / 27 → 0 / 0 / 0` (`-100%`)**, וסטטי ב־`rally_08/14` צנח מ־`127 / 291` ל־`1 / 1`.
   - **`youtube_all_4` ומבחן שמור `youtube_04_test` (חסם `NO-GO`):** מגעי `youtube_all_4` התאוששו במלואם ל־`82.5%` (`26/5/6`, שוויון מול `v2`), ו־`all_11` זיווג עלה ל־`69.0%` (`58/8/44` מול `58/9/44`), אך **פגיעות קיר ב־`youtube_all_4` ירדו** (ויזואלי `70.4% → 62.7%`, מלא+אודיו `84.4% → 78.7%`, `-3 TP` ב־`youtube_01a`, `youtube_02`, `youtube_04`), וב־**`youtube_04_test`** מגעים ירדו ל־`72.7%` (`+1 FP` בפריים `376`) וקיר/זיווג ירדו מ־`80.0%` ל־`66.7%` (`-13.33%`).
4. **בדיקת `WALL_CROP_CONF` (`scripts/check_v3b_wall_crop_conf.py`, `outputs/stage34_v3b_eval_20261215/crop_windows_conf015/`):** הורדת סף ה־`Wall-Crop` מ־`0.25` ל־`0.20` (זהה גם ב־`0.18`/`0.15`) שחזרה את `youtube_04_test` במלואו (`W 80.0%`, `P 80.0%`, `4/0/2`) והעלתה את `youtube_all_4` זיווגים (מלא+אודיו) ל־**`80.7%`** (מעל `79.3%` של `v2`), אך `youtube_all_4` קירות נותר ב־`79.4%` (`25/5/8`, ויזואלי `64.1%`) לעומת `84.4%` (`27/4/6`, ויזואלי `70.4%`) ב־`v2` (בעיקר אובדן פגיעה `485` ב־`youtube_01a` ו־`254` ב־`youtube_02` שם ב־`v2` נוצרה פגיעה בזכות מגע `239` שהוסר כ־FP ב־`v3b`).
5. **החלטה:** `v2` נשאר מודל הייצור הפעיל (`0` רגרסיה), ו־`youtube_07.mp4` נשאר נעול עד לסבב `v3c` שיחזק ייצוג כדורים קטנים רחוקים מול קיר אנכי (או מעבר לשלב 35).

## ADR-040 — שלב 34: סבב אימון `RF-DETR Small v3` מונחה־נתונים (`68` פריימים קשים), הערכת 11 סרטוני GT ומבחן מסיחים (`REVIEW / NO-GO` לייצור)

**תאריך:** 2026-12-14 · **סטטוס:** הושלם והוערך — **`REVIEW / NO-GO`** לשדרוג ייצור מיידי (`v2` נשאר בייצור).
1. **מדיניות פיצול ומניעת דליפה (`data/manifests/youtube_hard_frames_combined_v3_manifest.json`):**
   - הסרטון `data/processed/youtube_wall_20s_/video_04_test_target.mp4` (`SHA256 265f24a37081...`) זוהה כזהה ביט־לביט ל־`youtube_04.mp4` ונשמר **נעול מחוץ לאימון ולאימות** כמבחן שמור (`youtube_04_test`), לצד `session05`, `session07` ו־`youtube_07.mp4`.
   - `video_03_validation_indoor.mp4` ו־`youtube_10_rallies` (`01, 08, 14`) שויכו ל־`validation` בלבד; `youtube_05`, `youtube_06_1024p`, שישה ראלים של `youtube_08_rallies` (`01, 04, 08, 16, 22, 27`) והחמצות קיר ב־`youtube_01/02` שויכו ל־`train`.
2. **דאטהסט, אימון מקומי וייצוא ONNX (`scripts/prepare_v3_hard_frames.py`, `scripts/build_hard_frames_dataset_v3.py`, `scripts/train_hard_frames_v3.py`):**
   - אושרו `68/68` פריימים קשים חדשים (`48 train / 20 valid`) ואוחדו ל־`data/processed/youtube_hard_frames_combined_v3` (**`222` תמונות אימון / `493` תיבות**, **`80` תמונות אימות / `212` תיבות**).
   - אומן מקומית על `GTX 1660 SUPER` ממשקלי Roboflow המקוריים (`71f7d65c...`, מזהי מחלקות `1–3`), עצירה מוקדמת באפוק `13/20` (`patience=5`), שיא EMA `mAP@50:95 = 0.7534`, `mAP@50 = 96.47%`; `checkpoint_best_total.pth` (`SHA256 0bccb547...`) יוצא ל־`outputs/exact_original_hard_frames_v3_train_20261214/export/rfdetr_small_v3.onnx` (`SHA256 42c7108f...`).
3. **תוצאות אמפיריות מול `v2` (`scripts/eval_v3_vs_v2_all_gt.py`, `outputs/stage34_v3_eval_20261214/results.json`, `tol=5`, פייפליין מלא + אודיו):**
   - **`indoor_all_7`:** `W 78.0% → 78.7% (+0.69%)`, `P 63.1% → 64.9% (+1.80%)`, אך `C 71.2% → 68.1% (-3.17%)`.
   - **`session05_test`:** `W 72.7% → 83.3% (+10.6%)`, `P 72.7% → 72.7% (0.0%)`, `C 75.0% → 66.7% (-8.33%)`.
   - **`session07_holdout`:** **`0.0%`** רגרסיה בכל המדדים (`C 73.7%`, `W 93.3%`, `P 71.4%`).
   - **`youtube_all_4` (רגרסיה — חסם `NO-GO`):** `C 82.5% → 75.8% (-6.78%, +4 FP)`, `W 84.4% → 71.9% (-12.50%)`, `P 79.3% → 66.7% (-12.64%)` (המוקד העיקרי: `youtube_01b` עם `+3 FP` במגעים). ב־`youtube_04_test`: `P 80.0% → 80.0% (0.0%)`, `C` ו־`W` `80.0% → 72.7% (+1 FP)`.
   - **מבחן עומס מסיחים, נעליים ורוחב (`conf >= 0.50`):** שיפור דרמטי ב־`v3` — ב־`youtube_06_1024p` ריבוי כדורים ירד מ־`86 → 3` (`-96.5%`) ופגיעות סטטיות מ־`164 → 45` (`-72.6%`); ב־`youtube_10_rally_01/08/14` (רוחב שלא נראה באימון) **זיהויי נעליים נמחקו מ־`114 / 148 / 27` ל־`0 / 0 / 0` (`-100%`)**, ריבוי כדורים ירד (`144/103/164 → 65/3/5`) וסטטי ירד (`175/127/291 → 108/22/28`).
4. **השערת שורש ותוכנית המשך מאושרת (אפשרויות 2 + 1):** אימון מחדש מ־`v0` כשחלק ניכר מהפריימים החדשים הם רוחב `1920×1080` (`18/48` אימון, `12/20` אימות) הטה את העצירה המוקדמת לטובת דיכוי מסיחי רוחב על חשבון דיוק מגעים בסרטוני האורך `youtube_01–02`. הצעד הבא שאושר: **(אפשרות 2)** אבחון ללא GPU של `youtube_01b` (`+3 FP`) + `Threshold Sweep` על מטמון `v3`, ולאחריו **(אפשרות 1)** אימון המשך עדין `v3b` ישירות ממשקלי **`v2`** (`2fed23dd...`) בקצב למידה נמוך (`lr=2e-5`, `lr_encoder=2e-6`).

## ADR-039 — שלבים 32–33: ניסוי והטמעת `ByteTrack-2Stage (Raw)` המותנה לקירות קרובים (`coverage >= 0.42`) ודיווח חומרה בלוג

**תאריך:** 2026-12-13 · **סטטוס:** הוטמע בקוד הייצור ואומת (`pytest`, `ruff`, ואימות מלא על כל 11 סרטוני ה־GT).
1. **שלב 32 — ייצוב מוצרי ודיווח חומרה שקוף ב־`worker.py`:** אומתו השינויים הפתוחים ב־`web/app_wizard.{css,js}`, ונוספה שורת לוג ברורה בתחילת כל סשן (`Detector: TensorrtExecutionProvider (GPU) | Pose: MediaPipe XNNPACK (CPU, stride=3)`) למניעת בלבול מול הודעות `CpuAccelerator` של `LiteRT/MediaPipe`.
2. **שלב 33 — ניסוי Ablation מבודד (`scripts/eval_bytetrack_ablation.py`, `outputs/bytetrack_ablation_20261213/results.json`) של `ByteTrack + RF-DETR` (`conf >= 0.15`, `TensorRT FP16`, 11 סרטוני GT, `tol=5`):**
   - **תגלית אמפירית הפוכה להשערת הפתיחה:** בקירות מרוחקים (`YouTube`, `wall_coverage_ratio < 0.42`), טווח הביטחון הנמוך (`0.15–0.49`) מכיל רעש רקע רב (נעליים, קווים, מטרות קיר) ולכן `ByteTrack` הפיל את `Walls F1` מ־`70.4%` ל־`61.8%` (`NO-GO` ל־YouTube). לעומת זאת, ב**סשנים הביתיים (`wall_coverage_ratio >= 0.42`)**, הרקע נקי וכדורים מטושטשים (`motion blur`) נופלים לטווח `0.15–0.49` — ושיוך דו־שלבי עם שמירת קואורדינטות **Raw** הקפיץ את כל המדדים (`indoor_all_7`: קיר `74.6% → 78.7%`, זיווג `59.3% → 63.1%`, מגעים `68.5% → 71.2%`; `session07_holdout`: קיר `85.7% → 93.3%`, `0 FP`).
3. **הטמעה בקוד הייצור (`src/tennis_ai_coach/tracking/bytetrack_ball.py`, `config.py`, `pipeline.py`):**
   - מומש `ByteTrackBallFilter` (שיוך דו־שלבי `0.50 / 0.15` מבוסס מרחק מרכזים וחזויי מהירות קבועה, עם שמירת קואורדינטות **Raw** מדויקות למניעת החלקת `Δvy` בקיר, וסינון קשיח של `player`/`tennis_racket` ב־`>= 0.50`).
   - הופעל ב־`pipeline.py` **אך ורק כאשר `wall_coverage_ratio >= 0.42`** (`NEAR_WALL_BYTETRACK=1`, `BYTETRACK_LOW_CONFIDENCE=0.15`) ותוך ניצול `threshold` override באותו מעבר `RF-DETR` יחיד (`0 ms` תקורת GPU) — משלים סימטרי ל־`Wall-Crop` + `Audio Peaks` הפועלים רק כאשר `< 0.42`.
   - **אימות מחלקת הייצור על כל 11 סרטוני ה־GT (`tol=5`, ויזואלי):** `indoor_all_7` `C 68.5% → 71.2%` (`+3 TP, 0 FP`), `W 74.6% → 78.0%` (`+4 TP`), `P 59.3% → 63.1%` (`+3 TP, 0 FP`); `session07_holdout` `W 85.7% → 93.3%` (`7/0/1`, `100% P`); `youtube_all_4` ו־`youtube_04_test` **`0` שינוי** (`0` רגרסיה); `all_11` עלה ל־`C 74.6%`, `W 75.7%`, `P 64.1%`. בדיקות: `tests/unit/test_bytetrack_ball.py` (`20/20` עברו, `ruff` נקי).

## ADR-038 — שלב 31: אופטימיזציה ב־`TensorRT FP16`, קדם־עיבוד `LUT` ומצלמת אימון חיה (`WebSocket Beta`)

**תאריך:** 2026-12-09 · **סטטוס:** הוטמע ואומת במלואו (חלק א׳ + חלק ב׳).
1. **תמיכת `TensorrtExecutionProvider` + `trt_cache` ונפילה רכה ב־`OnnxDetector` (`src/tennis_ai_coach/detection/onnx_detector.py`, `config.py`, `api/worker.py`):**
   - הותקנו `tensorrt-cu12-libs==10.6.0.post2` וחבילות ה־Web וה־Pose (`.venv-rfdetr-train`) כך ש־`scripts/run_local_gpu.bat` מריץ כעת את השרת המקומי **בתוך התהליך עם `TensorRT FP16`**.
   - `_register_bundled_cuda_dlls()` רושם אוטומטית את `tensorrt_libs`, `torch/lib` ו־`nvidia/cuda_runtime/bin` ב־Windows; `OnnxDetector` מפעיל `trt_fp16_enable=True` ו־`trt_engine_cache_enable=True` תחת `models/rfdetr_small_hard_frames_v2/trt_cache` (מוחרג ב־`.gitignore`), עם נפילה רכה אוטומטית (`TensorRT → CUDA → CPU`).
2. **קדם־עיבוד מהיר מבוסס LUT (`_RGB_NORM_LUTS` ב־`onnx_detector.py`):** החלפת המרת הצבע והנרמול ב־CPU לטבלת חיפוש `float32` מוכנה מראש הורידה את זמן ה־preprocess מ־`14.6 ms` ל־**`6.86 ms`** בהפרש נומרי של **`0.0`** (זהה ביט־לביט), לטובת `TensorRT`, `CUDA` ו־`CPU` כאחד.
3. **מדדי אמת מדודים (`scripts/benchmark_tensorrt_fp16.py`, `60` פריימים מ־`demo/gallery/home-session.mp4`, `GTX 1660 SUPER 6GB`):**
   - `ONNX CUDA FP32`: `p50 = 44.1 ms` (`mean = 44.7 ms`, `22.4 FPS`, `p95 = 53.9 ms`, `ball_frames = 9`).
   - `TensorRT FP16` (`sm75`, מנוע יחיד ב־`trt_cache`): **`p50 = 36.3 ms`** (`mean = 36.9 ms`, **`27.1 FPS`**, `p95 = 42.8 ms`, `ball_frames = 9`, `Mean detection count delta = 0.000`, האצה של **`1.21×` מול CUDA FP32** ו־**`1.86×` מול `LocalDetector` IPC**).
4. **דיווח חומרה ב־`GET /health` והוספת מצב "מצלמת אימון חיה (Beta)" (`src/tennis_ai_coach/api/live_session.py`, `app.py`, `web/live_camera.js`, `web/app_modern.html`, `web/app_wizard.css`):**
   - ערוץ `WebSocket` (`/ws/live-session`) המשתף מופע גלאי יחיד ממוטמן (`_SharedDetectorHolder` + נעילה סדרתית) ו־`MediaPipePoseEstimator` פר־סשן עם `POSE_STRIDE=3`, כיול 4 פינות ישירות על תמונת המצלמה החיה, בקרת עומס (`Backpressure` — שליחת פריים JPEG רק לאחר תשובת הפריים הקודם), שכבת שלד/כדור/HUD בזמן אמת, סיכום סשן עם `sequence_coaching` בסיום, וחיווי אוטומטי למשתמשי CPU/ענן (`live_ready` ב־`/health`). בדיקות: `tests/unit/test_onnx_detector.py`, `tests/unit/test_live_camera_ws.py`, `node --check web/live_camera.js`.

## ADR-037 — שלב 30: האצת פייפליין מקצה לקצה (`Pipeline Overlap`, `POSE_STRIDE=3` והשלמת Pose מדויק ברגעי מגע)

**תאריך:** 2026-12-09 · **סטטוס:** הוטמע ואומת (`pytest`, `ruff`, ובנצ'מרק GPU מקומי עם `0` רגרסיה).
1. **הפעלת חפיפת `ThreadPoolExecutor` גם ב־`ProgressiveVideoReader` (`src/tennis_ai_coach/pipeline.py`):** הוסר התנאי `and video_reader is None` שמנע חפיפה בין הגלאי (GPU) ל־Pose (CPU) בהעלאות וידאו מהאפליקציה. קריאת הפריימים נותרת סדרתית ב־thread הראשי בעוד `detector.predict` רץ ב־worker thread יחיד.
2. **דילוג חכם ב־Pose (`POSE_STRIDE=3`, `src/tennis_ai_coach/config.py`, `pipeline.py`):** ברירת המחדל `pose_stride = 3` (ניתן לעקיפה דרך `POSE_STRIDE=1`) מריצה `MediaPipe Pose` כל 3 פריימים (עם שימוש חוזר ב־Pose האחרון על ה־overlay לפריימי ביניים למניעת ריצוד, ללא הזנה של Pose משוכפל למנתח).
3. **השלמת Pose מדויק ברגעי המגע (`_backfill_contact_poses` + `MediaPipePoseEstimator.predict_image` ב־`pose/mediapipe_estimator.py`):** לפני סיווג `FH/BH` וחישוב `sequence_coaching`, נשלפים רק פריימי המגע שדולגו (`5` פריימים בדמו) ומורץ עליהם `RunningMode.IMAGE` ללא מגבלת חותמות זמן מונוטוניות, ומצורפים למנתח דרך `analyzer.attach_pose`.
4. **ראיות אימות (`demo/session/input/video.mp4`, `597` פריימים `1080×1920`, `GTX 1660 SUPER`):** מספר הרצות ה־Pose ירד מ־`597` ל־**`204`** (`5` backfills), זמן ה־Pose ירד ל־**`13.3s` (`22.3 ms/frame`)** וחופף מאחורי הגלאי; **0 רגרסיה** בכל `9/9` החבטות (`31, 84, 134, 239, 294, 397, 450, 502, 552`, `9/9 FH`, `9/9` פגיעות קיר מזווגות). בדיקת יחידה חדשה: `tests/unit/test_pipeline_pose_stride.py`.

## ADR-036 — שלב ג׳: תשתית `OnnxDetector` (Edge ML) ומאמן חכם מבוסס רצפים (`sequence_coaching`)

**תאריך:** 2026-12-09 · **סטטוס:** הוטמע ואומת במלואו (`C1` יוצא ונמדד על `GTX 1660 SUPER` + `CPU`; `C2` פעיל בפייפליין ובממשק).
1. **ציר C1 — ייצוא `rfdetr_small_v2.onnx` (`124.1 MB`), `OnnxDetector` ובנצ'מרק מדוד (`src/tennis_ai_coach/detection/onnx_detector.py`, `DETECTOR_MODE=onnx`):** גלאי `RF-DETR Small` מבוסס `onnxruntime` עם בחירת Execution Provider אוטומטית (`TensorRT → CUDA → CPU`), רישום אוטומטי של `CUDA 12 / cuDNN 9` DLLs מתוך `.venv-rfdetr-train\Lib\site-packages\torch\lib` ב־Windows, ותמיכה ב־`threshold` override ל־`Wall-Crop` וב־`cancellation_check`.
   - **תוצאות בנצ'מרק מדודות (`demo/gallery/home-session.mp4`, `GTX 1660 SUPER 6GB`):**
     - **GPU (`CUDAExecutionProvider`, `onnxruntime-gpu 1.20.2` ב־Python 3.11, 30 פריימים):** **`41.2 ms/frame`** (`24.3 FPS`, p95 `52.3 ms`) לעומת `43.0 ms` ב־PyTorch ישיר ולעומת **`65.4–67.7 ms`** ב־`LocalDetector` דרך IPC pipe (**האצה של `1.59×` מקצה לקצה**), עם `mean count delta = 0.067`.
     - **CPU (`CPUExecutionProvider`, 20 פריימים):** **`327.7 ms/frame`** לעומת `373.0 ms` ב־PyTorch (**`1.14×`** מהיר יותר, `mean count delta = 0.100`).
     - **הערת סביבה:** `.venv` רצה על Python 3.14 (`onnxruntime-gpu 1.32.0` דורש CUDA 13); הרצת GPU ב־ONNX על מערכת CUDA 12 נתמכת דרך Python 3.11 (`.venv-rfdetr-train`, `onnxruntime-gpu==1.20.2`). `DETECTOR_MODE=local` נשאר ברירת המחדל בסביבת Python 3.14 עד זמינות CUDA 13 או איחוד סביבת Python 3.11.
2. **ציר C2 — מאמן מבוסס רצפים (`src/tennis_ai_coach/coaching/sequence.py`, `streaming.py`, `events/audio_wall.py`, `web/coach_insights.js`):** פילוח אוטומטי לראלים (`rally_gap_sec=2.5s`), ניתוח יציבות ומגמת קצב (`tempo_cv`, `tempo_drift_pct`), עקביות מיקום פגיעות על הקיר (מחושבת אך ורק על פגיעות חזותיות אמיתיות, ללא `None` מ־`audio_peak`), מגמות יציבה (`knee`/`elbow` תחילת סשן מול סוף סשן תחת שער `measured` + `min_visibility >= 0.65`), ותובנות דו־לשוניות מובנות (`insights[]`) תחת `summary.sequence_coaching` + `insights.sequenceSummary()` בממשק.

## ADR-035 — היתוך אודיו לשחזור פגיעות קיר (`v3-E7`), גיבוי Pose סמוך (`v3-E4`) וגלריית דוגמאות מנותחות

**תאריך:** 2026-12-06–07 · **סטטוס:** הוטמע בקוד הייצור, אומת על כל `11` סרטוני ה־GT ותועד כשלב 28 בדוח התהליך. לאחר שסדרת ניסויי Ablation מבודדים (`v3-E1`, `E2`, `E3`, `E6` — כולם **NO-GO**) הוכיחה כי `66.7%` מהחמצות הקיר ב־YouTube הן פערי זיהוי כדור מוחלטים שתיקונים היוריסטיים ו־TrackNet אינם פותרים תחת שער אי־הרגרסיה הביתי:
1. **שחזור פגיעות קיר באודיו (`v3-E7` ב־`src/tennis_ai_coach/events/audio_wall.py`, `AUDIO_WALL_RECOVERY=1`):** חילוץ `Positive Spectral Flux` (`300–4500 Hz`, `z >= 2.0`, חלון `0.20–0.75s`) באמצעות `ffmpeg` + `numpy` בלבד (`< 0.2s` לסרטון), מופעל אך ורק תחת שער ההגנה לקירות מרוחקים (`wall_coverage_ratio < 0.42`, אפס הרצה ואפס רגרסיה בבית) ועבור חבטות ללא פגיעת קיר חזותית. ב־`07.12.2026` נוספו 3 שערי הקשחה נגד זיהויי שווא ממגע על כדור חוזר: פסילת כדור יורד מיד אחרי המגע (`dy > 0` ב־`0.12s`), אימות פיק אודיו סביב רגע המגע (`min_contact_z = 1.2` ב־`[c-2, c+5]`), ואכיפת `max_wall_v = 0.85` בשחזור קואורדינטות `wall_x, wall_y` (שנשארות `None` בהיעדר תצפית חזותית בטווח `±3` פריימים). תוצאות (`tol=5`): **0 רגרסיה בבית** (`indoor_all_7` `74.6% F1`, `session07` `85.7% F1`), **`youtube_all_4` קיר `70.4% → 84.4% F1` (`27/33`, `+14.0%`) וזיווג `66.7% → 79.3% F1` (`23/31`, `+12.6%`)**, **`youtube_04` (Holdout) `50.0% → 80.0% F1` (`4/6`, `0 FP`)**, ו־`all_11` עלה ל־`78.0% F1` קיר ו־`66.3% F1` זיווג.
2. **גיבוי חלון Pose סמוך לסיווג חבטה (`v3-E4` ב־`analytics/pairing.py` ו־`streaming.py`):** בעת `missing_pose` / `narrow_shoulders` ב־`c_frame`, חיפוש פריים Pose תקין בטווח `c_frame ± 3` (`pose_fallback_window_frames=3`). העלה סיווג חבטות ב־`all_11` ל־`68/69` (`98.6%`, `0` היפוכי FH↔BH, `100%` ב־YouTube וב־`session07`), וחתך `unknown` ב־`80525b9c` מ־`23` ל־`3`.
3. **גלריית 6 סרטונים מנותחים באפליקציית ה־Web (`demo/gallery/*.mp4`, `GET /demo/gallery/{filename}`):** רצועת דוגמאות ומודאל צפייה מתחת לשלב 1 עם פסי קול AAC משוחזרים לאחר הקשחת האודיו. ראיות: [`docs/superpowers/plans/2026-12-06-v3-experiments-plan.md`](superpowers/plans/2026-12-06-v3-experiments-plan.md) ו־`tests/unit/test_audio_wall.py`.

## ADR-034 — אריזה עצמאית ל־GitHub, פריסת Hugging Face Spaces (`Gradio + ZeroGPU`) וסשן דמו מוכן

**תאריך:** 2026-12-02 · **סטטוס:** נפרס ואומת אונליין. כדי לאפשר הרצה והדגמה פומבית של האפליקציה ושל דוח המחקר מבלי לחזור לגלאי הענן הישן של Roboflow ומבלי להעלות ~1 GB סרטוני אימון או סודות ל־GitHub:
1. **הרצת גלאי `v2` ניידת (`DETECTOR_MODE=local`, `LOCAL_DETECTOR_DEVICE=auto`, הורדת משקלים על פי דרישה):** ב־`config.py`, `scripts/local_detector_worker.py` וב־`src/tennis_ai_coach/api/worker.py` (`_ensure_local_weights`, `_create_detector`) הוספו זיהוי אוטומטי של `cuda`/`cpu`, חזרה ל־`sys.executable` בהיעדר `.venv-rfdetr-train`, והורדת `models/rfdetr_small_hard_frames_v2/weights.pt` (`127.5 MB`, SHA256 `2fed23dd...`) דרך `DETECTOR_WEIGHTS_URL` / `HF_WEIGHTS_REPO_ID` אם המשקל חסר או מצביע על מצביע LFS.
2. **עטיפת Hugging Face Space (`Gradio SDK + ZeroGPU Free`):** מאחר שאפשרויות `Docker` ו־`CPU Basic` הופיעו כ־`Paid`, נבנתה עטיפה ב־`hf_space/app.py` המחליפה את נתיב `/` בשרת Gradio בנתב `FastAPI` של האפליקציה (`GRADIO_SSR_MODE=false` ותמיכה ב־`HEAD` ב־`/` וב־`/app`).
3. **סשן דמו ב־API, ממשק מלוטש ודוח עצמאי:** נוספה ספריית `demo/session/` (`597` פריימים, `9` חבטות, `4` פגיעות קיר מזווגות) המשוכפלת ב־API דרך `POST /demo/session` (בעוד כפתור הדמו הוסר ממסך הפתיחה של האפליקציה לבקשת המשתמשת, והקופי בממשק עודכן ללשון רבים נייטרלית); נכסי המדיה של הדוח הועתקו אל `reports/process/assets/media/` וקוד הייצור יוצא ל־GitHub (`micmicmi/tennis-ai-coach`) דרך `scripts/prepare_release_repo.py`. ראיות: [`docs/ONLINE_DEPLOYMENT_2026-12-02.md`](ONLINE_DEPLOYMENT_2026-12-02.md).

## ADR-033 — אימון `v2` (`37` פריימים קשים), נרמול `Wall Impulse` (`Fix #1`) וחיתוך `Wall-Crop` מותנה (`Fix #2`)

**תאריך:** 2026-12-01 · **סטטוס:** הוטמע באפליקציה ונמדד על כל `11` סרטוני ה־GT (`7,516` פריימים). לאחר בידוד שורש הכשל בזיווג YouTube (אלגוריתם הזיווג השיג `31/31` על זמני אמת, בעוד פגיעות הקיר נבלעו עקב כיווץ `512×512` ל־`~4×6px`, מסיחי רקע וסף `-4.0` קשיח לחדר קטן):
1. **אימון מקומי `v2` (`models/rfdetr_small_hard_frames_v2/weights.pt`, SHA256 `2fed23dd...`):** תיוג ואישור `37/37` פריימים קשים (`youtube_hard_frames_combined_v2`: `174` אימון / `60` אימות; עצירה מוקדמת באפוק `17/20`, שיא EMA `mAP@50:95 = 0.7729`, `mAP@50 = 98.07%`), שהעלים `0 FP` בסימון הקיר ב־`YouTube 03`.
2. **תיקון #1 (`src/tennis_ai_coach/events/wall_impact.py`) ותיקון #2 (`streaming.py`, `pipeline.py`):** נרמול ספי הדחף וגודל הכדור ל־`FPS=30` וגובה `1920px` עם גיבוי דחף `2D` (`|Δv| >= 5.0`), לצד סריקת `Wall-Crop` בחלון שאחרי מגע רק כאשר שטח הקיר המכויל קטן מ־`42%` (`coverage_ratio < 0.42`).
3. **תוצאת הפייפליין המלא (`11` סרטוני GT, `±5`):** זיווג חבטה–קיר עלה מ־`46.5%` ל־`60.6% F1` (`47/102`, `P 88.7%`, פי `7.5` ב־YouTube), קיר ל־`71.8% F1` (`0 FP` ב־`s05`, `s07`, `YT04`), מגעים ל־`72.5% F1`, וסיווג `98.5%` (`100%` ב־Holdout). ראיות: [`docs/WALL_PAIRING_FIX1_FIX2_2026-12-01.md`](WALL_PAIRING_FIX1_FIX2_2026-12-01.md) ו־[`docs/HARD_FRAMES_V2_RETRAIN_2026-11-30.md`](HARD_FRAMES_V2_RETRAIN_2026-11-30.md).

## ADR-032 — הכנת סבב אימון נוסף מסרטוני YouTube

**תאריך:** 2026-11-26 · **סטטוס:** תיוג מאושר, לפני אימון. סרטוני YouTube נבחרו להוספת סביבות שונות לנתונים המקוריים המוגבלים; שיפור אינו מובטח. ארבעה מקטעים חולקו לפי סרטון לאימון, אימות ומבחן חדש. המשתמשת אישרה את כל 48 התיוגים ובחרה בתיקון לפריים 390 בסרטון 02; המקור נשמר. המשתמשת אישרה שיש הרשאות שימוש בסרטונים. נשמרו כיולים ומרחקים משוערים לסרטונים 01–03; היד הדומיננטית אינה ידועה. נדרשים בדיקת התאמת כיול למקטעים, dataset ואימון. המבחן שמור לאחר הקפאה ו־`session05` אינו בסיס לכוונון. ראיות: `data/annotations/youtube_training_v1/`, `data/calibration/` ו־[התוכנית](superpowers/plans/2026-11-26-four-video-training-plan.md).

## ADR-031 — קידום דוח המחקר המאוחד (`reports/process/index_new.html`), ארכוב טיוטות וסנכרון ה־PDF

**תאריך:** 2026-11-20. לאחר איחוד הממצאים ההנדסיים והמחקריים בדוח עצמאי בן 9 פרקים (לשעבר `new_p_2.html`), הוחלט:
1. לקדם את הדוח המאוחד ל־`reports/process/index_new.html` כך שהקישור המובנה באשף (`web/app_modern.html` ← `/research/index_new.html`) יוביל ישירות אליו, ולהעביר את הטיוטות הקודמות אל `reports/process/archive/`.
2. לחבר mount סטטי `/artifacts` ב־`src/tennis_ai_coach/api/app.py` כדי שהסרטון המנותח והתמונות בדוח ייטענו תקין גם בהגשה משרת ה־FastAPI, ולהפיק מחדש את `TENNIS_AI_COACH_PROCESS_REPORT.pdf` מהדוח המקודם (כולל כללי `@media print` להסתרת סרגלים קבועים בהדפסה).
3. לעדכן את `tests/test_process_report.py` ו־`tests/unit/test_app_api.py` כך שיגנו על המבנה המאוחד, סדר הפרקים, האקורדיונים הסגורים בפרק 5 והנתונים החיצוניים.

## ADR-030 — סריקה במעבר אחד (`StreamingSessionAnalyzer`), הזרמת SSE והעלאה מדורגת ברקע

**תאריך:** 2026-11-20. כדי לקצר משמעותית את זמן ההמתנה של השחקנית מהעלאת הסרטון ועד קבלת התוצאות:
- **מנוע זיהוי אירועים במעבר אחד (`src/tennis_ai_coach/streaming.py`, `pipeline.py`):** אוחדו קריאות הפריימים והחישוב לתוך `StreamingSessionAnalyzer` בחלון מתגלגל, תוך הפעלת `DETECTION_WORKERS=4` בקריאות ל־Roboflow ופרסום אירועי `shot` בזמן אמת לעדכוני SSE רבי־מנויים (`worker.py`) בשלב 4 של האשף.
- **העלאה מדורגת במקביל לכיול (`src/tennis_ai_coach/video/io.py`, `api/app.py`, `web/app_wizard.js`):** הוספו `GrowingFileIO` ו־`ProgressiveVideoReader` לצד נקודות הקצה `PUT /sessions/{id}/upload-chunk` ו־`DELETE /sessions/{id}/upload`. האשף מעלה ב־chunks של `4MB` ברקע בזמן בחירת פינות הקיר, כך שהאנליזה מתחילה לסרוק לפני סיום ההעלאה המלאה.

## ADR-029 — שילוב אפליקציית ה־Web (`FastAPI` + אשף + תובנות מאמן) על גבי הפייפליין הקפוא

**תאריך:** 2026-11-19. על בסיס ההצלחה ב־`Blind Final Test` (`ADR-028`), הפייפליין הקפוא (`RF-DETR Raw` + `Contact NMS` + `Wall Impulse` + `MediaPipe Pose` + `Pairing`) חובר לאפליקציית Web מקומית מלאה (`serve.py`, `src/tennis_ai_coach/api/`, `web/app_modern.html`, `web/classic/`):
- דרישת קלט מפורשת של `handedness` ו־`wall_distance_m` (`2.0–6.0 מ'`) ביצירת סשן, כיול קיר אינטראקטיבי ב־4 פינות עם בדיקת איכות הומוגרפיה (`validate_player_wall_distance` / `WallHomography`), ותור ניתוח יחיד (`AnalysisWorker`) לשמירה על יציבות CPU ו־I/O.
- מטמון זיהויים מקומי (`cache/detections.json`), רינדור וידאו משולב דשבורד (`overlay.py`), ותגיות אימון שמרניות (`coaching/rules.py`, `web/coach_insights.js`) המוצגות רק בהינתן ראיות ומדידות Pose תקפות (`abstain` שקוף בהיעדרן).

## ADR-028 — הרצת `Final Test` חד־פעמית על `session05` (`Test`) ומסקנות הכללה

**תאריך:** 2026-11-18. לאחר כיול הקיר ב־`session05` (`data/calibration/sealed_test/session05.wall.v1.json`, מרחק שחקן־קיר `2.0` מטר), תיוג עיוור (`data/annotations/sealed_test/session05.annotations.v2.json`: `9` מגעים ו־`7` פגיעות קיר ודאיות, כולל תיקון `shot_id` יחיד מ־`shot_0010` ל־`shot_0001` באירוע `49`) והזנת היד הדומיננטית האמיתית (`handedness="left"`), נוספה תמיכת `--allow-test` בסקריפטי הפייפליין (ללא שום שינוי פרמטרים או ספים) והורץ מבחן הגמר החד־פעמי (`reports/process/stages/19-final-test/results.json`).

- **תוצאות `session05` הקפואות (`569` פריימים, `RF-DETR Raw` + `Contact NMS` כברירת המחדל `ADR-027`):**
  - **`MediaPipe Pose` (`test-v1`):** `410/569` (`72.06%`); בתנאי זיהוי שחקן (`422` פריימים): **`408/422` (`96.68%`)**, רק `14` החמצות.
  - **מעקב כדור:** `Kalman Baseline` זמין ב־`337/569` (`223` תצפיות + `114` תחזיות), `Kalman + Recovery` ב־`346/569` (`270` תצפיות + `76` תחזיות + `7` `recovered`), מול `278` זיהויי `Raw`.
  - **מגעי מחבט (`Raw` מול `9` אמת):** ברירת המחדל `NMS` השיגה ב־`±3` **`5/2/4` (`Precision 71.4%`, `Recall 55.6%`, `F1 62.5%`)** וב־`±5` **`6/1/3` (`Precision 85.7%`, `Recall 66.7%`, `F1 75.0%`)**, לעומת `legacy` שנותר ב־`4/1/5` (`F1 57.1%`) בשני הטווחים — אימות הכללה ישיר להחלטת `ADR-027`. `Kalman` ו־`Recovery` ירדו ב־`NMS` ל־`4/1/5` ו־`3/4/6`.
  - **פגיעות קיר (`Wall Impulse Raw` מול `7` אמת):** **`4/0/3` (`Precision 100.0%`, `0 FP`, `Recall 57.1%`, `F1 72.7%`)** בטווחים `±1`, `±3` ו־`±5` (שגיאת תזמון `0` עד `1` פריים; כל `3` ההחמצות `11, 262, 344` הן היעדרויות כדור מוחלטות ב־`RF-DETR` בטווח `±3`). על כל `6` הסשנים יחד: **`41/41 TP, 0 FP` (`Precision 100.0%` מוחלט)**.
  - **זיווג אוטומטי (`Pairing NMS` עם `handedness="left"`):** `4` זוגות אוטומטיים עם **`0` לא־משויכות בקיר ו־`0` חסימות רצפה**: ב־`±3` **`3/1/4` (`P 75.0%, R 42.9%, F1 54.5%`)**, וב־`±5` **`4/0/3` (`Precision 100.0%, Recall 57.1%, F1 72.7%`)**, עם שגיאת מהירות `-0.00` עד `+1.20 km/h` בהתאמות `±3` (ו־`-3.03 km/h` ב־`71->75`).
  - **סיווג `Forehand / Backhand` וציון אמינות (`quality_score`):** כל **`4/4` הזוגות המותאמים (`30, 71, 111, 160`) + המגע הלא־משויך `328` (`5/5 = 100.0%` מהמסווגים)** סווגו נכון כ־`forehand` מול ה־GT (`offset = -1.07` עד `-7.46`), בעוד `206` נמנע בצדק כ־`unknown` עקב `missing_pose` (`quality_score = 0.320` מול `0.726–0.874` בחבטות עם Pose מדוד).
- **מגבלות ידועות להמשך:**
  1. `Recall` הקיר (`57.1%`) והמגע (`55.6%–66.7%`) מוגבל עדיין ע"י כיסוי זיהוי הכדור של `RF-DETR` בפריימים מהירים.
  2. כפי שגם נראה בניסוי המוקדם כאשר הוזנה `handedness` שגויה (`right`), שגיאת משתמש בהזנת היד החזקה הופכת `100%` מהסיווגים — ולכן שכבת המוצר מחייבת בחירת `handedness` ברורה (ורצוי בדיקת שפיות/היסטוריית פרופיל), לצד מדיניות ברורה של מגבלות 2D לפני הצגת המלצות `Coaching`.
- **החלטה:** הפייפליין הקפוא עבר בהצלחה את מבחן הגמר החד־פעמי ב־`session05` עם **`100.0% Precision` בפגיעות קיר, `100.0% Precision` בזיווג `±5` ו־`100.0%` דיוק בסיווג `Forehand/Backhand`** (וללא שום כוונון על תוצאות ה־Test). מוכן לשלב שילוב וליטוש מוצרי ב־`Coaching` עם גבולות אמינות והצגת מדדים בטוחה בלבד.

## ADR-027 — נעילת `Contact NMS` כברירת המחדל בגלאי המגעים לפני `Final Test`

**תאריך:** 2026-11-18. בהמשך להשוואת הטרייד־אוף ב־`ADR-026` בין `legacy` (שרשור טרנזיטיבי, שמרן ב־`Precision`) לבין `nms` (דיכוי פסגות בטווח `±25` פריימים ללא שרשור חבטות סמוכות, עדיפות ל־`Recall` ול־`F1`), התקבלה החלטת מוצר מפורשת של מיכל **לקבוע את `nms` כברירת המחדל** במערכת:

- **עדכון בקוד (`src/tennis_ai_coach/events/contact.py`, `scripts/experiment_contacts.py`):** שונתה ברירת המחדל ב־`ContactConfig` וב־CLI של `experiment_contacts.py` ל־`suppression="nms"`. התצורה ההיסטורית `"legacy"` נותרת נתמכת במפורש לצורך שחזור ריצות קודמות.
- **נימוק מוצרי–הנדסי:** בראלי קיר מהיר (`session03`, `session04`, `session06`) שרשור טרנזיטיבי בולע מכות סמוכות; מעבר ל־`nms` העלה את ה־`F1` במגעים ב־Train (`61.3% -> 63.6%`), שיפר את `session04` בזיווג מ־`5/9` ל־`6/9` (`F1 75.0%`), והעלה את ה־`F1` בזיווג הכללי הן ב־Train (`57.1% -> 57.7%`) והן ב־Validation (`43.8% -> 45.7%` ב־`±3`, ו־`50.0% -> 51.4%` ב־`±5`), מול ירידת `Precision` מתועדת (`83.3%` Train, `72.7%–81.8%` Validation).
- **הצעד הבא (`session05` — Final Test):** הסרטון `session05` עדיין סגור ונדרשים עבורו לפני ההרצה החד־פעמית כיול קיר (`calibrate_wall.py session05 --allow-test`) והגדרת היד החזקה (`handedness`).

## ADR-026 — חלופת `Contact NMS`, הפעלת `Pose` בכל 5 הסשנים, וסיווג יד חזקה (`handedness`) + `pose_quality`

**תאריך:** 2026-11-18. בעקבות ניתוח הכשלים של ה־`Recall` ב־Validation (10 החמצות ב־`03`, 3 ב־`04`, שבהן `7/13` מועמדים אמיתיים נבלעו ע"י שרשור טרנזיטיבי של `25` פריימים עד טווח של `86–101` פריימים) והשוואה לארכיון הישן (`src/events/stroke_detector.py`, `src/pipeline.py`, `src/api/schemas.py`), בוצעו:

1. **מימוש `suppression="nms"` ב־`src/tennis_ai_coach/events/contact.py` (במקביל ל־`"legacy"`):** מניעת שרשור טרנזיטיבי תוך שמירת `"legacy"` כברירת מחדל. נמדד ב־`contact-nms-v1` + `pairing-nms-v1` מול Baseline על Train (`01 r3, 02, 06`) ועל Validation (`03, 04`):
   - ב־**Train**: שיפר מגעים מ־`19/37` ל־`21/37` (`F1 61.3% -> 63.6%`) וזיווג מ־`14/34` ל־`15/34` (`F1 57.1% -> 57.7%`), תוך ירידת Precision מ־`93.3%` ל־`83.3%` (`+2 FP` ב־`06`).
   - ב־**Validation**: ב־`04` שיפר זיווג מ־`5/9` ל־`6/9` (`F1 71.4% -> 75.0%`), ובסה"כ Validation העלה `F1` בזיווג מ־`43.8%` ל־`45.7%` ב־`±3` (ומ־`50.0%` ל־`51.4%` ב־`±5`), מול ירידת Precision מ־`87.5%` ל־`72.7%` ב־`±3` (ומ־`100.0%` ל־`81.8%` ב־`±5`). `legacy` נותר ברירת המחדל ל־`Precision` גבוה, ו־`nms` זמין כחלופה מתועדת.
2. **אימות `Pose`, `handedness`, ו־`pose_quality` על כל 5 הסשנים (`01, 02, 06, 03, 04`):**
   - הופק `MediaPipe Pose` גם לסשנים `02` (`88.27%` על שחקן) ו־`06` (`93.13%` על שחקן), והוסף שדה `"pose_quality"` (`measured` / `missing`, `image_2d`, `0.65`) ורישום `"handedness"` במניפסט של `experiment_pairing.py`.
   - אומת ש־`session01, 02` הן ביד **ימין (`right`)** ו־`session03, 04, 06` ביד **שמאל (`left`)** — השימוש ב־`handedness` המתאים פתר 100% משגיאת ההיפוך בסיווג `Forehand/Backhand` ב־`03` (`3/3` תואם GT) וב־`04` (`5/5` המסווגים תואמים GT; ה־6 נמנע ב־`unknown`) וייצר `quality_score` מלא לפי משקולות `45/35/20` ו־`65/35`. ראיות: `reports/process/stages/18-contact-nms-and-pose-handedness/results.json`.
- **החלטה:** שמירת `handedness` כקלט מחויב ברמת סשן/משתמשת בעת העלאת וידאו; בחירה שקופה לפני `Final Test (session05)` האם לנעול את `legacy` (`Precision 87.5%–100%`) או `nms` (`F1` משופר עם יותר `FP`).

## ADR-025 — אימות קפוא חד־פעמי על Validation (`session03`, `session04`)

**תאריך:** 2026-11-18. לאחר נעילת שכבות המעקב (`TrackerConfig`), המגעים (`ContactConfig`), פגיעות הקיר (`WallImpulseConfig`) והזיווג האוטומטי (`PairingConfig`), נוספה אופציית `--allow-validation` קשיחה ב־`scripts/experiment_{contacts,wall_impacts,pairing}.py` (ברירת מחדל `False`, שומרת חסימה מלאה על `test`). הפייפליין הורץ **חד־פעמית וללא שום שינוי פרמטרים** על שני סשני ה־Validation: `session03` (682 פריימים, 15 זוגות ודאיים) ו־`session04` (510 פריימים, 9 זוגות ודאיים).

- **תוצאות קפואות ב־±3 פריימים (`reports/process/stages/17-validation/results.json`):**
  - **מגעים (`contact-baseline-v1`):** ב־`Raw` נמצאו `11 / 24 TP, 4 FP, 13 FN` (`Precision 73.3%`, `Recall 45.8%`, `F1 56.4%` — פירוט: `5/15` ב־`03`, `6/9` ב־`04`), לעומת `Kalman` (`3/24 TP, 10 FP`) ו־`Recovery` (`9/24 TP, 6 FP`).
  - **פגיעות קיר (`wall-impulse-v1`):** ב־`Raw` נמצאו **`15 / 24 TP, 0 FP, 9 FN` (`Precision 100.0%`, `Recall 62.5%`, `F1 76.9%` — פירוט: `8/15` ב־`03`, `7/9` ב־`04`)**, לעומת `Kalman` ו־`Recovery` (`12/24 TP, 0 FP`). שני ה־`FN` ב־`04` (`127, 166`) נדחו ל־`floor_rejections` (`[126, 166]`) בשל סף הגובה `v <= 0.85`.
  - **זיווג אוטומטי (`pairing-v1`):** ב־`Raw` נוצרו `8` זוגות עם **`7 / 24 TP, 1 FP, 17 FN` (`Precision 87.5%`, `Recall 29.2%`)** ב־±3 (`2/15` ב־`03`, `5/9` ב־`04`), ו־**`8 / 24 TP, 0 FP` (`Precision 100.0%`, `Recall 33.3%`)** ב־±5 (הזוג הנוסף `441->458` ב־`03` תואם ל־`shot_0012` `445->458`). `Kalman` ירד ל־`1/24` ו־`Recovery` ל־`5/24`. שגיאות המהירות ב־`7` ההתאמות נעות בין `0.00` ל־`-2.57 km/h`.
- **החלטה:**
  1. הכלל `Wall Impulse` (`detect_wall_impulses`) והזיווג האוטומטי (`pair_contacts_and_impacts`) מאומתים על סרטונים בלתי־תלויים ככלים שמרניים עם Precision גבוה מאוד (`100%` בקיר, `87.5%–100%` בזיווג) על בסיס `RF-DETR (Raw)`.
  2. `Kalman` ו־`Recovery` מאבדים זיהויי מגע מהירים גם ב־Validation ולכן אינם מופעלים מעל `Raw` עבור שכבת האירועים.
  3. ללא אישור מפורש, **לא מבצעים כוונון פרמטרים על תוצאות Validation** ו**לא מריצים עדיין את `session05` (`Final Test`)** עד להחלטה אם ממשיכים למבחן סופי כבסיס קפוא (`High-Precision / Moderate-Recall`) או שמסכמים את ההגבלה של זיהוי המגע (`Recall 45.8%`).

## ADR-024 — מימוש שכבת האנליטיקה (`analytics/pairing.py`) והרצת השיוך האוטומטי על Train (`pairing-v1`)

**תאריך:** 2026-11-18. בהתבסס על החוזה המתודולוגי הקפוא (חלון `[max(4, floor(0.20*FPS)), floor(1.50*FPS)]`, מגע פנוי אחרון, דחיית זוג אם תועדה קפיצת רצפה ביניהם, שמירה מפורשת של אירועים לא־משויכים, אומדן מהירות `< 250 km/h` רק בתוך הקיר המכויל, סיווג צד חבטה מנורמל כתפיים עם `abstain` ב־`|dx| < 0.15` או `visibility < 0.65`, וציון אמינות משוקלל), מומשה החבילה `src/tennis_ai_coach/analytics/pairing.py` ונבדקה ב־9 בדיקות יחידה חדשות (`test_analytics_pairing.py`, `test_pairing_experiment.py`).

- **תוצאות קפואות על Train (`artifacts/runs/analytics/session0{1,2,6}/pairing-v1/`, פלט מסכם ב־`reports/process/stages/16-event-pairing/results.json`):** מול `34` זוגות אמת ודאיים (`session01 r3`: `4`, `session02`: `6`, `session06`: `24`):
  - `RF-DETR (Raw)`: הפיק `15` זוגות עם **`14 / 15 TP, 1 FP, 20 FN` בטווח ±3 פריימים (Precision `93.3%`, Recall `41.2%`)**; המקרה היחיד מחוץ לטווח (`317->336` ב־`06`) הוא `shot_0009` שבו המגע המוקדם זז `8-` פריימים כתוצאה מקיבוץ המגעים, בעוד פגיעת הקיר מדויקת ל־`0` פריימים. כל `10` המגעים ו־`7` פגיעות הקיר הלא־משויכים נשמרו בנפרד. ב־`9` זוגות בעלי התאמת פריימים מדויקת שגיאת ה־`Estimated Speed` הייתה `0.00 km/h`, וב־`session01` (עם Pose) סווגו שני הזוגות כ־`forehand` (ציונים `0.705`, `0.817`).
  - `Kalman`: `9 / 34 TP, 2 FP` (`81.8%` Precision); `Recovery`: `11 / 34 TP, 2 FP` (`84.6%` Precision).
- **החלטה:** כל פרמטרי הזיווג, הספים וחישובי האנליטיקה נעולים. הצעד הבא הוא הרצה חד־פעמית על סט **Validation (`session03`, `session04`)** מבלי לשנות פרמטרים, ולעולם לא לגעת ב־`session05` (Final Test) לפני נעילת ה־Validation.

## ADR-023 — כלל בלימת הכבידה והפרדה אמפירית בין קיר, רצפה, מחבט והכנה (`Wall Impulse`)

**תאריך:** 2026-11-17. לאחר כישלון כללי ההיפוך האנכי (`Vertical`) וקוסינוס הזווית (`Cosine`), נחקרו כל 34 פגיעות הקיר הוודאיות בשלושת סשני האימון (`session01 r3`: `4`, `session02`: `6` + `2 not_visible`, `session06`: `24`) מול פגיעת הרצפה `613`, מגעי מחבט ואירועי הכנה. נמצא שמופיע בצילום הפורטרט הכדור ממשיך לרדת מטה גם אחרי הפגיעה (`vy > 0`), אך מבצע **בלימת כבידה (`Δvy <= -4.0 px/frame`)** בחלון הדוק של `±2` פריימים.

ארבעת סוגי האירועים הופרדו אמפירית ללא תלות בפלט חלקי של גלאי המגעים:
1. **פגיעת קיר:** `Δvy <= -4.0 px/fr`, `0 <= u <= 1`, `0 <= v <= 0.85`, חציון `min(w, h)` על `[k-2..k+2]` עד `45 px` (מתעלם ממריחת blur חד־פריימית של `52–63px` ב־`06`), ו־`s2 <= 2.3 * s1` + `s2 < 40 px/fr`.
2. **פגיעת רצפה (כולל `613`):** מרוכזת ב־`v >= 0.88` ונדחית במלואה תחת `v <= 0.85` לתוך `floor_rejections` (`0` שגיאות רצפה ב־Train, במחיר ידוע של 2 החמצות על תפר הרצפה `121, 429` ב־`06`).
3. **מגע מחבט:** מאיץ את הכדור פי `2.78–21.3` (`s2 = 40.4–74.5 px/fr`) ונדחה פיזיקלית ע"י סף המהירות היוצאת.
4. **כדרור והכנה ליד השחקנית:** בעל חציון קוטר של `52–62 px > 45 px` ונדחה במלואו.

- **תוצאות קפואות על Train (`artifacts/runs/events/session0{1,2,6}/wall-impulse-v1/`):** `RF-DETR (Raw)` השיג **`22 / 34 TP, 0 FP, 12 FN` (Precision `100%`, Recall `64.7%`)** — לעומת `Kalman` (`19/34 TP, 0 FP`, Recall `55.9%`) ו־`Recovery` (`19/34 TP, 1 FP`, Precision `95.0%`), מפני שהחלקת קלמן מקהה את דחף המהירות המקומי. ממצא זה הוצג בחלק 8 בדוח (`#wall-impulse-details`). הצעד הבא: בדיקת אימות חד־פעמית על Validation (`03, 04`) ללא כוונון פרמטרים, לפני בניית הזיווג האוטומטי.

## ADR-022 — הערכת דיוק מיקום הכדור ב־Session06 (142 תיוגים ידניים)

**תאריך:** 2026-11-17. הושלם תיוג מרכזי הכדור במדגם הקפוא של `Session06` (`data/annotations/session06.ball_centers.v1.json`, במצב `annotated_pending_second_review`): 142 פריימים — 117 נראים, 21 ללא כדור ו־4 לא ברורים. בהערכת `evaluate_ball_centers.py` וניסוי `--recovery` הקפוא (`artifacts/runs/tracking/session06/recovery-v1/`):
- במדגם האחיד המשותף לכל 3 השיטות (20 פריימים נראים; בפריים 510 `Raw` החמיץ וקלמן/Recovery חזו בסטייה של `134.88px`): RF-DETR ישיר `4.84px`, קלמן מקורי `91.72px`, קלמן עם Recovery `21.05px`. על כל 21 הפריימים הנראים בשכבה: קלמן מקורי `93.78px` (חציון `22.23px`, מקסימום `861.26px`) וקלמן עם Recovery `26.47px` (חציון `20.05px`).
- במקרי אי־שיוך (86 פריימים משותפים): RF-DETR ישיר `5.54px`, קלמן מקורי `517.83px`, קלמן עם Recovery `63.24px` (חציון `6.89px`). זמינות הפלט עלתה מ־86/99 ל־99/99 (ממוצע `56.12px`, חציון `7.13px` על כל 99 הפריימים, לעומת `5.34px` ב־Raw).
- **החלטה:** בכל שלושת סשני האימון (01, 02, 06) `Recovery` מצמצם בחדות כשלי חיזוי ומגדיל זמינות, אך הזיהוי הישיר של RF-DETR נותר מדויק יותר מיקומית (`~5px`). לכן `Recovery` נשאר ניסויי וכבוי כברירת מחדל. כעת משהושלם תיוג מרכזי הכדור ב־train, השלב הבא בתוכנית הוא תכנון ובדיקת גלאי פגיעות בקיר (`Wall Impact` מול `Floor Impact`). ראיות: `reports/process/stages/10-kalman-baseline/session06_recovery.json`.

## ADR-021 — הערכת דיוק מיקום הכדור ב־Session02 (79 תיוגים ידניים)

**תאריך:** 2026-11-17. הושלם תיוג מרכזי הכדור של המדגם הקפוא ב־`data/annotations/session02.ball_centers.v1.json` (`review_status: annotated_pending_second_review`): 79 פריימים — 51 נראים, 27 ללא כדור ו־1 לא ברור. בהערכת `evaluate_ball_centers.py` וניסוי `--recovery` הקפוא (`artifacts/runs/tracking/session02/recovery-v1/`):
- במדגם האחיד (14 פריימים נראים משותפים): RF-DETR ישיר `4.72px`, קלמן מקורי `98.67px` (מושפע מסטייה של `1051.98px` בפריים חופף של תחזית בלבד), קלמן עם Recovery `27.03px`. על כל 15 הפריימים הנראים בשכבה: RF-DETR ישיר `4.69px` וקלמן עם Recovery `25.91px` (15/15 זמינים מול 14/15 בקלמן).
- במקרי אי־שיוך (31 פריימים משותפים): RF-DETR ישיר `5.14px`, קלמן מקורי `557.86px`, קלמן עם Recovery `64.55px`. זמינות הפלט עלתה מ־31/38 ל־37/38 (ממוצע `55.14px`, חציון `6.09px` על כל 37 הפריימים).
- **החלטה:** המסקנה ב־Session02 מאשררת את Session01 — Recovery מצמצם בחדות כשלי חיזוי במקרי אי־שיוך אך אינו משפר את דיוק המיקום מול הזיהוי הישיר של RF-DETR (`~5px`), ולכן נשאר ניסויי וכבוי כברירת מחדל. נותרו ביקורת תיוג שנייה ואימות דומה על מדגם `Session06` (142 פריימים). ראיות: `reports/process/stages/10-kalman-baseline/session02_recovery.json`.

## ADR-020 — הרחבת ניסוי מגעי המחבט לכל סשני האימון (01, 02, 06)

**תאריך:** 2026-11-17. הורץ ניסוי המגעים הקפוא (`scripts/experiment_contacts.py`: 120px, קיבוץ 25 פריימים, שכן עד 4 פריימים באותו מקטע, תצפיות בלבד) על `session02` ו־`session06`. בטווח ±3 פריימים: ב־Session02 נמצאו 5/8 מגעים בכל החלופות (Precision 62.5% ב־Raw לעומת 71.4% בקלמן וב־Recovery). ב־Session06 (24 מגעים מתויגים) הזיהוי הישיר מצא 11/24 (Precision 91.7%, Recall 45.8%), קלמן מצא 7/24 (Precision 77.8%, Recall 29.2%), ו־Recovery מצא 9/24 (Precision 81.8%, Recall 37.5%). הממצא מראה שסינון קלמן עלול לדחות תצפיות כדור בזמן חבטה מהירה ולהוריד את כיסוי המגעים, בעוד Recovery מחזיר חלק מההתאמות שאבדו בקלמן. הקיבוץ הטרנזיטיבי נשאר, ו־Recovery נשאר כבוי כברירת מחדל. ראיות: `artifacts/runs/events/session02/contact-baseline-v1/` ו־`artifacts/runs/events/session06/contact-baseline-v1/`.

## ADR-019 — השוואת Kalman ו־Recovery ב־Session02 והכנת מדגם תיוג מרכזים

**תאריך:** 2026-11-17. ב־Session02 (1,085 פריימים, 447 זיהויים בסף 0.50) הורצו baseline ו־Recovery באותן הגדרות קפואות (שער 180px, עד 8 פריימי חיזוי, Q=0.01, R=0.5). בקלמן התקבל מיקום ב־499 פריימים (404 תצפיות משויכות ו־95 תחזיות בלבד); עם Recovery התקבל מיקום ב־513 פריימים (435 תצפיות משויכות ו־78 תחזיות בלבד, כולל 10 אתחולי Recovery). בכך הושלמה השוואת זמינות המעקב בכל שלושת סשני האימון (01, 02, 06). הוכן מדגם קפוא לתיוג ידני ב־`data/annotations/session02.ball_centers.v1.json` (79 פריימים: 38 אחידים ו־43 מקרי אי־שיוך) לבדיקת דיוק המיקום. Recovery נשאר ניסויי וכבוי כברירת מחדל.

## ADR-018 — הושלם כיסוי זיהוי רציף ב־Session04

**תאריך:** 2026-11-17. פלט `session-8a4e764f294a` הורד ועובד בסף המקומי הקבוע 0.50: ‏398/510 פריימים עם כדור (78.04%), פער מרבי 34 פריימים / 1.134 שניות, פריים אחד עם כמה כדורים מדווחים. קובצי המקור, hashes, סרטון וסיכום ב־`artifacts/roboflow/session04_ball_coverage/conf50/`. כל ששת הסשנים הפעילים כוללים כעת פלט זיהוי רציף. התוצאות הן כיסוי פלט; לא נמדד Recall או דיוק מיקום ב־Session04. אין שינוי ספים, ואין עדיין בדיקת מעקב או אירועים בו. הבא: השלמת השוואת קלמן/Recovery ב־Session02. הגדרות הענן הסופיות והזמנים לא נמסרו ונשמרו בהתאם במניפסט.

## ADR-017 — כיסוי זיהוי כדור ב־Session03

**תאריך:** 2026-11-17. הושלם עיבוד פלט Batch Job ‏`session-463124725948` בסף המקומי הקבוע 0.50: 409/682 פריימים עם כדור (59.97%), פער מרבי 55 פריימים / 1.835 שניות. בחמישה פריימים דווחו כמה כדורים. אלה מדדי כיסוי פלט ואינם Recall או מדידת דיוק מרכזים. נשמרו CSV, ארכיון, מניפסט hashes, סיכום ו־MP4 ב־`artifacts/roboflow/session03_ball_coverage/conf50/`. סשן Validation זה אינו משמש לשינוי ספים בהרצה זו. בדיקות מעקב ואירועים נשארות פתוחות; הבא הוא Session04 זיהוי כדור. זמני סיום ומשך הענן לא נמסרו ולכן לא הושלמו במניפסט.

## ADR-016 — הרחבת כיסוי והשוואת Kalman ו־Recovery ב־Session06

**תאריך:** 2026-11-16

תוצאות זיהוי רציפות זמינות ב־sessions 01, 02, 05, 06; Session03 ואז Session04 הם הבאים להשלמה. ב־Session06 זוהה כדור ב־668/1246 פריימים בסף 0.50. באותן הגדרות קלמן: baseline סיפק 566 תצפיות ו־191 תחזיות בלבד; Recovery סיפק 648 תצפיות ו־147 תחזיות בלבד, עם 17 אתחולים. זמינות המיקום היא 757 מול 795 פריימים.

החלטה: לשמור את שתי הרצות המעקב להשוואה ולתיוג מרכזי כדור. ההגדלה בזמינות אינה מכריעה דיוק מיקום; Recovery נשאר ניסויי וכבוי כברירת מחדל. בדיקות מגע וקיר בסשן זה עדיין פתוחות. Session05 אינו משמש לכיוון הגדרות. ראיות: `artifacts/runs/tracking/session06/kalman-baseline-v1/` ו־`kalman-recovery-v1/`; מצב ותוכנית מלאים ב־[PROJECT_STATUS.md](PROJECT_STATUS.md).

## ADR-015 — הכרעת פגיעת רצפה וגרסת תיוג r3

**תאריך:** 2026-11-15  
**סטטוס:** הכרעה נקודתית של מיכל; ביקורת מלאה עדיין פתוחה

לאחר צפייה בקטע, מיכל הבהירה שיש מגע במחבט ולאחריו פגיעת רצפה ללא
פגיעת קיר. אירוע הקיר שיוחס ל־613 הוסר מגרסת נתונים r3; המגע ב־597
וכל יתר האירועים נשמרו. אין תזמון חדש לפגיעת הרצפה ואין דריסה של v2.
אותם חיזויים מ־12 החלופות הוערכו מול ארבע פגיעות קיר: קוסינוס 0/4 בכל
החלופות; כלל אנכי 0/4 בזיהוי הישיר ו־1/4 בקלמן בטווח ±3. שני הכללים
אינם מתקבלים. אין זיווג מגע–קיר או מהירות לקיר עבור המגע האחרון.
ראיות וגרסאות: [FLOOR_ADJUDICATION.md](FLOOR_ADJUDICATION.md).

## ADR-014 — קוסינוס אינו מאשר זיהוי פגיעות קיר

**תאריך:** 2026-11-15  
**סטטוס:** הניסוי הושלם; לא התקבל, הכרעת תיוג 613 פתוחה

שש רשימות המועמדים והאירועים מהכלל האנכי שוחזרו בדיוק. הוחלף מבחן הכיוון
בקוסינוס עד 0.55, וקטורים באורך 4px לפחות וחוזק זוויתי באותם משקלי ציון.
יתר הכללים נשמרו. בטווח ±3 התקבלה בכל החלופות התאמה אחת, ב־613 בלבד.
השוליים הוסיפו אירועים ללא התאמה. אין שינוי ספים, מכנה, תיוגים או ברירות מחדל.
מיכל ביקשה צפייה ברצף כדי להכריע קיר מול רצפה ב־613; הוכן קטע איטי.
התאמה לטיוטה אינה אישור לפגיעה פיזית. קודם הכרעת תיוג וסקירת כשלים,
ואחריהן תכנית נפרדת. [ראיות ותוצאות](WALL_COSINE_EXPERIMENT.md).

## ADR-013 — כלל ההיפוך האנכי אינו מתקבל כגלאי קיר

**תאריך:** 2026-11-15  
**סטטוס:** ניסוי הושלם; ללא קידום או שינוי ספים

נבדקו מראש 3 מקורות מיקום × אזור קיר מדויק/שוליים של 15%, עם תצפיות בלבד
ובאותו מקטע. בטווח ±3 פריימים: זיהוי ישיר 0/5 פגיעות; קלמן ו־Recovery ‏1/5.
בטווח ±1 אין התאמות; בטווח ±5 התאמה אחת בכל החלופות. הרחבת ROI לא שינתה
את האירועים. כל חמש הפגיעות נשארו במכנה, כולל 415 מחוץ לכיול.
כיוון אנכי קשיח אינו מתאים לכל המקרים. הכלל נשמר כניסוי ולא יוצר זיווגים או
מהירות. השלב הבא הוא סקירת רצפים ותכנית נפרדת לכיוון תנועה ללא הנחת עלייה
לפני פגיעה וירידה אחריה. ראיות ותכנית: [WALL_IMPACT.md](WALL_IMPACT.md).

## ADR-012 — סקירת שגיאות לפני שינוי כללי המגע

**תאריך:** 2026-11-15  
**סטטוס:** אבחון הושלם; הגדרת מגע וסקירה אנושית שנייה פתוחות

הבהרת מיכל לאחר הצגת ארבעת הפריימים: מבין 320, 472, 493 ו־509 רק 509
שייך לזוג חבטה–פגיעה בקיר. זו הבהרת שייכות לזיווג, ואינה שינוי בהגדרת מגע
פיזי או אישור מלא של התיוגים. תוצאות הניסוי הקפוא נשארות ללא שינוי.

ב־401 וב־554 חסרים זיהויי כדור/מחבט הדרושים למועמד קרבה. ב־320 וב־472
נראות פעולות הכנה; אין לקבוע שהן מגעי שווא בלי לבדוק את הגדרת התיוג.
בקלמן, מועמד 472 נוצר ומוסר רק בעקבות הקיבוץ עם 493 ו־509. אין להסיק
שהמסנן הבחין בין פעולות הכנה לחבטות. לא שונו ספים, תיוגים או מדדי הניסוי.
השלב הטכני הבא הוא ניסוי שינוי כיוון ליד הקיר, ללא אישור מגע מתחזית בלבד.
ראיות, גיבובים ותמונות מקור: [CONTACT_ERROR_REVIEW.md](CONTACT_ERROR_REVIEW.md).

## ADR-011 — ניסוי מגעי מחבט לפני היפוך תנועה

**תאריך:** 2026-11-15  
**סטטוס:** מימוש ניסיוני; אין שינוי ברירות מחדל

נבדקו זיהוי ישיר, קלמן וקלמן עם התאוששות באותם ספים: קרבת מרכזים של 120
פיקסלים, קיבוץ טרנזיטיבי של 25 פריימים ופער מרבי של 4 פריימים לשכני מינימום
מקומי באותו מקטע. תחזית ללא זיהוי כדור אינה יוצרת מגע. זו הגבלה שמרנית.
לא שולבו מדדי תנוחת גוף ולא כוונו ספים אחרי התוצאה.

בכל החלופות נמצאו 3 מתוך 5 המגעים המתויגים בסרטון האימון. בזיהוי הישיר היו
2 אירועים ללא התאמה, ובכל גרסת קלמן 1. ההתאוששות לא שינתה את תוצאת האירועים
לאחר הקיבוץ. נמצאה קבוצה באורך 37 פריימים עקב שרשור של פערים קטנים מ־25.
לכן אין לייחס את צמצום האירועים ללא התאמה רק לשיפור המעקב.

התיוגים עדיין טיוטה וללא סוקר שני. נשמרו תוצאות בטווחי התאמה של 1, 3 ו־5
פריימים, מזהי גיבוב והגדרות מוקפאות. סרטוני האימות והבדיקה לא שימשו בניסוי.
השלב הבא הוא סקירת ההחמצות ואירועי היתר, ואחריה זיהוי פגיעות בקיר.
הפירוט ב־[CONTACT_EVENTS.md](CONTACT_EVENTS.md).

## ADR-010 — תוצאת מדגם המשך ללא שינוי פרמטרים

**תאריך:** 2026-11-15
**סטטוס:** לא הוכח יתרון מיקום על הזיהוי הישיר; אין שינוי ברירות מחדל

21 פריימים נוספים מאותו סרטון תויגו ללא חפיפה למדגם הקודם. בתשעת הפריימים
עם כדור נראה: זיהוי ישיר 5.73px, קלמן מקורי 20.85px וקלמן עם התאוששות
21.04px שגיאה ממוצעת. בכל התשעה היה זיהוי ישיר, ולכן המדגם אינו מאמת היטב
השלמת חסרים. זו בדיקת המשך על סרטון train קיים; תיוגי שני המדגמים ממתינים
לביקורת נוספת. ראו `reports/process/stages/10-kalman-baseline/fresh_sample.json`.

## ADR-009 — בדיקת Recovery בלבד בפרויקט הנוכחי

**סטטוס:** מומש כאפשרות כבויה כברירת מחדל; תוצאות מעורבות על train

נוסף מנגנון התאוששות לאחר שני זיהויים חזקים ועקביים בפריימים עוקבים.
סף הזיהוי נשאר 0.50 ושאר פרמטרי baseline נשמרו. על 22 פריימי
כשל משותפים השגיאה ירדה מ־595.43 ל־47.51px; על 8 פריימים אחידים עלתה
מ־21.40 ל־25.24px. ארבעה אירועי recovered נרשמו בווידאו בן 660 פריימים.
Recovery אינו מופעל אוטומטית ואינו הוכחה לשיפור כולל. ראיות ומכנים ב־
`reports/process/stages/10-kalman-baseline/recovery.json`.

## ADR-008 — ablation של Kalman על train לפני Recovery

**סטטוס:** מועמד ניסויי בלבד; ללא שינוי ברירות מחדל

שש חלופות שינו בנפרד gate, רעש תהליך או max_missing. שילוב המשך שנבחר לאחר
הניסוי (Q=100I, ‏gate=360px, ‏max_missing=0) הוריד את שגיאת המיקום ל־6.34px
על 8 פריימים אחידים ול־4.51px על 26 מקרי אי־שיוך. Raw הוא 6.33px ו־4.50px.
לכן אין טענת יתרון על Raw או השלמת חסרים. הניסוי משתמש באותם תיוגי train
ששימשו לאבחון; נדרשים קטעים נוספים וביקורת תיוג שנייה לפני קבלה.
ראיות: `reports/process/stages/10-kalman-baseline/ablation.json`.

## ADR-007 — סגירת מימוש Pose ומדידת זמינות מותנית ב־player

**תאריך:** 2026-11-14
**סטטוס:** התקבל למימוש ולכיסוי train; איכות landmarks עדיין פתוחה

על session01 עובדו 660 פריימים: Pose נמצא ב־405 (61.36%). ב־448 פריימים זוהה
player ברף הקפוא 0.50; Pose נמצא ב־404 מהם (90.18%). נשמרו 44 חסרים, פריים אחד
עם Pose ללא player ו־211 ללא שניהם. זהו מדד זמינות בין מודלים על train.

הראיות, hashes, הניתוח וההחלטה נשמרו ב־`reports/process/stages/09-mediapipe-pose/`.
Roboflow Batch Processing הושלם תחת job `s01-pose-20261114`; ‏Hosted Video Inference
הישן פרש. אין API key נפרד למודל: ההרשאה נעשית במפתח החשבון/Workspace.

אפשר להתקדם ל־Kalman על train; שימוש ב־Pose ב־contact/coaching דורש אימות איכות
landmarks וניסוי ablation. לא נבחרו ספים באמצעות session05.

## ADR-001 — התחלה מפרויקט נקי

**תאריך:** 2026-11-10  
**סטטוס:** התקבל

הפרויקט נבנה כפרויקט חדש. רכיב נכנס אליו רק לאחר שמבינים את תפקידו, בודקים אותו וכותבים לו חוזה ובדיקות.

## ADR-002 — חלוקה לפי session

**תאריך:** 2026-11-10  
**סטטוס:** התקבל

Train:‏ 01, 02, 06. Validation:‏ 03, 04. Final test:‏ 05. Session 07 נשאר בחוץ. חלוקה לפי פריימים נדחתה בגלל leakage טמפורלי וחזותי.

## ADR-003 — Roboflow כ־baseline,‏ YOLO כניסוי המשך

**תאריך:** 2026-11-10  
**סטטוס:** התקבל

Roboflow היא פלטפורמה, לא ארכיטקטורת מודל. בתחילת הפרויקט נשתמש במודל שינוהל ויוגש דרכה, משום שכבר קיימים dataset מתויג, versioning ואינטגרציה דרך `inference_sdk`. כך נוכל להעמיד baseline בלי לשנות בו־זמנית את המודל, ה־runtime ותהליך האימון.

הבחירה אינה הוכחה ש־Roboflow או RF-DETR טובים מ־YOLO. YOLO ייבחן בהמשך עבור live או near-real-time על אותם labels, splits, רזולוציה וחומרה. ההשוואה תכלול:

- mAP ו־Precision/Recall לפי class.
- contact ו־wall metrics מקצה לקצה.
- FPS ו־latency ‏p50/p95.
- זיכרון, עבודה offline ועלות inference.

החלפת detector תתקבל רק אם השיפור נשמר גם במדדי האירועים, לא רק ב־mAP של תמונות.

## ADR-004 — session04 כ־test פנימי ו־session05 כ־test חיצוני

**תאריך:** 2026-11-12  
**סטטוס:** התקבל

גרסת dataset ראשונה נבנתה עם 111 תמונות train, ‏76 validation וללא test. אימון RF-DETR ב־Roboflow דורש לפחות שתי תמונות test, ולכן כל 38 התמונות של `session04` הועברו יחד מ־validation ל־test ונוצרה `tennis-session-split-v2`. לא בוצע rebalance אקראי כדי למנוע leakage בין פריימים סמוכים.

החלוקה הסופית ב־Roboflow היא 111 train (`session01`, `session02`, `session06`), ‏38 validation (`session03`) ו־38 test פנימי (`session04`). ‏`session05` נשאר מחוץ ל־Roboflow בזמן האימון ושימש בדיקה חיצונית רק לאחר הקפאת המודל. `session07` נשאר excluded.

## ADR-005 — קבלת RF-DETR Small כ־baseline והמשך ל־MediaPipe Pose ול־Kalman

**תאריך:** 2026-11-12  
**סטטוס:** התקבל

`tennis-ai-coach-detector-2-rfdetr-small-t1` אומן עם Objects365 pretrained weights, קלט 512×512, ‏Auto-Orient ו־Horizontal Flip של 50%. ב־test הפנימי התקבלו mAP@50 ‏97.7%, Precision ‏100%, Recall ‏94.9%, ‏F1 ‏97.3% ו־median Cloud API latency של 8.9 ms.

בבדיקה החיצונית `session05` עובד ברף confidence ‏0.50. כל 569 הפריימים התקבלו, נוצר overlay ונערכה בדיקה חזותית מלאה. ה־CSV כולל זיהוי כדור ב־278 פריימים (48.9% frame coverage), אך ערך זה אינו recall משום שאין ל־session05 תיבות Ground Truth לזיהוי עצמים.

המודל מתקבל כ־baseline. בהתאם לפייפליין המקורי, השלב הבא הוא MediaPipe Pose לחילוץ landmarks, visibility וזוויות גוף; לאחריו נבנה Kalman Ball Tracker שישלים gaps קצרים ויחליק jitter, אך לא ימשיך מסלול דרך gaps ארוכים שבהם הכדור או השחקן מחוץ לפריים. אפשר לבנות baseline של Kalman במקביל, אך שילוב Pose בהחלטות contact ייעשה רק לאחר בדיקת איכות עצמאית של ה־landmarks. השוואת YOLO או TrackNet תתבצע רק כניסוי מבוקר על אותה חלוקה.

## ADR-006 — MediaPipe Tasks במצב VIDEO וחוזה abstain מפורש

**תאריך:** 2026-11-14
**סטטוס:** התקבל

שלב ה־Pose משתמש ב־MediaPipe Pose Landmarker Full במצב `VIDEO`, עם שחקן יחיד ו־timestamp שנגזר מ־frame index ומ־FPS. הפלט נשמר בחוזה פנימי שאינו חושף טיפוסי SDK: לכל frame נשמרים 33 landmarks,‏ visibility,‏ presence, קואורדינטות מנורמלות ופיקסלים.

ששת מדדי הגוף הם מדדי 2D בלבד. מדד מוחזר כ־`null` אם נקודה דרושה חסרה, אינה סופית או בעלת visibility קטן מ־0.65. ה־overlay מצייר רק נקודות שעוברות אותו סף. coverage של Pose אינו accuracy, ולכן אותות הגוף לא ישולבו ב־contact או coaching לפני סקירת איכות עצמאית של פריימי הסתרה, יציאה מהתמונה ו־motion blur.

