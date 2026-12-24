/**
 * Questions made on the fly: subnetting, wildcard masks, number bases and routing. No DOM.
 *
 * Mirrors src/sparkquill/generate.py. tests/fixtures/generate.json is checked by both test
 * suites, so the same id gives the same question in the terminal and the browser.
 *
 * A generated question is known by its id, "<kind>-<style>-<seed>" such as "network-t-9f3a21c0":
 * what it asks, whether it is typed (t) or chosen (c), and the 32-bit seed its numbers come from.
 * buildQuestion makes it again from the id alone. That makes every kind permanent: changing how an
 * existing kind draws its numbers would change questions people have flagged, so add a new kind.
 */
import { InvalidArgumentError, QuizStateError, ErrorCode } from './errors.js';
import { createRng, newSeed } from './random.js';
import { DIFFICULTIES, LIMITS, validateQuestion } from './schema.js';

/** Decks of this kind are played as play.html?deck=generate:<topic>. */
export const GENERATE_PREFIX = 'generate:';

/** How answers are given: a mix, all typed, or all multiple choice. */
export const STYLES = Object.freeze(['mixed', 'typed', 'choice']);

export const TOPICS = Object.freeze([
  { id: 'subnetting', title: 'Endless subnetting', about: 'Masks, network and broadcast addresses, host ranges, sizing and summary routes.' },
  { id: 'wildcard', title: 'Endless wildcard masks', about: 'Wildcard masks and the ACL and OSPF lines that use them.' },
  { id: 'numbers', title: 'Endless binary and hex', about: 'Binary, decimal and hexadecimal, both ways, and powers of two.' },
  { id: 'routing', title: 'Endless route selection', about: 'Administrative distance, longest match, OSPF cost and the EIGRP metric.' },
]);

/* -------------------------------------------------------- random numbers */

function makeRng(seed) {
  const random = createRng(seed);
  /** A whole number from `low` to `high`, both included. */
  const int = (low, high) => low + Math.floor(random() * (high - low + 1));
  return {
    int,
    pick: (items) => items[int(0, items.length - 1)],
    shuffled(items) {
      const out = [...items];
      for (let i = out.length - 1; i > 0; i -= 1) {
        const j = int(0, i);
        [out[i], out[j]] = [out[j], out[i]];
      }
      return out;
    },
  };
}

/* ------------------------------------------------------------- addresses */

const ORDINAL = ['', 'first', 'second', 'third', 'fourth'];

/** Whole-number division. */
const div = (a, b) => Math.floor(a / b);
const range = (low, high) => Array.from({ length: high - low + 1 }, (_, i) => low + i);
const plural = (n) => (n === 1 ? '' : 's');

const ip = (value) => [3, 2, 1, 0].map((n) => div(value, 256 ** n) % 256).join('.');
const sizeOf = (prefix) => 2 ** (32 - prefix);
const mask = (prefix) => ip(2 ** 32 - sizeOf(prefix));
const wild = (prefix) => ip(sizeOf(prefix) - 1);
const start = (address, prefix) => div(address, sizeOf(prefix)) * sizeOf(prefix);

/** The address of a random private network. */
function randomNetwork(rng, prefix) {
  const [first, low, high] = rng.pick([
    [10, 0, 255],
    [172, 16, 31],
    [192, 168, 168],
  ]);
  const second = rng.int(low, high);
  const third = rng.int(0, 255);
  return start(first * 2 ** 24 + second * 2 ** 16 + third * 256 + rng.int(0, 255), prefix);
}

const hostIn = (rng, network, prefix) => network + rng.int(1, sizeOf(prefix) - 2);

/** How to find the subnet of `address`: the block size and where it falls. */
function steps(prefix, address) {
  const octet = div(prefix + 7, 8);
  const step = 2 ** (8 * octet - prefix);
  const value = div(address, 256 ** (4 - octet)) % 256;
  const from = div(value, step) * step;
  return (
    `A /${prefix} mask is ${mask(prefix)}. 256 - ${256 - step} = ${step}, so subnets go up in steps of ${step} ` +
    `in the ${ORDINAL[octet]} octet. ${value} falls in the block from ${from} to ${from + step - 1}.`
  );
}

/** { p, net, host } with a prefix that doesn't end on an octet. */
function randomSubnet(rng, low, high) {
  const p = rng.pick(range(low, high).filter((n) => n % 8));
  const net = randomNetwork(rng, p);
  return { p, net, host: hostIn(rng, net, p) };
}

const commas = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ',');
/** A number as people type it: 4094 or 4,094. */
const count = (n) => (n >= 1000 ? [String(n), commas(n)] : [String(n)]);

/* ------------------------------------------------------------------ kinds */
/* Each returns prompt, right, wrong (common mistakes) and why, and optionally
   accept (other ways to type the answer), code, more (used when wrong is too short). */

