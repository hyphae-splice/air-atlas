/* Air Atlas: download and decode data PNGs off the main thread (the region pages' pngBytes). Message {id, url} ->
   {id, w, h, d} with d the image's red channel (Uint8Array, transferred), or {id, err}. A dropped connection is tried
   twice more; an HTTP error is not. */
self.onmessage = async e => {
  const { id, url } = e.data;
  try {
    let r = null, last;
    for (let i = 0; i < 3 && !r; i++) {
      try { r = await fetch(url); } catch (x) { last = x; await new Promise(s => setTimeout(s, i ? 2500 : 800)); }
    }
    if (!r) throw last;
    if (!r.ok) throw new Error(r.status + ' ' + url);
    const bm = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const c = new OffscreenCanvas(bm.width, bm.height), x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(bm, 0, 0);
    const d = x.getImageData(0, 0, bm.width, bm.height).data, o = new Uint8Array(bm.width * bm.height);
    for (let i = 0; i < o.length; i++) o[i] = d[i * 4];
    self.postMessage({ id, w: bm.width, h: bm.height, d: o }, [o.buffer]);
  } catch (x) {
    self.postMessage({ id, err: String((x && x.message) || x) });
  }
};
