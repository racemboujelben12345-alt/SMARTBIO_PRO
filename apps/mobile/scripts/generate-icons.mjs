import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { deflateSync } from "node:zlib";

function crc32(buffer) {
  let crc = 0xffffffff;
  for (let i = 0; i < buffer.length; i += 1) {
    crc ^= buffer[i];
    for (let bit = 0; bit < 8; bit += 1) {
      crc = (crc & 1) !== 0 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
    }
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function makeChunk(type, data) {
  const typeBuf = Buffer.from(type, "ascii");
  const lenBuf = Buffer.alloc(4);
  lenBuf.writeUInt32BE(data.length, 0);
  const crcInput = Buffer.concat([typeBuf, data]);
  const crcBuf = Buffer.alloc(4);
  crcBuf.writeUInt32BE(crc32(crcInput), 0);
  return Buffer.concat([lenBuf, typeBuf, data, crcBuf]);
}

function encodePng(width, height, rgba) {
  const signature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 6; // RGBA
  ihdr[10] = 0;
  ihdr[11] = 0;
  ihdr[12] = 0;

  const stride = width * 4 + 1;
  const raw = Buffer.alloc(stride * height);
  for (let y = 0; y < height; y += 1) {
    const rowStart = y * stride;
    raw[rowStart] = 0;
    rgba.copy(raw, rowStart + 1, y * width * 4, (y + 1) * width * 4);
  }

  const compressed = deflateSync(raw, { level: 9 });
  return Buffer.concat([
    signature,
    makeChunk("IHDR", ihdr),
    makeChunk("IDAT", compressed),
    makeChunk("IEND", Buffer.alloc(0)),
  ]);
}

function distToSegment(px, py, ax, ay, bx, by) {
  const dx = bx - ax;
  const dy = by - ay;
  const lenSq = dx * dx + dy * dy;
  if (lenSq === 0) return Math.hypot(px - ax, py - ay);
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / lenSq));
  return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
}

function distToRoundedRect(px, py, halfSize, radius) {
  const qx = Math.abs(px - 20) - (halfSize - radius);
  const qy = Math.abs(py - 20) - (halfSize - radius);
  return (
    Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) +
    Math.min(Math.max(qx, qy), 0) -
    radius
  );
}

const PULSE_POINTS = [
  [9.5, 20.5],
  [15.0, 20.5],
  [17.6, 14.5],
  [21.4, 25.5],
  [24.2, 19.5],
  [30.5, 19.5],
];

function blendOver(dst, src, alpha) {
  const inv = 1 - alpha;
  return [
    dst[0] * inv + src[0] * alpha,
    dst[1] * inv + src[1] * alpha,
    dst[2] * inv + src[2] * alpha,
    dst[3] + (1 - dst[3]) * alpha,
  ];
}

function sampleEmblem(nx, ny, mode) {
  // Map normalized [0,1]x[0,1] into 40x40 emblem coordinates
  const scale = mode === "safe" ? 1.32 : 1.0;
  const vx = (nx - 0.5) * 40 * scale + 20;
  const vy = (ny - 0.5) * 40 * scale + 20;

  let pixel = [0, 0, 0, 0];

  if (mode === "fullbleed" || mode === "safe") {
    pixel = [15, 76, 76, 1]; // #0F4C4C deep teal
  } else if (mode === "rounded") {
    const sdf = distToRoundedRect(vx, vy, 20, 9.5);
    if (sdf <= 0.35) {
      const a = Math.max(0, Math.min(1, 0.5 - sdf));
      pixel = [15, 76, 76, a];
    }
  } else if (mode === "ivory") {
    pixel = [247, 244, 238, 1]; // #F7F4EE warm ivory
    const sdf = distToRoundedRect(vx, vy, 13.5, 5.2);
    if (sdf <= 0.35) {
      const a = Math.max(0, Math.min(1, 0.5 - sdf));
      pixel = blendOver(pixel, [15, 76, 76], a);
    }
  }

  // Optical aperture ring
  const ringDist = Math.abs(Math.hypot(vx - 20, vy - 20) - 11.5);
  if (ringDist < 1.1) {
    const a = Math.max(0, Math.min(1, 1.0 - (ringDist - 0.35) / 0.75));
    const ringColor = mode === "ivory" && distToRoundedRect(vx, vy, 13.5, 5.2) > 0
      ? [15, 76, 76]
      : [168, 205, 201];
    pixel = blendOver(pixel, ringColor, a * 0.92);
  }

  // Pulse waveform
  let minWaveDist = Infinity;
  for (let i = 0; i < PULSE_POINTS.length - 1; i += 1) {
    const [ax, ay] = PULSE_POINTS[i];
    const [bx, by] = PULSE_POINTS[i + 1];
    minWaveDist = Math.min(minWaveDist, distToSegment(vx, vy, ax, ay, bx, by));
  }
  if (minWaveDist < 1.35) {
    const a = Math.max(0, Math.min(1, 1.0 - (minWaveDist - 0.65) / 0.7));
    pixel = blendOver(pixel, [255, 253, 249], a);
  }

  // Terracotta focal dot
  const dotDist = Math.hypot(vx - 27.5, vy - 12.5);
  if (dotDist < 2.65) {
    const a = Math.max(0, Math.min(1, 1.0 - (dotDist - 1.9) / 0.75));
    pixel = blendOver(pixel, [217, 123, 96], a);
  }

  return pixel;
}

function renderIcon(size, mode) {
  const sub = size >= 512 ? 2 : 3;
  const rgba = Buffer.alloc(size * size * 4);

  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      let r = 0;
      let g = 0;
      let b = 0;
      let a = 0;

      for (let sy = 0; sy < sub; sy += 1) {
        for (let sx = 0; sx < sub; sx += 1) {
          const nx = (x + (sx + 0.5) / sub) / size;
          const ny = (y + (sy + 0.5) / sub) / size;
          const sample = sampleEmblem(nx, ny, mode);
          r += sample[0] * sample[3];
          g += sample[1] * sample[3];
          b += sample[2] * sample[3];
          a += sample[3];
        }
      }

      const samples = sub * sub;
      const avgA = a / samples;
      const offset = (y * size + x) * 4;
      if (avgA > 0) {
        rgba[offset] = Math.round(r / a);
        rgba[offset + 1] = Math.round(g / a);
        rgba[offset + 2] = Math.round(b / a);
        rgba[offset + 3] = Math.round(avgA * 255);
      }
    }
  }

  return encodePng(size, size, rgba);
}

const root = path.resolve(import.meta.dirname, "..");
mkdirSync(path.join(root, "public", "icons"), { recursive: true });
mkdirSync(path.join(root, "assets"), { recursive: true });

const targets = [
  { file: "public/favicon.png", size: 48, mode: "rounded" },
  { file: "public/icons/apple-touch-icon.png", size: 180, mode: "fullbleed" },
  { file: "public/icons/icon-192.png", size: 192, mode: "rounded" },
  { file: "public/icons/icon-512.png", size: 512, mode: "rounded" },
  { file: "public/icons/icon-maskable-512.png", size: 512, mode: "safe" },
  { file: "assets/icon.png", size: 1024, mode: "fullbleed" },
  { file: "assets/adaptive-icon.png", size: 1024, mode: "safe" },
  { file: "assets/splash-icon.png", size: 1024, mode: "ivory" },
];

for (const target of targets) {
  const png = renderIcon(target.size, target.mode);
  const outPath = path.join(root, target.file);
  writeFileSync(outPath, png);
  console.log(`Generated ${target.file} (${target.size}x${target.size}, ${png.length} bytes)`);
}
