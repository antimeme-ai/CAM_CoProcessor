// Replaying identical declarations cannot distinguish tied histories with
// a different stock survey. The evaluator binds all B trees and the comparator.
function checkCommands(req, x, commands) {
  requireValid(commands instanceof Uint8Array && commands.length === 16 + 1960 * 215 + 38 * 576 * 10);
  const c = new DataView(commands.buffer, commands.byteOffset, commands.length);
  requireValid([67, 65, 77, 67, 77, 68, 48, 49].every((v, i) => commands[i] === v) &&
    [576, 1960, 38, 21].every((v, i) => c.getUint16(8 + 2 * i, true) === v));
  const asked = new DataView(req.buffer, req.byteOffset, req.length);
  const a = asked.getUint16(7, true), b = asked.getUint32(9, true);
  requireValid(req[4] === 5 && firstJob(a) && a < 7001 && sameBytes(standard(a), x.bands[0]) &&
    sameBytes(req.subarray(13), x.bands[1]));
  let start = 0, end = 1960;
  while (start < end) {
    const mid = (start + end) >> 1;
    if (c.getUint32(16 + mid * 215, true) < b) start = mid + 1;
    else end = mid;
  }
  const pos = 16 + start * 215, group = commands[pos + 4];
  requireValid(start < 1960 && c.getUint32(pos, true) === b && group < 38);
  const offset = 192 * Math.floor((a - 3921) / 384) + (a - 3921) % 192;
  for (const [j, m] of masks.entries()) matchCommands(c, pos + 5 + j * 10, x.after[m]);
  matchCommands(c, 16 + 1960 * 215 + (group * 576 + offset) * 10, x.before[8]);
}
