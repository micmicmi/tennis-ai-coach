'use strict';

const assert = require('node:assert/strict');
const {
  wallToImage,
  computeVideoContentRect,
  frameIndexFromMediaTime,
  ballTrailAtFrame,
  computeFrameDashboardState,
} = require('../web/canvas_player.js');

// 1. wallToImage: identity and perspective mapping + w===0 guard
{
  const identity = [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ];
  assert.deepEqual(wallToImage(identity, 0.5, 0.25), [0.5, 0.25]);

  const scaled = [
    [200, 0, 100],
    [0, 100, 50],
    [0, 0, 1],
  ];
  assert.deepEqual(wallToImage(scaled, 0.5, 0.25), [200, 75]);

  const singular = [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 0],
  ];
  assert.equal(wallToImage(singular, 0.5, 0.25), null);
}

// 2. computeVideoContentRect: portrait 720x1280 inside 720x480 box
{
  const rect = computeVideoContentRect(720, 1280, 720, 480);
  assert.equal(rect.x, 225);
  assert.equal(rect.y, 0);
  assert.equal(rect.width, 270);
  assert.equal(rect.height, 480);
  assert.ok(Math.abs(rect.scale - 0.375) < 1e-9);
}

// 3. frameIndexFromMediaTime: normal + clamping
{
  assert.equal(frameIndexFromMediaTime(1.0, 30, 100), 30);
  assert.equal(frameIndexFromMediaTime(-0.5, 30, 100), 0);
  assert.equal(frameIndexFromMediaTime(10.0, 30, 100), 99);
}

// 4. ballTrailAtFrame: binary search up to 15 trailing coords <= frameIndex
{
  const sortedFrames = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32];
  const ballXy = Object.fromEntries(sortedFrames.map(f => [String(f), [f * 10, f * 5]]));
  const trail = ballTrailAtFrame(sortedFrames, ballXy, 30, 15);
  assert.equal(trail.length, 15);
  assert.deepEqual(trail[0], [20, 10]);
  assert.deepEqual(trail[14], [300, 150]);

  const shortTrail = ballTrailAtFrame(sortedFrames, ballXy, 5, 15);
  assert.deepEqual(shortTrail, [
    [0, 0],
    [20, 10],
    [40, 20],
  ]);
  assert.deepEqual(ballTrailAtFrame([0, 1, 8, 9], {0: [0, 0], 1: [1, 0], 8: [100, 0], 9: [101, 0]}, 9, 15, 10), [[100, 0], [101, 0]]);
  assert.deepEqual(ballTrailAtFrame([0, 1, 2], {0: [0, 0], 1: [100, 0], 2: [101, 0]}, 2, 15, 10), [[100, 0], [101, 0]]);
  assert.deepEqual(ballTrailAtFrame([0, 1], {0: [0, 0], 1: [1, 0]}, 4), []);
  assert.deepEqual(ballTrailAtFrame([0, 1, 2], {0: [0, 0], 1: [8, 0], 2: [1, 0]}, 2, 15, 10), [[1, 0]]);
}

// 5. computeFrameDashboardState: badge hold windows, collision suppression, unpaired isolation
{
  const shots = [
    {
      stroke_id: 1,
      stroke_type: 'forehand',
      contact_frame: 4,
      wall_impact_frame: 14,
      wall_impact_status: 'paired',
      wall_x: 0.5,
      wall_y: 0.4,
      ball_speed_kmh: 84,
    },
  ];
  const unpairedWalls = [
    { wall_frame: 8, wall_uv: [0.3, 0.3], inside_wall: true },
    { wall_frame: 9, wall_uv: [1.2, 0.2], inside_wall: false },
  ];

  const at10 = computeFrameDashboardState(shots, unpairedWalls, 10);
  assert.equal(at10.activeContact?.shot.stroke_id, 1);
  assert.equal(at10.activeWall, null);
  assert.equal(at10.currentSpeed, null);
  assert.equal(at10.peakSpeed, null);
  assert.equal(at10.visibleUnpaired.length, 1);
  assert.equal(at10.wallUnpairedOnly?.wall_frame, 8);

  const at14 = computeFrameDashboardState(shots, unpairedWalls, 14);
  assert.equal(at14.activeContact, null);
  assert.equal(at14.activeWall?.shot.stroke_id, 1);
  assert.equal(at14.activeWall?.age, 0);
  assert.equal(at14.currentSpeed, 84);
  assert.equal(at14.peakSpeed, 84);
  assert.equal(at14.visibleUnpaired.length, 1);

  const at26 = computeFrameDashboardState(shots, unpairedWalls, 26);
  assert.equal(at26.activeWall, null);
  assert.equal(at26.peakSpeed, 84);
  assert.equal(at26.currentSpeed, 84);

  // An unpaired contact at the end of a session preserves currentSpeed from the latest valid wall impact,
  // while a new paired contact still in flight resets currentSpeed to null until wall impact arrives.
  const shotsWithTrailing = [
    ...shots,
    {
      stroke_id: 2,
      stroke_type: 'backhand',
      contact_frame: 30,
      wall_impact_frame: null,
      wall_impact_status: 'not_detected',
      wall_x: null,
      wall_y: null,
      ball_speed_kmh: null,
    },
  ];
  const at32Unpaired = computeFrameDashboardState(shotsWithTrailing, unpairedWalls, 32);
  assert.equal(at32Unpaired.contacted.length, 2);
  assert.equal(at32Unpaired.currentSpeed, 84);
  assert.equal(at32Unpaired.peakSpeed, 84);

  const shotsWithInFlight = [
    ...shots,
    {
      stroke_id: 2,
      stroke_type: 'backhand',
      contact_frame: 30,
      wall_impact_frame: 40,
      wall_impact_status: 'paired',
      wall_x: 0.4,
      wall_y: 0.5,
      ball_speed_kmh: 92,
    },
  ];
  const at35InFlight = computeFrameDashboardState(shotsWithInFlight, unpairedWalls, 35);
  assert.equal(at35InFlight.currentSpeed, null);
  assert.equal(at35InFlight.peakSpeed, 84);
  const at40Landed = computeFrameDashboardState(shotsWithInFlight, unpairedWalls, 40);
  assert.equal(at40Landed.currentSpeed, 92);
  assert.equal(at40Landed.peakSpeed, 92);
}

console.log('canvas_player_checks passed');
