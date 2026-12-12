/*
 * Grobe Bears player: Papa Bear and Panda Cub as a cut-out ("paper puppet") animation on a canvas, from the
 * waving-hello art (.claude/skills/grobe-bears/art/reference/), with lowered arms from the model sheets.
 * build/rig/build_rig.sh bakes the parts into rig/; rig/rig.js lists each part's place in the 928x1152 source
 * picture, its pivot, stacking order, and the face geometry (eyes, mouth) used for blinks, glances and
 * expressions. The GROBE letters, GAMES and the pill come from the logo (parts/); the word logo sits under the
 * bears, its letters hopping up into place one by one (build/clean_logo.py cleans the letters).
 *
 * The story runs 11.2 s (walk in, smile, high five, the logo hops in, wave). After it the bears idle forever
 * in a 14 s cycle that loops seamlessly (see idleState). Every frame is a pure function of time, renderAt(t),
 * so the same code drives the pages, the game's intro and the frame-by-frame recorder (build/record.js).
 *
 * Used by bears-splash/index.html, the grobegames.com homepage hero, and Silly Retro Arcade's intro
 * (a copy in that repo's src/intro/: keep the two in step).
 *
 *   const bears = createBears(canvas, options);
 *   await bears.ready;
 *   bears.play();                       the story, then the idle, forever
 *   bears.play({ from: 3.2, to: 8.4, speed: 1.3, onEnd });   a cut
 *   bears.wave();                       wave at the viewer (in the idle)
 *   bears.pause(); bears.resume();      e.g. while scrolled out of view
 *
 * Options: rig, logo      the part lists (default window.BEAR_RIG and window.BEAR_PARTS)
 *          base           where rig/ and parts/ are (default: next to the page)
 *          src(name, kind)  an image's URL instead (kind is 'rig' or 'parts')
 *          background     draw the lavender backdrop (default true); false leaves the canvas transparent
 *          calm           the backdrop does not drift
 *          nologo         bears only
 *          caption        a small line under everything at the end
 *          loop           fade out at the end of the story (for looping it)
 *          dpr, maxDpr    a fixed device-pixel ratio, or the most to use (default 2)
 *          fit(cw, ch, focus)  device px per rig px (default: the focus box fits the canvas)
 */