const ones = (rest) => '1'.repeat(rest) + '0'.repeat(8 - rest);

function maskOf(rng) {
  const p = rng.int(8, 30);
  const full = div(p, 8);
  const rest = p % 8;
  const fill = `/${p} means ${p} one bits: ${full} full octet${plural(full)} of 255`;
  return {
    prompt: `What is the subnet mask of a /${p} prefix?`,
    right: mask(p),
    wrong: [mask(p - 1), mask(p + 1), mask(p + 2), wild(p)],
    why: rest ? `${fill}, and ${rest} more bit${plural(rest)} in the ${ORDINAL[full + 1]}: ${ones(rest)} is ${256 - 2 ** (8 - rest)}.` : `${fill}.`,
  };
}

function prefixOf(rng) {
  const p = rng.int(8, 30);
  const full = div(p, 8);
  const rest = p % 8;
  const fill = `${full} full octet${plural(full)} of 255 ${full === 1 ? 'is' : 'are'} ${full * 8} bits`;
  return {
    prompt: `Write the subnet mask ${mask(p)} as a prefix length.`,
    right: `/${p}`,
    accept: [`/${p}`, String(p)],
    wrong: [`/${p - 2}`, `/${p - 1}`, `/${p + 1}`, `/${p + 2}`],
    why: rest ? `${fill}. ${256 - 2 ** (8 - rest)} is ${ones(rest)}, ${rest} more. ${full * 8} + ${rest} = ${p}.` : `${fill}.`,
  };
}

function hosts(rng) {
  const p = rng.int(20, 30);
  const h = 32 - p;
  const n = 2 ** h - 2;
  return {
    prompt: `How many usable host addresses does a /${p} subnet have?`,
    right: String(n),
    accept: count(n),
    wrong: [2 ** h, 2 ** (h - 1), 2 ** (h + 1) - 2, 2 ** (h + 1)].map(String),
    why: `32 - ${p} = ${h} host bits. 2^${h} = ${2 ** h}, minus the network and the broadcast address is ${n}.`,
  };
}

const networkOf = (low, high) => (rng) => {
  const { p, net, host } = randomSubnet(rng, low, high);
  const size = sizeOf(p);
  const rest = p < 24 ? ' and the octets after it are 0' : '';
  return {
    prompt: `What is the network address of ${ip(host)}/${p}?`,
    right: ip(net),
    accept: [ip(net), `${ip(net)}/${p}`],
    wrong: [ip(net + size), ip(net - size), ip(net + size - 1), ip(net + size / 2)],
    why: `${steps(p, host)} The network address is the start of the block${rest}: ${ip(net)}.`,
  };
};

const broadcastOf = (low, high) => (rng) => {
  const { p, net, host } = randomSubnet(rng, low, high);
  const size = sizeOf(p);
  const last = net + size - 1;
  const rest = p < 24 ? ' and the octets after it are 255' : '';
  return {
    prompt: `What is the broadcast address of the subnet that holds ${ip(host)}/${p}?`,
    right: ip(last),
    wrong: [ip(last + size), ip(last - size), ip(last - 1), ip(net + size / 2 - 1), ip(last + 1)],
    why: `${steps(p, host)} The broadcast address is the end of the block${rest}: ${ip(last)}.`,
  };
};

function firstHost(rng) {
  const { p, net, host } = randomSubnet(rng, 20, 29);
  const size = sizeOf(p);
  return {
    prompt: `What is the first usable host address in the subnet of ${ip(host)}/${p}?`,
    right: ip(net + 1),
    wrong: [ip(net), ip(net + 2), ip(net + size + 1), ip(net - size + 1)],
    why: `${steps(p, host)} The network address is ${ip(net)}, and the first host comes right after it.`,
  };
}

function lastHost(rng) {
  const { p, net, host } = randomSubnet(rng, 20, 29);
  const last = net + sizeOf(p) - 1;
  return {
    prompt: `What is the last usable host address in the subnet of ${ip(host)}/${p}?`,
    right: ip(last - 1),
    wrong: [ip(last), ip(last - 2), ip(last + 1), ip(last + sizeOf(p) - 1)],
    why: `${steps(p, host)} The broadcast address is ${ip(last)}, and the last host comes right before it.`,
  };
}

function nextSubnet(rng) {
  const { p, net } = randomSubnet(rng, 18, 29);
  const size = sizeOf(p);
  const octet = div(p + 7, 8);
  return {
    prompt: `What is the network address of the /${p} subnet that comes right after ${ip(net)}/${p}?`,
    right: ip(net + size),
    accept: [ip(net + size), `${ip(net + size)}/${p}`],
    wrong: [ip(net + size - 1), ip(net + 2 * size), ip(net + size / 2), ip(net + size + 1)],
    why:
      `A /${p} mask is ${mask(p)}, so subnets go up in steps of ${2 ** (8 * octet - p)} in the ${ORDINAL[octet]} octet. ` +
      `After ${ip(net)} comes ${ip(net + size)}.`,
  };
}

