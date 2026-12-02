# מפת קוד — שלב התיוג

| קובץ | קלט | פלט | למה הוא קיים |
|---|---|---|---|
| `scripts/calibrate_wall.py` | וידאו, מזהה session, מרחק שחקן–קיר וארבע נקודות | קובץ `wall.v1.json` | אוסף את המרחק הידני לפני פתיחת חלון הכיול ושומר ROI והומוגרפיה מנורמלת. |
| `scripts/create_annotation_template.py` | מזהה session, שם מתייגת ו־manifest | קובץ annotation v2 ריק | יוצר חוזה תיוג בלי לפתוח את הווידאו; חוסם session07 ומפריד את session05. |
| `scripts/annotate_events.py` | וידאו מקור, קובץ annotation v2 וכיול קיר | אירועי contact ו־wall impact | מאשר או מתקן תחילה את מרחק השחקן מהקיר, ואז פותח ממשק תיוג עיוור לתחזיות. |
| `scripts/validate_annotations.py` | קובצי annotation v2 | טבלת כיסוי או שגיאת חוזה | בודק כפילויות, טווחי פריימים, timestamps ועקביות בין סוג האירוע לשדותיו. |
| `data/annotations/schema_v2.json` | — | JSON Schema | מגדיר אילו שדות וערכים מותרים באמת המידה. |
| `docs/ANNOTATION_GUIDE.md` | פרוטוקול המחקר | כללי הכרעה עקביים | מאפשר לחזור על התיוג ולהסביר בדוח כיצד התקבלה כל החלטה. |
| `tests/unit/test_annotation_template.py` | manifest ו־split | בדיקות הגנה | מונע יצירת תיוג ל־session07 ומוודא שה־test נכתב לתיקייה האטומה בלבד. |
| `tests/unit/test_annotation_logic.py` | אירועים מלאכותיים | בדיקות pairing ותקינות | מגן על שיוך מגע–קיר ועל איסור כפילות באותו פריים. |

## זרימת הנתונים

`video_manifest.csv` → הזנת מרחק → כיול Wall ROI → אישור מרחק → תבנית v2 → תיוג ידני עיוור → בדיקת תקינות → review שני → Ground Truth מאושר.
