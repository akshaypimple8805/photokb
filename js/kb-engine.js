/*!
 * PhotoKB - Zero-Dependency Client-Side Exact-KB, Resize, ZIP & PDF Engine
 * Exports UMD: window.PhotoKBEngine (Browser) / module.exports (Node)
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.PhotoKBEngine = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var MAX_CANVAS_DIM = 4800;
  var DEFAULT_DPI = 300;
  var MIN_JPEG_Q = 0.08;
  var MAX_JPEG_Q = 0.96;
  var BINARY_SEARCH_STEPS = 11;

  var EXAM_PRESETS = {
    'original': {
      id: 'original',
      label: 'Original Size',
      unit: 'px',
      width: 0,
      height: 0,
      dpi: 300,
      widthPx: 0,
      heightPx: 0,
      minKB: 0,
      targetKB: 0
    },
    'passport-35x45': {
      id: 'passport-35x45',
      label: 'Passport / SSC (3.5 x 4.5 cm)',
      unit: 'cm',
      width: 3.5,
      height: 4.5,
      dpi: 300,
      widthPx: 413,
      heightPx: 531,
      minKB: 20,
      targetKB: 50
    },
    'visa-2x2': {
      id: 'visa-2x2',
      label: 'US Visa / OCI (2 x 2 in)',
      unit: 'in',
      width: 2,
      height: 2,
      dpi: 300,
      widthPx: 600,
      heightPx: 600,
      minKB: 20,
      targetKB: 240
    },
    'sig-140x60': {
      id: 'sig-140x60',
      label: 'Exam Signature (140 x 60 px)',
      unit: 'px',
      width: 140,
      height: 60,
      dpi: 300,
      widthPx: 140,
      heightPx: 60,
      minKB: 10,
      targetKB: 20
    },
    'ig-1080': {
      id: 'ig-1080',
      label: 'Web / Instagram (1080 px max width)',
      unit: 'px',
      width: 1080,
      height: 0,
      dpi: 96,
      maxWidth: 1080,
      widthPx: 1080,
      heightPx: 0,
      minKB: 0,
      targetKB: 0
    },
    'ig-story-1080x1920': {
      id: 'ig-story-1080x1920',
      label: 'Instagram Story / Reel (1080 x 1920 px)',
      unit: 'px',
      width: 1080,
      height: 1920,
      dpi: 96,
      widthPx: 1080,
      heightPx: 1920,
      minKB: 0,
      targetKB: 0
    },
    'yt-1280x720': {
      id: 'yt-1280x720',
      label: 'YouTube Thumbnail (1280 x 720 px)',
      unit: 'px',
      width: 1280,
      height: 720,
      dpi: 96,
      widthPx: 1280,
      heightPx: 720,
      minKB: 0,
      targetKB: 0
    },
    'a4-300': {
      id: 'a4-300',
      label: 'A4 Print Sheet (21 x 29.7 cm @ 300 DPI)',
      unit: 'cm',
      width: 21,
      height: 29.7,
      dpi: 300,
      widthPx: 2480,
      heightPx: 3508,
      minKB: 0,
      targetKB: 0
    }
  };

  var PAPER_SIZES_PT = {
    'a4': { w: 595.28, h: 841.89 },
    'a4-portrait': { w: 595.28, h: 841.89 },
    'a4-landscape': { w: 841.89, h: 595.28 },
    'letter': { w: 612, h: 792 },
    'letter-portrait': { w: 612, h: 792 },
    'letter-landscape': { w: 792, h: 612 },
    'us-letter': { w: 612, h: 792 }
  };

  function clamp(val, min, max) {
    return Math.max(min, Math.min(max, val));
  }

  function normRot(deg) {
    var r = ((Math.round(Number(deg) || 0) % 360) + 360) % 360;
    if (r === 90 || r === 180 || r === 270) return r;
    return 0;
  }

  function rotateDeg(deg, delta) {
    return normRot((Number(deg) || 0) + (Number(delta) || 0));
  }

  function rotateLeft(deg) {
    return rotateDeg(deg, -90);
  }

  function rotateRight(deg) {
    return rotateDeg(deg, 90);
  }

  /**
   * Normalize a visual crop rectangle { x, y, w, h } into [0..1] bounds.
   */
  function normalizeCropRect(cropRect) {
    if (!cropRect || typeof cropRect !== 'object') {
      return { x: 0, y: 0, w: 1, h: 1 };
    }
    var rawX = Number(cropRect.x);
    var rawY = Number(cropRect.y);
    var rawW = Number(cropRect.w);
    var rawH = Number(cropRect.h);
    if (!isFinite(rawX)) rawX = 0;
    if (!isFinite(rawY)) rawY = 0;
    if (!isFinite(rawW) || rawW <= 0) rawW = 1;
    if (!isFinite(rawH) || rawH <= 0) rawH = 1;

    var x = clamp(rawX, 0, 0.99);
    var y = clamp(rawY, 0, 0.99);
    var w = clamp(rawW, 0.01, 1 - x);
    var h = clamp(rawH, 0.01, 1 - y);
    return {
      x: Number(x.toFixed(6)),
      y: Number(y.toFixed(6)),
      w: Number(w.toFixed(6)),
      h: Number(h.toFixed(6))
    };
  }

  /**
   * Compute integer source pixel crop box (sx, sy, sw, sh) before rotation/flip/resize.
   */
  function computeCroppedDims(natW, natH, cropRect) {
    var srcW = Math.max(1, Math.round(Number(natW) || 1));
    var srcH = Math.max(1, Math.round(Number(natH) || 1));
    var cr = normalizeCropRect(cropRect);
    var sx = clamp(Math.round(cr.x * srcW), 0, Math.max(0, srcW - 1));
    var sy = clamp(Math.round(cr.y * srcH), 0, Math.max(0, srcH - 1));
    var sw = clamp(Math.round(cr.w * srcW), 1, srcW - sx);
    var sh = clamp(Math.round(cr.h * srcH), 1, srcH - sy);
    return {
      sx: sx,
      sy: sy,
      sw: sw,
      sh: sh,
      cropRect: cr
    };
  }

  function transformNormPoint(u, v, rot, flipH, inverse) {
    var r = normRot(rot);
    var f = Boolean(flipH);
    var x = u - 0.5;
    var y = v - 0.5;
    var rx, ry;
    if (!inverse) {
      var fx = f ? -x : x;
      var fy = y;
      if (r === 90) {
        rx = -fy; ry = fx;
      } else if (r === 180) {
        rx = -fx; ry = -fy;
      } else if (r === 270) {
        rx = fy; ry = -fx;
      } else {
        rx = fx; ry = fy;
      }
      return { x: rx + 0.5, y: ry + 0.5 };
    }
    if (r === 90) {
      rx = y; ry = -x;
    } else if (r === 180) {
      rx = -x; ry = -y;
    } else if (r === 270) {
      rx = -y; ry = x;
    } else {
      rx = x; ry = y;
    }
    return {
      x: (f ? -rx : rx) + 0.5,
      y: ry + 0.5
    };
  }

  function sourceCropToVisualRect(cropRect, rot, flipH) {
    var cr = normalizeCropRect(cropRect);
    var p1 = transformNormPoint(cr.x, cr.y, rot, flipH, false);
    var p2 = transformNormPoint(cr.x + cr.w, cr.y + cr.h, rot, flipH, false);
    return normalizeCropRect({
      x: Math.min(p1.x, p2.x),
      y: Math.min(p1.y, p2.y),
      w: Math.abs(p2.x - p1.x),
      h: Math.abs(p2.y - p1.y)
    });
  }

  function visualRectToSourceCrop(visRect, rot, flipH) {
    var vr = normalizeCropRect(visRect);
    var p1 = transformNormPoint(vr.x, vr.y, rot, flipH, true);
    var p2 = transformNormPoint(vr.x + vr.w, vr.y + vr.h, rot, flipH, true);
    return normalizeCropRect({
      x: Math.min(p1.x, p2.x),
      y: Math.min(p1.y, p2.y),
      w: Math.abs(p2.x - p1.x),
      h: Math.abs(p2.y - p1.y)
    });
  }

  /**
   * Convert a physical or pixel measurement into integer pixels.
   * Supports 'px' | 'cm' | 'mm' | 'in' (1 in = 2.54 cm = 25.4 mm).
   */
  function toPixels(value, unit, dpi) {
    var v = Number(value);
    if (!isFinite(v) || v <= 0) return 0;
    var u = String(unit || 'px').toLowerCase();
    var d = Number(dpi);
    if (!isFinite(d) || d <= 0) d = DEFAULT_DPI;
    if (u === 'px') return Math.max(1, Math.round(v));
    if (u === 'in' || u === 'inch' || u === 'inches') {
      return Math.max(1, Math.round(v * d));
    }
    if (u === 'cm') {
      return Math.max(1, Math.round((v / 2.54) * d));
    }
    if (u === 'mm') {
      return Math.max(1, Math.round((v / 25.4) * d));
    }
    return Math.max(1, Math.round(v));
  }

  /**
   * Convert integer pixels back into a display unit ('px' | 'cm' | 'mm' | 'in').
   */
  function fromPixels(px, unit, dpi) {
    var p = Number(px);
    if (!isFinite(p) || p <= 0) return 0;
    var u = String(unit || 'px').toLowerCase();
    var d = Number(dpi);
    if (!isFinite(d) || d <= 0) d = DEFAULT_DPI;
    if (u === 'px') return Math.round(p);
    if (u === 'in' || u === 'inch' || u === 'inches') {
      return Number((p / d).toFixed(2));
    }
    if (u === 'cm') {
      return Number(((p / d) * 2.54).toFixed(2));
    }
    if (u === 'mm') {
      return Number(((p / d) * 25.4).toFixed(1));
    }
    return Math.round(p);
  }

  /**
   * Compute target pixel dimensions for cropping, rotation, percentage scaling, exam presets, and upscaling.
   */
  function computeTargetDims(natW, natH, opts) {
    var o = opts || {};
    var cropped = computeCroppedDims(natW, natH, o.cropRect);
    var srcW = cropped.sw;
    var srcH = cropped.sh;
    var rot = normRot(o.rot);
    var swapped = rot === 90 || rot === 270;
    var effW = swapped ? srcH : srcW;
    var effH = swapped ? srcW : srcH;

    var unit = String(o.unit || 'px').toLowerCase();
    var dpi = Number(o.dpi);
    if (!isFinite(dpi) || dpi <= 0) dpi = DEFAULT_DPI;

    var presetKey = o.preset || 'original';
    var presetObj = EXAM_PRESETS[presetKey] || null;
    var lockAspect = o.lockAspect !== false;
    var upscaleFactor = Number(o.upscaleFactor || 1);
    if (!isFinite(upscaleFactor) || upscaleFactor <= 0) upscaleFactor = 1;
    var hasScalePct = o.scalePercent != null && o.scalePercent !== '' && isFinite(Number(o.scalePercent)) && Number(o.scalePercent) > 0;
    var scalePercent = hasScalePct ? clamp(Number(o.scalePercent), 10, 150) : 100;

    var reqW = toPixels(o.width, unit, dpi);
    var reqH = toPixels(o.height, unit, dpi);
    var outW = effW;
    var outH = effH;

    if (presetObj && presetKey !== 'original' && !o.ignorePreset) {
      var pDpi = Number(o.dpi) > 0 ? Number(o.dpi) : presetObj.dpi;
      if (presetKey === 'ig-1080' || (presetObj.maxWidth && !presetObj.height)) {
        var maxW = presetObj.maxWidth || 1080;
        if (reqW > 0) {
          outW = reqW;
          outH = reqH > 0 ? reqH : Math.max(1, Math.round(effH * (outW / effW)));
        } else if (effW > maxW) {
          outW = maxW;
          outH = Math.max(1, Math.round(effH * (maxW / effW)));
        } else {
          outW = effW;
          outH = effH;
        }
      } else {
        outW = reqW > 0 ? reqW : toPixels(presetObj.width, presetObj.unit, pDpi);
        outH = reqH > 0 ? reqH : toPixels(presetObj.height, presetObj.unit, pDpi);
      }
    } else if (hasScalePct && (o.preferScalePercent || (reqW === 0 && reqH === 0))) {
      outW = Math.max(1, Math.round(effW * (scalePercent / 100)));
      outH = Math.max(1, Math.round(effH * (scalePercent / 100)));
    } else if (reqW > 0 && reqH > 0) {
      outW = reqW;
      outH = reqH;
    } else if (reqW > 0) {
      outW = reqW;
      outH = lockAspect ? Math.max(1, Math.round(effH * (reqW / effW))) : effH;
    } else if (reqH > 0) {
      outH = reqH;
      outW = lockAspect ? Math.max(1, Math.round(effW * (reqH / effH))) : effW;
    } else if (upscaleFactor !== 1) {
      outW = Math.max(1, Math.round(effW * upscaleFactor));
      outH = Math.max(1, Math.round(effH * upscaleFactor));
    }

    var maxWidth = Number(o.maxWidth || 0);
    if (maxWidth > 0 && outW > maxWidth) {
      var shrink = maxWidth / outW;
      outW = Math.max(1, Math.round(maxWidth));
      outH = Math.max(1, Math.round(outH * shrink));
    }

    if (outW > MAX_CANVAS_DIM || outH > MAX_CANVAS_DIM) {
      var capScale = Math.min(MAX_CANVAS_DIM / outW, MAX_CANVAS_DIM / outH);
      outW = Math.max(1, Math.round(outW * capScale));
      outH = Math.max(1, Math.round(outH * capScale));
    }

    return {
      width: Math.max(1, Math.round(outW)),
      height: Math.max(1, Math.round(outH)),
      effNatW: effW,
      effNatH: effH,
      crop: cropped,
      rot: rot,
      dpi: dpi,
      unit: unit,
      preset: presetKey,
      scalePercent: scalePercent
    };
  }

  /**
   * Cleans off-white/gray background pixels around passport portraits & signatures
   * into pure #ffffff while preserving colored clothing, skin tones, and dark ink.
   */
  function applyBackgroundWhitener(imageData, threshold) {
    if (!imageData || !imageData.data) return imageData;
    var data = imageData.data;
    var thresh = clamp(Number(threshold != null ? threshold : 210), 120, 250);
    var featherEnd = Math.min(254, thresh + 18);

    for (var i = 0; i < data.length; i += 4) {
      var a = data[i + 3];
      if (a === 0) continue;
      var r = data[i];
      var g = data[i + 1];
      var b = data[i + 2];

      var maxC = r > g ? (r > b ? r : b) : (g > b ? g : b);
      var minC = r < g ? (r < b ? r : b) : (g < b ? g : b);
      var spread = maxC - minC;
      var lum = 0.299 * r + 0.587 * g + 0.114 * b;

      // Neutral or near-neutral light background or very bright backdrop
      if (lum >= thresh && (spread <= 42 || lum >= featherEnd + 6)) {
        if (lum >= featherEnd) {
          data[i] = 255;
          data[i + 1] = 255;
          data[i + 2] = 255;
        } else {
          var t = (lum - thresh) / Math.max(1, featherEnd - thresh);
          t = clamp(t, 0, 1);
          data[i] = Math.round(r + (255 - r) * t);
          data[i + 1] = Math.round(g + (255 - g) * t);
          data[i + 2] = Math.round(b + (255 - b) * t);
        }
      }
    }
    return imageData;
  }

  /**
   * Standard IEEE 802.3 CRC-32 table and calculation (shared by PNG chunks and ZIP).
   */
  var CRC_TABLE = (function () {
    var table = new Uint32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) {
        c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
      }
      table[n] = c >>> 0;
    }
    return table;
  })();

  function crc32(bytes, start, length) {
    var s = start || 0;
    var len = length != null ? length : (bytes.length - s);
    var crc = 0xffffffff;
    for (var i = s; i < s + len; i++) {
      crc = CRC_TABLE[(crc ^ bytes[i]) & 0xff] ^ (crc >>> 8);
    }
    return (crc ^ 0xffffffff) >>> 0;
  }

  function asciiBytes(str) {
    var arr = new Uint8Array(str.length);
    for (var i = 0; i < str.length; i++) {
      arr[i] = str.charCodeAt(i) & 0xff;
    }
    return arr;
  }

  function concatByteArrays(chunks) {
    var total = 0;
    for (var i = 0; i < chunks.length; i++) {
      total += chunks[i].length;
    }
    var out = new Uint8Array(total);
    var offset = 0;
    for (var j = 0; j < chunks.length; j++) {
      out.set(chunks[j], offset);
      offset += chunks[j].length;
    }
    return out;
  }

  function blobToUint8Array(blob) {
    if (!blob) return Promise.resolve(new Uint8Array(0));
    if (blob instanceof Uint8Array) return Promise.resolve(blob);
    if (blob._bytes instanceof Uint8Array) return Promise.resolve(blob._bytes);
    if (typeof blob.arrayBuffer === 'function') {
      return blob.arrayBuffer().then(function (buf) {
        return new Uint8Array(buf);
      });
    }
    if (typeof Response !== 'undefined') {
      return new Response(blob).arrayBuffer().then(function (buf) {
        return new Uint8Array(buf);
      });
    }
    return Promise.reject(new Error('Cannot read binary bytes from Blob'));
  }

  function makeBlob(uint8Array, mime) {
    var bytes = uint8Array instanceof Uint8Array ? uint8Array : new Uint8Array(uint8Array || []);
    if (typeof Blob !== 'undefined') {
      var b = new Blob([bytes], { type: mime });
      return b;
    }
    return {
      size: bytes.length,
      type: mime,
      _bytes: bytes,
      arrayBuffer: function () {
        return Promise.resolve(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
      }
    };
  }

  /**
   * Pads valid JPEG (via 0xFF 0xFE COM segments), PNG (via tEXt chunk before IEND),
   * or WebP (via RIFF JUNK chunk) so byte length >= minBytes while remaining 100% openable.
   */
  function padImageBytesToMinKB(uint8Array, mime, minBytes) {
    var bytes = uint8Array instanceof Uint8Array ? uint8Array : new Uint8Array(uint8Array || []);
    var target = Math.max(0, Math.ceil(Number(minBytes) || 0));
    if (bytes.length >= target || target === 0) {
      return bytes;
    }
    var needed = target - bytes.length;
    var fmt = String(mime || 'image/jpeg').toLowerCase();

    if (fmt === 'image/jpeg' || fmt === 'image/jpg') {
      if (bytes.length >= 2 && bytes[0] === 0xff && bytes[1] === 0xd8) {
        var segs = [bytes.subarray(0, 2)];
        var rem = needed;
        while (rem > 0) {
          // Each COM marker adds 4 bytes header (FF FE LEN_HI LEN_LO) + payload
          var payloadLen = rem > 4 ? Math.min(65533, rem - 4) : 0;
          var segLen = payloadLen + 2;
          var seg = new Uint8Array(4 + payloadLen);
          seg[0] = 0xff;
          seg[1] = 0xfe;
          seg[2] = (segLen >> 8) & 0xff;
          seg[3] = segLen & 0xff;
          for (var p = 0; p < payloadLen; p++) {
            seg[4 + p] = 0x20; // ASCII space padding
          }
          segs.push(seg);
          rem -= (4 + payloadLen);
        }
        segs.push(bytes.subarray(2));
        return concatByteArrays(segs);
      }
    }

    if (fmt === 'image/png') {
      // Verify PNG 8-byte signature
      if (
        bytes.length >= 33 &&
        bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47
      ) {
        // Locate IEND chunk boundary (usually bytes.length - 12)
        var iendPos = -1;
        var pos = 8;
        while (pos + 12 <= bytes.length) {
          var cLen = (
            (bytes[pos] << 24) |
            (bytes[pos + 1] << 16) |
            (bytes[pos + 2] << 8) |
            bytes[pos + 3]
          ) >>> 0;
          if (
            bytes[pos + 4] === 0x49 &&
            bytes[pos + 5] === 0x45 &&
            bytes[pos + 6] === 0x4e &&
            bytes[pos + 7] === 0x44
          ) {
            iendPos = pos;
            break;
          }
          pos += 12 + cLen;
        }
        if (iendPos > 8) {
          var keyPrefix = asciiBytes('Comment\0');
          // Chunk overhead = 4 (len) + 4 (type) + 8 (keyPrefix) + 4 (crc) = 20
          var padDataLen = Math.max(0, needed - 20);
          var chunkDataLen = keyPrefix.length + padDataLen;
          var chunk = new Uint8Array(12 + chunkDataLen);
          chunk[0] = (chunkDataLen >>> 24) & 0xff;
          chunk[1] = (chunkDataLen >>> 16) & 0xff;
          chunk[2] = (chunkDataLen >>> 8) & 0xff;
          chunk[3] = chunkDataLen & 0xff;
          // 'tEXt'
          chunk[4] = 0x74;
          chunk[5] = 0x45;
          chunk[6] = 0x58;
          chunk[7] = 0x74;
          chunk.set(keyPrefix, 8);
          for (var i = 0; i < padDataLen; i++) {
            chunk[8 + keyPrefix.length + i] = 0x20;
          }
          var crcVal = crc32(chunk, 4, 4 + chunkDataLen);
          var crcOff = 8 + chunkDataLen;
          chunk[crcOff] = (crcVal >>> 24) & 0xff;
          chunk[crcOff + 1] = (crcVal >>> 16) & 0xff;
          chunk[crcOff + 2] = (crcVal >>> 8) & 0xff;
          chunk[crcOff + 3] = crcVal & 0xff;
          return concatByteArrays([
            bytes.subarray(0, iendPos),
            chunk,
            bytes.subarray(iendPos)
          ]);
        }
      }
    }

    if (fmt === 'image/webp') {
      if (
        bytes.length >= 12 &&
        bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46 &&
        bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50
      ) {
        // Append even-length RIFF JUNK chunk and update RIFF size header
        var junkPayload = Math.max(2, needed - 8);
        if (junkPayload % 2 !== 0) junkPayload += 1;
        var junk = new Uint8Array(8 + junkPayload);
        junk[0] = 0x4a; // 'J'
        junk[1] = 0x55; // 'U'
        junk[2] = 0x4e; // 'N'
        junk[3] = 0x4b; // 'K'
        junk[4] = junkPayload & 0xff;
        junk[5] = (junkPayload >>> 8) & 0xff;
        junk[6] = (junkPayload >>> 16) & 0xff;
        junk[7] = (junkPayload >>> 24) & 0xff;
        var combined = concatByteArrays([bytes, junk]);
        var riffSize = combined.length - 8;
        combined[4] = riffSize & 0xff;
        combined[5] = (riffSize >>> 8) & 0xff;
        combined[6] = (riffSize >>> 16) & 0xff;
        combined[7] = (riffSize >>> 24) & 0xff;
        return combined;
      }
    }

    // Fallback: append zero bytes if unrecognized container
    var fallbackPad = new Uint8Array(needed);
    return concatByteArrays([bytes, fallbackPad]);
  }

  function canvasToBlobAsync(canvas, mime, quality, customToBlobFn) {
    if (typeof customToBlobFn === 'function') {
      return Promise.resolve(customToBlobFn(canvas, mime, quality));
    }
    return new Promise(function (resolve, reject) {
      if (!canvas || typeof canvas.toBlob !== 'function') {
        reject(new Error('Canvas toBlob unavailable'));
        return;
      }
      canvas.toBlob(function (blob) {
        if (blob) {
          resolve(blob);
        } else {
          reject(new Error('Canvas encoding returned empty blob'));
        }
      }, mime, quality);
    });
  }

  function createScaledCanvas(srcCanvas, targetW, targetH) {
    if (typeof document === 'undefined') {
      return { width: targetW, height: targetH, _scaleFrom: srcCanvas };
    }
    var c = document.createElement('canvas');
    c.width = targetW;
    c.height = targetH;
    var cx = c.getContext('2d');
    if (cx) {
      cx.imageSmoothingEnabled = true;
      cx.imageSmoothingQuality = 'high';
      cx.drawImage(srcCanvas, 0, 0, targetW, targetH);
    }
    return c;
  }

  /**
   * Exact-KB Encoder:
   * 1. Binary-searches JPEG/WebP quality (0.96 -> 0.08, 11 steps) at exact requested
   *    pixel dimensions, picking the HIGHEST quality <= targetKB * 1024.
   * 2. Only if even q=0.08 exceeds targetKB AND smartScale is true, proportionally
   *    downscales using sqrt byte ratio + binary quality search.
   * 3. If minKB > 0 (or allowIncrease) and result < minKB * 1024, raises quality to 1.0,
   *    gently upscales up to 2x if allowed, or pads via padImageBytesToMinKB.
   */
  function encodeExactKB(canvas, mime, opts, customToBlobFn) {
    var o = (typeof opts === 'number') ? { targetKB: opts } : (opts || {});
    var fmt = mime || 'image/jpeg';
    var isLossy = fmt === 'image/jpeg' || fmt === 'image/webp';
    var targetKB = Math.max(0, Number(o.targetKB || 0));
    var minKB = Math.max(0, Number(o.minKB || 0));
    var targetBytes = targetKB > 0 ? Math.floor(targetKB * 1024) : 0;
    var minBytes = minKB > 0 ? Math.ceil(minKB * 1024) : 0;
    var initQuality = clamp(Number(o.initQuality != null ? o.initQuality : 0.92), MIN_JPEG_Q, 1.0);
    var smartScale = o.smartScale !== false;
    var allowIncrease = Boolean(o.allowIncrease) || minBytes > 0;
    var allowUpscale = Boolean(o.allowUpscale) && !o.preserveDims;

    function buildResult(blob, workCanvas, quality, scale, padded) {
      var sz = blob.size;
      var underMax = !targetBytes || sz <= targetBytes;
      var aboveMin = !minBytes || sz >= minBytes;
      return {
        blob: blob,
        sizeBytes: sz,
        sizeKB: Number((sz / 1024).toFixed(2)),
        quality: Number(Number(quality).toFixed(3)),
        scale: Number(Number(scale).toFixed(4)),
        width: workCanvas.width,
        height: workCanvas.height,
        hitTarget: underMax,
        hitRange: underMax && aboveMin,
        padded: Boolean(padded)
      };
    }

    function binarySearchQuality(workCanvas, scale, maxB, highStart) {
      var hiStart = clamp(highStart != null ? highStart : MAX_JPEG_Q, MIN_JPEG_Q, 1.0);
      return canvasToBlobAsync(workCanvas, fmt, hiStart, customToBlobFn).then(function (topBlob) {
        if (!maxB || topBlob.size <= maxB) {
          return buildResult(topBlob, workCanvas, hiStart, scale, false);
        }
        if (!isLossy) {
          return buildResult(topBlob, workCanvas, 1.0, scale, false);
        }

        // Check floor quality first so we skip useless binary search when downscale is needed
        return canvasToBlobAsync(workCanvas, fmt, MIN_JPEG_Q, customToBlobFn).then(function (floorBlob) {
          if (floorBlob.size > maxB) {
            return buildResult(floorBlob, workCanvas, MIN_JPEG_Q, scale, false);
          }

          var lo = MIN_JPEG_Q;
          var hi = hiStart;
          var bestBlob = floorBlob;
          var bestQ = MIN_JPEG_Q;
          var step = 0;

          function stepSearch(low, high) {
            if (step >= BINARY_SEARCH_STEPS) {
              return Promise.resolve(buildResult(bestBlob, workCanvas, bestQ, scale, false));
            }
            step += 1;
            var mid = (low + high) / 2;
            return canvasToBlobAsync(workCanvas, fmt, mid, customToBlobFn).then(function (b) {
              if (b.size <= maxB) {
                bestBlob = b;
                bestQ = mid;
                return stepSearch(mid, high);
              }
              return stepSearch(low, mid);
            });
          }

          return stepSearch(lo, hi);
        });
      });
    }

    function runCompressPass() {
      if (!targetBytes) {
        var qOnly = isLossy ? initQuality : 1.0;
        return canvasToBlobAsync(canvas, fmt, qOnly, customToBlobFn).then(function (blob) {
          return buildResult(blob, canvas, qOnly, 1.0, false);
        });
      }

      var scaleAttempt = 0;
      var currentScale = 1.0;
      var currentCanvas = canvas;

      function downscaleLoop() {
        return binarySearchQuality(currentCanvas, currentScale, targetBytes, MAX_JPEG_Q).then(function (res) {
          if (res.hitTarget || !smartScale || scaleAttempt >= 7) {
            return res;
          }
          if (currentCanvas.width <= 32 || currentCanvas.height <= 32) {
            return res;
          }
          scaleAttempt += 1;
          var ratio = Math.sqrt(targetBytes / Math.max(1, res.sizeBytes)) * 0.92;
          ratio = clamp(ratio, 0.35, 0.90);
          currentScale = currentScale * ratio;
          var nextW = Math.max(32, Math.round(canvas.width * currentScale));
          var nextH = Math.max(32, Math.round(canvas.height * currentScale));
          currentCanvas = createScaledCanvas(canvas, nextW, nextH);
          return downscaleLoop();
        });
      }

      return downscaleLoop();
    }

    function maybeEnsureMinKB(res) {
      if (!allowIncrease || !minBytes || res.sizeBytes >= minBytes) {
        return Promise.resolve(res);
      }

      // Step 1: Try quality 1.0 at current canvas if lossy
      var step1 = isLossy && res.quality < 1.0
        ? binarySearchQuality(
            res.scale === 1 ? canvas : createScaledCanvas(canvas, res.width, res.height),
            res.scale,
            targetBytes,
            1.0
          )
        : Promise.resolve(res);

      return step1.then(function (r1) {
        if (r1.sizeBytes >= minBytes) {
          return r1;
        }

        // Step 2: Gently upscale up to 2x if allowed and not constrained by fixed dims
        var step2 = Promise.resolve(r1);
        if (allowUpscale && r1.width < canvas.width * 2) {
          var factors = [1.4, 1.75, 2.0];
          step2 = factors.reduce(function (chain, fac) {
            return chain.then(function (cur) {
              if (cur.sizeBytes >= minBytes) return cur;
              var upW = Math.min(MAX_CANVAS_DIM, Math.round(canvas.width * fac));
              var upH = Math.min(MAX_CANVAS_DIM, Math.round(canvas.height * fac));
              var upCanvas = createScaledCanvas(canvas, upW, upH);
              return binarySearchQuality(upCanvas, fac, targetBytes, 1.0).then(function (upRes) {
                if (upRes.sizeBytes > cur.sizeBytes && (!targetBytes || upRes.sizeBytes <= targetBytes)) {
                  return upRes;
                }
                return cur;
              });
            });
          }, Promise.resolve(r1));
        }

        return step2.then(function (r2) {
          if (r2.sizeBytes >= minBytes) {
            return r2;
          }

          // Step 3: Clean lossless container metadata padding (JPEG COM / PNG tEXt / WebP JUNK)
          return blobToUint8Array(r2.blob).then(function (rawBytes) {
            var paddedBytes = padImageBytesToMinKB(rawBytes, fmt, minBytes);
            // If targetBytes is set and minBytes <= targetBytes, verify padded stays <= targetBytes
            var paddedBlob = makeBlob(paddedBytes, fmt);
            return buildResult(
              paddedBlob,
              { width: r2.width, height: r2.height },
              r2.quality,
              r2.scale,
              true
            );
          });
        });
      });
    }

    return runCompressPass().then(maybeEnsureMinKB);
  }

  function writeUint16LE(buf, off, val) {
    buf[off] = val & 0xff;
    buf[off + 1] = (val >>> 8) & 0xff;
  }

  function writeUint32LE(buf, off, val) {
    buf[off] = val & 0xff;
    buf[off + 1] = (val >>> 8) & 0xff;
    buf[off + 2] = (val >>> 16) & 0xff;
    buf[off + 3] = (val >>> 24) & 0xff;
  }

  function encodeUtf8(str) {
    if (typeof TextEncoder !== 'undefined') {
      return new TextEncoder().encode(String(str));
    }
    var s = unescape(encodeURIComponent(String(str)));
    return asciiBytes(s);
  }

  function getDosDateTime(d) {
    var date = d instanceof Date ? d : new Date();
    var yr = Math.max(1980, date.getFullYear()) - 1980;
    var mo = date.getMonth() + 1;
    var da = date.getDate();
    var hr = date.getHours();
    var mi = date.getMinutes();
    var sc = Math.floor(date.getSeconds() / 2);
    return {
      dosTime: (hr << 11) | (mi << 5) | sc,
      dosDate: (yr << 9) | (mo << 5) | da
    };
  }

  /**
   * Pure-JS PKZIP Store (method 0) + IEEE CRC-32 archive builder.
   * entries: [{ name: string, bytes: Uint8Array }]
   */
  function buildZipBytes(entries) {
    var list = Array.isArray(entries) ? entries : [];
    var localParts = [];
    var cdParts = [];
    var offset = 0;
    var dt = getDosDateTime(new Date());

    for (var i = 0; i < list.length; i++) {
      var item = list[i] || {};
      var name = String(item.name || ('image-' + (i + 1) + '.jpg'));
      var nameBytes = encodeUtf8(name);
      var data = item.bytes instanceof Uint8Array
        ? item.bytes
        : new Uint8Array(item.bytes || []);
      var crc = crc32(data);
      var size = data.length >>> 0;

      // Local file header (30 + nameBytes.length)
      var lfh = new Uint8Array(30 + nameBytes.length);
      writeUint32LE(lfh, 0, 0x04034b50); // PK\x03\x04
      writeUint16LE(lfh, 4, 20);         // Version needed
      writeUint16LE(lfh, 6, 0x0800);     // UTF-8 filename flag
      writeUint16LE(lfh, 8, 0);          // Store (no compression)
      writeUint16LE(lfh, 10, dt.dosTime);
      writeUint16LE(lfh, 12, dt.dosDate);
      writeUint32LE(lfh, 14, crc);
      writeUint32LE(lfh, 18, size);
      writeUint32LE(lfh, 22, size);
      writeUint16LE(lfh, 26, nameBytes.length);
      writeUint16LE(lfh, 28, 0);
      lfh.set(nameBytes, 30);

      localParts.push(lfh);
      localParts.push(data);

      // Central directory file header (46 + nameBytes.length)
      var cdh = new Uint8Array(46 + nameBytes.length);
      writeUint32LE(cdh, 0, 0x02014b50); // PK\x01\x02
      writeUint16LE(cdh, 4, 20);         // Version made by
      writeUint16LE(cdh, 6, 20);         // Version needed
      writeUint16LE(cdh, 8, 0x0800);     // UTF-8 filename flag
      writeUint16LE(cdh, 10, 0);         // Store
      writeUint16LE(cdh, 12, dt.dosTime);
      writeUint16LE(cdh, 14, dt.dosDate);
      writeUint32LE(cdh, 16, crc);
      writeUint32LE(cdh, 20, size);
      writeUint32LE(cdh, 24, size);
      writeUint16LE(cdh, 28, nameBytes.length);
      writeUint16LE(cdh, 30, 0);
      writeUint16LE(cdh, 32, 0);
      writeUint16LE(cdh, 34, 0);
      writeUint16LE(cdh, 36, 0);
      writeUint32LE(cdh, 38, 0);
      writeUint32LE(cdh, 42, offset >>> 0);
      cdh.set(nameBytes, 46);

      cdParts.push(cdh);
      offset += lfh.length + data.length;
    }

    var cdSize = 0;
    for (var j = 0; j < cdParts.length; j++) {
      cdSize += cdParts[j].length;
    }

    // End of central directory record (22 bytes)
    var eocd = new Uint8Array(22);
    writeUint32LE(eocd, 0, 0x06054b50); // PK\x05\x06
    writeUint16LE(eocd, 4, 0);
    writeUint16LE(eocd, 6, 0);
    writeUint16LE(eocd, 8, list.length);
    writeUint16LE(eocd, 10, list.length);
    writeUint32LE(eocd, 12, cdSize >>> 0);
    writeUint32LE(eocd, 16, offset >>> 0);
    writeUint16LE(eocd, 20, 0);

    return concatByteArrays(localParts.concat(cdParts, [eocd]));
  }

  function buildZipBlob(entries) {
    var bytes = buildZipBytes(entries);
    return makeBlob(bytes, 'application/zip');
  }

  function pad10(num) {
    var s = String(Math.max(0, Math.floor(num)));
    while (s.length < 10) s = '0' + s;
    return s;
  }

  /**
   * Pure-JS PDF 1.4 /DCTDecode XObject Builder with exact xref byte offsets.
   * Supports A4 Portrait/Landscape and US Letter.
   */
  function buildPdfBytes(jpegUint8Array, imgW, imgH, opts) {
    var o = opts || {};
    var paperKey = String(o.paper || 'a4-portrait').toLowerCase();
    var page = PAPER_SIZES_PT[paperKey] || PAPER_SIZES_PT['a4-portrait'];
    var pageW = page.w;
    var pageH = page.h;
    var marginMm = clamp(Number(o.marginMm != null ? o.marginMm : 10), 0, 50);
    var mmToPt = 72 / 25.4;
    var marginPt = marginMm * mmToPt;

    var wPx = Math.max(1, Math.round(Number(imgW) || 1));
    var hPx = Math.max(1, Math.round(Number(imgH) || 1));
    var jpegBytes = jpegUint8Array instanceof Uint8Array
      ? jpegUint8Array
      : new Uint8Array(jpegUint8Array || []);

    var availW = Math.max(20, pageW - marginPt * 2);
    var availH = Math.max(20, pageH - marginPt * 2);
    var fitScale = Math.min(availW / wPx, availH / hPx);
    var drawW = wPx * fitScale;
    var drawH = hPx * fitScale;
    var drawX = (pageW - drawW) / 2;
    var drawY = (pageH - drawH) / 2;

    var contentStream =
      'q\n' +
      drawW.toFixed(2) + ' 0 0 ' + drawH.toFixed(2) + ' ' +
      drawX.toFixed(2) + ' ' + drawY.toFixed(2) + ' cm\n' +
      '/Im0 Do\n' +
      'Q\n';

    var chunks = [];
    var bytePos = 0;
    var offsets = [0];

    function pushBytes(u8) {
      chunks.push(u8);
      bytePos += u8.length;
    }

    function pushAscii(str) {
      pushBytes(asciiBytes(str));
    }

    pushBytes(new Uint8Array([
      0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x34, 0x0a,
      0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a
    ]));

    offsets.push(bytePos);
    pushAscii('1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n');

    offsets.push(bytePos);
    pushAscii('2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n');

    offsets.push(bytePos);
    pushAscii(
      '3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' +
      pageW.toFixed(2) + ' ' + pageH.toFixed(2) +
      '] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>\nendobj\n'
    );

    offsets.push(bytePos);
    pushAscii(
      '4 0 obj\n<< /Type /XObject /Subtype /Image /Width ' + wPx +
      ' /Height ' + hPx +
      ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' +
      jpegBytes.length + ' >>\nstream\n'
    );
    pushBytes(jpegBytes);
    pushAscii('\nendstream\nendobj\n');

    offsets.push(bytePos);
    pushAscii(
      '5 0 obj\n<< /Length ' + contentStream.length + ' >>\nstream\n' +
      contentStream +
      'endstream\nendobj\n'
    );

    var xrefOffset = bytePos;
    var xrefStr = 'xref\n0 6\n0000000000 65535 f \n';
    for (var i = 1; i <= 5; i++) {
      xrefStr += pad10(offsets[i]) + ' 00000 n \n';
    }
    pushAscii(xrefStr);

    pushAscii(
      'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n' +
      xrefOffset + '\n%%EOF\n'
    );

    return concatByteArrays(chunks);
  }

  function buildPdfBlob(jpegUint8Array, imgW, imgH, opts) {
    var bytes = buildPdfBytes(jpegUint8Array, imgW, imgH, opts);
    return makeBlob(bytes, 'application/pdf');
  }

  return {
    EXAM_PRESETS: EXAM_PRESETS,
    PAPER_SIZES_PT: PAPER_SIZES_PT,
    normRot: normRot,
    rotateDeg: rotateDeg,
    rotateLeft: rotateLeft,
    rotateRight: rotateRight,
    normalizeCropRect: normalizeCropRect,
    computeCroppedDims: computeCroppedDims,
    sourceCropToVisualRect: sourceCropToVisualRect,
    visualRectToSourceCrop: visualRectToSourceCrop,
    toPixels: toPixels,
    fromPixels: fromPixels,
    computeTargetDims: computeTargetDims,
    applyBackgroundWhitener: applyBackgroundWhitener,
    padImageBytesToMinKB: padImageBytesToMinKB,
    encodeExactKB: encodeExactKB,
    crc32: crc32,
    buildZipBytes: buildZipBytes,
    buildZipBlob: buildZipBlob,
    buildPdfBytes: buildPdfBytes,
    buildPdfBlob: buildPdfBlob
  };
});