function fitHosts(rng) {
  const h = rng.int(3, 11);
  const n = rng.int(2 ** (h - 1) - 1, 2 ** h - 2);
  const p = 32 - h;
  return {
    prompt: `A subnet needs room for ${n} hosts. What is the longest prefix (the smallest subnet) that fits them?`,
    right: `/${p}`,
    accept: [`/${p}`, String(p), mask(p)],
    wrong: [`/${p - 2}`, `/${p - 1}`, `/${p + 1}`, `/${p + 2}`],
    why: `${h} host bits give 2^${h} - 2 = ${2 ** h - 2} hosts, and ${h - 1} would give only ${2 ** (h - 1) - 2}. 32 - ${h} = ${p}.`,
  };
}

function subnetsIn(rng) {
  const big = rng.int(16, 24);
  const d = rng.int(1, 6);
  const net = randomNetwork(rng, big);
  const n = 2 ** d;
  return {
    prompt: `How many /${big + d} subnets fit in ${ip(net)}/${big}?`,
    right: String(n),
    wrong: [n * 2, n * 4, d, 2 ** (32 - big - d) - 2, n * 8].map(String),
    why: `${big + d} - ${big} = ${d} borrowed bit${plural(d)}, and 2^${d} = ${n}.`,
  };
}

/** One host in each of the two subnets before and the two after. */
const neighbours = (rng, net, p) => [-2, -1, 1, 2].map((k) => ip(hostIn(rng, net + k * sizeOf(p), p)));

function sameSubnet(rng) {
  const { p, net, host } = randomSubnet(rng, 20, 28);
  const size = sizeOf(p);
  const other = net + 1 + ((host - net - 1 + rng.int(1, size - 3)) % (size - 2));
  return {
    prompt: `Which address is in the same subnet as ${ip(host)}/${p}?`,
    right: ip(other),
    wrong: neighbours(rng, net, p),
    why: `${steps(p, host)} The subnet runs from ${ip(net)} to ${ip(net + size - 1)}.`,
  };
}

function summary(rng) {
  const k = rng.int(1, 3);
  const p = 24 - k;
  const net = randomNetwork(rng, p);
  const n = 2 ** k;
  const third = div(net, 256) % 256;
  return {
    prompt: `Which single summary route covers exactly these ${n} networks?`,
    code: range(0, n - 1)
      .map((i) => `${ip(net + i * 256)}/24`)
      .join('\n'),
    right: `${ip(net)}/${p}`,
    accept: [`${ip(net)}/${p}`, `${ip(net)} /${p}`, `${ip(net)} ${mask(p)}`],
    wrong: [`${ip(net)}/${p + 1}`, `${ip(start(net, p - 1))}/${p - 1}`, `${ip(net)}/${p + 2}`, `${ip(net + sizeOf(p) - 256)}/${p}`],
    why:
      `${n} networks in a row need ${k} fewer prefix bit${plural(k)}: 24 - ${k} = ${p}. ` +
      `A /${p} is ${n} wide in the third octet, and ${third} is a multiple of ${n}, so it starts at ${ip(net)}.`,
  };
}

function wildcardPrefix(rng) {
  const p = rng.int(8, 30);
  return {
    prompt: `What is the wildcard mask of a /${p} network?`,
    right: wild(p),
    wrong: [mask(p), wild(p - 1), wild(p + 1), wild(p + 2)],
    why: `The mask is ${mask(p)}. A wildcard mask is 255 minus each octet of the mask: ${wild(p)}.`,
  };
}

const oddPrefix = (rng) => rng.pick(range(9, 30).filter((n) => n % 8));

function wildcardMask(rng) {
  const p = oddPrefix(rng);
  const last = 256 - 2 ** (8 - (p % 8));
  return {
    prompt: `What is the wildcard mask for the subnet mask ${mask(p)}?`,
    right: wild(p),
    wrong: [wild(p - 1), wild(p + 1), ip(sizeOf(p)), wild(p + 2)],
    why: `Take each octet of the mask from 255. The ${ORDINAL[div(p + 7, 8)]} octet gives 255 - ${last} = ${255 - last}: ${wild(p)}.`,
  };
}

function maskWildcard(rng) {
  const p = oddPrefix(rng);
  return {
    prompt: `Which subnet mask matches the wildcard mask ${wild(p)}?`,
    right: mask(p),
    wrong: [mask(p - 1), mask(p + 1), mask(p + 2), mask(p - (p % 8))],
    why: `Take each octet of the wildcard from 255: ${mask(p)}, which is /${p}.`,
  };
}

