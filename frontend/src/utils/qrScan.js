// QR code reading for Scan & Pay.
// Uses the browser's built-in BarcodeDetector when it has one (fast and very good),
// otherwise jsQR. jsQR is helped by trying several crops/sizes of the picture,
// because webcam frames are small and a little blurry.
import jsQR from "@/vendor/jsQR";

let detectorPromise = null;
function getDetector() {
  if (!detectorPromise) {
    detectorPromise = (async () => {
      try {
        if (!("BarcodeDetector" in window)) return null;
        const formats = await window.BarcodeDetector.getSupportedFormats();
        return formats.includes("qr_code") ? new window.BarcodeDetector({ formats: ["qr_code"] }) : null;
      } catch (e) { return null; }
    })();
  }
  return detectorPromise;
}

const work = document.createElement("canvas");
const ctx = () => work.getContext("2d", { willReadFrequently: true });

// Draw a part of the source (sx, sy, sw, sh) to the work canvas at the given size
// with a white border (QR codes need a quiet zone) and try jsQR on it.
function tryRegion(src, sx, sy, sw, sh, outW, invert) {
  const pad = Math.round(outW * 0.06);
  const outH = Math.round((sh / sw) * outW);
  work.width = outW + pad * 2;
  work.height = outH + pad * 2;
  const g = ctx();
  g.fillStyle = "#fff";
  g.fillRect(0, 0, work.width, work.height);
  g.imageSmoothingEnabled = true;
  g.imageSmoothingQuality = "high";
  g.drawImage(src, sx, sy, sw, sh, pad, pad, outW, outH);
  const img = g.getImageData(0, 0, work.width, work.height);
  const r = jsQR(img.data, img.width, img.height, { inversionAttempts: invert ? "attemptBoth" : "dontInvert" });
  return r && r.data ? r.data : null;
}

// Center square crops of the picture: 100%, 70% and 45% of the shorter side.
function regions(w, h) {
  const s = Math.min(w, h);
  return [1, 0.7, 0.45].map((f) => {
    const size = Math.round(s * f);
    return [Math.round((w - size) / 2), Math.round((h - size) / 2), size, size];
  });
}

let frameNo = 0;
/** Try to read a QR code from one live video frame. Returns the text or null. */
export async function scanVideoFrame(video) {
  const w = video.videoWidth, h = video.videoHeight;
  if (!w || !h) return null;
  const det = await getDetector();
  if (det) {
    try {
      const codes = await det.detect(video);
      if (codes.length) return codes[0].rawValue;
    } catch (e) { /* fall back to jsQR */ }
  }
  // Each frame tries one region (keeps the camera smooth); every 3rd frame also tries inverted colours.
  frameNo += 1;
  const list = [[0, 0, w, h], ...regions(w, h)];
  const [sx, sy, sw, sh] = list[frameNo % list.length];
  const outW = Math.min(900, Math.max(480, sw * (sw < 500 ? 2 : 1)));
  return tryRegion(video, sx, sy, sw, sh, Math.round(outW), frameNo % 3 === 0);
}

/** Read a QR code from an uploaded image file. Returns the text or null. */
export function scanImageFile(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = async () => {
      try {
        const det = await getDetector();
        if (det) {
          try {
            const codes = await det.detect(img);
            if (codes.length) { resolve(codes[0].rawValue); return; }
          } catch (e) { /* fall back */ }
        }
        const w = img.naturalWidth, h = img.naturalHeight;
        const sizes = [1400, 1000, 700, 450];
        // Whole picture at a few sizes, then centre crops (a QR inside a big screenshot)
        for (const outW of sizes) {
          const r = tryRegion(img, 0, 0, w, h, Math.min(outW, Math.max(w, 450)), true);
          if (r) { resolve(r); return; }
        }
        for (const [sx, sy, sw, sh] of regions(w, h).slice(1)) {
          for (const outW of [900, 600]) {
            const r = tryRegion(img, sx, sy, sw, sh, outW, true);
            if (r) { resolve(r); return; }
          }
        }
        // Last try: a 3x3 grid of tiles, for a small QR away from the centre
        for (let gy = 0; gy < 3; gy++) {
          for (let gx = 0; gx < 3; gx++) {
            const tw = w / 2, th = h / 2;
            const r = tryRegion(img, (gx * w) / 4, (gy * h) / 4, tw, th, 800, true);
            if (r) { resolve(r); return; }
          }
        }
        resolve(null);
      } finally {
        URL.revokeObjectURL(url);
      }
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("not an image")); };
    img.src = url;
  });
}

/** Pull the UPI ID (pa) and amount (am) out of what the QR said. */
export function parseUpi(text) {
  const t = (text || "").trim();
  if (/^upi:\/\//i.test(t)) {
    const params = new URLSearchParams(t.split("?")[1] || "");
    return { vpa: (params.get("pa") || "").trim(), amount: params.get("am") || "", name: params.get("pn") || "" };
  }
  if (/^[\w.-]+@[\w.-]+$/.test(t)) return { vpa: t, amount: "", name: "" };
  return { vpa: "", amount: "", name: "" };
}
