/* Short coaching cues based on body pose and contact timing only. */
(function (root) {
  'use strict';

  const validContact = shot => Number.isInteger(shot.contact_frame) && shot.contact_frame >= 0;
  const median = values => {
    const sorted = [...values].sort((a, b) => a - b);
    const middle = Math.floor(sorted.length / 2);
    return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
  };
  const measured = shot => shot.pose_quality?.source === 'measured' &&
    shot.pose_quality.coordinate_space === 'image_2d' &&
    Number.isFinite(shot.pose_quality.min_visibility) && shot.pose_quality.min_visibility >= .65;

  function bestJointSamples(shots, joint) {
    let best = [];
    for (const stroke of ['forehand', 'backhand']) {
      for (const side of ['left', 'right']) {
        const key = side + '_' + joint + '_angle_deg';
        const values = shots.filter(shot => shot.stroke_type === stroke && measured(shot) &&
          Number.isFinite(shot.pose_metrics?.[key]) && shot.pose_metrics[key] >= 0 && shot.pose_metrics[key] <= 180)
          .map(shot => shot.pose_metrics[key]);
        if (values.length > best.length) best = values;
      }
    }
    return best.length >= 3 ? best : [];
  }

  function resolveLang(lang) {
    if (lang === 'en' || lang === 'he') return lang;
    if (typeof document !== 'undefined' && document.documentElement?.lang?.toLowerCase().startsWith('en')) {
      return 'en';
    }
    return 'he';
  }

  function insights(result, lang) {
    const isEn = resolveLang(lang) === 'en';
    const shots = [...new Map((result?.shots || []).filter(validContact)
      .map(shot => [shot.contact_frame, shot])).values()];
    const tips = [];
    const knees = bestJointSamples(shots, 'knee');
    const elbows = bestJointSamples(shots, 'elbow');

    if (knees.length) {
      if (isEn) {
        tips.push(median(knees) >= 155
          ? 'Before impact, stand slightly sideways and bend your knees lower for a steady base.'
          : 'Nice knee bend at contact. Keep that same low, steady base throughout the rally.');
      } else {
        tips.push(median(knees) >= 155
          ? 'לפני החבטה, עמדו מעט לצד הכדור ורדו נמוך יותר עם הברכיים. בסיס יציב יעזור להתחיל את התנועה בשליטה.'
          : 'יפה — יש כיפוף ברכיים במגע. נסו לשמור על אותו בסיס נמוך ויציב לאורך כל הרצף.');
      }
    } else {
      tips.push(isEn
        ? 'Next session, stand slightly sideways with knees bent before impact for a steady base.'
        : 'באימון הבא, עמדו מעט לצד הכדור עם ברכיים כפופות לפני החבטה. כך תצאו לתנועה מבסיס יציב.');
    }

    if (elbows.length) {
      const range = Math.max(...elbows) - Math.min(...elbows);
      if (isEn) {
        tips.push(range <= 25
          ? 'Your elbow position repeats consistently. Keep it relaxed and comfortably away from your body.'
          : 'Try stabilizing your elbow position: keep it relaxed and comfortably spaced through prep and contact.');
      } else {
        tips.push(range <= 25
          ? 'מנח המרפק חוזר בצורה די עקבית. המשיכו לשמור עליו משוחרר ובמרחק נוח מהגוף.'
          : 'נסו לייצב את מנח המרפק: שמרו עליו משוחרר ובמרחק נוח מהגוף לאורך ההכנה והחבטה.');
      }
    } else {
      tips.push(isEn
        ? 'Keep your elbow relaxed and comfortably spaced from your body. Start slow for a smooth, repeatable swing.'
        : 'שמרו על מרפק משוחרר ובמרחק נוח מהגוף. התחילו לאט וחפשו תנועה חלקה שאפשר לחזור עליה.');
    }

    const fps = result?.summary?.fps;
    const frames = shots.map(shot => shot.contact_frame).sort((a, b) => a - b);
    if (Number.isFinite(fps) && fps > 0 && frames.length >= 4) {
      const gaps = frames.slice(1).map((frame, index) => (frame - frames[index]) / fps);
      const middle = median(gaps);
      const spread = Math.max(...gaps) - Math.min(...gaps);
      if (isEn) {
        tips.push(spread <= middle * .4
          ? 'Your rhythm between shots looks steady. Now try holding that same tempo over longer rallies.'
          : 'Tempo varied across the rally. Return to ready position after each shot and reset smoothly.');
      } else {
        tips.push(spread <= middle * .4
          ? 'הקצב בין החבטות נראה יציב. עכשיו נסו לשמור עליו גם כשהרצף מתארך.'
          : 'הקצב השתנה לאורך הרצף. חזרו לעמידת מוצא אחרי כל חבטה ונסו לצאת שוב באותו טמפו.');
      }
    } else {
      tips.push(isEn
        ? 'After each shot, reset to your ready stance. A calm, steady rhythm helps build longer rallies.'
        : 'אחרי כל חבטה, חזרו לעמידת מוצא והכינו שוב את הגוף. קצב רגוע ואחיד יעזור לבנות רצף טוב.');
    }

    const forehands = shots.filter(shot => shot.stroke_type === 'forehand').length;
    const backhands = shots.filter(shot => shot.stroke_type === 'backhand').length;
    const classified = forehands + backhands;
    if (classified >= 5 && Math.max(forehands, backhands) / classified >= .75) {
      if (isEn) {
        tips.push('Most strokes were ' + (forehands > backhands ? 'forehands' : 'backhands') +
          '. Add a short set of ' + (forehands > backhands ? 'backhands' : 'forehands') + ' to balance both sides.');
      } else {
        tips.push('רוב החבטות היו ' + (forehands > backhands ? 'כף יד' : 'גב יד') +
          '. הוסיפו סט קצר של ' + (forehands > backhands ? 'גב יד' : 'כף יד') + ' כדי לחזק גם את הצד השני.');
      }
    }
    return tips.slice(0, 4);
  }

  insights.sections = (result, lang) => insights(result, lang).map(text => ({lines: [text]}));
  insights.sequenceSummary = (result, lang) => {
    const seq = result?.summary?.sequence_coaching;
    if (!seq || typeof seq !== 'object') return null;
    const isEn = resolveLang(lang) === 'en';
    const list = Array.isArray(seq.insights)
      ? seq.insights.map(item => ({
          code: item.code,
          evidenceCount: item.evidence_count,
          text: isEn ? (item.en || item.he || '') : (item.he || item.en || ''),
        })).filter(item => item.text)
      : [];
    return {
      rallyCount: Number.isInteger(seq.rally_count) ? seq.rally_count : 0,
      longestRally: Number.isInteger(seq.longest_rally_shots) ? seq.longest_rally_shots : 0,
      avgRally: Number.isFinite(seq.avg_rally_shots) ? seq.avg_rally_shots : 0,
      insights: list,
    };
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = insights;
  else root.tennisCoachInsights = insights;
})(typeof globalThis !== 'undefined' ? globalThis : this);