function aclEntry(rng) {
  const { p, net, host } = randomSubnet(rng, 20, 30);
  const n = rng.int(1, 99);
  return {
    prompt:
      `access-list ${n} permit must match exactly the subnet that holds ${ip(host)}/${p}. ` + 'Give the network address and the wildcard mask that follow it.',
    right: `${ip(net)} ${wild(p)}`,
    wrong: [`${ip(net)} ${mask(p)}`, `${ip(net)} ${wild(p - 1)}`, `${ip(net)} ${wild(p + 1)}`, `${ip(net + sizeOf(p))} ${wild(p)}`],
    why: `${steps(p, host)} The network is ${ip(net)}, and the wildcard of ${mask(p)} is ${wild(p)}.`,
  };
}

function aclLast(rng) {
  const { p, net } = randomSubnet(rng, 18, 30);
  const size = sizeOf(p);
  const n = rng.int(1, 99);
  return {
    prompt: 'What is the last address that this entry matches?',
    code: `access-list ${n} permit ${ip(net)} ${wild(p)}`,
    right: ip(net + size - 1),
    wrong: [ip(net + size - 2), ip(net + size), ip(net + 2 * size - 1), ip(net + size / 2 - 1)],
    why: `Add the wildcard to the address, octet by octet: ${ip(net)} + ${wild(p)} = ${ip(net + size - 1)}.`,
  };
}

function ospfNetwork(rng) {
  const { p, net, host } = randomSubnet(rng, 20, 30);
  const area = rng.pick([0, 0, 1, 2, 10, 20]);
  const line = (address, second) => `network ${ip(address)} ${second} area ${area}`;
  return {
    prompt:
      `An interface has the address ${ip(host)} ${mask(p)}. Under router ospf 1, which line enables OSPF ` +
      `on its whole subnet in area ${area}? Use the network address.`,
    right: line(net, wild(p)),
    match: 'abbrev',
    language: 'cisco-ios',
    shell: 'R1(config-router)#',
    wrong: [line(net, mask(p)), line(net, wild(p - 1)), line(net, wild(p + 1)), line(net + sizeOf(p), wild(p))],
    why: `${steps(p, host)} OSPF takes the network address with a wildcard mask, ${wild(p)}, not a subnet mask.`,
  };
}

function wildcardMatch(rng) {
  const { p, net, host } = randomSubnet(rng, 18, 29);
  const n = rng.int(1, 99);
  return {
    prompt: 'Which source address does this entry match?',
    code: `access-list ${n} permit ${ip(net)} ${wild(p)}`,
    right: ip(host),
    wrong: neighbours(rng, net, p),
    why: `The entry matches ${ip(net)} to ${ip(net + sizeOf(p) - 1)}: the address plus anything up to the wildcard ${wild(p)}.`,
  };
}

const bits = (value) => value.toString(2).padStart(8, '0');
const hex = (value) => value.toString(16).toUpperCase().padStart(2, '0');
const unique = (items) => [...new Set(items)];

const bitSum = (value) =>
  [128, 64, 32, 16, 8, 4, 2, 1]
    .filter((bit) => div(value, bit) % 2)
    .map(String)
    .join(' + ');

function binAccept(value) {
  const full = bits(value);
  return unique([full, `${full.slice(0, 4)} ${full.slice(4)}`, value.toString(2), `0b${full}`]);
}

function hexAccept(value) {
  const short = value.toString(16).toUpperCase();
  return unique([hex(value), short, `0x${hex(value)}`, `0x${short}`]);
}

/** Values one wrong bit away. */
const flips = (value) => [1, 2, 4, 8, 16, 32, 64, 128].map((bit) => (div(value, bit) % 2 ? value - bit : value + bit));

function binDec(rng) {
  const v = rng.int(3, 254);
  return {
    prompt: `Convert binary ${bits(v)} to decimal.`,
    right: String(v),
    wrong: flips(v).map(String),
    why: `The bits are worth 128, 64, 32, 16, 8, 4, 2 and 1. Add the ones that are set: ${bitSum(v)} = ${v}.`,
  };
}

function decBin(rng) {
  const v = rng.int(3, 254);
  return {
    prompt: `Convert decimal ${v} to binary (8 bits).`,
    right: bits(v),
    accept: binAccept(v),
    wrong: flips(v).map(bits),
    why: `Take away the largest powers of two that fit: ${v} = ${bitSum(v)}. Set those bits: ${bits(v)}.`,
  };
}

const named = (digit) => (digit > 9 ? `${digit} (${digit.toString(16).toUpperCase()})` : String(digit));

function hexDec(rng) {
  const v = rng.int(16, 254);
  const a = div(v, 16);
  const b = v % 16;
  return {
    prompt: `Convert hexadecimal ${hex(v)} to decimal.`,
    right: String(v),
    wrong: [v + 16, v - 16, v + 1, v - 1, a + b].map(String),
    why: `${hex(v)} is ${a} × 16 + ${b} = ${v}.`,
  };
}

