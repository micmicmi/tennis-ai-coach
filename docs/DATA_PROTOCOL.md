# Data Protocol

## 1. יחידת החלוקה

החלוקה נעשית לפי session שלם. אין לחלק פריימים מאותו וידאו בין train, validation ו־test.

## 2. ה־split הפעיל

| Split | Sessions | שימוש |
|---|---|---|
| Train | 01, 02, 06 | אימון, augmentation, debugging ו־hard-frame mining. |
| Validation | 03, 04 | בחירת מודל, thresholds ו־ablation. הסרטונים נחשפו בעבר. |
| Final test | 05 | הרצה אחת לאחר freeze של קוד, מודל וקונפיגורציה. |
| Excluded | 07 | מחוץ ל־dataset הפעיל. |

מקור האמת המכני הוא `data/splits/split_v1.json`.

## 3. שמות הסרטונים

הארכיון שומר את שמות המקור. בפרויקט החדש הסרטונים נקראים `session01.mp4` עד `session06.mp4`. `session07.mp4` מתועד ב־manifest אך אינו קיים ב־`data/raw`.

## 4. Raw data

- קובצי `data/raw` הם immutable.
- לא עורכים, לא ממירים ולא מחליפים אותם במקום.
- כל עיבוד נשמר ב־`data/processed` עם `run_id`.
- SHA256 נשמר ב־`data/manifests/video_manifest.csv`.

## 5. פרוטוקול תיוג

עדכון 15.11.2026: תיוג הקיר סביב 613 ב־session01 סווג כרצפה לפי הכרעת מיכל.
התיקון נשמר ב־`data/annotations/revisions/session01.annotations.r3.json`,
עדיין בחוזה schema v2 ובסטטוס draft; קובץ המקור נשמר. פגיעת הרצפה מתועדת
בהכרעה נפרדת, והמגע במחבט נשאר. יש לבחור r3 במפורש להערכות קיר חדשות.
פירוט: [FLOOR_ADJUDICATION.md](FLOOR_ADJUDICATION.md).

לפני סימון ארבע נקודות הקיר מזינים לכל session את המרחק המשוער בין השחקן לקיר,
בטווח 2–6 מטר. הערך נשמר כ־`player_wall_distance_m` בקובץ הכיול ואינו נגזר
מההומוגרפיה. בתחילת כל תיוג מאשרים את הערך הקיים או מתקנים אותו. המרחק משמש
בהמשך לחישוב `Estimated Speed`; ההומוגרפיה משמשת לתיחום הקיר ולמיקום יחסי בלבד.

כל annotation יכיל:

- `session_id`, מספר פריים ו־timestamp.
- סוג אירוע: `contact` או `wall_impact`.
- certainty:‏ `certain`,‏ `uncertain` או `not_visible`.
- stroke label כאשר אפשר: `forehand`,‏ `backhand` או `abstain`.
- שם המתייגת, תאריך וגרסת schema.

מדגם מהתיוגים יעבור review שני. מחלוקת לא תיפתר באמצעות שינוי אוטומטי; היא תישמר כ־uncertain ותתועד.

## 6. נעילת test

אסור להשתמש ב־`session05` לצורך:

- בחירת threshold.
- בחירת model checkpoint.
- hard-frame mining.
- שינוי annotation protocol בעקבות התוצאה.
- תיקון קוד שמכוון ספציפית לשגיאה שנחשפה בו.

## 7. מגבלות

הנתונים מגיעים בעיקר מאותו חדר וממספר קטן של שחקנים. ה־split בודק generalization בין sessions, לא בין אוכלוסיות וסביבות מגוונות.

