const assert = require('node:assert/strict');
const insights = require('../web/coach_insights.js');

const shot = i => ({contact_frame:i*10,stroke_type:'forehand',
  pose_quality:{source:'measured',coordinate_space:'image_2d',min_visibility:.65},
  pose_metrics:{left_knee_angle_deg:160+i,right_elbow_angle_deg:90+i*4}});
const result = {summary:{fps:25},shots:Array.from({length:8},(_,i)=>shot(i))};
const tips = insights(result);

assert.ok(tips.length >= 3 && tips.length <= 4,'Insights stay at 3–4 bullets');
assert.ok(tips[0].includes('ברכיים') && tips[0].includes('בסיס יציב'));
assert.ok(tips[1].includes('מרפק'));
assert.ok(tips[2].includes('קצב'));
assert.ok(tips[3].includes('גב יד'),'Imbalanced practice gets a complementary drill');
assert.ok(tips.every(text => text.length <= 125),'Every cue stays concise');
assert.ok(!tips.join(' ').match(/קיר|דיוק|מהירות|זמן מעוף|מיקום פגיעה/),'No ball-result feedback');

const bent = structuredClone(result);
bent.shots.forEach((s,i) => {s.pose_metrics.left_knee_angle_deg=140+i; s.pose_metrics.right_elbow_angle_deg=100+i;});
assert.ok(insights(bent)[0].startsWith('יפה'));
assert.ok(insights(bent)[1].includes('עקבית'));

const varied = structuredClone(result);
varied.shots.forEach((s,i) => s.pose_metrics.right_elbow_angle_deg=60+i*15);
varied.shots.forEach((s,i) => s.contact_frame=[0,5,15,40,50,90,100,150][i]);
assert.ok(insights(varied)[1].includes('לייצב'));
assert.ok(insights(varied)[2].includes('השתנה'));

const sparse = insights({summary:{fps:null},shots:[]});
assert.equal(sparse.length,3);
assert.ok(sparse[0].includes('עמדו מעט לצד הכדור'));
assert.ok(sparse[2].includes('עמידת מוצא'));

for (const mutate of [
  s=>delete s.pose_quality,
  s=>s.pose_quality.source='interpolated',
  s=>s.pose_quality.min_visibility=.5,
  s=>s.pose_metrics.left_knee_angle_deg=NaN,
]) {
  const invalid=structuredClone(result); invalid.shots.forEach(mutate);
  assert.ok(insights(invalid)[0].startsWith('באימון הבא'),'Invalid pose is not presented as observed');
}
const duplicates={summary:{fps:25},shots:Array(5).fill(shot(0))};
assert.equal(insights(duplicates).length,3,'Repeated frames do not create extra evidence');
assert.deepEqual(insights.sections(result).flatMap(section=>section.lines),tips);
assert.equal(insights.sequenceSummary(result), null, 'Returns null when sequence_coaching is absent');
const withSeq = {
  ...result,
  summary: {
    ...result.summary,
    sequence_coaching: {
      rally_count: 2,
      longest_rally_shots: 5,
      avg_rally_shots: 4.0,
      insights: [{ code: 'rally_streak', evidence_count: 5, he: 'רצף שיא 5', en: 'Longest rally 5' }],
    },
  },
};
assert.equal(insights.sequenceSummary(withSeq, 'he').longestRally, 5);
assert.equal(insights.sequenceSummary(withSeq, 'en').insights[0].text, 'Longest rally 5');
console.log('Coaching insights passed: concise, encouraging, body/timing only, and evidence-gated.');