function decHex(rng) {
  const v = rng.int(16, 254);
  return {
    prompt: `Convert decimal ${v} to hexadecimal.`,
    right: hex(v),
    accept: hexAccept(v),
    wrong: flips(v).map(hex),
    why: `${v} ÷ 16 = ${named(div(v, 16))}, remainder ${named(v % 16)}. Write the digits in that order: ${hex(v)}.`,
  };
}

function hexBin(rng) {
  const v = rng.int(16, 254);
  const [a, b] = hex(v);
  return {
    prompt: `Convert hexadecimal ${hex(v)} to binary (8 bits).`,
    right: bits(v),
    accept: binAccept(v),
    wrong: flips(v).map(bits),
    why: `Each hex digit is four bits: ${a} is ${bits(v).slice(0, 4)} and ${b} is ${bits(v).slice(4)}.`,
  };
}

function binHex(rng) {
  const v = rng.int(16, 254);
  const [a, b] = hex(v);
  return {
    prompt: `Convert binary ${bits(v)} to hexadecimal.`,
    right: hex(v),
    accept: hexAccept(v),
    wrong: flips(v).map(hex),
    why: `Split it into groups of four bits: ${bits(v).slice(0, 4)} is ${a} and ${bits(v).slice(4)} is ${b}.`,
  };
}

function hex3Dec(rng) {
  const v = rng.int(256, 4095);
  const a = div(v, 256);
  const b = div(v % 256, 16);
  const c = v % 16;
  return {
    prompt: `Convert hexadecimal ${hex(v)} to decimal.`,
    right: String(v),
    accept: count(v),
    wrong: [v + 256, v + 16, v - 16, a * 100 + b * 10 + c].map(String),
    more: [v + 1, v - 1].map(String),
    why: `${hex(v)} is ${a} × 256 + ${b} × 16 + ${c} = ${a * 256} + ${b * 16} + ${c} = ${v}.`,
  };
}

function power(rng) {
  const n = rng.int(3, 16);
  const v = 2 ** n;
  return {
    prompt: `What is 2 to the power of ${n}?`,
    right: String(v),
    accept: count(v),
    wrong: [v * 2, v / 2, v * 4, v - 2].map(String),
    why: `Start from one you know and double: 2^${n - 1} = ${v / 2}, so 2^${n} = ${v}.`,
  };
}

/** Default administrative distances on Cisco IOS. */
const DISTANCES = [
  ['a connected interface', 0],
  ['a static route', 1],
  ['external BGP (eBGP)', 20],
  ['internal EIGRP', 90],
  ['OSPF', 110],
  ['IS-IS', 115],
  ['RIP', 120],
  ['external EIGRP', 170],
  ['internal BGP (iBGP)', 200],
];
const ROUTE_CODES = [
  ['a connected network', 'C'],
  ["the router's own interface address (local)", 'L'],
  ['a static route', 'S'],
  ['RIP', 'R'],
  ['EIGRP', 'D'],
  ['OSPF', 'O'],
  ['BGP', 'B'],
  ['IS-IS', 'i'],
];

const upper = (text) => text[0].toUpperCase() + text.slice(1);

function distance(rng) {
  const [name, ad] = rng.pick(DISTANCES);
  return {
    prompt: `What is the default administrative distance of ${name} on Cisco IOS?`,
    right: String(ad),
    wrong: DISTANCES.map(([, x]) => String(x)),
    why: `${upper(name)} has ${ad}. Lower is trusted more.`,
  };
}

function distanceSource(rng) {
  const [name, ad] = rng.pick(DISTANCES);
  return {
    prompt: `Which source of routes has a default administrative distance of ${ad} on Cisco IOS?`,
    right: upper(name),
    wrong: DISTANCES.map(([x]) => upper(x)),
    why: `${upper(name)} has ${ad}. Lower is trusted more.`,
  };
}

function routeCode(rng) {
  const [name, code] = rng.pick(ROUTE_CODES);
  return {
    prompt: `Which code marks ${name} in the output of show ip route?`,
    right: code,
    wrong: ROUTE_CODES.map(([, x]) => x),
    why: `${code} marks ${name}. The legend at the top of show ip route lists every code.`,
  };
}

function bestSource(rng) {
  const p = rng.int(16, 28);
  const net = randomNetwork(rng, p);
  const offers = rng.shuffled(DISTANCES.slice(1)).slice(0, 4);
  const [name, ad] = offers.reduce((best, o) => (o[1] < best[1] ? o : best));
  return {
    prompt: `A router learns ${ip(net)}/${p} from all of these, with default settings. Which one goes in the routing table?`,
    code: offers.map(([source, d]) => `${upper(source)}, metric ${d === 1 ? 0 : rng.int(2, 120)}`).join('\n'),
    right: upper(name),
    wrong: offers.map(([source]) => upper(source)),
    why:
      `For the same prefix, the lowest administrative distance wins: ${upper(name)} has ${ad}. ` +
      'Metrics are only compared between routes from the same source.',
  };
}

