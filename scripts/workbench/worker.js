// One local command in a dedicated worker. No preopened files or arguments.
"use strict";
async function execute(input, moduleBytes) {
  const output = new Uint8Array(512 * 1024);
  const errors = new Uint8Array(4096);
  let cursor = 0, size = 0, failed = 0, memory;
  const word = (at, value) => new DataView(memory.buffer).setUint32(at, value, true);
  const exit = {};
  const host = {
    environ_sizes_get(n, length) {
      word(n, 0);
      word(length, 0);
      return 0;
    },
    environ_get() {
      return 0;
    },
    random_get(ptr, count) {
      // Rust's map seed never enters a score or a tie.
      crypto.getRandomValues(new Uint8Array(memory.buffer, ptr, count));
      return 0;
    },
    fd_read(fd, vec, count, got) {
      if (fd !== 0) return 8;
      const view = new DataView(memory.buffer);
      const start = cursor;
      for (let i = 0; i < count && cursor < input.length; ++i) {
        const at = view.getUint32(vec + 8 * i, true);
        const n = Math.min(input.length - cursor, view.getUint32(vec + 8 * i + 4, true));
        new Uint8Array(memory.buffer, at, n).set(input.subarray(cursor, cursor + n));
        cursor += n;
      }
      word(got, cursor - start);
      return 0;
    },
    fd_write(fd, vec, count, sent) {
      if (fd !== 1 && fd !== 2) return 8;
      const view = new DataView(memory.buffer);
      const dest = fd === 1 ? output : errors;
      const start = fd === 1 ? size : failed;
      let end = start;
      for (let i = 0; i < count; ++i) {
        const at = view.getUint32(vec + 8 * i, true);
        const n = view.getUint32(vec + 8 * i + 4, true);
        if (n > dest.length - end) throw Error("Solver output exceeded its limit.");
        dest.set(new Uint8Array(memory.buffer, at, n), end);
        end += n;
      }
      if (fd === 1) size = end;
      else failed = end;
      word(sent, end - start);
      return 0;
    },
    proc_exit(status) {
      if (status !== 0) throw Error("The solver rejected this experiment.");
      throw exit;
    },
  };
  const instance = await WebAssembly.instantiate(moduleBytes, { wasi_snapshot_preview1: host });
  memory = instance.instance.exports.memory;
  try {
    instance.instance.exports._start();
  } catch (e) {
    if (e !== exit) throw e;
  }
  if (cursor !== input.length || failed || !size) throw Error("The calculation did not finish.");
  return output.slice(0, size);
}

self.onmessage = async ({ data: [ticket, input, encoded] }) => {
  try {
    const moduleBytes = Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0));
    const reply = await execute(input, moduleBytes);
    self.postMessage([ticket, 0, reply], [reply.buffer]);
  } catch (e) {
    self.postMessage([ticket, 1, e.message || "Unable to run the local calculation."]);
  }
};
