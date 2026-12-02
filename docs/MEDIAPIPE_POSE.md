# MediaPipe Pose — שלב 9

> עדכון: חיבור frame-aligned בין פלט RF-DETR ל־Pose הושלם. כלי החישוב,
> הגדרות המדדים ותוצאות ההרצה מתועדים ב־[POSE_PLAYER_COVERAGE.md](POSE_PLAYER_COVERAGE.md).
> על `session01`,‏ RF-DETR זיהה player ברף הקפוא 0.50 ב־448 פריימים; Pose נמצא
> ב־404 מהם — 90.18% player-conditioned coverage. זהו מדד זמינות, לא דיוק landmarks.

## מצב נוכחי

ה־baseline ממומש ונבדק מקצה לקצה על כל 660 הפריימים של `session01`. ההרצה `20261114T132556Z` הפיקה 33 landmarks,‏ visibility ו־presence, שישה מדדי גוף, JSONL,‏ CSV ו־MP4 עם overlay. התקבל Pose ב־405 פריימים — 61.36% coverage על הווידאו המלא; זה אינו מדד דיוק.

נמצאו שבעה רצפים ללא Pose. הארוך שבהם הוא פריימים 114–295 (182 פריימים). סקירה חזותית של גבולות הרצפים הראתה שהיעלמות מתחילה כאשר השחקן נמצא כמעט כולו או כולו מחוץ לפריים. בפריימים שבהם רק חלק מהגוף נראה, ה־Pose עשוי להתקבל אך מדדים התלויים באיבר מוסתר נשארים `null`:

- ברך שמאל: 38.03% מהפריימים.
- ברך ימין: 51.36%.
- מרפק שמאל: 30.30%.
- מרפק ימין: 24.55%.
- קווי כתפיים ואגן: 61.36% כל אחד.

מדידת הכיסוי המותנה בזיהוי player הושלמה: 404/448 = 90.18%, עם 44 חסרים ו־11 רצפי חסר (הארוך 476–489). ולידציית איכות landmarks ידנית עדיין פתוחה. עד להשלמתה אין להשתמש ב־Pose כהוכחה ל־contact, לסוג חבטה או להמלצת coaching. חבילת manifest/metrics/analysis/decision נמצאת ב־`reports/process/stages/09-mediapipe-pose/`.

## חוזה הקלט והפלט

הקלט הוא אותו frame מקור שעליו רץ ה־detector, יחד עם `frame_index` ו־FPS. ה־timestamp מחושב כך:

\[
t_{ms}=\operatorname{round}\left(\frac{1000\cdot frame\_index}{FPS}\right)
\]

לכל frame נשמרים:

- `frame_index`,‏ `timestamp_ms`, רוחב וגובה המקור.
- 33 landmarks עם `x`,‏ `y`,‏ `z`,‏ `visibility`,‏ `presence` וקואורדינטות פיקסל.
- `pose_detected` מפורש גם כאשר לא נמצאה תנוחה.
- שישה מדדי 2D: ברך שמאל/ימין, מרפק שמאל/ימין, קו כתפיים וקו אגן.

מדד התלוי בנקודה חסרה, לא־סופית או בעלת `visibility < 0.65` נשמר כ־`null`. כיווני כתפיים ואגן הם זוויות במישור התמונה, לא אומדן סיבוב גוף תלת־ממדי. `visibility` הוא אות מודל ולא הסתברות מכוילת לנכונות.

## התקנה ומודל

```powershell
uv sync --extra dev --extra pose
New-Item -ItemType Directory -Force models\pose
Invoke-WebRequest `
  -Uri "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task" `
  -OutFile "models\pose\pose_landmarker_full.task"
```

ה־SHA256 של ה־bundle שנבדק הוא:

```text
5134A3AAD27A58B93DA0088D431F366DA362B44E3CCFBE3462B3827A839011B1
```

MediaPipe Tasks דורש model bundle ומצב `VIDEO` דורש timestamps עולים. היישום עוקב אחר ה־API הרשמי של [Pose Landmarker](https://ai.google.dev/edge/api/mediapipe/python/mp/tasks/vision) ומשתמש במודל מה־[sample הרשמי של Google](https://github.com/google-ai-edge/mediapipe-samples-web/blob/main/src/tasks/pose-landmarker.ts).

## הרצה

Smoke test קצר על train:

```powershell
.\.venv\Scripts\python.exe scripts\run_pose.py session01 --max-frames 120
```

הרצה מלאה:

```powershell
.\.venv\Scripts\python.exe scripts\run_pose.py session01
```

`session05` נשאר sealed כברירת מחדל ו־`session07` חסום משום שהוא excluded. אין להעביר `--allow-test` לפני הקפאת ה־baseline והקריטריונים.

כל run נשמר תחת `artifacts/runs/pose/<session>/<run_id>/`:

- `run_manifest.json` — גרסאות, hashes, הגדרות וקבצי הפלט.
- `metrics.json` — coverage של Pose ושל כל מדד; לא accuracy.
- `metrics.csv` — ששת המדדים לכל frame.
- `evidence/pose_frames.jsonl` — כל ה־landmarks וה־provenance.
- `evidence/pose_overlay.mp4` — evidence לבדיקה חזותית.

## תוכנית ולידציה

1. להריץ תחילה על `session01`,‏ `session02` ו־`session06` בלבד.
2. לסקור פריימים סביב contact ובמקרי הסתרה, יציאה מהתמונה ו־motion blur.
3. לתעד failure taxonomy: החלפת צדדים, איבר נסתר, skeleton על אדם/אובייקט שגוי, jitter ו־pose חסר.
4. להקפיא thresholds ורק אז לבדוק `session03` ו־`session04` כ־validation.
5. לשלב Pose ב־contact רק אם בדיקת ablation מוכיחה שיפור לעומת detector + tracking ללא Pose.

## פקודות אימות

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit
.\.venv\Scripts\python.exe -m ruff check src\tennis_ai_coach\pose scripts\run_pose.py tests\unit\test_pose_geometry.py tests\unit\test_pose_output.py tests\unit\test_pose_run_policy.py tests\unit\test_mediapipe_estimator.py
```
