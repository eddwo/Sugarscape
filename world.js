/* The rules of the world, for the browser. No graphics in here.

   This is the twin of world.py, and world.py is the one that counts. test_match.py checks
   that both give exactly the same world, day by day. So if you change a rule here, change it
   there too, and keep random choices in the same order. Then run update_island.py, which copies
   this file into the island page.

     const w = new World({ tax: true }, 26);
     const day = w.step();          // a record of everything that happened that day
*/
const DIRS = [[0, -1], [0, 1], [1, 0], [-1, 0]];     // north, south, east, west
const HILLS = [[29, 9], [10, 30]];                   // north-east and south-west
const BANDS = [3.6, 7.2, 11.2, 15.2];                // radius of the ground holding 4, 3, 2 and 1 sugar

const CONFIG = {
  // the world
  size: 40,
  population: 140,                // every death is replaced, so this stays constant
  wild: 0,                        // scatters spots of 1 or 2 sugar so no square is more than this many steps from some. 0: none
  regrow: 1,                      // sugar grown back per square per day
  start_sugar: 15,
  start_age: 20,                  // the first generation starts at a random age from 0 to this
  // Vera and Pim
  vera_vision: 6,
  vera_metabolism: 1,
  pim_vision: 1,
  pim_metabolism: 4,
  // seeing and moving
  view: 'cross',                  // 'cross' (straight lines north, south, east and west) or 'circle' (all round)
  movement: 'walk',               // 'walk' (one square a day) or 'jump' (straight there)
  jump_cost: 1,                   // sugar per square beyond the first, when jumping
  // newcomers
  birthplace: 'near',             // 'near' (within 3 squares of whoever died) or 'anywhere'
  estate: 'child',                // who gets a dead creature's sugar: 'child', 'young' (all aged 10 or less) or 'lost'
  graves_block_births: false,
  grave_days: 25,                 // how long a gravestone stands (Vera's and Pim's stay for good)
  // the Committee's rules
  tax: false,
  tax_rate: 0.10,                 // taken each day from anything above the threshold
  tax_threshold: 25,
  tax_needy: 15,                  // shared among everyone with less than this
  share: false,
  max_stay: 2,
  share_by: 'square',             // 'square': step off that square. 'hill': the first version, which marches you off the hill
  ban_sight: false,
  box_six: false,
  // talking: once a day, after moving and eating, each creature can pass on a tip about sugar it can see
  talk: 'off',                    // 'off', 'announce' (to all in earshot), 'one' (anyone near), 'poorer' (one much poorer)
                                  // or 'struggling' (whoever near looks to have the fewest days left)
  notice: 'earshot',              // who a teller can reach: 'earshot' (anyone close) or 'sight' (anyone it can see)
  earshot: 3,                     // how many squares a voice carries, counted in steps
  poorer_than: 0.5,               // "much poorer" means having less than this share of the teller's sugar
  fine_from: 10,                  // 'struggling' only: with this many days left or more, a creature just looks fine
  fitted: true,                   // the teller allows for the listener's eyes and appetite, instead of assuming its own
  heed: 'always',                 // when a listener follows a tip that promises more than it can see: 'always',
                                  // 'afford' (its sugar would last the walk), 'content' (only if what it can see
                                  // won't cover what it burns) or 'both'
  // memory: what each creature has noticed for itself. It's never told where it is, or anyone's eyesight or appetite
  memory: false,                  // keep notes on its own last steps and on everyone it has seen. Changes nothing by itself
  thanks: false,                  // a listener says so if it can already see the sugar, and the teller remembers (keeps notes too)
  // lookouts: a rich, far-sighted creature that reads of starvation in the paper goes to watch over the bare land
  lookouts: false,
  lookout_top: 0.10,              // it must be among this share of the richest
  lookout_sight: 4,               // and see at least this far
  lookout_calm: 5,                // it goes home after this many days with nobody starving, or if no longer in the richer half
  lookout_days: 0,                // if set, forget rank: it goes with this many days of sugar in hand, and home at under half that
  lookout_home: 0,                // goes home with fewer days in hand than this, instead of half. 0: half
  lookout_gives: false            // each day on watch it gives a box of six to whoever it can see with the fewest days left
};

