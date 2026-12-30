// _worker.js
var BACKEND = "https://amounts-leonard-patient-scores.trycloudflare.com";
var worker_default = {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/api/")) return env.ASSETS.fetch(request);
    const kirim = new Request(BACKEND + url.pathname + url.search, request);
    kirim.headers.set("X-Forwarded-For", request.headers.get("CF-Connecting-IP") || "");
    try {
      const jawab = await fetch(kirim);
      if (jawab.status < 520) return jawab;
    } catch (e) {
    }
    const pesan = "Server sedang offline. Coba lagi nanti.";
    return Response.json({ success: false, valid: false, error: pesan, message: pesan }, { status: 503 });
  }
};
export {
  worker_default as default
};
//# sourceMappingURL=bundledWorker-0.8145665437037568.mjs.map