function longestMatch(rng) {
  const a = rng.int(1, 254);
  const b = rng.int(1, 253);
  const base = 10 * 2 ** 24 + a * 2 ** 16;
  const isInside = rng.int(0, 1);
  const host = base + b * 256 + rng.int(33, 254);
  const block = isInside ? start(host, 27) : base + b * 256;
  const third = rng.int(0, 1) ? b : b + 1;
  const routes = [
    [0, 0],
    [10 * 2 ** 24, 8],
    [base, 16],
    [base + third * 256, 24],
    [block, 27],
  ];
  const hops = rng.shuffled([1, 5, 9, 13, 17].map((n) => `192.0.2.${n}`));
  const best = routes.findLastIndex(([net, p]) => net <= host && host < net + sizeOf(p));
  const [net, p] = routes[best];
  return {
    prompt: `To which next hop does this router send a packet for ${ip(host)}?`,
    code: routes.map(([n, len], i) => `S${len === 0 ? '*' : ' '}    ${ip(n)}/${len} [1/0] via ${hops[i]}`).join('\n'),
    right: hops[best],
    wrong: hops,
    why:
      `The longest prefix that contains the address wins. ${ip(net)}/${p} runs from ${ip(net)} to ${ip(net + sizeOf(p) - 1)}, ` +
      `and no longer prefix here contains ${ip(host)}.`,
  };
}

const SPEEDS = [
  ['10 Mbps', 10_000],
  ['100 Mbps', 100_000],
  ['1 Gbps', 1_000_000],
  ['10 Gbps', 10_000_000],
  ['T1 (1.544 Mbps)', 1_544],
];

function ospfCost(rng) {
  const ref = rng.pick([100, 1_000, 10_000, 100_000]);
  const [name, kbps] = rng.pick(SPEEDS);
  const cost = Math.max(1, div(ref * 1000, kbps));
  let how = `${cost} and a bit, and the fraction is dropped`;
  if (ref * 1000 < kbps) how = 'less than 1, and the lowest cost is 1';
  else if ((ref * 1000) % kbps === 0) how = String(cost);
  return {
    prompt: `OSPF runs with a reference bandwidth of ${ref} Mbps. What is the cost of a ${name} interface?`,
    right: String(cost),
    accept: count(cost),
    wrong: [cost * 10, cost * 100, Math.max(1, div(cost, 10)), cost + 1].map(String),
    more: [String(cost * 1000)],
    why: `Cost is the reference bandwidth divided by the interface bandwidth: ${ref * 1000} ÷ ${kbps} Kbps is ${how}.`,
  };
}

function ospfPath(rng) {
  const links = range(0, 3).map(() => rng.pick(SPEEDS.slice(1, 4)));
  const costs = links.map(([, kbps]) => 10_000_000 / kbps);
  const ends = ['R1 to R2', 'R2 to R3', 'R3 to R4', 'R4 to its LAN'];
  const total = costs.reduce((sum, c) => sum + c, 0);
  return {
    prompt: "Every router uses a reference bandwidth of 10000 Mbps. What is R1's OSPF cost to the LAN behind R4?",
    code: ends.map((end, i) => `${end}: ${links[i][0]}`).join('\n'),
    right: String(total),
    wrong: [total - costs[3], total - costs[0], total + costs[3], Math.max(...costs)].map(String),
    more: [total + 1, total + 10, total + 100].map(String),
    why: `Add the cost of each outgoing interface on the way, the LAN's included: ${costs.join(' + ')} = ${total}.`,
  };
}

function floatingStatic(rng) {
  const [name, ad] = rng.pick(DISTANCES.slice(2));
  return {
    prompt:
      `A static route must stay out of the routing table while ${name} offers the same prefix. ` +
      'What is the lowest administrative distance that makes it a backup?',
    right: String(ad + 1),
    wrong: [String(ad), String(ad - 1), '1', '255'],
    why: `${upper(name)} has ${ad}. A floating static route needs a higher number, so ${ad + 1} or more.`,
  };
}

const LINKS = [
  ['Serial', 1_544, 20_000],
  ['Ethernet', 10_000, 1_000],
  ['FastEthernet', 100_000, 100],
  ['GigabitEthernet', 1_000_000, 10],
];

