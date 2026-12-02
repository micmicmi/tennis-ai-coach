# החלטת שלב 09

המימוש ומדידת הזמינות על session01 הושלמו. ה־baseline נשמר עם visibility=0.65
ועם player confidence=0.50, ללא בחירת סף חדש לפי תוצאת Pose.

אפשר להתקדם לניסוי Raw/Kalman/Recovery על train. שימוש ב־Pose בהחלטות contact,
בסיווג חבטה או בהמלצות coaching עדיין מותנה בבדיקת איכות landmarks עצמאית.
נדרשים סקירת 44 פריימי הכשל ופריים 469, בדיקת החלפת צדדים/jitter/הסתרה,
הרצות train נוספות על session02/06, ולאחר הקפאת הקריטריונים בדיקת validation.
session05 נשאר final test עבור הקריטריונים החדשים.
