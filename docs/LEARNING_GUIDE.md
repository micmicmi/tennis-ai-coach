# Learning Guide

## סדר הקריאה המומלץ

1. `README.md` — תמונת מצב ופקודות בסיסיות.
2. `docs/PROJECT_CHARTER.md` — השאלה המחקרית וגבולות הפרויקט.
3. `docs/DATA_PROTOCOL.md` — למה ה־split בנוי כך ומה אסור לעשות עם test.
4. `data/manifests/video_manifest.csv` — זהות כל סרטון.
5. `data/splits/split_v1.json` — החוזה המכני של החלוקה.
6. `scripts/verify_dataset.py` — דוגמה ראשונה לקוד בפרויקט החדש.
7. `tests/unit/test_dataset_contract.py` — איך בדיקה מגינה על החלטה מחקרית.
8. `docs/ANNOTATION_GUIDE.md` ו־`data/annotations/schema_v1.json` — איך מגדירים אמת מידה לפני התיוג.
9. `reports/process/index_new.html` — דוח המחקר הרשמי. `report_data.json` ו־`scripts/build_process_report.py` מזינים את הדוח ההיסטורי; מחולל הטיוטה של הדוח החדש אינו כולל את כל העריכות ואין להריצו על הדוח הרשמי.
10. `docs/MEDIAPIPE_POSE.md` ואז `src/tennis_ai_coach/pose/` — חוזה ה־Pose, כללי abstain ותוצרי ההרצה.

## איך ללמוד כל קובץ קוד

המשך שלב 09: קראו את `docs/POSE_PLAYER_COVERAGE.md`, לאחריו את
`src/tennis_ai_coach/detection/roboflow.py`, ‏`src/tennis_ai_coach/pose/coverage.py`
ו־`scripts/evaluate_pose_coverage.py`. השוו בין המכנים 405/660 ו־404/448 והסבירו
למה 90.18% אינו דיוק landmarks. חבילת הראיות נמצאת ב־
`reports/process/stages/09-mediapipe-pose/` עם manifest, metrics, analysis ו־decision.

בכל קובץ נשאל:

- מה האחריות היחידה שלו?
- מה ה־input וה־output?
- איזו הנחה הוא עושה?
- מה יקרה אם ההנחה תישבר?
- איזו בדיקה תוכיח שהוא עובד?
- למה בחרנו בגישה הזו ולא בחלופה?

## מילון קצר

שלב ההמשך אחרי בדיקות המעקב: [ניסוי מגעי המחבט](CONTACT_EVENTS.md). התחילי
בטבלת הכללים ובטבלת התוצאות. שימי לב להבדל בין שגיאת מיקום של כדור לבין
התאמה של אירוע לתיוג, ולכך שקיבוץ טרנזיטיבי יכול להימשך יותר מחלון הקיבוץ.

- **Baseline** — הגרסה הפשוטה שמולה משווים שיפורים.
- **Ground truth** — תיוג ידני שמשמש אמת מידה.
- **Leakage** — מידע מה־validation או test שחדר לתהליך הפיתוח.
- **Ablation** — ניסוי שבו משנים רכיב אחד כדי למדוד את תרומתו.
- **Abstain** — החלטה מודעת לא לסווג כשאין מספיק ראיות.
- **Provenance** — תיעוד המקור וההיסטוריה של קובץ או תוצאה.