function eigrpMetric(rng) {
  const path = range(0, 2).map(() => rng.pick(LINKS));
  const slow = Math.min(...path.map(([, kbps]) => kbps));
  const delay = path.reduce((sum, [, , d]) => sum + d, 0);
  const bandwidth = div(10_000_000, slow);
  const metric = 256 * (bandwidth + delay / 10);
  return {
    prompt: 'These are the outgoing interfaces on an EIGRP path. What is its classic metric, with the default K values?',
    code: path.map(([name, kbps, d]) => `${name}: BW ${kbps} Kbit/sec, DLY ${d} usec`).join('\n'),
    right: String(metric),
    accept: count(metric),
    wrong: [bandwidth + delay / 10, 256 * (bandwidth + delay), 256 * bandwidth, 256 * (delay / 10)].map(String),
    why:
      `256 × (10^7 ÷ the lowest bandwidth + the total delay in tens of microseconds). 10^7 ÷ ${slow} is ${bandwidth}, ` +
      `fraction dropped, and ${delay} ÷ 10 is ${delay / 10}. 256 × ${bandwidth + delay / 10} = ${metric}.`,
  };
}

/** `isTyped: false` marks a kind that only makes sense with choices. */
const kind = (topic, category, difficulty, make, isTyped = true) => Object.freeze({ topic, category, difficulty, make, isTyped });

export const KINDS = Object.freeze({
  mask: kind('subnetting', 'Masks and prefixes', 'entry', maskOf),
  prefix: kind('subnetting', 'Masks and prefixes', 'entry', prefixOf),
  hosts: kind('subnetting', 'Sizing subnets', 'entry', hosts),
  network: kind('subnetting', 'Network and broadcast', 'intermediate', networkOf(25, 30)),
  broadcast: kind('subnetting', 'Network and broadcast', 'intermediate', broadcastOf(25, 30)),
  'first-host': kind('subnetting', 'Host ranges', 'intermediate', firstHost),
  'last-host': kind('subnetting', 'Host ranges', 'intermediate', lastHost),
  'network-wide': kind('subnetting', 'Network and broadcast', 'advanced', networkOf(17, 23)),
  'broadcast-wide': kind('subnetting', 'Network and broadcast', 'advanced', broadcastOf(17, 23)),
  'same-subnet': kind('subnetting', 'Host ranges', 'advanced', sameSubnet, false),
  'next-subnet': kind('subnetting', 'Sizing subnets', 'advanced', nextSubnet),
  'fit-hosts': kind('subnetting', 'Sizing subnets', 'advanced', fitHosts),
  'subnets-in': kind('subnetting', 'Sizing subnets', 'advanced', subnetsIn),
  summary: kind('subnetting', 'Summary routes', 'expert', summary),
  'wildcard-prefix': kind('wildcard', 'Wildcard masks', 'entry', wildcardPrefix),
  'wildcard-mask': kind('wildcard', 'Wildcard masks', 'entry', wildcardMask),
  'mask-wildcard': kind('wildcard', 'Wildcard masks', 'entry', maskWildcard),
  'acl-entry': kind('wildcard', 'Access lists', 'intermediate', aclEntry),
  'acl-last': kind('wildcard', 'Access lists', 'intermediate', aclLast),
  'wildcard-match': kind('wildcard', 'Access lists', 'advanced', wildcardMatch, false),
  'ospf-network': kind('wildcard', 'OSPF network lines', 'advanced', ospfNetwork),
  power: kind('numbers', 'Powers of two', 'entry', power),
  'bin-dec': kind('numbers', 'Binary and decimal', 'entry', binDec),
  'dec-bin': kind('numbers', 'Binary and decimal', 'entry', decBin),
  'hex-bin': kind('numbers', 'Hexadecimal', 'entry', hexBin),
  'bin-hex': kind('numbers', 'Hexadecimal', 'entry', binHex),
  'hex-dec': kind('numbers', 'Hexadecimal', 'intermediate', hexDec),
  'dec-hex': kind('numbers', 'Hexadecimal', 'intermediate', decHex),
  'hex3-dec': kind('numbers', 'Hexadecimal', 'advanced', hex3Dec),
  distance: kind('routing', 'Administrative distance', 'entry', distance),
  'distance-source': kind('routing', 'Administrative distance', 'entry', distanceSource, false),
  'route-code': kind('routing', 'Reading the routing table', 'entry', routeCode),
  'best-source': kind('routing', 'Administrative distance', 'intermediate', bestSource, false),
  'ospf-cost': kind('routing', 'OSPF cost', 'intermediate', ospfCost),
  'floating-static': kind('routing', 'Administrative distance', 'intermediate', floatingStatic),
  'longest-match': kind('routing', 'Reading the routing table', 'advanced', longestMatch),
  'ospf-path': kind('routing', 'OSPF cost', 'advanced', ospfPath),
  'eigrp-metric': kind('routing', 'EIGRP metric', 'expert', eigrpMetric),
});

/** The topic with this id, e.g. "subnetting". */
export function generatedTopic(id) {
  const topic = TOPICS.find((t) => t.id === id);
  if (!topic) {
    throw new InvalidArgumentError(`There is no generated topic called "${id}".`, { hint: `Use one of: ${TOPICS.map((t) => t.id).join(', ')}.` });
  }
  return topic;
}