export function createBears(canvas, opts = {}) {
  const RIG = opts.rig || window.BEAR_RIG;
  const LOGO = opts.logo || window.BEAR_PARTS;
  const BASE = opts.base || '';
  const SRC = opts.src || ((name, kind) => (kind === 'rig' ? `${BASE}rig/${name}.webp` : `${BASE}parts/${name}.${LOGO.ext || 'png'}`));
  const BG = opts.background !== false;
  const CAPTION = opts.caption || '';
  const CALM = !!opts.calm;
  const NOLOGO = !!opts.nologo;
  const LOOP = !!opts.loop;
  const FIXED_DPR = opts.dpr || 0;
  const MAX_DPR = opts.maxDpr || 2;
  const FIT = opts.fit || null;

  const P = {};
  RIG.parts.forEach(p => { P[p.name] = p; });
  const LP = {};
  LOGO.parts.forEach(p => { LP[p.name] = p; });
  const ctx = canvas.getContext('2d');

  // ------------------------------------------------------------------ helpers
  const E = {
    lin: u => u,
    io: u => (u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2),
    out: u => 1 - Math.pow(1 - u, 3),
    out2: u => 1 - (1 - u) * (1 - u),
    in: u => u * u,
    back: u => { const c = 1.9; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); },
  };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  // keys: [[time, value, easeIntoThisKey?], ...]
  function track(t, keys) {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      const [t1, v1, e] = keys[i], [t0, v0] = keys[i - 1];
      if (t <= t1) return lerp(v0, v1, E[e || 'io']((t - t0) / (t1 - t0)));
    }
    return keys[keys.length - 1][1];
  }
  const bump = (t, t0, t1) => (t > t0 && t < t1 ? Math.sin(Math.PI * (t - t0) / (t1 - t0)) : 0);
  const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const rgb = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;

  // ------------------------------------------------------------------ timing
  const DUR = 11.2;
  const T_STOP = 2.3;      // walk-in ends
  const T_HIT = 4.0;       // paws meet
  const T_LOGO = 5.35;     // first letter starts its hop
  const T_WAVE = 7.0;      // outer arms up to wave at the camera
  const LETTER_GAP = 0.13, LETTER_FALL = 0.36;
  const LETTERS = ['letter-g', 'letter-r', 'letter-o', 'letter-b', 'letter-e'];
  const landTime = i => T_LOGO + i * LETTER_GAP + LETTER_FALL;
  // the idle after the story (see idleState): [start, end, look x (toward the other bear = 1), look y (down = 1),
  // head turn (deg, toward the other bear), head drop] for each glance; hush: [start, end] of a closed-mouth smile
  const IDLE_P = 14;
  const IDLE = {
    brown: {
      blinks: [0.9, 4.3, 4.55, 8.2, 11.7],
      looks: [[1.6, 3.5, 1, 0, 2.5, 0], [5.5, 7.3, -1, -0.35, -2, 0], [9.4, 10.7, 0, 1, 0, 2]],
      hush: [5.8, 7.5],
    },
    panda: {
      blinks: [0.4, 3.65, 6.9, 7.15, 10.9, 12.8],
      looks: [[1.8, 3.6, 1, 0, 2.5, 0], [4.6, 6.0, -1, -0.45, -2, 0], [8.0, 9.5, 0, 1, 0, 2], [11.1, 12.4, 0, 0, 3, 0]],
      hush: [11.0, 12.7],
    },
  };
  const GIGGLE = [2.2, 3.2];         // both at once, while they look at each other
  // phases that run on past the story at a rate that fits the idle cycle, without a jump where it starts
  const twinkleCycles = (t, off) => (t <= DUR ? (t - 7.2 - off) / 1.7 : (DUR - 7.2 - off) / 1.7 + (t - DUR) / 1.75);
  const shinePhase = t => (t <= DUR ? (t > 7.4 ? (t - 7.4) % 3.6 : -1) : (((DUR - 7.4) % 3.6) + (t - DUR)) % (IDLE_P / 2));
  const drift = (t, w) => (t <= DUR ? t * w : DUR * w + (t - DUR) * 2 * Math.PI / IDLE_P);
  const BRAND = { yellow: '#FFD23F', pink: '#FF5DA2', purple: '#9B5DE5', deep: '#4C1D95', white: '#FFFFFF' };

  // ------------------------------------------------------------------ stage layout (rig px)
  const BEARS = ['brown', 'panda'];
  const PRE = { brown: 'b', panda: 'p' };
  const FEET = { brown: [300, 1046], panda: [660, 1046] };
  const HOME = { brown: -105, panda: 105 };          // where each bear stands (dx from the source picture)
  const TOWARD = { brown: 1, panda: -1 };
  const MIRROR_C = { brown: 642, panda: 1290 };       // mirror axis for the inner arm (Papa's sits a little wide so his G shows)
  const OUT_SIGN = { brown: -1, panda: 1 };           // screen direction of each bear's outer side
  const STRIDE = 200;
  // the word logo sits under the bears' feet: logo px -> rig px (the G's top lands at LOGO_TOP)
  const LOGO_S = 1.0, LOGO_TOP = 1095;
  const LOGO_M = new DOMMatrix().translate(480, LOGO_TOP).scale(LOGO_S).translate(-656, -235);
  const LOGO_BOTTOM = LOGO_TOP + (617 - 235) * LOGO_S;      // bottom of the pill
  // wide enough that the waving paws stay in frame
  const FOCUS = NOLOGO ? { x: -110, y: 300, w: 1180, h: 800 } : { x: -110, y: 265, w: 1180, h: LOGO_BOTTOM + 45 - 265 };
  const FACE = RIG.faces;
  // closed-mouth line (rig px): philtrum top, corners and centre for a straight face
  const MOUTH = {
    brown: { ph: [345, 546], L: [303, 561], C: [347, 564], R: [388, 562], col: [58, 30, 12], w: 3.6 },
    panda: { ph: [601, 565], L: [582, 578], C: [605, 582], R: [641, 576], col: [22, 18, 16], w: 3.4 },
  };
  const LASH = { brown: [70, 38, 12], panda: [14, 12, 11] };

  let view = { s: 1, ox: 0, oy: 0, cw: 1, ch: 1, left: 0, right: 0 };
  function layout() {
    const dpr = FIXED_DPR || Math.min(window.devicePixelRatio || 1, MAX_DPR);
    const cw = Math.round(canvas.clientWidth * dpr), ch = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
    const capH = CAPTION ? 70 : 0;
    const s = FIT ? FIT(cw, ch, FOCUS) : Math.min(cw / FOCUS.w, ch / (FOCUS.h + capH));
    const ox = (cw - FOCUS.w * s) / 2 - FOCUS.x * s;
    const oy = (ch - (FOCUS.h + capH) * s) / 2 - FOCUS.y * s;
    view = { s, ox, oy, cw, ch, left: -ox / s, right: (cw - ox) / s };
  }

  // ------------------------------------------------------------------ bear state
  function uStart(b) {
    // fully off-screen: the brown bear's right edge is x≈490, the panda's left edge x≈480
    return b === 'brown' ? Math.min(view.left - 520, -900) - HOME.brown : Math.max(view.right - 450, 1500) - HOME.panda;
  }
  function dxOf(b, t) {
    const s = uStart(b) + HOME[b], h = HOME[b], tw = TOWARD[b];
    return track(t, [[0, s], [T_STOP, h, 'out2']]);     // feet stay planted once they arrive (no sliding)
  }

  function bearState(b, t) {
    const tw = TOWARD[b], ph = b === 'panda' ? 0.17 : 0;
    const dx = dxOf(b, t);
    const st = {
      dx, dy: 0, lean: 0, k: 0, bob: 0, sway: 0, liftL: 0, liftR: 0,
      armOut: { up: 0, rot: 0, wave: 0 }, armIn: { up: 0, rot: 0, wave: 0 },
      head: { rot: 0, dy: 0 }, blink: 0, happy: 0, lx: 0, ly: 0, smile: 0, open: 0, breath: 0,
    };
    // ---- walking gait, driven by distance so the feet keep pace with the ground
    let swing = 0;
    if (t < T_STOP + 0.1) {
      const speed = Math.abs(dxOf(b, t + 0.02) - dxOf(b, t - 0.02)) / 0.04;
      const amp = clamp(speed / 200, 0, 1);
      const phi = 2 * Math.PI * Math.abs(dx - dxOf(b, 0)) / STRIDE + (b === 'panda' ? Math.PI : 0);
      const s = Math.sin(phi);
      st.liftL = Math.max(0, s) * 16 * amp;
      st.liftR = Math.max(0, -s) * 16 * amp;
      st.bob = -Math.abs(s) * 5 * amp;
      st.sway = s * 1.8 * amp;
      swing = s * 9 * amp;
      st.head.rot = -s * 1.2 * amp;
    }
    st.bob += 3 * bump(t, T_STOP - 0.05, T_STOP + 0.35);      // settle onto both feet after stopping
    // no squash-and-stretch anywhere: the bears never change size (it read as an unnatural 'pop')
    st.armOut.rot = -swing; st.armIn.rot = swing;

    // ---- notice each other, smile
    const look = track(t, [[2.65 + ph, 0], [2.85 + ph, 1, 'out'], [4.6, 1], [4.9, 0]]);
    st.lx = 4.5 * tw * look;
    st.head.rot += 3.5 * tw * look;
    st.lean += 1.2 * look;
    st.smile = track(t, [[2.95 + ph, 0], [3.4 + ph, 1]]);
    st.open = track(t, [[3.45 + ph * 0.5, 0], [3.56 + ph * 0.5, 1, 'in']]);
    st.head.dy -= 3 * bump(t, 3.45 + ph * 0.5, 3.8 + ph * 0.5);

    // ---- high five: inner arm up, lean back, swing in, laugh
    const inUp = track(t, [[3.45, 0], [3.75, 1, 'out'], [4.6, 1], [4.95, 0, 'io']]);
    st.armIn.up = inUp;
    if (inUp >= 0.5) st.armIn.rot += track(t, [[3.72, 0], [3.86, -8], [T_HIT, 3.5, 'in'], [4.25, 0, 'out']]) * tw * -1;
    st.lean += track(t, [[3.45, 0], [3.85, -2], [T_HIT, 3, 'in'], [4.45, 0, 'io']]);
    // a happy chuckle: eyes squeeze, head tips back a little, shoulders bounce gently
    const laugh = track(t, [[T_HIT + 0.04, 0], [T_HIT + 0.16, 1, 'out'], [4.75, 1], [5.05, 0]]);
    st.happy = laugh;
    st.head.rot += -2 * tw * laugh;
    st.head.dy += -2 * laugh;
    st.bob += -1.6 * Math.abs(Math.sin(2 * Math.PI * 2.4 * (t - T_HIT))) * laugh;
    // then turn to the camera, still smiling, with a little head tilt
    const pose = track(t, [[4.9, 0], [5.4, 1, 'io'], [6.6, 1], [7.0, 0, 'io']]);
    st.head.rot += -2.2 * tw * pose;

    // ---- logo: glance down as the letters hop into place under their feet
    const down = NOLOGO ? 0 : track(t, [[5.3 + ph * 0.5, 0], [5.5 + ph * 0.5, 1, 'out'], [6.3, 1], [6.6, 0]]);
    st.ly += 3.5 * down;
    st.head.dy += 2 * down;

    // ---- wave at the camera with the outer arm
    const outUp = track(t, [[T_WAVE - 0.35 + ph, 0], [T_WAVE + ph, 1, 'out'], [8.5 + ph, 1], [8.9 + ph, 0, 'io']]);
    st.armOut.up = outUp;
    if (outUp >= 0.5) {
      // a friendly hand wave: the paw rocks at the wrist, the arm barely sways (a big shoulder swing
      // pulled the sleeve away from the hood and looked choppy)
      const w = Math.sin(2 * Math.PI * 1.6 * (t - T_WAVE - ph)) * clamp((t - T_WAVE - ph) / 0.3, 0, 1) * clamp((8.55 + ph - t) / 0.3, 0, 1);
      st.armOut.wave = 13 * w;
      st.armOut.rot = 1.5 * w;
    }

    // ---- blinks (deterministic) and a glance in the idle
    const blinks = b === 'brown' ? [2.45, 6.75, 8.95, 10.3] : [2.52, 6.85, 9.4, 10.7];
    for (const tb of blinks) st.blink = Math.max(st.blink, Math.min(1, 1.6 * bump(t, tb, tb + 0.16)));
    const glance = track(t, [[9.55, 0], [9.7, 1, 'out'], [10.2, 1], [10.35, 0]]);
    st.lx += 4 * tw * glance;
    st.head.rot += 1.5 * tw * glance;

    // ---- idle breathing once everything has settled
    if (t > T_STOP) st.breath = 0.005 * Math.sin(2 * Math.PI * (t - T_STOP) / 2.8 + (b === 'panda' ? 1.7 : 0));

    // ---- after the story: the endless idle, and a wave whenever asked for
    const waving = waveState(b, t);
    if (t > DUR) idleState(b, st, (t - DUR) % IDLE_P, 1 - waving.env);
    if (waving.up > st.armOut.up) { st.armOut.up = waving.up; st.armOut.wave = waving.wave; st.armOut.rot = waving.rot; }
    return st;
  }

  // The idle: a cycle of IDLE_P seconds that starts where the story ends, so it continues the last frame
  // and loops seamlessly. The bears look at each other and share a giggle, glance off to the side, admire the
  // logo, tilt a head, blink, breathe, and each rests in a closed-mouth smile once (at different times). Every
  // event sits inside the cycle (none runs over its end) and everything else (breathing, twinkles, the logo's
  // shine, the background) repeats within it.
  function idleState(b, st, u, focus) {
    const tw = TOWARD[b], I = IDLE[b];
    const env = (t0, t1, rise = 0.25, fall = 0.3) => track(u, [[t0, 0], [t0 + rise, 1, 'out'], [t1 - fall, 1], [t1, 0]]);
    for (const [t0, t1, gx, gy, rot, dy] of I.looks) {
      const k = env(t0, t1) * focus;
      if (!k) continue;
      st.lx += 4.5 * gx * tw * k;
      st.ly += 3.5 * gy * k;
      st.head.rot += rot * tw * k;
      st.head.dy += dy * k;
    }
    const [g0, g1] = GIGGLE;
    const g = track(u, [[g0, 0], [g0 + 0.12, 1, 'out'], [g1 - 0.3, 1], [g1, 0]]);
    if (g) {
      st.happy = Math.max(st.happy, g);
      st.head.rot += -2 * tw * g;
      st.head.dy += -2 * g;
      st.bob += -1.6 * Math.abs(Math.sin(2 * Math.PI * 2.4 * (u - g0))) * g;
    }
    for (const tb of I.blinks) st.blink = Math.max(st.blink, Math.min(1, 1.6 * bump(u, tb, tb + 0.16)));
    const [h0, h1] = I.hush;
    st.open = Math.min(st.open, 1 - track(u, [[h0, 0], [h0 + 0.14, 1, 'io'], [h1 - 0.14, 1], [h1, 0, 'io']]));
  }

  // a wave at the viewer on request (wave()): the same friendly hand wave as in the story
  let waveAt = -1e9;
  function waveState(b, t) {
    const ph = b === 'panda' ? 0.17 : 0, s = t - waveAt;
    if (s < 0 || s > 2.6) return { up: 0, env: 0 };
    const up = track(s, [[ph, 0], [0.35 + ph, 1, 'out'], [1.9 + ph, 1], [2.3 + ph, 0, 'io']]);
    const w = Math.sin(2 * Math.PI * 1.6 * (s - 0.35 - ph)) * clamp((s - 0.35 - ph) / 0.3, 0, 1) * clamp((1.95 + ph - s) / 0.3, 0, 1);
    return { up, wave: up >= 0.5 ? 13 * w : 0, rot: up >= 0.5 ? 1.5 * w : 0, env: track(s, [[0, 0], [0.3, 1], [2.2, 1], [2.6, 0]]) };
  }

  // ------------------------------------------------------------------ matrices
  const rotAbout = (m, [px, py], deg) => DOMMatrix.fromMatrix(m).translate(px, py).rotate(deg).translate(-px, -py);
  function bearMatrix(b, st) {
    const [fx, fy] = FEET[b];
    return new DOMMatrix()
      .translate(st.dx, st.dy)
      .translate(fx, fy)
      .rotate(st.lean * TOWARD[b] + st.sway)
      .scale(1 + st.k, 1 - st.k)
      .translate(-fx, -fy);
  }
  function bodyMatrix(b, st, bm) {
    const m = DOMMatrix.fromMatrix(bm).translate(0, st.bob);
    if (st.breath) {
      const [fx] = FEET[b];
      return m.translate(fx, 900).scale(1 - st.breath * 0.4, 1 + st.breath).translate(-fx, -900);
    }
    return m;
  }
  function legMatrix(p, st, bm) {
    const left = p.name.endsWith('-l');
    const lift = left ? st.liftL : st.liftR;
    return rotAbout(bm, p.pivot, (left ? -1 : 1) * lift * 0.3).translate(0, -lift);
  }
  function headMatrix(b, st, body) {
    return rotAbout(DOMMatrix.fromMatrix(body).translate(0, st.head.dy), P[PRE[b] + '-head'].pivot, st.head.rot);
  }
  // the raised-arm drawing at the outer (natural) or inner (mirrored) shoulder;
  // `lower` (deg) swings it down toward hanging, `rot` adds the wave / reach
  function upArmMatrix(b, body, inner, lower, rot) {
    const [px, py] = P[PRE[b] + '-arm-up'].pivot;
    const side = inner ? -OUT_SIGN[b] : OUT_SIGN[b];
    const m = DOMMatrix.fromMatrix(body);
    if (inner) return m.translate(MIRROR_C[b] - px, py).rotate(side * lower + rot).scale(-1, 1).translate(-px, -py);
    return m.translate(px, py).rotate(side * lower + rot).translate(-px, -py);
  }

  // ------------------------------------------------------------------ drawing
  const imgs = {};
  function put(name, m, alpha = 1) {
    const p = P[name] || LP[name];
    const base = ctx.getTransform();
    ctx.setTransform(base.multiply(m));
    ctx.globalAlpha = alpha;
    ctx.drawImage(imgs[name], p.x, p.y);
    ctx.globalAlpha = 1;
    ctx.setTransform(base);
  }
  function withM(m, fn) {
    const base = ctx.getTransform();
    ctx.setTransform(base.multiply(m));
    fn();
    ctx.setTransform(base);
  }

  // the torso is slim at the shoulder to fit the lowered sleeve; a raised sleeve needs the art's
  // fuller shoulder, so fade that piece in as the arm comes up (mirrored for the inner arm)
  function drawShoulder(b, st, body, inner) {
    // the art's raised-arm shoulder, on whenever the raised drawing is in use, so the sleeve always
    // joins the body (without it a straight seam shows at the sleeve root while the arm is part-way).
    // Near rest the full cap, which the sleeve's soft root melts into; once the sleeve swings down,
    // the cap trimmed along the drawn shoulder line (the full one has a hood-rim point and a straight
    // cut that would show). Never faded: a fade looks ghostly.
    const up = (inner ? st.armIn : st.armOut).up;
    if (up < 0.5) return;
    const lower = (1 - up) * 2 * 50;
    put(PRE[b] + (lower < 6 ? '-shoulder-up' : '-shoulder-up-t'),
        inner ? DOMMatrix.fromMatrix(body).translate(MIRROR_C[b], 0).scale(-1, 1) : body);
  }

  // an arm is one of two drawings, lowered or raised; they swap mid-swing
  function drawArm(b, st, body, inner) {
    const a = inner ? st.armIn : st.armOut;
    const downName = PRE[b] + '-arm-out';            // the inner arm is the outer one, mirrored
    const side = inner ? -OUT_SIGN[b] : OUT_SIGN[b];
    if (a.up < 0.5) {
      const outSwing = a.up * 2 * 75;                // lowered arm lifts out to the side as it starts to rise
      const [px, py] = P[downName].pivot, ang = -side * outSwing + a.rot;   // pivot: the shoulder joint
      const m = DOMMatrix.fromMatrix(body);
      const am = inner ? m.translate(MIRROR_C[b] - px, py).rotate(ang).scale(-1, 1).translate(-px, -py)
                       : m.translate(px, py).rotate(ang).translate(-px, -py);
      // at rest the sleeve top melts into the hoodie; once it lifts off the body, fade in the outlined
      // drawing, then the full-width upper arm with its rounded shoulder (the drawn arm tapers to a point
      // at the top, which swung out would read as a thin cone)
      // (a clean one-frame swap: a crossfade shows the new shoulder as a see-through ghost)
      if (outSwing < 15) {
        put(downName, am);
        const crisp = clamp(a.up * 12, 0, 1);
        if (crisp > 0) put(downName + '-x', am, crisp);
      } else put(downName + '-f', am);
    } else {
      const lower = (1 - a.up) * 2 * 50;             // raised drawing comes in 50° low (out to the side), ends at 0
      const m = upArmMatrix(b, body, inner, lower, a.rot);
      // the paw waves from the wrist; it sits behind the cuff, which hides the joint
      const pw = PRE[b] + '-paw-up';
      put(pw, rotAbout(m, P[pw].pivot, a.wave));
      // near rest the sleeve root melts into the full shoulder cap; swung down, its upper root moves out
      // over the background, so that part is drawn solid (swaps in the same frame as the trimmed cap)
      put(PRE[b] + (lower < 6 ? '-arm-up' : '-arm-up-s'), m);
    }
  }

  function drawFace(b, st, hm) {
    const f = FACE[b], pre = PRE[b];
    withM(hm, () => {
      f.eyes.forEach((e, i) => {
        const ip = P[e.iris];
        ctx.save();
        ctx.beginPath(); ctx.ellipse(e.cx, e.cy, e.rx, e.ry, 0, 0, Math.PI * 2); ctx.clip();
        ctx.drawImage(imgs[e.iris], ip.x + st.lx, ip.y + st.ly);
        ctx.restore();
        drawLid(b, e, Math.max(st.blink, st.happy), st.happy);
      });
      const closed = 1 - st.open;
      if (closed > 0.01) {
        put(pre + '-mouth-closed', new DOMMatrix(), closed);
        drawMouthLine(b, st.smile, closed);
      }
    });
  }

  // lids are painted on a small offscreen canvas, then given a feathered elliptical edge
  const lidCv = document.createElement('canvas'), lidCtx = lidCv.getContext('2d');
  function drawLid(b, e, amt, happy) {
    if (amt < 0.02) return;
    const c1 = e.lid, c2 = e.lid2;
    const rx = e.rx + 4.5, ry = e.ry + 4.5;
    const top = e.cy - ry, bot = e.cy + ry;
    const lash = LASH[b];
    const full = amt >= 0.97;
    const edge = top + (bot - top) * amt, sag = ry * 0.45;
    const lidEdge = c => {
      c.moveTo(e.cx + rx + 2, edge - sag * 0.4);
      c.quadraticCurveTo(e.cx, edge + sag, e.cx - rx - 2, edge - sag * 0.4);
    };
    const m = ctx.getTransform(), k = Math.max(1, Math.hypot(m.a, m.b));
    const pad = 8, x0 = e.cx - rx - pad, y0 = top - pad, W = (rx + pad) * 2, H = (ry + pad) * 2;
    const pw = Math.ceil(W * k), ph = Math.ceil(H * k);
    if (lidCv.width < pw) lidCv.width = pw;
    if (lidCv.height < ph) lidCv.height = ph;
    const L = lidCtx;
    L.setTransform(1, 0, 0, 1, 0, 0); L.clearRect(0, 0, lidCv.width, lidCv.height);
    L.setTransform(k, 0, 0, k, -x0 * k, -y0 * k);
    const g = L.createLinearGradient(0, top, 0, bot);
    g.addColorStop(0, rgb(c1)); g.addColorStop(1, rgb(c2.map((v, i) => lerp(c1[i], v, 0.6))));
    L.fillStyle = g;
    L.beginPath();
    if (full) L.rect(x0, y0, W, H);
    else {
      L.moveTo(x0, y0); L.lineTo(x0 + W, y0); L.lineTo(e.cx + rx + 2, edge - sag * 0.4);
      L.quadraticCurveTo(e.cx, edge + sag, e.cx - rx - 2, edge - sag * 0.4); L.closePath();
    }
    L.fill();
    // feathered ellipse: solid over the eye opening, fading out into the fur
    L.globalCompositeOperation = 'destination-in';
    L.save(); L.translate(e.cx, e.cy); L.scale(1, ry / rx);
    const R = rx + 2.5, rg = L.createRadialGradient(0, 0, 0, 0, 0, R);
    rg.addColorStop(0, '#000'); rg.addColorStop((rx - 3) / R, '#000'); rg.addColorStop(1, 'rgba(0,0,0,0)');
    L.fillStyle = rg; L.fillRect(-R - 4, -R * 2, (R + 4) * 2, R * 4);
    L.restore();
    L.globalCompositeOperation = 'source-over';
    ctx.drawImage(lidCv, 0, 0, pw, ph, x0, y0, pw / k, ph / k);
    ctx.save();
    ctx.lineCap = 'round';
    if (full) {
      // closed-eye line: a soft "u" for a blink, a happy "∩" when laughing
      const w = e.rx * 0.95, yb = e.cy + 2;
      const dip = lerp(e.ry * 0.38, -e.ry * 0.62, happy);
      ctx.beginPath();
      ctx.moveTo(e.cx - w, yb - dip * 0.15);
      ctx.quadraticCurveTo(e.cx, yb + dip, e.cx + w, yb - dip * 0.15);
      ctx.lineWidth = lerp(3.2, 4.4, happy);
      if (b === 'panda') {
        ctx.save(); ctx.translate(0, 1.6); ctx.strokeStyle = 'rgba(255,255,255,.18)'; ctx.stroke(); ctx.restore();
      }
      ctx.strokeStyle = rgb(lash); ctx.stroke();
    } else {
      ctx.beginPath(); ctx.ellipse(e.cx, e.cy, rx - 1, ry - 1, 0, 0, Math.PI * 2); ctx.clip();
      ctx.beginPath(); lidEdge(ctx);
      ctx.lineWidth = 3; ctx.strokeStyle = rgb(lash); ctx.stroke();
    }
    ctx.restore();
  }

  function drawMouthLine(b, s, alpha) {
    const M = MOUTH[b];
    const L = [M.L[0] - 7 * s, M.L[1] - 9 * s], R = [M.R[0] + 7 * s, M.R[1] - 9 * s], C = [M.C[0], M.C[1] + 4 * s];
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.strokeStyle = rgb(M.col);
    ctx.lineWidth = M.w * 0.85;
    ctx.beginPath(); ctx.moveTo(M.ph[0], M.ph[1]); ctx.lineTo(C[0], C[1] - 1); ctx.stroke();
    ctx.lineWidth = M.w;
    ctx.beginPath();
    ctx.moveTo(L[0], L[1]);
    ctx.quadraticCurveTo(lerp(L[0], C[0], 0.5), C[1] + 3 + 3 * s, C[0], C[1]);
    ctx.quadraticCurveTo(lerp(C[0], R[0], 0.5), C[1] + 3 + 3 * s, R[0], R[1]);
    ctx.stroke();
    if (s > 0.3) {
      ctx.globalAlpha = alpha * clamp((s - 0.3) / 0.5, 0, 1) * 0.8;
      ctx.lineWidth = M.w * 0.75;
      ctx.beginPath(); ctx.moveTo(L[0] + 2, L[1] - 5); ctx.quadraticCurveTo(L[0] - 4, L[1], L[0] + 1, L[1] + 5); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(R[0] - 2, R[1] - 5); ctx.quadraticCurveTo(R[0] + 4, R[1], R[0] - 1, R[1] + 5); ctx.stroke();
    }
    ctx.restore();
  }

  function drawShadow(b, st) {
    const [fx, fy] = FEET[b];
    const lift = clamp(-st.dy / 60, 0, 1);
    ctx.save();
    ctx.translate(fx + st.dx, fy + 4);
    ctx.scale(1, 0.14);
    const r = 175 * (1 - 0.3 * lift);
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r);
    g.addColorStop(0, `rgba(76,29,149,${0.24 * (1 - 0.5 * lift)})`);
    g.addColorStop(1, 'rgba(76,29,149,0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function drawBear(b, t) {
    const st = bearState(b, t), pre = PRE[b];
    const bm = bearMatrix(b, st);
    const body = bodyMatrix(b, st, bm);
    const hm = headMatrix(b, st, body);
    put(pre + '-leg-l', legMatrix(P[pre + '-leg-l'], st, bm));
    put(pre + '-leg-r', legMatrix(P[pre + '-leg-r'], st, bm));
    put(pre + '-torso', body);
    drawShoulder(b, st, body, false);
    drawShoulder(b, st, body, true);
    if (st.armOut.up < 0.5) drawArm(b, st, body, false);
    if (st.armIn.up < 0.5) drawArm(b, st, body, true);
    put(pre + '-head', hm);
    drawFace(b, st, hm);
    if (st.armOut.up >= 0.5) drawArm(b, st, body, false);
    if (st.armIn.up >= 0.5) drawArm(b, st, body, true);
  }

  // ------------------------------------------------------------------ high five effects
  let HIT_POINT = [480, 520];
  function palmsAt(t) {
    return BEARS.map(b => {
      const st = bearState(b, t);
      const body = bodyMatrix(b, st, bearMatrix(b, st));
      const palm = b === 'brown' ? [92, 560] : [850, 600];      // palm centre in the raised drawing
      return upArmMatrix(b, body, true, 0, st.armIn.rot).transformPoint(new DOMPoint(...palm));
    });
  }
  function computeHitPoint() {
    const pts = palmsAt(T_HIT);
    HIT_POINT = [(pts[0].x + pts[1].x) / 2, (pts[0].y + pts[1].y) / 2];
  }
  function star(cx, cy, r, points, inner, rot) {
    ctx.beginPath();
    for (let i = 0; i < points * 2; i++) {
      const rr = i % 2 ? r * inner : r, a = rot + i * Math.PI / points - Math.PI / 2;
      ctx.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr);
    }
    ctx.closePath();
  }
  function drawBurst(t) {
    const s = t - T_HIT;
    if (s < 0 || s > 1.4) return;
    const [hx, hy] = HIT_POINT;
    ctx.save();
    if (s < 0.2) {
      const e = s / 0.2, r = 40 + 160 * E.out(e);
      const g = ctx.createRadialGradient(hx, hy, 0, hx, hy, r);
      g.addColorStop(0, `rgba(255,255,255,${0.95 * (1 - e)})`);
      g.addColorStop(0.5, `rgba(255,236,150,${0.6 * (1 - e)})`);
      g.addColorStop(1, 'rgba(255,236,150,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(hx, hy, r, 0, Math.PI * 2); ctx.fill();
    }
    if (s < 0.42) {
      const e = s / 0.42, n = 14;
      for (let i = 0; i < n; i++) {
        const a = i / n * Math.PI * 2 + 0.2, w = 0.11 * (1 - e) + 0.02;
        const r0 = 60 + 140 * E.out(e), r1 = r0 + (80 + 55 * (i % 2)) * (1 - e * 0.6);
        ctx.fillStyle = i % 2 ? BRAND.white : BRAND.yellow;
        ctx.globalAlpha = 1 - e;
        ctx.beginPath();
        ctx.moveTo(hx + Math.cos(a - w) * r0, hy + Math.sin(a - w) * r0);
        ctx.lineTo(hx + Math.cos(a) * r1, hy + Math.sin(a) * r1);
        ctx.lineTo(hx + Math.cos(a + w) * r0, hy + Math.sin(a + w) * r0);
        ctx.closePath(); ctx.fill();
      }
    }
    if (s < 0.45) {
      const e = s / 0.45;
      ctx.globalAlpha = 1 - e;
      ctx.strokeStyle = BRAND.yellow; ctx.lineWidth = 14 * (1 - e) + 1;
      ctx.beginPath(); ctx.arc(hx, hy, 40 + 190 * E.out(e), 0, Math.PI * 2); ctx.stroke();
    }
    const cols = [BRAND.yellow, BRAND.pink, BRAND.purple, BRAND.white, BRAND.yellow];
    for (let i = 0; i < 16; i++) {
      const life = 0.85 + 0.45 * rnd(i);
      if (s > life) continue;
      const a = i / 16 * Math.PI * 2 + rnd(i + 40) * 0.5 - Math.PI / 2;
      const v = 380 + 300 * rnd(i + 80);
      const x = hx + Math.cos(a) * v * s, y = hy + Math.sin(a) * v * s + 650 * s * s;
      ctx.globalAlpha = clamp(1.4 * (1 - s / life), 0, 1);
      ctx.fillStyle = cols[i % cols.length];
      ctx.strokeStyle = 'rgba(76,29,149,.35)'; ctx.lineWidth = 2;
      star(x, y, 10 + 9 * rnd(i + 120), 5, 0.5, s * (4 + 6 * rnd(i + 7)) * (i % 2 ? 1 : -1));
      ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }
  function drawShout(t) {
    const s = t - (T_HIT + 0.04);
    if (s < 0 || s > 1.25) return;
    const sc = track(s, [[0, 0.2], [0.18, 1.15, 'out'], [0.3, 1]]);
    const alpha = s > 0.95 ? 1 - (s - 0.95) / 0.3 : 1;
    ctx.save();
    ctx.globalAlpha = clamp(alpha, 0, 1);
    ctx.translate(HIT_POINT[0], HIT_POINT[1] - 265 - 16 * s);
    ctx.rotate(-0.06);
    ctx.scale(sc, sc);
    const im = imgs['high-five'];                  // baked at 2x by build/bake_shout.js
    ctx.drawImage(im, -im.width / 4, -im.height / 4, im.width / 2, im.height / 2);
    ctx.restore();
  }

  // ------------------------------------------------------------------ logo
  let wordLayer = null, wordCtx = null;
  function letterState(i, t) {
    const t0 = T_LOGO + i * LETTER_GAP;
    if (t < t0) return null;
    const a = (t - t0) / LETTER_FALL;
    if (a < 1) {
      // a little hop: springs up out of its spot (growing from small), then drops back onto it
      const RISE = 0.55;
      const dy = a < RISE ? lerp(70, -55, E.out(a / RISE)) : lerp(-55, 0, E.in((a - RISE) / (1 - RISE)));
      const g = clamp(a / RISE, 0, 1);
      const sc = lerp(0.25, 1, E.out(g));
      return { dy, rot: (i % 2 ? 6 : -6) * (1 - a), sx: sc * 0.96, sy: sc * 1.05, alpha: clamp(a / 0.2, 0, 1) };
    }
    const s = t - t0 - LETTER_FALL;
    const sq = 0.15 * bump(s, 0, 0.11) - 0.05 * bump(s, 0.11, 0.3);
    const dy = -20 * bump(s, 0.08, 0.3) - 6 * bump(s, 0.3, 0.42);
    return { dy, rot: 0, sx: 1 + sq * 0.7, sy: 1 - sq };
  }
  function popState(name, t) {
    const t0 = landTime(4) + 0.18;
    if (name === 'games') {
      const sc = track(t, [[t0, 0], [t0 + 0.28, 1.14, 'out'], [t0 + 0.44, 1]]);
      return sc > 0.001 ? { sc, alpha: 1 } : null;
    }
    const sc = track(t, [[t0 + 0.22, 0.4], [t0 + 0.52, 1.06, 'out'], [t0 + 0.68, 1]]);
    const alpha = track(t, [[t0 + 0.22, 0], [t0 + 0.38, 1]]);
    return alpha > 0.001 ? { sc, alpha } : null;
  }
  function drawWord(t) {
    if (NOLOGO || t < T_LOGO) return;
    const shineAt = shinePhase(t);
    const shining = shineAt >= 0 && shineAt < 0.9;
    const target = shining ? wordCtx : ctx;
    const restore = ctx.getTransform();
    const base = restore.multiply(LOGO_M);
    if (shining) {
      if (wordLayer.width !== view.cw || wordLayer.height !== view.ch) { wordLayer.width = view.cw; wordLayer.height = view.ch; }
      wordCtx.setTransform(1, 0, 0, 1, 0, 0);
      wordCtx.clearRect(0, 0, view.cw, view.ch);
    }
    const putL = (name, m, alpha = 1) => {
      const p = LP[name];
      target.setTransform(base.multiply(m));
      target.globalAlpha = alpha;
      target.drawImage(imgs[name], p.x, p.y);
      target.globalAlpha = 1;
    };
    LETTERS.forEach((name, i) => {
      const ls = letterState(i, t);
      if (!ls) return;
      const [px, py] = LP[name].pivot;
      putL(name, new DOMMatrix().translate(0, ls.dy).translate(px, py).rotate(ls.rot).scale(ls.sx, ls.sy).translate(-px, -py), ls.alpha ?? 1);
    });
    for (const name of ['games', 'pill']) {
      const ps = popState(name, t);
      if (!ps) continue;
      const [px, py] = LP[name].pivot;
      putL(name, new DOMMatrix().translate(px, py).scale(ps.sc).translate(-px, -py), ps.alpha);
    }
    target.setTransform(restore);
    if (shining) {
      const u = shineAt / 0.9;
      wordCtx.setTransform(base);
      wordCtx.globalCompositeOperation = 'source-atop';
      const x = lerp(150, 1250, E.io(u));
      const g = wordCtx.createLinearGradient(x - 120, 200, x + 120, 420);
      g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      wordCtx.fillStyle = g; wordCtx.fillRect(100, 150, 1300, 520);
      wordCtx.globalCompositeOperation = 'source-over';
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(wordLayer, 0, 0);
      ctx.setTransform(restore);
    }
  }
  function drawDust(t) {
    if (NOLOGO) return;
    for (let i = 0; i < LETTERS.length; i++) {
      const s = t - landTime(i);
      if (s < 0 || s > 0.5) continue;
      const p = LP[LETTERS[i]];
      withM(LOGO_M, () => {
        const by = p.y + p.h - 6;
        for (let j = 0; j < 6; j++) {
          const side = j < 3 ? -1 : 1, k = j % 3;
          const x0 = side < 0 ? p.x + 10 : p.x + p.w - 10;
          const x = x0 + side * (30 + 26 * k) * E.out(s / 0.5), y = by - (12 + 10 * k) * E.out(s / 0.5);
          ctx.globalAlpha = 0.55 * (1 - s / 0.5);
          ctx.fillStyle = '#d9c6f5';
          ctx.beginPath(); ctx.arc(x, y, 9 + 9 * (s / 0.5) + 3 * k, 0, Math.PI * 2); ctx.fill();
        }
        ctx.globalAlpha = 1;
      });
    }
  }
  const TWINKLES = [[20, 1290, 0.0], [945, 1200, 0.55], [480, 350, 1.1], [-60, 400, 0.8], [1000, 420, 0.3]];   // clear of the raised paws and the logo
  function drawTwinkles(t) {
    if (t < 7.2) return;
    for (const [x, y, off] of TWINKLES) {
      const s = Math.pow(Math.max(0, Math.sin(2 * Math.PI * twinkleCycles(t, off))), 3);
      if (s < 0.02) continue;
      ctx.save(); ctx.globalAlpha = s; ctx.fillStyle = BRAND.yellow;
      star(x, y, 16 * s, 4, 0.28, 0); ctx.fill(); ctx.restore();
    }
  }
  function drawCaption(t) {
    if (!CAPTION || t < 7.2) return;
    ctx.save();
    ctx.globalAlpha = clamp((t - 7.2) / 0.4, 0, 1);
    ctx.font = '800 44px Nunito, system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillStyle = '#6b3fb8';
    ctx.fillText(CAPTION, 480, FOCUS.y + FOCUS.h + 45 - 16 * (1 - ctx.globalAlpha));
    ctx.restore();
  }

  // ------------------------------------------------------------------ background
  function drawBackground(t) {
    if (CALM) t = 0;
    const { cw, ch } = view;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, cw, ch);
    if (!BG) return;
    const g = ctx.createRadialGradient(cw / 2, ch * 0.42, 0, cw / 2, ch / 2, Math.hypot(cw, ch) * 0.6);
    g.addColorStop(0, '#fdfaff'); g.addColorStop(0.5, '#f2e9fd'); g.addColorStop(1, '#dccbf4');
    ctx.fillStyle = g; ctx.fillRect(0, 0, cw, ch);
    const blobs = [[0.12, 0.2, '#c9a8f7'], [0.88, 0.18, '#f9b4d7'], [0.8, 0.86, '#c9a8f7'], [0.16, 0.84, '#fde59a'], [0.5, 0.06, '#fde59a']];
    const R = Math.max(cw, ch) * 0.28;
    blobs.forEach(([x, y, c], i) => {
      const bx = (x + 0.02 * Math.sin(drift(t, 0.4) + i * 2)) * cw, by = (y + 0.02 * Math.cos(drift(t, 0.33) + i)) * ch;
      const bg = ctx.createRadialGradient(bx, by, 0, bx, by, R);
      bg.addColorStop(0, c + '55'); bg.addColorStop(1, c + '00');
      ctx.fillStyle = bg; ctx.fillRect(bx - R, by - R, 2 * R, 2 * R);
    });
  }

  // ------------------------------------------------------------------ frame
  function renderAt(t) {
    layout();
    drawBackground(t);
    const { s, ox, oy } = view;
    let sx = 0, sy = 0;
    if (t > T_HIT && t < T_HIT + 0.35) {
      const d = Math.pow(1 - (t - T_HIT) / 0.35, 2);
      sx = Math.sin(t * 91) * 6 * d; sy = Math.cos(t * 77) * 5 * d;
    }
    ctx.setTransform(s, 0, 0, s, ox + sx * s, oy + sy * s);
    BEARS.forEach(b => drawShadow(b, bearState(b, t)));
    drawWord(t);
    drawDust(t);
    drawBear('panda', t);
    drawBear('brown', t);
    drawBurst(t);
    drawShout(t);
    drawTwinkles(t);
    drawCaption(t);
    if (LOOP && t > DUR - 0.45 && t <= DUR) {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      const a = (t - (DUR - 0.45)) / 0.45;
      if (!BG) { ctx.globalCompositeOperation = 'destination-out'; ctx.fillStyle = `rgba(0,0,0,${a})`; }
      else ctx.fillStyle = `rgba(239,230,251,${a})`;
      ctx.fillRect(0, 0, view.cw, view.ch);
      ctx.globalCompositeOperation = 'source-over';
    }
  }

  // ------------------------------------------------------------------ loading
  const load = (name, src) => new Promise((res, rej) => {
    const im = new Image();
    im.onload = res; im.onerror = () => rej(new Error('could not load ' + src));
    im.src = src; imgs[name] = im;
  });
  const rigNames = RIG.parts.filter(p => !p.mask).map(p => p.name);
  const logoNames = [...LETTERS, 'games', 'pill', 'high-five'];
  const ready = Promise.all([
    ...rigNames.map(n => load(n, SRC(n, 'rig'))),
    ...logoNames.map(n => load(n, SRC(n, 'parts'))),
  ]).then(() => Promise.all(Object.values(imgs).map(im => (im.decode ? im.decode().catch(() => {}) : null))))
    .then(() => {
      wordLayer = document.createElement('canvas');
      wordCtx = wordLayer.getContext('2d');
      layout();
      computeHitPoint();
    });

  // ------------------------------------------------------------------ playing
  // play({ from, to, speed, loop, onEnd, onFrame, idleFps }): `to` defaults to forever (the story, then the
  // idle); `loop` repeats from..to; the idle draws at idleFps (default 30) to spare the battery
  let raf = 0, run = null, now_t = 0;
  function tick(now) {
    const p = run;
    if (!p) return;
    if (p.start === null) p.start = now - p.offset;
    let t = p.from + (now - p.start) / 1000 * p.speed;
    if (p.loop && Number.isFinite(p.to)) t = p.from + ((t - p.from) % (p.to - p.from));
    if (t >= p.to) {
      now_t = p.to; renderAt(p.to);
      run = null; raf = 0;
      if (p.onEnd) p.onEnd();
      return;
    }
    now_t = t;
    if (!(t > DUR && p.idleFps && now - p.drawn < 1000 / p.idleFps - 4)) { renderAt(t); p.drawn = now; }
    if (p.onFrame) p.onFrame(t);
    raf = requestAnimationFrame(tick);
  }
  function play(o = {}) {
    stop();
    run = { from: o.from || 0, to: o.to ?? Infinity, speed: o.speed || 1, loop: !!o.loop, onEnd: o.onEnd, onFrame: o.onFrame,
            idleFps: o.idleFps ?? 30, start: null, offset: 0, drawn: -1e9 };
    waveAt = -1e9;
    raf = requestAnimationFrame(tick);
  }
  function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; run = null; }
  function pause() { if (run && raf) { cancelAnimationFrame(raf); raf = 0; run.offset = (now_t - run.from) / run.speed * 1000; } }
  function resume() { if (run && !raf) { run.start = null; raf = requestAnimationFrame(tick); } }
  // wave at the viewer: only in the idle, and not while already waving
  function wave() {
    if (now_t < DUR - 1.8 || now_t - waveAt < 2.7) return false;
    waveAt = now_t;
    return true;
  }

  return {
    ready, renderAt, layout, bearState, palmsAt, play, stop, pause, resume, wave,
    duration: DUR, idlePeriod: IDLE_P,
    get time() { return now_t; },
    get playing() { return !!run; },
  };
}
