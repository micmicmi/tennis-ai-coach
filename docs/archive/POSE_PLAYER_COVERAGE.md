# כיסוי Pose בפריימים עם זיהוי שחקן

## מטרה ומצב נוכחי

הכיסוי הגולמי של MediaPipe על `session01` הוא 405 מתוך 660 פריימים (61.36%), אבל
הוא כולל גם פריימים שבהם השחקן יצא מהתמונה. לכן נוסף כלי שמצליב לפי `frame_index`
בין `metrics.csv` של Pose לבין structured-results CSV של RF-DETR.

החישוב הושלם על `session01`. ‏Roboflow Batch Processing הפיק 660 רשומות JSONL,
אחת לכל פריים, באמצעות ה־Workflow הקפוא `aAk8KvQPYXQqRo2esQ4I`. סף ה־player נשאר
0.50, כפי שנקבע ב־baseline לפני הניתוח. `session05` לא שימש לבחירת כלל או סף חדש.

## תוצאה

- RF-DETR זיהה player ב־448 מתוך 660 פריימים (67.88%).
- Pose נמצא ב־405 מתוך 660 פריימים (61.36%).
- Pose נמצא ב־404 מתוך 448 פריימים עם player — **90.18%**.
- ב־44 פריימים זוהה player אך Pose היה חסר.
- בפריים 469 בלבד נמצא Pose ללא זיהוי player ברף 0.50.

44 הכשלים מתחלקים ל־11 רצפים; הארוך ביותר הוא פריימים 476–489 (14 פריימים).
הנתון מתאר זמינות בין מודלים ואינו מוכיח נכונות landmark או נוכחות/היעדרות אמיתית.

## חוזה היישור

- כל שורה בייצוא Roboflow מייצגת פריים אחד, וסדר השורות מומר ל־`frame_index` אפס־מבוסס.
- גם פריים ללא detections נשמר. Roboflow עשוי להחזיר בו `image.width` ו־`image.height`
  כ־`null`; המתאם שומר ממדים לא ידועים ואינו ממציא ערכים.
- `metrics.csv` של Pose חייב להכיל אינדקסים רציפים מאפס.
- מספר שורות Pose ומספר שורות detector חייב להיות זהה. אי־התאמה עוצרת את החישוב.
- ברירת המחדל מכבדת את סף הייצוא שכבר הוקפא ב־Roboflow ואינה מוסיפה סף confidence שני.

## המדדים

הפלט `player_conditioned_coverage.json` כולל:

- `player_detected_frames` — פריימים שבהם RF-DETR דיווח `player`.
- `pose_detected_when_player_detected_frames` — שני המודלים החזירו ראיה.
- `pose_missing_when_player_detected_frames` — player נמצא, Pose חסר.
- `pose_detected_without_player_detection_frames` — Pose נמצא ללא זיהוי player.
- `neither_detected_frames` — אף אחד מהמודלים לא החזיר ראיה.
- `pose_coverage_when_player_detected` — היחס המרכזי; מוחזר `null` אם אין פריימים זכאים.

זהו מדד זמינות בין שני מודלים, לא מדד דיוק landmarks ולא Ground Truth לנוכחות שחקן.
פספוס של הדיטקטור אינו מוכיח שהשחקן נעדר.

## הרצה משוחזרת

הרצת Batch Processing נשמרה עם המזהים הבאים:

```text
input batch: session01-pose-coverage-20261114-v1
job: s01-pose-20261114
output batch: s01-pose-20261114-export
workflow: aAk8KvQPYXQqRo2esQ4I
```

הפלט המקומי נמצא ב־`artifacts/roboflow/session01_pose_coverage/conf50/export/`.
פקודת החישוב:

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_pose_coverage.py `
  --pose-run artifacts\runs\pose\session01\20261114T132556Z `
  --detections-csv artifacts\roboflow\session01_pose_coverage\conf50\export\structured_results\session01.jsonl `
  --minimum-player-confidence 0.50
```

הכלי כתב `player_conditioned_coverage.json` בתוך תיקיית ריצת ה־Pose, יחד עם SHA256
של שני קובצי המקור, מזהה הריצה, ה־split ומדיניות ה־confidence. הערך 0.50 הוא הסף
הקפוא של ה־baseline ואינו סף שנבחר לפי תוצאת Pose. `session05` חסום כברירת מחדל.