const parseId = (id) => {
  const m = typeof id === 'string' && /^([a-z0-9-]+)-([tc])-([0-9a-f]{8})$/.exec(id);
  const made = m && Object.hasOwn(KINDS, m[1]) ? KINDS[m[1]] : null;
  return made && (m[2] === 'c' || made.isTyped) ? { kind: made, isTyped: m[2] === 't', seed: Number.parseInt(m[3], 16) } : null;
};

/** Is this the id of a question of this topic? */
export const isGeneratedId = (topic, id) => parseId(id)?.kind.topic === topic;

/** The question with this id, always the same one. */
export function buildQuestion(id) {
  const parsed = parseId(id);
  if (!parsed) throw new InvalidArgumentError(`"${id}" is not the id of a generated question.`);
  const rng = makeRng(parsed.seed);
  const made = parsed.kind.make(rng);
  const question = { id, type: 'multiple-choice', prompt: made.prompt };
  if (parsed.isTyped) {
    Object.assign(question, { type: 'command', accept: made.accept ?? [made.right], shell: made.shell ?? 'answer>' });
    for (const key of ['match', 'language']) if (made[key]) question[key] = made[key];
  } else {
    const wrong = unique([...rng.shuffled(made.wrong), ...(made.more ?? [])])
      .filter((w) => w !== made.right)
      .slice(0, 3);
    const texts = rng.shuffled([made.right, ...wrong]);
    question.choices = texts.map((text, i) => ({ id: 'ABCD'[i], text }));
    question.answer = 'ABCD'[texts.indexOf(made.right)];
  }
  if (made.code) question.code = made.code;
  Object.assign(question, { category: parsed.kind.category, difficulty: parsed.kind.difficulty, explanation: made.why });
  return validateQuestion(question);
}

/**
 * `count` new questions on a topic. The same arguments and seed give the same questions. Kinds take
 * turns, and a question comes twice only when the settings leave too few different ones.
 * @param {string} topic
 * @param {{count?: number, difficulty?: string, category?: string, style?: 'mixed'|'typed'|'choice', seed?: number}} [options]
 */
export function generateQuestions(topic, { count: wanted = 20, difficulty = '', category = '', style = 'mixed', seed = newSeed() } = {}) {
  generatedTopic(topic);
  if (!Number.isInteger(wanted) || wanted < 1 || wanted > LIMITS.maxQuestions) {
    throw new InvalidArgumentError(`The number of questions must be a whole number from 1 to ${LIMITS.maxQuestions}.`);
  }
  if (!STYLES.includes(style)) throw new InvalidArgumentError(`Unknown answer style "${style}".`, { hint: `Use one of: ${STYLES.join(', ')}.` });
  if (difficulty && !DIFFICULTIES.includes(difficulty)) throw new InvalidArgumentError(`Unknown difficulty "${difficulty}".`);
  const pool = Object.keys(KINDS).filter((k) => {
    const v = KINDS[k];
    return v.topic === topic && (!difficulty || v.difficulty === difficulty) && (!category || v.category === category) && (style !== 'typed' || v.isTyped);
  });
  if (!pool.length) {
    throw new QuizStateError('No questions match those settings.', { code: ErrorCode.QUIZ_EMPTY, hint: 'Try a different difficulty or category.' });
  }
  const rng = makeRng(seed);
  const out = [];
  const ids = new Set();
  const seen = new Set();
  let turns = [];
  let spare = wanted * 10; // repeats to skip before they are allowed
  while (out.length < wanted) {
    if (!turns.length) turns = rng.shuffled(pool);
    const name = turns.pop();
    const isTyped = KINDS[name].isTyped && (style === 'typed' || (style === 'mixed' && rng.int(0, 1) === 1));
    const id = `${name}-${isTyped ? 't' : 'c'}-${rng
      .int(0, 2 ** 32 - 1)
      .toString(16)
      .padStart(8, '0')}`;
    const question = buildQuestion(id);
    const what = JSON.stringify([question.prompt, question.code ?? '']);
    if (ids.has(id) || (seen.has(what) && spare > 0)) {
      spare -= 1;
      continue;
    }
    ids.add(id);
    seen.add(what);
    out.push(question);
  }
  return out;
}

/** The deck a run plays: its questions, made again from their ids. Ids of other topics are left out. */
export function generatedDeck(topic, ids) {
  const { title, about } = generatedTopic(topic);
  const questions = ids.filter((id) => isGeneratedId(topic, id)).map(buildQuestion);
  return { id: `${GENERATE_PREFIX}${topic}`, title, description: about, questions };
}

/** What the settings of a topic can offer: its difficulties in order, and its categories. */
export function topicOptions(topic) {
  const kinds = Object.values(KINDS).filter((k) => k.topic === topic);
  return {
    difficulties: DIFFICULTIES.filter((d) => kinds.some((k) => k.difficulty === d)),
    categories: unique(kinds.map((k) => k.category)),
  };
}
