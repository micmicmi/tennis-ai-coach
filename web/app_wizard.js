/* Single-screen product flow. The classic UI continues to use app.js. */
const CHUNK_SIZE = 4 * 1024 * 1024;
const LANG_STORAGE_KEY = 'tennis-coach-lang';

function resolveWizardLang(lang) {
  if (lang === 'en' || lang === 'he') return lang;
  if (typeof document !== 'undefined' && document.documentElement?.lang?.toLowerCase().startsWith('en')) {
    return 'en';
  }
  return 'he';
}

function formatBackgroundUploadStatus(uploadedBytes, totalBytes, uploadComplete, uploadError, lang) {
  const isEn = resolveWizardLang(lang) === 'en';
  if (uploadError) {
    const errText = isEn && uploadError === 'שגיאה בהעלאת הסרטון' ? 'Video upload error' : uploadError;
    return (isEn ? 'Background video upload failed: ' : 'העלאת הסרטון ברקע נכשלה: ') + errText;
  }
  if (uploadComplete || !totalBytes || totalBytes <= 0) return '';
  const clamped = Math.max(0, Math.min(Number(uploadedBytes) || 0, totalBytes));
  const pct = Math.min(100, Math.round((clamped / totalBytes) * 100));
  const mb = bytes => (bytes / (1024 * 1024)).toFixed(1);
  return (isEn ? 'Uploading video in background: ' : 'מעלה וידאו ברקע: ') + pct + '% (' + mb(clamped) + ' / ' + mb(totalBytes) + ' MB)';
}

function isCurrentUpload(state, sessionId, controller) {
  return state.sessionId === sessionId && state.uploadController === controller && !controller.signal.aborted;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { formatBackgroundUploadStatus, isCurrentUpload };
}