const CHOICES = { view: ['cross', 'circle'], notice: ['earshot', 'sight'], movement: ['walk', 'jump'], birthplace: ['near', 'anywhere'],
  estate: ['child', 'young', 'lost'], share_by: ['square', 'hill'],
  talk: ['off', 'announce', 'one', 'poorer', 'struggling'],
  heed: ['always', 'afford', 'content', 'both'] };

const STEPS_KEPT = 20;            // how many of its own days' moves a creature remembers

class Random {                    // a small random number generator (mulberry32), written identically in Python
  constructor(seed) { this.state = seed >>> 0; }
  next() {                                             // a number from 0 up to, but not including, 1
    const a = this.state = (this.state + 0x6D2B79F5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  whole(low, high) { return low + Math.floor(this.next() * (high - low + 1)); }   // both ends included
  pick(items) { return items[Math.floor(this.next() * items.length)]; }
  shuffle(items) {
    for (let i = items.length - 1; i > 0; i--) {
      const j = this.whole(0, i);
      [items[i], items[j]] = [items[j], items[i]];
    }
  }
}

class World {
  constructor(settings = {}, seed = 0) {
    for (const s in settings) if (!(s in CONFIG)) throw new Error(`There is no setting called ${s}`);
    const config = this.config = { ...CONFIG, ...settings };
    for (const s in CHOICES) if (!CHOICES[s].includes(config[s])) throw new Error(`${s} must be one of ${CHOICES[s].join(', ')}`);
    this.seed = seed;
    // separate streams, so a rule that changes one doesn't reshuffle the others
    [this.setup, this.daily, this.births] = [0, 1, 2].map(n => new Random(seed * 3 + n));
    this.voices = new Random(seed + 2000000000);
    this.views = {};                                   // worked out once for each strength of eyesight
    this.day = 0;
    this.next_id = 1;
    this.starved = this.old_age = 0;
    this.deaths = {};                                  // name -> [day, cause]
    const n = config.size;
    this.squares = Array.from({ length: n * n }, (_, i) => i);
    this.land = this.squares.map(i => World.level(i % n, Math.floor(i / n)));      // the hills
    this.cap = [...this.land];                         // the most sugar each square can hold
    if (config.wild) this.scatter(new Random(seed + 3000000000));
    this.sugar = [...this.cap];
    this.at = this.squares.map(() => null);            // who is on each square
    this.creatures = [];                               // everyone alive, oldest arrival first
    this.graves = new Map();                           // square -> { square, id, name, day }

    const middling = this.squares.filter(i => this.land[i] >= 1 && this.land[i] <= 2);
    for (const [name, vision, metabolism] of [['Vera', config.vera_vision, config.vera_metabolism],
      ['Pim', config.pim_vision, config.pim_metabolism]]) {
      const square = this.setup.pick(middling.filter(i => !this.at[i]));
      this.add(square, vision, metabolism, config.start_sugar, 0, 100, name);
    }
    while (this.creatures.length < config.population) {
      const square = this.setup.pick(this.squares.filter(i => !this.at[i]));
      const age = this.setup.whole(0, config.start_age);
      this.stranger(this.setup, square, config.start_sugar, age);
    }
    this.quiet = -1;                                   // days since anyone starved; printing the first paper makes it 0
    this.paper = this.print_paper(0);
  }

  static level(x, y) {
    const nearest = Math.min(...HILLS.map(([hx, hy]) => (x - hx) ** 2 + (y - hy) ** 2));
    return BANDS.filter(r => nearest <= r * r).length;
  }

  /* Go over the bare squares in random order, planting wherever there's no sugar close enough yet. */
  scatter(random) {
    const n = this.config.size, reach = this.config.wild, around = [];
    for (let dy = -reach; dy <= reach; dy++) for (let dx = -reach; dx <= reach; dx++)
      if (Math.abs(dx) + Math.abs(dy) <= reach) around.push([dx, dy]);
    const bare = this.squares.filter(i => this.land[i] === 0);
    random.shuffle(bare);
    for (const i of bare) {
      const x = i % n, y = Math.floor(i / n);
      if (!around.some(([dx, dy]) => x + dx >= 0 && x + dx < n && y + dy >= 0 && y + dy < n && this.cap[(y + dy) * n + x + dx]))
        this.cap[i] = random.whole(1, 2);
    }
  }

  add(square, vision, metabolism, sugar, age, max_age, name = '') {
    const c = { id: this.next_id++, square, vision, metabolism, sugar, age, max_age, name,
      inherited: 0,                                    // how much of its first sugar came from whoever it replaced
      stay: this.cap[square] >= 3 ? 1 : 0,             // days in a row on rich ground (see share_by)
      watch: null,                                     // a lookout's purpose: [step east, step south, day it set out]
      path: [],                                        // its last moves, newest last: [steps east, steps south], [0, 0] for a day it stayed put
      notes: new Map(),                                // what it knows of others it has come across, by id: see World.note
      tip: null };                                     // remembered advice: [steps east, steps south, sugar promised], from where it stands
    this.at[square] = c;
    this.creatures.push(c);
    return c;
  }

  stranger(random, square, sugar, age) {
    const vision = random.whole(1, 6);
    const metabolism = random.whole(1, 4);
    return this.add(square, vision, metabolism, sugar, age, random.whole(60, 100));
  }

  /* ---- choosing where to go
     Head for the most sugar in sight, then the nearest, then at random.
     A tip wins if it promises more than anything in sight.
     Returns [where it ends up today, what it was heading for, travel cost, most sugar seen, following a tip?]. */
  choose(c) {
    const config = this.config, n = config.size, here = c.square;
    const x = here % n, y = Math.floor(here / n);
    const vision = config.ban_sight ? 1 : c.vision;
    const moved_on = config.share && this.cap[here] >= 3 && c.stay >= config.max_stay;

    const avoid_rich = moved_on && config.share_by === 'hill';

    let seen = this.sugar[here];
    let best_value = -1, best_far = 0, ties = [];
    if (!moved_on) { best_value = this.sugar[here]; ties = [[here, here, 0]]; }
    for (const [dx, dy, far] of this.view(vision)) {
      const tx = x + dx, ty = y + dy;
      if (!(tx >= 0 && tx < n && ty >= 0 && ty < n)) continue;
      const target = ty * n + tx;
      seen = Math.max(seen, this.sugar[target]);
      if (this.at[target] || (avoid_rich && this.cap[target] >= 3)) continue;
      const cost = config.movement === 'walk' ? 0 : config.jump_cost * (far - 1);
      if (cost && cost >= c.sugar) continue;           // can't afford the trip
      const value = this.sugar[target] - cost;
      if (ties.length && (value < best_value || (value === best_value && far > best_far))) continue;
      let end = target;
      if (config.movement === 'walk') {
        end = this.step_towards(here, dx, dy, false);
        if (end === null) continue;                    // someone is in the way
      }
      if (value > best_value || far < best_far || !ties.length) { best_value = value; best_far = far; ties = []; }
      ties.push([end, target, cost]);
    }
    if (c.tip) {
      const [east, south, promised] = c.tip;
      if (this.in_sight(east, south, vision)) c.tip = null;      // from here it can see for itself
      else if (promised > best_value && this.worth_it(c, east, south, best_value)) {
        const step = this.step_towards(here, east, south, avoid_rich);
        if (step !== null) return [step, here + south * n + east, 0, seen, true];
      }
    }
    if (!ties.length) {                                // told to move on, with nowhere allowed in sight
      ties = this.neighbours(here).filter(i => !this.at[i]).map(i => [i, i, 0]);
      if (!ties.length) ties = [[here, here, 0]];
    }
    const [end, target, cost] = ties.length === 1 ? ties[0] : this.daily.pick(ties);
    return [end, target, cost, seen, false];
  }

  /* The squares a creature can see, as [east, south, steps away]. */
  view(vision) {
    if (!this.views[vision]) {
      const squares = [];
      if (this.config.view === 'cross') {
        for (const [dx, dy] of DIRS) for (let far = 1; far <= vision; far++) squares.push([dx * far, dy * far]);
      } else {
        for (let dy = -vision; dy <= vision; dy++) for (let dx = -vision; dx <= vision; dx++) {
          const d = dx * dx + dy * dy;
          if (d > 0 && d <= vision * vision) squares.push([dx, dy]);
        }
      }
      this.views[vision] = squares.map(([dx, dy]) => [dx, dy, Math.abs(dx) + Math.abs(dy)]);
    }
    return this.views[vision];
  }

  in_sight(east, south, vision) {
    if (this.config.view === 'cross') return (east === 0 || south === 0) && Math.abs(east) + Math.abs(south) <= vision;
    return east * east + south * south <= vision * vision;
  }

  /* The next square on the way there: the longer way first, or the other if someone is in the way. */
  step_towards(here, east, south, avoid_rich) {
    const n = this.config.size, ways = east ? [here + (east > 0 ? 1 : -1)] : [];
    if (south) ways.splice(Math.abs(south) > Math.abs(east) ? 0 : 1, 0, here + (south > 0 ? n : -n));
    for (const step of ways) if (!this.at[step] && !(avoid_rich && this.cap[step] >= 3)) return step;
    return null;
  }

  neighbours(square) {
    const n = this.config.size, x = square % n, y = Math.floor(square / n);
    return DIRS.filter(([dx, dy]) => x + dx >= 0 && x + dx < n && y + dy >= 0 && y + dy < n).map(([dx, dy]) => (y + dy) * n + x + dx);
  }

  /* ---- the newspaper, and what it makes some creatures do
     What everyone can read in the morning: yesterday's deaths, and how wealth was spread. */
  print_paper(starved) {
    this.quiet = starved ? 0 : this.quiet + 1;
    return { day: this.day, starved, quiet: this.quiet, wealth: this.creatures.map(c => c.sugar).sort((a, b) => a - b) };
  }

  /* The share of creatures poorer than this one, as it can work out from the paper. */
  place(c) {
    const wealth = this.paper.wealth;
    return wealth.filter(s => s < c.sugar).length / wealth.length;
  }

  /* Become a lookout, carry on being one, or go home? */
  make_up_mind(c) {
    const config = this.config, place = this.place(c);
    let rich = place >= 1 - config.lookout_top, poor = place < 0.5;
    if (config.lookout_days) {
      rich = World.days_left(c) >= config.lookout_days; poor = World.days_left(c) < (config.lookout_home || config.lookout_days / 2);
    }
    if (c.watch) {
      if (this.paper.quiet >= config.lookout_calm || poor) c.watch = null;
    } else if (this.paper.starved && rich && c.vision >= config.lookout_sight)
      c.watch = [...this.voices.pick(DIRS), this.day];
  }

  /* Walk one way until the land ahead is bare, then stand there. At the sea, try another way. */
  patrol(c) {
    const n = this.config.size, here = c.square, [dx, dy, since] = c.watch;
    const x = here % n + dx, y = Math.floor(here / n) + dy;
    if (!(x >= 0 && x < n && y >= 0 && y < n)) {
      c.watch = [...this.voices.pick(DIRS.filter(d => d[0] !== dx || d[1] !== dy)), since];
      return here;
    }
    const ahead = y * n + x;
    return this.land[ahead] === 0 || this.at[ahead] ? here : ahead;
  }

  /* A box of six, though the giver always keeps 20. */
  give(c, friend, events) {
    const e = events.get(c.id);
    e.gave = Math.min(6, c.sugar - 20); e.helped = friend.id;
    c.sugar -= e.gave;
    friend.sugar += e.gave;
    events.get(friend.id).got += e.gave;
  }

  /* ---- memory */
  /* What c remembers of o. A blank page if they're new to each other. */
  note(c, o) {
    if (!c.notes.has(o.id)) c.notes.set(o.id, {
      days: 0,                                         // days c has had it in sight
      struggling: 0,                                   // and how many of those it looked close to running out
      sees: 1,                                         // it can see at least this far, going by what it has said
      most: null,                                      // and no further than this. null: no idea
      last: c.age });                                  // how old c was when it last came across it
    return c.notes.get(o.id);
  }

  /* Once a day, after moving: note who is in sight and how they look. */
  look_round(c) {
    const n = this.config.size, row = i => Math.floor(i / n), vision = this.config.ban_sight ? 1 : c.vision;
    for (const o of this.creatures)
      if (o !== c && this.at[o.square] === o && this.in_sight(o.square % n - c.square % n, row(o.square) - row(c.square), vision)) {
        const page = this.note(c, o);
        page.days++;
        if (World.days_left(o) < this.config.fine_from) page.struggling++;
        page.last = c.age;
      }
  }

  /* How far you must be able to see to see a square this many steps away. null: no eyesight would do. */
  sight_needed(east, south) {
    if (this.config.view === 'cross' && east && south) return null;
    let needed = 1;
    while (!this.in_sight(east, south, needed)) needed++;
    return needed;
  }

  /* c told o about a square, and o either said it could see it already or didn't. Both learn a little about the other's eyes. */
  learn(c, o, goal, can_see) {
    const n = this.config.size, row = i => Math.floor(i / n);
    const told = this.note(c, o), heard = this.note(o, c);
    told.last = c.age; heard.last = o.age;
    let needed = this.sight_needed(goal[0] - c.square % n, goal[1] - row(c.square));
    heard.sees = Math.max(heard.sees, needed);         // c must be able to see what it's talking about
    needed = this.sight_needed(goal[0] - o.square % n, goal[1] - row(o.square));
    if (this.config.thanks && needed) {
      if (can_see) told.sees = Math.max(told.sees, needed);
      else told.most = told.most === null ? needed - 1 : Math.min(told.most, needed - 1);
    }
  }

  /* ---- talking */
  static days_left(c) { return c.sugar / c.metabolism; }     // how long its sugar would last if it found no more

  /* Does this creature think a tip is worth following? If not, it still remembers it. */
  worth_it(c, east, south, in_view) {
    const heed = this.config.heed;
    if ((heed === 'afford' || heed === 'both') && c.sugar <= c.metabolism * (Math.abs(east) + Math.abs(south)))
      return false;                                    // it would starve on the way, if it found nothing to eat
    if ((heed === 'content' || heed === 'both') && in_view >= c.metabolism) return false;   // it can live on what it sees already
    return true;
  }

  /* Pass on a tip about sugar this creature can see. */
  speak(c, events) {
    const config = this.config, n = config.size, row = i => Math.floor(i / n);
    const x = c.square % n, y = row(c.square);
    const vision = config.ban_sight ? 1 : c.vision;
    const reaches = (east, south) => config.notice === 'sight' ? this.in_sight(east, south, vision)
      : Math.abs(east) + Math.abs(south) <= config.earshot;
    let near = this.creatures.filter(o => o !== c && this.at[o.square] === o
      && reaches(o.square % n - x, row(o.square) - y)
      && (config.talk !== 'poorer' || o.sugar < c.sugar * config.poorer_than));
    if (config.talk === 'struggling') {                // all it can tell about the others is how many days they have left,
      near = near.filter(o => World.days_left(o) < config.fine_from);          // and not even that if they look fine
      const fewest = Math.min(...near.map(World.days_left));
      near = near.filter(o => World.days_left(o) === fewest);
    }
    if (!near.length) return;
    const known = [];                                  // squares it can see with sugar on and nobody there
    for (const [dx, dy] of this.view(vision)) {
      const tx = x + dx, ty = y + dy;
      if (tx >= 0 && tx < n && ty >= 0 && ty < n && this.sugar[ty * n + tx] > 0 && !this.at[ty * n + tx]) known.push([tx, ty]);
    }
    let listeners, goal;
    if (config.talk === 'announce') {
      listeners = near; goal = this.best_for(c, vision, n * 2, known, false);
    } else {
      const o = near.length === 1 ? near[0] : this.voices.pick(near);
      let [eyes, lasts] = config.talk === 'struggling' ? [1, World.days_left(o)]     // everyone can see one square, so it assumes no more than that
        : config.fitted ? [o.vision, World.days_left(o)] : [c.vision, o.sugar / c.metabolism];
      if (config.thanks && c.notes.has(o.id)) {        // it goes by what o has said before
        const page = c.notes.get(o.id);
        eyes = Math.max(eyes, page.sees);
        if (page.most !== null) eyes = Math.min(eyes, page.most);
      }
      listeners = [o]; goal = this.best_for(o, config.ban_sight ? 1 : eyes, lasts, known, true);
    }
    if (!goal) return;
    const sugar = this.sugar[goal[1] * n + goal[0]];
    for (const o of listeners) {
      const tip = [goal[0] - o.square % n, goal[1] - row(o.square), sugar];
      const kept = !o.tip || sugar >= o.tip[2];
      if (kept) o.tip = tip;
      events.get(c.id).told.push(o.id);
      const can_see = this.in_sight(tip[0], tip[1], config.ban_sight ? 1 : o.vision);
      if (config.memory || config.thanks) this.learn(c, o, goal, can_see);
      events.get(o.id).heard.push({ who: c.id, goal: goal[1] * n + goal[0], east: tip[0], south: tip[1], sugar, kept,
        thanks: config.thanks && can_see });           // did it say "I can see it, thank you"?
    }
  }

  /* The richest of these squares that o could reach in the days it lasts, then the nearest, then at random.
     If they're all too far, the nearest. only_news leaves out squares o should be able to see already. */
  best_for(o, eyes, lasts, known, only_news) {
    const n = this.config.size;
    let best = null, ties = [];
    for (const [x, y] of known) {
      const east = x - o.square % n, south = y - Math.floor(o.square / n);
      if (only_news && this.in_sight(east, south, eyes)) continue;
      const far = Math.abs(east) + Math.abs(south), reachable = far < lasts;
      const score = [reachable ? 1 : 0, reachable ? this.sugar[y * n + x] : 0, -far];
      const better = best ? score[0] - best[0] || score[1] - best[1] || score[2] - best[2] : 1;
      if (better > 0) { best = score; ties = []; }
      if (better >= 0) ties.push([x, y]);
    }
    return !ties.length ? null : ties.length === 1 ? ties[0] : this.voices.pick(ties);
  }

  /* ---- one day */
  step() {
    const config = this.config, n = config.size, row = i => Math.floor(i / n);
    const before = this.total();
    const morning = [...this.sugar], graves = [...this.graves.values()];
    this.day++;
    let burned = 0, lost = 0, grown = 0, brought = 0;
    const events = new Map(), dead = [];

    const order = [...this.creatures];
    this.daily.shuffle(order);
    for (const c of order) events.set(c.id, {          // one creature's day; the fields are explained in world.py
      creature: c, start: c.square, end: c.square, target: c.square, seen: 0, had: c.sugar, travel: 0, ate: 0,
      gave: 0, helped: null, got: 0, taxed: 0, burned: 0, met: [], told: [], mind: null,
      heard: config.talk === 'off' ? null : [], followed: false, watching: false, now: c.sugar, died: '' });
    for (const c of order) {
      const e = events.get(c.id);
      // move
      if (config.lookouts) this.make_up_mind(c);
      if (c.watch) {
        e.watching = true;
        e.end = e.target = this.patrol(c);
        e.seen = this.sugar[e.end];
      } else {
        e.mind = c.tip;
        [e.end, e.target, e.travel, e.seen, e.followed] = this.choose(c);
      }
      const same = e.end === c.square;
      if (c.tip) c.tip = [c.tip[0] - (e.end % n - c.square % n), c.tip[1] - (row(e.end) - row(c.square)), c.tip[2]];   // count off the steps
      if (config.memory || config.thanks) c.path = [...c.path, [e.end % n - c.square % n, row(e.end) - row(c.square)]].slice(-STEPS_KEPT);
      this.at[c.square] = null;
      this.at[e.end] = c;
      c.square = e.end;
      if (this.cap[c.square] < 3) c.stay = 0;
      else if (same || config.share_by === 'hill') c.stay++;
      else c.stay = 1;
      e.met = this.neighbours(c.square).filter(i => this.at[i]).map(i => this.at[i].id);
      // eat
      e.ate = this.sugar[c.square];
      this.sugar[c.square] = 0;
      c.sugar += e.ate - e.travel;
      burned += e.travel;
      // box of six: someone comfortable quietly gives to the hungriest creature nearby
      if (c.watch && config.lookout_gives && c.sugar >= 30) {
        const vision = config.ban_sight ? 1 : c.vision;
        const needy = this.creatures.filter(o => o !== c && this.at[o.square] === o && World.days_left(o) < config.fine_from
          && this.in_sight(o.square % n - c.square % n, row(o.square) - row(c.square), vision));
        if (needy.length) this.give(c, needy.reduce((a, b) => World.days_left(b) < World.days_left(a) ? b : a), events);
      } else if (config.box_six && c.sugar >= 30) {
        const needy = this.creatures.filter(o => o !== c && this.at[o.square] === o && o.sugar <= 8
          && Math.abs(o.square % n - c.square % n) + Math.abs(row(o.square) - row(c.square)) <= 3);
        if (needy.length) this.give(c, needy.reduce((a, b) => b.sugar < a.sugar ? b : a), events);
      }
      if (config.memory || config.thanks) this.look_round(c);
      if (config.talk !== 'off') this.speak(c, events);
      // burn
      e.burned = Math.min(c.metabolism, c.sugar);
      c.sugar -= e.burned;
      burned += e.burned;
      c.age++;
      if (c.sugar <= 0 || c.age >= c.max_age) {
        e.died = c.sugar <= 0 ? 'starved' : 'old age';
        if (e.died === 'starved') this.starved++; else this.old_age++;
        if (c.name) this.deaths[c.name] = [this.day, e.died];
        this.at[c.square] = null;
        dead.push(c);
      }
    }
    const sugar_eaten = [...this.sugar];
    if (dead.length) {
      const gone = new Set(dead.map(c => c.id));
      this.creatures = this.creatures.filter(c => !gone.has(c.id));
    }

    // gravestones: the newest replaces an older one, but never Vera's or Pim's
    for (const c of dead) {
      const old = this.graves.get(c.square);
      if (c.name || !old || !old.name) this.graves.set(c.square, { square: c.square, id: c.id, name: c.name, day: this.day });
    }
    for (const [i, g] of this.graves) if (!g.name && this.day - g.day >= config.grave_days) this.graves.delete(i);

    // newcomers
    let pool = 0;
    const born = [];
    for (const parent of dead) {
      let sugar = this.births.whole(5, 15), inherited = 0;
      if (config.estate === 'young') pool += parent.sugar;
      else if (config.estate === 'child' && parent.sugar >= sugar) sugar = inherited = parent.sugar;
      else lost += parent.sugar;
      const baby = this.stranger(this.births, this.birth_square(parent), sugar, 0);
      baby.inherited = inherited;
      brought += sugar - inherited;
      born.push(baby.id);
    }
    if (pool > 0) this.split(pool, this.creatures.filter(c => c.age <= 10), 0.20, events);

    if (config.tax) {
      pool = 0;
      for (const c of this.creatures) if (c.sugar > config.tax_threshold) {
        const levy = (c.sugar - config.tax_threshold) * config.tax_rate;
        c.sugar -= levy;
        pool += levy;
        if (events.has(c.id)) events.get(c.id).taxed = levy;
      }
      if (pool > 0) this.split(pool, this.creatures.filter(c => c.sugar < config.tax_needy), 0.25, events);
    }

    for (const i of this.squares) {
      const more = Math.min(config.regrow, this.cap[i] - this.sugar[i]);
      this.sugar[i] += more;
      grown += more;
    }

    for (const e of events.values()) e.now = e.creature.sugar;
    this.check(before + grown + brought - burned - lost);
    this.paper = this.print_paper([...events.values()].filter(e => e.died === 'starved').length);
    return { day: this.day, paper: this.paper, events: [...events.values()], born, graves,
      sugar_morning: morning, sugar_eaten, sugar_night: [...this.sugar] };
  }

  birth_square(parent) {
    const n = this.config.size;
    const free = i => !this.at[i] && !(this.config.graves_block_births && this.graves.has(i));
    if (this.config.birthplace === 'near') {
      const x = parent.square % n, y = Math.floor(parent.square / n), near = [];
      for (let j = Math.max(0, y - 3); j < Math.min(n, y + 4); j++)
        for (let i = Math.max(0, x - 3); i < Math.min(n, x + 4); i++) if (free(j * n + i)) near.push(j * n + i);
      if (near.length) return this.births.pick(near);
    }
    return this.births.pick(this.squares.filter(free));
  }

  split(pool, people, fallback, events) {
    if (!people.length) {                              // nobody qualifies, so the poorest few get it
      const poorest = [...this.creatures].sort((a, b) => a.sugar - b.sugar);
      people = poorest.slice(0, Math.max(1, Math.floor(poorest.length * fallback)));
    }
    const each = pool / people.length;
    for (const c of people) {
      c.sugar += each;
      if (events.has(c.id)) events.get(c.id).got += each;
    }
  }

  /* ---- checks and measurements */
  total() {
    let t = 0;
    for (const s of this.sugar) t += s;
    for (const c of this.creatures) t += c.sugar;
    return t;
  }

  /* Run every day. Stops with the seed, the day and the creature if anything is wrong. */
  check(expected) {
    const stop = why => { throw new Error(`World ${this.seed}, day ${this.day}: ${why}`); };
    const squares = new Map();
    for (const c of this.creatures) {
      if (squares.has(c.square)) stop(`creatures ${squares.get(c.square)} and ${c.id} share square ${c.square}`);
      squares.set(c.square, c.id);
      if (this.at[c.square] !== c) stop(`creature ${c.id} isn't where the map says`);
      if (!(c.sugar > 0)) stop(`creature ${c.id} is alive with ${c.sugar} sugar`);
    }
    if (this.creatures.length !== this.config.population) stop(`${this.creatures.length} creatures, not ${this.config.population}`);
    this.sugar.forEach((s, i) => { if (!(s >= 0 && s <= this.cap[i])) stop(`square ${i} holds ${s}, but its cap is ${this.cap[i]}`); });
    if (!(Math.abs(this.total() - expected) <= 1e-6)) stop(`there is ${this.total()} sugar, but there should be ${expected}`);
  }

  report() {
    return `World ${this.seed}, days 1-${this.day}: ${this.config.population} creatures, no shared squares, `
      + 'no square over its cap, nobody alive without sugar, no sugar from nowhere';
  }

  gini() {                                             // 0 when everyone has the same, close to 1 when one creature has everything
    const v = this.creatures.map(c => c.sugar).sort((a, b) => a - b), n = v.length;
    return v.reduce((t, s, i) => t + (2 * (i + 1) - n - 1) * s, 0) / (n * v.reduce((a, b) => a + b, 0));
  }
}
