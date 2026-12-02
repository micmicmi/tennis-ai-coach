# פריסה מקוונת ב־Hugging Face Spaces, מאגר GitHub וסשן דמו — 02.12.2026

## 1. מטרת הפריסה וההחלטה הארכיטקטונית

לאחר שילוב משקלי `v2` (`2fed23dd...`), תיקון #1 ותיקון #2 באפליקציה, המערכת הוכנה לפריסה ציבורית עצמאית ב־GitHub וב־Hugging Face Spaces:

- **שמירה על גלאי `v2` המקומי גם בענן:** במקום להסתמך על שירות Roboflow Cloud (שמחזיק משקל ישן ללא אימון `37` הפריימים הקשים וללא התאמות `Wall-Crop`), הוגדרה תצורת `DETECTOR_MODE=local` עם בחירת התקן אוטומטית (`LOCAL_DETECTOR_DEVICE=auto`: `cuda` בהרצה מקומית כשיש GPU, ו־`cpu` בענן).
- **טעינת משקל על פי דרישה (`On-Demand Weights`):** בקובץ [`src/tennis_ai_coach/api/worker.py`](../src/tennis_ai_coach/api/worker.py) נוסף מנגנון `_ensure_local_weights`, שמוריד את `models/rfdetr_small_hard_frames_v2/weights.pt` (`127,514,084` בתים, SHA256 `2fed23ddff4db64403989c41e98253287b2bf83b99cef913a6484e3defd39336`) מתוך `DETECTOR_WEIGHTS_URL` / `HF_WEIGHTS_REPO_ID` אם הקובץ חסר או מצביע רק על מצביע Git LFS בענן.
- **עטיפת Hugging Face Space (`Gradio + ZeroGPU`):** מאחר שבחשבון HF אפשרויות `Docker` ו־`CPU Basic` סומנו כ־`Paid`, נבחרה פריסה חינמית ב־`Gradio SDK` על חומרת `ZeroGPU` (`zero-a10g`) באמצעות [`hf_space/app.py`](../hf_space/app.py), המחבר את נתיבי `FastAPI` של האפליקציה לשרת Gradio (`GRADIO_SSR_MODE=false`) ותומך גם בבקשות `HEAD` ב־`/` וב־`/app` עבור בדיקות הזמינות של Gradio.

## 2. סשן דמו מנותח מראש וחוויית משתמש

כדי לאפשר למבקרים ברשת להתנסות מיד בתוצאות מלאות בלי להמתין לריצת גלאי על וידאו חדש:

- **סשן דמו מובנה (`demo/session/`):** הופק מסשן מאומת (`597` פריימים, מרחק קיר `3.5` מ׳, `handedness="right"`, `9` חבטות — כולן `Forehand` — ו־`4` פגיעות קיר מזווגות, שיא מהירות `31.45 km/h`), כולל קובץ הווידאו (`4.87 MB`), `overlay.json`, `result.json`, `calibration.json` ו־`session.json`.
- **שיבוט סשן דמו ב־API:** נקודת הקצה `POST /demo/session` משכפלת את ספריית `demo/session/` לסשן חדש ב־`SESSION_ROOT` (`/tmp/tennis_sessions` בענן). בממשק המשתמש הראשי הושאר מסך ההעלאה הנקי (ללא כפתור דמו גלוי, לבקשת המשתמשת), לצד קישור ישיר לדוח המחקר בכותרת העליונה (`#research-nav-link` ← `/research/index_new.html`) והתאמת הקופי באפליקציה ללשון רבים נייטרלית.
- **ניטור תקינות (`GET /health`):** מחזיר את מצב הגלאי (`DETECTOR_MODE`), ההתקן (`LOCAL_DETECTOR_DEVICE`), והאם קובץ המשקל (`weights.pt`) קיים מקומית על הדיסק.

## 3. דוח מחקר עצמאי ואריזת קוד נקייה

- **נכסי מדיה עצמאיים בדוח:** ארבעת קובצי המדיה שהדוח טען בעבר מ־`/artifacts/...` (`tennis-analysis.mp4`, `tennis-analysis-poster.jpg`, `session01_wall_overlay.jpg`, `pose_frame0.png`) הועתקו לתוך `reports/process/assets/media/` וקושרו יחסית כדי שהדוח יעבוד באופן זהה אופליין, מקומית וב־HF Space. קישורי ההשקה לאפליקציה עודכנו ל־`/` (ול־`/?lang=en` באנגלית).
- **הפרדה נקייה מה־Monorepo (`scripts/prepare_release_repo.py`):** מאגר הקוד הפומבי ב־GitHub (`micmicmi/tennis-ai-coach`) הופרד מ־`1+ GB` סרטוני אימון ומקובצי `.env` אישיים (`515` קבצים, ~`47.06 MB`), והסביבה החיה הועלתה ל־Hugging Face Space (`mickeyjul07/tennis-ai-coach`).

## 4. כתובות פעילות ואימות חי (`02.12.2026`)

| רכיב | כתובת / ראיה | סטטוס מאומת |
|---|---|---|
| **אפליקציית Web חיה** | `https://mickeyjul07-tennis-ai-coach.hf.space/` | `HTTP 200` · פעיל על `zero-a10g` |
| **דוח המחקר המקוון** | `https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html` | `HTTP 200` · מדיה (`tennis-analysis-poster.jpg`) `200` |
| **נתיבי API חיים** | `GET /health` (`200`) · `POST /demo/session` (`201`) · `/result`, `/overlay`, `/source-video` (`200`/`206`) | נבדק ישירות מול ה־Space הפעיל |
| **משקל `v2` להורדה** | `https://huggingface.co/spaces/mickeyjul07/tennis-ai-coach/resolve/main/models/rfdetr_small_hard_frames_v2/weights.pt` | `HEAD 200` (`127,514,084` בתים) |
| **מאגר GitHub עצמאי** | `https://github.com/micmicmi/tennis-ai-coach` | מסונכרן ב־`main` ללא סודות וללא וידאו גלם כבד |
