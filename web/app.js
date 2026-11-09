/*
 * traceledger/web/app.js
 * ======================
 * Element: L6.2 - dashboard logic
 *
 * MODULES (keep them in this order in one file, or split into three files)
 * ----------------------------------------------------------------------
 *   api.js      fetch wrappers, error envelope handling, polling
 *   views.js    render functions: overview, passport, explorer, recall
 *   charts.js   SVG temperature chart + Merkle tree drawer
 *
 * API CONTRACT (see docs/ARCHITECTURE.md)
 * ---------------------------------------
 *   GET /api/v1/metrics
 *   GET /api/v1/blocks?limit=20
 *   GET /api/v1/assets/:id?include=journey,quality,documents
 *   GET /api/v1/assets/:id/verify
 *   GET /api/v1/transactions/:txId/proof
 *   GET /api/v1/contracts
 *   POST /api/v1/contracts/:id/simulate
 *   WS  /ws
 *
 * STATE
 * -----
 *   const state = { tip: null, blocks: [], asset: null, verify: null,
 *                   ws: null, filters: {...} };
 *
 * IMPLEMENTATION STEPS
 * --------------------
 * 1. router(): parse location.hash -> view name + params; render on
 *    hashchange. Default #/overview.
 * 2. api(path): fetch with 8 s timeout, parse the error envelope, throw
 *    ApiError{code, message}; callers show a banner instead of alert().
 * 3. renderOverview(): KPI cards (height, tps, assets, open escrows), block
 *    feed with height + tx count + proposer + age, quorum indicator.
 * 4. renderPassport(id): status pill, stepper, chart, quality, escrow,
 *    documents, verify button.
 * 5. renderChecks(report): one row per check; spinner -> tick/cross; on failure
 *    show height and expected/got hashes.
 * 6. renderProof(proof): draw the sibling path and recompute the root in the
 *    browser with SubtleCrypto, comparing to the header merkle_root. This is
 *    the most persuasive 20 seconds of the demo - do not skip it.
 * 7. tamperLab(): POST /api/v1/dev/tamper (dev-only), then re-run verify and
 *    highlight the failing block; restore button.
 * 8. WebSocket: new_block -> prepend to feed; reorg -> refetch everything.
 * 9. Formatting helpers: fmtTemp(mc) -> "9.400 °C", fmtMoney(cents) -> "HK$12,500.00",
 *    fmtAge(ms) -> "12 s ago".
 *
 * ERRORS AND EMPTY STATES
 * -----------------------
 *   * API down: banner "node unreachable — retrying", keep last data, retry
 *     with backoff; never a blank page.
 *   * No assets: onboarding card with the seed command.
 *   * Verification failed: red panel with the exact height, plus a link to the
 *     block explorer at that height.
 *
 * ACCESSIBILITY
 * -------------
 *   * announce new blocks via aria-live="polite"
 *   * keyboard: tab order follows the visual order; Esc closes the drawer
 *   * do not auto-play animations that cannot be disabled
 *
 * GOTCHAS
 * -------
 *   * Do not put the bearer token in localStorage for the demo; use a dev token
 *     injected by the server into the page or an httpOnly cookie.
 *   * Cents are integers; divide only for display and format with Intl.NumberFormat.
 *   * Timestamps arrive in milliseconds; do not multiply by 1000 again.
 *   * When the chain reorganises, block heights can disappear - key lists by
 *     hash, not only by height.
 *
 * Acceptance: open the page with the node stopped -> clear error banner, no
 * unhandled console exceptions. Start the node -> the page recovers on its own.
 */