if (typeof document !== 'undefined') (() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  // Header controls are optional in the simplified layout.
  const sessionBadge = $('#session-badge');
  const expandCalibration = $('#expand-calibration');
  const I18N = {
    he: {
      docTitle: 'Tennis AI Coach - האימון שלי',
      skipLink: 'דילוג לשלב הנוכחי',
      brandAria: 'Tennis AI Coach — מסך האימון',
      brandSubtitle: 'מערכת אימון וניתוח וידאו מול קיר',
      navAria: 'ניווט',
      langToggleText: 'EN',
      langToggleAria: 'Switch language to English',
      helpBtn: 'עזרה',
      heroAria: 'כותרת המערכת',
      heroKicker: 'האימון שלך, מזווית חדשה',
      heroTitle: 'מעלים סרטון. לומדים מכל חבטה.',
      heroLead: 'צלמו אימון מול קיר, סמנו את אזור המשחק וקבלו ניתוח של החבטות שזוהו בסרטון.',
      demoBtnText: 'צפו בוידאו מנותח',
      demoBtnLoading: 'טוען דוגמה מנותחת...',
      demoLoadedMsg: 'נטען סשן הדגמה מנותח (9 חבטות · 4 פגיעות קיר).',
      galleryHeading: 'גלריית דוגמאות מהמערכת',
      gallerySubheading: 'צפו בתוצאות זיהוי אמיתיות ממגרשי חוץ, אולמות סגורים ואימון ביתי לפני שמעלים סרטון משלכם.',
      galleryFilterAll: 'הכל (6)',
      galleryFilterOutdoor: 'מגרש חוץ',
      galleryFilterIndoor: 'פנים ובית',
      galleryPlayBadge: 'צפו בוידאו',
      galleryCtaBtn: 'אהבתם? העלו סרטון שלכם לניתוח ←',
      galleryCloseAria: 'סגירת תצוגה מקדימה',
      galleryWatchPrefix: 'צפייה בדוגמה: ',
      stepsAria: 'שלבי האימון',
      names: ['אימון וסרטון', 'כיול הקיר', 'ניתוח', 'תוצאות'],
      captions: ['הגדרת פרטי אימון והעלאת סרטון', 'ארבע פינות מגדירות את אזור המטרה בקיר', 'עיבוד וידאו וזיהוי אירועים ברקע', 'תוצאות אימון, מד מהירות ודגשי מאמן'],
      stepOf: (step, name) => 'שלב ' + step + ' מתוך 4 — ' + name,
      stepTitleResult: 'ניתוח האימון',
      stepAriaSuffix: (completed, current, disabled) =>
        completed ? ', הושלם' : current ? ', השלב הנוכחי' : disabled ? ', טרם זמין' : '',
      stepAriaWord: 'שלב ',
      formAria: 'פרטי האימון',
      formTitle: 'פרטי האימון',
      formSub: 'כדי להתאים את הניתוח לסרטון שלכם',
      handednessLabel: 'יד חובטת דומיננטית',
      handRightOpt: 'יד ימין (Right-handed)',
      handLeftOpt: 'יד שמאל (Left-handed)',
      handHelp: 'בחירת היד מסווגת חבטות Forehand / Backhand.',
      distanceLabel: 'מרחק משוער מהקיר (2–6 מטר)',
      distanceHelp: 'המרחק משמש לאומדן מהירות הכדור; התוצאה תלויה בדיוק ההערכה.',
      submitHidden: 'המשך',
      uploadStepLabel: '01 / מתחילים בסרטון',
      uploadHeading: 'סרטון האימון שלכם',
      uploadSub: 'גררו לכאן סרטון או בחרו קובץ מהמכשיר',
      chipDuration: 'מומלץ 15–25 שניות',
      chipSize: 'עד 500MB',
      chooseVideoBtn: 'בחירת סרטון מהמכשיר',
      noVideoYet: 'טרם נבחר סרטון',
      tipAria: 'טיפ לצילום',
      tipStrong: 'טיפ לפני שמתחילים',
      tipBody: 'מקמו את המצלמה כך שהשחקן או השחקנית, הכדור והקיר ייראו ככל האפשר לאורך האימון. כשהגוף מסתיר את הכדור, חלק מהאירועים עלולים לא להתגלות.',
      uploadStatusInit: 'אפשר לסמן את הקיר בזמן שהסרטון עולה. הניתוח מתבצע בשרת האפליקציה.',
      sourceFrameAlt: 'פריים לכיול הקיר',
      calCanvasAria: 'סימון ארבע פינות הקיר באמצעות העכבר או מגע',
      previewPlaceholder: 'מכין פריים לכיול…',
      calInstructions: 'סמנו 4 פינות של אזור הקיר: שמאל־עליון, ימין־עליון, ימין־תחתון, שמאל־תחתון.',
      framePickerLabel: 'בחירת פריים ',
      pointCount: n => n + ' מתוך 4 נקודות',
      resetBtn: 'איפוס',
      calQualityInit: 'בחרו ארבע פינות של אזור הקיר.',
      calStatusInit: 'הכיול יישמר לאחר סיום העלאת הקובץ.',
      analysisReadyTitle: 'הכול מוכן לניתוח',
      analysisReadyDetails: 'הסרטון ינותח ברקע. התוצאות יופיעו בסיום זיהוי האירועים.',
      progressWaiting: 'ממתין',
      progressAria: 'התקדמות הניתוח',
      dashAria: 'דשבורד ניתוח מסונכרן',
      videoPlaceholderInit: 'הסרטון המסומן עדיין בהכנה',
      downloadVideo: 'הורדת סרטון + דוח אימון',
      coachTitle: 'דגשים מהאימון',
      sequenceTitle: 'ניתוח רצפים (ראלים)',
      sequenceRallies: n => (n === 1 ? 'ראלי אחד' : n + ' ראלים'),
      sequenceLongest: n => 'שיא רצף: ' + n + ' חבטות',
      sequenceAvg: n => 'ממוצע: ' + Number(n).toFixed(1),
      widePlayerTitle: 'סרטון האימון המסומן',
      helpTitle: 'עזרה בשלב הנוכחי',
      researchNavText: 'דוח המחקר ↗',
      researchLink: 'איך המערכת עובדת — דוח המחקר ↗',
      researchHref: '/research/index_new.html',
      helpBackBtn: 'חזרה לאימון',
      expandedTitle: 'כיול מוגדל',
      expandedBackBtn: 'חזרה לכיול',
      requestErrorFallback: 'הבקשה לא הושלמה. בדקו את הנתונים ונסו שוב.',
      step2Msg: 'סמנו 4 פינות של אזור הקיר; הכיול יישמר אוטומטית עם סיום ההעלאה.',
      cancelUpload: 'ביטול העלאה',
      cancelAnalysis: 'ביטול ניתוח',
      back: 'חזרה',
      creatingSession: 'יוצר אימון…',
      continueCal: 'המשך לכיול הקיר',
      uploadAndMark: 'העלאה וסימון הקיר',
      uploadingVideo: 'הסרטון בהעלאה…',
      savingCal: 'שומר כיול…',
      saveAndContinue: 'שמירת כיול והמשך',
      viewResults: 'צפייה בתוצאות',
      reloadResults: 'טעינת תוצאות מחדש',
      analyzingBtn: 'מנתח…',
      startAnalysisBtn: 'התחלת ניתוח',
      newSessionBtn: 'אימון חדש',
      badgeHand: h => h === 'right' ? 'ימין' : 'שמאל',
      badgeUnit: 'מ׳',
      localPreviewErr: 'התצוגה המקומית אינה זמינה. נטען פריים מהשרת לאחר ההעלאה.',
      waitCurrentOp: 'יש להמתין לסיום הפעולה הנוכחית לפני בחירת סרטון נוסף.',
      invalidFileErr: 'בחרו סרטון MP4, MOV, M4V או AVI, בגודל עד 500MB ושאינו ריק.',
      confirmReplaceVideo: 'החלפת סרטון תיצור אימון חדש. להמשיך?',
      videoSelectedStatus: 'הסרטון נבחר. לחצו על "העלאה וסימון הקיר" להמשך.',
      calUploadComplete: 'ההעלאה הושלמה. סמנו ארבע פינות ושמרו את הכיול.',
      calUploadingBg: text => text + ' — אפשר כבר לסמן פינות ולשמור.',
      chooseVideoBeforeUpload: 'יש לבחור סרטון אימון לפני ההעלאה.',
      uploadNotComplete: 'ההעלאה לא הושלמה: ',
      qNeed4: 'סמנו ארבע פינות של אזור הקיר.',
      qCrossed: 'הנקודות מצטלבות או אינן קמורות. אפסו וסמנו לפי הסדר.',
      qTooSmall: 'שטח הכיול קטן מדי. בחרו פינות רחוקות יותר זו מזו.',
      qSmallWarn: 'הכיול תקין; שטח קיר קטן עלול לפגוע בדיוק.',
      qGood: 'ארבע הפינות תקינות ומוכנות לשמירה.',
      confirmCalEdit: 'שינוי הכיול ידרוש ניתוח חדש. להמשיך?',
      confirmCalSave: 'שמירת כיול לניתוח חדש תבטל את תצוגת התוצאות הקודמות. להמשיך?',
      analysisDetailsReady: 'התוצאות יופיעו לאחר סריקת הסרטון וזיהוי האירועים.',
      liveScanning: 'סורק את הסרטון… טרם זוהו חבטות',
      liveStrokes: n => n === 1 ? 'זוהתה עד כה חבטה אחת' : 'זוהו עד כה ' + n + ' חבטות',
      liveWallSuffix: n => n === 1 ? ' · פגיעת קיר אחת' : ' · ' + n + ' פגיעות קיר',
      liveScanBadgeActive: 'ניתוח חי',
      liveScanBadgeDone: 'הסריקה הושלמה ✓',
      liveKpiStrokesLabel: 'חבטות',
      liveKpiFhBhLabel: 'כף יד / גב יד',
      liveKpiWallsLabel: 'פגיעות קיר',
      liveKpiSpeedLabel: 'שיא מהירות',
      liveFeedTitle: 'אירועים שזוהו בלייב',
      liveFeedEmpty: 'מחפש כדור, שחקן וחבטות…',
      liveShotHand: type => type === 'backhand' ? 'גב יד (BH)' : 'כף יד (FH)',
      liveShotSpeed: kmh => Math.round(kmh) + ' קמ"ש',
      liveShotWallPaired: 'פגיעה בקיר',
      liveShotTracking: 'במעקב',
      analysisStarted: 'הניתוח התחיל',
      analysisCancelHint: 'אפשר לבטל את הניתוח. אין צורך להשאיר את הסרטון מתנגן.',
      sseDisconnected: 'החיבור לעדכונים נותק; מנסה להתחבר ולבדוק את מצב הניתוח.',
      stageLabels: { queued: 'ממתין בתור', setup: 'טעינת מודלים', analysis: 'זיהוי ומעקב', events: 'חישוב אירועים', results_ready: 'התוצאות מוכנות', rendering: 'הכנת סרטון מסומן', complete: 'הניתוח הושלם', failed: 'הניתוח לא הושלם', cancelled: 'הניתוח בוטל' },
      stageProgressDefault: 'הניתוח מתקדם',
      analyzingVideoDefault: 'מנתח את הסרטון',
      setupDetails: 'המודלים נטענים והפריים הראשון מתכונן. בפעם הראשונה הפעולה עשויה להימשך מספר דקות.',
      frameDetails: n => `נסרקו ${n} פריימים. הניתוח מתבצע כעת.`,
      scanningDetails: 'הסרטון נסרק ומזוהים אירועי האימון.',
      preparingMp4Pct: pct => 'מכין קובץ MP4 להורדה… ' + pct + '%',
      mp4Ready: 'קובץ ה-MP4 מוכן להורדה.',
      dataAvailableVideoFail: 'הנתונים זמינים; הכנת הסרטון המסומן לא הושלמה.',
      dataAvailableTitle: 'הנתונים זמינים',
      resultsSavedMsg: 'תוצאות הניתוח נשמרו. אפשר לצפות בנתונים.',
      analysisCancelledMsg: 'הניתוח בוטל. אפשר להתחיל שוב.',
      analysisFailedMsg: 'הניתוח נכשל. אפשר לנסות שוב.',
      noImpactsMsg: 'לא נמצאה פגיעת קיר שזווגה לחבטה. ייתכן שפגיעות או חבטות הוחמצו, או שזוהו ללא זיווג; ללא זיווג לא ניתן לחשב מהירות או מיקום פגיעה לחבטה. ודאו שהכדור והקיר נראים היטב ושאזור הקיר סומן במדויק.',
      insightsLiveReady: 'התובנות והנגן המסונכרן מוכנים לצפייה כעת.',
      insightsVideoPending: 'התובנות זמינות כעת. הסרטון המסומן יוצג בסיום הכנתו.',
      placeholderPending: 'הסרטון המסומן בהכנה… התובנות זמינות למטה.',
      placeholderNone: 'אין סרטון מסומן זמין לאימון הזה. אפשר להתחיל אימון חדש.',
      preparingMp4: 'מכין קובץ MP4 להורדה…',
      pressPlay: 'לחצו על פליי בנגן כדי להתחיל.',
      uploadAbortedMsg: 'ההעלאה בוטלה. בחרו את הסרטון מחדש לפני ניסיון נוסף.',
      confirmNewSession: 'להתחיל אימון חדש? קובצי התוצאה נשמרים בשרת.',
      uploadStatusReset: 'אפשר לכייל את הקיר בזמן שהסרטון עולה ברקע.',
      newSessionBadge: 'אימון חדש',
      prevUploadInterrupted: 'העלאת הסרטון הקודמת נקטעה לפני שהושלמה.',
      prevUploadInterruptedMsg: 'העלאת הסרטון הקודמת נקטעה באמצע. בחרו שוב את הקובץ המקומי או התחילו אימון חדש.',
      alreadyUploadedDetails: 'סרטון האימון כבר הועלה לשרת. אפשר להמשיך לכיול.',
      interruptedAnalysisMsg: 'הניתוח הקודם הופסק כשהשרת נסגר. אפשר להתחיל אותו מחדש.',
      sessionRestoredSelectFile: 'האימון שוחזר. בחרו שוב את הקובץ המקומי.',
      restoreFailedMsg: 'לא ניתן לשחזר את האימון הקודם. אפשר להתחיל אימון חדש.',
      browserCodecFallback: 'הדפדפן לא תומך בקידוד המקומי. מכין סרטון MP4 תואם…',
      cannotPlayInBrowser: 'לא ניתן לנגן את הסרטון בדפדפן. אפשר להוריד אותו ולצפות במחשב.',
      helpSteps: [
        'בחרו יד דומיננטית, מרחק ממקום החבטה לקיר וסרטון אימון. פריים מקומי מאפשר לכייל את הקיר בזמן שהקובץ עולה ברקע.',
        'בחרו פריים שבו הקיר ברור. סמנו שמאל־עליון, ימין־עליון, ימין־תחתון ושמאל־תחתון. שינוי הפריים מאפס את הנקודות; איפוס מאפשר לסמן מחדש.',
        'הניתוח סורק את הסרטון כולו ואז מחשב אירועים. אפשר לבטל. כשהנתונים מוכנים אפשר לצפות בהם לפני סיום הכנת הסרטון המסומן.',
        'לחצו על פליי לצפייה בסרטון המסומן בתצוגה רחבה. חזרה או Escape מחזירים למסך. תובנות האימון מופיעות מתחת לסרטון, ואפשר להוריד אותו כשיצירתו מסתיימת.'
      ],
    },
    en: {
      docTitle: 'Tennis AI Coach - My Session',
      skipLink: 'Skip to current step',
      brandAria: 'Tennis AI Coach — Training Workspace',
      brandSubtitle: 'Wall-Tennis Training & Video Analysis',
      navAria: 'Navigation',
      langToggleText: 'עברית',
      langToggleAria: 'החלפת שפה לעברית',
      helpBtn: 'Help',
      heroAria: 'System Overview',
      heroKicker: 'Your practice, from a new angle',
      heroTitle: 'Upload a video. Learn from every stroke.',
      heroLead: 'Film a wall-tennis session, mark the play zone, and get an automated breakdown of every detected stroke.',
      demoBtnText: 'Watch analyzed video',
      demoBtnLoading: 'Loading analyzed demo...',
      demoLoadedMsg: 'Loaded pre-analyzed demo session (9 strokes · 4 wall impacts).',
      galleryHeading: 'Analyzed Example Gallery',
      gallerySubheading: 'Preview real detection results from outdoor courts, indoor halls, and home practice before uploading your own video.',
      galleryFilterAll: 'All (6)',
      galleryFilterOutdoor: 'Outdoor court',
      galleryFilterIndoor: 'Indoor & home',
      galleryPlayBadge: 'Watch video',
      galleryCtaBtn: 'Like it? Upload your own video →',
      galleryCloseAria: 'Close preview',
      galleryWatchPrefix: 'Watch example: ',
      stepsAria: 'Session Steps',
      names: ['Session & Video', 'Wall Calibration', 'Analysis', 'Results'],
      captions: ['Configure session details and upload a video', 'Four corners define the target zone on the wall', 'Video processing and event detection in background', 'Session results, ball speed, and coaching insights'],
      stepOf: (step, name) => 'Step ' + step + ' of 4 — ' + name,
      stepTitleResult: 'Session Analysis',
      stepAriaSuffix: (completed, current, disabled) =>
        completed ? ', completed' : current ? ', current step' : disabled ? ', not yet available' : '',
      stepAriaWord: 'step ',
      formAria: 'Session Details',
      formTitle: 'Session Details',
      formSub: 'To tailor the analysis to your video',
      handednessLabel: 'Dominant hitting hand',
      handRightOpt: 'Right hand (Right-handed)',
      handLeftOpt: 'Left hand (Left-handed)',
      handHelp: 'Handedness determines Forehand / Backhand classification.',
      distanceLabel: 'Estimated distance from wall (2–6 m)',
      distanceHelp: 'Used to estimate ball speed; accuracy depends on this estimate.',
      submitHidden: 'Continue',
      uploadStepLabel: '01 / Start with a video',
      uploadHeading: 'Your practice video',
      uploadSub: 'Drag a video here or choose a file from your device',
      chipDuration: '15–25 sec recommended',
      chipSize: 'Up to 500MB',
      chooseVideoBtn: 'Choose video from device',
      noVideoYet: 'No video selected yet',
      tipAria: 'Filming tip',
      tipStrong: 'Tip before you start',
      tipBody: 'Position the camera so the player, ball, and wall stay visible throughout the session. When the body blocks the ball, some events may be missed.',
      uploadStatusInit: 'You can mark the wall while the video uploads. Analysis runs on the app server.',
      sourceFrameAlt: 'Frame for wall calibration',
      calCanvasAria: 'Mark the four wall corners using mouse or touch',
      previewPlaceholder: 'Preparing calibration frame…',
      calInstructions: 'Mark 4 corners of the wall zone: top-left, top-right, bottom-right, bottom-left.',
      framePickerLabel: 'Select frame ',
      pointCount: n => n + ' of 4 points',
      resetBtn: 'Reset',
      calQualityInit: 'Select four corners of the wall zone.',
      calStatusInit: 'Calibration will be saved once the file upload finishes.',
      analysisReadyTitle: 'Ready to analyze',
      analysisReadyDetails: 'The video will be analyzed in the background. Results appear once event detection completes.',
      progressWaiting: 'Waiting',
      progressAria: 'Analysis progress',
      dashAria: 'Synchronized analysis dashboard',
      videoPlaceholderInit: 'Annotated video is still being prepared',
      downloadVideo: 'Download Video + Report',
      coachTitle: 'Coaching Insights',
      sequenceTitle: 'Rally & Sequence Analysis',
      sequenceRallies: n => (n === 1 ? '1 rally' : n + ' rallies'),
      sequenceLongest: n => 'Longest: ' + n + ' shots',
      sequenceAvg: n => 'Avg: ' + Number(n).toFixed(1),
      widePlayerTitle: 'Annotated Practice Video',
      helpTitle: 'Current Step Help',
      researchNavText: 'Research Report ↗',
      researchLink: 'How the system works — Research Report ↗',
      researchHref: '/research/index_new.html?lang=en',
      helpBackBtn: 'Back to session',
      expandedTitle: 'Expanded Calibration',
      expandedBackBtn: 'Back to calibration',
      requestErrorFallback: 'The request could not be completed. Check your inputs and try again.',
      step2Msg: 'Mark 4 corners of the wall zone; calibration will save automatically once upload completes.',
      cancelUpload: 'Cancel upload',
      cancelAnalysis: 'Cancel analysis',
      back: 'Back',
      creatingSession: 'Creating session…',
      continueCal: 'Continue to calibration',
      uploadAndMark: 'Upload & Mark Wall',
      uploadingVideo: 'Uploading video…',
      savingCal: 'Saving calibration…',
      saveAndContinue: 'Save calibration & continue',
      viewResults: 'View results',
      reloadResults: 'Reload results',
      analyzingBtn: 'Analyzing…',
      startAnalysisBtn: 'Start analysis',
      newSessionBtn: 'New session',
      badgeHand: h => h === 'right' ? 'Right' : 'Left',
      badgeUnit: 'm',
      localPreviewErr: 'Local preview unavailable. A frame will be loaded from the server after upload.',
      waitCurrentOp: 'Please wait for the current operation to finish before choosing another video.',
      invalidFileErr: 'Select a non-empty MP4, MOV, M4V, or AVI video up to 500MB.',
      confirmReplaceVideo: 'Replacing the video will start a new session. Continue?',
      videoSelectedStatus: 'Video selected. Click "Upload & Mark Wall" to continue.',
      calUploadComplete: 'Upload complete. Mark four corners and save calibration.',
      calUploadingBg: text => text + ' — you can already mark corners and save.',
      chooseVideoBeforeUpload: 'Please select a practice video before uploading.',
      uploadNotComplete: 'Upload did not complete: ',
      qNeed4: 'Mark four corners of the wall zone.',
      qCrossed: 'Points cross or are not convex. Reset and mark in order.',
      qTooSmall: 'Calibration area is too small. Pick corners farther apart.',
      qSmallWarn: 'Calibration valid; a small wall area may reduce accuracy.',
      qGood: 'Four corners are valid and ready to save.',
      confirmCalEdit: 'Changing calibration will require a new analysis. Continue?',
      confirmCalSave: 'Saving calibration for a new analysis will clear the previous results. Continue?',
      analysisDetailsReady: 'Results will appear after scanning the video and detecting events.',
      liveScanning: 'Scanning video… no strokes detected yet',
      liveStrokes: n => n === 1 ? '1 stroke detected so far' : n + ' strokes detected so far',
      liveWallSuffix: n => n === 1 ? ' · 1 wall impact' : ' · ' + n + ' wall impacts',
      liveScanBadgeActive: 'Live analysis',
      liveScanBadgeDone: 'Scan complete ✓',
      liveKpiStrokesLabel: 'Strokes',
      liveKpiFhBhLabel: 'FH / BH',
      liveKpiWallsLabel: 'Wall impacts',
      liveKpiSpeedLabel: 'Peak speed',
      liveFeedTitle: 'Live detected events',
      liveFeedEmpty: 'Scanning for ball, player, and strokes…',
      liveShotHand: type => type === 'backhand' ? 'Backhand (BH)' : 'Forehand (FH)',
      liveShotSpeed: kmh => Math.round(kmh) + ' km/h',
      liveShotWallPaired: 'Wall hit',
      liveShotTracking: 'Tracking',
      analysisStarted: 'Analysis started',
      analysisCancelHint: 'You can cancel anytime. No need to keep the video playing.',
      sseDisconnected: 'Connection to live updates dropped; reconnecting and checking status.',
      stageLabels: { queued: 'Queued', setup: 'Loading models', analysis: 'Detection & tracking', events: 'Computing events', results_ready: 'Results ready', rendering: 'Rendering annotated video', complete: 'Analysis complete', failed: 'Analysis failed', cancelled: 'Analysis cancelled' },
      stageProgressDefault: 'Analysis in progress',
      analyzingVideoDefault: 'Analyzing video',
      setupDetails: 'Loading models and preparing the first frame. On the first run this may take a few minutes.',
      frameDetails: n => `Scanned ${n} frames. Analysis runs locally on your machine.`,
      scanningDetails: 'Scanning video and detecting session events.',
      preparingMp4Pct: pct => 'Preparing MP4 download… ' + pct + '%',
      mp4Ready: 'MP4 file is ready to download.',
      dataAvailableVideoFail: 'Data is ready; annotated video rendering did not complete.',
      dataAvailableTitle: 'Data available',
      resultsSavedMsg: 'Analysis results saved. You can review the data now.',
      analysisCancelledMsg: 'Analysis cancelled. You can start again.',
      analysisFailedMsg: 'Analysis failed. You can try again.',
      noImpactsMsg: 'No wall impact was paired with a stroke. Impacts or strokes may have been missed or left unpaired; without pairing, ball speed and wall placement cannot be computed. Make sure the ball and wall are clearly visible and the wall zone is marked accurately.',
      insightsLiveReady: 'Coaching insights and the synchronized player are ready to view.',
      insightsVideoPending: 'Insights are available now. The annotated video will appear once rendering finishes.',
      placeholderPending: 'Preparing annotated video… Insights are available below.',
      placeholderNone: 'No annotated video is available for this session. You can start a new session.',
      preparingMp4: 'Preparing MP4 download…',
      pressPlay: 'Press play in the player to begin.',
      uploadAbortedMsg: 'Upload cancelled. Select the video again before retrying.',
      confirmNewSession: 'Start a new session? Result files remain saved on the server.',
      uploadStatusReset: 'You can calibrate the wall while the video uploads in the background.',
      newSessionBadge: 'New session',
      prevUploadInterrupted: 'Previous video upload was interrupted before completing.',
      prevUploadInterruptedMsg: 'Previous upload was interrupted mid-transfer. Choose the local file again or start a new session.',
      alreadyUploadedDetails: 'Practice video is already on the server. You can continue to calibration.',
      interruptedAnalysisMsg: 'Previous analysis stopped when the server shut down. You can restart it.',
      sessionRestoredSelectFile: 'Session restored. Please choose the local file again.',
      restoreFailedMsg: 'Could not restore the previous session. You can start a new session.',
      browserCodecFallback: 'Browser does not support the local video codec. Preparing a compatible MP4…',
      cannotPlayInBrowser: 'Cannot play video in this browser. You can download it to view locally.',
      helpSteps: [
        'Choose your dominant hand, estimated distance to the wall, and a practice video. Local preview lets you calibrate the wall while the file uploads in the background.',
        'Pick a frame where the wall is clear. Mark top-left, top-right, bottom-right, and bottom-left. Changing the frame resets the points; Reset lets you mark again.',
        'Analysis scans the full video and computes events. You can cancel anytime. Once metrics are ready, you can view them before the annotated video finishes rendering.',
        'Press play to watch the annotated video in wide view. Back or Escape returns to the workspace. Coaching insights appear below the video, and you can download it once ready.'
      ],
    }
  };
  let currentLang = (() => {
    try {
      const q = new URLSearchParams(window.location.search).get('lang');
      if (q === 'en' || q === 'he') return q;
      const saved = localStorage.getItem(LANG_STORAGE_KEY);
      if (saved === 'en' || saved === 'he') return saved;
    } catch { /* ignore */ }
    return document.documentElement.lang?.toLowerCase().startsWith('en') ? 'en' : 'he';
  })();
  const t = () => I18N[currentLang] || I18N.he;
  const panels = ['setup-panel', 'calibration-panel', 'analysis-panel', 'result-panel'];
  const storageKey = 'tennis-wizard-v2';
  const state = {
    step: 1, maxStep: 1, sessionId: null, settings: null, file: null,
    sourceUrl: null, frameUrl: null, uploaded: false, uploadingInitialChunk: false, uploadingBackground: false,
    uploadComplete: false, uploadedBytes: 0, uploadTotalBytes: 0, uploadError: null,
    uploadController: null, uploadPromise: null,
    needsNewSession: false, busy: false,
    preview: false, localPreview: false, width: 0, height: 0, duration: 0,
    points: [], calibrated: false, pendingSeek: false, seekTarget: null, displayedTime: 0, frameRequest: 0, seekTimer: null,
    operation: null, creating: false, saving: false, loadingPreview: false,
    events: null, polling: null, jobBusy: false, cancelling: false,
    liveSummary: null,
    liveScan: {
      videoSrc: null,
      overlay: null,
      sortedBallFrames: [],
      shotsByFrame: new Map(),
      scannedFrame: -1,
      activeFrame: 0,
      lastDrawnFrame: -1,
      scanComplete: false,
      buffering: true,
      rvfcHandle: null,
      rafHandle: null,
      seekFailed: false,
      resizeObserver: null,
    },
    result: null, overlay: null, canvasPlayer: null, livePlayerActive: false, exportingMp4: false,
    loadingResult: null, resultExpected: false, videoReady: false, render: true,
    generation: 0
  };

  function translateKnownMessage(text) {
    if (currentLang !== 'en' || typeof text !== 'string') return text;
    if (text.startsWith('העלאת הסרטון ברקע נכשלה: ')) {
      const rest = text.slice('העלאת הסרטון ברקע נכשלה: '.length);
      return I18N.en.uploadNotComplete + (rest === 'שגיאה בהעלאת הסרטון' ? 'Video upload error' : rest);
    }
    if (text === 'יש לגרור קובץ וידאו מהמחשב. גרירת קישור או סרטון מתוך YouTube אינה מעבירה קובץ.') {
      return 'Please drag a local video file from your computer. Dragging a link or YouTube video does not transfer a file.';
    }
    return text;
  }

  function message(text, error = false) {
    $('#workflow-status').textContent = translateKnownMessage(text);
    $('#workflow-status').classList.toggle('error', error);
  }
  function time(seconds) {
    seconds = Math.max(0, Number(seconds) || 0);
    return Math.floor(seconds / 60) + ':' + String(Math.floor(seconds % 60)).padStart(2, '0');
  }
  async function request(path, options = {}) {
    const response = await fetch(path, options);
    if (!response.ok) {
      let detail;
      try { detail = (await response.json()).detail; } catch { /* HTTP fallback below. */ }
      const text = typeof detail === 'string'
        ? detail
        : (Array.isArray(detail) && detail[0]?.msg ? String(detail[0].msg) : t().requestErrorFallback);
      throw new Error(text);
    }
    return response;
  }
  function post(path, data, options = {}) {
    return request(path, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data), ...options
    });
  }
  function persist() {
    if (!state.sessionId || state.needsNewSession) return;
    try {
      localStorage.setItem(storageKey, JSON.stringify({
        sessionId: state.sessionId,
        settings: state.settings, points: state.points, width: state.width, height: state.height,
        duration: state.duration, calibrated: state.calibrated, render: state.render
      }));
    } catch { /* Storage can be disabled. */ }
  }
  function stopEvents() {
    if (state.events) state.events.close();
    state.events = null;
    clearInterval(state.polling);
    state.polling = null;
  }
  function releaseSource() {
    $('#source-video').pause();
    $('#source-video').removeAttribute('src');
    $('#source-video').load();
    if (state.sourceUrl) URL.revokeObjectURL(state.sourceUrl);
    if (state.frameUrl) URL.revokeObjectURL(state.frameUrl);
    state.sourceUrl = state.frameUrl = null;
    state.frameRequest++;
    clearTimeout(state.seekTimer);
    state.pendingSeek = false; state.seekTarget = null; state.displayedTime = 0;
    state.preview = state.localPreview = false;
    $('#source-video').hidden = $('#source-frame').hidden = true;
    $('#preview-placeholder').hidden = false;
  }
  function destroyCanvasPlayer() {
    if (state.canvasPlayer) {
      state.canvasPlayer.destroy();
      state.canvasPlayer = null;
    }
    state.livePlayerActive = false;
  }
  function clearResults() {
    stopEvents();
    destroyCanvasPlayer();
    resetLiveScan();
    $('#result-video').pause();
    $('#result-video').removeAttribute('src');
    $('#result-video').dataset.kind = '';
    $('#result-video').load();
    $('#result-video').hidden = true;
    $('#live-player-stage').hidden = true;
    $('#result-overlay-canvas').hidden = false;
    $('#result-dashboard-canvas').hidden = false;
    $('#video-placeholder').hidden = false;
    $('#download-video').hidden = true;
    $('#download-video').removeAttribute('href');
    state.result = state.overlay = state.loadingResult = null;
    state.resultExpected = false;
    state.videoReady = state.jobBusy = state.exportingMp4 = false;
    state.liveSummary = null;
    renderLiveShotStatus(null);
    $('#coach-copy').replaceChildren();
    if ($('#wide-player').open) $('#wide-player').close();
  }
  function canVisit(step) {
    if (state.creating || state.saving || state.loadingPreview) return false;
    if (state.uploadingInitialChunk) return step === 2;
    if (state.jobBusy) return step === 3 || (step === 4 && !!state.result);
    if (step === 3 && !state.calibrated) return false;
    return step >= 1 && step <= state.maxStep && (step !== 4 || !!state.result);
  }
  function renderStepHeader() {
    const L = t();
    const step = state.step;
    const stepTitle = $('#step-title');
    if (stepTitle) stepTitle.textContent = step === 4 ? L.stepTitleResult : L.names[step - 1];
    const stepCaption = $('#step-caption');
    if (stepCaption) stepCaption.textContent = L.captions[step - 1];
    const compactStep = $('#compact-step');
    if (compactStep) compactStep.textContent = L.stepOf(step, L.names[step - 1]);
    const nav = $('.step-navigation');
    if (nav) nav.style.setProperty('--wizard-progress', (step / 4) * 100 + '%');
  }
  function go(step, force = false) {
    if (!force && !canVisit(step)) return;
    if (state.step === 2 && step !== 2) $('#source-video').pause();
    if (state.step === 3 && step !== 3) {
      cancelLiveScanLoop();
      $('#live-scan-video')?.pause();
    }
    if (state.step === 4 && step !== 4) $('#result-video').pause();
    state.step = step;
    panels.forEach((id, i) => { $('#' + id).hidden = i + 1 !== step; });
    const filmingTip = $('.filming-tip');
    if (filmingTip) filmingTip.hidden = step !== 1;
    const uploadStatus = $('#upload-status');
    if (uploadStatus) uploadStatus.hidden = step !== 1;
    renderStepHeader();
    const stepTitle = $('#step-title');
    if (expandCalibration) expandCalibration.hidden = step !== 2;
    if (stepTitle) stepTitle.focus({ preventScroll: true });
    if (step === 2) { fitCalibration(); drawPoints(); }
    if (step === 3 && state.liveScan?.overlay) syncLiveScanPlayback();
    if (step === 4) updateVideoState();
    message(step === 2 ? t().step2Msg : '');
    updateActions();
  }
  function updateActions() {
    const L = t();
    const next = $('#wizard-next'), back = $('#wizard-back');
    document.querySelectorAll('[data-step]').forEach(button => {
      const step = Number(button.dataset.step);
      button.disabled = !canVisit(step);
      button.classList.toggle('completed', step < state.maxStep && step !== state.step);
      const completed = button.classList.contains('completed');
      const numSpan = button.querySelector('span');
      numSpan.textContent = completed ? '✓' : step;
      numSpan.setAttribute('aria-hidden', 'true');
      const labelNode = numSpan.nextSibling;
      if (labelNode && labelNode.nodeType === 3) labelNode.nodeValue = L.names[step - 1];
      button.setAttribute('aria-label', L.names[step - 1] + ', ' + L.stepAriaWord + step +
        L.stepAriaSuffix(completed, step === state.step, button.disabled));
      if (step === state.step) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
    });
    const demoActions = $('.hero-demo-actions');
    if (demoActions) demoActions.hidden = !!(state.file || state.uploaded || state.step > 1);
    const galleryStrip = $('#gallery-strip');
    if (galleryStrip) galleryStrip.hidden = state.step !== 1;
    back.hidden = state.step === 1;
    back.disabled = state.creating || state.saving || state.loadingPreview || state.cancelling;
    back.textContent = state.uploadingInitialChunk ? L.cancelUpload :
      state.jobBusy && state.step === 3 ? L.cancelAnalysis : L.back;
    next.disabled = state.creating || state.saving || state.loadingPreview || state.cancelling;
    if (state.step === 1) {
      next.textContent = state.creating ? L.creatingSession : state.uploaded ? L.continueCal : L.uploadAndMark;
      next.disabled ||= !state.file && !state.uploaded;
    }
    if (state.step === 2) {
      next.textContent = state.uploadingInitialChunk ? L.uploadingVideo : state.saving ? L.savingCal : L.saveAndContinue;
      next.disabled ||= !state.uploaded || !state.preview || !quality().valid || state.pendingSeek;
    }
    if (state.step === 3) {
      next.textContent = state.result ? L.viewResults : state.resultExpected ? L.reloadResults : state.jobBusy ? L.analyzingBtn : L.startAnalysisBtn;
      next.disabled ||= state.jobBusy && !state.result && !state.resultExpected;
    }
    if (state.step === 4) {
      next.textContent = L.newSessionBtn;
      next.disabled ||= state.jobBusy;
    }
  }
  async function ensureSessionForSettings() {
    if (!$('#session-form').reportValidity()) return false;
    const settings = { handedness: $('#handedness').value, wall_distance_m: Number($('#wall-distance').value) };
    if (state.sessionId && !state.needsNewSession && JSON.stringify(settings) === JSON.stringify(state.settings)) {
      return true;
    }
    state.creating = true; updateActions();
    try {
      abortPartialUpload();
      const data = await (await post('/sessions', settings)).json();
      clearResults(); state.generation++;
      state.sessionId = data.session_id; state.settings = settings;
      state.uploaded = state.calibrated = state.needsNewSession = false;
      state.uploadComplete = false; state.uploadedBytes = 0; state.uploadTotalBytes = 0; state.uploadError = null;
      renderBackgroundUploadStatus();
      if (sessionBadge) sessionBadge.textContent = t().badgeHand(settings.handedness) + ' · ' + settings.wall_distance_m + ' ' + t().badgeUnit;
      persist();
      return true;
    } catch (error) {
      message(error.message, true);
      return false;
    } finally {
      state.creating = false; updateActions();
    }
  }
  function sizePreview(width, height, duration) {
    state.width = width; state.height = height; state.duration = duration;
    const canvas = $('#calibration-canvas'); canvas.width = width; canvas.height = height;
    const slider = $('#calibration-time'); slider.max = duration || 0; slider.disabled = !duration;
    fitCalibration();
  }
  function fitCalibration() {
    if (!state.width || !state.height) return;
    const box = $('#calibration-viewport'), stage = $('#calibration-stage');
    const w = Math.min(box.clientWidth, box.clientHeight * state.width / state.height);
    stage.style.width = w + 'px'; stage.style.height = (w * state.height / state.width) + 'px';
  }
  async function localPreview(file) {
    state.loadingPreview = true; updateActions();
    const generation = state.generation;
    const url = URL.createObjectURL(file); state.sourceUrl = url;
    const video = $('#source-video');
    try {
      await new Promise((resolve, reject) => {
        const timer = setTimeout(() => finish(false), 7000);
        function finish(ok) {
          clearTimeout(timer); video.removeEventListener('loadeddata', ready); video.removeEventListener('error', failed);
          ok ? resolve() : reject(new Error(t().localPreviewErr));
        }
        const ready = () => finish(true), failed = () => finish(false);
        video.addEventListener('loadeddata', ready); video.addEventListener('error', failed);
        video.src = url; video.load();
      });
      if (generation !== state.generation) return;
      video.pause(); video.hidden = false; $('#source-frame').hidden = true;
      state.preview = state.localPreview = true;
      $('#preview-placeholder').hidden = true;
      sizePreview(video.videoWidth, video.videoHeight, video.duration);
    } catch (error) {
      if (generation === state.generation) { $('#upload-status').textContent = error.message; state.localPreview = false; }
    } finally { state.loadingPreview = false; drawPoints(); updateActions(); }
  }
  async function chooseFile(file) {
    if (!file) return;
    const L = t();
    if (state.jobBusy || state.uploadingInitialChunk || state.uploadingBackground || state.loadingPreview) {
      message(L.waitCurrentOp, true); return;
    }
    if (!/\.(mp4|mov|m4v|avi)$/i.test(file.name) || file.size === 0 || file.size > 500 * 1024 * 1024) {
      message(L.invalidFileErr, true); return;
    }
    if (state.result && !confirm(L.confirmReplaceVideo)) return;
    // The server intentionally accepts only one source upload per session.
    if (state.uploaded) {
      abortPartialUpload();
      state.needsNewSession = true;
    }
    clearResults(); releaseSource(); state.generation++;
    state.file = file; state.points = []; state.uploaded = state.calibrated = false;
    state.uploadComplete = false; state.uploadedBytes = 0; state.uploadTotalBytes = 0; state.uploadError = null;
    renderBackgroundUploadStatus();
    state.maxStep = 1; state.width = state.height = 0;
    $('#calibration-time').value = 0; $('#frame-time').textContent = '0:00';
    $('#file-details').textContent = file.name + ' · ' + (file.size / 1024 / 1024).toFixed(1) + 'MB';
    $('#upload-status').textContent = L.videoSelectedStatus;
    await localPreview(file); persist();
  }
  async function serverFrame(seconds, preserve = false) {
    const id = ++state.frameRequest, generation = state.generation;
    state.pendingSeek = true; updateActions();
    try {
      const response = await request('/sessions/' + state.sessionId + '/calibration-frame?seconds=' + encodeURIComponent(seconds));
      const url = URL.createObjectURL(await response.blob());
      await new Promise((resolve, reject) => { const img = new Image(); img.onload = resolve; img.onerror = reject; img.src = url; });
      if (id !== state.frameRequest || generation !== state.generation) { URL.revokeObjectURL(url); return; }
      if (state.frameUrl) URL.revokeObjectURL(state.frameUrl);
      state.frameUrl = url; $('#source-frame').src = url; $('#source-frame').hidden = false;
      $('#source-video').hidden = true; $('#preview-placeholder').hidden = true;
      sizePreview(Number(response.headers.get('X-Frame-Width')), Number(response.headers.get('X-Frame-Height')),
        Number(response.headers.get('X-Video-Duration')));
      state.preview = true; state.localPreview = false;
      state.displayedTime = seconds;
      if (!preserve) { state.points = []; state.calibrated = false; }
    } catch (error) {
      if (id === state.frameRequest) {
        $('#calibration-time').value = state.displayedTime;
        $('#frame-time').textContent = time(state.displayedTime);
      }
      throw error;
    } finally { if (id === state.frameRequest) { state.pendingSeek = false; drawPoints(); } }
  }
  function abortPartialUpload(keepalive = false) {
    if (state.uploadController) {
      state.uploadController.abort();
      state.uploadController = null;
    }
    state.uploadingBackground = false;
    state.uploadPromise = null;
    if (state.sessionId && state.uploaded && !state.uploadComplete) {
      fetch('/sessions/' + state.sessionId + '/upload', { method: 'DELETE', keepalive }).catch(() => { });
    }
  }
  function renderBackgroundUploadStatus() {
    const L = t();
    const text = formatBackgroundUploadStatus(
      state.uploadedBytes, state.uploadTotalBytes, state.uploadComplete, state.uploadError, currentLang
    );
    const el = $('#bg-upload-status');
    if (el) {
      el.textContent = text;
      el.classList.toggle('error', !!state.uploadError);
      el.hidden = !text;
    }
    const calStatus = $('#calibration-status');
    if (calStatus) {
      if (state.uploadError) {
        calStatus.textContent = text;
      } else if (state.uploadComplete && state.uploaded) {
        calStatus.textContent = L.calUploadComplete;
      } else if (state.uploadingBackground && text) {
        calStatus.textContent = L.calUploadingBg(text);
      } else {
        calStatus.textContent = L.calStatusInit;
      }
    }
  }
  async function sendChunk(sessionId, file, offset, signal) {
    const chunk = file.slice(offset, Math.min(offset + CHUNK_SIZE, file.size));
    let response;
    try {
      response = await fetch('/sessions/' + sessionId + '/upload-chunk', {
        method: 'PUT',
        headers: {
          'X-Upload-Offset': String(offset),
          'X-Upload-Total-Size': String(file.size),
          'X-Upload-Filename': file.name
        },
        body: chunk,
        signal
      });
    } catch (error) {
      if (error.name !== 'AbortError') error.retryable = true;
      throw error;
    }
    if (!response.ok) {
      let detail;
      try { detail = (await response.json()).detail; } catch { /* HTTP fallback below. */ }
      const text = typeof detail === 'string'
        ? detail
        : (Array.isArray(detail) && detail[0]?.msg ? String(detail[0].msg) : t().requestErrorFallback);
      const err = new Error(text);
      err.retryable = response.status >= 500;
      throw err;
    }
    return response.json();
  }
  async function continueChunkedUpload(file, startOffset, controller) {
    const backoffs = [500, 1000, 2000];
    const sessionId = state.sessionId;
    let offset = startOffset;
    try {
      while (offset < file.size) {
        if (!isCurrentUpload(state, sessionId, controller)) return;
        let session = null;
        for (let attempt = 0; attempt <= backoffs.length; attempt++) {
          try {
            session = await sendChunk(sessionId, file, offset, controller.signal);
            break;
          } catch (err) {
            if (err.name === 'AbortError' || !isCurrentUpload(state, sessionId, controller)) {
              throw err;
            }
            if (!err.retryable || attempt === backoffs.length) {
              throw err;
            }
            await new Promise((resolve, reject) => {
              const timer = setTimeout(resolve, backoffs[attempt]);
              controller.signal.addEventListener('abort', () => {
                clearTimeout(timer);
                reject(new DOMException('Upload cancelled', 'AbortError'));
              }, { once: true });
            });
          }
        }
        if (!isCurrentUpload(state, sessionId, controller)) return;
        offset = Number(session.uploaded_bytes) || Math.min(offset + CHUNK_SIZE, file.size);
        state.uploadedBytes = offset;
        state.uploadComplete = !!session.upload_complete;
        renderBackgroundUploadStatus();
      }
      state.uploadComplete = true;
      state.uploadedBytes = file.size;
      renderBackgroundUploadStatus();
      persist();
    } catch (error) {
      if (error.name === 'AbortError' || !isCurrentUpload(state, sessionId, controller)) return;
      state.uploadError = error.message || 'שגיאה בהעלאת הסרטון';
      state.uploadComplete = false;
      renderBackgroundUploadStatus();
      message('העלאת הסרטון ברקע נכשלה: ' + state.uploadError, true);
      fetch('/sessions/' + sessionId + '/upload', { method: 'DELETE' }).catch(() => { });
    } finally {
      if (state.uploadController === controller) {
        state.uploadController = null;
        state.uploadingBackground = false;
        state.uploadPromise = null;
        updateActions();
      }
    }
  }
  async function upload() {
    if (state.uploadingInitialChunk || state.uploadingBackground || state.creating) return;
    if (!await ensureSessionForSettings()) return;
    if (state.uploaded) { state.maxStep = Math.max(state.maxStep, 2); go(2); return; }
    if (!state.file) { message(t().chooseVideoBeforeUpload, true); return; }
    if (!state.sessionId) return;
    const controller = new AbortController();
    const generation = state.generation;
    state.operation = controller;
    state.uploadController = controller;
    state.uploadingInitialChunk = true;
    state.uploadError = null;
    state.uploadComplete = false;
    state.uploadedBytes = 0;
    state.uploadTotalBytes = state.file.size;
    updateActions();
    try {
      const session = await sendChunk(state.sessionId, state.file, 0, controller.signal);
      if (controller.signal.aborted || generation !== state.generation) {
        throw new DOMException('Upload cancelled', 'AbortError');
      }
      state.uploaded = true;
      state.uploadComplete = !!session.upload_complete;
      state.uploadedBytes = Number(session.uploaded_bytes) || Math.min(CHUNK_SIZE, state.file.size);
      state.uploadTotalBytes = state.file.size;
      state.uploadError = null;
      state.maxStep = 2;
      state.uploadingInitialChunk = false;
      state.operation = null;
      if (!state.preview) await serverFrame(0);
      go(2, true);
      if (!state.uploadComplete) {
        state.uploadingBackground = true;
        renderBackgroundUploadStatus();
        state.uploadPromise = continueChunkedUpload(state.file, state.uploadedBytes, controller);
      } else {
        state.uploadController = null;
        renderBackgroundUploadStatus();
      }
      persist();
    } catch (error) {
      state.uploaded = false;
      state.uploadComplete = false;
      state.needsNewSession = true;
      state.uploadingInitialChunk = false;
      state.operation = null;
      state.uploadController = null;
      try { localStorage.removeItem(storageKey); } catch { /* Storage disabled. */ }
      state.maxStep = 1;
      go(1, true);
      if (error.name !== 'AbortError') message(t().uploadNotComplete + error.message, true);
    } finally { updateActions(); }
  }
  function quality() {
    const L = t();
    if (state.points.length !== 4) return { valid: false, text: L.qNeed4 };
    const p = state.points;
    const turns = p.map((a, i) => { const b = p[(i + 1) % 4], c = p[(i + 2) % 4]; return (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x); });
    if (!(turns.every(v => v > 0) || turns.every(v => v < 0))) return { valid: false, text: L.qCrossed };
    const area = Math.abs(p.reduce((sum, a, i) => sum + a.x * p[(i + 1) % 4].y - p[(i + 1) % 4].x * a.y, 0) / 2);
    const coverage = area / (state.width * state.height);
    return coverage < .015 ? { valid: false, text: L.qTooSmall } :
      { valid: true, text: coverage < .08 ? L.qSmallWarn : L.qGood };
  }
  function beginCalibrationEdit() {
    if (state.result && !confirm(t().confirmCalEdit)) return false;
    if (state.result) { clearResults(); state.generation++; }
    state.calibrated = false;
    state.maxStep = Math.min(state.maxStep, 2);
    return true;
  }
  function drawPoints() {
    const canvas = $('#calibration-canvas'), ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = ctx.fillStyle = '#ffe34d'; ctx.lineWidth = Math.max(3, canvas.width / 400);
    ctx.font = 'bold ' + Math.max(18, canvas.width / 45) + 'px sans-serif';
    if (state.points.length > 1) {
      ctx.beginPath(); ctx.moveTo(state.points[0].x, state.points[0].y);
      state.points.slice(1).forEach(p => ctx.lineTo(p.x, p.y));
      if (state.points.length === 4) ctx.closePath(); ctx.stroke();
    }
    const r = Math.max(18, canvas.width / 42);
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '800 ' + Math.round(r * 1.15) + 'px Heebo, sans-serif';
    state.points.forEach((p, i) => {
      ctx.beginPath();
      ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
      ctx.fillStyle = '#047857';
      ctx.fill();
      ctx.lineWidth = Math.max(2.5, r / 6);
      ctx.strokeStyle = '#ffffff';
      ctx.stroke();
      ctx.fillStyle = '#ffffff';
      ctx.fillText(String(i + 1), p.x, p.y + 1);
    });
    const guide = $('#calibration-guide');
    if (guide) guide.hidden = state.points.length > 0;
    const q = quality(); $('#point-count').textContent = t().pointCount(state.points.length);
    $('#expanded-point-count').textContent = $('#point-count').textContent;
    $('#calibration-quality').textContent = q.text; $('#calibration-quality').className = 'quality ' + (q.valid ? 'good' : 'invalid');
    persist(); updateActions();
  }
  async function saveCalibration() {
    const L = t();
    if (!state.uploaded || !quality().valid || state.pendingSeek || state.saving) return;
    if (state.result && !confirm(L.confirmCalSave)) return;
    state.saving = true; updateActions();
    try {
      await post('/sessions/' + state.sessionId + '/calibration', { points: state.points, frame_width: state.width, frame_height: state.height });
      clearResults(); state.generation++; state.calibrated = true; state.maxStep = 3;
      $('#analysis-message').textContent = L.analysisReadyTitle; $('#progress-wrap').hidden = true;
      $('#analysis-details').textContent = L.analysisDetailsReady;
      persist(); go(3, true);
    } catch (error) { message(error.message, true); }
    finally { state.saving = false; updateActions(); }
  }
  function formatLiveShotStatus(summary) {
    if (!summary || !summary.analyzed_frames) return '';
    if (currentLang === 'en') {
      if (summary.total_strokes === 0) return I18N.en.liveScanning;
      const base = I18N.en.liveStrokes(summary.total_strokes);
      return summary.paired_wall_impacts ? base + I18N.en.liveWallSuffix(summary.paired_wall_impacts) : base;
    }
    if (summary.total_strokes === 0) return 'סורק את הסרטון… טרם זוהו חבטות';
    const base = summary.total_strokes === 1
      ? 'זוהתה עד כה חבטה אחת'
      : 'זוהו עד כה ' + summary.total_strokes + ' חבטות';
    if (!summary.paired_wall_impacts) return base;
    const wallSuffix = summary.paired_wall_impacts === 1
      ? ' · פגיעת קיר אחת'
      : ' · ' + summary.paired_wall_impacts + ' פגיעות קיר';
    return base + wallSuffix;
  }
  function renderLiveShotStatus(summary) {
    const el = $('#live-shot-status');
    if (!el) return;
    const text = formatLiveShotStatus(summary);
    el.textContent = text;
    el.hidden = !text;
  }

  function cancelLiveScanLoop() {
    const ls = state.liveScan;
    const video = $('#live-scan-video');
    if (ls.rvfcHandle !== null && video && typeof video.cancelVideoFrameCallback === 'function') {
      video.cancelVideoFrameCallback(ls.rvfcHandle);
    }
    if (ls.rafHandle !== null) {
      cancelAnimationFrame(ls.rafHandle);
    }
    ls.rvfcHandle = null;
    ls.rafHandle = null;
  }

  function resetLiveScan() {
    const ls = state.liveScan;
    cancelLiveScanLoop();
    if (ls.resizeObserver) {
      ls.resizeObserver.disconnect();
      ls.resizeObserver = null;
    }
    const video = $('#live-scan-video');
    if (video) {
      video.pause();
      video.playbackRate = 1.0;
      video.removeAttribute('src');
      video.load();
    }
    const canvas = $('#live-scan-overlay');
    const ctx = canvas?.getContext('2d');
    if (ctx && canvas) ctx.clearRect(0, 0, canvas.width, canvas.height);

    ls.videoSrc = null;
    ls.overlay = null;
    ls.sortedBallFrames = [];
    ls.shotsByFrame = new Map();
    ls.scannedFrame = -1;
    ls.activeFrame = 0;
    ls.lastDrawnFrame = -1;
    ls.scanComplete = false;
    ls.buffering = true;
    ls.seekFailed = false;

    const stage = $('#live-scan-stage');
    if (stage) {
      stage.hidden = true;
      stage.classList.remove('no-video');
    }
    const loader = $('#analysis-loader');
    if (loader) loader.hidden = false;
    const panel = $('#analysis-panel');
    if (panel) panel.classList.remove('is-live-scanning');
    const badge = $('.live-scan-badge');
    if (badge) badge.classList.remove('is-done');
    renderLiveScanKpis(null);
    renderLiveScanShotFeed();
    setTextSafe('#live-scan-frame-badge', '0');
  }

  function ensureLiveScanVisible() {
    const stage = $('#live-scan-stage');
    const panel = $('#analysis-panel');
    const loader = $('#analysis-loader');
    const video = $('#live-scan-video');
    const ls = state.liveScan;
    if (!stage || !panel || !video) return;

    const liveSource = state.sourceUrl || (state.uploadComplete && state.sessionId ? '/sessions/' + state.sessionId + '/source-video' : null);
    const canAttemptVideo = state.localPreview || (!state.sourceUrl && state.uploadComplete);
    const hasPlayableVideo = !!liveSource && canAttemptVideo && !ls.seekFailed;
    stage.hidden = false;
    stage.classList.toggle('no-video', !hasPlayableVideo);
    panel.classList.add('is-live-scanning');
    if (loader) loader.hidden = hasPlayableVideo;

    if (hasPlayableVideo && ls.videoSrc !== liveSource) {
      ls.videoSrc = liveSource;
      video.src = liveSource;
    }
    if (!ls.resizeObserver && typeof ResizeObserver !== 'undefined') {
      const canvas = $('#live-scan-overlay');
      if (canvas?.parentElement) {
        ls.resizeObserver = new ResizeObserver(() => redrawLiveScanOverlay(null, true));
        ls.resizeObserver.observe(canvas.parentElement);
      }
    }
  }

  function renderLiveScanKpis(summary) {
    const L = t();
    setTextSafe('#live-kpi-strokes-label', L.liveKpiStrokesLabel);
    setTextSafe('#live-kpi-fhbh-label', L.liveKpiFhBhLabel);
    setTextSafe('#live-kpi-walls-label', L.liveKpiWallsLabel);
    setTextSafe('#live-kpi-speed-label', L.liveKpiSpeedLabel);
    setTextSafe('#live-scan-feed-title', L.liveFeedTitle);
    const badgeLabel = $('#live-scan-badge-label');
    if (badgeLabel) {
      const done = $('.live-scan-badge')?.classList.contains('is-done');
      badgeLabel.textContent = done ? L.liveScanBadgeDone : L.liveScanBadgeActive;
    }

    const strokes = summary ? Number(summary.total_strokes || 0) : 0;
    const fh = summary ? Number(summary.forehands || 0) : 0;
    const bh = summary ? Number(summary.backhands || 0) : 0;
    const walls = summary ? Number(summary.paired_wall_impacts || 0) : 0;
    const peak = summary && typeof summary.peak_ball_speed_kmh === 'number'
      ? Math.round(summary.peak_ball_speed_kmh) + (currentLang === 'en' ? ' km/h' : ' קמ"ש')
      : '—';

    setTextSafe('#live-kpi-strokes', String(strokes));
    setTextSafe('#live-kpi-fhbh', fh + ' / ' + bh);
    setTextSafe('#live-kpi-walls', String(walls));
    setTextSafe('#live-kpi-speed', peak);
  }

  function renderLiveScanShotFeed() {
    const list = $('#live-scan-shots');
    const empty = $('#live-scan-feed-empty');
    if (!list) return;
    const L = t();
    if (empty) empty.textContent = L.liveFeedEmpty;
    const ls = state.liveScan;
    const shots = Array.from(ls.shotsByFrame.values()).sort((a, b) => (b.contact_frame || 0) - (a.contact_frame || 0));
    if (empty) empty.hidden = shots.length > 0;
    const fps = Number(ls.overlay?.fps) || 30;
    const items = shots.slice(0, 30).map(shot => {
      const li = document.createElement('li');
      li.className = 'live-scan-shot-item';
      const main = document.createElement('span');
      main.className = 'live-scan-shot-main';
      const num = document.createElement('span');
      num.className = 'mono';
      num.textContent = '#' + (shot.stroke_id || '?');
      const tag = document.createElement('span');
      tag.className = 'live-scan-shot-tag' + (shot.stroke_type === 'backhand' ? ' is-bh' : '');
      tag.textContent = L.liveShotHand(shot.stroke_type);
      const timeSec = document.createElement('span');
      timeSec.className = 'muted mono';
      timeSec.textContent = ((Number(shot.contact_frame) || 0) / fps).toFixed(1) + 's';
      main.append(num, tag, timeSec);

      const meta = document.createElement('span');
      meta.className = 'live-scan-shot-meta';
      if (typeof shot.ball_speed_kmh === 'number' && shot.ball_speed_kmh > 0 && shot.ball_speed_kmh < 250) {
        meta.textContent = L.liveShotSpeed(shot.ball_speed_kmh);
      } else if (shot.wall_impact_status === 'paired') {
        meta.textContent = L.liveShotWallPaired;
      } else {
        meta.textContent = L.liveShotTracking;
      }
      li.append(main, meta);
      return li;
    });
    list.replaceChildren(...items);
  }

  function redrawLiveScanOverlay(frameOverride = null, force = false) {
    const ls = state.liveScan;
    const canvas = $('#live-scan-overlay');
    const video = $('#live-scan-video');
    if (!canvas || !ls.overlay || !window.TennisCanvasPlayer?.drawOverlayCanvas) return;
    const frameIdx = frameOverride !== null ? frameOverride : Math.max(0, ls.activeFrame);
    if (!force && frameIdx === ls.lastDrawnFrame) return;
    ls.lastDrawnFrame = frameIdx;
    window.TennisCanvasPlayer.syncCanvasBacking(canvas);
    const shots = Array.from(ls.shotsByFrame.values()).sort((a, b) => (a.contact_frame || 0) - (b.contact_frame || 0));
    const dashState = window.TennisCanvasPlayer.computeFrameDashboardState(shots, [], frameIdx);
    window.TennisCanvasPlayer.drawOverlayCanvas({
      canvas,
      overlay: ls.overlay,
      dashState,
      frameIndex: frameIdx,
      sortedBallFrames: ls.sortedBallFrames,
      fallbackWidth: video?.videoWidth || state.width,
      fallbackHeight: video?.videoHeight || state.height,
    });
  }

  function scheduleLiveScanLoop() {
    const ls = state.liveScan;
    const video = $('#live-scan-video');
    if (!video || ls.seekFailed || !ls.overlay || state.step !== 3) return;
    if (ls.rvfcHandle !== null || ls.rafHandle !== null) return;
    if (video.paused || video.ended) return;
    if (typeof video.requestVideoFrameCallback === 'function') {
      ls.rvfcHandle = video.requestVideoFrameCallback((_now, metadata) => {
        ls.rvfcHandle = null;
        syncLiveScanPlayback(metadata?.mediaTime ?? video.currentTime);
      });
    } else {
      ls.rafHandle = requestAnimationFrame(() => {
        ls.rafHandle = null;
        syncLiveScanPlayback(video.currentTime);
      });
    }
  }

  function syncLiveScanPlayback(mediaTimeOverride = null) {
    const ls = state.liveScan;
    const video = $('#live-scan-video');
    if (!video || ls.seekFailed || !ls.overlay) return;
    const cp = window.TennisCanvasPlayer;
    const fps = Number(ls.overlay.fps) || 30;
    const total = Math.max(Number(ls.overlay.total_frames) || 0, ls.scannedFrame + 1, 1);
    const mediaTime = mediaTimeOverride !== null ? mediaTimeOverride : video.currentTime;
    const playFrame = cp?.frameIndexFromMediaTime
      ? cp.frameIndexFromMediaTime(mediaTime, fps, total)
      : Math.max(0, Math.min(total - 1, Math.round((Number(mediaTime) || 0) * fps)));

    const frontier = ls.scanComplete ? total - 1 : ls.scannedFrame;
    const lead = frontier - playFrame;

    if (state.step === 3 && video.readyState >= 2) {
      if (!ls.scanComplete && ls.buffering) {
        if (lead >= 8) {
          ls.buffering = false;
          video.muted = true;
          video.playbackRate = lead >= 45 ? 1.15 : (lead >= 18 ? 1.0 : 0.9);
          video.play().then(() => scheduleLiveScanLoop()).catch(() => {});
        }
      } else if (!ls.scanComplete && lead <= 1) {
        if (!video.paused) video.pause();
        ls.buffering = true;
        cancelLiveScanLoop();
      } else {
        const targetRate = ls.scanComplete
          ? 1.0
          : (lead >= 45 ? 1.15 : (lead >= 14 ? 1.0 : 0.88));
        if (Math.abs((video.playbackRate || 1) - targetRate) > 0.04) {
          video.playbackRate = targetRate;
        }
        if (video.paused && !video.ended) {
          video.muted = true;
          video.play().then(() => scheduleLiveScanLoop()).catch(() => {});
        }
      }
    }

    const drawFrame = Math.max(0, Math.min(playFrame, Math.max(0, frontier)));
    ls.activeFrame = drawFrame;
    setTextSafe('#live-scan-frame-badge', ls.overlay.total_frames > 0 ? `${drawFrame + 1} / ${total}` : `${drawFrame + 1}`);
    redrawLiveScanOverlay(drawFrame);

    if (!video.paused && !video.ended && state.step === 3) {
      scheduleLiveScanLoop();
    }
  }

  function applyLiveFrameBatch(batch) {
    if (!batch || !Array.isArray(batch.frames) || !batch.frames.length) return;
    const ls = state.liveScan;
    if (!ls.overlay) {
      ls.overlay = {
        fps: batch.fps || 30,
        frame_width: batch.frame_width || state.width || 1280,
        frame_height: batch.frame_height || state.height || 720,
        total_frames: batch.total_frames || 0,
        wall_points: batch.wall_points || [],
        wall_inverse_matrix: batch.wall_inverse_matrix || [],
        pose_connections: batch.pose_connections || [],
        ball_xy: {},
        poses: {},
      };
    } else {
      if (batch.fps) ls.overlay.fps = batch.fps;
      if (batch.frame_width) ls.overlay.frame_width = batch.frame_width;
      if (batch.frame_height) ls.overlay.frame_height = batch.frame_height;
      if (batch.total_frames) ls.overlay.total_frames = Math.max(ls.overlay.total_frames || 0, batch.total_frames);
      if (batch.wall_points?.length) ls.overlay.wall_points = batch.wall_points;
      if (batch.wall_inverse_matrix?.length) ls.overlay.wall_inverse_matrix = batch.wall_inverse_matrix;
      if (batch.pose_connections?.length) ls.overlay.pose_connections = batch.pose_connections;
    }

    let maxIdx = ls.scannedFrame;
    let addedBall = false;
    for (const sample of batch.frames) {
      const idx = Number(sample.frame_index);
      if (!Number.isFinite(idx) || idx < 0) continue;
      if (idx > maxIdx) maxIdx = idx;
      if (Array.isArray(sample.ball_xy) && sample.ball_xy.length === 2) {
        const key = String(idx);
        if (!ls.overlay.ball_xy[key]) addedBall = true;
        ls.overlay.ball_xy[key] = sample.ball_xy;
      }
      if (Array.isArray(sample.pose)) {
        ls.overlay.poses[String(idx)] = sample.pose;
      }
    }
    ls.scannedFrame = maxIdx;
    if (addedBall) {
      ls.sortedBallFrames = Object.keys(ls.overlay.ball_xy).map(Number).filter(Number.isFinite).sort((a, b) => a - b);
    }
    ensureLiveScanVisible();
    renderLiveScanKpis(state.liveSummary);
    syncLiveScanPlayback();
  }

  function applyLiveEvents(events) {
    if (!Array.isArray(events) || !events.length) return;
    const ls = state.liveScan;
    for (const ev of events) {
      if (ev.action === 'removed') {
        ls.shotsByFrame.delete(ev.contact_frame);
      } else if (ev.shot) {
        ls.shotsByFrame.set(ev.contact_frame, ev.shot);
      }
    }
    ensureLiveScanVisible();
    renderLiveScanShotFeed();
    redrawLiveScanOverlay(ls.activeFrame, true);
  }
  function renderCoachInsights(result) {
    const L = t();
    const limitations = $('#result-limitations');
    const noImpacts = result.summary?.valid_wall_impacts === 0;
    limitations.hidden = !noImpacts;
    limitations.textContent = noImpacts ? L.noImpactsMsg : '';
    const tips = document.createElement('ul'); tips.className = 'coach-tips';
    window.tennisCoachInsights(result, currentLang).forEach(text => {
      const item = document.createElement('li');
      const copy = document.createElement('span'); copy.textContent = text;
      item.append(copy); tips.append(item);
    });
    const nodes = [tips];
    const seq = typeof window.tennisCoachInsights?.sequenceSummary === 'function'
      ? window.tennisCoachInsights.sequenceSummary(result, currentLang)
      : null;
    if (seq && (seq.rallyCount > 0 || seq.insights.length > 0)) {
      const box = document.createElement('div');
      box.className = 'coach-sequence';
      const head = document.createElement('div');
      head.className = 'coach-sequence-head';
      const title = document.createElement('h3');
      title.className = 'coach-sequence-title';
      title.textContent = L.sequenceTitle;
      head.append(title);
      if (seq.rallyCount > 0) {
        const badges = document.createElement('div');
        badges.className = 'coach-sequence-badges';
        const pillTexts = [L.sequenceRallies(seq.rallyCount)];
        if (seq.longestRally > 0) pillTexts.push(L.sequenceLongest(seq.longestRally));
        if (seq.rallyCount >= 2 && seq.avgRally > 0) pillTexts.push(L.sequenceAvg(seq.avgRally));
        pillTexts.forEach(text => {
          const pill = document.createElement('span');
          pill.className = 'coach-sequence-pill';
          pill.textContent = text;
          badges.append(pill);
        });
        head.append(badges);
      }
      box.append(head);
      if (seq.insights.length > 0) {
        const list = document.createElement('ul');
        list.className = 'coach-sequence-list';
        seq.insights.forEach(entry => {
          const li = document.createElement('li');
          li.textContent = entry.text;
          list.append(li);
        });
        box.append(list);
      }
      nodes.push(box);
    }
    $('#coach-copy').replaceChildren(...nodes);
  }
  async function startAnalysis() {
    if (state.jobBusy || state.busy || !state.calibrated) return;
    state.busy = true; state.creating = true; updateActions();
    state.render = !state.localPreview;
    try {
      await post('/sessions/' + state.sessionId + '/analyze', { render_video: state.render, reuse_detections: true });
      clearResults(); state.generation++; state.jobBusy = true;
      state.liveSummary = null; renderLiveShotStatus(null);
      $('#progress-wrap').hidden = false; $('#progress').value = 0; $('#progress-value').textContent = '0%';
      $('#analysis-message').textContent = t().analysisStarted;
      message(t().analysisCancelHint);
      persist(); listen();
    } catch (error) { message(error.message, true); }
    finally { state.busy = false; state.creating = false; updateActions(); }
  }
  function listen() {
    stopEvents();
    const sessionId = state.sessionId;
    state.events = new EventSource('/sessions/' + sessionId + '/events');
    state.events.onmessage = event => {
      if (sessionId === state.sessionId) handleProgress(JSON.parse(event.data)).catch(e => { message(e.message, true); updateActions(); });
    };
    state.events.onerror = () => {
      message(t().sseDisconnected);
      if (!state.polling) state.polling = setInterval(async () => {
        try {
          const session = await (await request('/sessions/' + sessionId)).json();
          if (sessionId === state.sessionId && session.progress) await handleProgress(session.progress);
        } catch { /* EventSource also reconnects automatically. */ }
      }, 3000);
    };
  }
  async function handleProgress(update) {
    const L = t();
    const labels = L.stageLabels;
    $('#progress').value = update.progress;
    $('#progress-value').textContent = Math.round(update.progress) + '%';
    $('#progress-stage').textContent = labels[update.stage] || L.stageProgressDefault;
    $('#analysis-message').textContent = labels[update.stage] || L.analyzingVideoDefault;
    if (update.stage === 'setup' || (update.stage === 'analysis' && update.message === 'Preparing first frame')) {
      $('#analysis-details').textContent = L.setupDetails;
    } else if (update.stage === 'analysis') {
      const frame = /^Detecting frame (\d+)$/.exec(update.message || '');
      $('#analysis-details').textContent = frame ? L.frameDetails(frame[1]) : L.scanningDetails;
    }
    if (update.live_summary) {
      state.liveSummary = update.live_summary;
      renderLiveShotStatus(update.live_summary);
      if (!$('#live-scan-stage')?.hidden) {
        renderLiveScanKpis(update.live_summary);
      }
    }
    if (update.live_events?.length) {
      applyLiveEvents(update.live_events);
    }
    if (update.live_frames) {
      applyLiveFrameBatch(update.live_frames);
    }
    if (['results_ready', 'rendering'].includes(update.stage) || update.status === 'completed') {
      state.liveScan.scanComplete = true;
      state.liveScan.buffering = false;
      syncLiveScanPlayback();
      const badge = $('.live-scan-badge');
      if (badge && !badge.classList.contains('is-done')) {
        badge.classList.add('is-done');
        setTextSafe('#live-scan-badge-label', t().liveScanBadgeDone);
      }
    }
    if (['results_ready', 'rendering'].includes(update.stage)) {
      state.resultExpected = true;
      if (state.exportingMp4 && update.stage === 'rendering') {
        const exportPct = Math.max(5, Math.min(99, Math.round(((Number(update.progress) || 70) - 70) / 0.29)));
        setDownloadUiState('preparing', exportPct, L.preparingMp4Pct(exportPct));
      }
      await loadResult();
    }
    if (update.status === 'completed') {
      state.resultExpected = true;
      state.jobBusy = false; state.cancelling = false;
      const wasExporting = state.exportingMp4;
      state.exportingMp4 = false;
      state.videoReady = state.render || wasExporting || state.videoReady;
      stopEvents(); updateActions(); await loadResult(); updateVideoState();
      if (wasExporting) {
        setDownloadUiState('ready', 100, L.mp4Ready);
        triggerVideoDownload('/sessions/' + state.sessionId + '/bundle?lang=' + encodeURIComponent(currentLang));
        setTimeout(() => { if (!state.exportingMp4) setDownloadUiState('idle'); }, 3500);
      }
    } else if (['failed', 'cancelled'].includes(update.status)) {
      state.jobBusy = false; state.cancelling = false; state.exportingMp4 = false; stopEvents();
      setDownloadUiState('idle');
      if (state.result) {
        updateVideoState();
        $('#result-state').textContent = L.dataAvailableVideoFail;
        $('#analysis-message').textContent = L.dataAvailableTitle;
      }
      message(state.result ? L.resultsSavedMsg :
        update.status === 'cancelled' ? L.analysisCancelledMsg : (update.error?.message || L.analysisFailedMsg), update.status === 'failed');
    }
    updateActions();
  }
  async function loadResult() {
    if (state.result) return;
    if (state.loadingResult) return state.loadingResult;
    const generation = state.generation;
    state.loadingResult = (async () => {
      const signal = typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined;
      const [resultResp, overlaySettled] = await Promise.all([
        request('/sessions/' + state.sessionId + '/result', { signal }),
        Promise.allSettled([request('/sessions/' + state.sessionId + '/overlay', { signal }).then(r => r.json())]),
      ]);
      const result = await resultResp.json();
      if (generation !== state.generation) return;
      state.result = result;
      state.overlay = overlaySettled[0]?.status === 'fulfilled' ? overlaySettled[0].value : null;
      state.maxStep = 4;
      renderCoachInsights(result);
      updateVideoState();
      $('#analysis-details').textContent = state.livePlayerActive
        ? t().insightsLiveReady
        : t().insightsVideoPending;
      updateActions(); persist();
    })();
    try { await state.loadingResult; } finally { state.loadingResult = null; }
  }
  function updateVideoState() {
    if (!state.result) return;
    const L = t();
    const video = $('#result-video'), download = $('#download-video');
    const stage = $('#live-player-stage');
    const overlayCanvas = $('#result-overlay-canvas'), dashCanvas = $('#result-dashboard-canvas');
    const liveSource = state.sourceUrl || (state.uploadComplete ? '/sessions/' + state.sessionId + '/source-video' : null);
    const canUseLiveCanvas = !!state.overlay && !!liveSource && !!window.TennisCanvasPlayer && (!state.render || !state.videoReady);

    if (canUseLiveCanvas) {
      stage.hidden = false;
      overlayCanvas.hidden = false;
      dashCanvas.hidden = false;
      video.hidden = false;
      $('#video-placeholder').hidden = true;
      if (video.dataset.kind !== 'source' || video.getAttribute('src') !== liveSource) {
        video.dataset.kind = 'source';
        video.src = liveSource;
      }
      if (!state.canvasPlayer) {
        state.canvasPlayer = new window.TennisCanvasPlayer.TennisCanvasPlayer({
          video,
          overlayCanvas,
          dashboardCanvas: dashCanvas,
          result: state.result,
          overlay: state.overlay,
        });
      }
      state.livePlayerActive = true;
      download.hidden = false;
      if (state.videoReady) {
        download.href = '/sessions/' + state.sessionId + '/bundle?lang=' + encodeURIComponent(currentLang);
        download.setAttribute('download', 'tennis-ai-coach-session.zip');
      } else {
        download.href = '#';
        download.removeAttribute('download');
      }
      if (!state.exportingMp4) setDownloadUiState('idle');
      return;
    }

    destroyCanvasPlayer();
    download.hidden = !state.videoReady;
    if (state.videoReady) {
      download.href = '/sessions/' + state.sessionId + '/bundle?lang=' + encodeURIComponent(currentLang);
      download.setAttribute('download', 'tennis-ai-coach-session.zip');
      stage.hidden = false;
      overlayCanvas.hidden = true;
      dashCanvas.hidden = true;
      if (video.dataset.kind !== 'annotated') {
        video.dataset.kind = 'annotated'; video.src = '/sessions/' + state.sessionId + '/video';
      }
      video.hidden = false; $('#video-placeholder').hidden = true;
      if (!state.exportingMp4) setDownloadUiState('idle');
    } else {
      download.removeAttribute('href');
      download.removeAttribute('download');
      stage.hidden = true;
      video.hidden = true; $('#video-placeholder').hidden = false;
      $('#video-placeholder').textContent = (state.render || state.exportingMp4) && state.jobBusy ?
        L.placeholderPending :
        L.placeholderNone;
      if (!state.exportingMp4) setDownloadUiState('idle');
    }
  }
  function setDownloadUiState(mode, pct = 0, statusText = '') {
    const L = t();
    const dl = $('#download-video');
    const icon = dl?.querySelector('.download-icon');
    const label = dl?.querySelector('.download-label');
    const track = $('#download-progress-track');
    const fill = $('#download-progress-fill');
    const stateEl = $('#result-state');
    if (!dl) return;
    if (mode === 'preparing') {
      dl.setAttribute('aria-busy', 'true');
      dl.classList.remove('is-ready');
      dl.style.setProperty('--dl-pct', (pct > 0 ? pct : 12) + '%');
      if (label) label.textContent = pct > 0 ? L.preparingMp4Pct(pct) : L.preparingMp4;
      if (track) track.hidden = false;
      if (fill) {
        fill.classList.toggle('is-indeterminate', pct <= 0);
        fill.style.width = pct > 0 ? pct + '%' : '';
      }
      if (stateEl) stateEl.textContent = statusText || L.preparingMp4;
      return;
    }
    dl.removeAttribute('aria-busy');
    dl.style.removeProperty('--dl-pct');
    if (track) track.hidden = true;
    if (fill) { fill.classList.remove('is-indeterminate'); fill.style.width = '0%'; }
    if (mode === 'ready') {
      dl.classList.add('is-ready');
      if (label) label.textContent = L.downloadVideo;
      if (stateEl) stateEl.textContent = statusText || L.mp4Ready;
      return;
    }
    dl.classList.remove('is-ready');
    if (label) label.textContent = L.downloadVideo;
    if (stateEl) stateEl.textContent = statusText;
  }
  function triggerVideoDownload(url) {
    const frame = document.createElement('iframe');
    frame.style.display = 'none';
    frame.setAttribute('aria-hidden', 'true');
    frame.src = url;
    document.body.append(frame);
    setTimeout(() => frame.remove(), 60000);
  }
  async function requestOnDemandRender() {
    if (state.exportingMp4) return;
    if (state.jobBusy) {
      setDownloadUiState('preparing', 0, t().preparingMp4);
      listen();
      return;
    }
    state.exportingMp4 = true;
    setDownloadUiState('preparing', 0, t().preparingMp4);
    try {
      const progress = await post('/sessions/' + state.sessionId + '/render', {});
      if (progress && progress.status === 'completed') {
        await handleProgress(progress);
        return;
      }
      state.jobBusy = true;
      listen();
    } catch (error) {
      state.exportingMp4 = false;
      setDownloadUiState('idle');
      message(error.message, true);
    }
  }
  function openWidePlayer() {
    if (!state.videoReady && !state.livePlayerActive) return;
    const dialog = $('#wide-player'), video = $('#result-video'), stage = $('#live-player-stage');
    if (!dialog.open) {
      dialog.showModal();
      $('#wide-video-host').append(stage);
      state.canvasPlayer?.resize();
    }
    video.play().catch(() => { $('#result-state').textContent = t().pressPlay; });
  }
  async function back() {
    if (state.uploadingInitialChunk) {
      state.operation?.abort();
      abortPartialUpload();
      // An aborted HTTP request may still finish server-side: use a fresh session on retry.
      state.uploaded = false; state.uploadComplete = false; state.needsNewSession = true;
      state.uploadedBytes = 0; state.uploadTotalBytes = 0; state.uploadError = null;
      renderBackgroundUploadStatus();
      message(t().uploadAbortedMsg);
      state.file = null; $('#video-file').value = '';
      try { localStorage.removeItem(storageKey); } catch { /* Storage disabled. */ }
      return;
    }
    if (state.jobBusy && state.step === 3) {
      if (state.cancelling) return;
      state.cancelling = true; updateActions();
      try { await request('/sessions/' + state.sessionId + '/cancel', { method: 'POST' }); }
      catch (error) { state.cancelling = false; message(error.message, true); updateActions(); }
      return;
    }
    if (state.step === 4 && state.jobBusy) go(3);
    else go(state.step - 1);
  }
  async function next() {
    if ($('#wizard-next').disabled) return;
    const L = t();
    if (state.step === 1) await upload();
    else if (state.step === 2) await saveCalibration();
    else if (state.step === 3) {
      if (state.resultExpected && !state.result) {
        try { await loadResult(); } catch (e) { message(e.message, true); return; }
      }
      if (state.result) go(4); else await startAnalysis();
    }
    else if (state.step === 4) {
      if (!confirm(L.confirmNewSession)) return;
      abortPartialUpload();
      stopEvents(); clearResults(); releaseSource(); state.generation++;
      Object.assign(state, {
        sessionId: null, settings: null, file: null, uploaded: false,
        uploadComplete: false, uploadedBytes: 0, uploadTotalBytes: 0, uploadError: null,
        calibrated: false, maxStep: 1, points: []
      });
      renderBackgroundUploadStatus();
      $('#video-file').value = ''; $('#file-details').textContent = L.noVideoYet;
      $('#upload-status').textContent = L.uploadStatusReset;
      if (sessionBadge) sessionBadge.textContent = L.newSessionBadge;
      try { localStorage.removeItem(storageKey); } catch { /* Storage disabled. */ }
      go(1, true);
    }
  }
  async function restore() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(storageKey)); } catch { return; }
    if (!saved?.sessionId) return;
    const L = t();
    try {
      const session = await (await request('/sessions/' + saved.sessionId)).json();
      state.sessionId = session.session_id;
      state.settings = { handedness: session.handedness, wall_distance_m: session.wall_distance_m };
      $('#handedness').value = session.handedness; $('#wall-distance').value = session.wall_distance_m;
      if (sessionBadge) sessionBadge.textContent = L.badgeHand(session.handedness) + ' · ' + session.wall_distance_m + ' ' + L.badgeUnit;
      state.uploaded = session.video_uploaded;
      state.uploadComplete = !!session.upload_complete;
      state.uploadedBytes = Number(session.uploaded_bytes) || 0;
      state.uploadTotalBytes = Number(session.upload_total_bytes) || 0;
      if (state.uploaded && !state.uploadComplete) {
        state.uploaded = false;
        state.needsNewSession = true;
        state.calibrated = false;
        state.maxStep = 1;
        $('#file-details').textContent = L.prevUploadInterrupted;
        go(1, true);
        message(L.prevUploadInterruptedMsg, true);
        return;
      }
      if (state.uploaded) $('#file-details').textContent = L.alreadyUploadedDetails;
      state.calibrated = session.calibration_complete && saved.calibrated !== false;
      state.points = saved.points || []; state.width = saved.width || 0; state.height = saved.height || 0;
      state.render = saved.render !== false;
      state.maxStep = state.calibrated ? 3 : state.uploaded ? 2 : 1;
      state.jobBusy = ['running', 'queued'].includes(session.status);
      if (session.status === 'failed' && session.progress?.error?.code === 'Interrupted') {
        message(L.interruptedAnalysisMsg, true);
      }
      if (session.result_url && saved.calibrated !== false) {
        state.videoReady = session.status === 'completed' && !!session.video_url;
        await loadResult(); go(4, true);
      } else if (state.calibrated) go(3, true);
      else if (state.uploaded) { go(2, true); await serverFrame(0, true); }
      else { go(1, true); message(L.sessionRestoredSelectFile); }
      if (state.jobBusy) {
        $('#progress-wrap').hidden = false;
        if (session.progress?.live_summary) {
          state.liveSummary = session.progress.live_summary;
          renderLiveShotStatus(session.progress.live_summary);
        }
        listen();
      }
    } catch { message(L.restoreFailedMsg); }
    finally { updateActions(); }
  }

  const liveScanVideoEl = $('#live-scan-video');
  if (liveScanVideoEl) {
    liveScanVideoEl.addEventListener('loadeddata', () => {
      syncLiveScanPlayback();
    });
    liveScanVideoEl.addEventListener('canplay', () => {
      syncLiveScanPlayback();
    });
    liveScanVideoEl.addEventListener('ended', () => {
      cancelLiveScanLoop();
      const ls = state.liveScan;
      if (ls.overlay) {
        const total = Math.max(Number(ls.overlay.total_frames) || 0, ls.scannedFrame + 1, 1);
        const endIdx = total - 1;
        ls.activeFrame = endIdx;
        setTextSafe('#live-scan-frame-badge', ls.overlay.total_frames > 0 ? `${endIdx + 1} / ${total}` : `${endIdx + 1}`);
        redrawLiveScanOverlay(endIdx, true);
      }
    });
    liveScanVideoEl.addEventListener('error', () => {
      cancelLiveScanLoop();
      const ls = state.liveScan;
      ls.seekFailed = true;
      if (!$('#live-scan-stage')?.hidden) {
        $('#live-scan-stage').classList.add('no-video');
        if ($('#analysis-loader')) $('#analysis-loader').hidden = false;
      }
    });
  }

  $('#session-form').addEventListener('submit', event => { event.preventDefault(); upload(); });
  $('#wizard-next').addEventListener('click', next);
  $('#wizard-back').addEventListener('click', back);
  document.querySelectorAll('[data-step]').forEach(button => button.addEventListener('click', () => go(Number(button.dataset.step))));
  $('#video-file').addEventListener('change', event => chooseFile(event.target.files[0]).catch(e => message(e.message, true)));
  const dropzone = $('#upload-dropzone');
  if (dropzone) {
    dropzone.addEventListener('click', event => {
      if (!event.target.closest('label.file-label') && event.target !== $('#video-file')) {
        $('#video-file')?.click();
      }
    });
    dropzone.addEventListener('dragenter', event => { event.preventDefault(); dropzone.classList.add('is-dragover'); });
    dropzone.addEventListener('dragover', event => {
      event.preventDefault();
      if (event.dataTransfer) event.dataTransfer.dropEffect = 'copy';
      dropzone.classList.add('is-dragover');
    });
    dropzone.addEventListener('dragleave', event => {
      if (!dropzone.contains(event.relatedTarget)) dropzone.classList.remove('is-dragover');
    });
    dropzone.addEventListener('drop', event => {
      event.preventDefault();
      dropzone.classList.remove('is-dragover');
      const files = event.dataTransfer?.files;
      const dropped = files?.[0];
      // Keep the visible native file picker in sync with the application state.
      // Without this, it continues to say that no file was selected after a drop.
      if (dropped) {
        try { $('#video-file').files = files; } catch { /* Some browsers disallow assignment. */ }
      }
      if (dropped) chooseFile(dropped).catch(e => message(e.message, true));
      else message('יש לגרור קובץ וידאו מהמחשב. גרירת קישור או סרטון מתוך YouTube אינה מעבירה קובץ.', true);
    });
  }
  $('#reset-points').addEventListener('click', () => {
    if (!beginCalibrationEdit()) return;
    state.points = []; drawPoints();
  });
  $('#calibration-canvas').addEventListener('click', event => {
    if (!state.preview || state.pendingSeek || state.points.length >= 4) return;
    const rect = event.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    if (!beginCalibrationEdit()) return;
    state.points.push({ x: (event.clientX - rect.left) * state.width / rect.width, y: (event.clientY - rect.top) * state.height / rect.height });
    state.calibrated = false; drawPoints();
  });
  $('#calibration-time').addEventListener('input', event => {
    if (!beginCalibrationEdit()) { event.target.value = $('#source-video').currentTime; return; }
    const seconds = Number(event.target.value); $('#frame-time').textContent = time(seconds);
    clearTimeout(state.seekTimer); state.pendingSeek = true; state.seekTarget = seconds; updateActions();
    state.seekTimer = setTimeout(async () => {
      if (state.localPreview) {
        const video = $('#source-video'); video.pause();
        if (Math.abs(video.currentTime - seconds) < .001) { state.pendingSeek = false; state.seekTarget = null; updateActions(); }
        else video.currentTime = seconds;
      } else { try { await serverFrame(seconds); } catch (e) { message(e.message, true); } }
    }, 120);
  });
  $('#source-video').addEventListener('seeked', () => {
    if (!state.pendingSeek || state.seekTarget === null || Math.abs($('#source-video').currentTime - state.seekTarget) > .04) return;
    state.displayedTime = $('#source-video').currentTime;
    state.pendingSeek = false; state.seekTarget = null; state.points = []; state.calibrated = false; drawPoints();
  });
  $('#result-video').addEventListener('click', event => {
    if (!state.videoReady && !state.livePlayerActive) return;
    const video = $('#result-video');
    const rect = video.getBoundingClientRect();
    const onControlsBar = rect.height > 0 && (rect.bottom - event.clientY) <= 44;
    if (!$('#wide-player').open) {
      if (!onControlsBar || video.paused) {
        event.preventDefault();
        openWidePlayer();
      }
    } else if (!onControlsBar) {
      if (video.paused) video.play().catch(() => { });
    }
  });
  $('#result-dashboard-canvas').addEventListener('click', () => {
    if (!state.livePlayerActive) return;
    if (!$('#wide-player').open) openWidePlayer();
  });
  $('#result-video').addEventListener('error', () => {
    const L = t();
    if (state.livePlayerActive) {
      destroyCanvasPlayer();
      state.render = true;
      $('#live-player-stage').hidden = true;
      $('#video-placeholder').hidden = false;
      $('#video-placeholder').textContent = L.browserCodecFallback;
      if (state.videoReady) {
        updateVideoState();
      } else {
        post('/sessions/' + state.sessionId + '/render', {})
          .then(() => { state.jobBusy = true; listen(); updateActions(); })
          .catch(err => { $('#result-state').textContent = err.message; });
      }
      return;
    }
    if (!state.videoReady) return;
    $('#result-state').textContent = L.cannotPlayInBrowser;
  });
  $('#download-video').addEventListener('click', event => {
    if (!state.videoReady) {
      event.preventDefault();
      requestOnDemandRender();
    }
  });
  $('#close-wide-player').addEventListener('click', () => {
    $('#result-video').pause(); $('#wide-player').close();
  });
  $('#wide-player').addEventListener('cancel', () => $('#result-video').pause());
  $('#wide-player').addEventListener('close', () => {
    const video = $('#result-video'), stage = $('#live-player-stage'); video.pause();
    $('#result-video-home').prepend(stage);
    state.canvasPlayer?.resize();
    if (state.step === 4 && (state.videoReady || state.livePlayerActive)) video.focus({ preventScroll: true });
  });
  $('#help-button').addEventListener('click', () => {
    $('#help-copy').textContent = t().helpSteps[state.step - 1]; $('#help-dialog').showModal();
  });
  expandCalibration?.addEventListener('click', () => {
    $('#expanded-host').append($('#calibration-viewport'));
    $('#calibration-dialog').showModal(); fitCalibration();
  });
  $('#calibration-dialog').addEventListener('close', () => {
    $('#calibration-panel').prepend($('#calibration-viewport')); fitCalibration();
    expandCalibration?.focus({ preventScroll: true });
  });
  function applyStaticTranslations() {
    const L = t();
    document.documentElement.lang = currentLang;
    document.documentElement.dir = currentLang === 'en' ? 'ltr' : 'rtl';
    document.title = L.docTitle;
    const setText = (sel, val) => { const el = $(sel); if (el) el.textContent = val; };
    const setAttr = (sel, attr, val) => { const el = $(sel); if (el) el.setAttribute(attr, val); };
    setText('.skip-link', L.skipLink);
    setAttr('.brand', 'aria-label', L.brandAria);
    setText('.brand small', L.brandSubtitle);
    setAttr('.app-header nav', 'aria-label', L.navAria);
    setText('#lang-toggle', L.langToggleText);
    setAttr('#lang-toggle', 'aria-label', L.langToggleAria);
    setText('#help-button', L.helpBtn);
    setAttr('.app-hero-header', 'aria-label', L.heroAria);
    setText('.hero-kicker', L.heroKicker);
    setText('.app-hero-title', L.heroTitle);
    setText('.app-hero-lead', L.heroLead);
    if (!state.loadingDemo) setText('#demo-launch-btn .hero-demo-label', L.demoBtnText);
    setText('#gallery-heading', L.galleryHeading);
    setText('#gallery-subheading', L.gallerySubheading);
    setText('.gallery-filter-btn[data-filter="all"]', L.galleryFilterAll);
    setText('.gallery-filter-btn[data-filter="outdoor"]', L.galleryFilterOutdoor);
    setText('.gallery-filter-btn[data-filter="indoor"]', L.galleryFilterIndoor);
    setText('#preview-try-own-btn', L.galleryCtaBtn);
    setAttr('#close-preview-dialog', 'aria-label', L.galleryCloseAria);
    if (typeof renderGallery === 'function') renderGallery(activeGalleryFilter);
    setAttr('.step-navigation', 'aria-label', L.stepsAria);
    setAttr('#session-form', 'aria-label', L.formAria);
    setText('.setup-form-intro h3', L.formTitle);
    setText('.setup-form-intro p', L.formSub);
    setText('label[for="handedness"]', L.handednessLabel);
    setText('#handedness option[value="right"]', L.handRightOpt);
    setText('#handedness option[value="left"]', L.handLeftOpt);
    const handHelp = $('#handedness')?.parentElement?.querySelector('.field-help');
    if (handHelp) handHelp.textContent = L.handHelp;
    setText('label[for="wall-distance"]', L.distanceLabel);
    setText('#distance-help', L.distanceHelp);
    setText('#session-form button[type="submit"]', L.submitHidden);
    setText('.upload-step-label', L.uploadStepLabel);
    setText('#upload-dropzone h3', L.uploadHeading);
    setText('.upload-sub', L.uploadSub);
    const chips = document.querySelectorAll('.upload-format-chips .chip');
    if (chips[1]) chips[1].textContent = L.chipDuration;
    if (chips[2]) chips[2].textContent = L.chipSize;
    const chooseBtnSpan = $('.upload-action-btn > span:nth-child(2)');
    if (chooseBtnSpan) chooseBtnSpan.textContent = L.chooseVideoBtn;
    if (!state.file && !state.uploaded) setText('#file-details', L.noVideoYet);
    setAttr('.filming-tip', 'aria-label', L.tipAria);
    setText('.filming-tip strong', L.tipStrong);
    setText('.filming-tip p', L.tipBody);
    if (!state.file && !state.uploaded) setText('#upload-status', L.uploadStatusInit);
    else if (state.file && !state.uploaded && !state.localPreview) setText('#upload-status', L.videoSelectedStatus);
    if (state.uploaded && !state.file) setText('#file-details', L.alreadyUploadedDetails);
    setAttr('#source-frame', 'alt', L.sourceFrameAlt);
    setAttr('#calibration-canvas', 'aria-label', L.calCanvasAria);
    setText('#preview-placeholder', L.previewPlaceholder);
    setText('#calibration-instructions', L.calInstructions);
    setText('.cal-guide-caption', currentLang === 'en' ? 'Click the 4 wall corners in order' : 'לחצו על 4 פינות הקיר לפי הסדר');
    const fpLabel = $('.frame-picker');
    if (fpLabel?.firstChild?.nodeType === 3) fpLabel.firstChild.nodeValue = L.framePickerLabel;
    setText('#reset-points', L.resetBtn);
    setText('#point-count', L.pointCount(state.points.length));
    setText('#expanded-point-count', L.pointCount(state.points.length));
    if (!state.preview) setText('#calibration-quality', L.calQualityInit);
    setText('#progress-stage', L.progressWaiting);
    setAttr('#progress', 'aria-label', L.progressAria);
    setAttr('#result-dashboard-canvas', 'aria-label', L.dashAria);
    if (!state.result) setText('#video-placeholder', L.videoPlaceholderInit);
    const dlLabel = $('#download-video .download-label');
    if (dlLabel && !state.exportingMp4) dlLabel.textContent = L.downloadVideo;
    setText('#coach-title', L.coachTitle);
    setText('#wide-player-title', L.widePlayerTitle);
    setText('#help-title', L.helpTitle);
    const navResearch = $('#research-nav-link');
    if (navResearch) {
      navResearch.textContent = L.researchNavText;
      navResearch.setAttribute('href', L.researchHref);
    }
    const rLink = $('#help-dialog .research-link');
    if (rLink) {
      rLink.textContent = L.researchLink;
      rLink.setAttribute('href', L.researchHref);
    }
    setText('#help-dialog button.primary', L.helpBackBtn);
    setText('#expanded-title', L.expandedTitle);
    setText('#calibration-dialog button.primary', L.expandedBackBtn);
    if (sessionBadge && state.settings) {
      sessionBadge.textContent = L.badgeHand(state.settings.handedness) + ' · ' + state.settings.wall_distance_m + ' ' + L.badgeUnit;
    }
  }
  function setLanguage(lang) {
    currentLang = lang === 'en' ? 'en' : 'he';
    try { localStorage.setItem(LANG_STORAGE_KEY, currentLang); } catch { /* ignore */ }
    applyStaticTranslations();
    renderBackgroundUploadStatus();
    renderLiveShotStatus(state.liveSummary);
    renderLiveScanKpis(state.liveSummary);
    renderLiveScanShotFeed();
    const L = t();
    if (!state.jobBusy && !state.result) {
      setTextSafe('#analysis-message', L.analysisReadyTitle);
      setTextSafe('#analysis-details', L.analysisReadyDetails);
    }
    if (state.result) {
      renderCoachInsights(state.result);
      updateVideoState();
    }
    if ($('#help-dialog')?.open) {
      $('#help-copy').textContent = L.helpSteps[state.step - 1];
    }
    renderStepHeader();
    if (state.step === 2) {
      drawPoints();
      message(L.step2Msg);
    }
    updateActions();
  }
  function setTextSafe(sel, val) { const el = $(sel); if (el) el.textContent = val; }
  async function launchDemoSession() {
    if (state.loadingDemo || state.creating || state.saving) return;
    const L = t();
    const btn = $('#demo-launch-btn');
    const label = $('#demo-launch-btn .hero-demo-label');
    state.loadingDemo = true;
    if (btn) { btn.disabled = true; btn.setAttribute('aria-busy', 'true'); }
    if (label) label.textContent = L.demoBtnLoading;
    try {
      if (state.uploadingInitialChunk || state.bgUploadActive) {
        state.operation?.abort();
        abortPartialUpload();
      }
      clearResults();
      releaseSource();
      const session = await (await post('/demo/session', {})).json();
      state.sessionId = session.session_id;
      state.settings = { handedness: session.handedness, wall_distance_m: session.wall_distance_m };
      $('#handedness').value = session.handedness;
      $('#wall-distance').value = session.wall_distance_m;
      if (sessionBadge) {
        sessionBadge.textContent = L.badgeHand(session.handedness) + ' · ' + session.wall_distance_m + ' ' + L.badgeUnit;
      }
      state.uploaded = true;
      state.uploadComplete = true;
      state.uploadedBytes = Number(session.uploaded_bytes) || 0;
      state.uploadTotalBytes = Number(session.upload_total_bytes) || 0;
      state.uploadError = null;
      state.needsNewSession = false;
      state.calibrated = true;
      state.render = false;
      state.videoReady = false;
      state.generation++;
      state.maxStep = 4;
      $('#file-details').textContent = L.alreadyUploadedDetails;
      renderBackgroundUploadStatus();
      await loadResult();
      go(4, true);
      message(L.demoLoadedMsg);
      $('#workspace')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (error) {
      message(error.message, true);
    } finally {
      state.loadingDemo = false;
      if (btn) { btn.disabled = false; btn.removeAttribute('aria-busy'); }
      if (label) label.textContent = t().demoBtnText;
      updateActions();
    }
  }
  const GALLERY_ITEMS = [
    {
      id: 'outdoor-red',
      category: 'outdoor',
      badgeStyle: 'ok',
      videoSrc: '/demo/gallery/outdoor-red.mp4',
      poster: '/research/assets/ux/frame-outdoor-red.jpg',
      he: { title: 'מגרש חוץ רחב · קיר אדום ומשטח כחול', tag: 'חוץ · צילום רחוק' },
      en: { title: 'Wide Outdoor Court · Red Wall & Blue Surface', tag: 'Outdoor · Wide' }
    },
    {
      id: 'yt01',
      category: 'outdoor',
      badgeStyle: 'ok',
      videoSrc: '/demo/gallery/yt01.mp4',
      poster: '/research/assets/ux/frame-yt01-backhand.jpg',
      he: { title: 'מגרש חוץ · קיר חום ומשטח ירוק', tag: 'YouTube 01' },
      en: { title: 'Outdoor Court · Brown Wall & Green Surface', tag: 'YouTube 01' }
    },
    {
      id: 'yt02',
      category: 'outdoor',
      badgeStyle: 'ok',
      videoSrc: '/demo/gallery/yt02.mp4',
      poster: '/research/assets/ux/frame-yt02-outdoor.jpg',
      he: { title: 'מגרש חוץ · קיר ירוק וסימוני מטרה', tag: 'YouTube 02' },
      en: { title: 'Outdoor Court · Green Wall & Target Marks', tag: 'YouTube 02' }
    },
    {
      id: 'home-session',
      category: 'indoor',
      badgeStyle: 'info',
      videoSrc: '/demo/gallery/home-session.mp4',
      poster: '/research/assets/ux/frame-home-contact.jpg',
      he: { title: 'חדר ביתי · קיר לבן ומראה', tag: 'הסשן הביתי' },
      en: { title: 'Home Room · White Wall & Mirror', tag: 'Home Session' }
    },
    {
      id: 'indoor-green',
      category: 'indoor',
      badgeStyle: 'neutral',
      videoSrc: '/demo/gallery/indoor-green.mp4',
      poster: '/research/assets/ux/frame-indoor-green.jpg',
      he: { title: 'אולם סגור · קיר ירוק עם טקסט', tag: 'אולם פנים · ירוק' },
      en: { title: 'Indoor Hall · Green Wall & Signage', tag: 'Indoor · Green' }
    },
    {
      id: 'indoor-blue',
      category: 'indoor',
      badgeStyle: 'neutral',
      videoSrc: '/demo/gallery/indoor-blue.mp4',
      poster: '/research/assets/ux/frame-indoor-blue.jpg',
      he: { title: 'אולם סגור · קיר כחול וצורות', tag: 'אולם פנים · כחול' },
      en: { title: 'Indoor Hall · Blue Wall & Shapes', tag: 'Indoor · Blue' }
    }
  ];

  let activeGalleryFilter = 'all';

  function renderGallery(filter) {
    const grid = $('#gallery-grid');
    if (!grid) return;
    const L = t();
    const langKey = currentLang === 'en' ? 'en' : 'he';
    const items = filter === 'all' ? GALLERY_ITEMS : GALLERY_ITEMS.filter(item => item.category === filter);
    grid.innerHTML = '';
    items.forEach(item => {
      const meta = item[langKey];
      const card = document.createElement('button');
      card.type = 'button';
      card.className = 'gallery-card';
      card.setAttribute('aria-label', L.galleryWatchPrefix + meta.title);
      card.innerHTML =
        '<div class="gallery-thumb">' +
        '<img src="' + item.poster + '" alt="' + meta.title + '" loading="lazy">' +
        '<span class="gallery-play-badge"><span class="gallery-play-dot"></span>' + L.galleryPlayBadge + '</span>' +
        '</div>';
      card.addEventListener('click', () => openGalleryPreview(item));
      grid.appendChild(card);
    });
  }

  function openGalleryPreview(item) {
    const dialog = $('#gallery-preview-dialog');
    const dialogVideo = $('#preview-dialog-video');
    const dialogTitle = $('#preview-dialog-title');
    const dialogTag = $('#preview-dialog-tag');
    if (!dialog || !dialogVideo) return;
    const meta = item[currentLang === 'en' ? 'en' : 'he'];
    if (dialogTitle) dialogTitle.textContent = meta.title;
    if (dialogTag) {
      dialogTag.textContent = meta.tag;
      dialogTag.className = item.badgeStyle === 'info' ? 'gallery-tag external' : 'gallery-tag';
    }
    dialogVideo.src = item.videoSrc;
    dialogVideo.poster = item.poster;
    dialog.showModal();
    dialogVideo.play().catch(() => {});
  }

  function closeGalleryPreview() {
    const dialog = $('#gallery-preview-dialog');
    const dialogVideo = $('#preview-dialog-video');
    if (dialogVideo) {
      dialogVideo.pause();
      dialogVideo.removeAttribute('src');
      dialogVideo.load();
    }
    if (dialog && dialog.open) dialog.close();
  }

  $('#close-preview-dialog')?.addEventListener('click', closeGalleryPreview);
  $('#gallery-preview-dialog')?.addEventListener('click', (e) => {
    if (e.target === $('#gallery-preview-dialog')) closeGalleryPreview();
  });
  $('#preview-try-own-btn')?.addEventListener('click', () => {
    closeGalleryPreview();
    const dropzone = $('#upload-dropzone');
    if (dropzone) {
      dropzone.scrollIntoView({ behavior: 'smooth', block: 'center' });
      dropzone.classList.add('highlight-pulse');
      setTimeout(() => dropzone.classList.remove('highlight-pulse'), 1800);
    }
  });
  document.querySelectorAll('.gallery-filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      activeGalleryFilter = btn.dataset.filter || 'all';
      document.querySelectorAll('.gallery-filter-btn').forEach(b => b.setAttribute('aria-pressed', 'false'));
      btn.setAttribute('aria-pressed', 'true');
      renderGallery(activeGalleryFilter);
    });
  });

  $('#demo-launch-btn')?.addEventListener('click', launchDemoSession);
  $('#lang-toggle')?.addEventListener('click', () => setLanguage(currentLang === 'en' ? 'he' : 'en'));
  new ResizeObserver(fitCalibration).observe($('#workspace'));
  window.addEventListener('beforeunload', () => { persist(); stopEvents(); abortPartialUpload(true); });
  applyStaticTranslations();
  go(1, true); restore();
})();
