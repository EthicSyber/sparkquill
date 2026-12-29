/**
 * Questions made on the fly: subnetting, wildcard masks, number bases, routing and math. No DOM.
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
import * as nets from './math/networks.js';
import { createRng, newSeed } from './random.js';
import { DIFFICULTIES, LIMITS, validateQuestion } from './schema.js';
import { GENERATE_PREFIX, TOPICS } from './topics.js';

export { GENERATE_PREFIX, TOPICS };

/** How answers are given: a mix, all typed, or all multiple choice. */
export const STYLES = Object.freeze(['mixed', 'typed', 'choice']);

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
/* ------------------------------------------------------------------ math */
// Prompts and explanations hold formulas ($`...`$), typed answers are read as math.

const { abs } = Math;
const SOLVE = 'Solve for x.';
const ROOT = '\\sqrt';
const DOT = '\\cdot';
const OVER = '\\div';
const PM = '\\pm';
const PI = '\\pi';
/** A formula in a sentence. */
const f = (tex) => `$\`${tex}\`$`;
/** The remainder with the sign of the divisor, as in Python. */
const mod = (a, b) => ((a % b) + b) % b;
const gcd = (a, b) => (b ? gcd(b, a % b) : abs(a));

/** "3x^2 - x + 5" from [3, -1, 5]. */
function poly(coefs, letter = 'x') {
  let out = '';
  coefs.forEach((c, i) => {
    const n = coefs.length - 1 - i;
    if (!c) return;
    const x = n === 0 ? '' : n === 1 ? letter : `${letter}^${n}`;
    const first = c < 0 ? '-' : '';
    const next = c < 0 ? ' - ' : ' + ';
    out += (out ? next : first) + (abs(c) === 1 && x ? '' : abs(c)) + x;
  });
  return out || '0';
}

/** A whole number from `low` to `high` that isn't 0. */
function nonzero(rng, low, high) {
  const n = rng.int(low, high - 1);
  return n < 0 ? n : n + 1;
}

function lowest(top, bottom) {
  const d = gcd(top, bottom) * (bottom < 0 ? -1 : 1);
  return [top / d + 0, bottom / d];
}

/** The fraction as it is, not in lowest terms. */
const over = (top, bottom) => `${top < 0 ? '-' : ''}\\frac{${abs(top)}}{${bottom}}`;

/** A fraction in lowest terms, as TeX. */
function frac(top, bottom) {
  const [n, d] = lowest(top, bottom);
  return d === 1 ? String(n) : over(n, d);
}

function slash(top, bottom) {
  const [n, d] = lowest(top, bottom);
  return d === 1 ? String(n) : `${n}/${d}`;
}

/** How to move `b` to the other side. */
const undo = (b) => (b > 0 ? `Subtract ${f(b)} from` : `Add ${f(-b)} to`);
/** The number, or the x term, that follows another term: "+ 3". */
const nextNumber = (n) => `${n < 0 ? '-' : '+'} ${abs(n)}`;
const nextX = (a) => `${a < 0 ? '-' : '+'} ${poly([abs(a), 0])}`;
const bracket = (...coefs) => `(${poly(coefs)})`;

/** A math question: an instruction, a formula in the middle, and formulas to choose from. */
const math = (ask, tex, right, accept, wrong, why, form = '') => ({
  prompt: `${ask}\n\n${f(tex)}`,
  right: f(right),
  accept: [accept],
  match: 'math',
  form,
  wrong: wrong.map(f),
  why,
});

/** The same for an answer that is a whole number. */
const whole = (ask, tex, right, wrong, why) => math(ask, tex, String(right), String(right), [...wrong, right + 1, right - 1, right + 10], why);

/** An equation with the solution n/d. */
const xIs = (ask, tex, n, d, wrong, why) =>
  math(
    ask,
    tex,
    `x = ${frac(n, d)}`,
    `x = ${slash(n, d)}`,
    [...wrong, [n + d, d], [n - d, d], [n + 2 * d, d]].map((w) => `x = ${frac(...w)}`),
    why,
  );

function orderOps(rng) {
  const [a, b, c, d] = [rng.int(2, 12), rng.int(2, 9), rng.int(2, 9), rng.int(1, 12)];
  if (rng.int(0, 1)) {
    return whole(
      'Work this out.',
      `${a} + ${b} ${DOT} ${c} - ${d}`,
      a + b * c - d,
      [(a + b) * c - d, a + b * (c - d)],
      `Multiplication comes before addition and subtraction: ${f(`${b} ${DOT} ${c} = ${b * c}`)}. ` +
        `Then go from left to right: ${f(`${a} + ${b * c} - ${d} = ${a + b * c - d}`)}.`,
    );
  }
  return whole(
    'Work this out.',
    `(${a} + ${b}) ${DOT} ${c} - ${d}`,
    (a + b) * c - d,
    [a + b * c - d, (a + b) * (c - d)],
    `Parentheses come first: ${f(`${a} + ${b} = ${a + b}`)}. Then multiply, ${f(`${a + b} ${DOT} ${c} = ${(a + b) * c}`)}, ` +
      `and subtract last: ${f(`${(a + b) * c} - ${d} = ${(a + b) * c - d}`)}.`,
  );
}

function negatives(rng) {
  const [a, b, c] = [nonzero(rng, -12, 12), rng.int(2, 12), rng.int(2, 12)];
  if (rng.int(0, 1)) {
    return whole(
      'Work this out.',
      `${a} - (-${b}) - ${c}`,
      a + b - c,
      [a - b - c, a + b + c, -a + b - c],
      `Subtracting a negative number is adding: ${f(`${a} - (-${b}) = ${a} + ${b} = ${a + b}`)}. Then ${f(`${a + b} - ${c} = ${a + b - c}`)}.`,
    );
  }
  return whole(
    'Work this out.',
    `${a} + ${b} ${DOT} (-${c})`,
    a - b * c,
    [a + b * c, (a + b) * -c + 0, -a - b * c],
    `A positive times a negative number is negative: ${f(`${b} ${DOT} (-${c}) = -${b * c}`)}. Then ${f(`${a} - ${b * c} = ${a - b * c}`)}.`,
  );
}

function percentOf(rng) {
  const [p, n] = [rng.pick([5, 10, 15, 20, 25, 30, 40, 60, 75, 80]), 20 * rng.int(2, 30)];
  const right = (p * n) / 100;
  return whole(
    `What is ${p} percent of ${n}?`,
    `${p}\\% ${DOT} ${n}`,
    right,
    [n - right, right * 10, n + right],
    `Percent means out of a hundred: ${f(`${over(p, 100)} ${DOT} ${n} = ${right}`)}.`,
  );
}

function percentChange(rng) {
  const [p, old] = [rng.pick([5, 10, 15, 20, 25, 30, 40, 50]), 20 * rng.int(2, 30)];
  const part = (p * old) / 100;
  const isUp = rng.int(0, 1) === 1;
  const [sign, right] = isUp ? ['+', old + part] : ['-', old - part];
  return whole(
    `A price of ${old} dollars goes ${isUp ? 'up' : 'down'} by ${p} percent. What is the new price, in dollars?`,
    `${old} ${sign} ${p}\\% ${DOT} ${old}`,
    right,
    [isUp ? old + p : old - p, part, isUp ? old - part : old + part],
    `${p} percent of ${old} is ${f(part)}, and ${f(`${old} ${sign} ${part} = ${right}`)}. ` +
      `In one step: ${f(`${old} ${DOT} ${over(isUp ? 100 + p : 100 - p, 100)}`)}.`,
  );
}

/** A fraction between 0 and 1 in lowest terms. */
function proper(rng) {
  const d = rng.int(2, 9);
  return lowest(rng.int(1, d - 1), d);
}

const FRACTION = 'Work this out. Give a fraction in simplest form.';
const fractionOf = (ask, tex, n, d, wrong, why) =>
  math(
    ask,
    tex,
    frac(n, d),
    slash(n, d),
    [...wrong, [n + 1, d], [n + 2, d], [n + 3, d], [n + 4, d]].filter((w) => w[1]).map((w) => frac(...w)),
    why,
    'simplest',
  );
const fractionAnswer = (...rest) => fractionOf(FRACTION, ...rest);
const reduced = (top, bottom) => (lowest(top, bottom)[1] === bottom ? '' : ` In simplest form that is ${f(frac(top, bottom))}.`);

function fractionAdd(rng) {
  const [[a, b], [c, d]] = [proper(rng), proper(rng)];
  const isMinus = rng.int(0, 1) === 1;
  const common = (b * d) / gcd(b, d);
  const [left, other] = [(a * common) / b, (c * common) / d];
  const top = isMinus ? left - other : left + other;
  const both = isMinus ? a - c : a + c;
  const sign = isMinus ? '-' : '+';
  return fractionAnswer(
    `${frac(a, b)} ${sign} ${frac(c, d)}`,
    top,
    common,
    [
      [both, b + d],
      [both, common],
      [a * c, b * d],
    ],
    `Give both the same bottom, ${f(common)}: ${f(`${over(left, common)} ${sign} ${over(other, common)} = ${over(top, common)}`)}.${reduced(top, common)}`,
  );
}

function fractionTimes(rng) {
  const [[a, b], [c, d]] = [proper(rng), proper(rng)];
  if (rng.int(0, 1)) {
    return fractionAnswer(
      `${frac(a, b)} ${DOT} ${frac(c, d)}`,
      a * c,
      b * d,
      [
        [a * d, b * c],
        [a + c, b + d],
        [a * c, b + d],
      ],
      `Multiply the tops and the bottoms: ${f(over(a * c, b * d))}.${reduced(a * c, b * d)}`,
    );
  }
  return fractionAnswer(
    `${frac(a, b)} \\div ${frac(c, d)}`,
    a * d,
    b * c,
    [
      [a * c, b * d],
      [b * c, a * d],
      [a + d, b + c],
    ],
    `Dividing by a fraction is multiplying by it upside down: ${f(`${frac(a, b)} ${DOT} ${over(d, c)} = ${over(a * d, b * c)}`)}.${reduced(a * d, b * c)}`,
  );
}

function signedPower(rng) {
  const [base, n] = [rng.int(2, 5), rng.int(2, 4)];
  const value = base ** n;
  if (rng.int(0, 1)) {
    const isEven = n % 2 === 0;
    const right = isEven ? value : -value;
    return whole(
      'Work this out.',
      `(-${base})^${n}`,
      right,
      [-right, -base * n, base * n],
      `The minus sign is inside the parentheses, so it is multiplied ${n} times too. ` +
        `An ${isEven ? 'even' : 'odd'} number of minus signs gives a ${isEven ? 'positive' : 'negative'} number: ${f(right)}.`,
    );
  }
  return whole(
    'Work this out.',
    `-${base}^${n}`,
    -value,
    [value, -base * n, base * n],
    `Without parentheses the power belongs to ${f(base)} alone: ${f(`${base}^${n} = ${value}`)}. The minus sign comes after that: ${f(-value)}.`,
  );
}

function powerRules(rng) {
  const [a, b] = [rng.int(2, 9), rng.int(2, 6)];
  const ask = 'Write this as one power of x.';
  const powers = (ns) => ns.map((k) => `x^{${k}}`);
  if (rng.int(0, 1)) {
    const c = rng.int(2, a + b - 2);
    const n = a + b - c;
    return math(
      ask,
      `\\frac{x^${a} ${DOT} x^${b}}{x^${c}}`,
      `x^{${n}}`,
      `x^${n}`,
      powers([a * b - c, a + b + c, a * b, n + 1, n + 2, n + 3].filter((k) => k > 1)),
      `Multiplying powers of the same number adds the exponents, and dividing subtracts them: ${f(`${a} + ${b} - ${c} = ${n}`)}.`,
      'simplest',
    );
  }
  const n = a * b;
  return math(
    ask,
    `(x^${a})^${b}`,
    `x^{${n}}`,
    `x^${n}`,
    powers([a + b, a ** b < 100 ? a ** b : n + a, n + b, n + 1, n + 3]),
    `A power of a power multiplies the exponents: ${f(`${a} ${DOT} ${b} = ${n}`)}.`,
    'simplest',
  );
}

function eqOne(rng) {
  if (rng.int(0, 1)) {
    const [x, b] = [nonzero(rng, -15, 15), nonzero(rng, -15, 15)];
    const wrong = [
      [x + 2 * b, 1],
      [-x, 1],
    ];
    return xIs(SOLVE, `${poly([1, b])} = ${x + b}`, x, 1, wrong, `${undo(b)} both sides: ${f(`x = ${x}`)}.`);
  }
  const [x, a] = [nonzero(rng, -12, 12), rng.int(2, 9)];
  const wrong = [
    [a * x - a, 1],
    [-x, 1],
    [a * x + a, 1],
  ];
  return xIs(SOLVE, `${poly([a, 0])} = ${a * x}`, x, 1, wrong, `Divide both sides by ${f(a)}: ${f(`x = ${x}`)}.`);
}

function eqTwo(rng) {
  const [first, b, x] = [nonzero(rng, -9, 9), nonzero(rng, -15, 15), nonzero(rng, -12, 12)];
  const a = abs(first) === 1 ? 2 : first;
  const c = a * x + b;
  return xIs(
    SOLVE,
    `${poly([a, b])} = ${c}`,
    x,
    1,
    [
      [c + b, a],
      [-x, 1],
      [c - b - a, 1],
    ],
    `${undo(b)} both sides: ${f(`${poly([a, 0])} = ${c - b}`)}. Then divide both sides by ${f(a)}: ${f(`x = ${x}`)}.`,
  );
}

function eqParen(rng) {
  const [a, b, x] = [rng.int(2, 9), nonzero(rng, -9, 9), nonzero(rng, -12, 12)];
  const c = a * (x + b);
  return xIs(
    SOLVE,
    `${a}${bracket(1, b)} = ${c}`,
    x,
    1,
    [
      [c - b, a],
      [x + 2 * b, 1],
      [-x, 1],
    ],
    `Divide both sides by ${f(a)}: ${f(`${poly([1, b])} = ${x + b}`)}. ${undo(b)} both sides: ${f(`x = ${x}`)}. ` +
      `Multiplying out first, ${f(`${poly([a, a * b])} = ${c}`)}, works too.`,
  );
}

/** The steps for ax + b = cx + d. */
function twoSides(a, b, c, d) {
  const move = c > 0 ? `Subtract ${f(poly([c, 0]))} from` : `Add ${f(poly([-c, 0]))} to`;
  const divide = a - c === 1 ? '' : ` Divide both sides by ${f(a - c)}: ${f(`x = ${frac(d - b, a - c)}`)}.`;
  return `${move} both sides: ${f(`${poly([a - c, b])} = ${d}`)}. ${undo(b)} both sides: ${f(`${poly([a - c, 0])} = ${d - b}`)}.${divide}`;
}

function eqBoth(rng) {
  const [c, more, b, x] = [nonzero(rng, -6, 6), rng.int(1, 7), nonzero(rng, -12, 12), nonzero(rng, -9, 9)];
  const a = c + more || 1;
  const d = (a - c) * x + b;
  const wrong = [
    [d + b, a - c],
    [-x, 1],
    [d - b, a + c || 1],
  ];
  return xIs(SOLVE, `${poly([a, b])} = ${poly([c, d])}`, x, 1, wrong, twoSides(a, b, c, d));
}

function eqRatio(rng) {
  const [c, b, last] = [nonzero(rng, -5, 5), nonzero(rng, -12, 12), nonzero(rng, -12, 12)];
  const a = c + rng.int(2, 9) || 7;
  const d = (mod(last - b, a - c) === 0 ? last + 1 : last) || a - c + 1;
  const wrong = [
    [a - c, d - b || 1],
    [b - d, a - c],
    [d + b, a - c],
  ];
  return xIs('Solve for x. Give a fraction or an exact decimal.', `${poly([a, b])} = ${poly([c, d])}`, d - b, a - c, wrong, twoSides(a, b, c, d));
}

function eqFraction(rng) {
  const [a, b, q] = [rng.int(2, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const c = q + b;
  const part = `\\frac{x}{${a}}`;
  return xIs(
    SOLVE,
    `${part} ${nextNumber(b)} = ${c}`,
    a * q,
    1,
    [
      [a * c - b, 1],
      [q, a],
      [a * (c + b), 1],
      [q, 1],
    ],
    `${undo(b)} both sides: ${f(`${part} = ${q}`)}. Multiply both sides by ${f(a)}: ${f(`x = ${a * q}`)}.`,
  );
}

const SIGN_TEX = { '<': '<', '>': '>', '<=': '\\le', '>=': '\\ge' };
const TURNED = { '<': '>', '>': '<', '<=': '>=', '>=': '<=' };
const STRICT = { '<': '<=', '>': '>=', '<=': '<', '>=': '>' };

function inequality(rng) {
  const [first, b, x, sign] = [nonzero(rng, -9, 9), nonzero(rng, -12, 12), nonzero(rng, -9, 9), rng.pick(Object.keys(SIGN_TEX))];
  const a = abs(first) === 1 ? -2 : first;
  const c = a * x + b;
  const way = a > 0 ? sign : TURNED[sign];
  const turn = `divide both sides by ${f(a)}${a < 0 ? ', a negative number, so the sign turns around' : ''}`;
  return math(
    'Solve the inequality.',
    `${poly([a, b])} ${SIGN_TEX[sign]} ${c}`,
    `x ${SIGN_TEX[way]} ${x}`,
    `x ${way} ${x}`,
    [`x ${SIGN_TEX[TURNED[way]]} ${x}`, `x ${SIGN_TEX[way]} ${-x}`, `x ${SIGN_TEX[STRICT[way]]} ${x}`],
    `${undo(b)} both sides: ${f(`${poly([a, 0])} ${SIGN_TEX[sign]} ${c - b}`)}. Then ${turn}: ${f(`x ${SIGN_TEX[way]} ${x}`)}.`,
  );
}

function system(rng) {
  const [x, y, a, c, b] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)];
  const [e, g] = [a * x + b * y, c * x - b * y];
  const size = b === 1 ? '' : b;
  const near = [
    [y, x],
    [-x, y],
    [x, -y],
    [-x, -y],
    [x + 1, y],
    [x, y + 1],
    [x + 1, y + 1],
  ];
  return math(
    'Solve for x and y. Type the answer like x = 1, y = 2.',
    `\\begin{cases} ${poly([a, 0])} + ${size}y = ${e} \\\\ ${poly([c, 0])} - ${size}y = ${g} \\end{cases}`,
    `x = ${x},\\ y = ${y}`,
    `x = ${x}, y = ${y}`,
    near.map(([p, q]) => `x = ${p},\\ y = ${q}`),
    `Add the two equations, and y falls out: ${f(`${poly([a + c, 0])} = ${e + g}`)}. Divide by ${f(a + c)}: ${f(`x = ${x}`)}. ` +
      `Put it into the first equation: ${f(`${a * x} + ${poly([b, 0], 'y')} = ${e}`)}, so ${f(`y = ${y}`)}.`,
  );
}

/** Two different numbers, neither 0, that don't add up to 0. */
function pairOf(rng, low, high) {
  const a = nonzero(rng, low, high);
  let b = nonzero(rng, low, high);
  while (a === b || a === -b) b = b + 1 || 1;
  return [a, b];
}

function expandTwo(rng) {
  const [a, b] = pairOf(rng, -9, 9);
  const right = poly([1, a + b, a * b]);
  return math(
    'Multiply out.',
    `${bracket(1, a)}${bracket(1, b)}`,
    right,
    right,
    [poly([1, 0, a * b]), poly([1, a * b, a + b]), poly([1, -a - b, a * b]), poly([1, a + b, -a * b])],
    `Multiply each part of one by each part of the other: ${f(`${poly([1, b, 0])} ${nextX(a)} ${nextNumber(a * b)}`)}. ` +
      `The two middle parts add up to ${f(poly([a + b, 0]))}.`,
    'expanded',
  );
}

function factorCommon(rng) {
  const [k, top, bottom] = [rng.int(2, 9), rng.int(1, 7), nonzero(rng, -9, 9)];
  const [a, b] = [top / gcd(top, bottom), bottom / gcd(top, bottom)];
  const right = `${k}${bracket(a, b)}`;
  return math(
    'Factor out the greatest common factor.',
    poly([k * a, k * b]),
    right,
    right,
    [`${k}${bracket(a, k * b)}`, `${k}${bracket(a, -b)}`, `${k}${bracket(k * a, b)}`, `${k}${bracket(a + 1, b)}`, `${k + 1}${bracket(a, b)}`],
    `${f(k)} is the largest number that goes into both ${f(k * a)} and ${f(abs(k * b))}. Divide each part by it and write the rest in parentheses.`,
    'factored',
  );
}

const findPair = (a, b) => `Look for two numbers with the product ${f(a * b)} and the sum ${f(a + b)}: ${f(a)} and ${f(b)}.`;

function factorQuad(rng) {
  const [a, b] = pairOf(rng, -9, 9);
  const right = bracket(1, a) + bracket(1, b);
  return math(
    'Factor.',
    poly([1, a + b, a * b]),
    right,
    right,
    [bracket(1, -a) + bracket(1, -b), bracket(1, a) + bracket(1, -b), bracket(1, -a) + bracket(1, b)],
    `${findPair(a, b)} So it is ${f(right)}. Multiply it out to check.`,
    'factored',
  );
}

function factorSquares(rng) {
  const [top, bottom] = [rng.pick([1, 1, 2, 2, 3, 5]), rng.int(1, 11)];
  const [a, b] = [top / gcd(top, bottom), bottom / gcd(top, bottom)];
  const right = bracket(a, b) + bracket(a, -b);
  return math(
    'Factor.',
    poly([a * a, 0, -b * b]),
    right,
    right,
    [
      `${bracket(a, -b)}^2`,
      `${bracket(a, b)}^2`,
      a > 1 ? bracket(a * a, b) + bracket(1, -b) : bracket(1, b * b) + bracket(1, -1),
      bracket(a, b + 1) + bracket(a, -b - 1),
    ],
    `A difference of two squares: ${f('A^2 - B^2 = (A + B)(A - B)')}. Here ${f(`A = ${poly([a, 0])}`)} and ${f(`B = ${b}`)}.`,
    'factored',
  );
}

const FIND_ALL = 'Solve for x. Give every solution, like x = 1 or x = 2.';

/** An equation with two solutions, the smaller one first. */
function roots(tex, pair, wrong, why, ask = FIND_ALL) {
  const show = (both, make, word) => {
    const [low, high] = [...both].sort((p, q) => p[0] / p[1] - q[0] / q[1]);
    return `x = ${make(...low)}${word}x = ${make(...high)}`;
  };
  const word = '\\text{ or }';
  return math(
    ask,
    tex,
    show(pair, frac, word),
    show(pair, slash, ' or '),
    wrong.map((w) => show(w, frac, word)),
    why,
  );
}

function quadFactor(rng) {
  const [r, s] = pairOf(rng, -9, 9);
  const both = (p, q) => [
    [p, 1],
    [q, 1],
  ];
  return roots(
    `${poly([1, -r - s, r * s])} = 0`,
    both(r, s),
    [both(-r, -s), both(r, -s), both(-r, s)],
    `${findPair(-r, -s)} So ${f(`${bracket(1, -r)}${bracket(1, -s)} = 0`)}, ` +
      `and a product is 0 when one of its parts is: ${f(`x = ${r}`)} or ${f(`x = ${s}`)}.`,
  );
}

function quadSquare(rng) {
  const [m, k] = [nonzero(rng, -9, 9), rng.int(1, 9)];
  const around = (middle, by) => [
    [middle + by, 1],
    [middle - by, 1],
  ];
  return roots(
    `${bracket(1, -m)}^2 = ${k * k}`,
    around(m, k),
    [around(-m, k), around(m, k * k), around(0, k), around(m, k + 1), around(m, k + 2)],
    `Take the root of both sides, with both signs: ${f(`${poly([1, -m])} = \\pm ${k}`)}. That gives ${f(`x = ${m + k}`)} and ${f(`x = ${m - k}`)}.`,
  );
}

function quadLead(rng) {
  const [a, r, last] = [rng.pick([2, 3, 5]), nonzero(rng, -6, 6), nonzero(rng, -9, 9)];
  const b = (mod(last, a) === 0 ? last + 1 : last) || 1;
  const both = (p, q, s) => [
    [p, q],
    [s, 1],
  ];
  return roots(
    `${poly([a, -a * r - b, b * r])} = 0`,
    both(b, a, r),
    [both(-b, a, -r), both(b, 1, r), both(-b, a, r), both(b, a, -r)],
    `It factors into ${f(`${bracket(a, -b)}${bracket(1, -r)} = 0`)}. ` +
      `The first part is 0 at ${f(`x = ${frac(b, a)}`)}, the second at ${f(`x = ${r}`)}. The quadratic formula gives the same.`,
  );
}

function quadFormula(rng) {
  const [p, d] = [nonzero(rng, -6, 6), rng.pick([2, 3, 5, 6, 7, 10, 11, 13])];
  const pair = (m, n) => `x = ${m} - \\sqrt{${n}}\\text{ or }x = ${m} + \\sqrt{${n}}`;
  return math(
    'Solve for x. Give every solution, with exact roots such as sqrt(2).',
    `${poly([1, 2 * p, p * p - d])} = 0`,
    pair(-p, d),
    `x = ${-p} - sqrt(${d}) or x = ${-p} + sqrt(${d})`,
    [pair(p, d), pair(-2 * p, 4 * d), pair(-p, p * p + d), pair(-p, d + 1)],
    `Two whole numbers don't work here, so complete the square: ${f(`${bracket(1, p)}^2 = ${d}`)}. ` +
      `Then ${f(`${poly([1, p])} = \\pm \\sqrt{${d}}`)}. The quadratic formula gives the same.`,
  );
}

/** A question about the size of an angle. Typed with or without the degree sign. */
function degrees(ask, right, wrong, why) {
  return {
    prompt: `${ask} Answer in degrees.`,
    right: `${right}°`,
    accept: [String(right), `${right}°`],
    match: 'math',
    wrong: wrong.map((w) => `${w}°`),
    more: [right + 10, right + 5, right + 1].map((w) => `${w}°`),
    why,
  };
}

function anglePair(rng) {
  if (rng.int(0, 1)) {
    const a = rng.int(11, 79);
    return degrees(
      `Two angles are complementary. One of them is ${a}°. How large is the other one?`,
      90 - a,
      [180 - a, a, 100 - a],
      `Complementary angles make 90° together: ${f(`90 - ${a} = ${90 - a}`)}.`,
    );
  }
  const a = rng.int(21, 159);
  return degrees(
    `Two angles make a straight line. One of them is ${a}°. How large is the other one?`,
    180 - a,
    [a, abs(90 - a) || 80, 190 - a],
    `On a straight line, two angles make 180° together: ${f(`180 - ${a} = ${180 - a}`)}.`,
  );
}

function angleAround(rng) {
  const [a, b] = [rng.int(60, 150), rng.int(60, 150)];
  const c = 360 - a - b;
  return degrees(
    `Three angles meet at a point and fill a full turn. Two of them are ${a}° and ${b}°. How large is the third?`,
    c,
    [abs(180 - a - b) || 20, a + b - 90, c + 20],
    `A full turn is 360°: ${f(`360 - ${a} - ${b} = ${c}`)}.`,
  );
}

function angleCrossing(rng) {
  const [a, isOpposite] = [rng.int(21, 79) + 80 * rng.int(0, 1), rng.int(0, 1)];
  const ask = `Two lines cross, and one of the four angles is ${a}°. How large is`;
  if (isOpposite) {
    const why = 'Opposite angles at a crossing are vertical angles, and those are always equal.';
    return degrees(`${ask} the angle opposite it?`, a, [180 - a, abs(90 - a) || 50, 2 * a], why);
  }
  const why = `Two angles next to each other make a straight line: ${f(`180 - ${a} = ${180 - a}`)}.`;
  return degrees(`${ask} an angle next to it?`, 180 - a, [a, abs(90 - a) || 50, 360 - a], why);
}

function angleParallel(rng) {
  const [a, name] = [rng.int(31, 79) + 70 * rng.int(0, 1), rng.pick(['corresponding', 'alternate interior', 'same-side interior'])];
  const ask = `A line crosses two parallel lines. Two ${name} angles are marked, and one of them is ${a}°. How large is the other one?`;
  if (name === 'same-side interior') {
    const why = `Between parallel lines, same-side interior angles make 180° together: ${f(`180 - ${a} = ${180 - a}`)}.`;
    return degrees(ask, 180 - a, [a, abs(90 - a) || 50, 360 - a], why);
  }
  return degrees(ask, a, [180 - a, abs(90 - a) || 50, 2 * a], `With parallel lines, ${name} angles are equal.`);
}

function angleTriangle(rng) {
  const [a, b] = [rng.int(25, 85), rng.int(25, 85)];
  const c = 180 - a - b;
  return degrees(
    `Two angles of a triangle are ${a}° and ${b}°. How large is the third?`,
    c,
    [a + b, abs(90 - a) || 40, c + 10],
    `The angles of a triangle make 180° together: ${f(`180 - ${a} - ${b} = ${c}`)}.`,
  );
}

function angleIsosceles(rng) {
  const base = rng.int(25, 80);
  const top = 180 - 2 * base;
  if (rng.int(0, 1)) {
    return degrees(
      `A base angle of an isosceles triangle is ${base}°. How large is the angle at the top?`,
      top,
      [base, 180 - base, 90 - Math.floor(base / 2)],
      `Both base angles are equal: ${f(`180 - ${base} - ${base} = ${top}`)}.`,
    );
  }
  return degrees(
    `The angle at the top of an isosceles triangle is ${top}°. How large is a base angle?`,
    base,
    [top, 180 - top, base + 15],
    `The base angles share the rest equally: ${f(`180 - ${top} = ${2 * base}`)}, and half of that is ${base}°.`,
  );
}

function angleOutside(rng) {
  const [a, b] = [rng.int(25, 85), rng.int(25, 85)];
  if (rng.int(0, 1)) {
    return degrees(
      `Two angles of a triangle are ${a}° and ${b}°. How large is the exterior angle at the third corner?`,
      a + b,
      [180 - a - b, 180 - a, 180 - b],
      `An exterior angle is as large as the two far angles together: ${f(`${a} + ${b} = ${a + b}`)}.`,
    );
  }
  return degrees(
    `An exterior angle of a triangle is ${a + b}°. One of the two far angles is ${a}°. How large is the other far angle?`,
    b,
    [180 - a - b, 180 - a, a],
    `The two far angles make the exterior angle together: ${f(`${a + b} - ${a} = ${b}`)}.`,
  );
}

function anglePolygon(rng) {
  const sides = rng.pick([5, 6, 8, 9, 10, 12, 15, 18, 20]);
  const turn = 360 / sides;
  if (rng.int(0, 1)) {
    return degrees(
      `How large is each angle of a regular polygon with ${sides} sides?`,
      180 - turn,
      [turn, 180 - Math.floor(turn / 2), 360 - 2 * turn],
      `Each exterior angle is ${f(`360 \\div ${sides} = ${turn}`)} degrees, and ${f(`180 - ${turn} = ${180 - turn}`)}.`,
    );
  }
  return degrees(
    `How large is each exterior angle of a regular polygon with ${sides} sides?`,
    turn,
    [180 - turn, 2 * turn, turn + 6],
    `The exterior angles add up to 360°: ${f(`360 \\div ${sides} = ${turn}`)}.`,
  );
}

const TRIPLES = [
  [3, 4, 5],
  [5, 12, 13],
  [8, 15, 17],
  [7, 24, 25],
  [20, 21, 29],
  [9, 40, 41],
];

/** A question about a length that comes out even. */
function length(ask, right, wrong, why) {
  return {
    prompt: ask,
    right: f(String(right)),
    accept: [String(right)],
    match: 'math',
    wrong: wrong.map((w) => f(String(w))),
    more: [1, 2, 3, 4].map((n) => f(String(right + n))),
    why,
  };
}

/** The legs in any order, and the hypotenuse. */
function triple(rng, largest) {
  const [a, b, c] = rng.pick(TRIPLES);
  const k = rng.int(1, Math.max(1, Math.floor(largest / c)));
  return rng.int(0, 1) ? [b * k, a * k, c * k] : [a * k, b * k, c * k];
}

function rightHypotenuse(rng) {
  const [a, b, c] = triple(rng, 60);
  return length(
    `The legs of a right triangle are ${a} and ${b} long. How long is the hypotenuse?`,
    c,
    [a + b, Math.max(a, b), c + 1],
    `Add the squares: ${f(`${a}^2 + ${b}^2 = ${c * c}`)}, and ${f(`${ROOT}{${c * c}} = ${c}`)}.`,
  );
}

function rightLeg(rng) {
  const [a, b, c] = triple(rng, 60);
  return length(
    `The hypotenuse of a right triangle is ${c} long, and one leg is ${a} long. How long is the other leg?`,
    b,
    [c - a, c + a, b + 1],
    `Subtract the squares: ${f(`${c}^2 - ${a}^2 = ${b * b}`)}, and ${f(`${ROOT}{${b * b}} = ${b}`)}.`,
  );
}

function rightDistance(rng) {
  const [a, b, c] = triple(rng, 17);
  const [x, y] = [rng.int(-9, 9), rng.int(-9, 9)];
  const u = x + a * rng.pick([1, -1]);
  const v = y + b * rng.pick([1, -1]);
  return length(
    `How far is it from (${x}, ${y}) to (${u}, ${v})?`,
    c,
    [a + b, Math.abs(a - b), c + 1],
    `The points are ${a} apart one way and ${b} the other way. Those are the legs: ${f(`${ROOT}{${a}^2 + ${b}^2} = ${c}`)}.`,
  );
}

function rightAltitude(rng) {
  const [m, n] = rng.pick([
    [1, 2],
    [1, 3],
    [2, 3],
    [1, 4],
    [3, 4],
    [2, 5],
  ]);
  const k = rng.int(1, 4);
  const [p, q, h] = [m * m * k, n * n * k, m * n * k];
  return length(
    `The altitude from the right angle cuts the hypotenuse of a right triangle into ${p} and ${q}. How long is the altitude?`,
    h,
    [p + q, q - p, h + 1],
    `Its square is the product of the two pieces: ${f(`${p} ${DOT} ${q} = ${h * h}`)}, and ${f(`${ROOT}{${h * h}} = ${h}`)}.`,
  );
}

function rightSpecial(rng) {
  const n = rng.int(3, 20);
  const half = rng.int(0, 1);
  const [root, other] = half ? [2, 3] : [3, 2];
  return {
    prompt: half
      ? `A right triangle has two angles of 45°, and its legs are ${n} long. How long is the hypotenuse?`
      : `A right triangle has the angles 30° and 60°, and its short leg is ${n} long. How long is the other leg?`,
    right: f(`${n}${ROOT}{${root}}`),
    accept: [`${n}sqrt(${root})`],
    match: 'math',
    why: `${half ? 'The hypotenuse' : 'The long leg'} is ${f(`${ROOT}{${root}}`)} times as long as ${half ? 'a leg' : 'the short leg'}.`,
    wrong: [f(`${n}${ROOT}{${other}}`), f(String(2 * n)), f(`${2 * n}${ROOT}{${root}}`)],
    more: [f(String(n)), f(`${n + 1}${ROOT}{${root}}`)],
  };
}

function rightRatio(rng) {
  const [a, b, c] = triple(rng, 1);
  const [name, over, rule] = rng.pick([
    ['sine', [a, c], 'opposite over hypotenuse'],
    ['cosine', [b, c], 'adjacent over hypotenuse'],
    ['tangent', [a, b], 'opposite over adjacent'],
  ]);
  const others = [
    [a, c],
    [b, c],
    [a, b],
    [b, a],
  ].filter(([n, d]) => n !== over[0] || d !== over[1]);
  return {
    prompt: `A right triangle has the legs ${a} and ${b}, and the hypotenuse is ${c} long. What is the ${name} of the angle opposite the ${a}?`,
    right: f(frac(...over)),
    accept: [slash(...over)],
    match: 'math',
    wrong: others.map((w) => f(frac(...w))),
    more: [f(frac(c, a))],
    why: `The ${name} is ${rule}.`,
  };
}

/** A question whose answer is a whole number times pi. */
function withPi(ask, right, wrong, why) {
  return {
    prompt: `${ask} Leave pi in your answer.`,
    right: f(`${right}${PI}`),
    accept: [`${right}pi`],
    match: 'math',
    wrong: wrong.map((w) => f(`${w}${PI}`)),
    more: [1, 3, 5, 7].map((n) => f(`${right + n}${PI}`)),
    why,
  };
}

function circleChord(rng) {
  const [a, b, c] = triple(rng, 40);
  if (rng.int(0, 1)) {
    return length(
      `A circle has a radius of ${c}. A chord is ${a} away from its center. How long is the chord?`,
      2 * b,
      [b, 2 * c, c - a],
      `Half the chord is ${f(`${ROOT}{${c}^2 - ${a}^2} = ${b}`)}, and the whole chord is twice as long.`,
    );
  }
  return length(
    `A chord is ${2 * b} long, and it is ${a} away from the center of the circle. How long is the radius?`,
    c,
    [2 * b + a, Math.abs(2 * b - a), c + 1],
    `Half the chord is ${b}, and ${f(`${ROOT}{${a}^2 + ${b}^2} = ${c}`)}.`,
  );
}

function circleTangent(rng) {
  const [a, b, c] = triple(rng, 40);
  return length(
    `A circle has a radius of ${a}. A point is ${c} away from its center. How long is a tangent from the point to the circle?`,
    b,
    [c - a, c + a, b + 1],
    `The tangent and the radius make a right angle: ${f(`${ROOT}{${c}^2 - ${a}^2} = ${b}`)}.`,
  );
}

function circleInscribed(rng) {
  const half = rng.int(15, 85);
  if (rng.int(0, 1)) {
    return degrees(
      `An arc of a circle has ${2 * half}°. How large is an inscribed angle that cuts it off?`,
      half,
      [2 * half, 180 - half, 180 - 2 * half],
      `It's half as large as the arc: ${f(`${2 * half} \\div 2 = ${half}`)}.`,
    );
  }
  return degrees(
    `An inscribed angle is ${half}°. How large is the central angle over the same arc?`,
    2 * half,
    [half, 180 - half, 180 - 2 * half],
    `It's twice as large: ${f(`2 ${DOT} ${half} = ${2 * half}`)}.`,
  );
}

function circleFour(rng) {
  const a = rng.pick([rng.int(55, 85), rng.int(95, 125)]);
  return degrees(
    `The corners of a quadrilateral lie on a circle. One of its angles is ${a}°. How large is the angle opposite it?`,
    180 - a,
    [a, 360 - 2 * a, Math.abs(90 - a)],
    `Opposite angles make 180° together: ${f(`180 - ${a} = ${180 - a}`)}.`,
  );
}

function circleCross(rng) {
  const near = 2 * rng.int(10, 35);
  const far = near + 2 * rng.int(15, 50);
  const [sum, difference] = [(far + near) / 2, (far - near) / 2];
  if (rng.int(0, 1)) {
    return degrees(
      `Two chords cross inside a circle and cut off arcs of ${far}° and ${near}°. How large is the angle between them?`,
      sum,
      [difference, far + near, far / 2],
      `It's half the sum: ${f(`(${far} + ${near}) \\div 2 = ${sum}`)}.`,
    );
  }
  return degrees(
    `Two secants from a point outside a circle cut off arcs of ${far}° and ${near}°. How large is the angle between them?`,
    difference,
    [sum, far - near, far / 2],
    `It's half the difference: ${f(`(${far} - ${near}) \\div 2 = ${difference}`)}.`,
  );
}

function circleProducts(rng) {
  const [a, b, k] = [rng.int(2, 9), rng.int(2, 9), rng.int(2, 4)];
  const [c, d, e] = [a * k, b, b * k];
  return length(
    `Two chords of a circle cross. The pieces of the first are ${c} and ${d} long. One piece of the second is ${a} long. How long is its other piece?`,
    e,
    [c + d - a, c * d, e + a],
    `The products are equal: ${f(`${c} ${DOT} ${d} = ${c * d}`)}, and ${f(`${c * d} \\div ${a} = ${e}`)}.`,
  );
}

function circleArc(rng) {
  const part = rng.pick([2, 3, 4, 6, 8, 9]);
  const n = rng.int(1, 6);
  const r = part * n; // the arc is 2n pi long
  const said = part === 2 ? 'a half circle' : `an arc of ${360 / part}°`;
  return withPi(
    `A circle has a radius of ${r}. How long is ${said}?`,
    2 * n,
    [2 * r, n, 4 * n],
    `The whole circle is ${f(`2 ${DOT} ${r} ${DOT} ${PI} = ${2 * r}${PI}`)} long, and the arc is one part in ${part} of it.`,
  );
}

function areaTriangle(rng) {
  let [b, h] = [2 * rng.int(2, 15), rng.int(3, 20)];
  if (rng.int(0, 1)) [b, h] = [h, b];
  return length(
    `A triangle has a base of ${b} and a height of ${h}. How large is its area?`,
    (b * h) / 2,
    [b * h, b + h, 2 * (b + h)],
    `It's half of base times height: ${f(`${b} ${DOT} ${h} ${OVER} 2 = ${(b * h) / 2}`)}.`,
  );
}

function areaTrapezoid(rng) {
  const [a, h] = [rng.int(3, 15), rng.int(2, 12)];
  const b = a + 2 * rng.int(1, 6);
  const size = ((a + b) * h) / 2;
  return length(
    `A trapezoid has bases of ${b} and ${a} and a height of ${h}. How large is its area?`,
    size,
    [2 * size, a * h, b * h],
    `It's half the sum of the bases, times the height: ${f(`(${b} + ${a}) ${OVER} 2 ${DOT} ${h} = ${size}`)}.`,
  );
}

function areaDiagonals(rng) {
  const [d, e] = [2 * rng.int(2, 12), rng.int(3, 20)];
  return length(
    `A ${rng.pick(['kite', 'rhombus'])} has diagonals of ${d} and ${e}. How large is its area?`,
    (d * e) / 2,
    [d * e, d + e, 2 * (d + e)],
    `It's half the product of the diagonals: ${f(`${d} ${DOT} ${e} ${OVER} 2 = ${(d * e) / 2}`)}.`,
  );
}

function areaCircle(rng) {
  const r = rng.int(3, 15);
  const given = rng.int(0, 1) ? `diameter of ${2 * r}` : `radius of ${r}`;
  return withPi(`A circle has a ${given}. How large is its area?`, r * r, [2 * r, 4 * r * r, r], `The radius is ${r}, and ${f(`${r}^2 = ${r * r}`)}.`);
}

function areaSector(rng) {
  const [part, n] = [rng.pick([2, 3, 4, 6, 8, 9]), rng.int(1, 3)];
  const r = part * n;
  return withPi(
    `A sector has an angle of ${360 / part}° and a radius of ${r}. How large is its area?`,
    part * n * n,
    [r * r, 2 * n, 2 * part * n * n],
    `The whole circle has ${f(`${r}^2 ${PI} = ${r * r}${PI}`)}, and the sector is one part in ${part} of it.`,
  );
}

function solidBox(rng) {
  const [a, b, c] = [rng.int(2, 9), rng.int(2, 9), rng.int(2, 9)];
  const [half, whole] = [a * b + a * c + b * c, a * b * c];
  if (rng.int(0, 1)) {
    return length(
      `A box is ${a} by ${b} by ${c}. How large is its volume?`,
      whole,
      [2 * half, a + b + c, 2 * whole],
      `One layer, times the height: ${f(`${a} ${DOT} ${b} ${DOT} ${c} = ${whole}`)}.`,
    );
  }
  return length(
    `A box is ${a} by ${b} by ${c}. How large is its surface?`,
    2 * half,
    [half, whole, 4 * (a + b + c)],
    `There are two of each face: ${f(`2 ${DOT} (${a * b} + ${a * c} + ${b * c}) = ${2 * half}`)}.`,
  );
}

function solidRound(rng) {
  const [r, h] = [rng.int(2, 9), 3 * rng.int(1, 5)];
  const whole = r * r * h;
  if (rng.int(0, 1)) {
    return withPi(
      `A cylinder has a radius of ${r} and a height of ${h}. How large is its volume?`,
      whole,
      [2 * r * h, r * h, r * r + h],
      `Base times height: ${f(`${r}^2 ${PI} ${DOT} ${h} = ${whole}${PI}`)}.`,
    );
  }
  return withPi(
    `A cone has a radius of ${r} and a height of ${h}. How large is its volume?`,
    whole / 3,
    [whole, r * h, 2 * r * h],
    `It's a third of base times height: ${f(`${r}^2 ${PI} ${DOT} ${h} ${OVER} 3 = ${whole / 3}${PI}`)}.`,
  );
}

function solidSphere(rng) {
  const r = 3 * rng.int(1, 5);
  const surface = 4 * r * r;
  if (rng.int(0, 1)) {
    return withPi(
      `A sphere has a radius of ${r}. How large is its surface?`,
      surface,
      [r * r, 2 * r * r, 4 * r],
      `It's four of its largest circles: ${f(`4 ${DOT} ${r}^2 ${PI} = ${surface}${PI}`)}.`,
    );
  }
  const volume = (surface * r) / 3;
  return withPi(
    `A sphere has a radius of ${r}. How large is its volume?`,
    volume,
    [r ** 3, surface * r, r ** 3 / 3],
    `It's ${f(`${frac(4, 3)} ${PI} ${DOT} ${r}^3 = ${volume}${PI}`)}.`,
  );
}

/** A question whose answer is a point. */
function point(ask, [x, y], wrong, why) {
  const tex = (p) => f(`(${p[0]}, ${p[1]})`);
  return {
    prompt: `${ask} Answer as (x, y).`,
    right: tex([x, y]),
    accept: [`(${x}, ${y})`],
    match: 'math',
    wrong: wrong.map(tex),
    more: [
      [x + 1, y],
      [x, y + 1],
      [x + 1, y + 1],
      [x + 2, y],
    ].map(tex),
    why,
  };
}

/** A point with two different distances from the axes, and on neither of them. */
function place(rng) {
  let [a, b] = [rng.int(1, 5), rng.int(6, 9)];
  if (rng.int(0, 1)) [a, b] = [b, a];
  return [rng.int(0, 1) ? a : -a, rng.int(0, 1) ? b : -b];
}

/** The places in a list that aren't the right one. */
const others = (places, [x, y]) => places.filter((p) => p[0] !== x || p[1] !== y);

function gridMidpoint(rng) {
  const [x, y] = place(rng);
  const [p, q] = [rng.int(1, 6), rng.int(1, 6)];
  return point(
    `What's the midpoint of ${f(`(${x - p}, ${y - q})`)} and ${f(`(${x + p}, ${y + q})`)}?`,
    [x, y],
    [
      [2 * x, 2 * y],
      [p, q],
      [y, x],
    ],
    `Add and halve: ${f(`${2 * x} ${OVER} 2 = ${x}`)} and ${f(`${2 * y} ${OVER} 2 = ${y}`)}.`,
  );
}

function gridSlope(rng) {
  const [x, y] = place(rng);
  const [right, size] = [rng.int(2, 5), rng.int(2, 6)];
  const m = rng.int(0, 1) ? -size : size;
  return length(
    `What's the slope of the line through ${f(`(${x}, ${y})`)} and ${f(`(${x + right}, ${y + m * right})`)}?`,
    m,
    [-m, m * right, -m * right],
    `From the first point to the second, it's ${right} to the right, and the height changes by ${m * right}: ${f(`${m * right} ${OVER} ${right} = ${m}`)}.`,
  );
}

function gridCircle(rng) {
  const [x, y] = place(rng);
  const r = rng.int(2, 9);
  const bracket = (name, v) => `(${name} ${v > 0 ? '-' : '+'} ${Math.abs(v)})^2`;
  return point(
    `Where is the center of the circle ${f(`${bracket('x', x)} + ${bracket('y', y)} = ${r * r}`)}?`,
    [x, y],
    [
      [-x, -y],
      [x, -y],
      [-x, y],
    ],
    `Each bracket has the coordinate with the other sign: ${f(`(${x}, ${y})`)}.`,
  );
}

function moveSlide(rng) {
  const [x, y] = place(rng);
  const [a, b] = [rng.int(1, 8), rng.int(1, 8)];
  const [side, way] = [rng.pick(['right', 'left']), rng.pick(['up', 'down'])];
  const [p, q] = [side === 'right' ? a : -a, way === 'up' ? b : -b];
  return point(
    `The point ${f(`(${x}, ${y})`)} is moved ${a} to the ${side} and ${b} ${way}. Where does it land?`,
    [x + p, y + q],
    [
      [x - p, y - q],
      [x + q, y + p],
      [x + p, y - q],
    ],
    `The first number changes by ${p}, and the second one by ${q}.`,
  );
}

function moveMirror(rng) {
  const [x, y] = place(rng);
  const [mirror, to, why] = rng.pick([
    ['the x-axis', [x, -y], 'The height changes its sign.'],
    ['the y-axis', [-x, y], 'The first number changes its sign.'],
    [`the line ${f('y = x')}`, [y, x], 'The two numbers change places.'],
  ]);
  const places = [
    [x, -y],
    [-x, y],
    [y, x],
    [-x, -y],
  ];
  return point(`The point ${f(`(${x}, ${y})`)} is reflected over ${mirror}. Where does it land?`, to, others(places, to), why);
}

function moveTurn(rng) {
  const [x, y] = place(rng);
  const [turn, to, rule] = rng.pick([
    ['90° counterclockwise', [-y, x], '(-y, x)'],
    ['180°', [-x, -y], '(-x, -y)'],
    ['90° clockwise', [y, -x], '(y, -x)'],
  ]);
  const places = [
    [-y, x],
    [-x, -y],
    [y, -x],
    [y, x],
  ];
  return point(
    `The point ${f(`(${x}, ${y})`)} is turned by ${turn} around the origin. Where does it land?`,
    to,
    others(places, to),
    `With this turn, ${f('(x, y)')} goes to ${f(rule)}.`,
  );
}

function moveScale(rng) {
  const [x, y] = place(rng);
  const k = rng.int(2, 5);
  return point(
    `The point ${f(`(${x}, ${y})`)} is scaled from the origin with the factor ${k}. Where does it land?`,
    [k * x, k * y],
    [
      [x + k, y + k],
      [k * x, y],
      [x, k * y],
    ],
    `Multiply both numbers by ${k}.`,
  );
}

function fnValue(rng) {
  const [a, b, c, x] = [nonzero(rng, -3, 3), nonzero(rng, -6, 6), nonzero(rng, -9, 9), -rng.int(2, 5)];
  const right = a * x * x + b * x + c;
  return whole(
    `What is ${f(`f(${x})`)}?`,
    `f(x) = ${poly([a, b, c])}`,
    right,
    [-a * x * x + b * x + c, a * x * x - b * x + c],
    `Put ${x} in parentheses for every ${f('x')}: ${f(`(${x})^2 = ${x * x}`)}, so the terms are ${a * x * x}, ${b * x} and ${c}. Together they make ${f(right)}.`,
  );
}

function fnSolve(rng) {
  const [first, b, x] = [nonzero(rng, -7, 7), nonzero(rng, -12, 12), nonzero(rng, -9, 9)];
  const a = abs(first) === 1 ? 8 : first;
  const y = a * x + b;
  return xIs(
    `For which ${f('x')} is ${f(`f(x) = ${y}`)}?`,
    `f(x) = ${poly([a, b])}`,
    x,
    1,
    [
      [-x, 1],
      [a * y + b, 1],
    ],
    `You know what comes out, so solve ${f(`${poly([a, b])} = ${y}`)}: ${f(`${poly([a, 0])} = ${y - b}`)}, and ${f(`x = ${x}`)}.`,
  );
}

function fnDomain(rng) {
  const [a, x] = [nonzero(rng, -5, 5), nonzero(rng, -9, 9)];
  const inside = poly([a, -a * x]);
  const [way, other] = a > 0 ? ['>=', '<='] : ['<=', '>='];
  const tex = (sign, n) => `x ${SIGN_TEX[sign]} ${n}`;
  return math(
    "What's the domain? Write it as an inequality.",
    `f(x) = ${ROOT}{${inside}}`,
    tex(way, x),
    `x ${way} ${x}`,
    [tex(other, x), tex(way, -x), tex(other, -x)],
    `The part under the root has to be 0 or more: ${f(`${inside} ${SIGN_TEX['>=']} 0`)}.${a < 0 ? ' Dividing by a negative number turns the sign around.' : ''}`,
  );
}

function fnRange(rng) {
  const [h, k, down] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(0, 1)];
  const [way, other] = down ? ['<=', '>='] : ['>=', '<='];
  const tex = (sign, n) => `y ${SIGN_TEX[sign]} ${n}`;
  return math(
    `What's the range? Write it as an inequality with ${f('y')}.`,
    `f(x) = ${down ? '-' : ''}(${poly([1, -h])})^2 ${k < 0 ? '-' : '+'} ${abs(k)}`,
    tex(way, k),
    `y ${way} ${k}`,
    [tex(other, k), tex(way, -k), tex(way, h === k ? h + 1 : h), tex(other, -k)],
    `The parabola opens ${down ? 'downward' : 'upward'}, and its vertex is ${f(`(${h}, ${k})`)}. So ${k} is the ${down ? 'largest' : 'smallest'} result.`,
  );
}

function fnSlide(rng) {
  const [start, shape] = rng.pick([
    ['x^2', (x) => `(${x})^2`],
    ['|x|', (x) => `|${x}|`],
    [`${ROOT}{x}`, (x) => `${ROOT}{${x}}`],
  ]);
  let side = nonzero(rng, -9, 9);
  const height = nonzero(rng, -9, 9);
  if (abs(side) === abs(height)) side += side > 0 ? 1 : -1;
  const tex = (s, k) => `y = ${shape(poly([1, -s]))} ${k < 0 ? '-' : '+'} ${abs(k)}`;
  return math(
    `The graph is moved ${abs(side)} to the ${side > 0 ? 'right' : 'left'} and ${abs(height)} ${height > 0 ? 'up' : 'down'}. What's the new equation? Write it as y = ...`,
    `y = ${start}`,
    tex(side, height),
    tex(side, height).replace(`${ROOT}{`, 'sqrt(').replace('}', ')'),
    [tex(-side, height), tex(height, side), tex(side, -height)],
    `The move to the side goes inside, with the other sign: ${f(poly([1, -side]))}. The move up or down is added at the end.`,
  );
}

function fnChain(rng) {
  const [a, b, c, x] = [rng.int(2, 5), nonzero(rng, -9, 9), nonzero(rng, -5, 5), nonzero(rng, -4, 4)];
  const inner = x + c;
  const first = inner * inner;
  const right = a * first + b;
  return whole(
    `What is ${f(`f(g(${x}))`)}?`,
    `f(x) = ${poly([a, b])}, \\quad g(x) = (${poly([1, c])})^2`,
    right,
    [(a * x + b + c) ** 2, (a * x + b) * first, a * inner + b],
    `From the inside to the outside: ${f(`g(${x}) = ${first}`)}, and ${f(`f(${first}) = ${right}`)}.`,
  );
}

function fnRate(rng) {
  const [a, c] = [rng.int(-4, 6), rng.int(1, 9)];
  const b = a + rng.int(2, 5);
  const [p, q] = [a * a + c, b * b + c];
  return length(
    `What's the average rate of change of ${f(`f(x) = x^2 + ${c}`)} from ${a} to ${b}?`,
    a + b,
    [q - p, b - a, 0 - a - b],
    `The height changes from ${p} to ${q}, so by ${q - p}, and ${f('x')} changes by ${b - a}: ${f(`${q - p} ${OVER} ${b - a} = ${a + b}`)}.`,
  );
}

function fnInverse(rng) {
  const [a, b] = [rng.int(2, 9), nonzero(rng, -12, 12)];
  const name = 'f^{-1}(x)';
  const top = poly([1, -b]);
  return math(
    "What's the inverse function?",
    `f(x) = ${poly([a, b])}`,
    `${name} = \\frac{${top}}{${a}}`,
    `(${top})/${a}`,
    [`${name} = \\frac{x}{${a}} ${b > 0 ? '-' : '+'} ${abs(b)}`, `${name} = \\frac{${poly([1, b])}}{${a}}`, `${name} = \\frac{1}{${poly([a, b])}}`],
    `Undo the last step first: ${b > 0 ? 'subtract' : 'add'} ${abs(b)}, then divide by ${a}.`,
  );
}

/** `3 - 2i` from its two parts. */
function z(a, b) {
  const size = abs(b) === 1 ? 'i' : `${abs(b)}i`;
  if (!b) return String(a);
  return a ? `${a} ${b < 0 ? '-' : '+'} ${size}` : (b < 0 ? '-' : '') + size;
}

/** A question whose answer is a + bi. */
function complex(ask, tex, [a, b], wrong, why) {
  const near = [...wrong, [a + 1, b], [a, b + 1], [a - 1, b], [a, b - 1]];
  return math(
    ask,
    tex,
    z(a, b),
    z(a, b),
    near.map((w) => z(...w)),
    why,
  );
}

function cxSum(rng) {
  const [a, b, c, d] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  if (rng.int(0, 1)) {
    return complex(
      'Calculate.',
      `(${z(a, b)}) + (${z(c, d)})`,
      [a + c, b + d],
      [
        [a + c, b - d],
        [a - c, b + d],
        [a + d, b + c],
      ],
      `Real parts and imaginary parts are added on their own: ${f(a + c)} and ${f(b + d)}.`,
    );
  }
  return complex(
    'Calculate.',
    `(${z(a, b)}) - (${z(c, d)})`,
    [a - c, b - d],
    [
      [a - c, b + d],
      [a + c, b - d],
      [a - d, b - c],
    ],
    `The minus sign goes to both parts, which leaves ${f(a - c)} and ${f(b - d)}.`,
  );
}

function cxProduct(rng) {
  const [a, b, c, d] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const [real, imaginary] = [a * c - b * d, a * d + b * c];
  return complex(
    'Calculate.',
    `(${z(a, b)})(${z(c, d)})`,
    [real, imaginary],
    [
      [a * c + b * d, imaginary],
      [real, a * d - b * c],
      [a * c, b * d],
    ],
    `The product of the two imaginary terms is ${f(`${b * d}i^2 = ${-b * d}`)}, so it belongs to the real part. The terms with ${f('i')} are ${f(z(0, a * d))} and ${f(z(0, b * c))}.`,
  );
}

function cxPower(rng) {
  const n = rng.int(5, 99);
  const powers = ['1', 'i', '-1', '-i'];
  const right = powers[n % 4];
  return math(
    'Calculate.',
    `i^{${n}}`,
    right,
    right,
    powers.filter((p) => p !== right),
    `Divided by 4, ${n} leaves the remainder ${n % 4}, and ${f(`i^${n % 4} = ${right}`)}.`,
  );
}

function cxOver(rng) {
  const [a, b, c, d] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), rng.int(1, 4), nonzero(rng, -4, 4)];
  const size = c * c + d * d;
  return complex(
    'Calculate.',
    `\\frac{${z(a * c - b * d, a * d + b * c)}}{${z(c, d)}}`,
    [a, b],
    [
      [a, -b],
      [-a, b],
      [b, a],
    ],
    `Multiply above and below by ${f(z(c, -d))}. The bottom is then ${f(size)} and the top ${f(z(a * size, b * size))}.`,
  );
}

function cxSolve(rng) {
  const [a, b] = [nonzero(rng, -6, 6), rng.int(1, 6)];
  const show = (p, q) => `x = ${z(p, q)} \\text{ or } x = ${z(p, -q)}`;
  return math(
    'Solve the equation. Write both solutions, as x = ... or x = ...',
    `${poly([1, -2 * a, a * a + b * b])} = 0`,
    show(a, b),
    `x = ${z(a, b)} or x = ${z(a, -b)}`,
    [show(-a, b), show(2 * a, 2 * b), show(a, b + 1), show(a + 1, b)],
    `${f('b^2 - 4ac')} is ${f(-4 * b * b)}, and its root is ${f(z(0, 2 * b))}. Half of ${f(`${2 * a} ${PM} ${z(0, 2 * b)}`)} is ${f(`${a} ${PM} ${z(0, b)}`)}.`,
  );
}

function cxSize(rng) {
  let [a, b, c] = rng.pick(TRIPLES);
  if (rng.int(0, 1)) [a, b] = [b, a];
  const p = rng.int(0, 1) ? a : -a;
  const q = rng.int(0, 1) ? b : -b;
  return whole(
    'How large is the absolute value?',
    `|${z(p, q)}|`,
    c,
    [a + b, abs(a - b), c * c],
    `${f(`${ROOT}{${a}^2 + ${b}^2} = ${ROOT}{${c * c}} = ${c}`)}, with no ${f('i')} under the root.`,
  );
}

function cxTurn(rng) {
  const a = nonzero(rng, -9, 9);
  let b = nonzero(rng, -9, 9);
  if (abs(a) === abs(b)) b += b > 0 ? 1 : -1;
  const [way, p, q, by] = rng.pick([
    ['counterclockwise', -b, a, 'i'],
    ['clockwise', b, -a, '-i'],
  ]);
  return complex(
    `This point of the complex plane is turned by 90° ${way} around 0. Where does it land? Write it as a complex number.`,
    z(a, b),
    [p, q],
    [
      [-p, -q],
      [-a, -b],
      [b, a],
    ],
    `The turn is a multiplication by ${f(by)}.`,
  );
}

function zfRemainder(rng) {
  const [a, p, q] = [nonzero(rng, -3, 3), nonzero(rng, -4, 4), nonzero(rng, -6, 6)];
  const r = rng.int(-9, 9);
  const row = [1, p + a, q + (p + a) * a];
  row.push(r + row[2] * a);
  return whole(
    `What's the remainder when you divide this polynomial by ${f(poly([1, -a]))}?`,
    poly([1, p, q, r]),
    row[3],
    [-(a ** 3) + p * a * a - q * a + r, r, row[2]],
    `It's the value at ${f(a)}. The bottom row of the synthetic division is ${row.join(', ')}.`,
  );
}

function zfOthers(rng) {
  const [a, b] = pairOf(rng, -6, 6);
  const known = rng.pick([1, 2, -1, -2, 3, -3].filter((n) => n !== a && n !== b));
  const [s, p] = [a + b, a * b];
  const both = (m, n) => [
    [m, 1],
    [n, 1],
  ];
  return roots(
    poly([1, -s - known, p + s * known, -p * known]),
    both(a, b),
    [both(-a, -b), both(a, -b), both(-a, b), both(known, b)],
    `Divide by ${f(poly([1, -known]))}. That leaves ${f(`${poly([1, -s, p])} = ${bracket(1, -a)}${bracket(1, -b)}`)}.`,
    `One zero of this polynomial is ${f(known)}. What are the other two? Write them like x = 1 or x = 2.`,
  );
}

function zfSign(rng) {
  const low = rng.int(-9, 6);
  const high = low + rng.int(2, 9);
  const [isInside, isClosed] = [rng.int(0, 1) === 1, rng.int(0, 1) === 1];
  const [less, more] = isClosed ? ['\\le', '\\ge'] : ['<', '>'];
  const between = (a, b) => `${a} ${less} x ${less} ${b}`;
  const around = (a, b) => `x ${less} ${a} \\text{ or } x ${more} ${b}`;
  const [show, other] = isInside ? [between, around] : [around, between];
  const plain = show(low, high).replaceAll('\\le', '<=').replaceAll('\\ge', '>=').replaceAll('\\text{ or }', 'or');
  return math(
    'Solve the inequality. Write it like 1 < x < 2 or like x < 1 or x > 2.',
    `${poly([1, -low - high, low * high])} ${isInside ? less : more} 0`,
    show(low, high),
    plain,
    [other(low, high), low + high ? show(-high, -low) : show(low, high + 1), `x ${less} ${high}`, show(low - 1, high)],
    `The zeros are ${f(low)} and ${f(high)}. The parabola opens upward, so it's below the axis between them, and above it on both sides.`,
  );
}

function zfAdd(rng) {
  const [a, b] = pairOf(rng, -6, 6);
  const [p, q] = [rng.int(1, 6), rng.int(1, 6)];
  const both = `${bracket(1, -a)}${bracket(1, -b)}`;
  const show = (m, n) => `\\frac{${poly([m, n])}}{${both}}`;
  const times = (k, zero) => (k === 1 ? poly([1, -zero]) : `${k}${bracket(1, -zero)}`);
  const n = -p * b - q * a;
  return math(
    'Write this as a single fraction.',
    `\\frac{${p}}{${poly([1, -a])}} + \\frac{${q}}{${poly([1, -b])}}`,
    show(p + q, n),
    `(${poly([p + q, n])})/(${both})`,
    [`\\frac{${p + q}}{${both}}`, n ? show(p + q, -n) : show(p + q, p), show(p + q, n + 1), show(p + q, n - 1), show(p + q + 1, n)],
    `The numerators become ${f(times(p, b))} and ${f(times(q, a))}. Together that's ${f(poly([p + q, n]))}.`,
    'simplest',
  );
}

function zfSolve(rng) {
  const [b, d] = pairOf(rng, -6, 6);
  const x = rng.pick(Array.from({ length: 19 }, (_, i) => i - 9).filter((n) => n && n !== b && n !== d));
  const k = rng.int(1, 3);
  const [p, q] = [k * (x - b), k * (x - d)];
  return xIs(
    'Solve for x. Write your answer as x = ...',
    `\\frac{${p}}{${poly([1, -b])}} = \\frac{${q}}{${poly([1, -d])}}`,
    x,
    1,
    [
      [-x, 1],
      [b, 1],
      [d, 1],
    ],
    `Multiply crosswise: ${f(`${p}${bracket(1, -d)} = ${q}${bracket(1, -b)}`)}. That gives ${f(`${p - q}x = ${p * d - q * b}`)}, and ${f(x)} makes no denominator 0.`,
  );
}

function zfLevel(rng) {
  const [a, b, c] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(1, 5)];
  let d = nonzero(rng, -9, 9);
  if (a * d === b * c) d += d + 1 ? 1 : 2;
  const [top, low] = rng.int(0, 1) ? [poly([a, 0, b]), poly([c, d, 0])] : [poly([a, b]), poly([c, d])];
  const near = [
    [c, a],
    [-a, c],
    [b, d],
    [a + c, c],
    [a + 2 * c, c],
    [a + 3 * c, c],
  ];
  return math(
    'Which horizontal asymptote does the graph have? Write it as y = ...',
    `y = \\frac{${top}}{${low}}`,
    `y = ${frac(a, c)}`,
    `y = ${slash(a, c)}`,
    near.map((w) => `y = ${frac(...w)}`),
    `The degrees are the same, so only the leading coefficients count: ${f(a)} over ${f(c)}.`,
  );
}

function zfBreak(rng) {
  const [a, b] = pairOf(rng, -8, 8);
  return xIs(
    'Which vertical asymptote does the graph have? Write it as x = ...',
    `y = \\frac{${poly([1, -a])}}{${poly([1, -a - b, a * b])}}`,
    b,
    1,
    [
      [a, 1],
      [-b, 1],
      [-a, 1],
    ],
    `The denominator is ${f(`${bracket(1, -a)}${bracket(1, -b)}`)}. The factor ${f(poly([1, -a]))} cancels, so there's only a hole at ${f(a)}.`,
  );
}

function zfRoot(rng) {
  const [m, b] = [rng.int(2, 7), nonzero(rng, -5, 6)];
  const x = m + b;
  const other = b + 1 - m;
  const inside = poly([1, m * m - x]);
  return xIs(
    'Solve for x. Write your answer as x = ...',
    `\\sqrt{${inside}} = ${poly([1, -b])}`,
    x,
    1,
    [
      [other, 1],
      [-x, 1],
      [x + m, 1],
    ],
    `Square both sides: ${f(`${inside} = ${bracket(1, -b)}^2`)}. That gives ${f(x)} and ${f(other)}. For ${f(other)}, the right side is ${f(other - b)}, and a root is never negative.`,
  );
}

const isPowerOf = (n, b) => (n % b ? n === 1 : isPowerOf(n / b, b));

function lgValue(rng) {
  const b = rng.pick([2, 3, 4, 5, 10]);
  const n = rng.pick([-3, -2, -1, 2, 3, 4, ...(b === 2 ? [5, 6, 7] : [])]);
  const size = b ** abs(n);
  const inside = n > 0 ? size : `\\frac{1}{${size}}`;
  return whole('What is the value?', `\\log_{${b}} ${inside}`, n, [-n, size / b, b], `Which power of ${f(b)} is it? ${f(`${b}^{${n}} = ${inside}`)}.`);
}

function lgRule(rng) {
  const show = (b, n, [u, sign, v], rule, inside) =>
    whole('What is the value?', `\\log_{${b}} ${u} ${sign} \\log_{${b}} ${v}`, n, [n + 2, b ** n, b], `${rule}: ${f(`${inside} = ${b ** n} = ${b}^{${n}}`)}.`);
  if (rng.int(0, 1)) {
    const [b, n] = [rng.pick([6, 10]), rng.int(2, 3)];
    const all = b ** n;
    const u = rng.pick(range(2, all / 2).filter((d) => all % d === 0 && !isPowerOf(d, b)));
    return show(b, n, [u, '+', all / u], 'A sum of logarithms is the logarithm of the product', `${u} \\cdot ${all / u}`);
  }
  const b = rng.pick([2, 3, 5, 10]);
  const n = rng.int(1, b === 2 ? 5 : 3);
  const v = rng.pick(range(2, 9).filter((d) => !isPowerOf(d, b)));
  const u = b ** n * v;
  return show(b, n, [u, '-', v], 'A difference of logarithms is the logarithm of the quotient', `\\frac{${u}}{${v}}`);
}

const SOLVE_X = 'Solve for x. Write your answer as x = ...';
const wholes = (...values) => values.map((v) => [v, 1]);

function lgUndo(rng) {
  const b = rng.pick([2, 3, 4, 5, 10]);
  const n = rng.int(2, b === 2 ? 6 : 3);
  const c = nonzero(rng, -9, 9);
  const inside = poly([1, c]);
  return xIs(
    SOLVE_X,
    `\\log_{${b}} (${inside}) = ${n}`,
    b ** n - c,
    1,
    wholes(b ** n + c, b * n - c, n ** b - c),
    `Raise ${f(b)} to both sides: ${f(`${inside} = ${b}^{${n}} = ${b ** n}`)}.`,
  );
}

function lgExponent(rng) {
  const b = rng.pick([2, 3, 5, 10]);
  const m = rng.int(1, { 2: 6, 3: 4 }[b] || 3);
  const [a, c] = [rng.int(2, 6), nonzero(rng, -4, 4)];
  const left = `${b}^{${poly([1, c])}}`;
  return xIs(
    SOLVE_X,
    `${a} \\cdot ${left} = ${a * b ** m}`,
    m - c,
    1,
    wholes(m, m + c, c - m),
    `Divide by ${f(a)}: ${f(`${left} = ${b ** m} = ${b}^{${m}}`)}. The exponents are equal.`,
  );
}

function lgTwo(rng) {
  const b = rng.pick([2, 3, 6, 10]);
  const n = { 2: () => rng.int(3, 5), 3: () => 3, 6: () => rng.int(1, 2), 10: () => 2 }[b]();
  const all = b ** n;
  const p = rng.pick(range(1, all - 1).filter((d) => all % d === 0 && d * d < all));
  const q = all / p;
  const other = poly([1, p - q]);
  return xIs(
    SOLVE_X,
    `\\log_{${b}} x + \\log_{${b}} (${other}) = ${n}`,
    q,
    1,
    wholes(-p, p, all),
    `Put them together: ${f(`x(${other}) = ${all}`)}. That gives ${f(q)} and ${f(-p)}, but ${f(-p)} has no logarithm.`,
  );
}

function lgDomain(rng) {
  const [a, x] = [nonzero(rng, -5, 5), nonzero(rng, -9, 9)];
  const [more, less, orMore] = a > 0 ? ['>', '<', '\\ge'] : ['<', '>', '\\le'];
  const turn = a < 0 ? ' Dividing by a negative number turns the sign around.' : '';
  const name = rng.pick(['\\ln', '\\log', '\\log_2']);
  const inside = poly([a, -a * x]);
  return math(
    "What's the domain? Write it like x > 1.",
    `f(x) = ${name} (${inside})`,
    `x ${more} ${x}`,
    `x ${more} ${x}`,
    [`x ${less} ${x}`, `x ${orMore} ${x}`, `x ${more} ${-x}`, `x ${less} ${-x}`],
    `The inside has to be above 0: ${f(`${inside} > 0`)}.${turn}`,
  );
}

function lgLevel(rng) {
  const [b, a, c] = [rng.pick(['2', '3', '5', '0.5', '0.8', 'e']), nonzero(rng, -7, 9), nonzero(rng, -9, 9)];
  const front = { 1: '', '-1': '-' }[a] ?? `${a} \\cdot `;
  return math(
    'Which horizontal asymptote does the graph have? Write it as y = ...',
    `y = ${front}${b}^x ${c < 0 ? '-' : '+'} ${abs(c)}`,
    `y = ${c}`,
    `y = ${c}`,
    [-c, a, a + c, 0, c + 1, c - 1].map((v) => `y = ${v}`),
    `Far out to the ${b[0] === '0' ? 'right' : 'left'}, ${f(`${b}^x`)} gets close to 0, and only ${f(c)} is left.`,
  );
}

function lgSteps(rng) {
  const [time, n] = [rng.pick([3, 4, 5, 6, 8, 10, 12, 20]), rng.int(2, 5)];
  const isGrowth = rng.int(0, 1);
  const start = rng.pick(isGrowth ? [3, 5, 10, 25, 40, 100] : [3, 5, 7, 10, 25]);
  const many = start * 2 ** n;
  const [a, right] = isGrowth ? [start, many] : [many, start];
  const wrong = isGrowth ? [a * 2 * n, many / 2, many * 2, a + 2 ** n] : [right * 2, a / 2, right + n, right * 4];
  return whole(
    `What is the value of this formula for ${f(`t = ${time * n}`)}?`,
    `${a} \\cdot ${isGrowth ? '2' : '0.5'}^{t/${time}}`,
    right,
    wrong,
    `The amount ${isGrowth ? 'doubles' : 'is cut in half'} every ${time} steps of time, and ${f(time * n)} is ${n} times ${time}. So that happens ${n} times.`,
  );
}

const nextTerm = (n) => `${n < 0 ? '-' : '+'} ${abs(n)}`;
const listed = (values) => `${values.join(', ')}, \\dots`;
/** The numbers of a sum, and with `last` dots and the last one after them. */
const added = ([first, ...more], last) => [first, ...more.map(nextTerm), ...(last === undefined ? [] : ['+ \\dots', nextTerm(last)])].join(' ');
const upTo = (n, make) => Array.from({ length: n }, (_, i) => make(i));
const total = (values) => values.reduce((a, b) => a + b, 0);

function sqNext(rng) {
  const kind = rng.int(0, 2);
  const ask = 'Which number comes next?';
  if (kind === 0) {
    const [a, d] = [rng.int(-9, 20), nonzero(rng, -9, 9)];
    const vs = upTo(5, (i) => a + d * i);
    return whole(ask, listed(vs.slice(0, 4)), vs[4], [vs[3] - d, vs[3] + 2 * d, vs[3] + a], `Every step adds ${f(d)}.`);
  }
  if (kind === 1) {
    const [a, r] = [rng.int(1, 6), rng.pick([2, 3, 4, -2, -3])];
    const vs = upTo(5, (i) => a * r ** i);
    return whole(ask, listed(vs.slice(0, 4)), vs[4], [2 * vs[3] - vs[2], -vs[4], vs[3] + r], `Every step multiplies by ${f(r)}.`);
  }
  const [a, c] = [rng.int(1, 3), rng.int(-5, 9)];
  const vs = upTo(5, (i) => a * (i + 1) ** 2 + c);
  const steps = upTo(4, (i) => vs[i + 1] - vs[i]);
  return whole(
    ask,
    listed(vs.slice(0, 4)),
    vs[4],
    [2 * vs[3] - vs[2], vs[4] + 2 * a, vs[3] + 2 * a],
    `The steps are ${steps[0]}, ${steps[1]} and ${steps[2]}. They grow by ${2 * a} each time, so the next one is ${steps[3]}.`,
  );
}

function sqPlace(rng) {
  const [a, d, n] = [rng.int(-9, 20), nonzero(rng, -9, 9), rng.int(11, 60)];
  const right = a + (n - 1) * d;
  return whole(
    `The steps are always the same. Which number is at place ${n}?`,
    listed(upTo(4, (i) => a + d * i)),
    right,
    [right + d, n * d, right - d],
    `From place 1 to place ${n} there are ${n - 1} steps of ${f(d)}: ${f(`${a} ${nextTerm((n - 1) * d)} = ${right}`)}.`,
  );
}

function sqRule(rng) {
  const [a, d] = [rng.int(-9, 20), nonzero(rng, -9, 9)];
  const rule = (...coefs) => poly(coefs, 'n');
  const right = rule(d, a - d);
  return math(
    "The steps are always the same. What's the rule for the place n?",
    listed(upTo(4, (i) => a + d * i)),
    right,
    right,
    [rule(d, a), rule(d, a + d), rule(-d, a + d), rule(d, a - d + 1), rule(d + 1 || 1, a - d)],
    `Every step adds ${f(d)}, and one step back from ${f(a)} is ${f(a - d)}.`,
  );
}

function sqPower(rng) {
  const r = rng.pick([2, 3, 5, 10, -2, -3]);
  const [a, n] = [rng.int(1, 6), rng.int(6, abs(r) === 2 ? 10 : 7)];
  const right = a * r ** (n - 1);
  return whole(
    `The factor is always the same. Which number is at place ${n}?`,
    listed(upTo(4, (i) => a * r ** i)),
    right,
    [right * r, right / r, -right],
    `From place 1 to place ${n} there are ${n - 1} steps: ${f(`${a} \\cdot ${r < 0 ? `(${r})` : r}^{${n - 1}} = ${right}`)}.`,
  );
}

function sqRecursive(rng) {
  const [a, p, q] = [rng.int(1, 9), rng.pick([2, 3, -1, -2]), nonzero(rng, -7, 9)];
  const vs = [a];
  while (vs.length < 5) vs.push(p * vs.at(-1) + q);
  return whole(
    `What is ${f('a_4')}?`,
    `a_1 = ${a}, \\quad a_n = ${p === -1 ? '-' : p}a_{n-1} ${nextTerm(q)}`,
    vs[3],
    [vs[2], vs[4], p * vs[2], -vs[3]],
    `Put each term into the rule again: ${f(vs.slice(0, 4).join(', '))}.`,
  );
}

function sqSigma(rng) {
  const [a, b, n] = [rng.int(1, 5), nonzero(rng, -6, 9), rng.int(3, 6)];
  const p = rng.int(1, 2);
  const vs = upTo(n, (i) => a * (i + 1) ** p + b);
  const sum = total(vs);
  return whole(
    'Work out the sum.',
    `\\sum_{k=1}^{${n}} (${poly(p === 1 ? [a, b] : [a, 0, b], 'k')})`,
    sum,
    [sum - vs.at(-1), sum - n * b + b, vs.at(-1)],
    `Put in 1 to ${n} for ${f('k')} and add: ${f(added(vs))}.`,
  );
}

function sqEnds(rng) {
  const [a, d, n] = [rng.int(1, 12), rng.int(1, 7), rng.int(10, 40)];
  const last = a + (n - 1) * d;
  const right = (n * (a + last)) / 2;
  return whole(
    'Work out the sum.',
    added([a, a + d, a + 2 * d], last),
    right,
    [right - last, right * 2, div((n - 1) * (a + last), 2)],
    `There are ${n} terms, and the first and the last make ${a + last}: ${f(`\\frac{${n}}{2} \\cdot ${a + last} = ${right}`)}.`,
  );
}

function sqFactor(rng) {
  const [a, r] = [rng.int(1, 6), rng.pick([2, 3])];
  const n = r === 2 ? rng.int(6, 9) : rng.int(5, 7);
  const last = a * r ** (n - 1);
  const right = (a * (r ** n - 1)) / (r - 1);
  return whole(
    'Work out the sum.',
    added([a, a * r, a * r * r], last),
    right,
    [right - last, a * r ** n, right + last * r],
    `The factor is ${r}, and there are ${n} terms: ${f(`${a} \\cdot \\frac{${r}^{${n}} - 1}{${r} - 1} = ${right}`)}.`,
  );
}

// prettier-ignore
const SHRINKING = [[1, 2], [1, 3], [2, 3], [1, 4], [3, 4], [2, 5], [1, 10], [-1, 2], [-1, 3]];

function sqEndless(rng) {
  const [p, q] = rng.pick(SHRINKING);
  const m = rng.int(1, 9);
  const a = (q - p) * m;
  return whole(
    'Work out the sum without end.',
    `\\sum_{k=0}^{\\infty} ${a} \\cdot \\left(${p < 0 ? '-' : ''}\\frac{${abs(p)}}{${q}}\\right)^k`,
    q * m,
    [a, a * q, a + q],
    `The first term is ${a}, and the factor lies between -1 and 1. So divide: ${f(`${a} \\div \\frac{${q - p}}{${q}} = ${q * m}`)}.`,
  );
}

const choose = (n, k) => (k ? (choose(n - 1, k - 1) * n) / k : 1);

function sqChoose(rng) {
  const n = rng.int(5, 10);
  const k = rng.int(2, n - 2);
  return whole(
    'What is the value?',
    `\\binom{${n}}{${k}}`,
    choose(n, k),
    [n * k, choose(n - 1, k), choose(n, k - 1), choose(n + 1, k)],
    `It's the number at place ${k} in row ${n} of Pascal's triangle, when both counts start at 0. So many ways are there to choose ${k} of ${n}.`,
  );
}

/** The sizes that a sine can have at the reference angles 0, 30, 45, 60 and 90 degrees, as TeX and as plain text. */
const SINES = [
  ['0', '0'],
  ['\\frac{1}{2}', '1/2'],
  ['\\frac{\\sqrt{2}}{2}', 'sqrt(2)/2'],
  ['\\frac{\\sqrt{3}}{2}', 'sqrt(3)/2'],
  ['1', '1'],
];
const TANGENTS = [
  ['0', '0'],
  ['\\frac{\\sqrt{3}}{3}', 'sqrt(3)/3'],
  ['1', '1'],
  ['\\sqrt{3}', 'sqrt(3)'],
];
const REFERENCES = [0, 30, 45, 60, 90];
const SLANTED = [30, 45, 60, 120, 135, 150, 210, 225, 240, 300, 315, 330];
const THETA = '\\theta';
const ENDS = ['right end', 'top', 'left end', 'bottom'];
const QUADRANTS = ['first', 'second', 'third', 'fourth'];

const referenceOf = (d) => Math.min(mod(d, 180), 180 - mod(d, 180));
const signed = (size, minus) => (minus && size[0] !== '0' ? size.map((s) => `-${s}`) : size);
const sineAt = (d) => signed(SINES[REFERENCES.indexOf(referenceOf(d))], mod(d, 360) > 180);

/** A fraction of pi in lowest terms, as TeX. */
function ofPi(numerator, denominator) {
  const [n, below] = lowest(numerator, denominator);
  if (!n) return '0';
  const top = abs(n) === 1 ? PI : `${abs(n)}${PI}`;
  return (n < 0 ? '-' : '') + (below === 1 ? top : `\\frac{${top}}{${below}}`);
}

function typedPi(top, bottom) {
  const [n, below] = lowest(top, bottom);
  return `${n < 0 ? '-' : ''}${abs(n) === 1 ? '' : abs(n)}pi${below === 1 ? '' : `/${below}`}`;
}

/** An angle in degrees in radians, such as 5 pi over 6. */
const inRadians = (d) => ofPi(d, 180);
const typedRadians = (d) => typedPi(d, 180);

/** The sine of an angle, say, with the angle in degrees or in radians. */
function ofAngle(rng, name, d) {
  const angle = rng.int(0, 1) ? inRadians(d) : `${d}^\\circ`;
  return d < 0 ? `\\${name}(${angle})` : `\\${name} ${angle}`;
}

/** The numbers k/below of half turns, in lowest terms, that make less than a full turn. */
const partsOfTurn = (below) => Array.from({ length: 2 * below - 1 }, (_, k) => k + 1).filter((k) => gcd(k, below) === 1);

function ucValue(rng) {
  const d = rng.pick([0, 90, 180, 270, ...SLANTED, ...SLANTED]);
  const name = rng.pick(['sin', 'cos']);
  const turn = rng.pick([-360, 0, 0, 360]);
  const both = [sineAt(d), sineAt(d + 90)];
  const [right, other] = name === 'sin' ? both : both.reverse();
  let why = turn ? `The angle ends at ${d}°. ` : '';
  if (d % 90 === 0) why += `The point is at the ${ENDS[d / 90]} of the unit circle.`;
  else {
    const where = name === 'sin' ? `${d > 180 ? 'below' : 'above'} the x-axis` : `${d > 90 && d < 270 ? 'left' : 'right'} of the y-axis`;
    why += `The reference angle is ${referenceOf(d)}°, and the point is ${where}.`;
  }
  const turned = [right, other].map((v) => (v[0][0] === '-' ? v[0].slice(1) : signed(v, true)[0]));
  const tex = ofAngle(rng, name, d + turn);
  return { ...math('What is the exact value?', tex, ...right, [turned[0], other[0], turned[1]], why, 'simplest'), more: SINES.map(([s]) => f(s)) };
}

function ucTangent(rng) {
  const d = rng.pick([180, ...SLANTED]);
  const size = TANGENTS[REFERENCES.indexOf(referenceOf(d))];
  const minus = d % 180 > 90;
  const near = [signed(size, !minus)[0], ...TANGENTS.map((t) => signed(t, minus)[0])];
  const quadrant = QUADRANTS[Math.floor(d / 90)];
  const why =
    d === 180
      ? 'The line from the center to the point is level.'
      : `The reference angle is ${referenceOf(d)}°. In the ${quadrant} quadrant, sine and cosine have ${minus ? 'different signs' : 'the same sign'}.`;
  return math('What is the exact value?', ofAngle(rng, 'tan', d), ...signed(size, minus), near, why, 'simplest');
}

function ucRadians(rng) {
  const d = 15 * rng.int(1, 24) * rng.pick([1, 1, -1]);
  return math(
    'How large is this angle in radians? Give the exact value.',
    `${d}^\\circ`,
    inRadians(d),
    typedRadians(d),
    [2 * d, -d, d + 15, d - 30].map(inRadians),
    `Half a turn, 180°, is ${f(PI)}. So multiply by ${f(PI)} and divide by 180: ${f(`\\frac{${d}}{180} = ${frac(...lowest(d, 180))}`)}.`,
    'simplest',
  );
}

function ucDegrees(rng) {
  const d = 15 * rng.int(1, 24) * rng.pick([1, 1, -1]);
  const [n, below] = lowest(d, 180);
  return degrees(
    `How large is the angle ${f(inRadians(d))}?`,
    d,
    [2 * d, -d, d + 30],
    `Put 180° in the place of ${f(PI)}: ${f(`${over(180 * n, below)} = ${d}`)}.`,
  );
}

function ucCoterminal(rng) {
  const [d, turns] = [5 * rng.int(1, 71), rng.pick([-3, -2, -1, 1, 2, 3])];
  const many = `${abs(turns)} full turn${abs(turns) > 1 ? 's' : ''}`;
  return degrees(
    `Which angle between 0° and 360° ends at the same place as ${d + 360 * turns}°?`,
    d,
    [360 - d, (d + 180) % 360, (d + 90) % 360],
    `${turns > 0 ? 'Take away' : 'Add'} ${many}, so ${360 * abs(turns)}°.`,
  );
}

function ucReference(rng) {
  const [quarter, size] = [rng.int(1, 3), rng.int(5, 85)];
  const d = [180 - size, 180 + size, 360 - size][quarter - 1];
  const way = [`180 - ${d}`, `${d} - 180`, `360 - ${d}`][quarter - 1];
  return degrees(
    `What is the reference angle of ${d}°?`,
    size,
    [90 - size, 180 - size, quarter === 2 ? 360 - d : d - 90],
    `The angle ends in the ${QUADRANTS[quarter]} quadrant, and you measure to the x-axis: ${f(`${way} = ${size}`)}.`,
  );
}

function ucArc(rng) {
  const below = rng.pick([2, 3, 4, 6]);
  const top = rng.pick(partsOfTurn(below));
  const times = rng.int(1, 5);
  const [r, arc] = [below * times, top * times];
  const angle = inRadians((180 * top) / below);
  return math(
    'How long is an arc with this radius and this angle? Give the exact value.',
    `r = ${r}, \\quad ${THETA} = ${angle}`,
    inRadians(180 * arc),
    `${arc}pi`,
    [360 * arc, 90 * arc, 180 * (arc + r), 180 * arc + 180].map(inRadians),
    `The arc is the radius times the angle: ${f(`${r} ${DOT} ${angle}`)}.`,
  );
}

function ucSector(rng) {
  // prettier-ignore
  const [r, below] = rng.pick([[4, 4], [6, 3], [6, 6], [8, 4], [12, 3], [12, 4], [12, 6]]);
  const top = rng.pick(partsOfTurn(below));
  const area = (r * r * top) / (2 * below);
  const angle = inRadians((180 * top) / below);
  return math(
    'How large is the area of a sector with this radius and this angle? Give the exact value.',
    `r = ${r}, \\quad ${THETA} = ${angle}`,
    inRadians(180 * area),
    `${area}pi`,
    [360 * area, 90 * area, 180 * (area + r), 180 * area + 180].map(inRadians),
    f(`\\frac{1}{2} ${DOT} ${r}^2 ${DOT} ${angle}`),
  );
}

function ucOther(rng) {
  const legs = rng.pick(TRIPLES);
  const [quarter, givenSine] = [rng.int(0, 3), rng.int(0, 1) === 1];
  const c = legs[2];
  const [p, q] = rng.int(0, 1) ? [legs[1], legs[0]] : legs;
  const [below, left] = [quarter >= 2, quarter === 1 || quarter === 2];
  const [given, asked] = givenSine ? ['sin', 'cos'] : ['cos', 'sin'];
  const a = (givenSine ? below : left) ? -p : p;
  const b = (givenSine ? left : below) ? -q : q;
  const side = givenSine ? `${left ? 'left of' : 'right of'} the y-axis` : `${below ? 'below' : 'above'} the x-axis`;
  return math(
    `The angle ends in the ${QUADRANTS[quarter]} quadrant. What is ${f(`\\${asked} ${THETA}`)}?`,
    `\\${given} ${THETA} = ${frac(a, c)}`,
    frac(b, c),
    slash(b, c),
    [frac(-b, c), frac(a, c), frac(-a, c), frac(c, b)],
    `${f(`${ROOT}{${c}^2 - ${p}^2} = ${q}`)}, and the point is ${side}.`,
  );
}

function ucBack(rng) {
  const sine = rng.int(0, 1) === 1;
  const d = rng.pick(sine ? [120, 135, 150, 210, 225, 240] : [30, 45, 60, 120, 135, 150]);
  const [low, high] = sine ? [90, 270] : [0, 180];
  const [value] = sineAt(sine ? d : d + 90);
  const where = sine ? `${d < 180 ? 'above' : 'below'} the x-axis` : `${d < 90 ? 'right' : 'left'} of the y-axis`;
  return degrees(
    `Which angle between ${low}° and ${high}° has the ${sine ? 'sine' : 'cosine'} ${f(value)}?`,
    d,
    [sine ? 360 - d : 180 - d, ...[120, 135, 150, 30, 45, 60].filter((a) => a !== d)],
    `The size belongs to the reference angle ${referenceOf(d)}°, and the point is ${where}.`,
  );
}

/** A question whose answer is a fraction of pi. */
function piAnswer(ask, tex, [n, d], wrong, why) {
  const near = [...wrong, [2 * n, d], [n, 2 * d], [n + d, d], [3 * n, d]];
  return math(
    ask,
    tex,
    ofPi(n, d),
    typedPi(n, d),
    near.map((w) => ofPi(...w)),
    why,
  );
}

function plusEnd(k) {
  if (!k) return '';
  return k > 0 ? ` + ${k}` : ` - ${-k}`;
}

const waveName = (rng) => rng.pick(['sin', 'cos']);

function wvHeight(rng) {
  const [a, k, b] = [rng.int(2, 9), nonzero(rng, -9, 9), rng.int(2, 6)];
  const [minus, asked] = [rng.int(0, 2) === 0, rng.int(0, 2)];
  const values = [a, k + a, k - a];
  const word = ['amplitude', 'highest value', 'lowest value'][asked];
  const why = [
    `It's the size of the number in front, ${a}.`,
    `The midline is at ${k}, and the wave goes ${a} up from it.`,
    `The midline is at ${k}, and the wave goes ${a} down from it.`,
  ][asked];
  const near = [...values, k, -a, 2 * a].filter((v) => v !== values[asked]);
  return whole(`What's the ${word} of this function?`, `y = ${minus ? '-' : ''}${a}\\${waveName(rng)} ${b}x${plusEnd(k)}`, values[asked], near, why);
}

function wvMiddle(rng) {
  const [a, k] = [rng.int(2, 12), nonzero(rng, -12, 12)];
  const [low, high, tall] = [k - a, k + a, rng.int(0, 1) === 1];
  const right = tall ? a : k;
  const top = `${high} ${tall ? '-' : '+'} ${low < 0 ? `(${low})` : low}`;
  return whole(
    `A wave has these heights. What's its ${tall ? 'amplitude?' : 'midline? Give its height.'}`,
    `${low} \\le y \\le ${high}`,
    right,
    tall ? [2 * a, k, high] : [2 * k, a, high],
    `${tall ? 'Half of the difference' : 'The average'}: ${f(`\\frac{${top}}{2} = ${right}`)}.`,
  );
}

function wvPeriod(rng) {
  const [kindOf, a, m, name] = [rng.int(0, 2), rng.int(2, 9), rng.int(2, 12), waveName(rng)];
  const ask = "What's the period of this function? Give the exact value.";
  const start = `y = ${a}\\${name}`;
  if (kindOf === 0) {
    const why = `Divide a full turn by the factor inside: ${f(`2${PI} \\div ${m}`)}.`;
    return piAnswer(
      ask,
      `${start} ${m}x`,
      [2, m],
      [
        [1, m],
        [2 * m, 1],
        [4, m],
      ],
      why,
    );
  }
  if (kindOf === 1) {
    const why = `Dividing by ${f(frac(1, m))} is the same as multiplying by ${m}: ${f(`2${PI} ${DOT} ${m}`)}.`;
    return piAnswer(
      ask,
      `${start} \\frac{x}{${m}}`,
      [2 * m, 1],
      [
        [2, m],
        [m, 1],
        [4 * m, 1],
      ],
      why,
    );
  }
  const why = `The ${f(PI)} cancels: ${f(`2${PI} \\div \\frac{${PI}}{${m}} = ${2 * m}`)}.`;
  return whole(ask, `${start} \\frac{${PI} x}{${m}}`, 2 * m, [m, 4 * m, 2 * m + 2], why);
}

function wvFactor(rng) {
  const [p, name] = [rng.int(3, 24), waveName(rng)];
  const ask = `A wave ${f(`y = \\${name}(bx)`)} has this period. What's the positive ${f('b')}? Give the exact value.`;
  const why = `The period times ${f('b')} is a full turn: `;
  if (rng.int(0, 1))
    return piAnswer(
      ask,
      String(p),
      [2, p],
      [
        [1, p],
        [p, 2],
        [2 * p, 1],
      ],
      `${why}${f(`\\frac{2${PI}}{${p}}`)}.`,
    );
  const m = Math.floor(p / 2) + 1;
  return whole(ask, ofPi(1, m), 2 * m, [m, 4 * m, m + 2], `${why}${f(`2${PI} \\div ${ofPi(1, m)} = ${2 * m}`)}.`);
}

function wvShift(rng) {
  const [b, h, right, name] = [rng.int(2, 6), rng.int(1, 9), rng.int(0, 1) === 1, waveName(rng)];
  const sign = right ? '-' : '+';
  return whole(
    `How far to the ${right ? 'right' : 'left'} is this wave moved, compared with ${f(`y = \\${name} ${b}x`)}?`,
    `y = \\${name}(${b}x ${sign} ${b * h})`,
    h,
    [b * h, b, 2 * h, h + b],
    `Take the ${b} out: ${f(`${b}x ${sign} ${b * h} = ${b}(x ${sign} ${h})`)}.`,
  );
}

function wvTangent(rng) {
  const [b, line] = [rng.int(2, 12), rng.int(0, 1) === 1];
  const tex = `y = \\tan ${b}x`;
  if (line) {
    const why = `There, the inside is ${f(ofPi(1, 2))}: ${f(`${b}x = ${ofPi(1, 2)}`)}.`;
    return piAnswer(
      `At which ${f('x')} is the first asymptote to the right of 0?`,
      tex,
      [1, 2 * b],
      [
        [1, b],
        [2, b],
        [b, 2],
      ],
      why,
    );
  }
  const why = `The tangent repeats after half a turn, so divide ${f(PI)} by ${b}.`;
  return piAnswer(
    "What's the period of this function? Give the exact value.",
    tex,
    [1, b],
    [
      [2, b],
      [b, 1],
      [1, 2 * b],
    ],
    why,
  );
}

function wvValue(rng) {
  const [m, a, k, sixth] = [rng.pick([3, 6, 12]), 2 * rng.int(1, 9), rng.int(10, 30), rng.int(1, 5)];
  const c = [2, 1, -1, -2, -1, 1][sixth];
  const [t, swing] = [(sixth * m) / 3, (a * c) / 2];
  const size = frac(c, 2);
  return whole(
    'How large is y at this time?',
    `y = ${a}\\cos \\frac{${PI} t}{${m}} + ${k}, \\quad t = ${t}`,
    k + swing,
    [k - swing, k, k + a, k - a].filter((v) => v !== k + swing),
    `The cosine of ${f(ofPi(sixth, 3))} is ${f(size)}, so it's ${f(`${a} ${DOT} ${c > 0 ? size : `(${size})`} + ${k}`)}.`,
  );
}

function wvRead(rng) {
  const [half, h, a, k] = [rng.int(2, 9), rng.int(1, 6), rng.int(2, 6), nonzero(rng, -6, 6)];
  const formula = (size, below, start) => `y = ${size}\\cos\\left(${ofPi(1, below)}(x - ${start})\\right)${plusEnd(k)}`;
  return math(
    'A wave has a highest place and then the next lowest place at these points. Which formula fits? Use a cosine.',
    `(${h}, ${k + a}), \\quad (${h + half}, ${k - a})`,
    formula(a, half, h),
    `y = ${a}*cos(pi/${half}*(x - ${h}))${plusEnd(k)}`,
    [formula(a, 2 * half, h), formula(a, half, h + half), formula(2 * a, half, h)],
    `From top to bottom is half a period, so the period is ${2 * half} and ${f(`b = ${ofPi(1, half)}`)}. The midline is at ${k}, and the amplitude is ${a}.`,
  );
}

function wvSum(rng) {
  const [a, step] = [rng.int(2, 9), rng.int(1, 6)];
  const b = a + step;
  const both = gcd(a, b);
  const why = `Into ${f(ofPi(2, both))} fit ${a / both} of the first wave and ${b / both} of the second one, and no shorter stretch holds whole waves of both.`;
  const tex = `y = \\sin ${a}x + \\${waveName(rng)} ${b}x`;
  return piAnswer(
    "What's the period of this sum? Give the exact value.",
    tex,
    [2, both],
    [
      [2, a],
      [2, b],
      [2, a + b],
      [1, both],
    ],
    why,
  );
}

function wvTone(rng) {
  const hertz = 10 * rng.int(5, 90);
  const why = `One wave is ${f(`2${PI}`)}, so divide ${f(`${2 * hertz}${PI}`)} by ${f(`2${PI}`)}.`;
  const tex = `y = \\sin(${2 * hertz}${PI} t)`;
  return whole('Which frequency does this tone have, in Hz? The time is in seconds.', tex, hertz, [2 * hertz, 4 * hertz, hertz / 2], why);
}

const inFront = (k) => (k === 1 ? '' : String(k));

/** `3sin(2x)` as TeX and as somebody types it. */
const waveTex = (k, name, inside) => [`${inFront(k)}\\${name} ${inside}`, `${inFront(k)}${name}(${inside})`];

function idShorten(rng) {
  const [k, n, which] = [rng.int(2, 9), rng.int(1, 5), rng.int(0, 6)];
  const x = `${inFront(n)}x`;
  const [s, c, t] = ['sin', 'cos', 'tan'].map((name) => waveTex(k, name, x));
  const one = [String(k), String(k)];
  const [ss, cc] = ['sin', 'cos'].map((name) => [`${k}\\${name}^2 ${x}`, `${k}${name}(${x})^2`]);
  const [tex, right, near, why] = [
    () => [`${t[0]} \\cos ${x}`, s, [c, t, one], `${f(`\\tan ${x}`)} is the sine divided by the cosine, and the cosine cancels.`],
    () => [`\\frac{${k} - ${cc[0]}}{\\sin ${x}}`, s, [c, ss, one], `By Pythagoras, ${f(`${k} - ${cc[0]} = ${ss[0]}`)}.`],
    () => [`\\frac{${s[0]}}{\\tan ${x}}`, c, [s, t, one], 'Dividing by the tangent is multiplying by the cosine over the sine.'],
    () => [`${s[0]} \\cot ${x}`, c, [s, t, one], 'The cotangent is the cosine divided by the sine, and the sine cancels.'],
    () => {
      const why2 = `Pythagoras, divided by the square of the cosine, says ${f(`\\tan^2 ${x} + 1 = \\sec^2 ${x}`)}.`;
      return [`${k}\\sec^2 ${x} - ${k}\\tan^2 ${x}`, one, [s, ss, cc], why2];
    },
    () => [`${k} - ${ss[0]}`, cc, [c, ss, one], `Factor out ${k}. By Pythagoras, ${f(`1 - \\sin^2 ${x} = \\cos^2 ${x}`)}.`],
    () => [`${ss[0]} + ${cc[0]}`, one, [s, ss, [String(2 * k)]], `Factor out ${k}. Pythagoras makes a 1 of the rest.`],
  ][which]();
  const wrong = near.map(([w]) => w);
  return math('Simplify this as far as you can.', tex, ...right, wrong, why, 'simplest');
}

const OTHER = { sin: 'cos', cos: 'sin' };

/** `sin a cos b + cos a sin b` for the names sin and cos. */
const twoProducts = (first, second, a, b, sign) => `\\${first} ${a} \\${second} ${b} ${sign} \\${OTHER[first]} ${a} \\${OTHER[second]} ${b}`;

function idValue(rng) {
  const [d, sine, plus] = [rng.pick([30, 45, 60, 90, 120, 135, 150]), rng.int(0, 1) === 1, rng.int(0, 1) === 1];
  const b = rng.int(3, 28);
  const a = plus ? d - b : d + b;
  const name = sine ? 'sin' : 'cos';
  const sign = plus === sine ? '+' : '-';
  const [right, other] = sine ? [sineAt(d), sineAt(d + 90)] : [sineAt(d + 90), sineAt(d)];
  const turned = [right, other].map((v) => (v[0].startsWith('-') ? v[0].slice(1) : signed(v, true)[0]));
  const why = `That's ${f(`\\${name}(${a}^\\circ ${plus ? '+' : '-'} ${b}^\\circ) = \\${name} ${d}^\\circ`)}, taken apart.`;
  const tex = twoProducts(name, 'cos', `${a}^\\circ`, `${b}^\\circ`, sign);
  const made = math("What is the exact value? You don't need a calculator.", tex, ...right, [other[0], ...turned], why, 'simplest');
  return { ...made, more: SINES.map(([s]) => f(s)) };
}

function idJoin(rng) {
  const [a, b, sine, plus] = [rng.int(4, 9), rng.int(2, 3), rng.int(0, 1) === 1, rng.int(0, 1) === 1];
  const name = sine ? 'sin' : 'cos';
  const [x, wrong] = (plus ? [a + b, a - b] : [a - b, a + b]).map((n) => `${inFront(n)}x`);
  const near = [
    [name, wrong],
    [OTHER[name], x],
    [OTHER[name], wrong],
  ].map(([one, inside]) => waveTex(1, one, inside)[0]);
  const why = `It's the pattern of ${f(`\\${name}(a ${plus ? '+' : '-'} b)`)}.`;
  const tex = twoProducts(name, 'cos', `${a}x`, `${b}x`, plus === sine ? '+' : '-');
  return math('Write this as one function.', tex, ...waveTex(1, name, x), near, why, 'joined');
}

function idDouble(rng) {
  const under = rng.int(3, 9);
  const [over1, sine] = [rng.int(1, under - 1), rng.int(0, 1) === 1];
  const [a, c] = lowest(over1, under);
  const top = sine ? c * c - 2 * a * a : 2 * a * a - c * c;
  const rule = sine ? `1 - 2\\sin^2 ${THETA}` : `2\\cos^2 ${THETA} - 1`;
  const near = [
    [-top, c * c],
    [2 * a, c],
    [c * c - a * a, c * c],
  ];
  const why = `${f(`\\cos 2${THETA} = ${rule}`)}, and that's ${f(frac(top, c * c))}.`;
  return fractionOf(`What is ${f(`\\cos 2${THETA}`)}?`, `\\${sine ? 'sin' : 'cos'} ${THETA} = ${frac(a, c)}`, top, c * c, near, why);
}

function idDoubleSine(rng) {
  let [[a, b, c], quarter] = [rng.pick(TRIPLES), rng.int(0, 3)];
  if (rng.int(0, 1)) [a, b] = [b, a];
  if (quarter >= 2) a = -a;
  if (quarter === 1 || quarter === 2) b = -b;
  const near = [
    [-2 * a * b, c * c],
    [2 * a, c],
    [a * b, c * c],
  ];
  const why = `There, ${f(`\\cos ${THETA} = ${frac(b, c)}`)}, and ${f(`\\sin 2${THETA} = 2\\sin ${THETA} \\cos ${THETA}`)}.`;
  const ask = `The angle ends in the ${QUADRANTS[quarter]} quadrant. What is ${f(`\\sin 2${THETA}`)}?`;
  return fractionOf(ask, `\\sin ${THETA} = ${frac(a, c)}`, 2 * a * b, c * c, near, why);
}

function idOne(rng) {
  const [k, n, sine] = [rng.int(1, 6), rng.int(1, 6), rng.int(0, 1) === 1];
  const [x, twice] = [`${inFront(n)}x`, `${2 * n}x`];
  const name = sine ? 'sin' : 'cos';
  const tex = sine ? `${2 * k}\\sin ${x} \\cos ${x}` : `${inFront(k)}\\cos^2 ${x} - ${inFront(k)}\\sin^2 ${x}`;
  const rule = sine ? '2\\sin a \\cos a = \\sin 2a' : '\\cos^2 a - \\sin^2 a = \\cos 2a';
  const near = [waveTex(2 * k, name, x), waveTex(2 * k, name, twice), waveTex(k, OTHER[name], twice)].map(([w]) => w);
  return math('Write this as one function.', tex, ...waveTex(k, name, twice), near, `${f(rule)}, and the angle doubles.`, 'joined');
}

function idSquare(rng) {
  const [k, n, name] = [rng.int(1, 6), rng.int(1, 6), waveName(rng)];
  const [x, twice, front] = [`${inFront(n)}x`, `${2 * n}x`, inFront(k)];
  const [sign, other] = name === 'sin' ? ['-', '+'] : ['+', '-'];
  const near = [`${k} ${other} ${front}\\cos ${twice}`, `${k} ${sign} ${front}\\cos ${x}`, `${k} ${sign} ${front}\\sin ${twice}`];
  const why = `${f(`2\\${name}^2 a = 1 ${sign} \\cos 2a`)}, and the angle doubles.`;
  const right = [`${k} ${sign} ${front}\\cos ${twice}`, `${k} ${sign} ${front}cos(${twice})`];
  return math('Write this without a square.', `${2 * k}\\${name}^2 ${x}`, ...right, near, why, 'split');
}

function idProduct(rng) {
  const [a, b, which] = [rng.int(4, 9), rng.int(1, 3), rng.int(0, 2)];
  const [y, low, high] = [`${inFront(b)}x`, `${inFront(a - b)}x`, `${a + b}x`];
  const [first, second, name, sign] = [
    ['sin', 'cos', 'sin', '+'],
    ['cos', 'cos', 'cos', '+'],
    ['sin', 'sin', 'cos', '-'],
  ][which];
  const total = (one, mark, left, right) => `\\${one} ${left} ${mark} \\${one} ${right}`;
  const near = [total(OTHER[name], sign, low, high), total(name, sign === '+' ? '-' : '+', low, high), total(name, sign, y, `${a}x`)];
  const why = `Its two waves have the difference and the sum of the angles, ${f(low)} and ${f(high)}.`;
  const right = [total(name, sign, low, high), `${name}(${low}) ${sign} ${name}(${high})`];
  return math('Write this product as a sum or a difference.', `2\\${first} ${a}x \\${second} ${y}`, ...right, near, why, 'split');
}

const TANGENT_PAIRS = [[2, 3], [2, 5], [3, 4], [3, 5], [4, 2], [4, 5], [5, 2], [5, 3], [6, 2], [6, 5], [7, 2], [7, 3]]; // prettier-ignore

function idTangent(rng) {
  const plus = rng.int(0, 1) === 1;
  const [a, b] = rng.pick(TANGENT_PAIRS);
  const [top, below] = plus ? [a + b, 1 - a * b] : [a - b, 1 + a * b];
  const [sign, turned] = plus ? ['+', '-'] : ['-', '+'];
  const near = [
    [top, 1],
    [-top, below],
    [top, 2 - below],
  ];
  const why = f(`\\frac{${a} ${sign} ${b}}{1 ${turned} ${a} ${DOT} ${b}}`);
  return fractionOf(`What is ${f(`\\tan(a ${sign} b)`)}?`, `\\tan a = ${a}, \\quad \\tan b = ${b}`, top, below, near, why);
}

function idHeight(rng) {
  let [[a, b, c], k, asked] = [rng.pick(TRIPLES), nonzero(rng, -9, 9), rng.int(0, 2)];
  if (rng.int(0, 1)) [a, b] = [b, a];
  const values = [c, k + c, k - c];
  const word = ['amplitude', 'highest value', 'lowest value'][asked];
  const sign = rng.pick(['+', '-']);
  const near = [[a + b, k + a + b, k - a - b][asked], ...[...values, k].filter((v) => v !== values[asked])];
  const why = `The two make one wave with the amplitude ${f(`${ROOT}{${a}^2 + ${b}^2} = ${c}`)}${asked ? `, around the height ${k}` : ''}.`;
  return whole(`What's the ${word} of this function?`, `y = ${a}\\sin x ${sign} ${b}\\cos x${plusEnd(k)}`, values[asked], near, why);
}

function idBeats(rng) {
  const [low, step] = [rng.int(110, 880), rng.int(2, 12)];
  const why = `The number of beats is the difference: ${f(`${low + step} - ${low} = ${step}`)}.`;
  const ask = 'Two tones with these frequencies sound together. How many beats do you hear per second?';
  return whole(ask, `${low} \\text{ Hz}, \\quad ${low + step} \\text{ Hz}`, step, [2 * step, 2 * low + step, step + 2], why);
}

const TURN = '0 \\le x < 2\\pi';
const OR = ' \\text{ or } ';
const FOUND_BY = {
  sin: 'Equal heights are at an angle and at half a turn minus the angle.',
  cos: 'Equal cosines are at an angle and at the same angle with a minus.',
  tan: 'The tangent has the same value half a turn later.',
};
const LONG_NAME = { sin: 'sine', cos: 'cosine', tan: 'tangent' };
const THREE = ['sin', 'cos', 'tan'];

/** The sine, cosine or tangent of an angle in degrees, as TeX and as somebody types it. */
function sizeAt(name, d) {
  if (name === 'tan') return signed(TANGENTS[REFERENCES.indexOf(referenceOf(d))], mod(d, 180) > 90);
  return sineAt(name === 'sin' ? d : d + 90);
}

const inOrder = (found) => [...new Set(found)].sort((a, b) => a - b);

/** The angles in one turn, in degrees, with the same value as this one. */
const bothAt = (name, d) => inOrder([d, { sin: 180 - d, cos: -d, tan: d + 180 }[name]].map((a) => mod(a, 360)));

const angleAt = (d) => (d ? [inRadians(d), typedRadians(d)] : ['0', '0']);

/** `x = pi/6 or x = 5pi/6`, from angles in degrees. */
function anglesAsX(found) {
  const rows = inOrder(found).map(angleAt);
  return [rows.map(([tex]) => `x = ${tex}`).join(OR), rows.map(([, line]) => `x = ${line}`).join(' or ')];
}

function inOneTurn(tex, found, wrong, why) {
  const ask = `Solve this equation for ${f(TURN)}. Give all solutions, as x = ... or x = ...`;
  const right = anglesAsX(found);
  const near = wrong.map((w) => anglesAsX(w)[0]).filter((w) => w !== right[0]);
  return math(ask, tex, ...right, near, why);
}

/** Wrong answers: half of the solutions, the pairs that belong to another function, and all of them turned. */
function otherPairs(name, found) {
  const first = found[0] || 180;
  const pairs = [
    { sin: 'cos', cos: 'tan', tan: 'sin' },
    { sin: 'tan', cos: 'sin', tan: 'cos' },
  ].map((next) => bothAt(next[name], first));
  return [...pairs, found.slice(0, 1), found.map((d) => (d + 180) % 360), found.map((d) => (d + 90) % 360)];
}

function teInverse(rng) {
  const name = rng.pick(THREE);
  const d = rng.pick({ sin: [-90, -60, -45, -30, 30, 45, 60, 90], cos: [30, 45, 60, 90, 120, 135, 150, 180], tan: [-60, -45, -30, 30, 45, 60] }[name]);
  const [low, high] = (name === 'cos' ? [0, 180] : [-90, 90]).map((e) => f(angleAt(e)[0]));
  const why = `It's the angle ${name === 'tan' ? 'between' : 'from'} ${low} ${name === 'tan' ? 'and' : 'to'} ${high} with this value.`;
  const near = [-d, 180 - d, 90 - d, d + 180, d + 90].filter((w) => w !== d).map((w) => angleAt(w)[0]);
  return math('What is the exact value in radians?', `\\${name}^{-1}\\left(${sizeAt(name, d)[0]}\\right)`, ...angleAt(d), near, why, 'simplest');
}

function teBack(rng) {
  const name = rng.pick(THREE);
  const d = 5 * rng.int(...{ sin: [20, 53], cos: [37, 71], tan: [19, 53] }[name]);
  const right = { sin: 180 - d, cos: 360 - d, tan: d - 180 }[name];
  const ends = name === 'cos' ? '0° to 180°' : '-90° to 90°';
  const near = [d, -right, d - 90, 90 - right, 360 - d].filter((w) => w !== right);
  const why = `The answer has to be in the range from ${ends}, and ${right}° has the same ${LONG_NAME[name]} as ${d}°.`;
  return degrees(`What is ${f(`\\${name}^{-1}(\\${name} ${d}^\\circ)`)}?`, right, near, why);
}

function teTriangle(rng) {
  let [[a, b, c], given, step] = [rng.pick(TRIPLES), rng.int(0, 2), rng.int(1, 2)];
  if (rng.int(0, 1)) [a, b] = [b, a];
  const sizes = [
    [a, c],
    [b, c],
    [a, b],
  ];
  const asked = (given + step) % 3;
  const [n, d] = sizes[asked];
  const near = [sizes[3 - given - asked], sizes[given], [d, n], [b, a]];
  const why = `Draw a right triangle with this ${LONG_NAME[THREE[given]]}. Its sides are ${Math.min(a, b)}, ${Math.max(a, b)} and ${c}.`;
  return fractionOf('What is the exact value?', `\\${THREE[asked]}\\left(\\${THREE[given]}^{-1}${frac(...sizes[given])}\\right)`, n, d, near, why);
}

function teTurn(rng) {
  const [name, d] = [rng.pick(THREE), rng.pick(SLANTED)];
  const found = bothAt(name, d);
  return inOneTurn(`\\${name} x = ${sizeAt(name, d)[0]}`, found, otherPairs(name, found), FOUND_BY[name]);
}

function teAll(rng) {
  const name = rng.pick(THREE);
  const d = rng.pick(name === 'cos' ? [30, 45, 60, 120, 135, 150] : [-60, -45, -30, 30, 45, 60]);
  const lines = (angles, turns) => {
    const rows = angles.map(angleAt);
    const front = inFront(turns);
    return [rows.map(([tex]) => `x = ${tex} + ${front}${PI} n`).join(OR), rows.map(([, line]) => `x = ${line} + ${front}pi*n`).join(' or ')];
  };
  const right = lines(...{ sin: [[d, 180 - d], 2], cos: [[d, -d], 2], tan: [[d], 1] }[name]);
  const near = [
    [[d], 2],
    [[d, 180 - d], 1],
    [[d, d + (name === 'tan' ? 90 : 180)], 2],
    [name === 'sin' ? [d, -d] : [d, 180 - d], 2],
  ].map((w) => lines(...w)[0]);
  const ask = `Give all solutions, with ${f('n')} for any whole number.`;
  const why = `${FOUND_BY[name]} ${name === 'tan' ? 'Half' : 'Full'} turns lead to all the others.`;
  return math(ask, `\\${name} x = ${sizeAt(name, d)[0]}`, ...right, near, why);
}

function teCount(rng) {
  const [b, name, below] = [rng.int(1, 6), waveName(rng), rng.int(2, 7)];
  const [n, d] = lowest(rng.int(1, 2 * below) * rng.pick([1, -1]), below);
  let each = 2;
  if (abs(n) >= d) each = abs(n) === d ? 1 : 0;
  const start = `The wave has ${b} period${b > 1 ? 's' : ''} in this stretch, and it's there`;
  const why = ['No sine or cosine is that far from 0.', `${start} once in each.`, `${start} twice in each.`][each];
  const near = [2 * b, b, 0, 2, 4 * b, 2 * b + 1].filter((v) => v !== each * b);
  return whole(`How many solutions does this equation have for ${f(TURN)}?`, `\\${name} ${inFront(b)}x = ${frac(n, d)}`, each * b, near, why);
}

function teLinear(rng) {
  const [name, m, k] = [rng.pick(THREE), rng.int(1, 5), nonzero(rng, -9, 9)];
  const d = rng.pick({ sin: [30, 210], cos: [60, 120], tan: [45, 135] }[name]);
  const [size] = sizeAt(name, d);
  const end = k + (size.startsWith('-') ? -m : m);
  const found = bothAt(name, d);
  const why = `Get the ${LONG_NAME[name]} alone first: ${f(`\\${name} x = ${size}`)}. ${FOUND_BY[name]}`;
  return inOneTurn(`${inFront(name === 'tan' ? m : 2 * m)}\\${name} x${plusEnd(k)} = ${end}`, found, otherPairs(name, found), why);
}

function teQuadratic(rng) {
  const [name, s, t, k] = [waveName(rng), rng.pick([1, -1]), rng.pick([1, -1]), rng.int(1, 3)];
  const found = (half, one) => {
    const ends = name === 'sin' ? [half > 0 ? 30 : 210, one > 0 ? 90 : 270] : [half > 0 ? 60 : 120, one > 0 ? 0 : 180];
    return inOrder(ends.flatMap((d) => bothAt(name, d)));
  };
  const middle = -k * (2 * t + s);
  const tex = `${2 * k}\\${name}^2 x ${middle > 0 ? '+' : '-'} ${inFront(abs(middle))}\\${name} x${plusEnd(k * s * t)} = 0`;
  const [first, second] = [frac(s, 2), t].map((v) => f(`\\${name} x = ${v}`));
  const near = [found(-s, t), found(s, -t), found(-s, -t), found(s, t).slice(0, 2)];
  return inOneTurn(tex, found(s, t), near, `It's a quadratic equation in ${f(`\\${name} x`)}. Factor it, and you get ${first} or ${second}.`);
}

function teTangent(rng) {
  const [d, k] = [rng.pick([30, 45, 60, 120, 135, 150]), rng.int(1, 9)];
  const ref = referenceOf(d);
  const [small, large] = [inFront(k), `${inFront(k)}\\sqrt{3}`];
  const tex = `${ref === 30 ? large : small}\\sin x = ${d > 90 ? '-' : ''}${ref === 60 ? large : small}\\cos x`;
  const found = bothAt('tan', d);
  return inOneTurn(tex, found, otherPairs('tan', found), `Divide by ${f('\\cos x')}, which isn't 0 here: ${f(`\\tan x = ${sizeAt('tan', d)[0]}`)}.`);
}

function teDouble(rng) {
  const [name, d, k] = [waveName(rng), rng.pick([30, 45, 60]), rng.int(1, 4)];
  const minus = rng.int(0, 1) === 1;
  const sine = name === 'sin';
  const other = sine ? 'cos' : 'sin';
  let a = sine ? d : 90 - d;
  if (minus) a = sine ? 180 + a : 180 - a;
  const size = `${inFront(k)}${{ 30: '', 45: '\\sqrt{2}', 60: '\\sqrt{3}' }[d]}`;
  const always = sine ? [90, 270] : [0, 180];
  const tex = `${inFront(k)}\\sin 2x = ${minus ? '-' : ''}${size}\\${other} x`;
  const near = [bothAt(name, a), [...always, ...bothAt(name, a + 180)], [...always, ...bothAt(other, a)], always];
  const why = `${f('\\sin 2x = 2\\sin x \\cos x')}. Factor out ${f(`\\${other} x`)}: it's 0, or ${f(`\\${name} x = ${sizeAt(name, a)[0]}`)}.`;
  return inOneTurn(tex, [...always, ...bothAt(name, a)], near, why);
}

function teReach(rng) {
  const [triple, k, sign] = [rng.pick(TRIPLES), rng.int(1, 3), rng.pick(['+', '-'])];
  let [a, b, c] = triple.map((v) => v * k);
  if (rng.int(0, 1)) [a, b] = [b, a];
  const why = `The left side is one wave, and its amplitude is ${f(`${ROOT}{${a}^2 + ${b}^2} = ${c}`)}.`;
  return whole(
    `What's the largest ${f('c')} for which this equation has a solution?`,
    `${a}\\sin x ${sign} ${b}\\cos x = c`,
    c,
    [a + b, Math.max(a, b), abs(a - b)],
    why,
  );
}

function teAbove(rng) {
  const [d, name, minus] = [rng.pick([30, 45, 60]), waveName(rng), rng.int(0, 1) === 1];
  const all = [[d, 180 - d], [180 + d, 360 - d], [d, 360 - d], [180 - d, 180 + d]]; // prettier-ignore
  const right = all[(name === 'sin' ? 0 : 2) + Number(minus)];
  const sign = name === 'sin' && !minus ? '>' : '<';
  const stretch = (pair) => [0, 1].map((k) => pair.map((e) => angleAt(e)[k]).join(' < x < '));
  const near = [...all, [0, d]].filter((p) => p !== right).map((p) => stretch(p)[0]);
  const [one, two] = right.map((e) => f(angleAt(e)[0]));
  const why = `The two sides are equal at ${one} and ${two}. Between them, the wave is ${sign === '>' ? 'above' : 'below'} the line.`;
  const tex = `\\${name} x ${sign} ${minus ? '-' : ''}${sizeAt(name, d)[0]}`;
  return math(`Solve this for ${f(TURN)}. Write it as ... < x < ...`, tex, ...stretch(right), near, why);
}

function teTime(rng) {
  const [period, a, which] = [rng.pick([6, 12, 24]), 2 * rng.int(1, 4), rng.int(0, 2)];
  const middle = a + rng.int(1, 9);
  const level = middle + [a / 2, 0, -a / 2][which];
  const all = [period / 3, period / 2, (2 * period) / 3];
  const near = [...all, Math.floor(period / 6), period].filter((v) => v !== all[which]);
  const ask = `The water is d meters deep after t hours. For how many hours in a row is it deeper than ${level} meters?`;
  const [low, high] = [-1, 1].map((s) => f(angleAt(s * [60, 90, 120][which])[0]));
  const part = `for ${['a third', 'half', 'two thirds'][which]} of the period of ${period} hours`;
  const why = `The cosine has to be larger than ${f([frac(1, 2), '0', frac(-1, 2)][which])}. That's from ${low} to ${high}, so ${part}.`;
  return whole(ask, `d = ${a}\\cos\\left(${ofPi(2, period)}t\\right) + ${middle}`, all[which], near, why);
}

const at = ([x, y]) => f(`(${x}, ${y})`);
/** A vector that is on neither axis. */
const someVector = (rng, most) => [nonzero(rng, -most, most), nonzero(rng, -most, most)];
const without = (list, right) => [...new Set(list)].filter((w) => w !== right);
const inBrackets = (n) => (n < 0 ? `(${n})` : String(n));
const inTurn = (d) => ((d % 360) + 360) % 360;

function vecBetween(rng) {
  const [[a, b], [c, d]] = [someVector(rng, 9), someVector(rng, 9)];
  const near = [
    [a - c, b - d],
    [a + c, b + d],
    [d - b, c - a],
  ];
  const why = `End minus start: ${f(`${c} - ${inBrackets(a)} = ${c - a}`)} and ${f(`${d} - ${inBrackets(b)} = ${d - b}`)}.`;
  return point(`Which vector leads from ${at([a, b])} to ${at([c, d])}?`, [c - a, d - b], near, why);
}

function vecLength(rng) {
  const [a, b, c] = triple(rng, 60);
  const [p, q] = [rng.int(0, 1) ? a : -a, rng.int(0, 1) ? b : -b];
  const why = `By the theorem of Pythagoras, ${f(`${ROOT}{${a}^2 + ${b}^2} = ${ROOT}{${c * c}} = ${c}`)}.`;
  return length(`How long is the vector ${at([p, q])}?`, c, without([a + b, abs(a - b), c * c], c), why);
}

function vecMix(rng) {
  const [[a, b], [c, d], k, m] = [someVector(rng, 6), someVector(rng, 6), rng.int(2, 4), rng.pick([1, -1, 2, -2, 3, -3])];
  const line = `${k} ${DOT} (${a}, ${b}) ${m < 0 ? '-' : '+'} ${abs(m) === 1 ? '' : `${abs(m)} ${DOT} `}(${c}, ${d})`;
  const near = [
    [k * a - m * c, k * b - m * d],
    [k * a + m * c, b + d],
    [k * (a + c), k * (b + d)],
  ];
  const why = `First stretch both: ${at([k * a, k * b])} and ${at([abs(m) * c, abs(m) * d])}. Then ${m < 0 ? 'subtract' : 'add'} part by part.`;
  return point(`What is ${f(line)}?`, [k * a + m * c, k * b + m * d], near, why);
}

function vecDot(rng) {
  const [[a, b], [c, d]] = [someVector(rng, 9), someVector(rng, 9)];
  const right = a * c + b * d;
  const why = `First times first plus second times second: ${f(`${a * c} ${b * d > 0 ? '+' : '-'} ${abs(b * d)} = ${right}`)}.`;
  return whole('Work out the dot product.', `(${a}, ${b}) ${DOT} (${c}, ${d})`, right, [a * c - b * d, a * d + b * c, (a + b) * (c + d)], why);
}

function vecRight(rng) {
  const [[c, d], t] = [someVector(rng, 7), rng.int(1, 4)];
  const [a, k] = [d * t, -c * t];
  const why = `The dot product has to be 0: ${f(`${a * c} ${d > 0 ? '+' : '-'} ${inFront(abs(d))}k = 0`)}.`;
  return length(`For which ${f('k')} are the vectors ${f(`(${a}, k)`)} and ${at([c, d])} perpendicular?`, k, without([-k, a, -a, c], k), why);
}

const HALF_COSINES = [
  [60, 1],
  [120, -1],
  [90, 0],
  [0, 2],
  [180, -2],
];

function vecAngle(rng) {
  const [angleThere, half] = rng.pick(HALF_COSINES);
  const [even, any] = [2 * rng.int(1, 6), rng.int(2, 9)];
  const [p, q] = rng.int(0, 1) ? [any, even] : [even, any];
  const dot = (p * q * half) / 2 + 0;
  const lengths = `Two vectors have the lengths ${p} and ${q}`;
  if (rng.int(0, 1)) {
    const why = `Both lengths times the cosine of the angle, and ${f(`\\cos ${angleThere}^\\circ = ${frac(half, 2)}`)}.`;
    const near = without([p * q, 0 - dot, p + q, 0, 2 * dot], dot);
    return length(`${lengths}, and the angle between them is ${angleThere}°. What is their dot product?`, dot, near, why);
  }
  const why = `The cosine is ${f(`${over(dot, p * q)} = ${frac(half, 2)}`)}, the dot product divided by both lengths.`;
  return degrees(
    `${lengths}, and their dot product is ${dot}. How large is the angle between them?`,
    angleThere,
    without([60, 120, 90, 30, 150, 45], angleThere),
    why,
  );
}

/** Twice the cosine and twice the sine of an angle: a sign, and the number below the root. */
// prettier-ignore
const DIRECTIONS = [[30, 3, 1], [45, 2, 2], [60, 1, 3], [120, -1, 3], [135, -2, 2], [150, -3, 1], [210, -3, -1], [225, -2, -2], [240, -1, -3], [300, 1, -3],
  [315, 2, -2], [330, 3, -1]];

/** k times the root of the size of r, with the sign of r, as TeX or as somebody types it. */
function rooted(k, r, isTyped = false) {
  const root = isTyped ? `sqrt(${abs(r)})` : `${ROOT}{${abs(r)}}`;
  return (r < 0 ? '-' : '') + (abs(r) === 1 ? String(k) : inFront(k) + root);
}

function vecParts(rng) {
  const [k, [angleThere, x, y]] = [rng.int(1, 6), rng.pick(DIRECTIONS)];
  const pair = (p, q, isTyped) => `(${rooted(k, p, isTyped)}, ${rooted(k, q, isTyped)})`;
  const near = [pair(y, x), pair(-x, y), pair(x, -y), pair(-x, -y), pair(-y, -x)];
  return {
    prompt: `What are the rectangular coordinates of the polar point ${f(`(${2 * k}, ${angleThere}^\\circ)`)}? Give exact values, as (x, y).`,
    right: f(pair(x, y)),
    accept: [pair(x, y, true)],
    match: 'math',
    form: 'simplest',
    wrong: without(near, pair(x, y)).map(f),
    why: `Across, it's ${f(`${2 * k}\\cos ${angleThere}^\\circ`)}, and up, it's ${f(`${2 * k}\\sin ${angleThere}^\\circ`)}.`,
  };
}

function vecDirection(rng) {
  const [k, [right, a, b]] = [rng.int(1, 9), rng.pick(DIRECTIONS)];
  const [x, y] = abs(a) === 2 ? [a / 2, b / 2] : [a, b];
  const first = { 1: 45, 3: 60, 0: 30 }[Math.floor(abs(y) / abs(x))] * (x * y > 0 ? 1 : -1);
  let more = "The point is to the right and up, so that's it.";
  if (y < 0) more = 'A full turn more is the same direction.';
  if (x < 0) more = 'The point is to the left, so add 180°.';
  const near = without([inTurn(right + 180), 360 - right, inTurn(540 - right), inTurn(right + 90)], right);
  const ask = `Which direction does the vector ${f(`(${rooted(k, x)}, ${rooted(k, y)})`)} have, from 0° to 360°?`;
  return degrees(ask, right, near, `The inverse tangent gives ${first}°. ${more}`);
}

function vecNames(rng) {
  const [r, angleThere] = [rng.int(2, 9), 10 * rng.int(1, 35)];
  const ask = (p, d) => `The polar point ${f(`(${p}, ${d}^\\circ)`)} has another name with the distance ${r}. Which angle from 0° up to 360° does it have?`;
  if (rng.int(0, 1)) {
    const right = inTurn(angleThere + 180);
    const near = without([angleThere, 360 - angleThere, inTurn(540 - angleThere), inTurn(right + 90)], right);
    return degrees(ask(-r, angleThere), right, near, "A negative distance goes backwards, and that's half a turn more or less.");
  }
  const turns = rng.int(1, 3);
  const far = rng.int(0, 1) ? angleThere + 360 * turns : angleThere - 360 * turns;
  const near = without([360 - angleThere, inTurn(angleThere + 180), inTurn(540 - angleThere), inTurn(angleThere + 90)], angleThere);
  return degrees(ask(r, far), angleThere, near, 'Add or take away full turns until the angle is in one turn.');
}

function vecCurve(rng) {
  const [a, n, which, name] = [rng.int(2, 9), rng.int(2, 9), rng.int(0, 2), rng.pick(['sin', 'cos'])];
  if (which === 0) {
    const count = n % 2 ? n : 2 * n;
    const why = n % 2 ? `${n} is odd, so every petal is drawn twice, and there are ${n}.` : `${n} is even, so there are twice as many, ${2 * n}.`;
    return length(`How many petals does the rose ${f(`r = ${a}\\${name} ${n}\\theta`)} have?`, count, without([n, 2 * n, a, n + 2], count), why);
  }
  if (which === 1) {
    const why = `The curve goes through the origin, and ${2 * a} is its diameter.`;
    return length(`What is the radius of the circle ${f(`r = ${2 * a}\\${name} \\theta`)}?`, a, [2 * a, 4 * a, a * a + 1], why);
  }
  const big = a + n;
  const why = `The ${name === 'sin' ? 'sine' : 'cosine'} is at most 1, so it's ${f(`${big} + ${n}`)}.`;
  const ask = `What is the greatest distance of the curve ${f(`r = ${big} + ${n}\\${name} \\theta`)} from the center?`;
  return length(ask, big + n, without([a, big, n, big * n], big + n), why);
}

function vecTurns(rng) {
  const [a, b, which] = [5 * rng.int(2, 70), 5 * rng.int(2, 70), rng.int(0, 2)];
  const n = rng.int(3, 9);
  const [tex, full, rule] = [
    ['zw', a + b, 'When you multiply, the angles add up'],
    ['\\frac{z}{w}', a - b, 'When you divide, the angles are subtracted'],
    [`z^${n}`, n * a, `Each of the ${n} factors adds the angle once`],
  ][which];
  const given = `${f('z')} has the angle ${a}°${which === 2 ? '' : `, and ${f('w')} has the angle ${b}°`}.`;
  const right = inTurn(full);
  const near = without([inTurn(a + b), inTurn(a - b), inTurn(full + 180), inTurn(360 - right), inTurn(full + 90)], right);
  const why = `${rule}: ${full}°.${full === right ? '' : ` That's the same direction as ${right}°.`}`;
  return degrees(`${given} Which angle from 0° up to 360° does ${f(tex)} have?`, right, near, why);
}

function vecPower(rng) {
  const [k, p, q, power] = [rng.int(1, 2), rng.pick([1, -1]), rng.pick([1, -1]), rng.int(3, 10)];
  const n = k === 2 ? Math.min(power, 6) : power;
  const [a, b] = [k * p, k * q];
  let [x, y] = [1, 0];
  for (let i = 0; i < n; i += 1) [x, y] = [x * a - y * b, x * b + y * a];
  const start = p > 0 ? (q > 0 ? 45 : 315) : q > 0 ? 135 : 225;
  const near = [[-x, -y], abs(x) === abs(y) ? [x, -y] : [y, x], [a ** n, b ** n]];
  const size = f(`(${inFront(k)}${ROOT}{2})^{${n}}`);
  const why = `The size is ${size}, and the angle is ${f(`${n} ${DOT} ${start}^\\circ`)}, the same direction as ${(n * start) % 360}°.`;
  return { ...complex('Work this out with the size and the angle. Answer as a + bi.', `(${z(a, b)})^{${n}}`, [x, y], near, why), form: 'simplest' };
}

function vecRoots(rng) {
  const [p, q] = [rng.int(1, 6), nonzero(rng, -6, 6)];
  if (rng.int(0, 1)) {
    const both = (a, b) => `z = ${z(a, b)} \\text{ or } z = ${z(-a, -b)}`;
    const square = z(p * p - q * q, 2 * p * q);
    return math(
      'Solve the equation. Write both solutions, as z = ... or z = ...',
      `z^2 = ${square}`,
      both(p, q),
      `z = ${z(p, q)} or z = ${z(-p, -q)}`,
      [both(p, -q), ...(abs(q) === p ? [] : [both(q, p)]), both(p + 1, q), both(p, q + 1)],
      `${f(`(${z(p, q)})^2 = ${square}`)}, and the other solution lies on the opposite side of 0.`,
    );
  }
  let n = rng.int(3, 12);
  const k = rng.int(2, 99);
  while (360 % n) n -= 1;
  const right = 360 / n;
  const why = `There are ${n} solutions, evenly spread: ${f(`360 ${OVER} ${n} = ${right}`)}.`;
  const near = without([Math.floor(180 / n), 720 / n, n, 90], right);
  return degrees(`All solutions of ${f(`z^{${n}} = ${k}`)} lie on a circle. By which angle are neighbors apart?`, right, near, why);
}

/** A term further along in a sum: `+ 3x`, `- x`, or nothing for 0. */
const tailTerm = (k, what) => (k === 0 ? '' : ` ${k < 0 ? '-' : '+'} ${what ? inFront(Math.abs(k)) : Math.abs(k)}${what}`);

/** The standard form around the origin. `minus` names the letter that is subtracted. */
function overSquares(underX, underY, minus = '') {
  const [x, y] = [`\\frac{x^2}{${underX}}`, `\\frac{y^2}{${underY}}`];
  return { '': `${x} + ${y} = 1`, y: `${x} - ${y} = 1`, x: `${y} - ${x} = 1` }[minus];
}

/** Center, radius and equation of a circle, multiplied out. */
function conicCircle(rng) {
  const [h, k, r] = [nonzero(rng, -8, 8), nonzero(rng, -8, 8), rng.int(2, 9)];
  return [h, k, r, `x^2 + y^2${tailTerm(-2 * h, 'x')}${tailTerm(-2 * k, 'y')} = ${r * r - h * h - k * k}`];
}

function conicCenter(rng) {
  const [h, k, r, tex] = conicCircle(rng);
  const why = `Complete both squares: ${f(`(x${tailTerm(-h, '')})^2 + (y${tailTerm(-k, '')})^2 = ${r * r}`)}.`;
  const wrong = [
    [-h, -k],
    [h, -k],
    [2 * h, 2 * k],
  ];
  return point(`What is the center of the circle ${f(tex)}?`, [h, k], wrong, why);
}

function conicRadius(rng) {
  const [h, k, r, tex] = conicCircle(rng);
  const sum = f(`${r * r - h * h - k * k} + ${h * h} + ${k * k} = ${r * r}`);
  const why = `Complete both squares. The right side becomes ${sum}, and that's the square of the radius.`;
  return whole('What is the radius of this circle?', tex, r, without([r * r, 2 * r, Math.abs(h) + Math.abs(k)], r), why);
}

function conicFocus(rng) {
  const [p, side] = [nonzero(rng, -9, 9), rng.int(0, 1)];
  const tex = side ? `y^2 = ${4 * p}x` : `x^2 = ${4 * p}y`;
  const [back, ahead] = side ? ['to the left', 'to the right'] : ['downward', 'upward'];
  const put = (n) => (side ? [n, 0] : [0, n]);
  const why = `${f(`4p = ${4 * p}`)}, so ${f(`p = ${p}`)}, and the parabola opens ${p < 0 ? back : ahead}.`;
  return point(`What is the focus of the parabola ${f(tex)}?`, put(p), [put(-p), put(4 * p), side ? [0, p] : [p, 0]], why);
}

function conicDirectrix(rng) {
  const [h, k, p] = [nonzero(rng, -7, 7), nonzero(rng, -7, 7), nonzero(rng, -6, 6)];
  const [letter, other, along, across] = rng.int(0, 1) ? ['x', 'y', h, k] : ['y', 'x', k, h];
  const tex = `(${other}${tailTerm(-across, '')})^2 = ${4 * p}(${letter}${tailTerm(-along, '')})`;
  const right = `${letter} = ${along - p}`;
  const wrong = [along + p, along, across - p, along - 4 * p, -along - p].map((n) => `${letter} = ${n}`);
  const why = `The vertex has ${f(`${letter} = ${along}`)}, and ${f(`p = ${p}`)}. The directrix is on the other side of the vertex than the focus.`;
  return math('What is the directrix of this parabola? Answer with an equation.', tex, right, right, without(wrong, right), why);
}

function conicAxis(rng) {
  const a = rng.int(3, 15);
  let b = rng.int(2, 14);
  if (b >= a) b += 1;
  const [long, short] = [Math.max(a, b), Math.min(a, b)];
  const why = `The larger number is ${f(`${long * long} = ${long}^2`)}. From the center to a vertex, it's ${long}, and the axis is twice as long.`;
  const wrong = without([long, 2 * short, long * long], 2 * long);
  return whole('How long is the long axis of this ellipse?', overSquares(a * a, b * b), 2 * long, wrong, why);
}

function conicEllipseFocus(rng) {
  const [b, c, a] = triple(rng, 41);
  const tex = rng.int(0, 1) ? overSquares(b * b, a * a) : overSquares(a * a, b * b);
  const why = `${f(`c^2 = ${a * a} - ${b * b} = ${c * c}`)}.`;
  return whole('How far is each focus of this ellipse from the center?', tex, c, without([b, a - b, a], c), why);
}

function conicFlatness(rng) {
  const [b, c, a] = triple(rng, 41);
  const tex = rng.int(0, 1) ? overSquares(b * b, a * a) : overSquares(a * a, b * b);
  const why = `${f(`a = ${a}`)} and ${f(`c = ${ROOT}{${a * a} - ${b * b}} = ${c}`)}. The eccentricity is ${f('\\frac{c}{a}')}.`;
  const wrong = [
    [b, a],
    [b, c],
    [a, c],
  ];
  return fractionOf('What is the eccentricity of this ellipse?', tex, c, a, wrong, why);
}

function conicBranchFocus(rng) {
  const [a, b, c] = triple(rng, 41);
  const up = rng.int(0, 1);
  const tex = up ? overSquares(b * b, a * a, 'x') : overSquares(a * a, b * b, 'y');
  const put = (n) => (up ? [0, n] : [n, 0]);
  const [letter, ways] = up ? ['y', 'up and down'] : ['x', 'to the left and to the right'];
  const why = `It opens ${ways}, because ${f(`${letter}^2`)} has the plus. ${f(`c^2 = ${a * a} + ${b * b} = ${c * c}`)}.`;
  const ask = `What is the focus with positive ${f(letter)} of the hyperbola ${f(tex)}?`;
  return point(ask, put(c), [up ? [c, 0] : [0, c], put(a), put(a + b)], why);
}

function conicSlope(rng) {
  const a = rng.int(2, 12);
  let b = rng.int(2, 11);
  if (b >= a) b += 1;
  const tex = overSquares(a * a, b * b, rng.int(0, 1) ? 'x' : 'y');
  const why = `The asymptotes are the diagonals of the box that goes ${a} to each side and ${b} up and down.`;
  const wrong = [
    [a, b],
    [b * b, a * a],
    [a * a, b * b],
  ];
  return fractionOf('What is the slope of the rising asymptote of this hyperbola?', tex, b, a, wrong, why);
}

function conicKind(rng) {
  const which = rng.int(0, 3);
  const a = rng.int(2, 9);
  let c = rng.int(2, 8);
  const [d, n] = [nonzero(rng, -9, 9), rng.int(1, 60)];
  if (c >= a) c += 1;
  const end = [` - ${a}y^2`, ` - ${c}y^2`, ` + ${c}y^2`, ` + ${c}y`][which];
  const names = ['A circle', 'An ellipse', 'A hyperbola', 'A parabola'];
  const why = [
    'With all terms on one side, both squares have the same number in front.',
    'With all terms on one side, both squares have the same sign, but different numbers in front.',
    'With all terms on one side, the squares have opposite signs.',
    'Only one letter is squared.',
  ][which];
  return {
    prompt: `Which curve does this equation draw?\n\n${f(`${a}x^2${tailTerm(d, 'x')} = ${n}${end}`)}`,
    right: names[which],
    wrong: names.filter((name) => name !== names[which]),
    why,
  };
}

function conicDish(rng) {
  const [d, m] = [rng.int(2, 9), rng.int(2, 5)];
  const [p, half] = [d * m * m, 2 * d * m];
  const why = `The point ${f(`(${half}, ${d})`)} lies on ${f('x^2 = 4py')}: ${f(`${half * half} = 4p ${DOT} ${d}`)}.`;
  const ask = `A dish is ${2 * half} cm wide and ${d} cm deep. How far from its vertex is its focus, in centimeters?`;
  return length(ask, p, without([4 * p, half, 2 * p, d], p), why);
}

function conicNear(rng) {
  const [m, n, near] = [rng.int(2, 12), rng.int(1, 9), rng.int(0, 1)];
  const [right, other] = near ? [m * (10 - n), m * (10 + n)] : [m * (10 + n), m * (10 - n)];
  const ask = `The long axis of an orbit is ${20 * m} units long, and its eccentricity is 0.${n}. How far from the sun is its ${near ? 'nearest' : 'farthest'} point?`;
  const why = `Half of the long axis is ${10 * m}, and ${f(`${10 * m} ${DOT} (1 ${near ? '-' : '+'} 0.${n}) = ${right}`)}.`;
  return length(ask, right, without([other, 10 * m, 2 * right, m * n], right), why);
}

function conicMeet(rng) {
  const [a, b, c] = triple(rng, 41);
  const solved = `${f(`x = ${a}`)} and ${f(`x = ${-b}`)} solve the equation`;
  const why = `Put the line into the circle. ${solved}, and the line gives ${f(`y = ${b}`)} for the positive one.`;
  const ask = `The line ${f(`y = x${tailTerm(b - a, '')}`)} meets the circle ${f(`x^2 + y^2 = ${c * c}`)} in two points. Which one has a positive ${f('x')}?`;
  const wrong = [
    [b, a],
    [a, -b],
    [-b, -a],
  ];
  return point(ask, [a, b], wrong, why);
}

/** Whole numbers whose squares add up to a square: three parts of an arrow, and its length. */
const QUADS = [
  [1, 2, 2, 3],
  [2, 3, 6, 7],
  [1, 4, 8, 9],
  [4, 4, 7, 9],
  [2, 6, 9, 11],
  [6, 6, 7, 11],
  [3, 4, 12, 13],
  [2, 5, 14, 15],
];
const spelled = (p) => `(${p.join(', ')})`;
const dotOf = (a, b) => a.reduce((n, v, i) => n + v * b[i], 0) + 0;

/** A question whose answer is a point or an arrow in space. */
function spot(ask, right, wrong, why) {
  const [x, y, z] = right;
  const tex = (p) => f(spelled(p));
  const near = [
    [x + 1, y, z],
    [x, y + 1, z],
    [x, y, z + 1],
    [x + 1, y + 1, z],
  ];
  return {
    prompt: `${ask} Answer as (x, y, z).`,
    right: tex(right),
    accept: [spelled(right)],
    match: 'math',
    wrong: without(wrong.map(spelled), spelled(right)).map(f),
    more: near.map(tex),
    why,
  };
}

const anyThree = (rng, size) => [rng.int(-size, size), rng.int(-size, size), rng.int(-size, size)];
const threeNonzero = (rng, size) => [nonzero(rng, -size, size), nonzero(rng, -size, size), nonzero(rng, -size, size)];

/** An arrow with a whole length, in any order and with any signs. */
function quad(rng) {
  const [a, b, c, size] = rng.pick(QUADS);
  const parts = rng.pick([
    [a, b, c],
    [b, c, a],
    [c, a, b],
    [c, b, a],
  ]);
  return [parts.map((v) => (rng.int(0, 1) ? v : -v)), size];
}

/** The left side of a plane, such as 2x - y + 3z. The first number isn't 0. */
const flatSum = ([a, b, c]) => `${a < 0 ? '-' : ''}${inFront(Math.abs(a))}x${tailTerm(b, 'y')}${tailTerm(c, 'z')}`;

function spaceWhere(rng) {
  const [a, b, c, t] = [nonzero(rng, -9, 9), nonzero(rng, -5, 5), nonzero(rng, -9, 9), nonzero(rng, -5, 5)];
  const [x, y] = [a + b * t, t * t + c];
  const ask = `A point moves with ${f(`x = ${a}${tailTerm(b, 't')}`)} and ${f(`y = t^2${tailTerm(c, '')}`)}. Where is it at ${f(`t = ${t}`)}?`;
  const wrong = [
    [a + b, y],
    [y, x],
    [x, 2 * t + c],
    [x, c - t * t],
  ].filter(([p, q], i, all) => (p !== x || q !== y) && all.findIndex(([v, w]) => v === p && w === q) === i);
  return point(ask, [x, y], wrong, `Put ${f(`t = ${t}`)} into both formulas.`);
}

function spaceClock(rng) {
  const [h, a, b] = [nonzero(rng, -7, 7), rng.int(2, 9), nonzero(rng, -9, 9)];
  const lineOf = (m, c) => `y = ${inFront(m)}x${tailTerm(c, '')}`;
  const right = lineOf(a, b - a * h);
  const tex = `x = t${tailTerm(h, '')} \\qquad y = ${a}t${tailTerm(b, '')}`;
  const wrong = [lineOf(a, b), lineOf(a, b + a * h), lineOf(a, b - h), lineOf(a, h + b)];
  const why = `${f(`t = x${tailTerm(-h, '')}`)}, and that goes into the other formula.`;
  return math('Get rid of the clock. Answer with an equation for y.', tex, right, right, without(wrong, right), why);
}

function spaceSpeed(rng) {
  const [p1, q1, c] = triple(rng, 41);
  const [a, b] = [rng.int(0, 1) ? p1 : -p1, rng.int(0, 1) ? q1 : -q1];
  const [p, q] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const tex = `x = ${p}${tailTerm(a, 't')} \\qquad y = ${q}${tailTerm(b, 't')}`;
  const why = `The speed is the length of the arrow ${f(spelled([a, b]))}: ${f(`${ROOT}{${a * a} + ${b * b}} = ${c}`)}.`;
  const wrong = without([p1 + q1, Math.abs(p1 - q1), Math.abs(p) + Math.abs(q)], c);
  return whole('How fast does this point move, in units per unit of time?', tex, c, wrong, why);
}

function spaceWheel(rng) {
  const [k, low, half] = [rng.pick([2, 3, 5, 6]), rng.int(1, 5), rng.int(4, 20)];
  const [angle, twice, cosine] = rng.pick([
    [60, 1, '\\frac{1}{2}'],
    [90, 0, '0'],
    [120, -1, '-\\frac{1}{2}'],
    [180, -2, '-1'],
  ]);
  const r = 2 * half;
  const [middle, t] = [r + low, Math.floor(angle / k)];
  const right = middle - half * twice;
  const ask = `In a Ferris wheel, your height after ${f('t')} seconds is ${f(`y = ${middle} - ${r}\\cos(${k}^\\circ t)`)} meters. How many meters high are you after ${t} seconds?`;
  const why = `The angle is ${f(`${k}^\\circ ${DOT} ${t} = ${angle}^\\circ`)}, and its cosine is ${f(cosine)}.`;
  return length(ask, right, without([middle + half * twice, middle, middle + r, low], right), why);
}

function spaceThrow(rng) {
  const [m, v, which] = [rng.int(1, 5), rng.int(6, 25), rng.int(0, 2)];
  const [ask, right, wrong] = [
    ['After how many seconds does it land?', 2 * m, [m, 10 * m, 5 * m]],
    ['How many meters away does it land?', 2 * m * v, [m * v, 10 * m, v]],
    ['How many meters high does it get?', 5 * m * m, [10 * m, 10 * m * m, 2 * m]],
  ][which];
  const lands = `${f(`5t(${2 * m} - t) = 0`)}, so it lands after ${2 * m} seconds`;
  const why = [`${lands}.`, `${lands}, and ${f(`${v} ${DOT} ${2 * m} = ${right}`)}.`, `${lands}. It's highest halfway in time, after ${m}.`][which];
  return length(`A ball moves with ${f(`x = ${v}t`)} and ${f(`y = ${10 * m}t - 5t^2`)}, in meters and seconds. ${ask}`, right, without(wrong, right), why);
}

function spaceFar(rng) {
  const [way, size] = quad(rng);
  const a = anyThree(rng, 9);
  const b = a.map((v, i) => v + way[i]);
  const [x, y, z] = way;
  const why = `Subtract, square, add, take the root: ${f(`${ROOT}{${x * x} + ${y * y} + ${z * z}} = ${size}`)}.`;
  const wrong = without([Math.abs(x) + Math.abs(y) + Math.abs(z), size * size, Math.abs(x + y + z)], size);
  return length(`How far is it from ${f(spelled(a))} to ${f(spelled(b))}?`, size, wrong, why);
}

/** Center, radius and equation of a sphere, multiplied out. */
function anySphere(rng) {
  const [c, r] = [threeNonzero(rng, 7), rng.int(2, 9)];
  const [x, y, z] = c.map((v, i) => tailTerm(-2 * v, 'xyz'[i]));
  return [c, r, `x^2 + y^2 + z^2${x}${y}${z} = ${r * r - dotOf(c, c)}`];
}

function spaceCenter(rng) {
  const [c, , tex] = anySphere(rng);
  const why = 'Complete the three squares. Half of the number in front of each letter, with the other sign, is a coordinate of the center.';
  return spot(`What is the center of the sphere ${f(tex)}?`, c, [c.map((v) => -v), c.map((v) => 2 * v), [c[0], -c[1], c[2]]], why);
}

function spaceRadius(rng) {
  const [c, r, tex] = anySphere(rng);
  const sum = f(`${r * r - dotOf(c, c)} + ${c.map((v) => v * v).join(' + ')} = ${r * r}`);
  const why = `Complete the three squares. The right side becomes ${sum}, and that's the square of the radius.`;
  const wrong = without([r * r, 2 * r, c.reduce((n, v) => n + Math.abs(v), 0)], r);
  return whole('What is the radius of this sphere?', tex, r, wrong, why);
}

function spaceDot(rng) {
  const [a, b] = [anyThree(rng, 7), anyThree(rng, 7)];
  const parts = a.map((v, i) => v * b[i] + 0);
  const all = (list) => list.reduce((n, v) => n + v, 0);
  const right = all(parts);
  const why = `${f(`${parts[0]} + ${inBrackets(parts[1])} + ${inBrackets(parts[2])} = ${right}`)}.`;
  const wrong = [0 - right, all(a) * all(b) + 0, parts[0] + parts[1] - parts[2], all(parts.map(Math.abs))];
  return whole('Work out this dot product.', `${spelled(a)} ${DOT} ${spelled(b)}`, right, without(wrong, right), why);
}

function spaceRight(rng) {
  const [p, k, u, v] = [nonzero(rng, -6, 6), nonzero(rng, -9, 9), nonzero(rng, -6, 6), nonzero(rng, -9, 9)];
  const w = 0 - p * k - u * v; // p*k + u*v + w has to be 0
  const why = `The dot product has to be 0: ${f(`${p < 0 ? '-' : ''}${inFront(Math.abs(p))}k${tailTerm(u * v + w, '')} = 0`)}.`;
  const ask = `For which number ${f('k')} are ${f(`(k, ${u}, 1)`)} and ${f(spelled([p, v, w]))} perpendicular?`;
  return length(ask, k, without([-k, -p * k, p, k * 2], k), why);
}

function spaceCross(rng) {
  let [a, b, out] = [[], [], [0, 0, 0]];
  while (out.filter(Boolean).length < 2) {
    [a, b] = [anyThree(rng, 5), anyThree(rng, 5)];
    out = [
      [1, 2],
      [2, 0],
      [0, 1],
    ].map(([i, j]) => a[i] * b[j] - a[j] * b[i] + 0);
  }
  const [x, y, z] = out;
  const first = `${inBrackets(a[1])} ${DOT} ${inBrackets(b[2])} - ${inBrackets(a[2])} ${DOT} ${inBrackets(b[1])} = ${x}`;
  const why = `Each part leaves out its own letter: ${f(first)}, and so on. Check it with two dot products that have to be 0.`;
  const wrong = [out.map((v) => 0 - v), [x, 0 - y, z], a.map((v, i) => v * b[i] + 0)];
  return spot(`What is ${f(`${spelled(a)} \\times ${spelled(b)}`)}?`, out, wrong, why);
}

function spacePlane(rng) {
  const [n, p] = [threeNonzero(rng, 6), anyThree(rng, 6)];
  const d = dotOf(n, p);
  const right = `${flatSum(n)} = ${d}`;
  const wrong = [0 - d, p[0] + p[1] + p[2], d + n[0], 0, d - 1, d + 2].map((v) => `${flatSum(n)} = ${v}`);
  const [x, y, z] = n.map((v, i) => v * p[i] + 0);
  const why = `The normal gives the left side. Put the point in for the right side: ${f(`${x} + ${inBrackets(y)} + ${inBrackets(z)} = ${d}`)}.`;
  const tex = `P = ${spelled(p)} \\qquad \\vec{n} = ${spelled(n)}`;
  const ask = 'Which plane goes through this point P and is perpendicular to the arrow n? Answer with an equation.';
  return math(ask, tex, right, right, without(wrong, right), why);
}

function spaceGap(rng) {
  const [n, size] = quad(rng);
  const [p, far] = [anyThree(rng, 5), rng.int(1, 6)];
  const inside = dotOf(n, p);
  const off = rng.int(0, 1) ? far * size : -far * size;
  const sum = f(`${inside} - ${inBrackets(inside - off)} = ${off}`);
  const why = `Put the point in and subtract the right side: ${sum}. Then divide by the length of the normal, ${size}.`;
  const ask = `How far is ${f(spelled(p))} from the plane ${f(`${flatSum(n)} = ${inside - off}`)}?`;
  return length(ask, far, without([far * size, Math.abs(inside), size, 2 * far], far), why);
}

function spaceHit(rng) {
  let [a, v, t, n] = [[], [0, 0, 0], 0, [0, 0, 0]];
  while (!dotOf(n, v)) {
    a = anyThree(rng, 6);
    v = threeNonzero(rng, 4);
    t = nonzero(rng, -3, 3);
    n = threeNonzero(rng, 3);
  }
  const after = (times) => a.map((p, i) => p + times * v[i]);
  const formula = (p, q, i) => `${'xyz'[i]} = ${p ? `${p}${tailTerm(q, 't')}` : `${q < 0 ? '-' : ''}${inFront(Math.abs(q))}t`}`;
  const lineText = a.map((p, i) => f(formula(p, v[i], i))).join(', ');
  const why = `Put the line into the plane. That gives ${f(`t = ${t}`)}, and the line says where that is.`;
  const ask = `Where does the line ${lineText} meet the plane ${f(`${flatSum(n)} = ${dotOf(n, after(t))}`)}?`;
  return spot(ask, after(t), [after(-t), after(1), after(t + 1), after(t + 2)], why);
}

/** A matrix in TeX. */
const gridTex = (m, kind = 'b') => `\\begin{${kind}matrix}${m.map((r) => r.join(' & ')).join(' \\\\ ')}\\end{${kind}matrix}`;
const gridText = (m) => `[${m.map((r) => `[${r.join(', ')}]`).join(', ')}]`;

/** A question whose answer is a matrix with 2 rows and 2 columns. */
function tables(ask, right, wrong, why) {
  const [[a, b], [c, d]] = right;
  const near = [
    [a + 1, b, c, d],
    [a, b, c, d + 1],
    [a, b + 1, c, d],
    [a, b, c + 1, d],
  ];
  const others = without(
    wrong.map((m) => gridTex(m)),
    gridTex(right),
  );
  const more = near.map(([p, q, r, s]) => gridTex([[p, q], [r, s]])).filter((t) => !others.includes(t)); // prettier-ignore
  return {
    prompt: `${ask} Answer with [[a, b], [c, d]], row by row.`,
    right: f(gridTex(right)),
    accept: [gridText(right)],
    match: 'math',
    wrong: others.map(f),
    more: more.map(f),
    why,
  };
}

const grid = (rng, size) => {
  const row = () => [rng.int(-size, size), rng.int(-size, size)];
  return [row(), row()];
};
const gridTimes = (a, b) => a.map((r) => [0, 1].map((j) => r[0] * b[0][j] + r[1] * b[1][j] + 0));
const eachOf = (a, b, change) => a.map((r, i) => r.map((v, j) => change(v, b[i][j]) + 0));
const scaled = (m, k) => m.map((r) => r.map((v) => k * v + 0));

/** The left side of an equation. The first number isn't 0. */
const leftSide = ([first, ...rest], names) =>
  `${first < 0 ? '-' : ''}${inFront(Math.abs(first))}${names[0]}${rest.map((k, i) => tailTerm(k, names[i + 1])).join('')}`;

function matStairs(rng) {
  const [x, y, z] = anyThree(rng, 6);
  const [a, b, c, d, e] = [nonzero(rng, -4, 4), nonzero(rng, -4, 4), rng.int(2, 5), nonzero(rng, -4, 4), rng.int(1, 3)];
  const ends = [x + a * y + b * z + 0, e * y + d * z + 0, c * z + 0];
  const rows = [
    [1, a, b, '\\mid', ends[0]],
    [0, e, d, '\\mid', ends[1]],
    [0, 0, c, '\\mid', ends[2]],
  ];
  const why = `From the bottom up: ${f(`z = ${z}`)}, then ${f(`y = ${y}`)} and ${f(`x = ${x}`)}.`;
  return spot(`What is the solution of ${f(gridTex(rows))}?`, [x, y, z], [[z, y, x], ends, [0 - x, y, z], [x, 0 - y, z]], why);
}

function matThree(rng) {
  const [x, y, z] = anyThree(rng, 5);
  const [a, b, c] = [nonzero(rng, -3, 3), nonzero(rng, -3, 3), nonzero(rng, -3, 3)];
  // the second and the third equation are the first one with steps added, so the answer is the only one
  const rows = [
    [1, 1, 1],
    [1, 1 + a, 1],
    [b, b, b + c],
  ];
  const [first, second, third] = rows.map((r) => f(`${leftSide(r, 'xyz')} = ${dotOf(r, [x, y, z])}`));
  const why = `Subtract the first equation from the second one, and ${f(`y = ${y}`)}. Subtract ${f(b)} times the first one from the third one, and ${f(`z = ${z}`)}.`;
  const wrong = [
    [z, y, x],
    [y, x, z],
    [0 - x, 0 - y, 0 - z],
    [x, z, y],
  ];
  return spot(`Solve ${first}, ${second}, ${third}.`, [x, y, z], wrong, why);
}

function matFree(rng) {
  const [a, b, k, c] = [rng.int(1, 6), nonzero(rng, -7, 7), rng.int(2, 6), nonzero(rng, -9, 9)];
  const right = k * b;
  const first = f(`${inFront(a)}x${tailTerm(b, 'y')} = ${c}`);
  const second = f(`${k * a}x + ky = ${k * c}`);
  const why = `The second equation has to be ${k} times the first one: ${f(`${k} ${DOT} ${inBrackets(b)} = ${right}`)}.`;
  const ask = `For which number ${f('k')} do ${first} and ${second} have endlessly many solutions?`;
  return length(ask, right, without([b, -right, k, b + k], right), why);
}

function matAdd(rng) {
  const [a, b, k] = [grid(rng, 9), grid(rng, 9), rng.int(2, 4)];
  const right = eachOf(a, b, (p, q) => k * p + q);
  const wrong = [eachOf(a, b, (p, q) => p + q), eachOf(a, b, (p, q) => k * (p + q)), eachOf(a, b, (p, q) => k * p - q)];
  const why = `Multiply every entry of the first matrix by ${k}, and then add place by place.`;
  return tables(`What is ${f(`${k}${gridTex(a)} + ${gridTex(b)}`)}?`, right, wrong, why);
}

function matTimes(rng) {
  const [a, b] = [grid(rng, 5), grid(rng, 5)];
  const right = gridTimes(a, b);
  const [[p, q]] = a;
  const sum = `${inBrackets(p)} ${DOT} ${inBrackets(b[0][0])} + ${inBrackets(q)} ${DOT} ${inBrackets(b[1][0])} = ${right[0][0]}`;
  const turned = [0, 1].map((j) => right.map((r) => r[j]));
  const wrong = [gridTimes(b, a), eachOf(a, b, (v, w) => v * w), turned];
  return tables(`What is ${f(gridTex(a) + gridTex(b))}?`, right, wrong, `Rows times columns. The first entry is ${f(sum)}.`);
}

function matMove(rng) {
  const [m, x, y] = [grid(rng, 5), nonzero(rng, -6, 6), nonzero(rng, -6, 6)];
  const [[a, b], [c, d]] = m;
  const right = [a * x + b * y + 0, c * x + d * y + 0];
  const wrong = [
    [a * x + c * y + 0, b * x + d * y + 0],
    [right[1], right[0]],
    [a * x + 0, d * y + 0],
  ];
  const sum = `${inBrackets(a)} ${DOT} ${inBrackets(x)} + ${inBrackets(b)} ${DOT} ${inBrackets(y)} = ${right[0]}`;
  const others = wrong.filter((p, i) => spelled(p) !== spelled(right) && wrong.findIndex((q) => spelled(q) === spelled(p)) === i);
  const why = `The first row gives ${f(sum)}, and the second row the other coordinate.`;
  return point(`Where does ${f(gridTex(m))} send the point ${f(`(${x}, ${y})`)}?`, right, others, why);
}

/** Moves of a picture, in words and as a matrix. */
// prettier-ignore
const MOVES = [
  ['Mirror a picture in the x-axis.', [[1, 0], [0, -1]]],
  ['Mirror a picture in the y-axis.', [[-1, 0], [0, 1]]],
  ['Mirror a picture in the line y = x.', [[0, 1], [1, 0]]],
  ['Turn a picture by 90° counterclockwise.', [[0, -1], [1, 0]]],
  ['Turn a picture by 90° clockwise.', [[0, 1], [-1, 0]]],
  ['Turn a picture by 180°.', [[-1, 0], [0, -1]]],
];

function matBuild(rng) {
  const [words, base] = rng.pick(MOVES);
  const k = rng.int(2, 9);
  const right = scaled(base, k);
  const [[a, b], [c, d]] = right;
  const why = `The columns are the places where ${f('(1, 0)')} and ${f('(0, 1)')} go: ${f(`(${a}, ${c})`)} and ${f(`(${b}, ${d})`)}.`;
  const wrong = MOVES.filter(([w]) => w !== words).map(([, m]) => scaled(m, k));
  return tables(`${words} Then stretch it by ${k} in all directions. Which matrix does both?`, right, wrong, why);
}

function matDet(rng) {
  const m = grid(rng, 9);
  const [[a, b], [c, d]] = m;
  const right = a * d - b * c + 0;
  const why = `${f(`${inBrackets(a)} ${DOT} ${inBrackets(d)} - ${inBrackets(b)} ${DOT} ${inBrackets(c)} = ${right}`)}.`;
  const wrong = without([a * d + b * c + 0, 0 - right, a * c - b * d + 0, a + d - b - c], right);
  return whole('What is this determinant?', gridTex(m, 'v'), right, wrong, why);
}

function matDetThree(rng) {
  const m = [anyThree(rng, 4), anyThree(rng, 4), anyThree(rng, 4)];
  const [[a, b, c], [d, e, g], [h, i, j]] = m;
  const [p, q, r] = [e * j - g * i + 0, d * j - g * h + 0, d * i - e * h + 0];
  const right = a * p - b * q + c * r + 0;
  const parts = [
    [a, p],
    [b, q],
    [c, r],
  ].map(([v, w]) => `${inBrackets(v)} ${DOT} ${inBrackets(w)}`);
  const why = `Go along the first row, with plus, minus, plus: ${f(`${parts[0]} - ${parts[1]} + ${parts[2]} = ${right}`)}.`;
  const wrong = [a * p + b * q + c * r + 0, 0 - right, a * e * j + 0, a * p - b * q - c * r + 0];
  return whole('What is this determinant?', gridTex(m, 'v'), right, without(wrong, right), why);
}

function matArea(rng) {
  const [a, b, high, area, c] = [rng.int(2, 6), rng.int(1, 4), rng.int(2, 6), rng.int(2, 12), rng.int(1, 3)];
  const d = a * high === b * c ? high + 1 : high;
  const size = Math.abs(a * d - b * c);
  const sum = f(`${a} ${DOT} ${d} - ${b} ${DOT} ${c} = ${a * d - b * c}`);
  const why = `The determinant is ${sum}, and every area gets ${size} times as large.`;
  const m = [
    [a, b],
    [c, d],
  ];
  const ask = `A shape has the area ${area}. How large is its area after the matrix ${f(gridTex(m))} moved it?`;
  return length(ask, size * area, without([(a * d + b * c) * area, size + area, area, size], size * area), why);
}

function matInverse(rng) {
  // row moves on the identity keep the determinant 1, so the inverse has whole numbers
  const [p, q, r] = [nonzero(rng, -3, 3), nonzero(rng, -3, 3), rng.int(-2, 2)];
  const [a, b, c, d] = [1 + p * q + r * q, p + r, q, 1];
  const two = (s, t, u, v) => [
    [s + 0, t + 0],
    [u + 0, v + 0],
  ];
  const sum = f(`${inBrackets(a)} ${DOT} ${inBrackets(d)} - ${inBrackets(b)} ${DOT} ${inBrackets(c)} = 1`);
  const why = `The determinant is ${sum}. So swap the two numbers on the diagonal, and change the sign of the other two.`;
  const wrong = [two(a, -b, -c, d), two(-d, b, c, -a), two(d, b, c, a), two(d, -c, -b, a)];
  return tables(`What is the inverse of ${f(gridTex(two(a, b, c, d)))}?`, two(d, -b, -c, a), wrong, why);
}

function matSteady(rng) {
  const [leave, come] = [rng.int(1, 9) * 5, rng.int(1, 9) * 5];
  const ask = `After a sunny day, it rains with a chance of ${leave}%. After a rainy day, the sun comes back with a chance of ${come}%. What share of days is sunny in the long run?`;
  const wrong = [
    [leave, leave + come],
    [come, 100],
    [100 - leave, 100],
    [1, 2],
  ];
  const why = `In the steady state, as many sunny days end as begin: ${f(`${leave}s = ${come}r`)}, and ${f('s + r = 1')}.`;
  return fractionOf(ask, '', come, leave + come, wrong, why);
}

function matApart(rng) {
  const p = rng.int(-6, 5);
  const q = rng.int(p + 1, 7);
  const [a, b] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6)];
  const over = (k, z) => `\\frac{${Math.abs(k)}}{x${tailTerm(-z, '')}}`;
  const text = (k, z) => `${Math.abs(k)}/(x${tailTerm(-z, '')})`;
  const both = (m, n, one) => `${m < 0 ? '-' : ''}${one(m, p)} ${n < 0 ? '-' : '+'} ${one(n, q)}`;
  const last = 0 - a * q - b * p;
  const top = a + b ? `${a + b < 0 ? '-' : ''}${inFront(Math.abs(a + b))}x${tailTerm(last, '')}` : `${last}`;
  const bottom = (z) => (z ? `(x${tailTerm(-z, '')})` : 'x');
  const [first, second] = q === 0 ? [q, p] : [p, q];
  const why = `Put in ${f(`x = ${p}`)} and ${f(`x = ${q}`)} after multiplying by the bottom. Each time, only one number is left: ${a} and ${b}.`;
  const right = both(a, b, over);
  const wrong = without([both(b, a, over), both(-a, -b, over), both(a, -b, over), both(-a, b, over)], right);
  return math('Take this fraction apart.', `\\frac{${top}}{${bottom(first)}${bottom(second)}}`, right, both(a, b, text), wrong, why, 'split');
}

/** A limit in TeX. */
const lim = (to, tex) => `\\lim_{x \\to ${to}} ${tex}`;
const tall = (top, bottom) => `\\frac{${top}}{${bottom}}`;
const LIMIT = 'What is this limit?';

function limValue(rng) {
  const [a, b, c, p] = [nonzero(rng, -3, 3), rng.int(-6, 6), nonzero(rng, -9, 9), nonzero(rng, -4, 4)];
  const [high, middle] = [a * p * p, b * p + 0];
  const right = high + middle + c;
  const sum = `${inBrackets(a)} ${DOT} ${p * p} ${nextNumber(middle)} ${nextNumber(c)} = ${right}`;
  const wrong = without([high - middle + c, middle - high + c, a * p + middle + c, c], right);
  return whole(LIMIT, lim(p, bracket(a, b, c)), right, wrong, `A polynomial has no gaps, so put in ${f(p)}: ${f(sum)}.`);
}

function limCancel(rng) {
  const [p, q] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const right = p + q;
  const top = poly([1, q - p, -p * q]);
  const factors = `${top} = ${bracket(1, -p)}${bracket(1, q)}`;
  const why = `It says ${f(tall(0, 0))} at ${f(p)}, so factor: ${f(factors)}. After canceling, ${f(poly([1, q]))} is left.`;
  return whole(LIMIT, lim(p, tall(top, poly([1, -p]))), right, without([q - p, p - q, 0, 0 - right, q], right), why);
}

function limCancelTwo(rng) {
  const p = nonzero(rng, -6, 6);
  let [q, r] = [nonzero(rng, -8, 8), nonzero(rng, -8, 8)];
  while (p + r === 0 || r === q || p + q === 0) [q, r] = [nonzero(rng, -8, 8), nonzero(rng, -8, 8)];
  const [top, bottom] = [q, r].map((v) => poly([1, v - p, -p * v]));
  const rest = f(tall(poly([1, q]), poly([1, r])));
  const why = `Cancel ${f(poly([1, -p]))} above and below. ${rest} is left, so put in ${f(p)}.`;
  const wrong = [
    [p + r, p + q],
    [q, r],
    [q - p, r - p],
    [1, 1],
  ];
  return fractionOf(LIMIT, lim(p, tall(top, bottom)), p + q, p + r, wrong, why);
}

function limRoot(rng) {
  const [c, k] = [rng.int(2, 9), rng.int(1, 6)];
  const root = `\\sqrt{${poly([k, c * c])}}`;
  const why = `Multiply above and below by ${f(`${root} + ${c}`)}. Then the ${f('x')} cancels, and ${f(tall(k, `${root} + ${c}`))} is left.`;
  const wrong = [
    [k, c],
    [1, 2 * c + k],
    [k, c * c],
    [2 * c, k],
  ];
  return fractionOf(LIMIT, lim(0, tall(`${root} - ${c}`, 'x')), k, 2 * c, wrong, why);
}

function limSide(rng) {
  const [p, power, side] = [nonzero(rng, -7, 7), rng.int(1, 3), rng.pick([-1, 1])];
  let a = nonzero(rng, -7, 7);
  if (a + p === 0) a += a > 0 ? 1 : -1;
  // the top goes to p + a, which isn't 0
  const isAbove = side > 0 || power === 2;
  const up = p + a > 0 === isAbove;
  const bottom = power === 1 ? poly([1, -p]) : `${bracket(1, -p)}^${power}`;
  const ends = up ? ['\\infty', '-\\infty'] : ['-\\infty', '\\infty'];
  const why = `The top goes to ${f(p + a)}, and the bottom is a tiny ${isAbove ? 'positive' : 'negative'} number there.`;
  const tex = lim(`${p}^${side > 0 ? '+' : '-'}`, tall(poly([1, a]), bottom));
  return math(`${LIMIT} Type a number, inf or -inf.`, tex, ends[0], up ? 'inf' : '-inf', [ends[1], '0', String(p + a)], why);
}

function limFar(rng) {
  const [a, d, b, c, e] = [nonzero(rng, -9, 9), rng.int(2, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const low = rng.int(0, 2); // with low = 0, the top has the lower power
  const to = rng.pick(['\\infty', '-\\infty']);
  const bottom = poly([d, 0, e]);
  if (low === 0) {
    const why = `The bottom has the higher power. Divided by ${f('x^2')}, the top goes to 0 and the bottom to ${f(d)}.`;
    const wrong = [
      [b, d],
      [c, e],
      [b, e],
    ];
    return fractionOf(LIMIT, lim(to, tall(poly([b, c]), bottom)), 0, 1, wrong, why);
  }
  const why = `Divide everything by ${f('x^2')}. All the fractions with ${f('x')} below go to 0, and ${f(over(a, d))} is left.`;
  const wrong = [
    [0, 1],
    [c, e],
    [a + b, d],
    [d, a],
  ];
  return fractionOf(LIMIT, lim(to, tall(poly([a, b, c]), bottom)), a, d, wrong, why);
}

function limFarRoot(rng) {
  const [a, b, c, side] = [rng.int(2, 9), rng.int(1, 9), rng.int(1, 6), rng.pick([-1, 1])];
  const root = `\\sqrt{${poly([a * a, 0, b])}}`;
  const sign = side > 0 ? 'positive' : 'negative';
  const why = `Far out, the root is about ${f(`${a}|x|`)}. That's ${f(poly([side * a, 0]))}, because ${f('x')} is ${sign}.`;
  const wrong = [
    [-side * a, c],
    [side * a * a, c],
    [0, 1],
  ];
  return fractionOf(LIMIT, lim(side > 0 ? '\\infty' : '-\\infty', tall(root, poly([c, 0]))), side * a, c, wrong, why);
}

function limSine(rng) {
  const [a, other, both] = [rng.int(2, 9), rng.int(2, 9), rng.int(0, 1)];
  const b = other === a ? other + 1 : other;
  const top = `\\sin ${a}x`;
  const bottom = both ? `\\sin ${b}x` : `${b}x`;
  const more = both ? ` and ${f(tall(`\\sin ${b}x`, `${b}x`))} both go` : ' goes';
  const why = `${f(tall(top, `${a}x`))}${more} to 1, so ${f(tall(`${a}x`, `${b}x`))} decides.`;
  const wrong = [
    [b, a],
    [1, 1],
    [0, 1],
    [1, a * b],
  ];
  return fractionOf(LIMIT, lim(0, tall(top, bottom)), a, b, wrong, why);
}

function limMeet(rng) {
  const [p, a, b] = [rng.int(1, 5), nonzero(rng, -5, 5), rng.int(-9, 9)];
  const left = a * p + b;
  const right = left - p * p;
  const why = `At ${f(p)}, the first piece is ${f(left)} and the second one ${f(`${p * p} + k`)}. They have to be equal.`;
  const ask = `A function is ${f(poly([a, b]))} up to ${f(`x = ${p}`)}, and ${f('x^2 + k')} after that. For which ${f('k')} is it continuous?`;
  return length(ask, right, without([left, left + p * p, 0 - right, b], right), why);
}

function limQuotient(rng) {
  const [a, b, c] = [rng.int(1, 6), rng.int(-9, 9), nonzero(rng, -9, 9)];
  const out = (x, h, n) => `${inFront(x)}x + ${inFront(h)}h${tailTerm(n, '')}`;
  const right = out(2 * a, a, b);
  const top = `${inFront(2 * a)}xh + ${inFront(a)}h^2${tailTerm(b, 'h')}`;
  const why = `The top comes to ${f(top)}. Every term has a factor ${f('h')}, so it cancels.`;
  const ask = `Work out ${f(tall('f(x + h) - f(x)', 'h'))} for this function, and cancel the ${f('h')}.`;
  const wrong = [out(a, a, b), out(2 * a, 1, b), out(2 * a, 2 * a, b), out(2 * a, a, b + c), out(a, 2 * a, b)];
  return math(ask, `f(x) = ${poly([a, b, c])}`, right, right, without(wrong, right), why, 'simplest');
}

function limRate(rng) {
  const [a, b, t] = [rng.int(1, 6), rng.int(0, 9), rng.int(1, 8)];
  const right = 2 * a * t + b;
  const rule = f(`s(t) = ${poly([a, b, 0], 't')}`);
  const why = `From ${t} to ${f(`${t} + h`)} seconds, the average speed is ${f(`${right} + ${inFront(a)}h`)}. Let ${f('h')} go to 0.`;
  const when = `${t} second${t === 1 ? '' : 's'}`;
  const ask = `After ${f('t')} seconds, a car has gone ${rule} meters. How fast is it after exactly ${when}, in meters per second?`;
  return length(ask, right, without([a * t * t + b * t, a * t + b, 2 * a * t, 2 * a * t + 2 * b], right), why);
}

function limTangent(rng) {
  const [b, c, from] = [rng.int(-6, 6), rng.int(-9, 9), rng.int(-5, 5)];
  const p = 2 * from + b === 0 ? from + 1 : from;
  const [y, m] = [p * p + b * p + c, 2 * p + b];
  const line = (k, n) => `y = ${poly([k, n]) || 0}`;
  const right = line(m, y - m * p);
  const short = `y = ${poly([m, 0]).slice(0, -1)}${p ? bracket(1, -p) : 'x'} ${nextNumber(y)}`;
  const why = `The slope there is ${f(m)}, and the point is ${f(`(${p}, ${y})`)}. So it's ${f(short)}.`;
  const wrong = [line(m, y), line(m, y + m * p), line(-m, y + m * p), line(m, -y - 1), line(m + 1, y - m * p)];
  const ask = `What is the tangent to this curve at ${f(`x = ${p}`)}? Answer with an equation.`;
  return math(ask, `y = ${poly([1, b, c])}`, right, right, without(wrong, right), why);
}

function limArea(rng) {
  const [a, b, n, atLeft] = [rng.int(1, 5), rng.int(0, 6), rng.int(3, 6), rng.int(0, 1) === 1];
  const heights = Array.from({ length: n + 1 }, (_, k) => a * k * k + b);
  const add = (list) => list.reduce((sum, v) => sum + v, 0);
  const [left, right] = [add(heights.slice(0, -1)), add(heights.slice(1))];
  const [out, other] = atLeft ? [left, right] : [right, left];
  const shown = atLeft ? heights.slice(0, -1) : heights.slice(1);
  const ask = `The stretch from 0 to ${n} is cut into ${n} equal strips. What is the area of the rectangles under this curve, with the heights at the ${atLeft ? 'left' : 'right'} ends?`;
  const why = `Each strip is 1 wide, so add the heights: ${f(`${shown.join(' + ')} = ${out}`)}.`;
  return whole(ask, `y = ${poly([a, 0, b])}`, out, without([other, heights.at(-1), n * heights.at(-1), left + right], out), why);
}

function limDerivative(rng) {
  const [a, b, c, d] = [rng.int(0, 5), nonzero(rng, -7, 7), rng.int(-9, 9), nonzero(rng, -9, 9)];
  const right = poly([3 * a, 2 * b, c]);
  const wrong = [[3 * a, 2 * b, c + d], [a, b, c], [3 * a, b, c], [3 * a, 2 * b, c, 0], [3 * a, 2 * b, c + 1]].map((p) => poly(p)); // prettier-ignore
  const why = `The exponent comes to the front, and then it gets 1 smaller. The ${f(d)} at the end only moves the graph, so it changes no slope.`;
  return math('What is the derivative of this function?', `f(x) = ${poly([a, b, c, d])}`, right, right, without(wrong, right), why);
}

const DERIVATIVE = 'What is the derivative of this function?';
/** The number in front of a letter: nothing for 1, and only the sign for -1. */
const lead = (k) => (k === 1 ? '' : k === -1 ? '-' : String(k));
/** `-3x^4` from -3 and 4. */
const term = (k, n) => (n === 0 ? String(k) : `${lead(k)}x${n > 1 ? `^${n}` : ''}`);
/** `-3/x^4` in TeX, from -3 and 4. */
const overPower = (k, n) => over(k, n === 1 ? 'x' : `x^${n}`);

function derPower(rng) {
  const [a, n, below] = [nonzero(rng, -9, 9), rng.int(2, 8), rng.int(0, 1)];
  if (below === 0) {
    const why = `The ${n} comes to the front, and the exponent gets 1 smaller: ${f(`${inBrackets(a)} ${DOT} ${n}${term(1, n - 1)}`)}.`;
    const right = term(a * n, n - 1);
    const wrong = [term(a * n, n), term(a, n - 1), term(a * n, n + 1), term(a * (n - 1), n - 1)];
    return math(DERIVATIVE, `y = ${term(a, n)}`, right, right, without(wrong, right), why);
  }
  const why = `It's ${f(`${lead(a)}x^{-${n}}`)}. The ${f(-n)} comes to the front, and the exponent gets 1 smaller: ${f(-n - 1)}.`;
  const right = overPower(-a * n, n + 1);
  const wrong = [overPower(-a * n, n - 1), overPower(a * n, n + 1), overPower(-a * n, n), overPower(a, n + 1)];
  return math(DERIVATIVE, `y = ${overPower(a, n)}`, right, `${-a * n}/x^${n + 1}`, without(wrong, right), why);
}

function derSlope(rng) {
  const [a, b, c, d, p] = [rng.int(0, 2), nonzero(rng, -4, 4), rng.int(-9, 9), nonzero(rng, -9, 9), nonzero(rng, -3, 3)];
  const right = 3 * a * p * p + 2 * b * p + c;
  const why = `The derivative is ${f(poly([3 * a, 2 * b, c]))}. Put ${f(p)} into it.`;
  const wrong = [a * p ** 3 + b * p * p + c * p + d, right + d, a * p * p + b * p + c, 0 - right];
  return whole(`How steep is this curve at ${f(`x = ${p}`)}?`, `y = ${poly([a, b, c, d])}`, right, without(wrong, right), why);
}

function derLevel(rng) {
  const [a, p, c] = [nonzero(rng, -5, 5), nonzero(rng, -9, 9), rng.int(-9, 9)];
  const why = `Level means that the slope is 0: ${f(`${poly([2 * a, -2 * a * p])} = 0`)}.`;
  const curve = `y = ${poly([a, -2 * a * p, c])}`;
  return whole(`At which ${f('x')} is this curve level?`, curve, p, without([-p, 2 * p, -2 * a * p, 0], p), why);
}

function derRoot(rng) {
  const [a, r] = [rng.int(1, 9), rng.int(2, 9)];
  const why = `The derivative of the root is ${f(tall(1, '2\\sqrt{x}'))}. At ${f(r * r)}, the root is ${r}, so it's ${f(over(a, 2 * r))}.`;
  const wrong = [
    [a, r],
    [a * r, 1],
    [a, 2 * r * r],
    [2 * r, a],
  ];
  return fractionOf(`How steep is this curve at ${f(`x = ${r * r}`)}?`, `y = ${lead(a)}\\sqrt{x}`, a, 2 * r, wrong, why);
}

function derNumbers(rng) {
  const [u, du, dv, divide] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6), nonzero(rng, -6, 6), rng.int(0, 1)];
  const v = divide ? rng.int(2, 5) : nonzero(rng, -6, 6);
  const [first, second] = [du * v, u * dv];
  const [us, dus, vs, dvs] = [u, du, v, dv].map(inBrackets);
  const given = `u = ${u}, \\quad u' = ${du}, \\quad v = ${v}, \\quad v' = ${dv}`;
  const what = f(divide ? tall('u', 'v') : `u ${DOT} v`);
  const ask = `These are the values and slopes of two functions at one place. What is the slope of ${what} there?`;
  if (divide) {
    const why = `The quotient rule: ${f(tall(`${dus} ${DOT} ${v} - ${us} ${DOT} ${dvs}`, `${v}^2`))}.`;
    const wrong = [
      [second - first, v * v],
      [first + second, v * v],
      [du, dv],
      [first - second, v],
    ];
    return fractionOf(ask, given, first - second, v * v, wrong, why);
  }
  const why = `The product rule: ${f(`${dus} ${DOT} ${vs} + ${us} ${DOT} ${dvs}`)}.`;
  return fractionOf(ask, given, first + second, 1, wholes(du * dv, first - second, du + dv, u * v), why);
}

/** Functions as TeX and as somebody types them, and the same for their derivatives, without the sign. */
const SLOPES = {
  sin: ['\\sin x', 'sin(x)', '\\cos x', 'cos(x)'],
  cos: ['\\cos x', 'cos(x)', '\\sin x', 'sin(x)'],
  e: ['e^x', 'e^x', 'e^x', 'e^x'],
  ln: ['\\ln x', 'ln(x)', '', '1'],
};

function derProduct(rng) {
  const [n, name] = [rng.int(2, 6), rng.pick(['sin', 'cos', 'e', 'ln'])];
  const [tex, plain, other, typed] = SLOPES[name];
  const [sign, flipped] = name === 'cos' ? ['-', '+'] : ['+', '-'];
  const [high, low] = [term(1, n), term(1, n - 1)];
  const isLog = name === 'ln';
  const power = isLog ? low : high;
  const last = power + (other && ` ${other}`);
  const first = `${n}${low} ${tex}`;
  const more = isLog ? ` ${f(`${high} ${DOT} ${tall(1, 'x')}`)} is ${f(low)}.` : '';
  const why = `The product rule: first ${f(high)} changes, and then ${f(tex)}.${more}`;
  const wrong = [first, `${first} ${flipped} ${last}`, `${low} ${tex} ${sign} ${last}`];
  return math(DERIVATIVE, `y = ${high} ${tex}`, `${first} ${sign} ${last}`, `${n}${low}*${plain} ${sign} ${power}*${typed}`, wrong, why);
}

function derQuotient(rng) {
  const [a, from, c, d] = [nonzero(rng, -6, 6), nonzero(rng, -9, 9), rng.int(1, 5), nonzero(rng, -9, 9)];
  const b = a * d === from * c ? from + Math.sign(from) : from;
  const k = a * d - b * c;
  const bottom = `${bracket(c, d)}^2`;
  const right = over(k, bottom);
  const top = `${inBrackets(a)}${bracket(c, d)} - ${c}${bracket(a, b)}`;
  const wrong = [over(-k, bottom), over(k, poly([c, d])), over(a * d + b * c, bottom), frac(a, c)];
  const why = `The top of the quotient rule is ${f(`${top} = ${k}`)}.`;
  return math(DERIVATIVE, `y = ${tall(poly([a, b]), poly([c, d]))}`, right, `${k}/${bottom}`, without(wrong, right), why);
}

function derBracket(rng) {
  const [from, b, n] = [nonzero(rng, -7, 7), nonzero(rng, -9, 9), rng.int(3, 7)];
  const a = abs(from) === 1 ? from * 8 : from;
  const power = (k, m) => `${lead(k)}${bracket(a, b)}${m > 1 ? `^${m}` : ''}`;
  const right = power(a * n, n - 1);
  const why = `The outside gives ${f(power(n, n - 1))}, and the inside gives a factor ${f(a)}.`;
  const wrong = [power(n, n - 1), power(a * n, n), power(-a * n, n - 1), power(a, n - 1)];
  return math(DERIVATIVE, `y = ${power(1, n)}`, right, right, without(wrong, right), why);
}

function derChain(rng) {
  const [a, b, square, name] = [rng.int(2, 9), nonzero(rng, -9, 9), rng.int(0, 1), rng.pick(['sin', 'cos', 'e', 'ln'])];
  const [inside, gear] = square ? [poly([1, 0, b]), '2x'] : [poly([a, b]), String(a)];
  const wave = (sign, front, of, u) => `${sign}${front}\\${of}(${u})`;
  const [tex, right, accept, wrong] = {
    ln: () => {
      const out = tall(gear, inside);
      return [`\\ln(${inside})`, out, `${gear}/(${inside})`, [tall(1, inside), `-${out}`, tall(1, gear)]];
    },
    e: () => {
      const [same, out] = [`e^{${inside}}`, `${gear}e^{${inside}}`];
      return [same, out, `${gear}*e^(${inside})`, [same, `-${out}`, `e^{${gear}}`]];
    },
    sin: () => [wave('', '', 'sin', inside), wave('', gear, 'cos', inside), `${gear}*cos(${inside})`, [wave('', '', 'cos', inside), wave('-', gear, 'cos', inside), wave('', '', 'cos', gear)]], // prettier-ignore
    cos: () => [wave('', '', 'cos', inside), wave('-', gear, 'sin', inside), `-${gear}*sin(${inside})`, [wave('-', '', 'sin', inside), wave('', gear, 'sin', inside), wave('-', '', 'sin', gear)]], // prettier-ignore
  }[name]();
  const why = `Chain rule: take the derivative of the outside, leave the inside, and multiply by the derivative of the inside, ${f(gear)}.`;
  return math(DERIVATIVE, `y = ${tex}`, right, accept, wrong, why);
}

function derGears(rng) {
  const [p, q, m, k, n] = [rng.int(1, 5), rng.int(6, 9), nonzero(rng, -7, 7), nonzero(rng, -7, 7), nonzero(rng, -7, 7)];
  const given = `g(${p}) = ${q}, \\quad g'(${p}) = ${n}, \\quad f'(${p}) = ${k}, \\quad f'(${q}) = ${m}`;
  const product = `f'(${q}) ${DOT} g'(${p}) = ${inBrackets(m)} ${DOT} ${inBrackets(n)}`;
  const why = `The inside is ${q} there, so it's ${f(product)}.`;
  const ask = `What is the slope of ${f('f(g(x))')} at ${f(`x = ${p}`)}?`;
  return whole(ask, given, m * n, without([k * n, m + n, m, m * q], m * n), why);
}

function derWave(rng) {
  const [a, b] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const out = (s, c) => `${lead(c)}\\cos x${tailTerm(s, '\\sin x')}`;
  const right = out(-b, a);
  const why = `The sine becomes ${f('\\cos x')}, and the cosine becomes ${f('-\\sin x')}.`;
  const accept = `${lead(a)}cos(x) ${b > 0 ? '-' : '+'} ${inFront(abs(b))}sin(x)`;
  const curve = `y = ${lead(a)}\\sin x${tailTerm(b, '\\cos x')}`;
  return math(DERIVATIVE, curve, right, accept, without([out(b, a), out(-b, -a), out(b, -a)], right), why);
}

function derCircle(rng) {
  const [a, b, r] = triple(rng, 26);
  const [x, y] = [a * rng.pick([-1, 1]), b * rng.pick([-1, 1])];
  const radius = `The radius has the slope ${f(frac(y, x))}, and the curve is perpendicular to it.`;
  const why = `${f(`2x + 2y ${DOT} y' = 0`)}, so ${f(`y' = -${tall('x', 'y')}`)}. ${radius}`;
  const wrong = [
    [x, y],
    [-y, x],
    [y, x],
  ];
  return fractionOf(`How steep is this circle at the point ${f(`(${x}, ${y})`)}?`, `x^2 + y^2 = ${r * r}`, -x, y, wrong, why);
}

function derInverse(rng) {
  const [a, b, p] = [rng.int(1, 9), nonzero(rng, -9, 9), nonzero(rng, -3, 3)];
  const [q, m] = [p ** 3 + a * p + b, 3 * p * p + a];
  const why = `${f(`f(${p}) = ${q}`)}, and ${f(`f'(${p}) = ${m}`)}. The mirror turns this slope upside down.`;
  const wrong = [
    [m, 1],
    [-1, m],
    [1, 3 * q * q + a],
    [1, p * p + a],
  ];
  return fractionOf(`How steep is the inverse of this function at ${f(`x = ${q}`)}?`, `f(x) = ${poly([1, 0, a, b])}`, 1, m, wrong, why);
}

function derSecond(rng) {
  const [a, b, c, d] = [rng.int(0, 3), nonzero(rng, -5, 5), rng.int(-7, 7), rng.int(-9, 9)];
  const [first, right] = [poly([4 * a, 3 * b, 2 * c, d]), poly([12 * a, 6 * b, 2 * c])];
  const near = [[12 * a, 6 * b, 2 * c + d + 1], [4 * a, 3 * b, 2 * c], [24 * a, 6 * b], [12 * a, 6 * b, c + 1]]; // prettier-ignore
  const wrong = without([first, ...near.map((p) => poly(p))], right);
  const why = `The first derivative is ${f(first)}. Take the derivative of that once more.`;
  return math('What is the second derivative of this function?', `f(x) = ${poly([a, b, c, d, 0])}`, right, right, wrong, why);
}

function derStop(rng) {
  const [t, b] = [rng.int(2, 9), rng.int(1, 5)];
  const v = 2 * b * t;
  const rule = f(`s(t) = ${v}t - ${inFront(b)}t^2`);
  const why = `The speed is ${f(`${v} - ${2 * b}t`)}, and it's 0 at ${f(`t = ${t}`)}.`;
  const ask = `A car brakes. After ${f('t')} seconds, it has gone ${rule} meters. After how many seconds does it stop?`;
  return length(ask, t, without([2 * t, v, b * t * t, t + 1], t), why);
}

function extSlope(rng) {
  const p = rng.int(-6, 4);
  const q = p + rng.int(2, 6);
  const rising = rng.int(0, 1);
  const k = rising ? 2 : -2;
  const curve = poly([k, (0 - 3 * k * (p + q)) / 2, 3 * k * p * q, 0]);
  const right = `${p} < x < ${q}`;
  const wrong = [`x < ${p}`, `x > ${q}`, `${0 - q} < x < ${0 - p}`, `${p - 1} < x < ${q + 1}`, `${p} < x < ${q + 2}`];
  const [word, signs] = rising ? ['fall', 'below'] : ['climb', 'above'];
  const slope = p && q ? `${3 * k}${bracket(1, -p)}${bracket(1, -q)}` : poly([3 * k, -3 * k * (p + q), 3 * k * p * q]);
  const why = `The derivative is ${f(slope)}. It's ${signs} 0 between ${f(p)} and ${f(q)}.`;
  return math(`Where does this function ${word}?`, `f(x) = ${curve}`, right, right, without(wrong, right), why);
}

function extPlace(rng) {
  const p = rng.int(-6, 4);
  const q = p + 2 * rng.int(1, 3);
  const [hill, c] = [rng.int(0, 1), rng.int(-9, 9)];
  const [right, other] = hill ? [p, q] : [q, p];
  const [word, turn] = hill ? ['hill', 'from + to -'] : ['valley', 'from - to +'];
  const why = `The derivative is 0 at ${f(p)} and ${f(q)}. At ${f(right)}, its sign changes ${turn}.`;
  const curve = `f(x) = ${poly([2, -3 * (p + q), 6 * p * q, c])}`;
  return whole(`At which ${f('x')} does this function have its ${word}?`, curve, right, without([other, (p + q) / 2, 0 - right, c], right), why);
}

function extHeight(rng) {
  const [p, c, hill] = [rng.int(1, 4), rng.int(-9, 9), rng.int(0, 1)];
  const [at, size, word] = hill ? [-p, 2 * p ** 3, 'hill'] : [p, -2 * p ** 3, 'valley'];
  const why = `The ${word} is at ${f(`x = ${at}`)}. Put that into ${f('f')}, not into ${f("f'")}.`;
  const curve = `f(x) = ${poly([1, 0, -3 * p * p, c])}`;
  return whole(`What is the value of this function at its ${word}?`, curve, c + size, without([c - size, at, 0, c], c + size), why);
}

function extInflection(rng) {
  const [p, b, c] = [nonzero(rng, -6, 6), rng.int(-9, 9), rng.int(-9, 9)];
  const why = `The second derivative is ${f(poly([6, -6 * p]))}. It changes its sign at ${f(p)}.`;
  const curve = `y = ${poly([1, -3 * p, b, c])}`;
  return whole(`At which ${f('x')} is the inflection point of this curve?`, curve, p, without([-p, 3 * p, 2 * p, 0], p), why);
}

function extBend(rng) {
  const [p, up, c] = [rng.int(1, 5), rng.int(0, 1), rng.int(-9, 9)];
  const k = up ? -1 : 1;
  const right = `-${p} < x < ${p}`;
  const wrong = [`x > ${p}`, `x < -${p}`, `-${2 * p} < x < ${2 * p}`, 'x < 0'];
  const why = `The second derivative is ${f(poly([12 * k, 0, -12 * k * p * p]))}. It's ${up ? 'above' : 'below'} 0 between ${f(-p)} and ${f(p)}.`;
  const curve = `y = ${poly([k, 0, -6 * k * p * p, 0, c])}`;
  return math(`Where does this curve bend ${up ? 'upward' : 'downward'}?`, curve, right, right, wrong, why);
}

function extEnds(rng) {
  const [p, left, more, c, largest] = [nonzero(rng, -4, 4), rng.int(1, 3), rng.int(1, 3), rng.int(-9, 9), rng.int(0, 1)];
  const [a, b] = [p - left, p + left + more];
  const at = (x) => x * x - 2 * p * x + c;
  const right = largest ? at(b) : at(p);
  const values = [a, p, b].map((x) => f(`f(${x}) = ${at(x)}`));
  const why = `It's level at ${f(`x = ${p}`)}. Compare: ${values[0]}, ${values[1]} and ${values[2]}.`;
  const ask = `What is the ${largest ? 'largest' : 'smallest'} value of this function from ${f(a)} to ${f(b)}?`;
  const wrong = [at(a), largest ? at(p) : at(b), largest ? b : p, c];
  return whole(ask, `f(x) = ${poly([1, -2 * p, c])}`, right, without(wrong, right), why);
}

function extMean(rng) {
  const [a, k, b] = [nonzero(rng, -3, 3), rng.int(-5, 4), nonzero(rng, -9, 9)];
  const end = k + rng.int(1, 6);
  const slope = a * (k + end) + b;
  const why = `The average slope is ${f(slope)}, and the slope is ${f(poly([2 * a, b]))}. For a parabola, the place is always in the middle.`;
  const ask = `At which ${f('x')} between ${f(k)} and ${f(end)} does this function have its average slope from ${f(k)} to ${f(end)}?`;
  return fractionOf(ask, `f(x) = ${poly([a, b, 0])}`, k + end, 2, [[end - k, 2], ...wholes(slope, k, end)], why);
}

function extProduct(rng) {
  const [k, river] = [rng.int(3, 20), rng.int(0, 1)];
  if (river) {
    const why = `With the sides ${f('x')} and ${f(`${4 * k} - 2x`)}, the area is ${f(`${4 * k}x - 2x^2`)}. The best ${f('x')} is ${k}.`;
    const ask = `You have ${4 * k} m of fence for a rectangular field at a river. The river side needs no fence. How large can the field be, in m²?`;
    return length(ask, 2 * k * k, without([k * k, 4 * k * k, 4 * k, k], 2 * k * k), why);
  }
  const why = `The product is ${f(`x(${2 * k} - x)`)}, and its derivative ${f(`${2 * k} - 2x`)} is 0 at ${k}.`;
  const wrong = [2 * k, 2 * k * k, k * (k - 1), k * k - 4];
  return length(`Two numbers add up to ${2 * k}. How large can their product be?`, k * k, without(wrong, k * k), why);
}

function extBox(rng) {
  const [k, volume] = [rng.int(1, 6), rng.int(0, 1)];
  const side = 6 * k;
  const start = `You cut a square from each corner of a sheet of ${side} cm by ${side} cm and fold up the sides.`;
  const [rule, slope] = [f(`V(x) = x(${side} - 2x)^2`), f(`V'(x) = (${side} - 2x)(${side} - 6x)`)];
  const why = `The volume is ${rule}, and ${slope}. So the best cut is ${k} cm, a sixth of the side.`;
  if (volume) {
    const right = 16 * k ** 3;
    return length(`${start} How much can the box hold at most, in cm³?`, right, without([k * side * side, 4 * k * k, 8 * k ** 3, 27 * k ** 3], right), why);
  }
  const ask = `${start} How large should the squares be so that the box holds as much as possible? Answer in cm.`;
  return length(ask, k, without([2 * k, 3 * k, 6 * k, 4 * k], k), why);
}

function extPrice(rng) {
  const [b, p, income] = [rng.pick([5, 10, 20, 25, 50]), rng.int(2, 12), rng.int(0, 1)];
  const a = 2 * b * p;
  const why = `The income is ${f(`p(${a} - ${b}p)`)}. Its derivative ${f(`${a} - ${2 * b}p`)} is 0 at ${p}.`;
  const start = `At a price of ${f('p')} dollars, a shop sells ${f(`${a} - ${b}p`)} pieces.`;
  if (income) {
    const right = b * p * p;
    return length(`${start} How much can it take in at most, in dollars?`, right, without([a * p, a, 2 * b * p * p, p], right), why);
  }
  return length(`${start} Which price brings in the most, in dollars?`, p, without([2 * p, a, b * p, p + 1], p), why);
}

function extGrow(rng) {
  const [s, r, cube] = [rng.int(2, 9), rng.int(2, 5), rng.int(0, 1)];
  const [thing, what, unit, right] = cube ? ['cube', 'volume', 'cm³', 3 * s * s * r] : ['square', 'area', 'cm²', 2 * s * r];
  const rule = cube ? `3s^2 ${DOT} s' = 3 ${DOT} ${s}^2 ${DOT} ${r}` : `2s ${DOT} s' = 2 ${DOT} ${s} ${DOT} ${r}`;
  const ask = `The side of a ${thing} grows by ${r} cm per second. How fast does its ${what} grow when the side is ${s} cm, in ${unit} per second?`;
  const wrong = [right / r, s * s * r, cube ? s ** 3 : s * s, right + r];
  return length(ask, right, without(wrong, right), `Take the derivative by the time: ${f(rule)}.`);
}

function extLadder(rng) {
  const [a, b, c] = triple(rng, 26);
  const r = rng.int(1, 3);
  const foot = `Its foot ${f('x')} slides away from the wall by ${r} m per second.`;
  const ask = `A ladder leans against a wall. ${foot} What is ${f("y'")}, the speed of its top, when ${f(`x = ${a}`)}?`;
  const rule = f(`2x ${DOT} x' + 2y ${DOT} y' = 0`);
  const why = `${rule}, and at this moment ${f(`y = ${b}`)}. So ${f(`y' = -${tall(`${a} ${DOT} ${r}`, b)}`)}.`;
  const wrong = [
    [a * r, b],
    [-b * r, a],
    [-r, 1],
    [-a * r, c],
  ];
  return fractionOf(ask, `x^2 + y^2 = ${c * c}`, -a * r, b, wrong, why);
}

function extEstimate(rng) {
  const [n, d] = [rng.int(2, 12), nonzero(rng, -3, 3)];
  const about = f(`${n} ${d < 0 ? '-' : '+'} ${over(abs(d), 2 * n)}`);
  const why = `The slope of the root at ${f(n * n)} is ${f(over(1, 2 * n))}. So it's about ${about}.`;
  const wrong = [
    [2 * n * n - d, 2 * n],
    [n * n + d, n],
    [n + d, 1],
    [2 * n * n + d, 4 * n],
  ];
  const ask = `Use the tangent at ${f(`x = ${n * n}`)}. About how large is this root? Answer with a fraction.`;
  return fractionOf(ask, `\\sqrt{${n * n + d}}`, 2 * n * n + d, 2 * n, wrong, why);
}

function extNewton(rng) {
  const [s, d] = [rng.int(2, 6), nonzero(rng, -3, 3)];
  const a = s * s + d;
  const why = `${f(`${s} - ${tall(`${s}^2 - ${a}`, `2 ${DOT} ${s}`)}`)}. The next guess is where the tangent meets the axis.`;
  const wrong = [
    [3 * s * s - a, 2 * s],
    [s * s - a, 2 * s],
    [s * s + a, s],
    [a, 1],
  ];
  const ask = `Start at ${f(`x = ${s}`)} and take one step of Newton's method. Where do you land?`;
  return fractionOf(ask, `f(x) = x^2 - ${a}`, s * s + a, 2 * s, wrong, why);
}

function extFight(rng) {
  const [a, b, top, low] = [rng.int(1, 9), rng.int(2, 9), rng.int(0, 2), rng.int(0, 1)];
  const above = [`\\sin(${inFront(a)}x)`, `e^{${inFront(a)}x} - 1`, `\\ln(1 + ${inFront(a)}x)`][top];
  const below = [`${b}x`, `\\sin(${b}x)`][low];
  const why = `Zero over zero, so the slopes at 0 decide: ${a} above and ${b} below.`;
  return fractionOf('What is this limit?', `\\lim_{x \\to 0} ${tall(above, below)}`, a, b, [[b, a], ...wholes(0, 1, a, a * b)], why);
}

function extMarginal(rng) {
  const [fixed, a, b, x] = [100 * rng.int(1, 9), rng.int(2, 20), rng.int(1, 5), rng.int(2, 20)];
  const right = a + 2 * b * x;
  const why = `The derivative is ${f(poly([2 * b, a]))}. The ${fixed} don't matter for one more piece.`;
  const ask = `Making ${f('x')} pieces costs this many dollars. About how much does one more piece cost when you already make ${x}? Use the derivative.`;
  const wrong = [a + b * x, right + fixed, 2 * b * x, fixed + a * x + b * x * x];
  return whole(ask, `C(x) = ${poly([b, a, fixed])}`, right, without(wrong, right), why);
}

function extProfit(rng) {
  const [k, b, m, fixed] = [rng.int(5, 40), rng.int(2, 30), rng.int(1, 3), 10 * rng.int(1, 20)];
  const a = b + 2 * m * k;
  const given = `R(x) = ${poly([-m, a, 0])}, \\qquad C(x) = ${poly([b, fixed])}`;
  const why = `Marginal revenue equals marginal cost: ${f(`${poly([-2 * m, a])} = ${b}`)}.`;
  const ask = `This is what ${f('x')} pieces bring in, and what they cost. For how many pieces is the profit the largest?`;
  return whole(ask, given, k, without([2 * k, Math.floor(a / (2 * m)), b, fixed], k), why);
}

const INTEGRAL = 'What is this integral?';
/** An integral without limits. The answers need a + C, and any letter works for it. */
const family = (tex, right, accept, wrong, why) =>
  math(
    INTEGRAL,
    `\\int ${tex} \\, dx`,
    `${right} + C`,
    `${accept} + C`,
    without(wrong, right).map((w) => `${w} + C`),
    why,
    'general',
  );
const between = (a, b, tex, letter = 'x') => `\\int_{${a}}^{${b}} ${tex} \\, d${letter}`;

function intPoly(rng) {
  const [a, b, c] = [nonzero(rng, -4, 4), nonzero(rng, -6, 6), nonzero(rng, -9, 9)];
  const right = poly([a, b, c, 0]);
  const why = `Term by term: the exponent gets 1 bigger, and then you divide by it. For the first one: ${f(`${over(3 * a, 3)}x^3`)}.`;
  const wrong = [poly([3 * a, 2 * b, c, 0]), poly([6 * a, 2 * b]), poly([a, b, c]), poly([a, 2 * b, c, 0])];
  return family(`(${poly([3 * a, 2 * b, c])})`, right, right, wrong, why);
}

function intPower(rng) {
  const [n, m] = [rng.int(2, 6), rng.int(1, 6)];
  const k = m * (n - 1);
  const why = `It's ${f(`${inFront(k)}x^{-${n}}`)}. The exponent becomes ${f(1 - n)}, and you divide by that.`;
  const wrong = [overPower(m, n - 1), overPower(-m, n + 1), overPower(-k * n, n + 1), overPower(-k, n - 1), overPower(k, n + 1)];
  return family(overPower(k, n), overPower(-m, n - 1), `-${m}/${term(1, n - 1)}`, wrong, why);
}

function intKnown(rng) {
  const [a, b, type] = [rng.int(1, 9), rng.int(2, 9), rng.int(0, 2)];
  const k = inFront(a);
  if (type === 0) {
    const why = `${f('\\sin x')} is the slope of ${f('-\\cos x')}, and ${f('\\cos x')} is the slope of ${f('\\sin x')}.`;
    const wrong = [`${k}\\cos x + ${b}\\sin x`, `${k}\\cos x - ${b}\\sin x`, `-${k}\\cos x - ${b}\\sin x`];
    return family(`(${k}\\sin x + ${b}\\cos x)`, `-${k}\\cos x + ${b}\\sin x`, `-${k}cos(x) + ${b}sin(x)`, wrong, why);
  }
  if (type === 1) {
    const why = `${f('e^x')} stays as it is, and ${f(`${2 * b}x`)} becomes ${f(`${b}x^2`)}.`;
    const wrong = [`${k}e^x + ${2 * b}`, `${k}xe^x + ${b}x^2`, `${k}e^x + ${2 * b}x^2`];
    return family(`(${k}e^x + ${2 * b}x)`, `${k}e^x + ${b}x^2`, `${k}e^x + ${b}x^2`, wrong, why);
  }
  const why = `The slope of ${f('\\ln|x|')} is ${f(tall(1, 'x'))}, and a number ${b} becomes ${f(`${b}x`)}.`;
  const wrong = [`-${tall(a, 'x^2')} + ${b}x`, `${k}\\ln|x| + ${b}`, `${tall(a, 'x^2')} + ${b}x`];
  return family(`\\left(${tall(a, 'x')} + ${b}\\right)`, `${k}\\ln|x| + ${b}x`, `${k}ln(abs(x)) + ${b}x`, wrong, why);
}

function intStart(rng) {
  const [a, b, p, v] = [nonzero(rng, -4, 4), nonzero(rng, -6, 6), rng.int(-3, 3), rng.int(-9, 9)];
  const c = v - a * p * p - b * p;
  const end = p + rng.int(1, 3);
  const right = a * end * end + b * end + c;
  const known = `F(${p}) = ${v}`;
  const why = `First the family, ${f(`F(x) = ${poly([a, b, 0])} + C`)}. From ${f(known)} you get ${f(`C = ${c}`)}. Then put in ${f(end)}.`;
  const wrong = without([right - c, right - c + v, 2 * a * end + b, v], right);
  return whole(`What is ${f(`F(${end})`)}?`, `F'(x) = ${poly([2 * a, b])}, \\qquad ${known}`, right, wrong, why);
}

function intFall(rng) {
  const s = rng.int(1, 4);
  const t = s + rng.int(1, 4);
  const [speed, start] = [5 * (t - s), 5 * t * s];
  const why = `The speed is ${f(`-10t + ${speed}`)} and the height is ${f(`-5t^2 + ${speed}t + ${start} = -5(t - ${t})(t + ${s})`)}.`;
  const thrown = `A ball is thrown up from a height of ${start} m, at ${speed} m per second.`;
  const ask = `${thrown} Gravity makes its speed 10 m per second smaller every second. After how many seconds does it hit the ground?`;
  return length(ask, t, without([s, t - s, 2 * t, t + s], t), why);
}

function intStrips(rng) {
  const [n, c, left] = [rng.int(3, 6), rng.int(0, 5), rng.int(0, 1)];
  const total = (list) => list.reduce((sum, h) => sum + h, 0);
  const heights = Array.from({ length: n + 1 }, (_, k) => k * k + c);
  const [used, others] = left ? [heights.slice(0, -1), heights.slice(1)] : [heights.slice(1), heights.slice(0, -1)];
  const right = total(used);
  const why = `Each strip is 1 wide, so add the heights: ${f(used.join(' + '))}.`;
  const start = `Cut the area under this curve from 0 to ${n} into ${n} strips.`;
  const ask = `${start} Each rectangle is as high as the curve at its ${left ? 'left' : 'right'} end. How large are they together?`;
  return whole(ask, `y = ${poly([1, 0, c])}`, right, without([total(others), total(heights), right - c], right), why);
}

function intCut(rng) {
  const [a, first, both, flip] = [rng.int(-3, 3), nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(0, 1)];
  const b = a + rng.int(1, 4);
  const c = b + rng.int(1, 4);
  const right = flip ? first - both : both - first;
  const given = `${between(a, b, 'f(x)')} = ${first}, \\qquad ${between(a, c, 'f(x)')} = ${both}`;
  const start = `The parts from ${f(a)} to ${f(b)} and from ${f(b)} to ${f(c)} make the whole, so the second one is ${f(both - first)}.`;
  const asked = flip ? between(c, b, 'f(x)') : between(b, c, 'f(x)');
  const wrong = without([0 - right, first + both, 0 - first - both], right);
  return whole(`What is ${f(asked)}?`, given, right, wrong, `${start}${flip ? ' Swapped limits change the sign.' : ''}`);
}

function intMultiple(rng) {
  const [a, width, m, k, c] = [rng.int(-4, 4), rng.int(2, 6), nonzero(rng, -9, 9), rng.int(2, 5), rng.int(1, 9)];
  const b = a + width;
  const right = k * m + c * width;
  const rule = f(`${k} ${DOT} ${inBrackets(m)} + ${c} ${DOT} ${width}`);
  const why = `The ${k} waits outside, and the ${c} makes a rectangle that is ${width} wide: ${rule}.`;
  const ask = `What is ${f(between(a, b, `(${k}f(x) + ${c})`))}?`;
  return whole(ask, `${between(a, b, 'f(x)')} = ${m}`, right, without([k * m + c, k * m, k * (m + c), k * m + c * b], right), why);
}

function intMirror(rng) {
  const [a, p, q, c] = [rng.int(1, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const right = 2 * a * c;
  const left = `What is left is a rectangle with the width ${2 * a}: ${f(`${2 * a} ${DOT} ${inBrackets(c)}`)}.`;
  const why = `The odd powers cancel, because the limits are ${f(-a)} and ${f(a)}. ${left}`;
  return whole(INTEGRAL, between(-a, a, `(${poly([p, 0, q, c])})`), right, without([0, a * c, -right, c], right), why);
}

function intTriangles(rng) {
  const [p, more, size] = [rng.int(1, 6), rng.int(1, 6), rng.int(0, 1)];
  const b = p + more;
  const [left, right] = [p * p, more * more];
  const parts = f(`${frac(left, 2)} ${size ? '+' : '-'} ${frac(right, 2)}`);
  const note = size ? 'With the absolute value, both count as positive.' : 'The one below the axis counts as negative.';
  const [top, other] = size ? [left + right, left - right] : [left - right, left + right];
  const wrong = [
    [other, 2],
    [0 - top, 2],
    [top, 1],
    [b * b, 2],
  ];
  return fractionOf(INTEGRAL, between(0, b, size ? `|${p} - x|` : `(${p} - x)`), top, 2, wrong, `Two triangles, cut at ${p}: ${parts}. ${note}`);
}

// A function of t as TeX and as text, and the exponent of t in it.
const EDGES = [
  [(x) => `\\cos(${x})`, (x) => `cos(${x})`, 2],
  [(x) => `\\sin(${x})`, (x) => `sin(${x})`, 1],
  [(x) => `e^{${x}}`, (x) => `e^(${x})`, 2],
  [(x) => `\\sqrt{1 + ${x}}`, (x) => `sqrt(1 + ${x})`, 3],
];

function intEdge(rng) {
  const [a, n, flip, type] = [rng.int(0, 5), rng.int(1, 4), rng.int(0, 1), rng.int(0, 3)];
  const [tex, text, power] = EDGES[type];
  const inside = tex(power === 1 ? 't' : `t^${power}`);
  const [edge, all, front] = [term(1, n), term(1, n * power), n === 1 ? '' : term(n, n - 1)];
  const [sign, turned] = flip ? ['-', ''] : ['', '-'];
  const right = `${sign}${front}${tex(all)}`;
  const why = [`The area grows as fast as the curve is high at its edge, ${f(edge)}.`];
  if (front) why.push(`The chain rule adds the factor ${f(front)}.`);
  if (flip) why.push(`${f('x')} is at the bottom, so there is a minus sign.`);
  const wrong = [
    `${turned}${front}${tex(all)}`,
    `${sign}${tex(all)}`,
    `${sign}${front}${tex(term(1, power))}`,
    `${turned}${tex(all)}`,
    `${sign}${n + 1}${tex(all)}`,
    `${sign}x${tex(all)}`,
  ];
  const given = flip ? between(edge, a, inside, 't') : between(a, edge, inside, 't');
  const accept = `${sign}${front ? `${front}*` : ''}${text(all)}`;
  return math('What is this derivative?', `\\frac{d}{dx} ${given}`, right, accept, without(wrong, right), why.join(' '));
}

function intValue(rng) {
  const [a, b, c, low] = [rng.int(-3, 3), nonzero(rng, -5, 5), rng.int(-9, 9), rng.int(-2, 2)];
  const high = low + rng.int(1, 3);
  const value = (x) => a * x ** 3 + b * x * x + c * x + 0;
  const slope = (x) => 3 * a * x * x + 2 * b * x + c;
  const right = value(high) - value(low);
  const why = `${f(`F(x) = ${poly([a, b, c, 0])}`)}, and ${f(`F(${high}) - F(${low}) = ${value(high)} - ${inBrackets(value(low))}`)}.`;
  const wrong = without([value(high) + value(low), 0 - right, slope(high) - slope(low), value(high)], right);
  return whole(INTEGRAL, between(low, high, `(${poly([3 * a, 2 * b, c])})`), right, wrong, why);
}

function intLog(rng) {
  const [m, a, k] = [rng.int(1, 6), rng.int(1, 6), rng.int(2, 7)];
  const front = inFront(m);
  const ln = (n) => `${front}\\ln ${n}`;
  const why = `The antiderivative is ${f(`${front}\\ln|x|`)}, and ${f(`${ln(k * a)} - ${ln(a)} = ${ln(over(k * a, a))}`)}.`;
  const wrong = without([ln(k * a), ln(k * a - a), `${m + 1}\\ln ${k}`, `-${ln(k)}`], ln(k));
  return math(INTEGRAL, between(a, k * a, tall(m, 'x')), ln(k), `${front}ln(${k})`, wrong, why);
}

function intInside(rng) {
  const [a, b, type] = [rng.int(2, 9), rng.int(0, 9), rng.int(0, 2)];
  const inside = poly([a, b]);
  const [given, up, typed, down] = [
    [`\\cos(${inside})`, `\\sin(${inside})`, `sin(${inside})`, ''],
    [`\\sin(${inside})`, `\\cos(${inside})`, `cos(${inside})`, '-'],
    [`e^{${inside}}`, `e^{${inside}}`, `e^(${inside})`, ''],
  ][type];
  const part = tall(1, a);
  const why = `The slope of the inside, ${f(inside)}, is ${a}. So divide by ${a}.`;
  const wrong = [`${down}${a}${up}`, `${down}${up}`, `${down ? '' : '-'}${part}${up}`];
  return family(given, `${down}${part}${up}`, `${down}${typed}/${a}`, wrong, why);
}

function intSwap(rng) {
  const [p, c, n, m] = [rng.int(2, 4), nonzero(rng, -9, 9), rng.int(2, 6), rng.int(1, 3)];
  const inside = poly([1, ...Array(p - 1).fill(0), c]);
  const swapped = f(`\\int ${m * (n + 1)}u^${n} \\, du = ${inFront(m)}u^${n + 1} + C`);
  const why = `With ${f(`u = ${inside}`)} and ${f(`du = ${term(p, p - 1)}\\, dx`)}, it's ${swapped}.`;
  const right = `${inFront(m)}(${inside})^${n + 1}`;
  const wrong = [`${m * (n + 1)}(${inside})^${n + 1}`, `${inFront(m)}(${inside})^${n}`, `${term(m, p)}(${inside})^${n + 1}`, `${p * m}(${inside})^${n + 1}`];
  return family(`${term(p * m * (n + 1), p - 1)}(${inside})^${n}`, right, right, wrong, why);
}

function intLimits(rng) {
  const [b, c, k] = [rng.int(1, 4), rng.int(1, 9), rng.int(1, 3)];
  const high = b * b + c;
  const right = k * (high * high - c * c);
  const swapped = f(`${between(c, high, `${2 * k}u`, 'u')} = ${inFront(k)}(${high}^2 - ${c}^2)`);
  const why = `With ${f(`u = x^2 + ${c}`)}, the limits become ${c} and ${high}: ${swapped}.`;
  const wrong = without([k * b * b, 2 * right, k * high * high, k * (b * b - c * c)], right);
  return whole(INTEGRAL, between(0, b, `${4 * k}x(x^2 + ${c})`), right, wrong, why);
}

function intArea(rng) {
  const [p, w] = [rng.int(-4, 3), rng.int(1, 6)];
  const q = p + w;
  const line = poly([p + q, 0 - p * q]);
  const height = line === '0' ? '(-x^2)' : `(${line} - x^2)`;
  const why = `They meet at ${f(p)} and ${f(q)}, and the line is above the parabola there: ${f(between(p, q, height))}.`;
  const wrong = [
    [w ** 3, 3],
    [w ** 3, 2],
    [w * w, 6],
    [-(w ** 3), 6],
  ];
  return fractionOf('How large is the area between these two curves?', `y = x^2, \\qquad y = ${line}`, w ** 3, 6, wrong, why);
}

function intAverage(rng) {
  const [a, b, k] = [rng.int(1, 3), nonzero(rng, -6, 6), rng.int(2, 5)];
  const all = a * k ** 3 + b * k * k;
  const right = a * k * k + b * k;
  const wrong = without([all, Math.floor((3 * a * k * k + 2 * b * k) / 2), 3 * a * k + 2 * b, 6 * a * k + 2 * b], right);
  const ask = `What is the average value of this function from 0 to ${k}?`;
  return whole(ask, `f(x) = ${poly([3 * a, 2 * b, 0])}`, right, wrong, `The integral is ${f(all)}. Divide it by the width, ${k}.`);
}

function intTank(rng) {
  const [start, a, b, t] = [10 * rng.int(1, 9), rng.int(2, 12), rng.int(1, 5), rng.int(2, 6)];
  const come = a * t + b * t * t;
  const rate = poly([2 * b, a], 't');
  const why = `${f(`${between(0, t, `(${rate})`, 't')} = ${come}`)} liters run in, and ${start} were there before.`;
  const ask = `A tank holds ${start} liters. Water runs in at this many liters per minute. How many liters are in it after ${t} minutes?`;
  const right = start + come;
  return whole(ask, `r(t) = ${rate}`, right, without([come, start + t * (a + 2 * b * t), start + a + 2 * b * t, start + a * t], right), why);
}

function intWalk(rng) {
  const [p, more, far] = [rng.int(1, 5), rng.int(1, 5), rng.int(0, 1)];
  const end = p + more;
  const [on, back] = [p * p, more * more];
  const start = `You walk along a street with this velocity, in meters per second, from ${f('t = 0')} to ${f(`t = ${end}`)}.`;
  const ask = far ? 'How many meters do you walk altogether?' : 'How many meters from the start are you then? Behind the start counts as negative.';
  const why = `Until ${f(`t = ${p}`)} you walk ${on} m forward, and then ${back} m back. ${far ? 'Both count.' : 'The way back is subtracted.'}`;
  const [right, other] = far ? [on + back, on - back] : [on - back, on + back];
  return whole(`${start} ${ask}`, `v(t) = ${2 * p} - 2t`, right, without([other, on, back, 2 * p - 2 * end], right), why);
}

const spun = (b, axis) => `The area between this curve and the x-axis, from 0 to ${b}, spins around the ${axis}-axis. How large is the volume?`;
const INF = '\\infty';

/** `(2x - 3)e^x` as TeX and as somebody types it. */
function timesE(...coefs) {
  const p = poly(coefs);
  return [p.includes(' ') ? `(${p})e^x` : `${p}e^x`, `(${p})*e^x`];
}

function itgExp(rng) {
  const [a, b] = [nonzero(rng, -5, 5), nonzero(rng, -9, 9)];
  const [given] = timesE(a, b);
  const [right, accept] = timesE(a, b - a);
  const left = f(`${given} - \\int ${a === -1 ? '-' : inFront(a)}e^x \\, dx`);
  const why = `By parts. ${f(poly([a, b]))} gets the derivative, and ${f('e^x')} stays as it is: ${left}.`;
  const wrong = [timesE(a, b + a)[0], given, timesE(a, b - 2 * a)[0], timesE(2 * a, b)[0], timesE(a, b + 2 * a)[0]];
  return family(given, right, accept, wrong, why);
}

function itgWave(rng) {
  const [m, k, cosine] = [rng.int(1, 4), rng.int(1, 4), rng.int(0, 1)];
  const x = `${inFront(k)}x`;
  const [name, other, sign] = cosine ? ['cos', 'sin', ''] : ['sin', 'cos', '-'];
  const [first, second] = [`${inFront(m * k)}x\\${other} ${x}`, `${inFront(m)}\\${name} ${x}`];
  const why = `By parts. The ${f('x')} gets the derivative and goes away, and ${f(`\\${name} ${x}`)} is integrated twice.`;
  const wrong = [
    `${cosine ? '-' : ''}${first} + ${second}`,
    `${sign}${first} - ${second}`,
    `${sign}${first}`,
    `${sign}${inFront(m * k * k)}x\\${other} ${x} + ${second}`,
  ];
  const accept = `${sign}${m * k}x*${other}(${x}) + ${inFront(m)}${name}(${x})`;
  return family(`${inFront(m * k * k)}x\\${name} ${x}`, `${sign}${first} + ${second}`, accept, wrong, why);
}

function itgLn(rng) {
  const [n, m] = [rng.int(0, 5), rng.int(1, 4)];
  const k = n + 1;
  const front = n === 0 ? inFront(m) : term(m * k * k, n);
  const [first, last] = [term(m * k, k), term(m, k)];
  const start = `By parts. ${f('\\ln x')} gets the derivative, and ${f(front || '1')} is integrated to ${f(first)}.`;
  const wrong = [
    `${first}\\ln x + ${last}`,
    `${first}\\ln x`,
    `${first}\\ln x - ${first}`,
    `${last}\\ln x - ${last}`,
    term(m * k, n),
    `${term(m * k, k + 1)}\\ln x - ${last}`,
  ];
  const why = `${start} That leaves ${f(`\\int ${term(m * k, n)} \\, dx`)}.`;
  return family(`${front}\\ln x`, `${first}\\ln x - ${last}`, `${first}*ln(x) - ${last}`, wrong, why);
}

function itgTwice(rng) {
  const [a, b, c] = [rng.int(1, 3), nonzero(rng, -6, 6), rng.int(-6, 6)];
  const [given] = timesE(a, b, c);
  const [right, accept] = timesE(a, b - 2 * a, c - b + 2 * a);
  const signs = f(`(${poly([a, b, c])}) - (${poly([2 * a, b])}) + ${2 * a}`);
  const why = `By parts, twice. The derivatives of the polynomial get the signs plus, minus, plus: ${signs}.`;
  const wrong = [timesE(a, b + 2 * a, c + b + 2 * a)[0], timesE(a, b - 2 * a, c - b)[0], given, timesE(a, b - 2 * a, c)[0], timesE(a, b - a, c - b + a)[0]];
  return family(given, right, accept, wrong, why);
}

function itgOdd(rng) {
  const [m, n, cosine, cube] = [rng.int(1, 5), rng.int(2, 6), rng.int(0, 1), rng.int(0, 1)];
  const [name, other] = cosine ? ['cos', 'sin'] : ['sin', 'cos'];
  const k = inFront(m);
  if (cube) {
    const [up, down, not] = cosine ? ['', '-', '+'] : ['-', '+', '-'];
    const [first, last] = [`${up}${3 * m}\\${other} x`, `${k}\\${other}^3 x`];
    const wrong = [
      `${first} ${not} ${last}`,
      `${cosine ? '-' : ''}${3 * m}\\${other} x ${not} ${last}`,
      `${3 * m}\\${name}^4 x`,
      `${first} ${down} ${3 * m}\\${other}^3 x`,
    ];
    const turned = f(`\\${name}^2 x = 1 - \\${other}^2 x`);
    const why = `Split off one ${cosine ? 'cosine' : 'sine'}, and turn the other two around: ${turned}. Then ${f(`u = \\${other} x`)}.`;
    return family(`${3 * m}\\${name}^3 x`, `${first} ${down} ${last}`, `${up}${3 * m}${other}(x) ${down} ${inFront(m)}${other}(x)^3`, wrong, why);
  }
  const sign = cosine ? '-' : '';
  const why = `With ${f(`u = \\${name} x`)}, the ${f(`\\${other} x`)} is ${cosine ? 'minus ' : ''}its slope, so it's a power of u.`;
  const wrong = [
    `${cosine ? '' : '-'}${k}\\${name}^${n + 1} x`,
    `${sign}${m * (n + 1)}\\${name}^${n + 1} x`,
    `${sign}${k}\\${other}^${n + 1} x`,
    `${sign}${k}\\${name}^${n} x`,
  ];
  return family(`${m * (n + 1)}\\${name}^${n} x \\${other} x`, `${sign}${k}\\${name}^${n + 1} x`, `${sign}${k}${name}(x)^${n + 1}`, wrong, why);
}

function itgEven(rng) {
  const [m, n, k, cosine] = [rng.int(1, 9), rng.int(1, 4), rng.int(1, 4), rng.int(0, 1)];
  const [name, end] = [cosine ? 'cos' : 'sin', ofPi(k, 1)];
  const product = f(`${2 * m} ${DOT} ${frac(1, 2)} ${DOT} ${end}`);
  const why = `The square of a wave is ${f(frac(1, 2))} on average, and the square makes whole waves here. So it's ${product}.`;
  const wrong = [
    [2 * m * k, 1],
    [m * k, 2],
    [m, 1],
    [m * k, n],
  ];
  return piAnswer(INTEGRAL, between(0, end, `${2 * m}\\${name}^2 ${inFront(n)}x`), [m * k, 1], wrong, why);
}

function itgArc(rng) {
  const [a, m, root] = [rng.int(2, 9), rng.int(1, 9), rng.int(0, 1)];
  const [k, part] = [inFront(m), tall('x', a)];
  const [name, other] = root ? ['arcsin', 'arctan'] : ['arctan', 'arcsin'];
  const given = root ? tall(m, `\\sqrt{${a * a} - x^2}`) : tall(m * a, `x^2 + ${a * a}`);
  const why = `With ${f(`x = ${a}\\${root ? 'sin' : 'tan'} w`)}, only ${f(`${k}w + C`)} is left.`;
  const wrong = [`${k}\\${other} ${part}`, `${k}\\${name} x`, `${m * a}\\${name} ${part}`, `${frac(m, a)}\\${name} ${part}`];
  return family(given, `${k}\\${name} ${part}`, `${k}${name}(x/${a})`, wrong, why);
}

function itgCircle(rng) {
  const [a, m, half] = [rng.int(2, 9), rng.int(1, 4), rng.int(0, 1)];
  const curve = `\\sqrt{${a * a} - x^2}`;
  const what = `This is ${half ? 'all of that half' : 'a quarter of the circle'}${m > 1 ? `, ${m} times` : ''}.`;
  const why = `${f(`y = ${curve}`)} is the upper half of a circle with the radius ${a}. ${what}`;
  const all = m * a * a;
  const wrong = [
    [all, 1],
    [m * a, 2],
    [all, half ? 4 : 2],
    [m * a, 1],
  ];
  return piAnswer(INTEGRAL, between(half ? -a : 0, a, `${inFront(m)}${curve}`), [all, half ? 2 : 4], wrong, why);
}

/** `2ln|x - 3| - ln|x + 1|` as TeX and as somebody types it. */
function logs(a, p, b, q) {
  const [first, last] = [poly([1, 0 - p]), poly([1, 0 - q])];
  const [k, sign, m] = [a === -1 ? '-' : inFront(a), b < 0 ? '-' : '+', inFront(abs(b))];
  return [`${k}\\ln|${first}| ${sign} ${m}\\ln|${last}|`, `${k}ln(abs(${first})) ${sign} ${m}ln(abs(${last}))`];
}

function itgApart(rng) {
  const [p, a, b] = [nonzero(rng, -6, 6), nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const q = p + rng.int(1, 5) || 7;
  const [first, last] = [poly([1, -p]), poly([1, -q])];
  const [right, accept] = logs(a, p, b, q);
  const parts = `${over(a, first)} ${b < 0 ? '-' : '+'} ${over(abs(b), last)}`;
  const wrong = [logs(b, p, a, q), logs(-a, p, -b, q), logs(a, p, -b, q), logs(a, -p, b, -q), logs(a + b || a, p, 1, q)];
  const given = tall(poly([a + b, 0 - a * q - b * p]), `(${first})(${last})`);
  const why = `Take it apart: ${f(parts)}. Each piece becomes a logarithm.`;
  return family(
    given,
    right,
    accept,
    wrong.map(([tex]) => tex),
    why,
  );
}

const sum = (list) => list.reduce((total, n) => total + n, 0);

function itgTrapezoid(rng) {
  const [n, w] = [rng.int(3, 5), 2 * rng.int(1, 3)];
  const heights = Array.from({ length: n + 1 }, () => rng.int(1, 12));
  const [ends, middle] = [heights[0] + heights[n], sum(heights.slice(1, -1))];
  const right = (w * ends) / 2 + w * middle;
  const why = `The first and the last one count half: ${f(`${w} ${DOT} (${frac(ends, 2)} + ${middle})`)}.`;
  const start = `Somebody measures the speed of a boat every ${w} seconds, in meters per second: ${heights.join(', ')}.`;
  const wrong = without([w * (ends + middle), w * middle, Math.floor(right / w), w * (ends + 2 * middle)], right);
  return length(`${start} About how many meters did it travel? Use the trapezoid rule.`, right, wrong, why);
}

function itgSimpson(rng) {
  const w = rng.pick([3, 6]);
  const h = Array.from({ length: 5 }, () => rng.int(1, 12));
  const [odd, ends] = [h[1] + h[3], h[0] + h[4]];
  const total = ends + 4 * odd + 2 * h[2];
  const right = (w * total) / 3;
  const places = h.map((_, k) => w * k).join(', ');
  const start = `A curve has the heights ${h.join(', ')} at x = ${places}.`;
  const product = f(`${w / 3} ${DOT} ${total}`);
  const why = `The heights count 1, 4, 2, 4 and 1 times, and all of it is multiplied by ${f(over(w, 3))}: ${product}.`;
  const wrong = [w * total, (w * (ends + 2 * odd + 4 * h[2])) / 3, w * (ends + odd + h[2]), w * (odd + h[2])];
  return length(`${start} About how large is the area under it? Use Simpson's rule.`, right, without(wrong, right), why);
}

function itgEndless(rng) {
  const [p, n, k] = [rng.int(1, 6), rng.int(2, 4), rng.int(1, 9)];
  const m = n - 1;
  const start = `The antiderivative ${f(over(-k, term(m, m)))} goes to 0 far out.`;
  const why = `${start} So only its value at ${p} is left, with the sign turned around.`;
  const wrong = [
    [k, p ** n],
    [-k, m * p ** m],
    [k * m, p ** m],
    [k, n * p ** m],
    [k, n * p ** n],
  ];
  return fractionOf(INTEGRAL, between(p, INF, overPower(k, n)), k, m * p ** m, wrong, why);
}

function itgFade(rng) {
  const [a, b, more] = [rng.int(1, 12), rng.int(2, 9), rng.int(0, 1)];
  const right = more ? a * b * b : a * b;
  const start = `Integrating ${f(`e^{-x/${b}}`)} brings the factor ${f(-b)}, and far out everything goes to 0.`;
  const end = more ? `By parts, that happens twice: ${f(`${a} ${DOT} ${b}^2`)}.` : `So it's ${f(`${a} ${DOT} ${b}`)}.`;
  const wrong = without([a, more ? a * b : a * b * b, -right, more ? a * b ** 3 : a + b], right);
  return whole(INTEGRAL, between(0, INF, `${inFront(a)}${more ? 'x' : ''}e^{-x/${b}}`), right, wrong, `${start} ${end}`);
}

function itgWall(rng) {
  const [c, a, k] = [rng.int(0, 9), rng.int(1, 6), rng.int(1, 9)];
  const [root, right] = [`\\sqrt{${poly([1, 0 - c])}}`, 2 * k * a];
  const end = `${f(`${2 * k}${root}`)} goes to 0 there, and it's ${right} at the other end.`;
  const why = `There's a wall at ${c}, so come closer and closer to it. ${end}`;
  return whole(INTEGRAL, between(c, c + a * a, tall(k, root)), right, without([k * a, 4 * k * a, 2 * k * a * a, -right], right), why);
}

function itgSlice(rng) {
  const [a, b, h] = [rng.int(1, 5), rng.int(1, 5), rng.int(2, 6)];
  const n = a * b * h ** 3;
  const start = `A solid reaches from ${f('x = 0')} to ${f(`x = ${h}`)}.`;
  const slice = term(a * b, 2);
  const why = `The slice has the area ${f(slice)}. Add up all the slices: ${f(between(0, h, slice))}.`;
  const wrong = [
    [n, 1],
    [n, 2],
    [a * b * h * h, 2],
    [(a + b) * h * h, 1],
  ];
  const ask = `${start} Its slice at x is a rectangle with these two sides. How large is the volume?`;
  return fractionOf(ask, `${term(a, 1)}, \\qquad ${term(b, 1)}`, n, 3, wrong, why);
}

function itgDisc(rng) {
  const [a, b, power] = [rng.int(1, 5), rng.int(1, 4), rng.int(0, 2)];
  const [given, square, n, d] = [
    [`\\sqrt{${term(a, 1)}}`, term(a, 1), a * b * b, 2],
    [term(a, 1), term(a * a, 2), a * a * b ** 3, 3],
    [term(a, 2), term(a * a, 4), a * a * b ** 5, 5],
  ][power];
  const all = f(`${PI}${between(0, b, square)}`);
  const why = `Each slice is a disc. The square of its radius is ${f(square)}, so it's ${all}.`;
  const wrong = [
    [n, 1],
    [2 * n, d],
    [n, d + 1],
    [n, 2 * d],
  ];
  return piAnswer(spun(b, 'x'), `y = ${given}`, [n, d], wrong, why);
}

function itgRing(rng) {
  const [k, c] = [rng.int(1, 4), rng.int(0, 5)];
  const n = 2 * k ** 5 + 5 * c * k ** 3;
  const [line, curve] = [poly([k, c]), poly([1, 0, c])];
  const all = f(`${PI}${between(0, k, `\\left((${line})^2 - (${curve})^2\\right)`)}`);
  const why = `They meet at 0 and ${k}. Each slice is a disc with a hole: ${all}.`;
  const wrong = [
    [k ** 5, 30],
    [n, 5],
    [n, 3],
    [2 * n, 15],
  ];
  const ask = 'The area between these two curves spins around the x-axis. How large is the volume?';
  return piAnswer(ask, `y = ${line}, \\qquad y = ${curve}`, [n, 15], wrong, why);
}

function itgShell(rng) {
  const [a, n, b] = [rng.int(1, 5), rng.int(1, 3), rng.int(1, 4)];
  const top = a * b ** (n + 2);
  const all = f(`2${PI}${between(0, b, term(a, n + 1))}`);
  const why = `Cut it into shells. Each is ${f(`2${PI} x`)} around and ${f(term(a, n))} high: ${all}.`;
  const wrong = [
    [top, n + 2],
    [2 * top, n + 1],
    [2 * a * b ** (n + 1), n + 1],
    [a * a * b ** (2 * n + 1), 2 * n + 1],
  ];
  return piAnswer(spun(b, 'y'), `y = ${term(a, n)}`, [2 * top, n + 2], wrong, why);
}

function itgLong(rng) {
  const [c, p, more] = [rng.int(0, 9), rng.int(1, 4), rng.int(1, 4)];
  const q = p + more;
  const [low, high, n] = [c + p * p - 1, c + q * q - 1, 2 * (q ** 3 - p ** 3)];
  const [square, under] = [poly([1, 0 - c]), poly([1, 1 - c])];
  const inside = c === 0 ? 'x' : `(${square})`;
  const all = f(between(low, high, `\\sqrt{${under}}`));
  const why = `The square of the slope is ${f(square)}, so under the root is ${f(under)}: ${all}.`;
  const wrong = [
    [n, 2],
    [n, 1],
    [2 * q ** 3, 3],
    [high - low, 1],
    [n + 2 * p ** 3, 3],
  ];
  const ask = `How long is this curve from ${f(`x = ${low}`)} to ${f(`x = ${high}`)}?`;
  return fractionOf(ask, `y = \\frac{2}{3}${inside}^{3/2}`, n, 3, wrong, why);
}

function itgSpring(rng) {
  const [half, d, a, more] = [5 * rng.int(1, 12), rng.int(1, 3), rng.int(0, 2), rng.int(1, 3)];
  const [k, b] = [2 * half, a + more];
  const right = half * (b * b - a * a);
  const work = f(`${between(a, b, `${k}x`)} = ${half}(${b}^2 - ${a}^2)`);
  const start = `It takes ${k * d} newtons to hold a large spring that is stretched by ${d} m.`;
  const wrong = without([2 * right, half * more * more, k * more, half * d * (b * b - a * a)], right);
  const ask = `${start} How many joules does it take to stretch it from ${a} m to ${b} m?`;
  return length(ask, right, wrong, `The force is ${f(`${k}x`)}, so the work is ${work}.`);
}

function itgRope(rng) {
  const [half, size, load] = [rng.int(1, 10), rng.int(3, 20), 10 * rng.int(0, 9)];
  const chain = half * size * size;
  const right = chain + load * size;
  const start = `A chain hangs down from a roof. It is ${size} m long and weighs ${2 * half} newtons per meter.`;
  const bucket = load ? ` A bucket of ${load} newtons hangs at its end.` : '';
  const why = `A piece x meters down has x meters to go: ${f(`${between(0, size, `${2 * half}x`)} = ${chain}`)}.`;
  const more = load ? ` The bucket adds ${f(`${load} ${DOT} ${size} = ${load * size}`)}.` : '';
  const wrong = without([2 * chain + load * size, chain, half * size + load, 2 * half * size + load], right);
  return length(`${start}${bucket} How many joules does it take to pull it all up?`, right, wrong, `${why}${more}`);
}

function itgBalance(rng) {
  const [b, n, k] = [rng.int(1, 12), rng.int(1, 4), rng.int(1, 6)];
  const parts = f(tall(between(0, b, term(k, n + 1)), between(0, b, term(k, n))));
  const ask = `Take the area between this curve and the x-axis from 0 to ${b}. What is the x of its balance point?`;
  const wrong = [
    [b, 2],
    [b * (n + 2), n + 3],
    [b, n + 2],
    [b * n, n + 1],
  ];
  const why = `Every strip counts with its height, and then you divide by the area: ${parts}.`;
  return fractionOf(ask, `y = ${term(k, n)}`, b * (n + 1), n + 2, wrong, why);
}

function itgPolar(rng) {
  const [a, name, leaf] = [rng.int(1, 8), rng.pick(['sin', 'cos']), rng.int(0, 1)];
  const square = a * a;
  if (leaf) {
    const n = rng.int(2, 5);
    const why = `One leaf takes the angle ${f(ofPi(1, n))}. Half of ${f('r^2')}, added up over it, is ${f(over(square, 4))} times that angle.`;
    const wrong = [
      [square, 2 * n],
      [square, 4],
      [square, n],
      [a, 4 * n],
    ];
    return piAnswer('How large is one leaf of this rose?', `r = ${inFront(a)}\\${name} ${n}\\theta`, [square, 4 * n], wrong, why);
  }
  const b = rng.int(1, a);
  const all = 2 * square + b * b;
  const start = `Add up ${f(tall('r^2', 2))} over a full turn. The wave alone cancels, and its square is ${f(frac(1, 2))} on average`;
  const wrong = [
    [square, 1],
    [square + b * b, 1],
    [all, 1],
    [all, 4],
  ];
  const why = `${start}: ${f(`${PI}(${a}^2 + ${over(b * b, 2)})`)}.`;
  return piAnswer('How large is the area inside this curve?', `r = ${a} + ${inFront(b)}\\${name} \\theta`, [all, 2], wrong, why);
}

const WORTH = 'What does this series add up to?';
const SERIES_ENDS = [
  'It converges absolutely',
  'It converges, but only because of its signs',
  "It diverges, because its terms don't go to 0",
  'It diverges, even though its terms go to 0',
];
const series = (term, start = 1) => `\\sum_{k=${start}}^{\\infty} ${term}`;
const product = (list) => list.reduce((total, n) => total * n, 1);
const factorial = (n) => product(Array.from({ length: n }, (_, i) => i + 1));

/** Two numbers without a common factor, the first one smaller. */
function properPair(rng, q) {
  let p = rng.int(1, q - 1);
  while (gcd(p, q) > 1) p -= 1;
  return p;
}

function serGeometric(rng) {
  const [a, q, start, sign] = [rng.int(1, 9), rng.int(2, 6), rng.int(0, 2), rng.pick([1, 1, -1])];
  const p = properPair(rng, q);
  const r = frac(sign * p, q);
  const first = [a * (sign * p) ** start, q ** start];
  const [n, d] = [first[0] * q, first[1] * (q - sign * p)];
  const divided = f(`${frac(...first)} : (1 ${sign > 0 ? '-' : '+'} ${frac(p, q)}) = ${frac(n, d)}`);
  const why = `It's geometric with the factor ${f(r)}, and the first term is ${f(frac(...first))}: ${divided}.`;
  const wrong = [[a * q, q - sign * p], [a * q, q + sign * p], first, [n * p, d * q]];
  return fractionOf(WORTH, series(`${inFront(a)}\\left(${r}\\right)^k`, start), n, d, wrong, why);
}

function serTelescope(rng) {
  const [c, gap, start] = [rng.int(1, 9), rng.int(1, 3), rng.int(1, 4)];
  const left = Array.from({ length: gap }, (_, j) => start + j);
  const all = product(left);
  const [n, d] = [c * sum(left.map((v) => all / v)), all * gap];
  const parts = f(`${over(1, 'k')} - ${over(1, `k + ${gap}`)}`);
  const kept = f(left.map((v) => (v === 1 ? '1' : over(1, v))).join(' + '));
  const why = `Up to the factor ${f(frac(c, gap))}, each term is ${parts}. Nearly everything cancels, and ${kept} is left.`;
  const wrong = [
    [n * gap, d],
    [c, gap],
    [c, start * (start + gap)],
    [n, d * 2],
  ];
  return fractionOf(WORTH, series(over(c, `k(k + ${gap})`), start), n, d, wrong, why);
}

function serPartial(rng) {
  const [a, kind, n] = [rng.int(1, 6), rng.int(0, 2), rng.int(2, 4)];
  const term = over(a, ['k', '2^k', 'k^2'][kind]);
  const values = Array.from({ length: n }, (_, i) => [i + 1, 2 ** (i + 1), (i + 1) ** 2][kind]);
  const d = product(values);
  const top = sum(values.map((v) => (a * d) / v));
  const last = values[n - 1];
  const why = `Add the first ${n} terms: ${f(values.map((v) => (v === 1 ? String(a) : over(a, v))).join(' + '))}.`;
  const wrong = [
    [a, last],
    [top - (a * d) / last, d],
    [top * 2, d],
    [a * n, last],
  ];
  return fractionOf(`What is the partial sum ${f(`s_${n}`)} of this series?`, series(term), top, d, wrong, why);
}

function serSums(rng) {
  const [a, b, c] = [rng.int(1, 9), rng.int(0, 9), rng.int(1, 6)];
  let d = rng.int(1, 9);
  if (a * d === b * c) d += 1; // all the sums would be the same
  const far = f(tall(poly([a, 0], 'n'), poly([c, 0], 'n')));
  const why = `The value of a series is the limit of its partial sums. Far out, only ${far} counts.`;
  const wrong = [
    [a + b, c + d],
    [b, d],
    [c, a],
    [0, 1],
  ];
  const ask = 'These are the partial sums of a series. What does the series add up to?';
  return fractionOf(ask, `s_n = ${tall(poly([a, b], 'n'), poly([c, d], 'n'))}`, a, c, wrong, why);
}

/** `ak^n + b` */
const highAndLow = (a, n, b) => poly([a, ...Array(n - 1).fill(0), b], 'k');
const powerOfK = (n) => (n === 1 ? 'k' : `k^${n}`);

function serLike(rng) {
  const [m, a, b, c, d] = [rng.int(0, 3), rng.int(1, 6), rng.int(1, 9), rng.int(1, 6), rng.int(1, 9)];
  const p = rng.int(1, 4);
  const n = m + p;
  const given = tall(m ? highAndLow(a, m, b) : b, highAndLow(c, n, d));
  const says = p > 1 ? 'converges, because p is larger than 1' : 'diverges, because p is not larger than 1';
  const above = m ? f(powerOfK(m)) : 'a number';
  const why = `Only the highest powers count: ${above} above and ${f(powerOfK(n))} below. So the series ${says}.`;
  const ask = `Far out, these terms behave like a number times ${f(over(1, 'k^p'))}. What is p?`;
  return whole(ask, series(given), p, without([n, m, n + m, -p], p), why);
}

function serRatio(rng) {
  let a = rng.int(1, 9);
  const [b, m] = [rng.int(2, 9), rng.int(0, 5)];
  if (a === b) a += 1;
  const up = m ? powerOfK(m) : '';
  const powers = a === 1 ? '' : `${a}^k`;
  const top = up && powers ? `${up} ${DOT} ${powers}` : up || powers || '1';
  const says = a < b ? 'less than 1, so the series converges' : 'more than 1, so the series diverges';
  const start = `The powers with the exponent ${f('k')} leave ${f(frac(a, b))}.${up ? ` The quotient from ${f(up)} goes to 1.` : ''}`;
  const wrong = [
    [b, a],
    [1, 1],
    [0, 1],
    [a * (m + 1), b],
    [1, b],
  ];
  const ask = `Where does the quotient of two terms in a row, ${f(tall('a_{k+1}', 'a_k'))}, go?`;
  return fractionOf(ask, series(tall(top, `${b}^k`)), a, b, wrong, `${start} That's ${says}.`);
}

function serRoot(rng) {
  const [a, b] = [rng.int(1, 9), nonzero(rng, -5, 5)];
  let c = rng.int(1, 9);
  const d = rng.int(1, 9);
  if (a === c) c += 1;
  const says = a < c ? 'less than 1, so the series converges' : 'more than 1, so the series diverges';
  const inside = tall(poly([a, b], 'k'), poly([c, d], 'k'));
  const why = `The root takes the exponent away, and ${f(inside)} goes to ${f(frac(a, c))}. That's ${says}.`;
  const wrong = [
    [c, a],
    [b, d],
    [1, 1],
    [0, 1],
    [a + b, c + d],
  ];
  return fractionOf(`Where does the ${f('k')}th root of the terms go?`, series(`\\left(${inside}\\right)^k`, 6), a, c, wrong, why);
}

function serError(rng) {
  const a = rng.int(1, 5);
  let b = rng.int(1, 4);
  const [power, n] = [rng.int(1, 2), rng.int(3, 12)];
  if (gcd(a, b) > 1) b = 1;
  const below = poly([a, b], 'k');
  const out = (k) => (a * k + b) ** power;
  const start = 'The signs take turns and the terms shrink, so the error is smaller than the first term you leave out.';
  const why = `${start} That's the one with ${f(`k = ${n}`)}: ${f(over(1, out(n)))}.`;
  const given = series(tall('(-1)^k', power > 1 ? `(${below})^${power}` : below), 0);
  const ask = `You stop this series after ${n} terms. The error is smaller than which number? Give the best one you can be sure of.`;
  const wrong = [
    [1, out(n - 1)],
    [1, out(n + 1)],
    [1, n],
    [1, 2 * out(n)],
  ];
  return fractionOf(ask, given, 1, out(n), wrong, why);
}

const CUBE_ROOT = '\\sqrt[3]{k}';

/** Terms that behave in one of the four ways, and why they do. */
const SURE = [
  (shape, a, b, c, turns) => {
    const [term, why] = [
      () => [over(a, `k^${b}`), `${f(over(1, `k^${b}`))} is a p-series with p = ${b}, and that's more than 1`],
      () => [tall(`${b}^k`, 'k!'), `The quotient of two terms in a row is ${f(tall(b, 'k + 1'))}, and that goes to 0`],
      () => [tall(`k^${b}`, `${c + 1}^k`), `The quotient of two terms in a row goes to ${f(over(1, c + 1))}, and that's less than 1`],
      () => [tall(a, `k^2 + ${c}`), `The terms behave like ${f(over(a, 'k^2'))}, a p-series with p = 2`],
    ][shape]();
    return [term, `${why}.${turns ? " The signs don't matter for that." : ''}`];
  },
  (shape, a, b, c) => {
    const [term, like] = [
      [over(a, poly([b, c], 'k')), 'k'],
      [over(a, '\\sqrt{k}'), '\\sqrt{k}'],
      [tall('k', `k^2 + ${c}`), 'k'],
      [over(a, CUBE_ROOT), CUBE_ROOT],
    ][shape];
    const start = 'The signs take turns, and the sizes fall to 0. So it converges.';
    return [term, `${start} But without the signs, the terms behave like ${f(over(1, like))}, and that diverges.`];
  },
  (shape, a, b, c) => {
    const [term, to] = [
      [tall(poly([a, b], 'k'), poly([b, c], 'k')), `go to ${f(frac(a, b))}`],
      [`\\left(${over(b + 1, b)}\\right)^k`, 'grow without end'],
      [tall(`${b}^k`, `k^${b}`), 'grow without end'],
      [`\\sqrt[k]{${a + 1}}`, 'go to 1'],
    ][shape];
    return [term, `The sizes of the terms ${to}. They would have to go to 0.`];
  },
  (shape, a, b, c) => {
    const [term, like] = [
      [over(a, poly([b, c], 'k')), 'k'],
      [over(a, '\\sqrt{k}'), '\\sqrt{k}'],
      [tall('k', poly([b, 0, c], 'k')), 'k'],
      [tall('\\sqrt{k}', `k + ${c}`), '\\sqrt{k}'],
    ][shape];
    return [term, `The terms go to 0, but too slowly. They behave like ${f(over(1, like))}, a p-series in which p is not more than 1.`];
  },
];

function serSure(rng) {
  const [kind, a, b, c] = [rng.int(0, 3), rng.int(1, 9), rng.int(2, 6), rng.int(1, 9)];
  const [shape, some] = [rng.int(0, 3), rng.int(0, 1)];
  const turns = kind === 1 || (some === 1 && kind !== 3);
  const [term, why] = SURE[kind](shape, a, b, c, turns);
  let given = turns ? `(-1)^k ${term}` : term;
  if (turns && term.startsWith('\\frac{1}')) given = term.replace('\\frac{1}', '\\frac{(-1)^k}');
  return {
    prompt: `What is true for this series?\n\n${f(series(given))}`,
    right: SERIES_ENDS[kind],
    wrong: SERIES_ENDS.filter((_, i) => i !== kind),
    why,
  };
}

const centered = (c) => (c === 0 ? 'x' : `(${poly([1, 0 - c])})`);

function serRadius(rng) {
  const [c, r, m, up] = [rng.int(-6, 6), rng.int(2, 9), rng.int(-2, 2), rng.int(0, 1)];
  const top = [`${centered(c)}^k`];
  const below = [];
  (up ? top : below).unshift(`${r}^k`);
  if (m) (m > 0 ? top : below).unshift(powerOfK(abs(m)));
  const above = top.join(` ${DOT} `);
  const given = below.length ? tall(above, below.join(` ${DOT} `)) : above;
  const [n, d] = up ? [1, r] : [r, 1];
  const size = `|${poly([1, 0 - c])}|`;
  const far = f(up ? `${r}${size}` : tall(size, r));
  const why = `The quotient of two terms in a row goes to ${far}. It has to be less than 1.${m ? " The powers of k don't change that." : ''}`;
  const wrong = [
    [d, n],
    [r + c, 1],
    [1, 1],
    [2 * n, d],
    [abs(c), 1],
  ];
  return fractionOf('What is the radius of convergence?', series(given), n, d, wrong, why);
}

function serInterval(rng) {
  const [c, r, m, turns] = [rng.int(-6, 6), rng.int(1, 6), rng.int(0, 2), rng.int(0, 1)];
  const [low, high] = [c - r, c + r];
  const below = [...(m ? [powerOfK(m)] : []), ...(r > 1 ? [`${r}^k`] : [])].join(` ${DOT} `);
  const top = `${turns ? '(-1)^k ' : ''}${centered(c)}^k`;
  const [left, right] = [[0, 0], turns ? [0, 1] : [1, 0], [1, 1]][m];
  const out = (p, q, sign) => `${low} ${p ? sign : '<'} x ${q ? sign : '<'} ${high}`;
  const shown = (p, q) => out(p, q, '\\le');
  const wrong = [shown(0, 0), shown(0, 1), shown(1, 0), shown(1, 1)];
  const closed = `At ${f(turns ? high : low)} the signs take turns, so that end belongs to it. At the other end, it's the harmonic series.`;
  const both = `At both ends, the sizes are ${f(over(1, 'k^2'))}, so both belong to it.`;
  const why = `The center is ${f(c)} and the radius is ${r}. ${["At both ends, the terms don't go to 0.", closed, both][m]}`;
  const ask = `For which ${f('x')} does this series converge?`;
  const best = shown(left, right);
  return math(ask, series(below ? tall(top, below) : top), best, out(left, right, '<='), without(wrong, best), why);
}

function serFunction(rng) {
  const [c, square, turns] = [rng.int(1, 9), rng.int(1, 2), rng.int(0, 1)];
  let m = rng.int(0, 2);
  if (c === 1 && m === 0) m = 1;
  const up = `${c === 1 ? '' : `${c}^k `}x^{${poly([square, m], 'k')}}`;
  const top = ['1', 'x', 'x^2'][m];
  const inside = term(c, square);
  const [sign, other] = turns ? ['+', '-'] : ['-', '+'];
  const right = (s, t, i) => tall(t, `1 ${s} ${i}`);
  const why = `It's geometric. The first term is ${f(top)} and the factor is ${f(`${turns ? '-' : ''}${inside}`)}.`;
  const wrong = [right(other, top, inside), right(sign, m ? '1' : 'x', inside), right(sign, top, term(c + 1, square)), right(sign, top, term(c, 3 - square))];
  const given = series(`${turns ? '(-1)^k ' : ''}${up}`, 0);
  return math('Which function is this, close to 0?', given, right(sign, top, inside), `${top}/(1 ${sign} ${inside})`, wrong, why);
}

function serKnown(rng) {
  const kind = rng.int(0, 3);
  let a = rng.int(2, 9);
  if (kind === 0) {
    a *= rng.pick([1, -1]);
    const wrong = [`e^{${-a}}`, `${a}e`, `e^{${a}} - 1`, `\\ln ${abs(a)}`];
    const given = tall(a > 0 ? `${a}^k` : `(${a})^k`, 'k!');
    return math(WORTH, series(given, 0), `e^{${a}}`, a > 0 ? `e^${a}` : `e^(${a})`, wrong, `It's the series of ${f('e^x')}, with ${f(`x = ${a}`)}.`);
  }
  if (kind === 3) {
    const right = `\\ln ${frac(a, a - 1)}`;
    const wrong = [`\\ln ${a}`, `\\ln ${frac(a + 1, a)}`, `e^{${frac(1, a)}}`, `-${right}`];
    const why = `It's the series of ${f('-\\ln(1 - x)')}, with ${f(`x = ${over(1, a)}`)}.`;
    return math(WORTH, series(over(1, `k ${DOT} ${a}^k`)), right, `ln(${a}/${a - 1})`, wrong, why);
  }
  const [name, other, up, long, which] = kind === 1 ? ['cos', 'sin', '2k', 'cosine', 'even'] : ['sin', 'cos', '2k + 1', 'sine', 'odd'];
  const given = tall(`(-1)^k ${DOT} ${a}^{${up}}`, `(${up})!`);
  const why = `Only ${which} powers and factorials, with signs that take turns: it's the ${long} of ${a}.`;
  const wrong = [`\\${other} ${a}`, `-\\${name} ${a}`, `e^{${-a}}`, `\\${name} ${a * a}`];
  return math(WORTH, series(given, 0), `\\${name} ${a}`, `${name}(${a})`, wrong, why);
}

function serWeighted(rng) {
  const [a, q] = [rng.int(1, 9), rng.int(2, 7)];
  const p = properPair(rng, q);
  const rule = f(`\\sum k x^k = ${tall('x', '(1 - x)^2')}`);
  const end = a > 1 ? `, and multiply by ${a}.` : '.';
  const why = `The derivative of the geometric series gives ${rule}. Put in ${f(`x = ${frac(p, q)}`)}${end}`;
  const wrong = [
    [a * q, q - p],
    [a * p, q - p],
    [a * q * q, (q - p) ** 2],
    [a * p, (q - p) ** 2],
  ];
  return fractionOf(WORTH, series(`${inFront(a)}k \\left(${frac(p, q)}\\right)^k`), a * p * q, (q - p) ** 2, wrong, why);
}

function serFront(rng) {
  const [kind, a] = [rng.int(0, 4), rng.int(1, 5)];
  let n = rng.int(2, 5);
  if (kind === 1) n = 2 * rng.int(1, 2) + 1;
  if (kind === 2) n = 2 * rng.int(1, 2);
  const x = `${inFront(a)}x`;
  const [size, turn] = [a ** n, n === 2 || n === 3 ? -1 : 1];
  const [given, top, bottom, rule] = [
    [`e^{${x}}`, size, factorial(n), 'e^u = 1 + u + \\frac{u^2}{2!} + \\frac{u^3}{3!} + \\dots'],
    [`\\sin ${x}`, turn * size, factorial(n), '\\sin u = u - \\frac{u^3}{3!} + \\frac{u^5}{5!} - \\dots'],
    [`\\cos ${x}`, turn * size, factorial(n), '\\cos u = 1 - \\frac{u^2}{2!} + \\frac{u^4}{4!} - \\dots'],
    [`\\ln(1 + ${x})`, (n % 2 ? 1 : -1) * size, n, '\\ln(1 + u) = u - \\frac{u^2}{2} + \\frac{u^3}{3} - \\dots'],
    [over(1, `1 + ${x}`), (n % 2 ? -1 : 1) * size, 1, '\\frac{1}{1 + u} = 1 - u + u^2 - u^3 + \\dots'],
  ][kind];
  const why = `${f(rule)}${a > 1 ? `, with ${f(`u = ${x}`)}.` : ', with x for u.'}`;
  const wrong = [
    [-top, bottom],
    [top, bottom * n],
    [1, bottom],
    [a, bottom],
    [top, 1],
  ];
  const ask = `This function is written as a power series around 0. Which number stands in front of ${f(`x^${n}`)}?`;
  return fractionOf(ask, given, top, bottom, wrong, why);
}

/** A term for the end of a sum: `- 3x`. Without anything before it, it's `-3x`. */
function joined(k, what, more) {
  const size = `${inFront(abs(k))}${what}`;
  return more ? `${k < 0 ? '-' : '+'} ${size}` : `${k < 0 ? '-' : ''}${size}`;
}

function joinedOver([top, bottom], more) {
  const [n, d] = lowest(top, bottom);
  const size = d === 1 ? term(abs(n), 2) : tall(term(abs(n), 2), d);
  return more ? `${n < 0 ? '-' : '+'} ${size}` : `${n < 0 ? '-' : ''}${size}`;
}

function serCopy(rng) {
  const [kind, a] = [rng.int(0, 4), nonzero(rng, -4, 4)];
  const [size, square] = [term(abs(a), 1), a * a];
  const [given, second, first, zero] = [
    [`e^{${term(a, 1)}}`, [square, 2], a, 1],
    [`\\cos ${size}`, [-square, 2], 0, 1],
    [`\\ln(${poly([a, 1])})`, [-square, 2], a, 0],
    [over(1, `1 ${a > 0 ? '-' : '+'} ${size}`), [square, 1], a, 1],
    [`\\sqrt{1 ${a < 0 ? '-' : '+'} ${2 * abs(a)}x}`, [-square, 2], a, 1],
  ][kind];
  const [top, bottom] = second;
  const out = (c, b, s) => [...(c ? [c] : []), ...(b ? [joined(b, 'x', c !== 0)] : []), joinedOver(s, c !== 0 || b !== 0)].join(' ');
  const wrong = [
    out(zero, first, [-top, bottom]),
    out(zero, first, [2 * top, bottom]),
    out(zero, 0 - first || 1, second),
    out(1 - zero, first, second),
    out(zero, first, [top, 2 * bottom]),
  ];
  const start = `At 0, the function is ${zero}, its slope is ${first}, and its second derivative is ${frac(2 * top, bottom)}.`;
  const right = out(zero, first, second);
  const accept = right.replace(/\\frac\{(.+)\}\{(.+)\}/, '$1/$2');
  const why = `${start} The last one is divided by ${f('2!')}.`;
  return math('What is the Taylor polynomial of degree 2 at 0?', given, right, accept, wrong, why);
}

function serCenter(rng) {
  const [c, zero, first, half] = [nonzero(rng, -5, 5), nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -5, 5)];
  const base = `(${poly([1, -c])})`;
  const out = (s, b) => `${zero} ${joined(first, b, true)} ${joined(s, `${b}^2`, true)}`;
  const right = out(half, base);
  const given = `f(${c}) = ${zero}, \\quad f'(${c}) = ${first}, \\quad f''(${c}) = ${2 * half}`;
  const why = `Divide the second derivative by ${f('2!')}. The powers are powers of ${f(poly([1, -c]))}, the distance from the center.`;
  const wrong = [out(2 * half, base), out(half, 'x'), out(half, `(${poly([1, c])})`), out(-half, base)];
  return math(`What is the Taylor polynomial of degree 2 at ${f(c)}?`, given, right, right, wrong, why);
}

function serBack(rng) {
  const cs = Array.from({ length: 4 }, () => nonzero(rng, -9, 9));
  const n = rng.int(2, 3);
  const right = cs[n] * factorial(n);
  const given = `f(x) = ${cs[0]} ${joined(cs[1], 'x', true)} ${joined(cs[2], 'x^2', true)} ${joined(cs[3], 'x^3', true)} + \\dots`;
  const ask = `This is how the power series of a function starts. What is ${f(`f${"'".repeat(n)}(0)`)}?`;
  const start = `The number in front of ${f(`x^${n}`)} is the derivative divided by ${f(`${n}!`)}.`;
  const why = `${start} So multiply: ${f(`${cs[n]} ${DOT} ${factorial(n)} = ${right}`)}.`;
  return whole(ask, given, right, without([cs[n], n > 2 ? cs[n] * n : cs[1], -right, cs[n] * factorial(n + 1)], right), why);
}

function serNear(rng) {
  const [kind, a] = [rng.int(0, 4), rng.int(1, 6)];
  const x = `${inFront(a)}x`;
  const inside = a === 1 ? 'x' : `(${x})`;
  const [top, m, n, d, below] = [
    [`e^{${x}} - 1 - ${x}`, 2, a * a, 2, '2!'],
    [`1 - \\cos ${x}`, 2, a * a, 2, '2!'],
    [`${x} - \\sin ${x}`, 3, a ** 3, 6, '3!'],
    [`\\ln(1 + ${x}) - ${x}`, 2, -a * a, 2, '2'],
    [`${x} - \\arctan ${x}`, 3, a ** 3, 3, '3'],
  ][kind];
  const left = f(`${n < 0 ? '-' : ''}${tall(`${inside}^${m}`, below)}`);
  const why = `Put in the series. The first term that doesn't cancel above is ${left}, and close to 0 it decides.`;
  const wrong = [
    [-n, d],
    [a, d],
    [n, 1],
    [0, 1],
    [n, 2 * d],
  ];
  return fractionOf('What is this limit? Use a series.', lim('0', tall(top, `x^${m}`)), n, d, wrong, why);
}

function serBound(rng) {
  const [kind, n] = [rng.int(0, 2), rng.int(2, 10)];
  const [given, power, below, shown] = [
    ['\\sin x \\approx x', 3, 6, '3!'],
    ['\\cos x \\approx 1 - \\frac{x^2}{2}', 4, 24, '4!'],
    ['\\ln(1 + x) \\approx x - \\frac{x^2}{2}', 3, 3, '3'],
  ][kind];
  const right = below * n ** power;
  const next = f(tall(`x^${power}`, shown));
  const why = `The signs of the series take turns, so the error is smaller than the next term, ${next}. Put in ${f(over(1, n))}.`;
  const wrong = [
    [1, below * n ** (power - 1)],
    [1, n ** power],
    [1, below * n],
    [1, 2 * right],
  ];
  const ask = `How large can the error be at ${f(`x = ${over(1, n)}`)}? Use the first term that is left out.`;
  return fractionOf(ask, given, 1, right, wrong, why);
}

const ANY_POWERS = [
  [1, 2],
  [-1, 2],
  [1, 3],
  [-1, 1],
  [-2, 1],
  [3, 2],
  [-1, 3],
];

function serAny(rng) {
  const [[p, q], a, n] = [rng.pick(ANY_POWERS), rng.int(1, 4), rng.int(2, 3)];
  const factors = Array.from({ length: n }, (_, k) => p - k * q);
  const top = product(factors) * a ** n;
  const bottom = q ** n * factorial(n);
  const parts = factors.map((v) => (v < 0 ? `\\left(${frac(v, q)}\\right)` : frac(v, q))).join(` ${DOT} `);
  const more = a > 1 ? `, times ${f(`${a}^${n}`)} from the ${f(`${a}x`)}.` : '.';
  const why = `The binomial series: ${f(tall(parts, `${n}!`))}${more}`;
  const wrong = [
    [-top, bottom],
    [top * factorial(n), bottom],
    [p * a ** n, q ** n],
    [top, bottom * n],
  ];
  const ask = `This is written as a power series around 0. Which number stands in front of ${f(`x^${n}`)}?`;
  return fractionOf(ask, `(1 + ${inFront(a)}x)^{${q > 1 ? `${p}/${q}` : p}}`, top, bottom, wrong, why);
}

const EIGHTHS = [
  [1, 0],
  [1, 1],
  [0, 1],
  [-1, 1],
  [-1, 0],
  [-1, -1],
  [0, -1],
  [1, -1],
];

function serTurn(rng) {
  const size = rng.int(1, 9);
  const eighths = rng.int(1, 7) * rng.pick([1, -1]);
  const half = eighths % 2 === 0;
  const [a, b] = EIGHTHS[mod(eighths, 8)].map((v) => size * v + 0);
  const [n, d] = lowest(eighths, 4);
  const top = `${n < 0 ? '-' : ''}${inFront(abs(n))}i\\pi${d === 1 ? '' : `/${d}`}`;
  const front = half ? inFront(size) : `${inFront(size)}\\sqrt{2} \\, `;
  const why = [`${f('e^{ix} = \\cos x + i \\sin x')} is on the unit circle, at the angle ${f(`${eighths * 45}^\\circ`)}.`];
  if (!half) why.push(`Its parts are ${f(tall(1, `${ROOT}{2}`))} in size.`);
  if (size > 1 || !half) why.push('Then stretch it.');
  const wrong = [
    [-a, -b],
    [b, a],
    [a, -b],
    [-a, b],
  ];
  return complex('Write this without an exponent.', `${front}e^{${top}}`, [a, b], wrong, why.join(' '));
}

function serBounce(rng) {
  const [h, q] = [rng.int(1, 12), rng.int(2, 6)];
  const p = properPair(rng, q);
  const [n, d] = [h * (q + p), q - p];
  const all = f(`${h} + 2 ${DOT} ${tall(frac(h * p, q), `1 - ${frac(p, q)}`)}`);
  const start = `A ball falls from a height of ${h} m. After every bounce, it reaches ${f(frac(p, q))} of the height before.`;
  const near = [
    [h * q, d],
    [n + h * q, d],
    [2 * h * q, d],
    [h * p, d],
    [n + 1, d],
    [n + 2, d],
  ];
  return {
    prompt: `${start} How many meters does it travel in all?`,
    right: f(frac(n, d)),
    accept: [slash(n, d)],
    match: 'math',
    form: 'simplest',
    wrong: near.map((w) => f(frac(...w))),
    why: `It falls ${h} m once. All other heights come twice, up and down: ${all}.`,
  };
}

const SOLVE_START = 'Solve this. Find the function that fits the start.';
const DOORS = [
  'It swings back and forth forever',
  'It swings, and the swings get smaller and smaller',
  'It goes back as fast as possible without swinging',
  'It creeps back without swinging, slower than it could',
];

const group = (s) => (/^(\d+|\w(\^\d)?)$/.test(s) ? s : `(${s})`);
/** The TeX of a solution as somebody types it. */
const typing = (tex) =>
  tex
    .replace(/\^\{([^{}]*)\}/g, (_, up) => `^${group(up)}`)
    .replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, (_, top, bottom) => `${group(top)}/${group(bottom)}`)
    .replaceAll('\\', '')
    .replaceAll('{', '(')
    .replaceAll('}', ')');

/** `-3e^{2x}` from -3 and 2. */
const grown = (a, k, letter = 'x') => `${lead(a)}e^{${lead(k)}${letter}}`;

/** An equation, and what the function and its slope are at 0. */
const startAt = (equation, ...facts) => [equation, ...facts.map((v, i) => `y${"'".repeat(i)}(0) = ${v}`)].join(', \\quad ');

/** `y'' - 3y' + 2y = 0` from -3 and 2. */
const second = (b, c, right = '0') => `${["y''", ...(b ? [joined(b, "y'", true)] : []), ...(c ? [joined(c, 'y', true)] : [])].join(' ')} = ${right}`;

const solution = (ask, tex, right, wrong, why) => math(ask, tex, right, typing(right), without(wrong, right), why);

function deqSlope(rng) {
  const [a, b, c, p, q] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), nonzero(rng, -9, 9), rng.int(-6, 6), rng.int(-6, 6)];
  const right = a * p + b * q + c;
  const given = `y' = ${term(a, 1)} ${joined(b, 'y', true)} ${nextNumber(c)}`;
  const why = `Put in ${f(`x = ${p}`)} and ${f(`y = ${q}`)}. The right side is the slope there.`;
  const wrong = [a * q + b * p + c, a * p + b * q + 0, a * p - b * q + c, 0 - right];
  return whole(`What slope does the solution through ${f(`(${p}, ${q})`)} have at this point?`, given, right, without(wrong, right), why);
}

const triedK = (a) => `K e^{${term(a, 1)}}`;

function deqFits(rng) {
  const a = nonzero(rng, -4, 4);
  let b = nonzero(rng, -6, 6);
  const c = nonzero(rng, -9, 9);
  if (a + b === 0) b += b === -1 ? 2 : 1;
  const both = `${lead(a + b)}K`;
  const e = `e^{${term(a, 1)}}`;
  const start = `The derivative of ${f(triedK(a))} is ${f(`${lead(a)}K ${e}`)}.`;
  const why = `${start} So the left side is ${f(`${both} ${e}`)}, and ${f(`${both} = ${c}`)}.`;
  const wrong = [
    [c, a],
    [c, b],
    [c, a - b],
    [a + b, c],
    [c * (a + b), 1],
  ];
  return fractionOf(`For which number K does ${f(`y = ${triedK(a)}`)} solve this?`, `y' ${joined(b, 'y', true)} = ${grown(c, a)}`, c, a + b, wrong, why);
}

function deqEuler(rng) {
  const [a, b, s] = [nonzero(rng, -3, 3), nonzero(rng, -4, 4), rng.int(1, 8)];
  const n = s * (2 + b) ** 2 + a;
  const first = `The first step goes to ${f(frac(s * (2 + b), 2))}: the slope at the start is ${f(b * s)}, and the step is ${f(frac(1, 2))} wide.`;
  const why = `${first} There, take the slope ${f(frac(a + b * s * (2 + b), 2))} for the second step.`;
  const wrong = [
    [s * (1 + b), 1],
    [s * (2 + b) ** 2, 4],
    [s * (2 + b), 2],
    [n + a, 4],
    [2 * n, 4],
  ];
  const ask = `What does Euler's method with two steps give for ${f('y(1)')}?`;
  return fractionOf(ask, startAt(`y' = ${term(a, 1)} ${joined(b, 'y', true)}`, s), n, 4, wrong, why);
}

function deqDouble(rng) {
  const [a, m, d] = [10 * rng.int(1, 9), rng.int(2, 5), rng.int(2, 12)];
  const [times, all] = [2 ** m, m * d];
  const start = `There's ${times} times as much, and ${f(`${times} = 2^${m}`)}.`;
  const why = `${start} So it doubled ${m} times in ${all} hours: ${f(`${all} : ${m} = ${d}`)}.`;
  const ask = 'Bacteria grow in proportion to how many there are. After how many hours have they doubled?';
  return whole(ask, `y(0) = ${a}, \\quad y(${all}) = ${a * times}`, d, without([Math.floor(all / 2), all, m, 2 * d], d), why);
}

function deqHalf(rng) {
  const [left, n, h] = [rng.int(1, 12), rng.int(2, 5), rng.int(2, 15)];
  const a = left * 2 ** n;
  const why = `${n * h} days are ${n} half-lives, so halve it ${n} times: ${f(`${a} : 2^${n} = ${left}`)}.`;
  const ask = `A substance has a half-life of ${h} days. How many grams are left after ${n * h} days?`;
  return whole(ask, `y(0) = ${a}`, left, without([left * 2, Math.floor(a / n), a / 2, 2 ** n], left), why);
}

function deqRest(rng) {
  const [a, b, down] = [rng.int(2, 9), rng.int(1, 30), rng.int(0, 1)];
  const given = down ? `y' = ${b} - ${a}y` : `y' = ${a}y - ${b}`;
  const kind = down ? "It's stable, because the number in front of y is negative." : "It's unstable, because the number in front of y is positive.";
  const why = `It rests where the slope is 0. ${f(`${a}y = ${b}`)} gives ${f(`y = ${frac(b, a)}`)}. ${kind}`;
  const wrong = [
    [-b, a],
    [a, b],
    [b, 1],
    [0, 1],
    [b - a, 1],
  ];
  return fractionOf('At which height does nothing change?', given, b, a, wrong, why);
}

function deqStable(rng) {
  const [p, up] = [rng.int(-9, 7), rng.int(0, 1)];
  const q = p + rng.int(1, 8);
  const both = [p, q].map((v) => (v ? `(${poly([1, -v], 'y')})` : 'y')).join('');
  const [best, other] = up ? [p, q] : [q, p];
  const start = `The slope is 0 at ${f(p)} and ${f(q)}, and it's ${up ? 'negative' : 'positive'} in between.`;
  const why = `${start} So everything between them moves to ${f(best)}, and so does everything on its other side.`;
  return whole('Which place of rest is stable?', `y' = ${up ? '' : '-'}${both}`, best, without([other, 0 - best, 0 - other, p + q], best), why);
}

function deqGap(rng) {
  const [k, rest, gap, out] = [rng.int(1, 6), nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(0, 1)];
  const s = rest + gap;
  const given = out ? `y' = ${lead(-k)}(${poly([1, -rest], 'y')})` : `y' = ${k * rest} - ${inFront(k)}y`;
  const put = (a, b, c) => `y = ${a} ${joined(b, `e^{${term(c, 1)}}`, true)}`;
  const start = `It rests at ${f(rest)}. The gap at the start is ${f(`${s} ${nextNumber(-rest)} = ${gap}`)}`;
  const wrong = [put(rest, -gap, -k), put(rest, gap, k), put(gap, rest, -k), put(rest, s || 1, -k), put(-rest, gap, -k)];
  return solution(SOLVE_START, startAt(given, s), put(rest, gap, -k), wrong, `${start}, and it shrinks with ${f(`e^{${term(-k, 1)}}`)}.`);
}

function deqLogistic(rng) {
  const [r, c, p] = [rng.int(1, 6), rng.int(2, 9), 5 * rng.int(1, 12)];
  const room = p * (c + 1);
  const put = (k, front, up) => `P = ${tall(k, `1 ${joined(front, grown(1, up, 't'), true)}`)}`;
  const why = `There are ${room - p} free places for ${p}, so C is ${f(`${room - p} : ${p} = ${c}`)}. The room is ${f(`K = ${room}`)}.`;
  const given = `P' = ${inFront(r)}P\\left(1 - ${tall('P', room)}\\right), \\quad P(0) = ${p}`;
  const wrong = [put(room, c, r), put(room, c + 1, -r), put(p, c, -r), put(room, p, -r), put(room, -c, -r)];
  return solution(SOLVE_START, given, put(room, c, -r), wrong, why);
}

const powerOfX = (n) => ['', 'x', 'x^2', 'x^3', 'x^4'][n];

function deqApart(rng) {
  const [n, m, c] = [rng.int(0, 3), nonzero(rng, -5, 5), nonzero(rng, -9, 9)];
  const a = m * (n + 1);
  const put = (front, k, up) => `y = ${lead(front)}e^{${term(k, up)}}`;
  const separated = f(`${tall(1, 'y')} \\, dy = ${term(a, n)} \\, dx`);
  const why = `Separate: ${separated}. Integrating gives ${f(`\\ln|y| = ${term(m, n + 1)} + C`)}, and the start gives the ${f(c)}.`;
  const wrong = [put(c, -m, n + 1), put(c, n ? a : 2 * m, n + 1), put(c, m, n + 2), put(c === 1 ? 2 : 1, m, n + 1), put(-c, m, n + 1)];
  return solution(SOLVE_START, startAt(`y' = ${lead(a)}${powerOfX(n)}${n ? ' ' : ''}y`, c), put(c, m, n + 1), wrong, why);
}

function deqSquare(rng) {
  const [a, c] = [nonzero(rng, -6, 6), rng.int(2, 9)];
  const put = (front, k) => `y = ${tall(1, `${front} ${joined(-k, 'x^2', true)}`)}`;
  const separated = f(`${tall(1, 'y^2')} \\, dy = ${term(2 * a, 1)} \\, dx`);
  const why = `Separate: ${separated}. Integrating gives ${f(`-${tall(1, 'y')} = ${term(a, 2)} + C`)}, and the start gives ${f(`C = ${-c}`)}.`;
  const wrong = [put(c, -a), put(c, 2 * a), put(c + 1, a), `y = ${over(1, c)} ${joined(a, 'x^2', true)}`, put(c * c, a)];
  return solution(SOLVE_START, `y' = ${term(2 * a, 1)} y^2, \\quad y(0) = ${over(1, c)}`, put(c, a), wrong, why);
}

function deqRoot(rng) {
  const [a, c] = [nonzero(rng, -9, 9), rng.int(1, 9)];
  const put = (s, k, sign = '') => `y = ${sign}${ROOT}{${s} ${joined(k, 'x^2', true)}}`;
  const separated = f(`y \\, dy = ${term(a, 1)} \\, dx`);
  const start = `Separate: ${separated}. Integrating gives ${f(`y^2 = ${term(a, 2)} + C`)}, and the start gives ${f(`C = ${c * c}`)}.`;
  const why = `${start} It starts above 0, so take the positive root.`;
  const wrong = [put(c * c, -a), put(c * c, a, '-'), put(c > 1 ? c : 2, a), put(c * c, 2 * a), `y = ${c} ${joined(a, 'x', true)}`];
  return solution(SOLVE_START, startAt(`y' = ${a < 0 ? '-' : ''}${tall(term(abs(a), 1), 'y')}`, c), put(c * c, a), wrong, why);
}

function deqFactor(rng) {
  const [n, m, end] = [rng.int(-1, 2), nonzero(rng, -5, 5), rng.pick(['x', 'x^2', 'e^x', '1'])];
  const up = (k, power) => `e^{${term(k, power)}}`;
  const ask = `Which factor turns the left side into one derivative? Take the simplest one, for ${f('x > 0')}.`;
  if (n < 0) {
    const part = tall(abs(m), 'x');
    const log = `${lead(m)}\\ln x`;
    const why = `The integral of ${f(m > 0 ? part : `-${part}`)} is ${f(log)}, and ${f(`e^{${log}} = x^{${m}}`)}.`;
    const wrong = [`x^{${-m}}`, up(m, 1), `${abs(m) > 1 ? m : 2 * m}x`, `x^{${m === -1 ? -2 : m + 1}}`, log];
    return solution(ask, `y' ${m < 0 ? '-' : '+'} ${part} \\, y = ${end}`, `x^{${m}}`, wrong, why);
  }
  const a = m * (n + 1);
  const why = `The factor is e to the power of the integral of ${f(term(a, n))}. That integral is ${f(term(m, n + 1))}.`;
  const wrong = [up(-m, n + 1), n ? up(a, n) : up(2 * m, 1), up(m, n + 2), term(m, n + 1), up(2 * a, n + 1)];
  return solution(ask, `y' ${joined(a, `${powerOfX(n)}${n ? ' ' : ''}y`, true)} = ${end}`, up(m, n + 1), wrong, why);
}

function deqLinear(rng) {
  const [n, m, k, rest] = [rng.int(1, 3), rng.int(1, 3), rng.int(1, 5), nonzero(rng, -6, 6)];
  const put = (front, up, c, down) => `y = ${term(front, up)} ${c < 0 ? '-' : '+'} ${tall(abs(c), powerOfX(down))}`;
  const factor = powerOfX(n);
  const line = f(`\\left(${factor} y\\right)' = ${term(k * (m + n), m + n - 1)}`);
  const why = `Divide by x. The factor is ${f(factor)}, and it gives ${line}. Integrate, divide by ${f(factor)}, and use the start.`;
  const given = `x y' + ${inFront(n)}y = ${term(k * (m + n), m)}, \\quad y(1) = ${k + rest}`;
  const wrong = [put(k, m, -rest, n), put(k, m, rest, n + 1), put(k * (m + n), m, rest, n), put(k, m + 1, rest, n), put(k + 1, m, rest, n)];
  return solution(SOLVE_START, given, put(k, m, rest, n), wrong, why);
}

function deqTank(rng) {
  const [r, share, c, j] = [rng.int(2, 8), rng.pick([10, 20, 25, 50]), rng.int(5, 30), rng.int(0, 60)];
  const [into, all] = [r * c, r * share];
  const right = into - j;
  const tank = `A tank holds ${all} liters. Salt water with ${c} grams per liter flows in, ${r} liters a minute. It mixes, and ${r} liters a minute flow out.`;
  const ask = `${tank} How fast does the salt change, in grams a minute, when Q grams are in the tank?`;
  const start = `In: ${f(`${r} ${DOT} ${c} = ${into}`)} grams a minute.`;
  const why = `${start} Out: ${r} of the ${all} liters, so ${f(tall('Q', share))}, and that's ${f(j)}.`;
  return whole(ask, `Q = ${share * j}`, right, without([into, 0 - right, into + j, j, c - j], right), why);
}

function deqZeros(rng) {
  const q = rng.int(-7, 5);
  const p = q + rng.int(1, 8);
  const [b, c] = [0 - (p + q), p * q + 0];
  const quadratic = ['r^2', ...(b ? [joined(b, 'r', true)] : []), ...(c ? [nextNumber(c)] : [])].join(' ');
  const why = `Put it in and divide by ${f('e^{rx}')}: ${f(`${quadratic} = 0`)}. The zeros are ${f(p)} and ${f(q)}.`;
  const ask = `${f('y = e^{rx}')} solves this for two numbers r. What is the larger one?`;
  return whole(ask, second(b, c), p, without([q, 0 - q, 0 - p, b], p), why);
}

function deqTwo(rng) {
  const [p, a, b] = [nonzero(rng, -3, 4), nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const q = p - rng.int(1, 4) || -1;
  const put = (c, up, d, down) => `y = ${grown(c, up)} ${joined(d, grown(1, down), true)}`;
  const slope = p * a + q * b;
  const facts = `${f(`A + B = ${a + b}`)} and ${f(`${lead(p)}A ${joined(q, 'B', true)} = ${slope}`)}`;
  const why = `The zeros of the quadratic are ${f(p)} and ${f(q)}. The start gives ${facts}.`;
  const wrong = [put(b, p, a, q), put(a, p + 1 || 1, b, q), put(a, p, -b, q), put(-a, p, b, q), put(a + 1 || 1, p, b, q), put(a, p, b + 1 || 1, q)];
  return solution(SOLVE_START, startAt(second(0 - (p + q), p * q), a + b, slope), put(a, p, b, q), wrong, why);
}

function deqTwin(rng) {
  const [r, a, b] = [nonzero(rng, -5, 5), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const put = (c, d, up) => `y = (${c} ${joined(d, 'x', true)})e^{${term(up, 1)}}`;
  const start = `The quadratic is ${f(`(${poly([1, -r], 'r')})^2 = 0`)}, with only one zero.`;
  const why = `${start} So it's ${f(`(A + Bx)e^{${term(r, 1)}}`)}. The slope at 0 is ${f(`${lead(r)}A + B`)}.`;
  const wrong = [put(a, r * a + b || 1, r), put(a, b, -r), put(b, a, r), put(a, -b, r), put(-a, b, r)];
  return solution(SOLVE_START, startAt(second(-2 * r, r * r), a, r * a + b), put(a, b, r), wrong, why);
}

const turned = (name, w) => `\\${name}(${inFront(w)}x)`;

function deqWave(rng) {
  const [w, a, b] = [rng.int(1, 7), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const put = (c, d, k) => `y = ${lead(c)}${turned('cos', k)} ${joined(d, turned('sin', k), true)}`;
  const i = `${inFront(w)}i`;
  const why = `The zeros of ${f(`r^2 + ${w * w} = 0`)} are ${f(i)} and ${f(`-${i}`)}. The height at 0 is A, and the slope is ${f(`${inFront(w)}B`)}.`;
  const wrong = [put(b, a, w), put(a, w > 1 ? b * w : b + 1 || 2, w), put(a, b, w > 1 ? w * w : 2), put(a, -b, w), put(-a, b, w)];
  return solution(SOLVE_START, startAt(second(0, w * w), a, b * w), put(a, b, w), wrong, why);
}

function deqFade(rng) {
  const [a, w] = [nonzero(rng, -4, 4), rng.int(1, 6)];
  const put = (up, k) => `y = e^{${term(up, 1)}}\\left(A ${turned('cos', k)} + B ${turned('sin', k)}\\right)`;
  const right = put(a, w);
  const [b, c] = [-2 * a, a * a + w * w];
  const wrong = [put(-a, w), put(a, w > 1 ? w * w : 2), put(2 * a, w), `y = A e^{${term(a, 1)}} + B e^{${term(w, 1)}}`, put(a, w + 1)];
  const zeros = `${f(`${a} + ${inFront(w)}i`)} and ${f(`${a} - ${inFront(w)}i`)}`;
  const start = `The zeros of ${f(`r^2 ${joined(b, 'r', true)} + ${c} = 0`)} are ${zeros}.`;
  return {
    prompt: `What are all solutions?\n\n${f(second(b, c))}`,
    right: f(right),
    wrong: without(wrong, right).map(f),
    why: `${start} The real part goes into the exponent, the imaginary part into the waves.`,
  };
}

const DOOR_REASONS = [
  "There's no friction, so the swings never get smaller.",
  "That's negative, so there are waves, and the friction makes them smaller.",
  "That's 0, the case between swinging and creeping.",
  "That's positive, so there are two real zeros and no waves.",
];

function deqDoor(rng) {
  const [kind, m, more] = [rng.int(0, 3), rng.int(1, 5), rng.int(1, 6)];
  const [b, c] = [
    [0, m * m + more],
    [2 * m, m * m + more],
    [2 * m, m * m],
    [2 * m + more, m * (m + more)],
  ][kind];
  return {
    prompt: `A door closes by this equation. What does it do?\n\n${f(second(b, c))}`,
    right: DOORS[kind],
    wrong: DOORS.filter((_, i) => i !== kind),
    why: `Under the root stands ${f(`${b}^2 - 4 ${DOT} ${c} = ${b * b - 4 * c}`)}. ${DOOR_REASONS[kind]}`,
  };
}

function deqPush(rng) {
  const b = rng.int(-4, 4);
  let c = nonzero(rng, -6, 6);
  const [m, k] = [nonzero(rng, -3, 3), nonzero(rng, -5, 5)];
  if (m * m + b * m + c === 0) c += c === -1 ? 2 : 1;
  const size = m * m + b * m + c;
  const put = (front, up) => `y = ${grown(front, up)}`;
  const left = `${lead(size)}K`;
  const why = `Try ${f(`y = ${triedK(m)}`)}. The left side is ${f(`${left} e^{${term(m, 1)}}`)}, so ${f(`${left} = ${k * size}`)}.`;
  const ask = "Find one solution. It's a number times the function on the right side.";
  const wrong = [put(k * size, m), put(-k, m), put(k, -m), put(k + 1 || 1, m), put(k - 1 || -1, m)];
  return solution(ask, second(b, c, grown(k * size, m)), put(k, m), wrong, why);
}

function deqLine(rng) {
  const [b, c, k, n] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), nonzero(rng, -5, 5), rng.int(-6, 6)];
  const put = (up, more) => `y = ${poly([up, more])}`;
  const end = b * k + c * n;
  const start = `Try ${f('y = Kx + L')}. In front of x, ${f(`${lead(c)}K = ${c * k}`)}.`;
  const why = `${start} Without x, ${f(`${lead(b)}K ${joined(c, 'L', true)} = ${end}`)}.`;
  const wrong = [put(k, end), put(k, n ? -n : 1), put(c * k, n), put(-k, n), put(k, n + 1), put(k, n - 1)];
  return solution('Find the solution that is a straight line.', second(b, c, poly([c * k, end])), put(k, n), wrong, why);
}

function deqRhythm(rng) {
  const [w, h] = [rng.int(1, 6), rng.int(1, 9)];
  const m = rng.int(0, 1) || w === 1 ? w + rng.int(1, 4) : rng.int(1, w - 1);
  const d = w * w - m * m;
  const why = `Put it in: ${f(`\\left(${w * w} - ${m * m}\\right)K = ${h}`)}. The closer the two rhythms are, the higher it swings.`;
  const wrong = [
    [-h, d],
    [h, w * w + m * m],
    [h, w - m],
    [h, w * w],
    [h, m * m],
  ];
  const wave = turned('cos', m);
  return fractionOf(`One solution is ${f(`y = K ${wave}`)}. What is K?`, second(0, w * w, `${inFront(h)}${wave}`), h, d, wrong, why);
}

export const SHAPES = ['Skewed to the right', 'Skewed to the left', 'About symmetric', 'It has two peaks'];
/** Distances from the mean that add up to 0. The variance of the whole group is a whole number, then its root is one, and then the variance of a sample is. */
const EVEN = [
  [-3, -1, 1, 3],
  [-2, 0, 0, 2],
  [-4, -2, 2, 4],
  [-1, -1, 1, 1],
  [-5, -1, 1, 5],
  [-2, -1, 0, 1, 2],
  [-3, -3, 0, 0, 3, 3],
  [-2, -2, 1, 3, 0, 0],
];
const ROOTED = [
  [-3, -1, -1, -1, 0, 0, 2, 4],
  [-1, -1, -1, -1, 4],
  [-4, 1, 1, 1, 1],
  [-7, -1, 1, 7],
  [-1, -1, 1, 1],
  [-5, -5, 5, 5],
  [-2, -2, 2, 2],
];
const SAMPLES = [
  [-3, 0, 3],
  [-1, 0, 1],
  [-3, 0, 0, 3],
  [-2, -2, 1, 3],
  [-3, -1, 2, 2],
  [-2, -2, 0, 2, 2],
  [-1, -1, -1, -1, 4],
  [-4, 1, 1, 1, 1],
];
// prettier-ignore
const SPEED_PAIRS = [[60, 40, 48], [30, 60, 40], [20, 30, 24], [10, 15, 12], [3, 6, 4], [12, 4, 6], [40, 10, 16], [90, 45, 60], [80, 20, 32], [100, 25, 40], [6, 2, 3], [15, 30, 20], [12, 6, 8], [70, 30, 42]];

const rowOf = (vs) => vs.join(', ');
const totalOf = (vs) => vs.reduce((a, b) => a + b, 0);
const upward = (vs) => [...vs].sort((a, b) => a - b);

/** `n` halves (or tenths) as a decimal. */
function parts(n, bottom) {
  const rest = abs(n) % bottom;
  return `${n < 0 ? '-' : ''}${div(abs(n), bottom)}${rest ? `.${div(rest * 10, bottom)}` : ''}`;
}

/** A question whose answer may end in .5, or in tenths. The numbers count halves or tenths. */
function inParts(ask, tex, right, bottom, wrong, why) {
  const near = without([...wrong, right + bottom, right - 1, right + 1, right + 2 * bottom], right);
  const text = (n) => parts(n, bottom);
  return math(ask, tex, text(right), text(right), near.map(text), why);
}

/** Two times the median, which is always whole. */
function twiceMiddle(list) {
  const vs = upward(list);
  return vs[div(vs.length - 1, 2)] + vs[div(vs.length, 2)];
}

const some = (rng, count, low, high) => Array.from({ length: count }, () => rng.int(low, high));

function datMean(rng) {
  const n = rng.int(4, 6);
  const vs = some(rng, n, 1, 20);
  vs[n - 1] += mod(-totalOf(vs), n);
  const total = totalOf(vs);
  const m = total / n;
  const why = `The total is ${f(total)}. Share it equally: ${f(`${total} : ${n} = ${m}`)}.`;
  const wrong = [div(total, n - 1), div(twiceMiddle(vs), 2), Math.max(...vs) - Math.min(...vs), total];
  return whole("What's the mean?", rowOf(vs), m, without(wrong, m), why);
}

function datMissing(rng) {
  const [n, m] = [rng.int(4, 6), rng.int(16, 40)];
  const vs = Array.from({ length: n - 1 }, () => m + rng.int(-3, 3));
  const had = totalOf(vs);
  const x = n * m - had;
  const start = `All ${n} together must be ${f(`${n} ${DOT} ${m} = ${n * m}`)}.`;
  const why = `${start} The others make ${f(had)}, so ${f(`${n * m} - ${had} = ${x}`)} is missing.`;
  return whole(`The mean of these numbers is ${m}. What's x?`, `${rowOf(vs)}, x`, x, without([m, 2 * m - x, abs(had - (n - 1) * m)], x), why);
}

function datNext(rng) {
  const [k, a, up] = [rng.int(3, 5), rng.int(60, 80), rng.int(1, 3)];
  const b = a + up;
  const x = (k + 1) * b - k * a;
  const why = `You need ${f(`${k + 1} ${DOT} ${b} = ${(k + 1) * b}`)} points in all, and you have ${f(`${k} ${DOT} ${a} = ${k * a}`)}.`;
  const ask = `Your mean after ${k} tests is ${a}. How many points do you need in the next one for a mean of ${b}?`;
  return whole(ask, `\\bar{x} = ${a} \\to ${b}`, x, without([b, 2 * b - a, b + k, a + k], x), why);
}

function datJoin(rng) {
  const [a, t, m] = [rng.int(1, 4), rng.pick([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5]), rng.int(40, 70)];
  const b = (a % 4) + 1;
  const [p, q, u, v] = [10 * a, 10 * b, m + b * t, m - a * t];
  const why = `Go back to the totals: ${f(`${p} ${DOT} ${u} + ${q} ${DOT} ${v} = ${p * u + q * v}`)}. Divide that by all ${p + q} people.`;
  const ask = `One group has ${p} people with the first mean, and another has ${q} people with the second. What's the mean of all together?`;
  const middle = div(u + v, 2);
  return whole(ask, `\\bar{x}_1 = ${u}, \\quad \\bar{x}_2 = ${v}`, m, without([middle, u, v, 2 * m - middle], m), why);
}

function datMedian(rng) {
  const n = rng.int(5, 8);
  const vs = some(rng, n, 1, 30);
  const right = twiceMiddle(vs);
  const isOdd = n % 2 === 1;
  const place = `The ${isOdd ? 'one' : 'two'} in the middle: ${f(parts(right, 2))}${isOdd ? '' : ', halfway between them'}.`;
  const wrong = [vs[div(n - 1, 2)] + vs[div(n, 2)], 2 * div(totalOf(vs), n), Math.min(...vs) + Math.max(...vs)];
  return inParts("What's the median?", rowOf(vs), right, 2, wrong, `In order, it's ${f(rowOf(upward(vs)))}. ${place}`);
}

function datMode(rng) {
  const v = rng.int(2, 20);
  const w = v + rng.pick([-2, -1, 1, 2, 3]);
  const vs = rng.shuffled([v, v, v, w, w, v + 5, v + 7, w + 9]);
  const why = `${f(v)} comes three times, more often than any other value.`;
  return whole("What's the mode?", rowOf(vs), v, without([3, w, Math.max(...vs), vs.length], v), why);
}

function datRange(rng) {
  const vs = some(rng, rng.int(5, 7), -12, 25);
  if (Math.min(...vs) === Math.max(...vs)) vs[0] += 3;
  const [low, high] = [Math.min(...vs), Math.max(...vs)];
  const size = high - low;
  const why = `The highest value minus the lowest: ${f(`${high} - ${inBrackets(low)} = ${size}`)}.`;
  return whole("What's the range?", rowOf(vs), size, without([high, high + low, abs(vs.at(-1) - vs[0]), vs.length], size), why);
}

/** Two times both quartiles of a list in order. The median of an odd list belongs to neither half. */
function halves(vs) {
  const half = div(vs.length, 2);
  return [twiceMiddle(vs.slice(0, half)), twiceMiddle(vs.slice(-half))];
}

function datQuartile(rng) {
  const [n, isThird] = [rng.int(6, 11), rng.int(0, 1)];
  const vs = upward(some(rng, n, 1, 40));
  const [low, high] = halves(vs);
  const [right, other] = isThird ? [high, low] : [low, high];
  const count = div(n, 2);
  const half = isThird ? vs.slice(-count) : vs.slice(0, count);
  const start = `${n % 2 ? 'Leave the median out. ' : ''}The ${isThird ? 'upper' : 'lower'} half is ${f(rowOf(half))}`;
  const wrong = [twiceMiddle(vs), other, 2 * vs.at(isThird ? -1 : 0)];
  return inParts(`What's the ${isThird ? 'third' : 'first'} quartile?`, rowOf(vs), right, 2, wrong, `${start}, and its middle is ${f(parts(right, 2))}.`);
}

function datIqr(rng) {
  const vs = upward(some(rng, rng.int(6, 11), 1, 40));
  const [low, high] = halves(vs);
  const why = `${f(`Q_1 = ${parts(low, 2)}`)} and ${f(`Q_3 = ${parts(high, 2)}`)}. The IQR is the distance between them.`;
  return inParts("What's the interquartile range?", rowOf(vs), high - low, 2, [2 * (vs.at(-1) - vs[0]), high + low, twiceMiddle(vs)], why);
}

function datFence(rng) {
  const [low, k, isUpper] = [rng.int(10, 60), rng.int(1, 10), rng.int(0, 1)];
  const high = low + 2 * k;
  const right = isUpper ? high + 3 * k : low - 3 * k;
  const go = `Go that far ${isUpper ? 'up from the third' : 'down from the first'} quartile.`;
  const why = `The box is ${f(2 * k)} long, and 1.5 times that is ${f(3 * k)}. ${go}`;
  const wrong = isUpper ? [high + 2 * k, low + 3 * k, 3 * k] : [low - 2 * k, high - 3 * k, 3 * k];
  return whole(`Where is the ${isUpper ? 'upper' : 'lower'} fence for outliers?`, `Q_1 = ${low}, \\quad Q_3 = ${high}`, right, without(wrong, right), why);
}

function datStranger(rng) {
  const [b, s, far] = [rng.int(30, 60), rng.int(1, 3), rng.int(0, 1)];
  const near = [0, 1, 1, 2, 3, 3, 4].map((d) => b + s * d);
  const x = far ? b + s * rng.int(12, 18) : b - s * rng.int(8, 9);
  const vs = far ? [...near, x] : [x, ...near];
  const [low, high] = halves(vs);
  const why = `The box goes from ${f(parts(low, 2))} to ${f(parts(high, 2))}, so 1.5 box lengths are ${f((3 * (high - low)) / 4)}. ${f(x)} is further away than that.`;
  const wrong = far ? [vs[0], vs.at(-2), vs[3]] : [vs.at(-1), vs[1], vs[3]];
  return math('One of these values is an outlier. Which one?', rowOf(vs), String(x), String(x), wrong.map(String), why);
}

function datShare(rng) {
  const of = rng.pick([20, 25, 40, 50, 200, 500]);
  const p = of === 20 || of === 40 ? 5 * rng.int(1, 19) : 4 * rng.int(1, 24);
  const n = (of * p) / 100;
  const ask = `${n} of ${of} people say yes. What percentage is that?`;
  return whole(ask, tall(n, of), p, without([n, 100 - p, div(of, n), of - n], p), `${f(`${tall(n, of)} = ${tall(p, 100)}`)}`);
}

function datGrow(rng) {
  const [a, r] = [rng.pick([20, 40, 50, 60]), rng.pick([10, 20, 30, 50])];
  const b = a + (a * r) / 100;
  const start = `It goes up by ${b - a} percentage points.`;
  const why = `${start} Compared with the ${f(a)} before, that's ${f(`${tall(b - a, a)} = ${tall(r, 100)}`)}.`;
  return whole('A share goes up like this, in percent. By how many percent does it grow?', `${a} \\to ${b}`, r, without([b - a, b, 100 - r], r), why);
}

function datTable(rng) {
  const first = rng.int(0, 3);
  const [a, b] = [rng.int(2, 4), rng.int(2, 4)];
  const counts = [a, b, 10 - a - b];
  const vs = [first, first + rng.int(1, 2), first + rng.int(3, 5)];
  const total = totalOf(vs.map((v, i) => v * counts[i]));
  const sum = vs.map((v, i) => `${v} ${DOT} ${counts[i]}`).join(' + ');
  const why = `${f(`${sum} = ${total}`)}, for 10 people. So the mean is ${f(parts(total, 10))}.`;
  const said = `${counts[0]} of them say ${vs[0]}, ${counts[1]} say ${vs[1]}, and ${counts[2]} say ${vs[2]}.`;
  const wrong = [10 * vs[1], div(10 * totalOf(vs), 3), div(10 * total, 3)];
  return inParts(`10 people count their pets. ${said} What's the mean?`, '\\bar{x} = \\; ?', total, 10, wrong, why);
}

/** A list with distances from its mean out of a pattern, and the sum of their squares. */
function spreadOut(rng, patterns, most = 3) {
  const [p, s] = [rng.pick(patterns), rng.int(1, most)];
  const m = rng.int(8 * s, 8 * s + 30);
  return [rng.shuffled(p.map((d) => m + s * d)), s * s * totalOf(p.map((d) => d * d))];
}

const squaresOf = (vs, total) => `The mean is ${f(totalOf(vs) / vs.length)}, and the squared distances from it add up to ${f(total)}.`;

function datVariance(rng) {
  const [vs, total] = spreadOut(rng, EVEN, 2);
  const n = vs.length;
  const right = div(2 * total, n);
  const wrong = [2 * total, div(2 * total, n - 1), 2 * (Math.max(...vs) - Math.min(...vs))];
  const why = `${squaresOf(vs, total)} Divide by ${n}: ${f(parts(right, 2))}.`;
  return inParts("These are all the values there are. What's the variance?", rowOf(vs), right, 2, wrong, why);
}

function datSd(rng) {
  const [vs, total] = spreadOut(rng, ROOTED);
  const n = vs.length;
  const v = total / n;
  const s = Math.round(Math.sqrt(v));
  const why = `${squaresOf(vs, total)} ${f(`${total} : ${n} = ${v}`)}, and the root is ${f(s)}.`;
  const wrong = [v, Math.max(...vs) - Math.min(...vs), totalOf(vs) / n, total];
  return whole("These are all the values there are. What's the standard deviation?", rowOf(vs), s, without(wrong, s), why);
}

function datSample(rng) {
  const [vs, total] = spreadOut(rng, SAMPLES);
  const n = vs.length;
  const v = total / (n - 1);
  const why = `${squaresOf(vs, total)} For a sample, divide by one less than ${n}: ${f(`${total} : ${n - 1} = ${v}`)}.`;
  return whole("This is a sample. What's its variance?", rowOf(vs), v, without([div(total, n), total, totalOf(vs) / n], v), why);
}

function datMove(rng) {
  const [m, s, a, b, isMean] = [rng.int(5, 30), rng.int(2, 9), rng.pick([-3, -2, 2, 3, 4, 5]), nonzero(rng, -9, 9), rng.int(0, 1)];
  const right = isMean ? a * m + b : abs(a) * s;
  const given = `\\bar{x} = ${m}, \\quad s = ${s}, \\quad y = ${poly([a, b])}`;
  const why = isMean
    ? 'The mean moves along with the values: put it into the formula.'
    : `The spread only gets stretched, by ${f(abs(a))}. Adding a number doesn't change it.`;
  const wrong = isMean ? [a * m, m + b, a * m - b] : [abs(a) * s + b, s, a * a * s];
  return whole(`Every value x becomes y. What's the new ${isMean ? 'mean' : 'standard deviation'}?`, given, right, without(wrong, right), why);
}

function datZ(rng) {
  const [m, s, z] = [rng.int(20, 90), 2 * rng.int(1, 8), nonzero(rng, -6, 6)];
  const x = m + (z * s) / 2;
  const why = `${f(x)} is ${f(abs(x - m))} ${z > 0 ? 'above' : 'below'} the mean, and one standard deviation is ${f(s)}.`;
  return inParts("What's the z-score of x?", `\\mu = ${m}, \\quad \\sigma = ${s}, \\quad x = ${x}`, z, 2, [-z, 2 * (x - m), 2 * z], why);
}

function datZback(rng) {
  const [m, s, z] = [rng.int(30, 90), 2 * rng.int(1, 8), nonzero(rng, -6, 6)];
  const x = m + (z * s) / 2;
  const size = parts(z, 2);
  const why = `${f(`x = ${m} + ${z < 0 ? `(${size})` : size} ${DOT} ${s} = ${x}`)}`;
  return whole('Which value has this z-score?', `\\mu = ${m}, \\quad \\sigma = ${s}, \\quad z = ${size}`, x, without([2 * m - x, m + s, m + z, s * z], x), why);
}

function datGeo(rng) {
  const [p, k] = [rng.int(1, 5), rng.int(1, 4)];
  const q = p + rng.int(1, 4);
  let [a, b] = [k * p * p, k * q * q];
  const right = k * p * q;
  if (rng.int(0, 1)) [a, b] = [b, a];
  const why = `Growth multiplies: ${f(`${a} ${DOT} ${b} = ${a * b}`)}. The same factor twice gives that, so take the root.`;
  const ask = "Something grows by the first factor, and then by the second. What's the mean factor?";
  return whole(ask, `${a}, \\quad ${b}`, right, without([div(a + b, 2), a * b, a + b, abs(a - b)], right), why);
}

function datSpeed(rng) {
  const [a, b, right] = rng.pick(SPEED_PAIRS);
  const way = (a * b) / gcd(a, b);
  const start = `Take a way of ${way} kilometers.`;
  const why = `${start} You need ${f(`${way / a} + ${way / b} = ${way / a + way / b}`)} hours for ${f(2 * way)} kilometers there and back.`;
  const ask = "You go somewhere at the first speed and the same way back at the second, in kilometers per hour. What's your average speed?";
  return whole(ask, `${a}, \\quad ${b}`, right, without([div(a + b, 2), Math.min(a, b), abs(a - b)], right), why);
}

const SHAPE_REASONS = [
  'The mean is larger than the median. A long tail of large values pulls it to the right.',
  'The mean is smaller than the median. A long tail of small values pulls it to the left.',
  'Nothing pulls the mean to one side, so the two halves balance.',
];

function datShape(rng) {
  const [m, kind] = [rng.int(30, 90), rng.int(0, 2)];
  const gap = rng.int(8, 20);
  const given = `\\text{mean} = ${m + [gap, -gap, 0][kind]}, \\quad \\text{median} = ${m}`;
  return {
    prompt: `A list has one peak, and you know these two numbers. What's its shape most likely?\n\n${f(given)}`,
    right: SHAPES[kind],
    wrong: SHAPES.filter((_, i) => i !== kind),
    why: SHAPE_REASONS[kind],
  };
}

function datChange(rng) {
  const [n, k, isMean] = [rng.pick([5, 7, 8, 10, 20]), rng.int(2, 9), rng.int(0, 1)];
  const d = n * k;
  const right = isMean ? k : 0;
  const why = isMean
    ? `The total grows by ${d}, and ${n} values share it: ${f(`${d} : ${n} = ${k}`)}.`
    : "The largest value stays the largest, so the middle of the list doesn't notice.";
  const ask = `The largest of ${n} different values gets ${d} larger. By how much does the ${isMean ? 'mean' : 'median'} change?`;
  return whole(ask, `n = ${n}, \\quad +${d}`, right, without([d, isMean ? 0 : k, n], right), why);
}

/** Values m - k, m and m + k, where each end has the chance 1/n. The variance 2k²/n is whole. */
// prettier-ignore
const AROUND = [[2, 8], [4, 8], [6, 8], [2, 4], [4, 4], [3, 18], [3, 6], [6, 6], [3, 3], [6, 3], [5, 5], [5, 10], [10, 10]];
// prettier-ignore
const WORDS = ['LEVEL', 'NOON', 'BANANA', 'COFFEE', 'KAYAK', 'EGG', 'PEPPER', 'TOMATO', 'LETTER', 'BOOK', 'DAD', 'COCOA', 'ERROR', 'TREE', 'APPLE', 'PUZZLE', 'SEES', 'MAMMA'];
// prettier-ignore
const SPREADS = [[3, 4, 5], [6, 8, 10], [5, 12, 13], [8, 15, 17], [9, 12, 15], [7, 24, 25], [12, 16, 20], [20, 21, 29]];

/** A question whose answer is a chance. The wrong answers lie between 0 and 1 too. */
function chanceIs(ask, tex, n, d, wrong, why) {
  const near = [...wrong, [n + 1, d], [n - 1, d], [n + 2, d], [n - 2, d], [1, 2], [1, 3], [2, 3], [1, 4], [3, 4]];
  const texts = near.filter(([top, bottom]) => top > 0 && top < bottom).map((w) => frac(...w));
  return math(ask, tex, frac(n, d), slash(n, d), without(texts, frac(n, d)), why, 'simplest');
}

/** Formulas next to each other. */
const said = (...parts) => parts.join(', \\quad ');
const countOf = (count, name) => `${count} \\text{ ${name}}`;
const permutations = (n, k) => product(Array.from({ length: k }, (_, i) => n - i));
const binom = (n, k) => `\\binom{${n}}{${k}}`;

function chaSum(rng) {
  const t = rng.int(2, 12);
  const ways = 6 - abs(t - 7);
  const why = `${ways} of the 36 results ${ways === 1 ? 'has' : 'have'} this total: ${f(over(ways, 36))}.${reduced(ways, 36)}`;
  // prettier-ignore
  const near = [[1, 11], [ways, 12], [t, 36], [1, 6]];
  return chanceIs("You throw two dice. What's the chance of this total?", `\\text{total} = ${t}`, ways, 36, near, why);
}

function chaBag(rng) {
  const [r, b, g] = [rng.int(2, 9), rng.int(2, 9), rng.int(1, 9)];
  const [n, isnt] = [r + b + g, rng.int(0, 1) === 1];
  const good = isnt ? n - r : r;
  const why = `${good} of the ${n} marbles are ${isnt ? 'not red' : 'red'}: ${f(over(good, n))}.${reduced(good, n)}`;
  const ask = `You draw one marble from this bag. What's the chance that it ${isnt ? "isn't" : 'is'} red?`;
  // prettier-ignore
  const near = [[n - good, n], [r, b + g], [1, 3], [b, n]];
  return chanceIs(ask, said(countOf(r, 'red'), countOf(b, 'blue'), countOf(g, 'green')), good, n, near, why);
}

/** P(A), P(B) and P(A and B), given in parts of n. */
const threeChances = (left, right, both, n) => said(`P(A) = ${over(left, n)}`, `P(B) = ${over(right, n)}`, `P(A \\text{ and } B) = ${over(both, n)}`);

function chaOr(rng) {
  const [n, both, a, b] = [rng.pick([20, 24, 30, 40]), rng.int(1, 4), rng.int(2, 7), rng.int(2, 7)];
  const [left, right] = [a + both, b + both];
  const total = left + right - both;
  const sum = `${over(left, n)} + ${over(right, n)} - ${over(both, n)} = ${over(total, n)}`;
  const why = `Add both chances, and take away what you counted twice: ${f(sum)}.${reduced(total, n)}`;
  // prettier-ignore
  const near = [[left + right, n], [a + b, n], [left * right, n * n]];
  return chanceIs(`What's the chance ${f('P(A \\text{ or } B)')}?`, threeChances(left, right, both, n), total, n, near, why);
}

function chaNeither(rng) {
  const [both, a, b, none] = [rng.int(2, 8), rng.int(3, 12), rng.int(3, 12), rng.int(1, 9)];
  const [n, left, right] = [both + a + b + none, a + both, b + both];
  const any = a + b + both;
  const why = `${f(`${left} + ${right} - ${both} = ${any}`)} do at least one of them, so ${f(`${n} - ${any} = ${none}`)} do neither.`;
  const ask = `In a class of ${n}, this many play soccer, play chess, and do both. How many do neither?`;
  const near = [none + both, abs(n - left - right), n - left, n - right].filter(Boolean);
  return whole(ask, said(countOf(left, 'soccer'), countOf(right, 'chess'), countOf(both, 'both')), none, without(near, none), why);
}

function chaBoth(rng) {
  const [[a, b], [c, d]] = [proper(rng), proper(rng)];
  const [top, bottom] = [a * c, b * d];
  const why = `Neither one changes the other, so multiply: ${f(`${over(a, b)} ${DOT} ${over(c, d)} = ${over(top, bottom)}`)}.${reduced(top, bottom)}`;
  const sum = a * d + b * c;
  // prettier-ignore
  const near = [[sum, bottom], [a + c, b + d], [sum - top, bottom], [(b - a) * (d - c), bottom]];
  const ask = "A and B have nothing to do with each other. What's the chance that both happen?";
  return chanceIs(ask, said(`P(A) = ${over(a, b)}`, `P(B) = ${over(c, d)}`), top, bottom, near, why);
}

function chaOnce(rng) {
  const [d, n] = [rng.int(2, 5), rng.int(2, 4)];
  const [p, q] = lowest(rng.int(1, d - 1), d);
  const [top, bottom] = [(q - p) ** n, q ** n];
  const never = `(${over(q - p, q)})^${n} = ${over(top, bottom)}`;
  const why = `First the chance that it never happens: ${f(never)}. The rest is ${f(`1 - ${over(top, bottom)} = ${over(bottom - top, bottom)}`)}.`;
  const ask = `Something happens with this chance in each try. What's the chance that it happens at least once in ${n} tries?`;
  // prettier-ignore
  const near = [[top, bottom], [p ** n, bottom], [n * p, q], [bottom - p ** n, bottom]];
  return chanceIs(ask, `p = ${over(p, q)}`, bottom - top, bottom, near, why);
}

function chaPair(rng) {
  const [r, b, isMixed] = [rng.int(2, 7), rng.int(2, 7), rng.int(0, 1) === 1];
  const n = r + b;
  const below = n * (n - 1);
  const good = isMixed ? 2 * r * b : r * (r - 1);
  const product2 = isMixed ? `2 ${DOT} ${over(r, n)} ${DOT} ${over(b, n - 1)}` : `${over(r, n)} ${DOT} ${over(r - 1, n - 1)}`;
  const reason = isMixed
    ? 'Red and then blue, or blue and then red'
    : `After one red marble, ${r - 1} of the ${n - 1} that are left ${r === 2 ? 'is' : 'are'} red`;
  const why = `${reason}: ${f(`${product2} = ${over(good, below)}`)}.${reduced(good, below)}`;
  // prettier-ignore
  const near = isMixed ? [[r * b, below], [2 * r * b, n * n], [r * b, n * n], [1, 2]] : [[r * r, n * n], [r * (r - 1), n * n], [r * r, below], [r, n]];
  const ask = `You draw two marbles from this bag without putting the first back. What's the chance ${isMixed ? 'of one in each color' : 'that both are red'}?`;
  return chanceIs(ask, said(countOf(r, 'red'), countOf(b, 'blue')), good, below, near, why);
}

function chaGiven(rng) {
  const [n, both, a, b] = [rng.pick([20, 25, 40, 50]), rng.int(1, 7), rng.int(1, 5), rng.int(1, 5)];
  const [left, right] = [a + both, b + both];
  const share = `${over(both, n)} : ${over(right, n)} = ${over(both, right)}`;
  const why = `Only the ${right} cases with B count now, and A is true in ${both} of them: ${f(share)}.${reduced(both, right)}`;
  // prettier-ignore
  const near = [[both, left], [left, n], [both, n], [right, n]];
  return chanceIs(`You know that B happened. What's the chance ${f('P(A | B)')}?`, threeChances(left, right, both, n), both, right, near, why);
}

function chaTurn(rng) {
  const n = rng.int(4, 9);
  const a = rng.int(1, n - 1);
  const b = rng.pick(Array.from({ length: n }, (_, i) => i + 1).filter((v) => v !== a));
  const all = a + b;
  const start = `Both boxes are equally likely and hold ${n} marbles, so each of the ${all} red marbles is equally likely.`;
  const why = `${start} ${a} of them ${a === 1 ? 'is' : 'are'} in box 1: ${f(over(a, all))}.${reduced(a, all)}`;
  const ask = `Two boxes hold ${n} marbles each. You pick a box with a coin, draw one marble, and it's red. What's the chance that it came from box 1?`;
  const tex = said(`\\text{box 1: } ${countOf(a, 'red')}`, `\\text{box 2: } ${countOf(b, 'red')}`);
  // prettier-ignore
  const near = [[1, 2], [a, n], [b, all], [a, 2 * n]];
  return chanceIs(ask, tex, a, all, near, why);
}

const downFrom = (n, k) => Array.from({ length: k }, (_, i) => n - i).join(` ${DOT} `);

function chaOrders(rng) {
  const n = rng.int(3, 8);
  const right = factorial(n);
  const why = `${n} choices for the first place, ${n - 1} for the next, and so on: ${f(`${downFrom(n, n)} = ${right}`)}.`;
  const near = without([n * n, n ** n, factorial(n - 1), 2 ** n], right);
  return whole('In how many orders can this many people stand in a row?', countOf(n, 'people'), right, near, why);
}

function chaPlaces(rng) {
  const [n, k] = [rng.int(5, 12), rng.int(2, 3)];
  const right = permutations(n, k);
  const prizes = k === 2 ? 'first and second' : 'first, second and third';
  const why = `Every place has one person fewer to choose from: ${f(`${downFrom(n, k)} = ${right}`)}.`;
  const near = without([choose(n, k), n ** k, n * k, permutations(n, k + 1)], right);
  return whole(`This many people run a race. In how many ways can the ${prizes} place go?`, countOf(n, 'people'), right, near, why);
}

function chaTeam(rng) {
  const [n, k] = [rng.int(5, 12), rng.int(2, 4)];
  const right = choose(n, k);
  const why = `The order in a team doesn't matter: ${f(`${binom(n, k)} = ${over(permutations(n, k), factorial(k))} = ${right}`)}.`;
  const near = without([permutations(n, k), n * k, n ** k, choose(n, k - 1)], right);
  return whole(`How many different teams of ${k} can you make from this many people?`, countOf(n, 'people'), right, near, why);
}

function chaLetters(rng) {
  const word = rng.pick(WORDS);
  const n = word.length;
  const letters = [...new Set(word)];
  const sizes = letters.map((c) => word.split(c).length - 1).filter((k) => k > 1);
  const all = factorial(n);
  const right = all / product(sizes.map(factorial));
  const equal = sizes.map((k) => `${k}!`).join(` ${DOT} `);
  const why = `${n} letters have ${f(`${n}! = ${all}`)} orders, but swapping equal letters changes nothing: ${f(`${tall(`${n}!`, equal)} = ${right}`)}.`;
  const near = without([all, factorial(letters.length), all / 2, right * 2], right);
  return whole('How many different words, with or without a meaning, can you make from all these letters?', `\\text{${word}}`, right, near, why);
}

function chaHeads(rng) {
  const n = rng.int(3, 6);
  const k = rng.int(1, n - 1);
  const [ways, below] = [choose(n, k), 2 ** n];
  const why = `${f(`${binom(n, k)} = ${ways}`)} of the ${f(`2^${n} = ${below}`)} results have exactly ${k}: ${f(over(ways, below))}.${reduced(ways, below)}`;
  // prettier-ignore
  const near = [[1, below], [k, n], [1, n + 1], [k, below], [1, 2]];
  return chanceIs(`You toss a coin ${n} times. What's the chance of exactly this many heads?`, countOf(k, k === 1 ? 'head' : 'heads'), ways, below, near, why);
}

function chaDraws(rng) {
  const [a, b, k] = [rng.int(2, 5), rng.int(2, 5), rng.int(2, 3)];
  const j = rng.int(Math.max(0, k - b), Math.min(k, a)) || 1;
  const [ways, below] = [choose(a, j), choose(a + b, k)];
  const good = ways * choose(b, k - j);
  const counted = `${f(`${binom(a, j)} ${DOT} ${binom(b, k - j)} = ${good}`)} of the ${f(`${binom(a + b, k)} = ${below}`)} ways to take ${k}`;
  const why = `${counted}: ${f(over(good, below))}.${reduced(good, below)}`;
  const ask = `You take ${k} pieces of fruit from this basket without looking. What's the chance of exactly ${j} ${j === 1 ? 'apple' : 'apples'}?`;
  // prettier-ignore
  const near = [[ways, below], [j, k], [a, a + b], [a ** j * b ** (k - j), (a + b) ** k], [1, below]];
  return chanceIs(ask, said(countOf(a, 'apples'), countOf(b, 'pears')), good, below, near, why);
}

function chaExpect(rng) {
  const [p, q] = [rng.int(1, 4), rng.int(1, 4)];
  const [a, b] = [rng.int(1, 5), rng.int(6, 12)];
  const right = a * p + b * q;
  const [none, low, high] = [10 - p - q, p, q].map((n) => parts(n, 10));
  const sum = `0 ${DOT} ${none} + ${a} ${DOT} ${low} + ${b} ${DOT} ${high} = ${parts(right, 10)}`;
  const near = [div((a + b) * 10, 3), 5 * (a + b), b * q, a * q + b * p];
  const tex = said(`P(0) = ${none}`, `P(${a}) = ${low}`, `P(${b}) = ${high}`);
  return inParts(`X can be 0, ${a} or ${b}. What's its expected value?`, tex, right, 10, near, `Multiply each value by its chance, and add: ${f(sum)}.`);
}

function chaGame(rng) {
  const [n, m] = [rng.pick([4, 5, 6, 8, 10, 20]), rng.int(3, 9)];
  const cost = m + rng.pick([-1, 1, 2, 3]);
  const right = m - cost;
  const won = `On average you win ${f(`${n * m} ${DOT} ${over(1, n)} = ${m}`)} points for ${cost} that you pay`;
  const ask = `A game costs ${cost} points. You win ${n * m} points with this chance, and nothing otherwise. How many points do you gain per game on average? A loss is negative.`;
  const near = without([-right, m, n * m - cost, -cost], right);
  return whole(ask, `P(\\text{win}) = ${over(1, n)}`, right, near, `${won}: ${f(`${m} - ${cost} = ${right}`)} per game.`);
}

function chaOften(rng) {
  const [a, b] = proper(rng);
  const each = rng.int(3, 30);
  const [n, right] = [b * each, each * a];
  const why = `The number of tries times the chance: ${f(`${n} ${DOT} ${over(a, b)} = ${right}`)}.`;
  const near = without([each, n - right, div(n, 2), each * (a + 1)], right);
  return whole(`How often do you expect it to happen in ${n} tries?`, `p = ${over(a, b)}`, right, near, why);
}

function chaVar(rng) {
  const [k, n] = rng.pick(AROUND);
  const m = rng.int(0, 9) + k;
  const right = (2 * k * k) / n;
  const tex = said(`P(${m - k}) = ${over(1, n)}`, `P(${m}) = ${frac(n - 2, n)}`, `P(${m + k}) = ${over(1, n)}`);
  const sum = `2 ${DOT} ${k * k} ${DOT} ${over(1, n)} = ${right}`;
  const why = `The expected value is ${f(m)}, because both sides are alike. Two values are ${k} away from it: ${f(sum)}.`;
  return whole("What's the variance of X?", tex, right, without([k, k * k, m, 2 * k], right), why);
}

function chaSpread(rng) {
  const triple = rng.pick(SPREADS);
  const k = rng.int(1, 3);
  const [low, high, c] = triple.map((v) => v * k);
  const [a, b] = rng.int(0, 1) ? [high, low] : [low, high];
  const sign = rng.pick(['+', '-']);
  const why = `Variances add, also for a difference: ${f(`${a}^2 + ${b}^2 = ${c * c}`)}. The root of that is ${f(c)}.`;
  const ask = `X and Y have nothing to do with each other. What's the standard deviation of ${f(`X ${sign} Y`)}?`;
  return whole(ask, said(`\\sigma_X = ${a}`, `\\sigma_Y = ${b}`), c, without([a + b, abs(a - b), c * c], c), why);
}

function chaAverage(rng) {
  const [root, m] = [rng.int(2, 10), rng.int(1, 9)];
  const [n, one] = [root * root, root * m];
  const why = `The mean of ${n} values is ${f(`\\sqrt{${n}} = ${root}`)} times steadier: ${f(`${one} : ${root} = ${m}`)}.`;
  const ask = `One value has this standard deviation. What's the standard deviation of the mean of ${n} such values?`;
  return whole(ask, `\\sigma = ${one}`, m, without([one, root, one * root, 2 * m], m), why);
}

/** Tries and the chance p in tenths, where the standard deviation of the hits is whole. */
// prettier-ignore
const STEADY = [[16, 5], [36, 5], [64, 5], [100, 5], [144, 5], [196, 5], [400, 5], [25, 2], [100, 2], [225, 2], [400, 2], [25, 8], [100, 8], [225, 8], [400, 8], [100, 1], [400, 1], [900, 1], [100, 9], [400, 9], [900, 9]];
/** How much of a bell lies to the left of z, in parts of 10000. The z counts tenths. */
// prettier-ignore
const LEFT_OF = [[5, 6915], [8, 7881], [10, 8413], [12, 8849], [15, 9332], [18, 9641], [20, 9772], [25, 9938]];
/** z in hundredths, and how many percent are to the left of it. */
// prettier-ignore
const BORDERS = [[52, 70], [84, 80], [128, 90], [164, 95]];
// prettier-ignore
const HITS = [[1, 2], [1, 3], [2, 3], [1, 4], [3, 4], [1, 5], [2, 5], [3, 5], [4, 5]];
const tenths = (n) => parts(n, 10);

function disRest(rng) {
  const [a, b, c, hidden] = [rng.int(1, 3), rng.int(1, 3), rng.int(1, 2), rng.int(0, 3)];
  const rest = 10 - a - b - c;
  const values = [0, 1, 2, 3].filter((v) => v !== hidden);
  const each = [a, b, c].map((p, i) => `P(${values[i]}) = ${tenths(p)}`);
  const why = `All four chances add up to 1: ${f(`1 - ${[a, b, c].map(tenths).join(' - ')} = ${tenths(rest)}`)}.`;
  const near = [10 - rest, a, b + c, a + b];
  return inParts(`X can be 0, 1, 2 or 3. What's the chance that X is ${hidden}?`, said(...each), rest, 10, near, why);
}

function disMost(rng) {
  const [a, b, c, k] = [rng.int(1, 3), rng.int(1, 3), rng.int(1, 3), rng.int(1, 2)];
  const isLeast = rng.int(0, 1) === 1;
  const chances = [a, b, c, 10 - a - b - c];
  const counted = [0, 1, 2, 3].filter((v) => (isLeast ? v >= k : v <= k));
  const good = counted.map((v) => chances[v]);
  const right = sum(good);
  const each = chances.map((p, v) => `P(${v}) = ${tenths(p)}`);
  const added = `${good.map(tenths).join(' + ')} = ${tenths(right)}`;
  const why = `The values ${counted.slice(0, -1).join(', ')} and ${counted.at(-1)} count: ${f(added)}.`;
  const ask = `X can be 0, 1, 2 or 3. What's the chance that X is at ${isLeast ? 'least' : 'most'} ${k}?`;
  const near = [10 - right, chances[k], right - chances[k], 10 - right + chances[k]];
  return inParts(ask, said(...each), right, 10, near, why);
}

/** 0.05, 0.3 or 1.25, from 5, 30 or 125. */
function hundredths(n) {
  const digits = String(abs(n) % 100)
    .padStart(2, '0')
    .replace(/0+$/, '');
  return `${n < 0 ? '-' : ''}${div(abs(n), 100)}${digits ? `.${digits}` : ''}`;
}

function disBetween(rng) {
  const [a, more, low, wide] = [rng.int(5, 50), rng.int(10, 45), rng.int(2, 9), rng.int(2, 5)];
  const [b, high] = [a + more, low + wide];
  const [upper, lower, right] = [b, a, more].map(hundredths);
  const why = `Take everything up to ${high}, and remove everything up to ${low}: ${f(`${upper} - ${lower} = ${right}`)}.`;
  const ask = `X is a whole number. What's the chance that X is from ${low + 1} to ${high}?`;
  const near = [a + b, 100 - more, 100 - b, 100 - a, more + 10, more - 5].filter((w) => w > 0 && w < 100);
  const tex = said(`P(X \\le ${low}) = ${lower}`, `P(X \\le ${high}) = ${upper}`);
  return math(ask, tex, right, right, without(near, more).map(hundredths), why);
}

function disExact(rng) {
  const [a, b] = rng.pick(HITS);
  const n = rng.int(3, 4);
  const k = rng.int(1, n - 1);
  const [miss, ways, below] = [b - a, choose(n, k), b ** n];
  const one = a ** k * miss ** (n - k);
  const good = ways * one;
  const steps = `${binom(n, k)} ${DOT} (${over(a, b)})^${k} ${DOT} (${over(miss, b)})^${n - k} = ${ways} ${DOT} ${over(one, below)} = ${over(good, below)}`;
  // prettier-ignore
  const near = [[one, below], [a ** k, b ** k], [ways * a ** (n - k) * miss ** k, below], [k, n], [k * a, n * b]];
  const ask = `You try ${n} times, and each try is a hit with this chance. What's the chance of exactly ${k} ${k === 1 ? 'hit' : 'hits'}?`;
  const why = `The number of ways, times the hits, times the misses: ${f(steps)}.${reduced(good, below)}`;
  return chanceIs(ask, `p = ${over(a, b)}`, good, below, near, why);
}

function disFew(rng) {
  const [a, b] = rng.pick(HITS);
  const n = rng.int(3, 4);
  const [miss, below] = [b - a, b ** n];
  const [none, one] = [miss ** n, n * a * miss ** (n - 1)];
  const good = none + one;
  const sum = `${over(none, below)} + ${over(one, below)} = ${over(good, below)}`;
  const why = `No hit, or exactly one: ${f(sum)}.${reduced(good, below)}`;
  const ask = `You try ${n} times, and each try is a hit with this chance. What's the chance of at most 1 hit?`;
  // prettier-ignore
  const near = [[one, below], [none, below], [below - good, below], [none + one / n, below]];
  return chanceIs(ask, `p = ${over(a, b)}`, good, below, near, why);
}

function disSd(rng) {
  const [n, p] = rng.pick(STEADY);
  const square = (n * p * (10 - p)) / 100;
  const right = Math.sqrt(square);
  const root = `\\sqrt{${n} ${DOT} ${tenths(p)} ${DOT} ${tenths(10 - p)}} = \\sqrt{${square}} = ${right}`;
  const why = `It's the root of the tries times the chance of a hit times the chance of a miss: ${f(root)}.`;
  const near = without([square, div(n * p, 10), right * 2, Math.sqrt(n)], right);
  return whole("You count the hits. What's the standard deviation of their number?", said(`n = ${n}`, `p = ${tenths(p)}`), right, near, why);
}

function disFind(rng) {
  const [a, b] = rng.pick(HITS);
  const k = rng.int(2, 12);
  const [n, hits] = [b * k, a * k];
  const why = `The expected number of hits is the number of tries times ${f('p')}, so divide: ${f(over(hits, n))}.${reduced(hits, n)}`;
  // prettier-ignore
  const near = [[n - hits, n], [1, hits], [1, n], [hits, n + hits]];
  const ask = "You expect this many hits in this many tries. What's the chance of a hit in one try?";
  return chanceIs(ask, said(countOf(hits, 'hits'), countOf(n, 'tries')), hits, n, near, why);
}

function disTry(rng) {
  const [a, b] = rng.pick(HITS);
  const k = rng.int(2, 4);
  const miss = b - a;
  const [good, below] = [miss ** (k - 1) * a, b ** k];
  const misses = k > 2 ? `(${over(miss, b)})^${k - 1}` : over(miss, b);
  const before = k === 2 ? 'One miss' : `${k - 1} misses`;
  const why = `${before}, and then a hit: ${f(`${misses} ${DOT} ${over(a, b)} = ${over(good, below)}`)}.${reduced(good, below)}`;
  const ask = `You try until the first hit, and each try is a hit with this chance. What's the chance that it comes exactly on try ${k}?`;
  // prettier-ignore
  const near = [[k * good, below], [a ** (k - 1) * miss, below], [below - miss ** k, below], [miss ** k, below], [a, b]];
  return chanceIs(ask, `p = ${over(a, b)}`, good, below, near, why);
}

function disBy(rng) {
  const [a, b] = rng.pick(HITS);
  const k = rng.int(2, 3);
  const [miss, below] = [(b - a) ** k, b ** k];
  const never = over(miss, below);
  const why = `${k === 2 ? 'Both' : 'All 3'} tries miss with the chance ${f(never)}. The rest is ${f(`1 - ${never} = ${over(below - miss, below)}`)}.`;
  const ask = `You try until the first hit, and each try is a hit with this chance. What's the chance that you need at most ${k} tries?`;
  // prettier-ignore
  const near = [[miss, below], [a ** k, below], [k * a, k * b], [(b - a) ** (k - 1) * a, below]];
  return chanceIs(ask, `p = ${over(a, b)}`, below - miss, below, near, why);
}

function disWait(rng) {
  // prettier-ignore
  const [p, right] = rng.pick([[1, 100], [2, 50], [4, 25], [5, 20], [10, 10], [20, 5], [25, 4], [50, 2]]);
  const done = rng.pick([0, 0, 3, 5, 8, 12]);
  const ask = done
    ? `You've had ${done} misses in a row. How many more tries do you need on average until the first hit?`
    : 'How many tries do you need on average until the first hit?';
  const start = done ? "The misses so far don't change anything. " : '';
  const why = `${start}On average it takes 1 divided by the chance: ${f(`1 : ${hundredths(p)} = ${right}`)}.`;
  const near = without([p, right - done, right + done, right * 2, Math.max(1, div(right, 2))], right);
  return whole(ask, `p = ${hundredths(p)}`, right, near, why);
}

function disRate(rng) {
  const [unit, each, k] = [rng.pick([10, 15, 20, 30]), rng.int(2, 9), rng.int(2, 6)];
  const right = each * k;
  const why = `That's ${k} times as long, so expect ${k} times as many: ${f(`${k} ${DOT} ${each} = ${right}`)}.`;
  const ask = `A web page gets ${each} visits in ${unit} minutes on average. How many do you expect in this time?`;
  const near = without([each + k, each, div(unit * k, each), each * unit], right);
  return whole(ask, countOf(unit * k, 'minutes'), right, near, why);
}

function disEvents(rng) {
  const root = rng.int(2, 12);
  const mean = root * root;
  const why = `For a Poisson distribution, the variance is the same as the mean, so take the root: ${f(`\\sqrt{${mean}} = ${root}`)}.`;
  const ask = "The number of events follows a Poisson distribution with this mean. What's its standard deviation?";
  return whole(ask, `\\mu = ${mean}`, root, without([mean, div(mean, 2), 2 * root, root * mean], root), why);
}

function disFlat(rng) {
  const [a, wide] = [rng.int(0, 10), rng.int(4, 12)];
  const low = rng.int(0, wide - 2);
  const size = rng.int(1, wide - low - 1);
  const [b, c, d] = [a + wide, a + low, a + low + size];
  const why = `The part is ${size} wide, and everything together is ${wide} wide: ${f(over(size, wide))}.${reduced(size, wide)}`;
  // prettier-ignore
  const near = [[size + 1, wide + 1], [wide - size, wide], [size, b], [1, wide], [c, d]];
  const ask = `X can be any number between ${a} and ${b}, and all places are alike. What's this chance?`;
  return chanceIs(ask, `P(${c} < X < ${d})`, size, wide, near, why);
}

function disHeight(rng) {
  const [a, wide] = [rng.int(0, 12), rng.int(3, 15)];
  const why = `The area is 1, and it's ${wide} wide: ${f(`1 : ${wide} = ${over(1, wide)}`)}.`;
  // prettier-ignore
  const near = [[1, a + wide], [1, 2 * a + wide], [2, wide], [1, wide + 1], [1, wide - 1]];
  const ask = 'X can be any number between these two, and all places are alike. How high is the density?';
  return chanceIs(ask, `${a} < X < ${a + wide}`, 1, wide, near, why);
}

function disFalling(rng) {
  const wide = rng.pick([4, 5, 6, 8, 10]);
  const c = rng.int(1, wide - 1);
  const part = wide - c;
  const [good, below] = [part * part, wide * wide];
  const small = f(`(${over(part, wide)})^2 = ${over(good, below)}`);
  const why = `It's a small triangle, ${part} wide out of ${wide} and lower by the same factor: ${small}.${reduced(good, below)}`;
  // prettier-ignore
  const near = [[part, wide], [c, wide], [below - good, below], [c * c, below]];
  const ask = `A density falls in a straight line from 0 to ${wide}, where it reaches 0. What's this chance?`;
  return chanceIs(ask, `P(X > ${c})`, good, below, near, why);
}

function disRule(rng) {
  const [m, sd, k, side] = [rng.int(8, 40) * 5, rng.int(2, 9), rng.int(1, 2), rng.int(0, 2)];
  const inside = k === 1 ? 680 : 950;
  const half = (1000 - inside) / 2;
  const [low, high] = [m - k * sd, m + k * sd];
  const tex = [`P(${low} < X < ${high})`, `P(X > ${high})`, `P(X < ${high})`][side];
  const right = [inside, half, 1000 - half][side];
  const start = `${tenths(inside)}% lie within ${k === 1 ? 'one standard deviation' : 'two standard deviations'} of the mean.`;
  const why = [
    start,
    `${start} The rest is split between both sides, so ${tenths(half)}% are above.`,
    `${start} Above that are ${tenths(half)}%, and everything else is below.`,
  ][side];
  const ask = `X follows a bell curve with the mean ${m} and the standard deviation ${sd}. How many percent is this chance? Use the rule 68, 95, 99.7.`;
  return inParts(ask, tex, right, 10, [680, 950, 160, 25, 840, 975, 320], why);
}

function disBorder(rng) {
  const [z, percent] = rng.pick(BORDERS);
  const [m, quarters, isLow] = [rng.int(2, 9) * 100, rng.int(1, 4), rng.int(0, 1) === 1];
  const [sd, step] = [25 * quarters, (z * quarters) / 4];
  const right = isLow ? m - step : m + step;
  const share = isLow ? 100 - percent : percent;
  const size = hundredths(z);
  const start = isLow ? `By symmetry, ${f(`z = -${size}`)} has ${share}% to its left. ` : '';
  const why = `${start}Go from the mean by ${size} standard deviations: ${f(`${m} ${isLow ? '-' : '+'} ${size} ${DOT} ${sd} = ${right}`)}.`;
  const ask = `To the left of ${f(`z = ${size}`)} is ${percent}% of a bell curve. Which value of X has ${share}% below it?`;
  const near = without([2 * m - right, m + sd, m - sd, m + percent, m], right);
  return whole(ask, said(`\\mu = ${m}`, `\\sigma = ${sd}`), right, near, why);
}

const tenThousandths = (n) => `0.${String(n).padStart(4, '0')}`;

function disAreas(rng) {
  const [z, left] = rng.pick(LEFT_OF);
  const side = rng.int(0, 2);
  const [size, rest] = [tenths(z), 10000 - left];
  const right = [rest, rest, left - rest][side];
  const tex = [`P(Z > ${size})`, `P(Z < -${size})`, `P(-${size} < Z < ${size})`][side];
  const one = f(`1 - ${tenThousandths(left)} = ${tenThousandths(rest)}`);
  const both = f(`${tenThousandths(left)} - ${tenThousandths(rest)} = ${tenThousandths(right)}`);
  const why = [
    `Everything that isn't to the left: ${one}.`,
    `By symmetry, it's as much as to the right of ${size}: ${one}.`,
    `To the left of ${f(`-${size}`)} is ${one}, so between them is ${both}.`,
  ][side];
  const near = without([left, rest, left - rest, 5000 - rest, 2 * rest, div(rest, 2), div(left, 2)], right);
  const ask = "Z follows the standard bell curve. You know the first chance. What's the second one?";
  const answer = tenThousandths(right);
  return math(ask, said(`P(Z < ${size}) = ${tenThousandths(left)}`, `${tex} = {?}`), answer, answer, near.map(tenThousandths), why);
}

function disTotal(rng) {
  const [root, sd, m] = [rng.int(2, 7), rng.int(2, 9), rng.int(4, 20) * 5];
  const [n, right] = [root * root, root * sd];
  const why = `Variances add, so the standard deviation grows with the root of ${n}: ${f(`${root} ${DOT} ${sd} = ${right}`)}.`;
  const ask = `A box holds ${n} parts. The weight of one part follows a bell curve with these numbers. What's the standard deviation of the weight of all ${n} together?`;
  const near = without([n * sd, sd, right * sd, n * m, root * m], right);
  return whole(ask, said(`\\mu = ${m}`, `\\sigma = ${sd}`), right, near, why);
}

function disLoad(rng) {
  const [root, sd, m] = [rng.int(2, 6), rng.int(2, 9), rng.int(6, 20) * 5];
  const z = rng.pick([-3, -2, -1, 1, 2, 3]);
  const n = root * root;
  const [middle, wide] = [n * m, root * sd];
  const load = middle + z * wide;
  const [mean, spread] = [f(`${n} ${DOT} ${m} = ${middle}`), f(`${root} ${DOT} ${sd} = ${wide}`)];
  const score = f(`${tall(`${load} - ${middle}`, wide)} = ${z}`);
  const why = `All together weigh ${mean} on average, with the standard deviation ${spread}: ${score}.`;
  const ask = `One part has these numbers. ${n} independent parts weigh ${load} together. What's the z-score of that?`;
  return whole(ask, said(`\\mu = ${m}`, `\\sigma = ${sd}`), z, without([-z, z * root, 0, z + 1, z - 1], z), why);
}

function disHalf(rng) {
  const [k, which] = [rng.int(20, 90), rng.int(0, 3)];
  const words = ['at least', 'more than', 'at most', 'fewer than'][which];
  const first = [k, k + 1, k, k - 1][which];
  const isUp = which < 2;
  const right = isUp ? 2 * first - 1 : 2 * first + 1;
  const place = f(parts(right, 2));
  const why = isUp
    ? `The first bar that counts is ${first}. It begins half a step below that, at ${place}.`
    : `The last bar that counts is ${first}. It ends half a step above that, at ${place}.`;
  const ask = `You use a bell curve for the number of hits, with half steps. Where does the area ${isUp ? 'begin' : 'end'}?`;
  const near = [2 * k, 2 * k + 1, 2 * k - 1, 2 * k + 3, 2 * k - 3];
  return inParts(ask, `\\text{${words} ${k} hits}`, right, 2, near, why);
}

/** A share p and how many people, where the standard error is whole. The share and the error count hundredths. */
// prettier-ignore
const CLEAN_SHARES = [[50, 100, 5], [50, 625, 2], [50, 2500, 1], [20, 100, 4], [80, 100, 4], [20, 400, 2], [80, 400, 2], [20, 1600, 1], [80, 1600, 1],
  [10, 100, 3], [90, 100, 3], [10, 225, 2], [90, 225, 2], [10, 900, 1], [90, 900, 1], [36, 64, 6], [64, 64, 6], [36, 144, 4], [64, 144, 4], [36, 256, 3], [64, 256, 3], [36, 576, 2], [64, 576, 2]];
/** The rule of thumb: how many people, and the margin in tenths of a percentage point. */
// prettier-ignore
const THUMBS = [[100, 100], [400, 50], [625, 40], [1600, 25], [2500, 20], [10000, 10]];
/** The root of how many values there are, and t for 95%, in thousandths. */
// prettier-ignore
const SMALL_T = [[2, 3182], [3, 2306], [4, 2131], [5, 2064]];
/** Two short sides of a right triangle, and the long one. */
// prettier-ignore
const RIGHT_SIDES = [[3, 4, 5], [6, 8, 10], [5, 12, 13], [8, 6, 10], [4, 3, 5], [9, 12, 15], [12, 5, 13], [8, 15, 17]];

/** 2.776, 0.05 or 4, from 2776, 50 or 4000. */
function thousandths(n) {
  const digits = String(n % 1000)
    .padStart(3, '0')
    .replace(/0+$/, '');
  return `${div(n, 1000)}${digits ? `.${digits}` : ''}`;
}

/** A question whose answer has two decimals. The numbers count hundredths. */
const inHundredths = (ask, tex, right, wrong, why) => math(ask, tex, hundredths(right), hundredths(right), without(wrong, right).map(hundredths), why);

function samScale(rng) {
  const [n, k, times] = [rng.int(4, 20) * 10, rng.int(5, 35), rng.int(5, 60)];
  const [people, right] = [n * times, k * times];
  const share = over(k, n);
  const why = `The share in the sample is ${f(share)}. Take the same share of all: ${f(`${share} ${DOT} ${people} = ${right}`)}.`;
  const ask = `A town has ${people} homes. You ask some of them by lot. About how many homes in the town have a garden?`;
  const tex = said(countOf(n, 'homes asked'), countOf(k, 'with a garden'));
  return whole(ask, tex, right, without([k * n, people - right, div(people, k), right + times, right - times], right), why);
}

function samStrata(rng) {
  const [a, b, k] = [rng.int(2, 9), rng.int(2, 9), rng.int(3, 12)];
  const size = rng.pick([10, 20, 50]);
  const [n, right] = [(a + b) * k, a * k];
  const share = over(a * size, (a + b) * size);
  const why = `The first group is ${f(share)} of everybody, so it gets the same share of the sample: ${f(`${share} ${DOT} ${n} = ${right}`)}.`;
  const ask = `Two groups have these sizes. You want a stratified sample of ${n}. How many come from the first group?`;
  return whole(ask, said(a * size, b * size), right, without([b * k, div(n, 2), n - a, div(a * size, 10)], right), why);
}

function samWeight(rng) {
  const [w, p] = [rng.pick([1, 2, 3, 4, 6, 7, 8, 9]), rng.int(1, 9)];
  const q = rng.pick([1, 2, 3, 4, 5, 6, 7, 8, 9].filter((v) => v !== p));
  const right = w * p + (10 - w) * q;
  const why = `Weight each group by its true share: ${f(`${tenths(w)} ${DOT} ${p * 10} + ${tenths(10 - w)} ${DOT} ${q * 10} = ${right}`)}.`;
  const ask = `${w * 10}% of a town are under 60, and ${100 - w * 10}% are older. In a poll, this many percent of each group say yes. How many percent of the whole town is that?`;
  const tex = said(`\\text{under 60: } ${p * 10}`, `\\text{older: } ${q * 10}`);
  return whole(ask, tex, right, without([5 * (p + q), (10 - w) * p + w * q, 10 * p, 10 * q], right), why);
}

function samMeans(rng) {
  const [a, b, c, m] = [rng.int(1, 9), rng.int(1, 9), rng.int(1, 9), rng.int(7, 12)];
  const values = [a, b, c, 4 * m - a - b - c];
  const why = `The mean of a sample is right on average, so it's the mean of the population: ${f(`${4 * m} : 4 = ${m}`)}.`;
  const ask = "These four numbers are the whole population. You draw two of them, and take their mean. What's the mean of all the means that you can get?";
  return whole(ask, values.join(', '), m, without([2 * m, 4 * m, Math.max(...values), Math.min(...values), div(m, 2)], m), why);
}

function samError(rng) {
  const [root, right] = [rng.int(2, 12), rng.int(1, 9)];
  const [n, sd] = [root * root, root * right];
  const steps = `${tall(sd, `\\sqrt{${n}}`)} = ${over(sd, root)} = ${right}`;
  const why = `Divide by the root of how many values there are: ${f(steps)}.`;
  const near = without([sd, root, sd * root, right * 2, root + right], right);
  return whole("What's the standard error of the mean?", said(`\\sigma = ${sd}`, `n = ${n}`), right, near, why);
}

function samValues(rng) {
  const [root, error] = [rng.int(2, 12), rng.int(1, 6)];
  const [sd, right] = [root * error, root * root];
  const why = `The root of the number has to be ${f(`${sd} : ${error} = ${root}`)}, so you need ${f(`${root}^2 = ${right}`)} values.`;
  const near = without([root, sd * error, sd, 2 * root, sd * sd], right);
  return whole('How many values do you need for this standard error of the mean?', said(`\\sigma = ${sd}`, `SE = ${error}`), right, near, why);
}

function samFactor(rng) {
  const [n, k] = [rng.int(2, 40) * 10, rng.pick([2, 3, 4, 5, 10])];
  const small = rng.int(1, 4);
  const [square, right] = [k * k, n * k * k];
  const steps = `The root of the number needs a factor of ${k}, so the number needs ${f(`${k}^2 = ${square}`)}`;
  const why = `The margin should be ${k} times as small. ${steps}: ${f(`${square} ${DOT} ${n} = ${right}`)}.`;
  const ask = `With this many values, the margin of error is ${k * small}. How many values do you need for the margin ${small}?`;
  return whole(ask, countOf(n, 'values'), right, without([n * k, n * k * 2, n + square, right * k], right), why);
}

function samShare(rng) {
  const [p, n, right] = rng.pick(CLEAN_SHARES);
  const [yes, no] = [p, 100 - p].map(hundredths);
  const root = f(`\\sqrt{${tall(`${yes} ${DOT} ${no}`, n)}} = ${hundredths(right)}`);
  const why = `Multiply the chances of yes and no, divide by how many you ask, and take the root: ${root}.`;
  const near = [right * 2, right + 1, right * 10, right + 3, div(p, 10), right * 5];
  return inHundredths("What's the standard error of the share?", said(`p = ${yes}`, `n = ${n}`), right, near, why);
}

function samMargin(rng) {
  const [root, error] = [rng.int(2, 10), rng.int(1, 6)];
  const [n, sd, right] = [root * root, root * error, 196 * error];
  const near = [100 * error, 196 * sd, 98 * error, 392 * error, 165 * error, right + 100];
  const [first, last] = [`${sd} : ${root} = ${error}`, `1.96 ${DOT} ${error} = ${hundredths(right)}`].map(f);
  const why = `The standard error is ${first}, and the margin is ${last}.`;
  const ask = 'How large is the margin of error for the mean, with 95%? Use 1.96.';
  return inHundredths(ask, said(`\\sigma = ${sd}`, `n = ${n}`), right, near, why);
}

function samEnd(rng) {
  const [m, error] = [rng.int(30, 200), rng.int(1, 5)];
  const isLow = rng.int(0, 1) === 1;
  const middle = 100 * m;
  const right = isLow ? middle - 196 * error : middle + 196 * error;
  const near = [2 * middle - right, middle - 100 * error, middle + 100 * error, middle - 196, middle + 196, middle];
  const steps = f(`${m} ${isLow ? '-' : '+'} 1.96 ${DOT} ${error} = ${hundredths(right)}`);
  const why = `Go ${isLow ? 'down' : 'up'} by the margin of error: ${steps}.`;
  const ask = `Where does the 95% interval for the mean ${isLow ? 'begin' : 'end'}? Use 1.96.`;
  return inHundredths(ask, said(`\\bar{x} = ${m}`, `SE = ${error}`), right, near, why);
}

function samMiddle(rng) {
  const [a, wide] = [rng.int(10, 150), rng.int(3, 24)];
  const isMean = rng.int(0, 1) === 1;
  const b = a + wide;
  const right = isMean ? a + b : wide;
  const half = f(`${tall(`${isMean ? a : b} ${isMean ? '+' : '-'} ${isMean ? b : a}`, 2)} = ${parts(right, 2)}`);
  const why = isMean ? `The mean is in the middle: ${half}.` : `The margin goes from the middle to an end, so it's half of the whole width: ${half}.`;
  const ask = `This is a 95% interval. ${isMean ? "What's the mean of the sample" : 'How large is the margin of error'}?`;
  return inParts(ask, `${a} < \\mu < ${b}`, right, 2, [2 * wide, 2 * a, 2 * b, isMean ? wide : a + b], why);
}

function samThumb(rng) {
  const [n, margin] = rng.pick(THUMBS);
  const isBack = rng.int(0, 1) === 1;
  const [points, share, root] = [tenths(margin), thousandths(margin), Math.sqrt(n)];
  if (isBack) {
    const why = `Turn the rule of thumb around: ${f(`${over(1, `${share}^2`)} = ${n}`)}.`;
    const ask = 'You want this margin of error for a share. How many people does the rule of thumb say?';
    const near = without([root, n * 2, div(n, 2), n * 4, div(n, 4)], n);
    return whole(ask, `${points} \\text{ percentage points}`, n, near, why);
  }
  const why = `The rule of thumb is 1 divided by the root of how many you ask: ${f(`${over(1, root)} = ${share}`)}, and that's ${points} percentage points.`;
  const ask = 'What margin of error does the rule of thumb give for a share? Answer in percentage points.';
  return inParts(ask, countOf(n, 'people'), margin, 10, [margin * 2, div(margin, 2), root, margin + 10, margin * 3], why);
}

function samNeed(rng) {
  const [margin, half] = [rng.int(1, 5), rng.int(2, 10)];
  const [sd, root] = [margin * half, 2 * half];
  const right = root * root;
  const steps = f(`(${tall(`2 ${DOT} ${sd}`, margin)})^2 = ${root}^2 = ${right}`);
  const why = `Twice the standard deviation, divided by the margin, and then the square: ${steps}.`;
  const ask = 'How many values do you need for this margin of error, with about 95%? Use 2 instead of 1.96.';
  const near = without([root, half * half, half, 2 * sd * margin, 2 * right], right);
  return whole(ask, said(`\\sigma = ${sd}`, `E = ${margin}`), right, near, why);
}

function samMiss(rng) {
  const [level, tens] = [rng.pick([80, 90, 95, 99]), rng.int(1, 9)];
  const [n, out] = [tens * 100, 100 - level];
  const right = out * tens;
  const why = `${level}% of them catch it, so ${out}% miss: ${f(`${hundredths(out)} ${DOT} ${n} = ${right}`)}.`;
  const ask = `${n} labs each publish one interval at this level. About how many of the intervals miss the truth?`;
  return whole(ask, `${level}\\%`, right, without([n - right, out, right * 2, tens, 5 * tens], right), why);
}

function samSmall(rng) {
  const [root, t] = rng.pick(SMALL_T);
  const error = rng.int(1, 6);
  const [n, s, right] = [root * root, root * error, t * error];
  const near = without([1960 * error, t * s, t, right + 1000, 1000 * error, div(t * s, n)], right);
  const [first, last] = [`${s} : ${root} = ${error}`, `${thousandths(t)} ${DOT} ${error} = ${thousandths(right)}`].map(f);
  const why = `The standard error is ${first}, and the margin is ${last}.`;
  const ask = `For ${n - 1} degrees of freedom and 95%, t is ${thousandths(t)}. How large is the margin of error of the mean?`;
  return math(ask, said(`s = ${s}`, `n = ${n}`), thousandths(right), thousandths(right), near.map(thousandths), why);
}

function samGap(rng) {
  const [a, b, right] = rng.pick(RIGHT_SIDES);
  const why = `The variances add: ${f(`\\sqrt{${a}^2 + ${b}^2} = \\sqrt{${right * right}} = ${right}`)}.`;
  const ask = "The means of two groups have these standard errors. What's the standard error of the difference?";
  const near = without([a + b, abs(a - b), right * right, Math.max(a, b)], right);
  return whole(ask, said(`SE_1 = ${a}`, `SE_2 = ${b}`), right, near, why);
}

function samApart(rng) {
  const [a, b, error] = rng.pick(RIGHT_SIDES.slice(0, 5));
  const [m, gap] = [rng.int(40, 90), rng.int(5, 40)];
  const [right, end] = [gap - 2 * error, gap + 2 * error];
  const zero = right <= 0 ? '0 is inside, and it could be luck' : '0 is outside';
  const steps = `The error of the difference is ${f(`\\sqrt{${a}^2 + ${b}^2} = ${error}`)}. Go two of them down: ${f(`${gap} - 2 ${DOT} ${error} = ${right}`)}.`;
  const why = `${steps} The interval ends at ${end}, so ${zero}.`;
  const ask = `Two groups have the means ${m + gap} and ${m}, with these standard errors. Where does the interval for the difference begin? Go two standard errors to each side.`;
  const near = without([gap - error, gap - 2 * (a + b), end, gap, gap - a - b], right);
  return whole(ask, said(`SE_1 = ${a}`, `SE_2 = ${b}`), right, near, why);
}

function samThree(rng) {
  const n = rng.pick([10, 12, 15, 20, 24, 30, 50, 60, 75, 90, 100, 120, 150, 200, 300, 500, 600, 1000, 1500]);
  const why = `The rule of three: divide 3 by the number of tries. That's ${f(over(3, n))}.${reduced(3, n)}`;
  const ask = 'Something never happened in this many tries. How large can its chance be, with 95% confidence? Use the rule of three.';
  // prettier-ignore
  const near = [[1, n], [5, n], [3, 100], [1, 3 * n], [2, n]];
  return chanceIs(ask, countOf(n, 'tries'), 3, n, near, why);
}

function samTwo(rng) {
  const n = rng.int(3, 20);
  const k = rng.int(0, n);
  const [good, all] = [k + 2, n + 4];
  const sum = f(`${tall(`${k} + 2`, `${n} + 4`)} = ${over(good, all)}`);
  const why = `Act as if there had been two more hits and two more misses: ${sum}.${reduced(good, all)}`;
  // prettier-ignore
  const near = [[good, n + 2], k > 0 && k < n ? [k, n] : [1, n + 1], [k + 1, all], [k + 1, n + 2], [good, n + 5]];
  const ask = "The sample is small. Add two hits and two misses. What's the share then?";
  return chanceIs(ask, said(countOf(k, 'hits'), countOf(n, 'tries')), good, all, near, why);
}

function samFish(rng) {
  const [marked, again, q] = [rng.int(3, 20) * 10, rng.int(3, 12), rng.int(2, 9)];
  const [caught, right] = [again * q, marked * q];
  const steps = f(`${tall(`${marked} ${DOT} ${caught}`, again)} = ${right}`);
  const why = `Marked fish times the second catch, divided by the marked ones in it: ${steps}.`;
  const ask = `You mark ${marked} fish in a lake. This is what you catch later. About how many fish are there?`;
  const tex = said(countOf(caught, 'fish'), countOf(again, 'of them marked'));
  const near = without([marked + caught - again, marked + caught, marked * again, caught * again, right + marked], right);
  return whole(ask, tex, right, near, why);
}

function samTanks(rng) {
  const [k, gap] = [rng.int(2, 9), rng.int(4, 30)];
  const top = k * gap;
  const right = top + gap - 1;
  const why = `Add the usual gap to the largest number: ${f(`${top} + ${over(top, k)} - 1 = ${right}`)}.`;
  const ask = `Things are numbered 1, 2, 3 and so on. You've seen ${k} of them, and this is the largest number. How many are there, about?`;
  return whole(ask, String(top), right, without([top, right + 1, 2 * top - 1, top + k - 1, top + k], right), why);
}

function samCut(rng) {
  const [runs, level] = [rng.int(1, 10) * 1000, rng.pick([80, 90, 95, 98])];
  const out = 100 - level;
  const right = (runs * out) / 200;
  const why = `${out}% are outside, half of them at each end: ${f(`${thousandths(out * 5)} ${DOT} ${runs} = ${right}`)}.`;
  const ask = `For a bootstrap, you put these means in order. You want the middle ${level}%. How many do you cut off at each end?`;
  const near = without([2 * right, out, (runs * level) / 100, div(right, 2), right * 10], right);
  return whole(ask, countOf(runs, 'means'), right, near, why);
}

/** A line in percent, and by how many tests you can divide it. */
// prettier-ignore
const LINES = [[5, [2, 5, 10, 25, 50]], [10, [2, 4, 5, 10, 20, 50]], [1, [2, 5, 10]]];

/** A question whose answer has three decimals. The numbers count thousandths. */
const inThousandths = (ask, tex, right, wrong, why) => math(ask, tex, thousandths(right), thousandths(right), without(wrong, right).map(thousandths), why);

function tstGuess(rng) {
  // prettier-ignore
  const [kinds, most] = rng.pick([[2, 8], [3, 4], [4, 4], [5, 3], [6, 3]]);
  const k = rng.int(2, most);
  const ways = kinds ** k;
  const one = over(1, kinds);
  const why = `Each guess is right with the chance ${f(one)}, and they're independent: ${f(`(${one})^${k} = ${over(1, ways)}`)}.`;
  const ask = 'Somebody only guesses. How likely is it that all the answers are right?';
  const tex = said(countOf(k, 'questions'), countOf(kinds, 'choices each'));
  // prettier-ignore
  const near = [[1, kinds * k], [k, ways], [1, kinds], [2, ways], [1, 2 * ways]];
  return chanceIs(ask, tex, 1, ways, near, why);
}

function tstMost(rng) {
  const n = rng.int(4, 10);
  const ways = 2 ** n;
  const why = `One way has ${n} heads, and ${n} ways have ${n - 1}: ${f(over(n + 1, ways))}.${reduced(n + 1, ways)}`;
  const ask = "You toss a fair coin. What's the p-value for this result or an even better one? Count only the side with many heads.";
  // prettier-ignore
  const near = [[n, ways], [1, ways], [2 * n + 2, ways], [n - 1, ways], [n - 1, n]];
  return chanceIs(ask, said(countOf(n, 'tosses'), countOf(n - 1, 'heads')), n + 1, ways, near, why);
}

function tstSign(rng) {
  const n = rng.int(4, 12);
  const ways = 2 ** n;
  const extreme = 'All better or all worse is just as extreme, so there are two ways';
  const why = `If it's only luck, each one is like a coin toss. ${extreme}: ${f(over(2, ways))}.${reduced(2, ways)}`;
  const ask = "All of these people say that the new version is better. What's the p-value of the sign test, for both sides?";
  // prettier-ignore
  const near = [[1, ways], [4, ways], [1, n], [2, n], [n, ways]];
  return chanceIs(ask, countOf(n, 'people'), 2, ways, near, why);
}

function tstDeal(rng) {
  const [a, b] = [rng.int(2, 5), rng.int(2, 5)];
  const ways = choose(a + b, a);
  const why = `There are ${f(`${binom(a + b, a)} = ${ways}`)} ways to deal out the labels, and one of them is this one.`;
  const ask = 'All values in group A are larger than those in group B. You shuffle the labels. How likely is it that A gets all of the largest values again?';
  // prettier-ignore
  const near = [[1, a * b], [1, a + b], [2, ways], [1, 2 ** (a + b)], [a, ways]];
  return chanceIs(ask, said(`\\text{A: } ${a}`, `\\text{B: } ${b}`), 1, ways, near, why);
}

function tstBoth(rng) {
  const one = rng.int(2, 99);
  const isBack = rng.int(0, 1) === 1;
  const [half, full] = [one, 2 * one].map(thousandths);
  const near = [4 * one, 1000 - one, 1000 - 2 * one, one + 25];
  if (isBack) {
    const why = `One side is half of both: ${f(`${full} : 2 = ${half}`)}.`;
    const ask = "This is the p-value for both sides of a bell curve. What's the one for the side on which the result lies?";
    return inThousandths(ask, `p = ${full}`, one, [2 * one, ...near], why);
  }
  const why = `The other side is just as large, so take it twice: ${f(`2 ${DOT} ${half} = ${full}`)}.`;
  const ask = "This is the p-value for one side of a bell curve, the one on which the result lies. What's the p-value for both sides?";
  return inThousandths(ask, `p = ${half}`, 2 * one, [one, ...near], why);
}

function tstAlarms(rng) {
  const [line, n] = [rng.pick([1, 5, 10]), rng.int(2, 30) * 10];
  const [right, chance] = [n * line, hundredths(line)];
  const why = `Each test sets off a false alarm with the chance ${f(chance)}: ${f(`${n} ${DOT} ${chance} = ${hundredths(right)}`)}.`;
  const ask = 'You do this many tests, and nothing is going on in any of them. How many false alarms do you expect?';
  const near = [100 * n - right, 2 * right, 100 * line, 10 * right, right + 100];
  return inHundredths(ask, said(countOf(n, 'tests'), `\\alpha = ${chance}`), right, near, why);
}

function tstShareLine(rng) {
  const [line, divisors] = rng.pick(LINES);
  const m = rng.pick(divisors);
  const right = div(10 * line, m);
  const why = `The Bonferroni correction divides the line by the number of tests: ${f(`${hundredths(line)} : ${m} = ${thousandths(right)}`)}.`;
  const ask = "You do several tests, and want the chance of even one false alarm below this. Where's the line for each test?";
  const near = [10 * line, 2 * right, 10 * right, 5 * right, right + 5, 3 * right];
  return inThousandths(ask, said(`\\alpha = ${hundredths(line)}`, countOf(m, 'tests')), right, near, why);
}

function tstWrong(rng) {
  const [good, power, line] = [rng.int(1, 6), rng.int(4, 9) * 10, rng.pick([1, 5, 10])];
  const [found, alarms] = [good * power, (10 - good) * line];
  const both = found + alarms;
  const [hit, alarm] = [`${good * 100} ${DOT} ${hundredths(power)} = ${found}`, `${1000 - good * 100} ${DOT} ${hundredths(line)} = ${alarms}`].map(f);
  const why = `They find ${hit} good ones, and get ${alarm} false alarms. So ${f(over(alarms, both))} of the discoveries are wrong.${reduced(alarms, both)}`;
  const ask = `A lab tests 1000 ideas, and ${good * 100} of them are good. What share of its discoveries is wrong?`;
  const tex = said(`\\text{power } ${hundredths(power)}`, `\\alpha = ${hundredths(line)}`);
  // prettier-ignore
  const near = [[line, 100], [found, both], [alarms, 1000], [100 - power, 100], [10 - good, 10]];
  return chanceIs(ask, tex, alarms, both, near, why);
}

function tstMiss(rng) {
  const [power, tens] = [rng.int(4, 19) * 5, rng.int(1, 9)];
  const [out, n] = [100 - power, tens * 100];
  const right = out * tens;
  const [first, last] = [`1 - ${hundredths(power)} = ${hundredths(out)}`, `${hundredths(out)} ${DOT} ${n} = ${right}`].map(f);
  const why = `The power is the chance of finding it, so ${first} is the chance of a miss: ${last}.`;
  const ask = `${n} studies look for the same effect, and it's really there. About how many of them miss it?`;
  const near = without([power * tens, 5 * tens, out, 2 * right, div(right, 2)], right);
  return whole(ask, `\\text{power } ${hundredths(power)}`, right, near, why);
}

function tstMean(rng) {
  const [root, error, claim, z] = [rng.int(2, 10), rng.int(1, 6), rng.int(40, 200), nonzero(rng, -5, 5)];
  const [mean, sd] = [claim + z * error, root * error];
  const away = f(`${tall(`${mean} - ${claim}`, error)} = ${z}`);
  const why = `The standard error is ${f(`${sd} : ${root} = ${error}`)}. So the mean is ${away} of them away.`;
  const ask = `The claim is that the mean is ${claim}. How many standard errors is the sample away from it? Below the claim, the answer is negative.`;
  const tex = said(`\\bar{x} = ${mean}`, `\\sigma = ${sd}`, `n = ${root * root}`);
  return whole(ask, tex, z, without([-z, mean - claim, 2 * z, z + 2, z - 2], z), why);
}

function tstShare(rng) {
  const [p, n, error] = rng.pick(CLEAN_SHARES);
  const steps = rng.int(1, 4);
  const z = p > 50 || (p === 50 && rng.int(0, 1) === 1) ? -steps : steps;
  const [claim, rest, seen, se] = [p, 100 - p, p + z * error, error].map(hundredths);
  const below = f(`\\sqrt{${tall(`${claim} ${DOT} ${rest}`, n)}} = ${se}`);
  const away = f(`${tall(`${seen} - ${claim}`, se)} = ${z}`);
  const why = `The claim goes under the root: ${below}. The distance is ${away} of these.`;
  const ask = `The claim is that the share is ${claim}. How many standard errors is the sample away from it? Below the claim, the answer is negative.`;
  return whole(ask, said(`\\hat{p} = ${seen}`, `n = ${n}`), z, without([-z, 2 * z, z * error, z + 2, z - 2], z), why);
}

function tstPooled(rng) {
  const [x, y, share, d] = [rng.int(1, 5), rng.int(1, 5), rng.int(10, 60), rng.int(1, 9)];
  const [a, b, n, m] = [x * share + d, y * share - d, 100 * x, 100 * y];
  const sum = f(`${tall(`${a} + ${b}`, `${n} + ${m}`)} = ${over(a + b, n + m)} = ${hundredths(share)}`);
  const why = `If both groups are really one, put them together: ${sum}.`;
  const ask = "Two groups have these hits. The null hypothesis says that they're the same. What's the pooled share?";
  const near = [share + d, share - d, 2 * share, div(share, 2), share + 10];
  return inHundredths(ask, said(`${a} \\text{ of } ${n}`, `${b} \\text{ of } ${m}`), share, near, why);
}

function tstTwo(rng) {
  const [a, b, error] = rng.pick(RIGHT_SIDES);
  const [z, m] = [rng.int(1, 5), rng.int(20, 90)];
  const gap = z * error;
  const why = `The error of the difference is ${f(`\\sqrt{${a}^2 + ${b}^2} = ${error}`)}, and ${f(`${gap} : ${error} = ${z}`)}.`;
  const ask = `Two groups have the means ${m + gap} and ${m}, with these standard errors. How many standard errors is the difference away from 0?`;
  return whole(ask, said(`SE_1 = ${a}`, `SE_2 = ${b}`), z, without([gap, z + 2, 2 * z, error, a + b], z), why);
}

function tstFree(rng) {
  const [n, which] = [rng.int(4, 40), rng.int(0, 2)];
  const kinds = rng.int(3, 12);
  if (which === 2) {
    const right = kinds - 1;
    const why = `All counts add up to the total, so the last one is fixed: ${f(`${kinds} - 1 = ${right}`)}.`;
    const ask = 'You test with chi-squared if these kinds are equally likely. How many degrees of freedom are there?';
    const near = without([kinds, kinds - 2, kinds * n - 1, n - 1], right);
    return whole(ask, said(countOf(kinds, 'kinds'), countOf(kinds * n, 'things counted')), right, near, why);
  }
  const right = n - 1;
  if (which === 1) {
    const why = `Take the difference in each pair first. That's one list with ${n} values: ${f(`${n} - 1 = ${right}`)}.`;
    const ask = 'You measure each person before and after. How many degrees of freedom does the paired t-test have?';
    return whole(ask, countOf(n, 'people'), right, without([2 * n - 2, 2 * n - 1, n, 2 * n], right), why);
  }
  const why = `The mean is used up, so there's one less than there are values: ${f(`${n} - 1 = ${right}`)}.`;
  const ask = 'You test the mean of one list against a claim. How many degrees of freedom does the t-test have?';
  return whole(ask, countOf(n, 'values'), right, without([n, n - 2, n + 1, 2 * n], right), why);
}

function tstPairs(rng) {
  const before = Array.from({ length: 4 }, () => rng.int(20, 60));
  const changes = Array.from({ length: 3 }, () => rng.int(-2, 6));
  const mean = rng.int(1, 6);
  changes.push(4 * mean - changes.reduce((a, b) => a + b));
  const after = before.map((v, i) => v + changes[i]);
  const why = `The changes are ${f(changes.join(', '))}. Their mean is ${f(`${4 * mean} : 4 = ${mean}`)}.`;
  const ask = "Four people are measured before and after a course, always in the same order. What's the mean of the changes?";
  const tex = said(`\\text{before: } ${before.join(', ')}`, `\\text{after: } ${after.join(', ')}`);
  return whole(ask, tex, mean, without([4 * mean, 2 * mean, Math.max(...changes), Math.min(...changes), -mean], mean), why);
}

function tstLine(rng) {
  const [root, error, claim] = [rng.int(2, 10), rng.int(1, 6), rng.int(40, 200)];
  const isHigh = rng.int(0, 1) === 1;
  const side = isHigh ? 1 : -1;
  const [sd, right] = [root * error, claim + side * 2 * error];
  const steps = f(`${claim} ${isHigh ? '+' : '-'} 2 ${DOT} ${error} = ${right}`);
  const why = `The standard error is ${f(`${sd} : ${root} = ${error}`)}. Go two of them away from the claim: ${steps}.`;
  const ask = `The claim is that the mean is ${claim}. A result counts if it's 2 standard errors away. Where's the line ${isHigh ? 'above' : 'below'} the claim?`;
  const near = without([2 * claim - right, claim + side * 2 * sd, claim + side * error, claim, right + error], right);
  return whole(ask, said(`\\sigma = ${sd}`, `n = ${root * root}`), right, near, why);
}

function tstFit(rng) {
  const [each, a, b] = [rng.pick([10, 20, 50]), nonzero(rng, -4, 4), nonzero(rng, -4, 4)];
  const off = rng.int(0, 1) === 1 ? [a, b, -a, -b] : [a, b, -a - b];
  const squares = off.reduce((sum, d) => sum + d * d, 0);
  const far = off.reduce((sum, d) => sum + abs(d), 0);
  const right = (squares * 100) / each;
  const why = `You expect ${each} of each kind. The squares of the distances add up to ${squares}, and ${f(`${squares} : ${each} = ${hundredths(right)}`)}.`;
  const ask = 'All kinds should be equally likely. How large is chi-squared for these counts?';
  const near = [2 * right, squares * 100, div(right, 2), right + 100, (far * 100) / each];
  return inHundredths(ask, off.map((d) => each + d).join(', '), right, near, why);
}

function tstField(rng) {
  const [everything, i, j] = [rng.pick([100, 200, 500]), rng.int(2, 9), rng.int(2, 9)];
  const [row, column, right] = [10 * i, (everything / 10) * j, i * j];
  const share = over(column, everything);
  const why = `The column has ${f(share)} of all, so the row should have the same share there: ${f(`${row} ${DOT} ${share} = ${right}`)}.`;
  const ask = `A table counts ${everything} people. If the rows and columns have nothing to do with each other, how many do you expect in the field with these totals?`;
  const near = without([everything / 4, 2 * right, i + j, abs(row - column), 10 * right, right + 5], right);
  return whole(ask, said(`\\text{row: } ${row}`, `\\text{column: } ${column}`), right, near, why);
}

function tstTable(rng) {
  const [rows, columns] = [rng.int(2, 7), rng.int(2, 7)];
  const right = (rows - 1) * (columns - 1);
  const why = `One less than the rows, times one less than the columns: ${f(`${rows - 1} ${DOT} ${columns - 1} = ${right}`)}.`;
  const ask = 'You test with chi-squared if the rows and the columns of a table have something to do with each other. How many degrees of freedom are there?';
  const near = without([rows * columns, rows * columns - 1, rows + columns, rows + columns - 2, right + 2], right);
  return whole(ask, said(countOf(rows, 'rows'), countOf(columns, 'columns')), right, near, why);
}

function tstPart(rng) {
  const [wanted, off] = [rng.pick([10, 20, 25, 50]), nonzero(rng, -9, 9)];
  const [seen, square, far] = [wanted + off, off * off, abs(off) * 100];
  const right = (square * 100) / wanted;
  const steps = f(`${tall(`(${seen} - ${wanted})^2`, wanted)} = ${over(square, wanted)} = ${hundredths(right)}`);
  const why = `Square the distance, and divide by what you expect: ${steps}.`;
  const near = [far / wanted, square * 100, far, 2 * right, right + 50, right + 100];
  return inHundredths('How much does this group add to chi-squared?', said(`O = ${seen}`, `E = ${wanted}`), right, near, why);
}

function tstEffect(rng) {
  const [sd, gap, m, n] = [rng.pick([5, 10, 20, 25]), rng.int(1, 19), rng.int(40, 90), rng.pick([25, 100, 400])];
  const right = (gap * 100) / sd;
  const why = `Divide the difference by the standard deviation: ${f(`${gap} : ${sd} = ${hundredths(right)}`)}. The number of people doesn't matter.`;
  const ask = `Two groups with ${n} people each have the means ${m + gap} and ${m}. How large is the effect as Cohen's d?`;
  const near = [gap * 100, 2 * right, right * Math.sqrt(n), div(right, 2), right + 50, right + 100];
  return inHundredths(ask, `s = ${sd}`, right, near, why);
}

function tstSize(rng) {
  const [effect, half] = [rng.int(1, 6), rng.int(2, 8)];
  const [sd, root] = [effect * half, 3 * half];
  const right = root * root;
  const steps = f(`(${tall(`3 ${DOT} ${sd}`, effect)})^2 = ${root}^2 = ${right}`);
  const why = `Three times the standard deviation, divided by the effect, and then the square: ${steps}.`;
  const ask = 'You plan a study, and the effect should be 3 standard errors away from 0. How many values do you need?';
  const near = without([root, half * half, 3 * half * half, 3 * sd * effect, 2 * right], right);
  return whole(ask, said(`\\text{effect: } ${effect}`, `\\sigma = ${sd}`), right, near, why);
}

/** The equation of a line that predicts, such as ŷ = 3x - 2. */
const hat = (m, b) => `\\hat{y} = ${m === 1 ? '' : m === -1 ? '-' : m}x ${b < 0 ? '-' : '+'} ${abs(b)}`;
/** The same line with a number in place of x. */
const putIn = (m, x, b) => `${m} ${DOT} ${inBrackets(x)} ${b < 0 ? '-' : '+'} ${abs(b)} = ${m * x + b}`;
const sumUp = (list) => list.reduce((a, b) => a + b, 0);
/** Points above 1, 2, 3 and so on. */
const dotsAt = (ys) => ys.map((y, i) => `(${i + 1}, ${y})`).join(', ');

function corPredict(rng) {
  const [m, b, x] = [nonzero(rng, -9, 9), nonzero(rng, -30, 30), rng.int(2, 15)];
  const right = m * x + b;
  const why = `Put the number in for x: ${f(putIn(m, x, b))}.`;
  const near = without([m * x - b, m + b, m + x + b, -m * x + b, m * (x + b)], right);
  return whole('This is the line that fits best. What does it predict?', said(hat(m, b), `x = ${x}`), right, near, why);
}

function corPoints(rng) {
  const [m, b, x, wide, more] = [nonzero(rng, -6, 6), rng.int(20, 60), rng.int(1, 6), rng.int(2, 5), rng.int(2, 6)];
  const next = x + wide;
  const far = next + more;
  const [low, high, right] = [x, next, far].map((v) => m * v + b);
  const slope = f(`${tall(`${high} - ${inBrackets(low)}`, `${next} - ${x}`)} = ${m}`);
  const why = `The slope is ${slope}. From the second point, go ${more} further: ${f(`${high} + ${inBrackets(m)} ${DOT} ${more} = ${right}`)}.`;
  const ask = `You lay a line through a cloud, and it goes through these two points. What does it predict for ${f(`x = ${far}`)}?`;
  const near = without([m * far, high + m, high + more, low + m * more, high - m * more], right);
  return whole(ask, said(`(${x}, ${low})`, `(${next}, ${high})`), right, near, why);
}

function corMore(rng) {
  const [m, b, k] = [nonzero(rng, -9, 9), nonzero(rng, -30, 30), rng.int(2, 12)];
  const right = k * m;
  const why = `The slope says how much it changes for each 1: ${f(`${k} ${DOT} ${inBrackets(m)} = ${right}`)}. The height at 0 doesn't matter.`;
  const ask = `By how much does the prediction change if x is ${k} larger? If it gets smaller, the answer is negative.`;
  return whole(ask, hat(m, b), right, without([right + b, m, -right, k + m, b], right), why);
}

function corGap(rng) {
  const [m, b, x, gap] = [nonzero(rng, -6, 6), nonzero(rng, -20, 20), rng.int(1, 9), nonzero(rng, -9, 9)];
  const on = m * x + b;
  const y = on + gap;
  const steps = f(`${y} - ${inBrackets(on)} = ${gap}`);
  const why = `The line says ${f(putIn(m, x, b))}. The residual is what happened, less what the line says: ${steps}.`;
  return whole("What's the residual of this point?", said(hat(m, b), `(${x}, ${y})`), gap, without([-gap, on, y, y - x, 2 * gap], gap), why);
}

function corProducts(rng) {
  let a = rng.int(3, 12);
  const b = rng.int(5, 20);
  const withRest = (list) => [...list, -sumUp(list)];
  const dx = withRest(Array.from({ length: 3 }, () => rng.int(-3, 3)));
  const dy = withRest(Array.from({ length: 3 }, () => rng.int(-4, 4)));
  if (a - Math.max(...dx.map(abs)) < 0) a += 9;
  const parts = dx.map((p, i) => p * dy[i] + 0);
  const right = sumUp(parts);
  const why = `The products are ${f(parts.join(', '))}: ${f(`${parts.map(inBrackets).join(' + ')} = ${right}`)}.`;
  const means = `${f(`\\bar{x} = ${a}`)} and ${f(`\\bar{y} = ${b}`)}`;
  const ask = `The means are ${means}. Multiply how far x and y are from their means, for each pair. What do these products add up to?`;
  const tex = said(`x\\text{: } ${dx.map((p) => a + p).join(', ')}`, `y\\text{: } ${dy.map((q) => b + q).join(', ')}`);
  const near = without([-right + 0, sumUp(parts.map(abs)), right + a, 2 * right, right - b, sumUp(dx.map((p) => p * p))], right);
  return whole(ask, tex, right, near, why);
}

function corCov(rng) {
  const [n, right] = [rng.int(4, 21), nonzero(rng, -12, 12)];
  const total = right * (n - 1);
  const why = `Divide by one less than the number of pairs: ${f(`${tall(total, `${n} - 1`)} = ${right}`)}.`;
  const ask = `You multiplied the distances from the means for each of ${n} pairs. This is the sum of all products. What's the covariance of the sample?`;
  return whole(ask, String(total), right, without([total, -right, total * n, right * 2, right + n], right), why);
}

function corR(rng) {
  const [r, a, b] = [nonzero(rng, -19, 19) * 5, rng.pick([2, 4, 5, 10]), rng.pick([2, 3, 5, 6, 10])];
  const cov = r * a * b;
  const why = `Divide the covariance by both standard deviations: ${f(`${tall(hundredths(cov), `${a} ${DOT} ${b}`)} = ${hundredths(r)}`)}.`;
  const tex = said(`s_{xy} = ${hundredths(cov)}`, `s_x = ${a}`, `s_y = ${b}`);
  return inHundredths("What's the correlation?", tex, r, [-r, cov / a, div(r, 2), 100 - abs(r), r + 10, r - 10], why);
}

function corSums(rng) {
  const [p, other, k, r] = [rng.int(1, 5), rng.int(1, 5), rng.pick([5, 10, 20]), nonzero(rng, -9, 9) * 10];
  const q = p === other ? other + 1 : other;
  const size = (r * k * p * q) % 100 ? 100 : k;
  const [xx, yy, xy] = [size * p * p, size * q * q, (r * size * p * q) / 100];
  const steps = f(`${tall(xy, `\\sqrt{${xx} ${DOT} ${yy}}`)} = ${over(xy, size * p * q)} = ${hundredths(r)}`);
  const why = `Divide the sum of the products by the root of both sums of squares, multiplied: ${steps}.`;
  const ask = "These are the sums of the products and of the squares around the means. What's the correlation?";
  const near = [-r, div(100 * xy, xx), div(r, 2), 100 - abs(r), r + 10, r - 10];
  return inHundredths(ask, said(`S_{xy} = ${xy}`, `S_{xx} = ${xx}`, `S_{yy} = ${yy}`), r, near, why);
}

function corUnits(rng) {
  const [cov, k, n] = [nonzero(rng, -9, 9), rng.pick([10, 60, 100, 1000]), rng.int(5, 90)];
  const tex = `s_{xy} = ${cov}`;
  if (rng.int(0, 1)) {
    const right = k * cov;
    const why = `Every distance from the mean is ${k} times as large, and so is every product: ${f(`${k} ${DOT} ${inBrackets(cov)} = ${right}`)}.`;
    const ask = `You change the unit of x, so every x gets ${k} times as large. What's the covariance now?`;
    return whole(ask, tex, right, without([cov, k * right, cov + k, -right], right), why);
  }
  const why = `The distances from the mean stay the same, so the covariance does, too: ${f(cov)}.`;
  return whole(`You add ${n} to every x. What's the covariance now?`, tex, cov, without([cov + n, cov * n, -cov, cov - n], cov), why);
}

function corRanks(rng) {
  const places = rng.shuffled([1, 2, 3, 4, 5]);
  const gaps = places.map((p, i) => i + 1 - p);
  const squares = sumUp(gaps.map((d) => d * d));
  const right = 100 - 5 * squares;
  const steps = f(`1 - ${tall(`6 ${DOT} ${squares}`, `5 ${DOT} 24`)} = ${hundredths(right)}`);
  const why = `The differences are ${f(gaps.join(', '))}, and their squares add up to ${squares}: ${steps}.`;
  const ask = "Two judges put five cakes in order. These are the places that they give to the same cakes. What's the rank correlation?";
  const near = [-right + 0, 100 - right, right + 20, right - 20, 5 * squares - 50, div(right, 2)];
  return inHundredths(ask, said('1, 2, 3, 4, 5', places.join(', ')), right, near, why);
}

function corSlope(rng) {
  const [m, xx] = [nonzero(rng, -12, 12), rng.int(4, 40)];
  const xy = m * xx;
  const why = `Divide the products by the squares in x: ${f(`${over(xy, xx)} = ${m}`)}.`;
  const ask = "These are the sums of the products and of the squares in x around the means. What's the slope of the line that fits best?";
  return whole(ask, said(`S_{xy} = ${xy}`, `S_{xx} = ${xx}`), m, without([-m, xy - xx, 2 * m, xy, m + 3], m), why);
}

function corStart(rng) {
  const [m, a, b] = [nonzero(rng, -9, 9), rng.int(2, 12), rng.int(10, 90)];
  const right = b - m * a;
  const why = `The line goes through the point of both means, so go back from there: ${f(`${b} - ${inBrackets(m)} ${DOT} ${a} = ${right}`)}.`;
  const ask = "The best line has this slope, and these are the means. What's its height at 0?";
  const near = without([b + m * a, b - m, b - a, m * a, a - m * b], right);
  return whole(ask, said(`m = ${m}`, `\\bar{x} = ${a}`, `\\bar{y} = ${b}`), right, near, why);
}

function corFromR(rng) {
  const [r, sx, k] = [nonzero(rng, -9, 9) * 10, rng.pick([2, 4, 5, 10]), rng.int(2, 9)];
  const [sy, right] = [sx * k, r * k];
  const steps = f(`${hundredths(r)} ${DOT} ${over(sy, sx)} = ${hundredths(right)}`);
  const why = `The slope is the correlation times the standard deviation of y, divided by the one of x: ${steps}.`;
  const near = [r, -right, r * sy, r + 100 * k, right * 2, div(right, 2)];
  return inHundredths("What's the slope of the line that fits best?", said(`r = ${hundredths(r)}`, `s_x = ${sx}`, `s_y = ${sy}`), right, near, why);
}

function corDots(rng) {
  const [a, half, bump] = [rng.int(5, 30), nonzero(rng, -6, 6), nonzero(rng, -4, 4)];
  const ys = [a, a + half + 3 * bump, a + 2 * half];
  const middle = a + half + bump;
  const products = f(`-1 ${DOT} ${inBrackets(ys[0] - middle)} + 1 ${DOT} ${inBrackets(ys[2] - middle)} = ${2 * half}`);
  const why = `The means are 2 and ${middle}. The products add up to ${products}, and the squares in x to 2: ${f(`${over(2 * half, 2)} = ${half}`)}.`;
  const near = without([2 * half, half + 3 * bump, half + bump, -half, middle], half);
  return whole("What's the slope of the line that fits these three points best?", dotsAt(ys), half, near, why);
}

function corSquares(rng) {
  const [m, b] = [rng.int(1, 5), rng.int(1, 9)];
  const gaps = Array.from({ length: 4 }, () => rng.int(-4, 4));
  if (!gaps.some(Boolean)) gaps[0] = 2;
  const right = sumUp(gaps.map((g) => g * g));
  const steps = f(`${gaps.map((g) => `${inBrackets(g)}^2`).join(' + ')} = ${right}`);
  const why = `The gaps are ${f(gaps.join(', '))}. Square them and add them up: ${steps}.`;
  const ask = `How large is the sum of the squared gaps between these points and the line ${f(hat(m, b))}?`;
  const near = without([abs(sumUp(gaps)), sumUp(gaps.map(abs)), 2 * right, right * right, right + 4], right);
  return whole(ask, dotsAt(gaps.map((g, i) => m * (i + 1) + b + g)), right, near, why);
}

/** Hundredths, with brackets around a negative number. */
const inBracketsOf = (r) => (r < 0 ? `(${hundredths(r)})` : hundredths(r));

function corExplained(rng) {
  const r = nonzero(rng, -9, 9) * 10;
  const right = (r * r) / 100;
  const rest = 100 - right;
  const [square, tex] = [f(`${inBracketsOf(r)}^2 = ${hundredths(right)}`), `r = ${hundredths(r)}`];
  if (rng.int(0, 1)) {
    const why = `The line explains ${square} of it. The rest is ${f(`1 - ${hundredths(right)} = ${hundredths(rest)}`)}.`;
    const near = [right, 100 - abs(r), abs(r), 100 + right, div(right, 2) + 3];
    return inHundredths('What share of the spread in y does the best line **not** explain?', tex, rest, near, why);
  }
  const why = `It's the square of the correlation: ${square}.`;
  return inHundredths('What share of the spread in y does the best line explain?', tex, right, [abs(r), rest, 100 - abs(r), -right, 2 * right], why);
}

function corShare(rng) {
  let all = rng.pick([20, 25, 50, 100, 200]);
  const left = rng.int(1, 19) * 5;
  if ((all * left) % 100) all *= 4;
  const [rest, right] = [(all * left) / 100, 100 - left];
  const share = f(`${over(rest, all)} = ${hundredths(left)}`);
  const why = `The share that is left is ${share}, so ${f(`1 - ${hundredths(left)} = ${hundredths(right)}`)} is explained.`;
  const ask = `The squares of the distances add up to ${all} around the mean, and to ${rest} around the best line. How large is this?`;
  return inHundredths(ask, 'r^2', right, [left, 100 + left, div(right, 2), 100 * rest, 110 - left], why);
}

function corUsual(rng) {
  const [s, n] = [rng.int(1, 12), rng.int(4, 40)];
  const total = s * s * (n - 2);
  const steps = f(`\\sqrt{${over(total, n - 2)}} = ${s}`);
  const why = `The line takes two numbers from the data, so divide by ${n - 2}, and take the root: ${steps}.`;
  const ask = `The squares of all the gaps to the best line add up to ${total}. How far off is the line usually?`;
  return whole(ask, countOf(n, 'pairs'), s, without([s * s, div(total, n), 2 * s, s + 2, n - 2], s), why);
}

function corMiddle(rng) {
  const [mean, sd, r, z] = [rng.int(5, 15) * 10, rng.pick([10, 20]), rng.int(1, 9), nonzero(rng, -3, 3)];
  const [far, moved, share] = [z * sd, (z * sd * r) / 10, hundredths(10 * r)];
  const [score, right] = [mean + far, mean + moved];
  const steps = f(`${mean} ${z > 0 ? '+' : '-'} ${share} ${DOT} ${abs(far)} = ${right}`);
  const why = `${score} is ${abs(far)} ${z > 0 ? 'above' : 'below'} the mean. Only ${share} of that is left: ${steps}.`;
  const ask = `Two tests have the same mean and the same spread. Somebody has ${score} points in the first one. How many do you expect in the second one?`;
  const near = without([score, mean, mean - moved, score + moved, score - moved], right);
  return whole(ask, said(`\\text{mean } ${mean}`, `r = ${share}`), right, near, why);
}

function corBoth(rng) {
  const [a, b, k] = [rng.int(1, 9), rng.int(1, 9), rng.pick([1, 2, 4, 5])];
  const [first, second, right] = [hundredths(10 * a * k), thousandths((100 * b) / k), a * b];
  const why = `Multiply both slopes: ${f(`${first} ${DOT} ${second} = ${hundredths(right)}`)}.`;
  const ask = 'One line predicts y from x, and the other one x from y. These are their slopes. How large is the share that they explain?';
  const near = [10 * a * k, 100 - right, 2 * right, right + 10, 10 * a, 10 * b];
  return inHundredths(ask, said(`m_1 = ${first}`, `m_2 = ${second}`), right, near, why);
}

function corT(rng) {
  const [error, t] = [rng.int(1, 40) * 5, nonzero(rng, -8, 8)];
  const [slope, se] = [error * t, error].map(hundredths);
  const why = `Divide the slope by its standard error: ${f(`${tall(slope, se)} = ${t}`)}.`;
  const ask = 'How many standard errors is this slope away from 0? If it falls, the answer is negative.';
  return whole(ask, said(`m = ${slope}`, `\\text{SE} = ${se}`), t, without([-t, 2 * t, t * t, t + 3], t), why);
}

function corFree(rng) {
  const n = rng.int(4, 60);
  const right = n - 2;
  const why = `The line takes two numbers from the data, its slope and its height: ${f(`${n} - 2 = ${right}`)}.`;
  const ask = 'You test if the slope of the best line could be luck. How many degrees of freedom does the t curve have?';
  return whole(ask, countOf(n, 'pairs'), right, without([n - 1, n, 2 * n - 2, n - 3], right), why);
}

function corError(rng) {
  const [root, right] = [rng.int(2, 12), rng.int(1, 9)];
  const [s, xx] = [root * right, root * root];
  const why = `Divide by the root of the squares in x: ${f(`${tall(s, `\\sqrt{${xx}}`)} = ${over(s, root)} = ${right}`)}.`;
  const ask = "The usual gap is s, and the squares in x around the mean add up to this. What's the standard error of the slope?";
  return whole(ask, said(`s = ${s}`, `S_{xx} = ${xx}`), right, without([root, s * root, s, right * right, s - root], right), why);
}

function corNet(rng) {
  const [m, b, x, margin] = [rng.int(1, 9), rng.int(1, 40), rng.int(2, 12), rng.int(2, 19)];
  const [sign, end, side] = rng.int(0, 1) === 1 ? ['-', 'begin', -1] : ['+', 'end', 1];
  const middle = m * x + b;
  const right = middle + side * margin;
  const why = `The middle is ${f(putIn(m, x, b))}. From there, go the margin: ${f(`${middle} ${sign} ${margin} = ${right}`)}.`;
  const ask = `The net for one new value has a margin of ${margin} here. Where does it ${end}?`;
  const near = without([middle, middle - side * margin, right + b, margin, middle + side * 2 * margin], right);
  return whole(ask, said(hat(m, b), `x = ${x}`), right, near, why);
}

function corGrowth(rng) {
  const [a, b, x] = [rng.int(2, 20), rng.pick([2, 3]), rng.int(2, 5)];
  const power = b ** x;
  const right = a * power;
  const why = `First the power, and then the factor in front: ${f(`${a} ${DOT} ${power} = ${right}`)}.`;
  const near = without([a * b * x, x < 4 ? (a * b) ** x : a * b, power, a + power, right / b], right);
  return whole('You fitted growth by a factor. What does the curve predict?', said(`\\hat{y} = ${a} ${DOT} ${b}^x`, `x = ${x}`), right, near, why);
}

/** A vector with any number of components: `(1, -2, 3)`. */
const vecOf = (v) => `(${v.join(', ')})`;

/** A question whose answer is a vector. */
function vector(ask, right, wrong, why) {
  const [start, end] = [right.slice(0, -1), right.slice(1)];
  const near = [
    [...start, right.at(-1) + 1],
    [right[0] + 1, ...end],
    [...start, right.at(-1) + 2],
    [right[0] - 1, ...end],
  ];
  const tex = (v) => f(vecOf(v));
  const prompt = `${ask} Answer as ${vecOf([...'abcd'].slice(0, right.length))}.`;
  return { prompt, right: tex(right), accept: [vecOf(right)], match: 'math', wrong: wrong.map(tex), more: near.map(tex), why };
}

const someRow = (rng, size, most) => Array.from({ length: size }, () => nonzero(rng, -most, most));
const mixed = (c, u, d, v) => u.map((p, i) => c * p + d * v[i]);
const times = (k, v) => v.map((p) => k * p);
const sameRow = (a, b) => vecOf(a) === vecOf(b);
/** The different vectors that aren't the right one. */
const withoutRows = (rows, right) => rows.filter((r, i) => !sameRow(r, right) && !rows.slice(0, i).some((q) => sameRow(q, r)));
/** A part further along in a mix: `+ 3 \cdot (1, 2)` or `- (1, 2)`. */
const plusPart = (k, tex) => `${k < 0 ? '-' : '+'} ${abs(k) === 1 ? '' : `${abs(k)} ${DOT} `}${tex}`;

function linMix(rng) {
  const [u, v, c, d] = [someRow(rng, 3, 6), someRow(rng, 3, 6), rng.int(2, 5), nonzero(rng, -4, 4)];
  const why = `Stretch both, and add place by place: ${f(`${vecOf(times(c, u))} + ${vecOf(times(d, v))}`)}.`;
  const near = [mixed(c, u, -d, v), mixed(c, u, 1, v), mixed(c, u, c, v)];
  return vector(`What is ${f(`${c} ${DOT} ${vecOf(u)} ${plusPart(d, vecOf(v))}`)}?`, mixed(c, u, d, v), near, why);
}

function linSolve(rng) {
  const [x, u, k] = [someRow(rng, 2, 6), someRow(rng, 2, 9), rng.int(2, 6)];
  const goal = mixed(k, x, 1, u);
  const left = times(k, x);
  const why = `Take ${f(vecOf(u))} away on both sides: ${f(`${k}\\vec{x} = ${vecOf(left)}`)}. Then divide by ${k}.`;
  const near = [left, mixed(1, goal, -1, u), times(-1, x), mixed(1, x, 1, u)];
  return vector(`Solve ${f(`${k}\\vec{x} + ${vecOf(u)} = ${vecOf(goal)}`)}.`, x, near, why);
}

function linWay(rng) {
  const [a, b] = [someRow(rng, 3, 9), someRow(rng, 3, 9)];
  const steps = a.map((p, i) => `${b[i]} - ${inBrackets(p)} = ${b[i] - p}`).join(', \\; ');
  const near = [mixed(1, a, -1, b), mixed(1, a, 1, b), b];
  return vector(`Which vector leads from ${f(vecOf(a))} to ${f(vecOf(b))}?`, mixed(1, b, -1, a), near, `The end minus the start: ${f(steps)}.`);
}

function linParallel(rng) {
  const [u, c] = [someRow(rng, 3, 7), rng.pick([-4, -3, -2, 2, 3, 4, 5])];
  const [a, b, right] = times(c, u);
  const why = `Everything has to be multiplied by the same number. From ${u[0]} to ${a}, that's ${c}, so ${f(`k = ${c} ${DOT} ${inBrackets(u[2])} = ${right}`)}.`;
  const near = without([-right, u[2], u[2] + a - u[0], 2 * right, c], right);
  return length(`For which ${f('k')} is ${f(`(${a}, ${b}, k)`)} parallel to ${f(vecOf(u))}?`, right, near, why);
}

function linMean(rng) {
  const [u, half] = [someRow(rng, 3, 9), someRow(rng, 3, 6)];
  const v = mixed(1, u, 2, half);
  const total = mixed(1, u, 1, v);
  const why = `Add both, and take half of ${f(vecOf(total))}.`;
  return vector(`What's the mean of ${f(vecOf(u))} and ${f(vecOf(v))}?`, mixed(1, u, 1, half), [total, half, times(2, half), v], why);
}

function linWeights(rng) {
  const [u, v] = [someRow(rng, 2, 5), someRow(rng, 2, 5)];
  if (u[0] * v[1] === u[1] * v[0]) v[1] = v[1] > 1 ? v[1] - 1 : v[1] < -1 ? v[1] + 1 : 2 * v[1];
  const [a, b] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  return findWeights(u, v, a, b, (goal) => {
    return `Each place gives one equation. Check it: ${f(`${a} ${DOT} ${vecOf(u)} ${plusPart(b, vecOf(v))} = ${vecOf(goal)}`)}.`;
  });
}

function findWeights(u, v, a, b, why) {
  const goal = mixed(a, u, b, v);
  const ask = `Find the weights: ${f(`a ${DOT} ${vecOf(u)} + b ${DOT} ${vecOf(v)} = ${vecOf(goal)}`)}.`;
  const near = [
    [b, a],
    [-a, b],
    [a, -b],
    [-a, -b],
  ];
  return vector(ask, [a, b], withoutRows(near, [a, b]), why(goal));
}

function linStairs(rng) {
  const [p, q, r] = [1, 2, 3].map(() => rng.int(1, 4));
  const [a, b, c] = someRow(rng, 3, 5);
  const goal = [a + b * p + c * q, b + c * r, c];
  const tex = `a ${DOT} (1, 0, 0) + b ${DOT} (${p}, 1, 0) + c ${DOT} (${q}, ${r}, 1) = ${vecOf(goal)}`;
  const middle = f(`b + ${r} ${DOT} ${inBrackets(c)} = ${goal[1]}`);
  const why = `Start at the last place: ${f(`c = ${c}`)}. Then the middle one says ${middle}, so ${f(`b = ${b}`)}, and the first one gives ${f('a')}.`;
  const near = [goal, [c, b, a], [goal[0], b, c], [a, goal[1], c]];
  return vector(`Find the weights: ${f(tex)}.`, [a, b, c], withoutRows(near, [a, b, c]), why);
}

/** Two things that you can have several of, and what each of them has two kinds of. */
const PACKS = [
  ['oat bars', 'shakes', 'grams of carbohydrates', 'grams of protein'],
  ['bags', 'boxes', 'large screws', 'small screws'],
  ['small bouquets', 'large bouquets', 'roses', 'tulips'],
  ['vans', 'trucks', 'tables', 'chairs'],
];

function linPacks(rng) {
  const [one, two, first, second] = rng.pick(PACKS);
  const [a, b, c, d] = [1, 2, 3, 4].map(() => rng.int(2, 12));
  const [m, n] = [rng.int(2, 6), rng.int(2, 6)];
  const right = m * b + n * d;
  const ask =
    `There are ${m} ${one} and ${n} ${two}. Each of the ${one} has ${f(vecOf([a, b]))}, and each of the ${two} has ${f(vecOf([c, d]))}. ` +
    `The places stand for ${first} and ${second}. How many ${second} are there in total?`;
  const near = without([m * a + n * c, b + d, (m + n) * (b + d), m * c + n * d], right);
  return length(ask, right, near, `Only the second places count: ${f(`${m} ${DOT} ${b} + ${n} ${DOT} ${d} = ${right}`)}.`);
}

/** Reactions: what goes in, what comes out, and the smallest whole numbers. */
// prettier-ignore
const REACTIONS = [
  [['H_2', 'O_2'], ['H_2O'], [2, 1, 2]],
  [['N_2', 'H_2'], ['NH_3'], [1, 3, 2]],
  [['CH_4', 'O_2'], ['CO_2', 'H_2O'], [1, 2, 1, 2]],
  [['C_3H_8', 'O_2'], ['CO_2', 'H_2O'], [1, 5, 3, 4]],
  [['C_2H_6', 'O_2'], ['CO_2', 'H_2O'], [2, 7, 4, 6]],
  [['Fe', 'O_2'], ['Fe_2O_3'], [4, 3, 2]],
  [['Al', 'Cl_2'], ['AlCl_3'], [2, 3, 2]],
  [['C_2H_4', 'O_2'], ['CO_2', 'H_2O'], [1, 3, 2, 2]],
  [['P', 'O_2'], ['P_2O_5'], [4, 5, 2]],
  [['Na', 'Cl_2'], ['NaCl'], [2, 1, 2]],
];

/** A molecule with upright letters. */
const molecule = (name) => name.replace(/([A-Za-z]+)/g, '\\text{$1}');

function linReact(rng) {
  const [taken, made, counts] = rng.pick(REACTIONS);
  const [k, names] = [rng.int(2, 9), [...taken, ...made]];
  const i = rng.int(0, names.length - 1);
  const j = (i + rng.int(1, names.length - 1)) % names.length;
  const right = counts[j] * k;
  const said = [taken, made].map((side) => side.map(molecule).join(' + ')).join(' \\to ');
  const parts = names.map((m, n) => `${inFront(counts[n])}${molecule(m)}`);
  const full = `${parts.slice(0, taken.length).join(' + ')} \\to ${parts.slice(taken.length).join(' + ')}`;
  const ask = `Balance the reaction. How many ${f(molecule(names[j]))} belong to ${counts[i] * k} ${f(molecule(names[i]))}?`;
  const near = without([counts[i] * k, counts[j], k, 2 * right, right * counts[i]], right);
  return whole(ask, said, right, near, `The same atoms on both sides: ${f(full)}. Here, there's ${k} times as much of everything.`);
}

function linDimension(rng) {
  const size = rng.int(1, 3);
  const [u, k, m] = [someRow(rng, 3, 5), rng.pick([-3, -2, 2, 3]), rng.pick([-1, 4, 5])];
  let [rows, why] = [[u, times(k, u), times(m, u)], `All of them are multiples of ${f(vecOf(u))}, so they span only a line.`];
  if (size === 2) {
    const v = [u[0], u[1] + rng.int(1, 4), u[2]];
    const [c, d] = [rng.int(1, 3), rng.pick([-2, -1, 1, 2])];
    const w = mixed(c, u, d, v);
    rows = [u, v, w];
    why = `The third one is a mix of the others: ${f(`${vecOf(w)} = ${c} ${DOT} ${vecOf(u)} ${plusPart(d, vecOf(v))}`)}. So they span a plane.`;
  } else if (size === 3) {
    const [a, b, c] = someRow(rng, 3, 5);
    rows = [
      [a, 0, 0],
      [u[0], b, 0],
      [u[1], u[2], c],
    ];
    why = 'Each of them reaches a place that the ones before it leave at 0, so they span all of space.';
  }
  rows = rng.shuffled(rows);
  const ask = "What's the dimension of the span of these vectors? A line has 1, a plane has 2, and all of space has 3.";
  const wrong = [0, 1, 2, 3].filter((n) => n !== size).map((n) => f(String(n)));
  return { prompt: `${ask}\n\n${f(said(...rows.map(vecOf)))}`, right: f(String(size)), accept: [String(size)], match: 'math', wrong, why };
}

function linInside(rng) {
  const [p, q, a, b] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6), nonzero(rng, -7, 7), nonzero(rng, -7, 7)];
  const right = a * p + b * q;
  const sum = f(`k = ${a} ${DOT} ${inBrackets(p)} + ${inBrackets(b)} ${DOT} ${inBrackets(q)} = ${right}`);
  const ask = `For which ${f('k')} is ${f(`(${a}, ${b}, k)`)} in the span of ${f(`(1, 0, ${p})`)} and ${f(`(0, 1, ${q})`)}?`;
  const near = without([a * q + b * p, a * p - b * q, p + q, -right, a + b], right);
  return length(ask, right, near, `The first two places give the weights, ${a} and ${b}. So ${sum}.`);
}

function linRelation(rng) {
  const [u, v, a, b] = [someRow(rng, 3, 4), someRow(rng, 3, 4), nonzero(rng, -4, 4), nonzero(rng, -4, 4)];
  if (u[0] * v[1] === u[1] * v[0]) v[1] = -v[1];
  return findWeights(u, v, a, b, (w) => {
    const check = f(`${a} ${DOT} ${inBrackets(u[2])} + ${inBrackets(b)} ${DOT} ${inBrackets(v[2])} = ${w[2]}`);
    return `Two of the places give ${f('a')} and ${f('b')}, and the third one is a check: ${check}.`;
  });
}

function linFree(rng) {
  const n = rng.int(4, 12);
  const r = Math.min(rng.int(1, 9), n - 1);
  const right = n - r;
  const why = `Each letter belongs to a column. ${n} columns, less ${r} with a leading number: ${f(`${n} - ${r} = ${right}`)}.`;
  const ask = `A system has ${n} letters and a solution. After you've eliminated, the number of columns with a leading number is ${r}. How many letters are free?`;
  return length(ask, right, without([r, n, n + r, 0], right), why);
}

function linMost(rng) {
  const [n, d] = [rng.int(2, 12), rng.int(2, 12)];
  const right = Math.min(n, d);
  const why = `There can't be more of them than vectors, and not more than places. The smaller number is ${right}.`;
  const ask = `You get ${n} vectors with ${d} components each, and don't know which ones. At most how many of them can be independent?`;
  return length(ask, right, without([Math.max(n, d), n + d, abs(n - d), n * d, right - 1], right), why);
}

/** Four whole numbers whose squares add up to a square, and its root. */
// prettier-ignore
const FOURS = [
  [1, 2, 2, 4, 5], [1, 1, 1, 1, 2], [1, 1, 3, 5, 6], [1, 3, 3, 9, 10], [2, 4, 5, 6, 9], [1, 1, 7, 7, 10], [2, 2, 4, 5, 7], [1, 4, 4, 4, 7],
  [0, 2, 3, 6, 7], [1, 2, 4, 10, 11], [1, 5, 5, 7, 10], [3, 3, 3, 3, 6], [2, 2, 3, 8, 9], [0, 1, 4, 8, 9], [0, 2, 6, 9, 11],
];

const sumOf = (v) => v.reduce((a, b) => a + b, 0);

/** A vector with four places and a whole length. */
function fourPlaces(rng) {
  const four = rng.pick(FOURS);
  return [rng.shuffled(four.slice(0, 4)).map((p) => (rng.int(0, 1) || p === 0 ? p : -p)), four[4]];
}

function linNorm(rng) {
  const [v, size] = fourPlaces(rng);
  const sizes = v.map(abs);
  const near = without([sumOf(sizes), size * size, Math.max(...sizes), abs(sumOf(v))], size);
  const squares = sizes.map((p) => `${p}^2`).join(' + ');
  return length(`How long is the vector ${f(vecOf(v))}?`, size, near, f(`${ROOT}{${squares}} = ${ROOT}{${size * size}} = ${size}`));
}

function linDistance(rng) {
  const [v, size] = fourPlaces(rng);
  const a = someRow(rng, 4, 6);
  const sizes = v.map(abs);
  const why = `The difference is ${f(vecOf(v))}, and its length is ${f(`${ROOT}{${size * size}} = ${size}`)}.`;
  const near = without([sumOf(sizes), size * size, Math.max(...sizes), 2 * size], size);
  return length(`How far apart are ${f(vecOf(a))} and ${f(vecOf(mixed(1, a, 1, v)))}?`, size, near, why);
}

function linDot(rng) {
  const [u, v] = [someRow(rng, 4, 7), someRow(rng, 4, 7)];
  const parts = u.map((p, i) => p * v[i]);
  const right = sumOf(parts);
  const near = [sumOf(parts.map(abs)), -right, sumOf(u) + sumOf(v), sumOf(u) * sumOf(v), parts[0] + parts[1] - parts[2] - parts[3]];
  const why = `Multiply what belongs together, and add: ${f(`${parts.map(inBrackets).join(' + ')} = ${right}`)}.`;
  return whole('Work out the dot product.', `${vecOf(u)} ${DOT} ${vecOf(v)}`, right, without(near, right), why);
}

function linPerpendicular(rng) {
  const [u, v, last, right, other] = [someRow(rng, 2, 6), someRow(rng, 2, 6), rng.pick([-1, 1]), rng.int(-9, 9), rng.pick([-1, 1])];
  const start = u[0] * v[0] + u[1] * v[1];
  const third = -other * (start + last * right) || 0;
  const known = start + third * other;
  const ask = `For which ${f('k')} are ${f(`(${u[0]}, ${u[1]}, ${third}, k)`)} and ${f(vecOf([...v, other, last]))} perpendicular?`;
  const why = `The dot product has to be 0. The first three places give ${known}, so ${f(`${known} ${last > 0 ? '+' : '-'} k = 0`)}.`;
  const near = [-right, known, -known, 0, right + third].map((n) => n || 0);
  return length(ask, right, without(near, right), why);
}

function linCosine(rng) {
  const [u, p] = fourPlaces(rng);
  let [v, q] = fourPlaces(rng);
  let top = sumOf(u.map((a, i) => a * v[i]));
  if (top === 0) [v, q, top] = [u.map((a) => -a || 0), p, -p * p];
  const right = frac(top, p * q);
  const near = [frac(-top, p * q), frac(top, p + q), frac(top, p * p * q), frac(p * q, top), frac(top + 1, p * q), frac(top - 1, p * q)];
  return {
    prompt: `What's the cosine similarity of these two vectors? Give an exact fraction.\n\n${f(said(vecOf(u), vecOf(v)))}`,
    right: f(right),
    accept: [`${top}/${p * q}`],
    match: 'math',
    wrong: without(near, right).map(f),
    why: `The dot product is ${top}, and the lengths are ${p} and ${q}: ${f(over(top, `${p} ${DOT} ${q}`))}.`,
  };
}

function linLimits(rng) {
  const p = rng.int(2, 12);
  let q = rng.int(2, 12);
  const which = rng.int(0, 3);
  if (p === q) q += 1;
  const [big, small] = [Math.max(p, q), Math.min(p, q)];
  const [ask, right, why] = [
    ["What's the largest value that their dot product can have?", p * q, `It's largest if both point in the same direction: ${f(`${p} ${DOT} ${q}`)}.`],
    ["What's the smallest value that their dot product can have?", -p * q, "It's smallest if they point in opposite directions. Then the cosine is -1."],
    ['How long can their sum be at most?', p + q, `It's longest if both point in the same direction: ${f(`${p} + ${q}`)}.`],
    ['How long is their sum at least?', big - small, `It's shortest if they point in opposite directions: ${f(`${big} - ${small}`)}.`],
  ][which];
  const near = without([p * q, -p * q, p + q, big - small, 0], right);
  return length(`Two vectors have the lengths ${p} and ${q}. ${ask}`, right, near, why);
}

/** Three whole numbers with a whole length. */
// prettier-ignore
const TRIOS = [[1, 2, 2, 3], [2, 3, 6, 7], [1, 4, 8, 9], [4, 4, 7, 9], [2, 6, 9, 11], [2, 1, 2, 3], [6, 2, 3, 7], [8, 1, 4, 9]];

function linSphere(rng) {
  const [a, b, c, size] = rng.pick(TRIOS);
  const r = rng.int(2, 9);
  const right = size * r;
  const why = `It's the dot product of ${f(vecOf([a, b, c]))}, with the length ${size}, and a vector of the length ${r}. So it's at most ${f(`${size} ${DOT} ${r}`)}.`;
  const what = f(`${inFront(a)}x + ${inFront(b)}y + ${inFront(c)}z`);
  const near = without([(a + b + c) * r, right * r, size, size * right, a + b + c], right);
  return length(`A point lies on the sphere ${f(`x^2 + y^2 + z^2 = ${r * r}`)}. How large can ${what} get?`, right, near, why);
}

function linPart(rng) {
  const d = rng.pick([2, 3, 4, 5]);
  const n = rng.int(1, d - 1);
  const [a, step] = [someRow(rng, 2, 7), someRow(rng, 2, 4)];
  const [b, right, gone] = [mixed(1, a, d, step), mixed(1, a, n, step), times(n, step)];
  const why = `The whole way is ${f(vecOf(times(d, step)))}, so go ${f(vecOf(gone))} from the start.`;
  const ask = `You go from ${f(vecOf(a))} to ${f(vecOf(b))} in a straight line. Where are you after ${f(over(n, d))} of the way?`;
  return vector(ask, right, withoutRows([gone, mixed(1, b, -n, step), b, mixed(1, a, -n, step)], right), why);
}

function linCenter(rng) {
  const [a, b, m] = [someRow(rng, 2, 7), someRow(rng, 2, 7), someRow(rng, 2, 5)];
  const c = m.map((p, i) => 3 * p - a[i] - b[i]);
  const all = times(3, m);
  const ask = `Where's the balance point of the triangle with the corners ${f(vecOf(a))}, ${f(vecOf(b))} and ${f(vecOf(c))}?`;
  const near = withoutRows([all, mixed(1, a, 1, b), mixed(1, b, 1, c), c], m);
  return vector(ask, m, near, `Add all three corners, and take a third of ${f(vecOf(all))}.`);
}

function linCurve(rng) {
  const two = (most) => [rng.int(-most, most), rng.int(-most, most)];
  const [a, b, right] = [two(4), two(6), two(4)];
  const c = right.map((m, i) => 4 * m - a[i] - 2 * b[i]);
  const [quarter, half] = [f(frac(1, 4)), f(frac(1, 2))];
  const why = `There, the weights are ${quarter}, ${half} and ${quarter}. So add ${f(vecOf(a))}, ${f(vecOf(times(2, b)))} and ${f(vecOf(c))}, and divide by 4.`;
  const ask = `A Bézier curve has the points ${f(`A = ${vecOf(a)}`)}, ${f(`B = ${vecOf(b)}`)} and ${f(`C = ${vecOf(c)}`)}. Where is it at ${f(`t = ${frac(1, 2)}`)}?`;
  return vector(ask, right, withoutRows([b, mixed(1, a, 1, c), times(4, right), right.map((m) => -m || 0)], right), why);
}

function linFlow(rng) {
  const [a, b] = [5 * rng.int(6, 60), 5 * rng.int(6, 60)];
  const c = 5 * rng.int(1, (a + b) / 5 - 1);
  const right = a + b - c;
  const ask = `At a crossing, ${a} and ${b} cars per hour come in. There are two ways out, and ${c} cars take the first one. How many take the second one?`;
  const near = without([a + b + c, abs(a - b) + c, a + b, abs(a + c - b), c], right);
  return length(ask, right, near, `What comes in goes out: ${f(`${a} + ${b} - ${c} = ${right}`)}.`);
}

function linFamily(rng) {
  const [one, move, t] = [someRow(rng, 3, 6), someRow(rng, 3, 4), rng.pick([-3, -2, 2, 3, 4])];
  const right = mixed(1, one, t, move);
  const why = `Put the number in for ${f('t')}: ${f(`${vecOf(one)} ${plusPart(t, vecOf(move))} = ${vecOf(right)}`)}.`;
  const ask = `All solutions of a system are ${f(`${vecOf(one)} + t ${DOT} ${vecOf(move)}`)}. Which one belongs to ${f(`t = ${t}`)}?`;
  const near = [mixed(1, one, 1, move), mixed(t, one, 1, move), mixed(1, one, -t, move), times(t, move)];
  return vector(ask, right, withoutRows(near, right), why);
}

const someTable = (rng, rows, wide, most) => Array.from({ length: rows }, () => someRow(rng, wide, most));
/** What a matrix makes of a vector. */
const madeOf = (m, v) => m.map((r) => dotOf(r, v));
/** The rows as columns. */
const flipped = (m) => m[0].map((_, j) => m.map((r) => r[j]));
const column = (v) => gridTex(v.map((p) => [p]));

function macFeed(rng) {
  const [m, v] = [someTable(rng, 3, 2, 5), someRow(rng, 2, 5)];
  const [one, two] = flipped(m);
  const right = madeOf(m, v);
  const why = `Mix the columns: ${f(`${v[0]} ${DOT} ${vecOf(one)} ${plusPart(v[1], vecOf(two))} = ${vecOf(right)}`)}.`;
  const near = [mixed(v[1], one, v[0], two), mixed(1, one, 1, two), mixed(v[0], one, -v[1], two)];
  return vector(`What does the machine ${f(gridTex(m))} make of ${f(vecOf(v))}?`, right, withoutRows(near, right), why);
}

function macSize(rng) {
  let [a, b] = [rng.int(2, 9), rng.int(2, 9)];
  if (a === b) b += 1;
  const goesIn = rng.int(0, 1);
  const right = goesIn ? b : a;
  const ask = `A matrix has ${a} rows and ${b} columns. How many numbers does the vector have that ${goesIn ? 'goes in' : 'comes out'}?`;
  const why = 'Each number of the input belongs to one column, and each number of the output to one row.';
  return length(ask, right, without([a, b, a * b, a + b], right), why);
}

function macRule(rng) {
  const [u, v, a, b] = [someRow(rng, 2, 6), someRow(rng, 2, 6), rng.int(2, 5), nonzero(rng, -4, 4)];
  const [first, second] = [f(`T(\\vec{u}) = ${vecOf(u)}`), f(`T(\\vec{v}) = ${vecOf(v)}`)];
  const what = f(`T(${a}\\vec{u} ${b < 0 ? '-' : '+'} ${inFront(abs(b))}\\vec{v})`);
  const right = mixed(a, u, b, v);
  const why = `A linear machine keeps the weights: ${f(`${a} ${DOT} ${vecOf(u)} ${plusPart(b, vecOf(v))}`)}.`;
  const near = [mixed(1, u, 1, v), mixed(b, u, a, v), mixed(a, u, -b, v)];
  return vector(`${f('T')} is linear, ${first} and ${second}. What is ${what}?`, right, withoutRows(near, right), why);
}

function macLand(rng) {
  const [p, q] = [someRow(rng, 2, 9), someRow(rng, 2, 9)];
  const ask = `A linear machine sends ${f('(1, 0)')} to ${f(vecOf(p))}, and ${f('(0, 1)')} to ${f(vecOf(q))}. What's its matrix?`;
  return tables(ask, flipped([p, q]), [[p, q], flipped([q, p]), [q, p]], 'Write the two places next to each other, as columns.');
}

function macOther(rng) {
  const [p, q, k] = [someRow(rng, 2, 5), someRow(rng, 2, 5), rng.pick([-2, -1, 1, 2, 3])];
  const goal = mixed(k, p, 1, q);
  const start = f(`(0, 1) = (${k}, 1) - ${inBrackets(k)} ${DOT} (1, 0)`);
  const end = f(`${vecOf(goal)} - ${inBrackets(k)} ${DOT} ${vecOf(p)} = ${vecOf(q)}`);
  const ask = `A linear machine sends ${f('(1, 0)')} to ${f(vecOf(p))}, and ${f(`(${k}, 1)`)} to ${f(vecOf(goal))}. What's its matrix?`;
  return tables(ask, flipped([p, q]), [flipped([p, goal]), [p, q], [p, goal]], `${start}, so it goes to ${end}. That's the second column.`);
}

/** Directions of lines through the origin. */
// prettier-ignore
const THROUGH_ORIGIN = [[1, 1], [2, 1], [1, 2], [3, 1], [1, 3], [-1, 1], [-2, 1], [-1, 2], [3, 2], [-3, 1]];

/** A line, a point next to it, its shadow and its mirror image. */
function onALine(rng) {
  const a = rng.pick(THROUGH_ORIGIN);
  const [t, s] = [nonzero(rng, -3, 3), nonzero(rng, -2, 2)];
  const across = [-a[1], a[0]];
  return [a, mixed(t, a, s, across), times(t, a), mixed(t, a, -s, across)];
}

function macShadow(rng) {
  const [a, u, right, image] = onALine(rng);
  const [dot, size] = [dotOf(u, a), dotOf(a, a)];
  const why = `The dot product is ${dot}, and the square of the length is ${size}. So it's ${f(`${dot / size} ${DOT} ${vecOf(a)}`)}.`;
  const near = [image, mixed(1, u, -1, right), times(dot, a), a];
  return vector(`Where's the shadow of ${f(vecOf(u))} on the line along ${f(vecOf(a))}?`, right, withoutRows(near, right), why);
}

function macMirror(rng) {
  const [a, u, drop, right] = onALine(rng);
  const less = f(`${vecOf(times(2, drop))} - ${vecOf(u)} = ${vecOf(right)}`);
  const why = `The shadow is ${f(vecOf(drop))}. Twice the shadow, less the point: ${less}.`;
  const near = [drop, times(-1, u), [u[1], u[0]], times(-1, right)];
  return vector(`Where's the mirror image of ${f(vecOf(u))} in the line along ${f(vecOf(a))}?`, right, withoutRows(near, right), why);
}

function macShear(rng) {
  const [k, n] = [nonzero(rng, -5, 5), rng.int(3, 20)];
  const right = k * n;
  const why = `Each shear slides the top by ${k}, and ${n} of them slide it by ${f(`${n} ${DOT} ${inBrackets(k)} = ${right}`)}.`;
  const shear = gridTex([
    [1, k],
    [0, 1],
  ]);
  return length(`What stands at the top right of ${f(`${shear}^{${n}}`)}?`, right, without([k, n, k + n, -right, k ** 3], right), why);
}

function macChain(rng) {
  const [a, b] = [someTable(rng, 2, 2, 4), someTable(rng, 2, 2, 4)];
  const right = gridTimes(b, a);
  const [top, out] = [a, right].map((m) => f(vecOf(flipped(m)[0])));
  const why = `The one that works first stands on the right: ${f('BA')}. Its first column is ${f('B')} times ${top}, so ${out}.`;
  const ask = `First ${f(`A = ${gridTex(a)}`)} works, and then ${f(`B = ${gridTex(b)}`)}. Which matrix does both?`;
  return tables(ask, right, [gridTimes(a, b), eachOf(a, b, (p, q) => p + q), flipped(right)], why);
}

function macChainSize(rng) {
  const [a, b] = [rng.int(2, 9), rng.int(2, 9)];
  let c = rng.int(2, 9);
  if (a === c) c += 1;
  const [first, second] = [`The machine ${f('A')} takes ${a} numbers and returns ${b}.`, `The machine ${f('B')} takes ${b} and returns ${c}.`];
  const near = [
    [a, c],
    [b, b],
    [c, b],
    [b, a],
  ];
  const why = `${a} numbers go in, so there are ${a} columns. ${c} numbers come out, so there are ${c} rows.`;
  const ask = `${first} ${second} How many rows and columns does ${f('BA')} have? Give (rows, columns).`;
  return vector(ask, [c, a], withoutRows(near, [c, a]), why);
}

function macAcross(rng) {
  const [m, p] = [someTable(rng, 2, 3, 5), someRow(rng, 2, 5)];
  const right = madeOf(flipped(m), p);
  const mix = f(`${p[0]} ${DOT} ${vecOf(m[0])} ${plusPart(p[1], vecOf(m[1]))}`);
  const why = `The rows of ${f('A')} are the columns of ${f('A^T')}. Mix them: ${mix}.`;
  const near = [mixed(p[1], m[0], p[0], m[1]), mixed(1, m[0], 1, m[1]), mixed(p[0], m[0], -p[1], m[1])];
  return vector(`${f(`A = ${gridTex(m)}`)}. What is ${f(`A^T ${column(p)}`)}?`, right, withoutRows(near, right), why);
}

function macSymmetric(rng) {
  const [a, d, right, b, c] = [rng.int(-9, 9), rng.int(-9, 9), rng.int(-9, 9), nonzero(rng, -9, 9), rng.int(2, 5)];
  const other = c * right + b;
  const entry = `${c}k${tailTerm(b, '')}`;
  const m = gridTex([
    [a, entry],
    [other, d],
  ]);
  const why = `The two numbers beside the diagonal have to be equal: ${f(`${entry} = ${other}`)}.`;
  return length(`For which ${f('k')} is ${f(m)} symmetric?`, right, without([other, -right, other - b, right + b, c], right), why);
}

function macMove(rng) {
  const [k, on] = [nonzero(rng, -9, 9), rng.int(0, 1)];
  const [first, second] = on ? ['row 1', 'row 2'] : ['row 2', 'row 1'];
  const made = (n, low) => [
    [1, low ? 0 : n],
    [low ? n : 0, 1],
  ];
  const often = abs(k) === 1 ? '' : `${abs(k)} times `;
  const what = k > 0 ? `adds ${often}${first} to ${second}` : `subtracts ${often}${first} from ${second}`;
  const near = [made(-k, on), made(k, !on), made(-k, !on)];
  return tables(`Which matrix ${what} when it's multiplied from the left?`, made(k, on), near, 'Do the move with the identity, and you have the matrix.');
}

function macSplit(rng) {
  const [a, b, k, right] = [nonzero(rng, -5, 5), nonzero(rng, -6, 6), nonzero(rng, -4, 4), nonzero(rng, -9, 9)];
  const [low, last] = [k * a, k * b + right];
  const m = gridTex([
    [a, b],
    [low, last],
  ]);
  const less = f(`${last} - ${inBrackets(k)} ${DOT} ${inBrackets(b)} = ${right}`);
  const why = `${f(String(low))} is ${k} times ${a}, so take away ${k} times row 1: ${less}.`;
  const ask = `You split ${f(`${m} = LU`)}, with ones on the diagonal of ${f('L')}. What's the last number of ${f('U')}?`;
  return length(ask, right, without([last, k, -right, last + k * b], right), why);
}

function macTriangles(rng) {
  const [x, k, a, b, d] = [someRow(rng, 2, 5), nonzero(rng, -4, 4), rng.int(1, 4), nonzero(rng, -4, 4), rng.int(1, 4)];
  const up = [
    [a, b],
    [0, d],
  ];
  const y = madeOf(up, x);
  const goal = [y[0], k * y[0] + y[1]];
  const low = gridTex([
    [1, 0],
    [k, 1],
  ]);
  const why = `The first triangle gives ${f(vecOf(y))}, from top to bottom. The second one gives ${f(vecOf(x))}, from the bottom up.`;
  const near = [y, [x[1], x[0]], goal, times(-1, x)];
  return vector(`Solve ${f(`${low} ${gridTex(up)} \\vec{x} = ${column(goal)}`)}.`, x, withoutRows(near, x), why);
}

function macFlat(rng) {
  const [a, b, k] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6), rng.pick([-3, -2, 2, 3, 4])];
  const right = k * b;
  const m = gridTex([
    [a, b],
    [k * a, 'k'],
  ]);
  const why = `Then the second row has to be ${k} times the first one, and the determinant is 0: ${f(`${k} ${DOT} ${inBrackets(b)} = ${right}`)}.`;
  return length(`For which ${f('k')} does ${f(m)} have no inverse?`, right, without([-right, b, k, k * a, k + b], right), why);
}

function macBack(rng) {
  const [m, v] = [someTable(rng, 2, 2, 5), someRow(rng, 2, 6)];
  if (m[0][0] * m[1][1] === m[0][1] * m[1][0]) m[1][1] = -m[1][1];
  const right = madeOf(m, v);
  const near = [madeOf(flipped(m), v), [right[1], right[0]], [m[0][0] * v[0], m[1][1] * v[1]]];
  const why = `${f('\\vec{x} = A^{-1}\\vec{b}')}, so multiply by the inverse.`;
  return vector(`${f(`A^{-1} = ${gridTex(m)}`)}. Solve ${f(`A\\vec{x} = ${column(v)}`)}.`, right, withoutRows(near, right), why);
}

function macProduct(rng) {
  const [p, q, which] = [nonzero(rng, -7, 7), nonzero(rng, -7, 7), rng.int(0, 3)];
  const [what, right, why] = [
    ['AB', p * q, `The factors get multiplied: ${f(`${inBrackets(p)} ${DOT} ${inBrackets(q)}`)}.`],
    ['A^2', p * p, `It works twice: ${f(`${inBrackets(p)} ${DOT} ${inBrackets(p)}`)}.`],
    ['A^T B', p * q, `Rows and columns play the same role, so ${f(`\\det(A^T) = ${p}`)}, too.`],
    ['A^{-1}BA', q, `${f('A')} and its inverse cancel, and only ${f('\\det B')} is left.`],
  ][which];
  const near = without([p * q, p + q, p * p, q, p, -p * q], right);
  return length(`${f(`\\det A = ${p}`)} and ${f(`\\det B = ${q}`)}. What is ${f(`\\det(${what})`)}?`, right, near, why);
}

function macStretch(rng) {
  const [n, c, p] = [rng.int(2, 4), rng.pick([-2, -1, 2, 3]), nonzero(rng, -5, 5)];
  const right = c ** n * p;
  const why = `Each of the ${n} rows gets ${c} times as large: ${f(`${inBrackets(c)}^${n} ${DOT} ${inBrackets(p)} = ${right}`)}.`;
  const what = f(`\\det(${c < 0 ? '-' : ''}${inFront(abs(c))}A)`);
  const ask = `${f('A')} has ${n} rows and ${n} columns, and ${f(`\\det A = ${p}`)}. What is ${what}?`;
  return length(ask, right, without([c * p, n * c * p, -right, p, c ** n], right), why);
}

function macRows(rng) {
  const [p, c, k, swaps] = [nonzero(rng, -9, 9), rng.int(2, 6), rng.int(2, 9), rng.int(1, 4)];
  const right = p * c * (-1) ** swaps;
  const ask =
    `${f(`\\det A = ${p}`)}. You multiply one row by ${c}, then add ${k} times row 1 to row 2, ` +
    `and then swap two rows ${swaps === 1 ? 'once' : `${swaps} times`}. What's the determinant now?`;
  const why = `It gets ${c} times as large. Adding a multiple of a row changes nothing, and each swap changes the sign.`;
  return length(ask, right, without([-right, right * k, p, -p, p * k], right), why);
}

function macFour(rng) {
  const d = [1, 2, 3, 4].map(() => rng.pick([-2, -1, 1, 2, 3]));
  const up = d.map((v, i) => d.map((_, j) => (i === j ? v : j > i ? rng.int(-2, 2) : 0)));
  const [a, b, c] = someRow(rng, 3, 2);
  const second = mixed(1, up[1], a, up[0]);
  const m = [up[0], second, mixed(1, up[2], b, second), mixed(1, up[3], c, up[0])];
  const right = d[0] * d[1] * d[2] * d[3];
  const why = `Eliminate down to a triangle with ${f(d.join(', '))} on the diagonal, and multiply them.`;
  const near = without([-right, sumOf(d), m[0][0] * m[1][1] * m[2][2] * m[3][3] + 0, 2 * right], right);
  return whole('What is this determinant?', gridTex(m, 'v'), right, near, why);
}

function macSlide(rng) {
  const [m, move, p] = [someTable(rng, 2, 2, 3), someRow(rng, 2, 9), someRow(rng, 2, 5)];
  const there = madeOf(m, p);
  const right = mixed(1, there, 1, move);
  const big = gridTex([
    [...m[0], move[0]],
    [...m[1], move[1]],
    [0, 0, 1],
  ]);
  const why = `The block at the top left gives ${f(vecOf(there))}, and the last column slides it by ${f(vecOf(move))}.`;
  const ask = `Points are written with a 1 as their last number. Where does ${f(big)} send the point ${f(vecOf(p))}?`;
  return vector(ask, right, withoutRows([there, mixed(1, p, 1, move), mixed(1, there, -1, move)], right), why);
}

function macAround(rng) {
  const [hub, way, quarters] = [someRow(rng, 2, 6), someRow(rng, 2, 5), rng.int(1, 3)];
  const [left, back, last] = [[-way[1], way[0]], times(-1, way), [way[1], -way[0]]];
  const there = [left, back, last][quarters - 1];
  const [start, right] = [mixed(1, hub, 1, way), mixed(1, hub, 1, there)];
  const end = f(`${vecOf(hub)} + ${vecOf(there)}`);
  const why = `Seen from the center, it's at ${f(vecOf(way))}. Turned, that's ${f(vecOf(there))}. Then go back: ${end}.`;
  const ask = `You turn ${f(vecOf(start))} by ${90 * quarters}° to the left, around the point ${f(vecOf(hub))}. Where does it go?`;
  const near = [there, mixed(1, hub, -1, there), mixed(1, hub, 1, left), mixed(1, hub, 1, back)];
  return vector(ask, right, withoutRows(near, right), why);
}

function macScreen(rng) {
  const [d, k, right] = [rng.int(1, 4), rng.int(2, 5), someRow(rng, 2, 6)];
  const flat = times(k, right);
  const why = `Everything shrinks by the factor ${f(over(d, k * d))}, the distance of the screen divided by ${f('z')}.`;
  const ask =
    `Your eye is at the origin and looks along the z-axis. The screen is at the distance ${d}. ` +
    `Where does the point ${f(vecOf([...flat, k * d]))} appear on it?`;
  return vector(ask, right, withoutRows([flat, times(d, flat), times(d, right), [right[1], right[0]]], right), why);
}

function macLast(rng) {
  const [right, w] = [someRow(rng, 3, 6), rng.pick([2, 3, 4, 5])];
  const p = times(w, right);
  const ask = `In a game, four numbers stand for a point in space, and the last one is what you divide by. Which point is ${f(vecOf([...p, w]))}?`;
  return vector(ask, right, withoutRows([p, mixed(1, p, -1, [w, w, w]), times(w, p)], right), `Divide the first three numbers by ${w}.`);
}

function macNetwork(rng) {
  const four = [0, 1, 2, 3];
  const m = four.map((i) => four.map((j) => (i === j ? 0 : rng.int(0, 1))));
  const [start, end] = [rng.int(1, 4), rng.int(1, 4)];
  const [way, stops] = [m[start - 1], m.map((r) => r[end - 1])];
  const right = dotOf(way, stops);
  const ask =
    `A 1 in row ${f('i')} and column ${f('j')} means that there's a flight from ${f('i')} to ${f('j')}. ` +
    `In how many ways can you get from ${start} to ${end} with exactly two flights?`;
  return {
    prompt: `${ask}\n\n${f(gridTex(m))}`,
    right: f(String(right)),
    accept: [String(right)],
    match: 'math',
    wrong: without(four, right).map((n) => f(String(n))),
    why: `It's row ${start} times column ${end}: ${f(`${vecOf(way)} ${DOT} ${vecOf(stops)}`)}.`,
  };
}

function macFactory(rng) {
  const share = () => rng.int(1, 4);
  const m = [
    [share(), share()],
    [share(), share()],
  ];
  const x = [10 * rng.int(5, 20), 10 * rng.int(5, 20)];
  const [used, other] = [m, flipped(m)].map((t) => madeOf(t, x).map((v) => v / 10));
  const right = mixed(1, x, -1, used);
  const ask =
    `Two factories use up part of what they make, with the matrix ${f(`A = ${gridTex(m.map((r) => r.map((v) => `0.${v}`)))}`)}. ` +
    `They make ${f(vecOf(x))}. What's left for the people?`;
  const why = `The factories use up ${f(`A\\vec{x} = ${vecOf(used)}`)}, and the rest is left.`;
  return vector(ask, right, withoutRows([used, mixed(1, x, 1, used), other], right), why);
}

function macMake(rng) {
  const [share, right] = [rng.pick([1, 2, 3, 4, 5, 6]), 10 * rng.int(4, 40)];
  const left = (right * (10 - share)) / 10;
  const rest = `0.${10 - share}`;
  const why = `Of each unit, ${f(rest)} is left. So divide: ${f(`${left} ${OVER} ${rest} = ${right}`)}.`;
  const ask =
    `To make 1 unit of power, a power plant uses up 0.${share} units of its own power. ` + `How much does it have to make, so that ${left} units are left?`;
  const near = [left + Math.floor((left * share) / 10), left, left + share * 10, 2 * left];
  return length(ask, right, without(near, right), why);
}

function macBend(rng) {
  const [w, b, x] = [someTable(rng, 2, 2, 3), someRow(rng, 2, 6), someRow(rng, 2, 4)];
  if (w.every((r, i) => dotOf(r, x) + b[i] > 0)) [w[0], b[0]] = [times(-1, w[0]), -b[0]];
  const bent = (v) => v.map((p) => Math.max(0, p));
  const slid = mixed(1, madeOf(w, x), 1, b);
  const right = bent(slid);
  const ask =
    `A layer multiplies by ${f(`W = ${gridTex(w)}`)}, adds ${f(vecOf(b))}, and turns every negative number into 0. ` + `What does it make of ${f(vecOf(x))}?`;
  const near = [slid, slid.map(abs), bent(madeOf(w, x)), bent(times(-1, slid))];
  return vector(ask, right, withoutRows(near, right), `Before the bend, it's ${f(vecOf(slid))}.`);
}

/** Pairs of directions whose matrix has the determinant 1 or -1, so that whole numbers stay whole. */
// prettier-ignore
const OWN_DIRECTIONS = [[[1, 1], [1, 2]], [[2, 1], [1, 1]], [[1, 0], [2, 1]], [[3, 1], [2, 1]], [[1, 2], [1, 3]], [[2, 3], [1, 2]], [[1, 1], [0, 1]], [[1, -1], [0, 1]], [[2, -1], [-1, 1]], [[1, 3], [0, -1]]];
const crossOf = (u, v) => u[0] * v[1] - u[1] * v[0];

/** The inverse of a matrix with the determinant 1 or -1. */
function backOf([[a, b], [c, d]]) {
  const k = a * d - b * c;
  return [
    [k * d + 0, -k * b + 0],
    [-k * c + 0, k * a + 0],
  ];
}

/** Two directions that aren't parallel. */
function twoWays(rng, most) {
  const [u, v] = [someRow(rng, 2, most), someRow(rng, 2, most)];
  if (crossOf(u, v) === 0) v[0] = -v[0];
  return [u, v];
}

function basLost(rng) {
  const [p, q] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const done = [
    [1, 0, -p],
    [0, 1, -q],
  ];
  const [k, n] = [nonzero(rng, -3, 3), nonzero(rng, -2, 2)];
  const second = mixed(1, done[1], k, done[0]);
  const m = [mixed(1, done[0], n, second), second];
  const right = [p, q, 1];
  const found = `So ${f('x_3')} is free, and with ${f('x_3 = 1')}, you get ${f(`x_1 = ${p}`)} and ${f(`x_2 = ${q}`)}.`;
  const near = [
    [-p, -q, 1],
    [q, p, 1],
    [p, -q, 1],
  ];
  const ask = `Which vector with a 1 at the end does ${f(gridTex(m))} send to zero?`;
  return vector(ask, right, withoutRows(near, right), `The reduced form is ${f(gridTex(done))}. ${found}`);
}

function basGone(rng) {
  const [u, v, right, b, c] = [nonzero(rng, -3, 3), rng.pick([-1, 1]), nonzero(rng, -6, 6), nonzero(rng, -5, 5), nonzero(rng, -3, 3)];
  const a = -v * (b * right + c * u) + 0;
  const why = `The dot product with the row has to be 0: ${f(`${a * v + 0}${tailTerm(b, 'k')}${tailTerm(c * u, '')} = 0`)}.`;
  const ask = `For which ${f('k')} does the machine ${f(gridTex([[a, b, c]]))} send ${f(vecOf([v, 'k', u]))} to zero?`;
  return length(ask, right, without([-right, b, u, right * b, a + c], right), why);
}

function basSolutions(rng) {
  const [p, n, k] = [someRow(rng, 3, 5), [1, ...someRow(rng, 2, 4)], nonzero(rng, -4, 4)];
  if (rng.int(0, 1)) n[0] = -1;
  const right = mixed(1, p, k, n);
  const why = `All solutions are ${f(`${vecOf(p)} + c ${vecOf(n)}`)}. For the first number ${right[0]}, ${f('c')} is ${k}.`;
  const start = `${f(vecOf(p))} solves the system ${f('A\\vec{x} = \\vec{b}')}, and ${f(vecOf(n))} spans the nullspace of ${f('A')}.`;
  const near = [mixed(1, p, -k, n), mixed(k, n, 0, p), [right[0], p[1], p[2]]];
  return vector(`${start} Which solution has the first number ${right[0]}?`, right, withoutRows(near, right), why);
}

function basReach(rng) {
  const [a, b, p, x, y] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), rng.int(0, 3), nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const m = [
    [1, 0],
    [p, 1],
    [a, b],
  ];
  const goal = [x, p * x + y];
  const right = a * x + b * y;
  const mix = f(`${x} ${DOT} ${inBrackets(a)} ${plusPart(y, inBrackets(b))} = ${right}`);
  const why = `The first two rows say that you need ${x} times the first column and ${y} times the second one: ${mix}.`;
  const near = [-right, a + b, a * goal[0] + b * goal[1], a * x - b * y, a * y + b * x].map((v) => v + 0);
  return length(`For which ${f('k')} is ${f(vecOf([...goal, 'k']))} in the column space of ${f(gridTex(m))}?`, right, without(near, right), why);
}

function basFlat(rng) {
  const [a, b, c] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6), rng.pick([-3, -2, 2, 3, 4])];
  const right = c * a;
  const parallel = `They're parallel if the second one is a multiple of the first one.`;
  const why = `${parallel} ${f(String(c * b))} is ${c} times ${b}, so ${f(`k = ${c} ${DOT} ${inBrackets(a)} = ${right}`)}.`;
  const ask = `For which ${f('k')} are ${f(vecOf([a, b]))} and ${f(vecOf(['k', c * b]))} **not** a basis of the plane?`;
  return length(ask, right, without([-right, a, c, a + c, c * b], right), why);
}

function basPlane(rng) {
  const [a, b, y, z] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), rng.int(-3, 3), nonzero(rng, -3, 3)];
  const right = -(a * y + b * z) + 0;
  const equation = `x${tailTerm(a, 'y')}${tailTerm(b, 'z')} = 0`;
  const why = `Put it into the equation: ${f(`k${tailTerm(a * y + 0, '')}${tailTerm(b * z, '')} = 0`)}.`;
  const near = [-right, a * y - b * z, a + b, -a - b, y + z].map((v) => v + 0);
  return length(`For which ${f('k')} does ${f(vecOf(['k', y, z]))} lie in the subspace ${f(equation)}?`, right, without(near, right), why);
}

/** A matrix with the rank r: r independent rows, and mixes of them. */
function tallOrFlat(rng, r, rows, wide) {
  const first = Array.from({ length: r }, (_, i) => {
    const row = [];
    for (let j = 0; j < wide; j++) row.push(j === i ? 1 : j < r ? 0 : rng.int(-3, 3));
    return row;
  });
  if (r === 1)
    return Array.from({ length: rows }, () => {
      const k = nonzero(rng, -3, 3);
      return first[0].map((v) => k * v + 0);
    });
  const out = [first[0], mixed(1, first[1], rng.int(1, 2), first[0])];
  if (r === 3) out.push(mixed(1, first[2], rng.int(1, 2), first[1]));
  while (out.length < rows) out.push(mixed(rng.int(1, 2), out[0], rng.pick([-1, 1, 2]), out[1]));
  return out;
}

function basKeep(rng) {
  const r = rng.int(1, 3);
  const vs = tallOrFlat(rng, r, 4, 3);
  const words = [
    "they're all multiples of the first one",
    "two of them aren't parallel, and the others are mixes of these two",
    "three of them are independent, and in space, there can't be more",
  ][r - 1];
  return {
    prompt: `How many vectors does a basis of the span of these four have?\n\n${f(vs.map(vecOf).join(', '))}`,
    right: f(String(r)),
    accept: [String(r)],
    match: 'math',
    wrong: [1, 2, 3, 4].filter((n) => n !== r).map((n) => f(String(n))),
    why: `It's ${r}, because ${words}.`,
  };
}

function basFree(rng) {
  const r = rng.int(1, 3);
  const m = tallOrFlat(rng, r, 3, 5);
  const right = 5 - r;
  const why = `The rank is ${r}, and there are 5 columns: ${f(`5 - ${r} = ${right}`)}.`;
  return length(`What's the dimension of the nullspace of ${f(gridTex(m))}?`, right, without([r, 5, right - 1, right + 1], right), why);
}

function basCount(rng) {
  const [which, a, b] = [rng.int(0, 4), rng.int(2, 6), rng.int(2, 6)];
  const above = (a * (a - 1)) / 2;
  const [what, right, why] = [
    [`all matrices with ${a} rows and ${b} columns`, a * b, `You can choose ${f(`${a} ${DOT} ${b}`)} numbers.`],
    [`all symmetric matrices with ${a} rows and ${a} columns`, a + above, `You can choose the ${a} numbers on the diagonal and the ${above} above it.`],
    [
      `all polynomials of degree ${a + b} or less`,
      a + b + 1,
      `There's a number in front of each power, and the plain number counts, too: ${f(`${a + b} + 1`)}.`,
    ],
    [`all diagonal matrices with ${a} rows and ${a} columns`, a, 'Only the numbers on the diagonal can be chosen.'],
    [
      `all polynomials of degree ${a + b} or less that are 0 at ${f('x = 1')}`,
      a + b,
      `The space of all of them has the dimension ${a + b + 1}, and one equation takes one direction away.`,
    ],
  ][which];
  return length(`What's the dimension of the space of ${what}?`, right, without([a + b, a * b, a * a, a, a + b + 1, 2 * a], right), why);
}

function basBalance(rng) {
  const [r, lost, rows] = [rng.int(1, 6), rng.int(1, 6), rng.int(0, 3)];
  const [m, n, back] = [r + rows, r + lost, rng.int(0, 1)];
  const [right, other] = back ? [r, lost] : [lost, r];
  const ask = back
    ? `A matrix has ${m} rows and ${n} columns, and its nullspace has the dimension ${lost}. What's its rank?`
    : `A matrix has ${m} rows, ${n} columns and the rank ${r}. What's the dimension of its nullspace?`;
  const why = `The rank and what's lost add up to the number of columns: ${f(`${n} - ${other} = ${right}`)}.`;
  return length(ask, right, without([m, n, rows, r, lost, n + m], right), why);
}

function basLeast(rng) {
  const [m, right] = [rng.int(2, 9), rng.int(1, 8)];
  const n = m + right;
  const ask = `A system has ${m} equations with 0 on the right side and ${n} letters. What's the smallest dimension that the space of its solutions can have?`;
  const why = `The rank is at most ${m}, and the other letters are free: ${f(`${n} - ${m} = ${right}`)}.`;
  return length(ask, right, without([n, m, right + 1, 0, n + m], right), why);
}

function basRooms(rng) {
  const [r, up, side, which] = [rng.int(1, 5), rng.int(1, 4), rng.int(1, 4), rng.int(0, 3)];
  const [m, n] = [r + up, r + side];
  const [name, right, why] = [
    ['row space', r, "It's the rank."],
    ['column space', r, "It's the rank, as for the rows."],
    ['nullspace', side, `The nullspace is at the entrance: ${f(`${n} - ${r} = ${side}`)}.`],
    [`nullspace of ${f('A^T')}`, up, `${f('A^T')} has ${m} columns and the same rank: ${f(`${m} - ${r} = ${up}`)}.`],
  ][which];
  const ask = `${f('A')} has ${m} rows, ${n} columns and the rank ${r}. What's the dimension of the ${name}?`;
  return length(ask, right, without([m, n, r, up, side, m + n], right), why);
}

function basCoords(rng) {
  const [u, v] = twoWays(rng, 4);
  const right = someRow(rng, 2, 4);
  const goal = mixed(right[0], u, right[1], v);
  const why = `Mix it from the basis: ${f(`${right[0]} ${DOT} ${vecOf(u)} ${plusPart(right[1], vecOf(v))} = ${vecOf(goal)}`)}.`;
  const near = [[right[1], right[0]], goal, times(-1, right), [right[0], -right[1]]];
  return vector(`What are the coordinates of ${f(vecOf(goal))} in the basis ${f(vecOf(u))} and ${f(vecOf(v))}?`, right, withoutRows(near, right), why);
}

function basUsual(rng) {
  const [u, v] = twoWays(rng, 5);
  const c = someRow(rng, 2, 5);
  const right = mixed(c[0], u, c[1], v);
  const why = `The coordinates are the weights: ${f(`${c[0]} ${DOT} ${vecOf(u)} ${plusPart(c[1], vecOf(v))} = ${vecOf(right)}`)}.`;
  const ask = `The basis is ${f(vecOf(u))} and ${f(vecOf(v))}. Which usual vector has the coordinates ${f(vecOf(c))} in it?`;
  return vector(ask, right, withoutRows([mixed(c[1], u, c[0], v), mixed(1, u, 1, v), mixed(c[0], u, -c[1], v)], right), why);
}

function basStairs(rng) {
  const right = someRow(rng, 3, 6);
  const [a, b, c] = right;
  const goal = [a + b + c, b + c, c];
  const [middle, top] = [f(`${b + c} - ${inBrackets(c)} = ${b}`), f(`${goal[0]} - ${inBrackets(goal[1])} = ${a}`)];
  const why = `From the bottom up: the last number gives ${c}, the middle one ${middle}, and the first one ${top}.`;
  const ask = `What are the coordinates of ${f(vecOf(goal))} in the basis ${f('(1, 0, 0)')}, ${f('(1, 1, 0)')} and ${f('(1, 1, 1)')}?`;
  return vector(ask, right, withoutRows([goal, [c, b, a], [a, b + c, c], [a + b, b, c]], right), why);
}

function basDictionary(rng) {
  const vs = rng.pick(OWN_DIRECTIONS);
  const p = flipped(vs);
  const right = backOf(p);
  const why = `The basis vectors are the columns of ${f(`P = ${gridTex(p)}`)}, and that translates to the usual coordinates. You need its inverse.`;
  const ask = `Which matrix turns the usual coordinates into the coordinates in the basis ${f(vecOf(vs[0]))} and ${f(vecOf(vs[1]))}?`;
  return tables(ask, right, [p, flipped(right), vs, scaled(right, -1)], why);
}

function basTranslate(rng) {
  const [u, v] = twoWays(rng, 3);
  const [vs, c] = [rng.pick(OWN_DIRECTIONS), someRow(rng, 2, 4)];
  const usual = mixed(c[0], u, c[1], v);
  const right = madeOf(backOf(flipped(vs)), usual);
  const people = `Anna uses the basis ${f(vecOf(u))} and ${f(vecOf(v))}, and Ben uses ${f(vecOf(vs[0]))} and ${f(vecOf(vs[1]))}.`;
  const mix = f(`${right[0]} ${DOT} ${vecOf(vs[0])} ${plusPart(right[1], vecOf(vs[1]))}`);
  const why = `In the usual numbers, it's ${f(vecOf(usual))}. For Ben, that's ${mix}.`;
  const near = [usual, [right[1], right[0]], madeOf(flipped(vs), usual), madeOf(flipped(vs), c)];
  return vector(`${people} Anna's coordinates of a point are ${f(vecOf(c))}. What are Ben's?`, right, withoutRows(near, right), why);
}

function basSame(rng) {
  const [vs, right] = [rng.pick(OWN_DIRECTIONS), someTable(rng, 2, 2, 4)];
  if (rng.int(0, 1)) right[0][1] = right[1][0] = 0;
  const p = flipped(vs);
  const m = gridTimes(gridTimes(p, right), backOf(p));
  const [one, two] = vs.map((v) => madeOf(m, v));
  const [first, second] = vs.map((v) => f(vecOf(v)));
  const why = `${first} goes to ${f(vecOf(one))}, and ${second} to ${f(vecOf(two))}. Their coordinates in the basis are the columns.`;
  const near = [flipped(right), flipped([one, two]), gridTimes(gridTimes(backOf(p), right), p), [right[1], right[0]]];
  return tables(`What does the machine ${f(gridTex(m))} look like in the basis ${first} and ${second}?`, right, near, why);
}

function basTrace(rng) {
  let [p, right, b, k] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6), nonzero(rng, -3, 3), nonzero(rng, -2, 2)];
  if (right === p) right = -p;
  const m = [
    [p + k * b, b],
    [k * (right - p) - k * k * b, right - k * b],
  ];
  const other = gridTex([
    [p, 0],
    [0, 'k'],
  ]);
  const [sum, rest] = [f(`${m[0][0]} + ${inBrackets(m[1][1])} = ${p + right}`), f(`${p + right} - ${inBrackets(p)} = ${right}`)];
  const why = `The sum of the diagonal stays the same in every basis: ${sum}, and ${rest}.`;
  const ask = `${f(gridTex(m))} and ${f(other)} are the same machine in two different bases. What's ${f('k')}?`;
  return length(ask, right, without([m[1][1], -right, p + right, p, p * right], right), why);
}

function basPowers(rng) {
  const [u, v] = rng.pick(OWN_DIRECTIONS);
  const [s, t, c, d, n] = [rng.pick([2, 3, -2, -1]), rng.pick([1, 0, 5]), nonzero(rng, -3, 3), nonzero(rng, -3, 3), rng.int(2, 4)];
  const [start, right] = [mixed(c, u, d, v), mixed(c * s ** n, u, d * t ** n, v)];
  const mix = f(`${vecOf(start)} = ${c} ${DOT} ${vecOf(u)} ${plusPart(d, vecOf(v))}`);
  const ask = `A machine stretches ${f(vecOf(u))} by ${s} and ${f(vecOf(v))} by ${t}. What does it make of ${mix} if you use it ${n} times in a row?`;
  const parts = f(`${c} ${DOT} ${inBrackets(s)}^${n} ${DOT} ${vecOf(u)} ${plusPart(d, `${t}^${n} ${DOT} ${vecOf(v)}`)}`);
  const near = [mixed(c * s, u, d * t, v), mixed(c * s * n, u, d * t * n, v), mixed(s ** n, u, t ** n, v), times(s ** n, start)];
  return vector(ask, right, withoutRows(near, right), `Each part goes its own way: ${parts}.`);
}

function basNumbers(rng) {
  const right = someRow(rng, 3, 9);
  const gap = rng.int(0, 2);
  const known = [...right];
  right.splice(gap, 0, 0);
  const powers = ['', 'x', 'x^2', 'x^3'];
  // prettier-ignore
  const order = rng.pick([[3, 1, 0, 2], [2, 0, 3, 1], [1, 3, 2, 0], [3, 0, 2, 1]]).filter((k) => right[k]);
  const lead = right[order[0]];
  const start = `${lead < 0 ? '-' : ''}${order[0] ? inFront(abs(lead)) : abs(lead)}${powers[order[0]]}`;
  const shown = start + order.slice(1).map((k) => tailTerm(right[k], powers[k])).join(''); // prettier-ignore
  const missing = gap ? f(powers[gap]) : 'The plain number';
  const why = `Take the numbers in front of 1, ${f('x')}, ${f('x^2')} and ${f('x^3')}, one after the other. ${missing} is missing, so there's a 0.`;
  const near = [[...right].reverse(), [...known, 0], [...order.map((k) => right[k]), 0]];
  return vector(`What are the coordinates of ${f(shown)} in the basis ${f('1, x, x^2, x^3')}?`, right, withoutRows(near, right), why);
}

function basNear(rng) {
  const [a, b, c] = [nonzero(rng, -4, 4), rng.int(-6, 6), rng.int(-9, 9)];
  const right = [a + b + c, 2 * a + b, a];
  const shown = `${a === -1 ? '-' : inFront(a)}x^2${tailTerm(b, 'x')}${tailTerm(c, '')}`;
  const why = `The value at ${f('x = 1')} is ${right[0]}, the slope there is ${right[1]}, and the number in front of the square stays ${a}.`;
  const near = [
    [c, b, a],
    [a, 2 * a + b, a + b + c],
    [a + b + c, b, a],
    [c, 2 * a + b, a],
  ];
  return vector(`What are the coordinates of ${f(shown)} in the basis ${f('1, x - 1, (x - 1)^2')}?`, right, withoutRows(near, right), why);
}

function basSlope(rng) {
  const [a, b, c, d] = someRow(rng, 4, 6);
  const right = [b, 2 * c, 3 * d, 0];
  const why = `${f('x')} becomes 1, ${f('x^2')} becomes ${f('2x')} and ${f('x^3')} becomes ${f('3x^2')}. The plain number is lost.`;
  const start = `A polynomial has the coordinates ${f(vecOf([a, b, c, d]))} in the basis ${f('1, x, x^2, x^3')}.`;
  const near = [
    [b, c, d, 0],
    [0, b, 2 * c, 3 * d],
    [0, a, b, c],
    [a, 2 * b, 3 * c, 4 * d],
  ];
  return vector(`${start} What are the coordinates of its derivative?`, right, withoutRows(near, right), why);
}

function basParabola(rng) {
  const [c, b, right] = [rng.int(-6, 6), rng.int(-5, 5), nonzero(rng, -4, 4)];
  const [p, q, r] = [c, right + b + c, 4 * right + 2 * b + c];
  const why = `The steps from height to height are ${q - p} and ${r - q}. They change by ${r - 2 * q + p}, and that's twice the number.`;
  const [one, two, three] = [p, q, r].map((h, x) => f(vecOf([x, h])));
  const ask = `A parabola goes through ${one}, ${two} and ${three}. What's the number in front of ${f('x^2')}?`;
  return length(ask, right, without([2 * right, b, -right, right + b, c], right), why);
}

function basSecret(rng) {
  const [m, right, s, gap] = [nonzero(rng, -9, 9), rng.int(10, 99), rng.int(1, 4), rng.int(1, 4)];
  const [p, q] = [s, s + gap].map((x) => [x, m * x + right]);
  const [slope, height] = [f(`${over(q[1] - p[1], gap)} = ${m}`), f(`b = ${p[1]} - ${inBrackets(m)} ${DOT} ${s} = ${right}`)];
  const people = `Two people know the points ${f(vecOf(p))} and ${f(vecOf(q))} of the line.`;
  const ask = `A secret is the height of a line at ${f('x = 0')}. ${people} What's the secret?`;
  return length(ask, right, without([p[1], q[1], p[1] + m, p[1] + m * s, right + 10], right), `The slope is ${slope}, so ${height}.`);
}

function basMagic(rng) {
  const [m, a, b, which] = [rng.int(-9, 20), nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(0, 2)];
  const [p, q, r] = [m - b, m + a + b, m - a];
  const total = `The sum is three times the middle, so ${3 * m}.`;
  const [ask, right, why] = [
    [`The top row of a 3 × 3 magic square is ${f(vecOf([p, q, r]))}. What's in the middle?`, m, `The middle is a third of the sum, and the sum is ${3 * m}.`],
    [
      `A 3 × 3 magic square has ${m} in the middle and ${p} in the top left corner. What's in the bottom right corner?`,
      m + b,
      `${total} The diagonal needs ${f(`${3 * m} - ${inBrackets(m)} - ${inBrackets(p)} = ${m + b}`)}.`,
    ],
    [
      `A 3 × 3 magic square starts with ${p} and ${q} in the top row, and it has ${m} in the middle. What's in the top right corner?`,
      r,
      `${total} The row needs ${f(`${3 * m} - ${inBrackets(p)} - ${inBrackets(q)} = ${r}`)}.`,
    ],
  ][which];
  return length(ask, right, without([3 * m, m, p, q, m - b - a, m + a], right), why);
}

function basHeal(rng) {
  const said = [0, 0, 0, 0].map(() => rng.int(0, 1));
  const right = rng.int(1, 7);
  const [x, y, z, w] = said;
  const word = [(x + y + w) % 2, (x + z + w) % 2, x, (y + z + w) % 2, y, z, w];
  word[right - 1] = 1 - word[right - 1];
  // prettier-ignore
  const odd = [[4, 5, 6, 7], [2, 3, 6, 7], [1, 3, 5, 7]].map((places) => places.reduce((n, k) => n + word[k - 1], 0) % 2);
  const rule = 'In a code word, the number of ones is even at the places 4, 5, 6, 7, at the places 2, 3, 6, 7 and at the places 1, 3, 5, 7.';
  return {
    prompt: `Seven digits arrive: **${word.join('')}**. ${rule} One digit has flipped. At which place?`,
    right: f(String(right)),
    accept: [String(right)],
    match: 'math',
    wrong: [1, 2, 3, 4, 5, 6, 7].filter((k) => k !== right).map((k) => f(String(k))),
    why: `The remainders of the three counts are ${odd[0]}, ${odd[1]} and ${odd[2]}, and in binary, ${odd.join('')} is ${right}.`,
  };
}

function basThin(rng) {
  const [m, n, r] = [100 * rng.int(2, 9), 100 * rng.int(2, 9), 5 * rng.int(1, 6)];
  const right = r * (m + n);
  const why = `${f('C')} has ${f(`${m} ${DOT} ${r}`)} numbers, and ${f('R')} has ${f(`${r} ${DOT} ${n}`)}.`;
  const start = `A table has ${m} rows, ${n} columns and the rank ${r}. You write it as ${f('CR')}, with the needed columns in ${f('C')}.`;
  const ask = `${start} How many numbers do ${f('C')} and ${f('R')} have together?`;
  return length(ask, right, without([m * n, r * m, r * n, r * m * n, m + n + r], right), why);
}

function basRankOne(rng) {
  const [a, b, c, k] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5), nonzero(rng, -5, 5), rng.pick([-3, -2, 2, 3, 4])];
  const right = k * c;
  const why = `The second row is ${k} times the first one: ${f(`${k} ${DOT} ${inBrackets(c)} = ${right}`)}.`;
  const m = [
    [a, b, c],
    [k * a, k * b, 'k'],
  ];
  return length(`For which ${f('k')} does ${f(gridTex(m))} have the rank 1?`, right, without([-right, c, k, c + k, k * a + k * b], right), why);
}

/** Three directions in space that are perpendicular to each other. */
// prettier-ignore
const SQUARE_CORNERS = [
  [[1, 1, 0], [1, -1, 1], [1, -1, -2]], [[1, 1, 1], [1, -1, 0], [1, 1, -2]], [[2, 1, 2], [1, 2, -2], [2, -2, -1]], [[1, 0, 1], [0, 1, 0], [1, 0, -1]],
  [[1, 2, -1], [1, 0, 1], [1, -1, -1]], [[2, 1, 0], [1, -2, 1], [1, -2, -5]],
];
/** Vectors whose length comes out even, with their length at the end. */
// prettier-ignore
const EVEN_LENGTHS = [[3, 4, 5], [4, 3, 5], [5, 12, 13], [12, 5, 13], [8, 15, 17], [1, 2, 2, 3], [2, 1, 2, 3], [2, 3, 6, 7], [6, 2, 3, 7], [1, 4, 8, 9], [4, 4, 7, 9]];
/** Directions in the plane with short numbers. */
// prettier-ignore
const SHORT_WAYS = [[1, 1], [2, 1], [1, 2], [3, 1], [1, 3], [2, 3], [3, 2], [1, -1], [2, -1], [1, -2], [3, -1]];

/** Three perpendicular directions, in any of three orders. */
function cornerOf(rng) {
  const [k, vs] = [rng.int(0, 2), rng.pick(SQUARE_CORNERS)];
  return [...vs.slice(k), ...vs.slice(0, k)];
}
/** The direction that's perpendicular to one in the plane. */
const acrossFrom = (v) => [-v[1], v[0]];

function prpAngle(rng) {
  const [u, v, s] = [someRow(rng, 2, 6), someRow(rng, 2, 6), rng.pick([-1, 1])];
  const rest = dotOf(u, v);
  const right = -s * rest;
  const why = `The dot product has to be 0: ${f(`${s < 0 ? '-' : ''}k${tailTerm(rest, '')} = 0`)}.`;
  const ask = `For which ${f('k')} are ${f(vecOf(['k', ...u]))} and ${f(vecOf([s, ...v]))} orthogonal?`;
  return length(ask, right, without([-right, u[0] * v[1] + u[1] * v[0], right + s, u[0] + v[0], u[0] * v[0]], right), why);
}

function prpCoords(rng) {
  const u = rng.pick(SHORT_WAYS);
  const [v, right] = [acrossFrom(u), someRow(rng, 2, 5)];
  const [goal, size] = [mixed(right[0], u, right[1], v), dotOf(u, u)];
  const [one, two] = [u, v].map((w, k) => f(`${over(dotOf(goal, w), size)} = ${right[k]}`));
  const why = `The two are perpendicular, so each coordinate is a dot product: ${one} and ${two}.`;
  const near = [[right[1], right[0]], [dotOf(goal, u), dotOf(goal, v)], [right[0], -right[1]], goal];
  return vector(`What are the coordinates of ${f(vecOf(goal))} in the basis ${f(vecOf(u))} and ${f(vecOf(v))}?`, right, withoutRows(near, right), why);
}

function prpOne(rng) {
  const [vs, c, which] = [cornerOf(rng), someRow(rng, 3, 4), rng.int(0, 2)];
  const goal = mixed(1, mixed(c[0], vs[0], c[1], vs[1]), c[2], vs[2]);
  const [right, top, size] = [c[which], dotOf(goal, vs[which]), dotOf(vs[which], vs[which])];
  const place = ['first', 'second', 'third'][which];
  const [one, two, three] = vs.map((v) => f(vecOf(v)));
  const ask = `${one}, ${two} and ${three} are orthogonal. What's the **${place}** coordinate of ${f(vecOf(goal))} in this basis?`;
  const why = `You only need this one vector. The dot products are ${top} and ${size}: ${f(`${over(top, size)} = ${right}`)}.`;
  return length(ask, right, without([top, -right, c[(which + 1) % 3], c[(which + 2) % 3], size], right), why);
}

function prpLong(rng) {
  const picked = rng.pick(EVEN_LENGTHS);
  const [v, right] = [picked.slice(0, -1), picked.at(-1)];
  const signs = v.slice(1).map(() => rng.pick([-1, 1]));
  const arrows = ['u', 'v', 'w'].slice(0, v.length).map((name) => `\\vec{${name}}`);
  const rest = signs.map((s, k) => ` ${s < 0 ? '-' : '+'} ${inFront(v[k + 1])}${arrows[k + 1]}`).join('');
  const names = arrows.map(f);
  const squares = v.map((k) => `${k}^2`).join(' + ');
  const ask = `${names.slice(0, -1).join(', ')} and ${names.at(-1)} are orthonormal. How long is ${f(`${inFront(v[0])}${arrows[0]}${rest}`)}?`;
  const why = `Right angles and the length 1, so Pythagoras is enough: ${f(`${ROOT}{${squares}} = ${right}`)}.`;
  return length(ask, right, without([totalOf(v), right * right, right + 1, Math.max(...v), right - 1], right), why);
}

function prpNearest(rng) {
  const [a, t, s] = [rng.pick(SHORT_WAYS), nonzero(rng, -4, 4), nonzero(rng, -3, 3)];
  const n = acrossFrom(a);
  const [w, right, size, left] = [mixed(t, a, s, n), times(t, a), dotOf(a, a), times(s, n)];
  const shadow = f(`${over(t * size, size)} ${DOT} ${vecOf(a)} = ${vecOf(right)}`);
  const why = `It's the shadow: ${shadow}. What's left, ${f(vecOf(left))}, is perpendicular to the line.`;
  const ask = `Which point on the line through the origin along ${f(vecOf(a))} is nearest to ${f(vecOf(w))}?`;
  return vector(ask, right, withoutRows([left, times(t + 1, a), times(t - 1, a), mixed(t, a, -s, n)], right), why);
}

function prpNearestSpace(rng) {
  const [a, n] = cornerOf(rng);
  const [t, s] = [nonzero(rng, -4, 4), nonzero(rng, -3, 3)];
  const [w, right, size] = [mixed(t, a, s, n), times(t, a), dotOf(a, a)];
  const why = `The dot products are ${t * size} and ${size}, so it's ${t} times ${f(vecOf(a))}.`;
  const ask = `What's the shadow of ${f(vecOf(w))} on the line through the origin along ${f(vecOf(a))}?`;
  return vector(ask, right, withoutRows([times(s, n), times(t + 1, a), times(-t, a), mixed(t, a, -s, n)], right), why);
}

function prpDistance(rng) {
  const [p, q, h] = rng.pick(EVEN_LENGTHS.slice(0, 5));
  const a = rng.int(0, 1) ? [p, q] : [q, -p];
  const [t, s] = [nonzero(rng, -2, 2), nonzero(rng, -3, 3)];
  const n = acrossFrom(a);
  const [w, right] = [mixed(t, a, s, n), abs(s) * h];
  const why = `The nearest point is ${f(vecOf(times(t, a)))}, and what's left is ${f(vecOf(times(s, n)))} with the length ${right}.`;
  const ask = `How far is ${f(vecOf(w))} from the line through the origin along ${f(vecOf(a))}?`;
  return length(ask, right, without([abs(t) * h, h, right * h, abs(s), right + h], right), why);
}

function prpBeside(rng) {
  const [a, start, t, s] = [rng.pick(SHORT_WAYS), someRow(rng, 2, 5), nonzero(rng, -3, 3), nonzero(rng, -3, 3)];
  const n = acrossFrom(a);
  const [moved, shade] = [mixed(t, a, s, n), times(t, a)];
  const [w, right] = [mixed(1, start, 1, moved), mixed(1, start, 1, shade)];
  const slide = `Slide the line to the origin: ${f(vecOf(w))} becomes ${f(vecOf(moved))}, its shadow is ${f(vecOf(shade))}, and then slide back.`;
  const ask = `Which point on the line through ${f(vecOf(start))} along ${f(vecOf(a))} is nearest to ${f(vecOf(w))}?`;
  return vector(ask, right, withoutRows([shade, mixed(1, start, t + 1, a), mixed(1, start, -t, a), mixed(1, start, s, n)], right), slide);
}

function prpPlane(rng) {
  const [u, v, n] = cornerOf(rng);
  const [c, s] = [someRow(rng, 2, 3), nonzero(rng, -3, 3)];
  const right = mixed(c[0], u, c[1], v);
  const w = mixed(1, right, s, n);
  const [one, two] = [f(vecOf(u)), f(vecOf(v))];
  const sum = f(`${c[0]} ${DOT} ${vecOf(u)} ${plusPart(c[1], vecOf(v))} = ${vecOf(right)}`);
  const near = [times(c[0], u), times(c[1], v), times(s, n), mixed(1, right, -s, n)];
  const ask = `Which point in the span of ${one} and ${two} is nearest to ${f(vecOf(w))}?`;
  return vector(ask, right, withoutRows(near, right), `${one} and ${two} are perpendicular, so add the two shadows: ${sum}.`);
}

function prpFromPlane(rng) {
  let [u, v, n] = cornerOf(rng);
  if (n[0] < 0) n = times(-1, n);
  const [c, s] = [someRow(rng, 2, 2), nonzero(rng, -3, 3)];
  const right = mixed(c[0], u, c[1], v);
  const w = mixed(1, right, s, n);
  let shown = n[0] ? `${inFront(n[0])}x` : '';
  for (const [k, name] of [
    [n[1], 'y'],
    [n[2], 'z'],
  ])
    // prettier-ignore
    if (k) shown += shown ? tailTerm(k, name) : `${k < 0 ? '-' : ''}${inFront(abs(k))}${name}`;
  const why = `${f(vecOf(n))} is perpendicular to the plane. The shadow on it is ${f(vecOf(times(s, n)))}, so take that away.`;
  const near = [times(s, n), mixed(1, right, 2 * s, n), mixed(1, right, -s, n), times(-1, right)];
  return vector(`Which point of the plane ${f(`${shown} = 0`)} is nearest to ${f(vecOf(w))}?`, right, withoutRows(near, right), why);
}

function prpLeft(rng) {
  const [u, n] = cornerOf(rng);
  const [t, s] = [nonzero(rng, -3, 3), nonzero(rng, -2, 2)];
  const [w, right, size] = [mixed(t, u, s, n), times(s, n), dotOf(u, u)];
  const shadow = f(`${over(t * size, size)} ${DOT} ${vecOf(u)} = ${vecOf(times(t, u))}`);
  const ask = `You straighten ${f(vecOf(u))} and ${f(vecOf(w))}, in this order. What's left of the second vector?`;
  const near = [times(t, u), mixed(1, w, -1, u), mixed(1, w, t, u), times(-1, right)];
  return vector(ask, right, withoutRows(near, right), `The shadow is ${shadow}. Take it away from ${f(vecOf(w))}.`);
}

function prpThird(rng) {
  const [u, v, n] = cornerOf(rng);
  const [k, c, s] = [rng.pick([-1, 1, 2]), someRow(rng, 2, 2), nonzero(rng, -2, 2)];
  const [second, right] = [mixed(1, v, k, u), times(s, n)];
  const w = mixed(1, mixed(c[0], u, c[1], v), s, n);
  const [one, two] = [f(`${c[0]} ${DOT} ${vecOf(u)}`), f(`${c[1]} ${DOT} ${vecOf(v)}`)];
  const why = `The second one becomes ${f(vecOf(v))}. From the third one, take away ${one} and ${two}.`;
  const start = `You straighten ${f(vecOf(u))}, ${f(vecOf(second))} and ${f(vecOf(w))}, in this order, without changing any lengths to 1.`;
  const near = [v, mixed(1, w, -c[0], u), mixed(1, w, -c[1], v), times(-1, right)];
  return vector(`${start} What does the **third** one become?`, right, withoutRows(near, right), why);
}

/** A turn or a mirror with fractions: the numbers above, and the number below. */
function wholeOver(rng) {
  const [p, up, h] = rng.pick(EVEN_LENGTHS.slice(0, 5));
  const [q, s] = [up * rng.pick([-1, 1]), rng.pick([-1, 1])];
  return [
    [
      [p, -s * q],
      [q, s * p],
    ],
    h,
  ];
}

function prpMissing(rng) {
  const [m, h] = wholeOver(rng);
  const right = m[0][1];
  const why = `The columns have to be perpendicular: ${f(`${m[0][0]}k${tailTerm(m[1][0] * m[1][1], '')} = 0`)}.`;
  const ask = `For which ${f('k')} does ${f(`${over(1, h)} ${gridTex([[m[0][0], 'k'], m[1]])}`)} keep all lengths?`;
  return length(ask, right, without([-right, m[0][0], m[1][1], -m[0][0], h], right), why);
}

function prpUndo(rng) {
  const [m, h] = wholeOver(rng);
  const right = flipped(m);
  const near = [
    m,
    scaled(right, -1),
    [m[1], m[0]],
    [
      [m[1][1], m[0][1]],
      [m[1][0], m[0][0]],
    ],
  ];
  const ask = `The inverse of ${f(`${over(1, h)} ${gridTex(m)}`)} is ${f(over(1, h))} times a matrix. Which one?`;
  return tables(ask, right, near, 'The columns are orthonormal, so the transpose is the inverse: swap rows and columns.');
}

function prpKeeps(rng) {
  const picked = rng.pick(EVEN_LENGTHS);
  const h = picked.at(-1);
  const v = picked.slice(0, -1).map((p) => rng.pick([-1, 1]) * p);
  const start = `${f('Q')} has orthonormal columns and as many rows.`;
  if (rng.int(0, 1)) {
    const near = [h * h, totalOf(v.map(abs)), h + 1, 1, 0];
    return length(`${start} How long is ${f(`Q ${vecOf(v)}`)}?`, h, without(near, h), `It keeps lengths: ${f(`${ROOT}{${dotOf(v, v)}} = ${h}`)}.`);
  }
  const w = someRow(rng, v.length, 5);
  const right = dotOf(v, w);
  const ask = `${start} What's the dot product of ${f(`Q ${vecOf(v)}`)} and ${f(`Q ${vecOf(w)}`)}?`;
  return length(ask, right, without([0, -right, right + h, h, 1], right), `It keeps dot products, so work it out without ${f('Q')}: ${right}.`);
}

function prpTriangle(rng) {
  const [p, q, h] = rng.pick(EVEN_LENGTHS.slice(0, 2));
  const [a, b, c] = [rng.int(1, 3), nonzero(rng, -3, 3), rng.int(1, 3)];
  // prettier-ignore
  const [m, right] = [[[p * a, p * b - q * c], [q * a, q * b + p * c]], [[h * a, h * b], [0, h * c]]];
  // prettier-ignore
  const near = [[[h * a, 0], [h * b, h * c]], [[p, -q], [q, p]], [[h * a, h * b], [0, 1]], [[a, b], [0, c]]];
  const second = `The second one has the dot product ${h * b} with the first direction, and what's left of it has the length ${h * c}.`;
  const start = `Write ${f(gridTex(m))} as ${f('QR')}, with orthonormal columns in ${f('Q')} and positive numbers on the diagonal of the triangle ${f('R')}.`;
  return tables(`${start} What's ${f('R')}?`, right, near, `The first column has the length ${h * a}. ${second}`);
}

function prpSolve(rng) {
  const [a, b, c, right] = [rng.int(1, 5), nonzero(rng, -5, 5), rng.int(2, 5), someRow(rng, 2, 6)];
  const [x, y] = right;
  const goal = [a * x + b * y, c * y];
  // prettier-ignore
  const start = `${f('A = QR')} with ${f(`R = ${gridTex([[a, b], [0, c]])}`)} and ${f(`Q^T\\vec{b} = ${vecOf(goal)}`)}.`;
  const first = f(`${inFront(a)}x_1${tailTerm(b * y, '')} = ${goal[0]}`);
  const why = `Solve ${f('R\\vec{x} = Q^T\\vec{b}')} from the bottom up: ${f(`${c}x_2 = ${goal[1]}`)} gives ${y}, and then ${first} gives ${x}.`;
  const near = [[y, x], goal, [goal[0] - y, y], [-x, y]]; // prettier-ignore
  return vector(`${start} What's the solution of ${f('A\\vec{x} = \\vec{b}')}?`, right, withoutRows(near, right), why);
}

function prpVolume(rng) {
  const [a, b, c] = [rng.int(2, 7), rng.int(2, 7), rng.int(2, 7)];
  const [p, q, r] = someRow(rng, 3, 6);
  const right = a * b * c;
  // prettier-ignore
  const triangle = gridTex([[a, p, q], [0, b, r], [0, 0, c]]);
  const ask = `${f('A = QR')}, and ${f(`R = ${triangle}`)}. What's the volume of the box that the columns of ${f('A')} span?`;
  const product = f(`${a} ${DOT} ${b} ${DOT} ${c} = ${right}`);
  const why = `${f('Q')} keeps every volume, so only the diagonal of the triangle counts: ${product}.`;
  return length(ask, right, without([a + b + c, right + p, a * b, b * c, right * 2], right), why);
}

function prpMean(rng) {
  const [right, gaps] = [rng.int(20, 90), someRow(rng, 3, 6)];
  const values = [...gaps.map((g) => right + g), right - totalOf(gaps)];
  const sorted = [...values].sort((p, q) => p - q);
  const why = `The best answer is the mean: ${f(`${over(totalOf(values), 4)} = ${right}`)}.`;
  const start = `You measure the same length four times: ${values.slice(0, 3).join(', ')} and ${values[3]} mm.`;
  const ask = `${start} Which ${f('x')} makes the sum of the squares of the four gaps as small as possible?`;
  return length(ask, right, without([sorted[1], sorted[2], sorted[3], sorted[0], right - 1], right), why);
}

function prpScale(rng) {
  const [a, b, k] = [rng.int(10, 60), rng.int(10, 60), nonzero(rng, -3, 3)];
  const [c, right] = [a + b + 3 * k, [a + k, b + k]];
  const word = k > 0 ? 'too much' : 'too little';
  const systems = `Or solve ${f(`2x + y = ${a + c}`)} and ${f(`x + 2y = ${b + c}`)}.`;
  const why = `Together, it's ${3 * abs(k)} g ${word}. That's shared by three measurements, ${abs(k)} g for each. ${systems}`;
  const start = `A letter weighs ${a} g, another one ${b} g, and both together ${c} g. That can't be right.`;
  const near = [
    [a, b],
    [a + 3 * k, b],
    [a, b + 3 * k],
    [a - k, b - k],
    [a + 2 * k, b + 2 * k],
  ];
  return vector(`${start} What are the best two weights by least squares?`, right, withoutRows(near, right), why);
}

function prpProducts(rng) {
  const m = someTable(rng, 3, 2, 4);
  const [u, v] = flipped(m);
  const [p, q, r] = [dotOf(u, u), dotOf(u, v), dotOf(v, v)];
  // prettier-ignore
  const near = [[[p, 0], [0, r]], [[q, r], [p, q]], [[p, -q], [-q, r]], [[totalOf(u), q], [q, totalOf(v)]]];
  const why = `The entries are the dot products of the columns: ${p}, ${q} and ${r}.`;
  // prettier-ignore
  return tables(`What's ${f('A^T A')} for ${f(`A = ${gridTex(m)}`)}?`, [[p, q], [q, r]], near, why);
}

function prpGoal(rng) {
  const [m, b] = [someTable(rng, 3, 2, 4), someRow(rng, 3, 5)];
  const [u, v] = flipped(m);
  const right = [dotOf(u, b), dotOf(v, b)];
  const ask = `What's ${f('A^T\\vec{b}')} for ${f(`A = ${gridTex(m)}`)} and ${f(`\\vec{b} = ${vecOf(b)}`)}?`;
  const near = [[right[1], right[0]], times(-1, right), [0, 1].map((k) => m[k][0] * b[0] + m[k][1] * b[1]), [totalOf(u), totalOf(v)]];
  return vector(ask, right, withoutRows(near, right), `It's the dot product of each column with ${f('\\vec{b}')}.`);
}

function prpLine(rng) {
  const [c, m, s] = [rng.int(-6, 6), nonzero(rng, -5, 5), nonzero(rng, -3, 3)];
  const heights = [c + s, c + m - 2 * s, c + 2 * m + s];
  const [one, two, three] = heights.map((y, x) => f(vecOf([x, y])));
  const [first, second] = [f(`3c + 3m = ${totalOf(heights)}`), f(`3c + 5m = ${heights[1] + 2 * heights[2]}`)];
  const ask = `You fit a line ${f('y = c + mx')} to ${one}, ${two} and ${three} by least squares. What's ${f('(c, m)')}?`;
  const near = [
    [m, c],
    [heights[0], heights[1] - heights[0]],
    [heights[0], m],
    [c, m + s],
  ];
  return vector(ask, [c, m], withoutRows(near, [c, m]), `The normal equations are ${first} and ${second}.`);
}

function prpGaps(rng) {
  const [c, m, gaps] = [rng.int(-5, 5), nonzero(rng, -4, 4), [0, 0, 0, 0].map(() => rng.int(-3, 3))];
  if (gaps.every((g) => g === 0)) gaps[0] = 1;
  const points = gaps.map((g, x) => f(vecOf([x, c + m * x + g]))).join(', ');
  const [right, sum] = [dotOf(gaps, gaps), totalOf(gaps)];
  const line = f(`y = ${m < 0 ? '-' : ''}${inFront(abs(m))}x${tailTerm(c, '')}`);
  const why = `The gaps are ${gaps.slice(0, 3).join(', ')} and ${gaps[3]}. Square each one and add.`;
  const ask = `The line is ${line}, and the points are ${points}. What do the squares of the four gaps add up to?`;
  return length(ask, right, without([totalOf(gaps.map(abs)), abs(sum), right + 2, right * 2, sum ** 2], right), why);
}

function prpOrigin(rng) {
  // prettier-ignore
  const [xs, n] = rng.pick([
    [[1, 2, 2], [2, 1, -2]], [[1, 2, 3], [1, 1, -1]], [[1, 1, 2], [1, 1, -1]], [[1, 2, 3], [3, 0, -1]], [[1, 3, 4], [1, 1, -1]], [[1, 2, 4], [2, 1, -1]],
  ]);
  const [right, s] = [nonzero(rng, -5, 5), nonzero(rng, -3, 3)];
  const ys = mixed(right, xs, s, n);
  const [top, size] = [dotOf(xs, ys), dotOf(xs, xs)];
  const [one, two, three] = xs.map((x, k) => f(vecOf([x, ys[k]])));
  const why = `There's only one column, ${f(vecOf(xs))}, so it's one shadow: ${f(`${over(top, size)} = ${right}`)}.`;
  const line = `for a line ${f('y = mx')} through the origin and the points ${one}, ${two} and ${three}`;
  const ask = `Which slope ${f('m')} is the best one by least squares ${line}?`;
  return length(ask, right, without([top, -right, ys[0], right + s, right - s], right), why);
}

function prpProjector(rng) {
  const [a, b] = rng.pick(SHORT_WAYS);
  const size = a * a + b * b;
  // prettier-ignore
  const right = [[a * a, a * b], [a * b, b * b]];
  // prettier-ignore
  const near = [[[b * b, -a * b], [-a * b, a * a]], [[a * a, 0], [0, b * b]], [[a, b], [a, b]], [[a * a, -a * b], [-a * b, b * b]]];
  const ask = `The matrix that drops everything onto the line along ${f(vecOf([a, b]))} is ${f(over(1, size))} times a matrix of whole numbers. Which one?`;
  const why = `It's the column ${f(vecOf([a, b]))} times the same numbers as a row, and ${size} is the square of the length.`;
  return tables(ask, right, near, why);
}

function prpComplement(rng) {
  const [n, r] = [rng.int(5, 12), rng.int(1, 4)];
  const right = n - r;
  const ask = `A projection matrix has ${n} rows, and its diagonal adds up to ${r}. What's the dimension of the space that it sends to zero?`;
  const why = `The sum of the diagonal is the dimension of the space where everything lands. The rest is lost: ${f(`${n} - ${r} = ${right}`)}.`;
  return length(ask, right, without([r, n, right + 1, right - 1, n + r], right), why);
}

function prpShortest(rng) {
  const [v, t] = [someRow(rng, 3, 3), nonzero(rng, -4, 4)];
  v[0] = abs(v[0]);
  const [size, right] = [dotOf(v, v), times(t, v)];
  const shown = f(`${inFront(v[0])}x${tailTerm(v[1], 'y')}${tailTerm(v[2], 'z')} = ${t * size}`);
  const why = `It's a multiple of the row ${f(vecOf(v))}, and ${f(`t ${DOT} ${size} = ${t * size}`)} gives ${f(`t = ${t}`)}.`;
  const near = [v, times(-t, v), [t * size, 0, 0], times(t + 1, v), times(t - 1, v)];
  return vector(`What's the shortest solution ${f('(x, y, z)')} of ${shown}?`, right, withoutRows(near, right), why);
}

function prpWaste(rng) {
  const [u, v, n] = cornerOf(rng);
  const [c, s] = [someRow(rng, 2, 2), nonzero(rng, -3, 3)];
  const right = mixed(c[0], u, c[1], v);
  const p = mixed(1, right, s, n);
  const start = `${f(vecOf(p))} solves a system, and ${f(vecOf(n))} spans the nullspace of its matrix.`;
  const near = [mixed(1, right, -s, n), times(s, n), mixed(1, right, 2 * s, n), mixed(1, p, -1, n)];
  const why = `Take away the part in the nullspace, the shadow ${f(vecOf(times(s, n)))}.`;
  return vector(`${start} What's the shortest solution?`, right, withoutRows(near, right), why);
}

function prpFlip(rng) {
  const [v, n] = cornerOf(rng);
  const [t, s] = [nonzero(rng, -3, 3), nonzero(rng, -3, 3)];
  const [w, right] = [mixed(t, v, s, n), mixed(-t, v, s, n)];
  const why = `The shadow on ${f(vecOf(v))} is ${f(vecOf(times(t, v)))}. Take it away twice.`;
  const ask = `${f(vecOf(v))} sticks straight out of a mirror through the origin. Where does the mirror send ${f(vecOf(w))}?`;
  return vector(ask, right, withoutRows([times(s, n), times(-1, right), times(-1, w), mixed(-2 * t, v, s, n)], right), why);
}

function prpAim(rng) {
  const picked = rng.pick(EVEN_LENGTHS);
  const h = picked.at(-1);
  const [first, ...rest] = picked.slice(0, -1).map((p) => rng.pick([-1, 1]) * p);
  const [a, right, goal] = [f(vecOf([first, ...rest])), [first - h, ...rest], [h, ...rest.map(() => 0)]];
  const why = `The mirror keeps the length, so the goal is ${f(vecOf(goal))}. The way from there to ${a} sticks straight out of the mirror.`;
  const ask = `A mirror sends ${a} onto the positive x-axis. Take the vector less its goal. What do you get?`;
  return vector(ask, right, withoutRows([goal, [first + h, ...rest], [0, ...rest], [first - 1, ...rest]], right), why);
}

function prpFunctions(rng) {
  const [a, b] = [nonzero(rng, -6, 6), nonzero(rng, -9, 9)];
  const right = -a;
  const shown = `${3 * a}x^2`;
  const why = `The part with ${f('x')} cancels. From ${f('-1')} to 1, the integral of ${f(shown)} is ${2 * a}, and that of ${f('k')} is ${f('2k')}.`;
  const start = `The dot product of two functions is the integral of their product from ${f('-1')} to 1.`;
  const ask = `${start} For which ${f('k')} is ${f(`${shown}${tailTerm(b, 'x')} + k`)} perpendicular to the function 1?`;
  return length(ask, right, without([a, -3 * a, b, -b, 2 * a], right), why);
}

function prpWaves(rng) {
  const [a, b, c, d] = someRow(rng, 4, 6);
  // prettier-ignore
  const [m, n, k] = rng.pick([[1, 2, 3], [2, 3, 5], [3, 1, 4], [2, 5, 1], [4, 2, 3]]);
  const wave = (speed) => `\\sin ${inFront(speed)}x`;
  const lead = (v) => (v === -1 ? '-' : inFront(v));
  const [one, two] = [f(`${lead(a)}${wave(m)}${tailTerm(b, wave(n))}`), f(`${lead(c)}${wave(k)}${tailTerm(d, wave(m))}`)];
  const right = a * d;
  const product = f(`${a} ${DOT} ${inBrackets(d)} = ${right}`);
  const why = `Different waves are perpendicular. Only ${f(wave(m))} is in both, and its dot product with itself is ${f(PI)}: ${product}.`;
  const start = `The dot product of two functions is the integral of their product from ${f(`-${PI}`)} to ${f(PI)}.`;
  const ask = `${start} For ${one} and ${two}, it's a number times ${f(PI)}. Which number?`;
  return length(ask, right, without([a * c + b * d, a * c, b * d, 0, a + d, -right], right), why);
}

/** Four dots in a row: how bright they are, left against right, and the neighbors. */
const FOUR_DOTS = `${f('(1, 1, 1, 1)')}, ${f('(1, 1, -1, -1)')}, ${f('(1, -1, 0, 0)')} and ${f('(0, 0, 1, -1)')}`;
const dotsOf = ([a, b, c, d]) => [a + b + c, a + b - c, a - b + d, a - b - d];

function prpBlocks(rng) {
  const right = [rng.int(4, 9), rng.int(-2, 2), rng.int(-2, 2), rng.int(-2, 2)];
  const [mean, half, left, side] = right;
  const [a, b, c, d] = dotsOf(right);
  const ask = `A row of four dots has the brightness ${f(vecOf([a, b, c, d]))}. What are its coordinates in the basis ${FOUR_DOTS}?`;
  const second = f(`${over(a + b - c - d, 4)} = ${half}`);
  const others = `${f(`${a} - ${inBrackets(b)}`)} and ${f(`${c} - ${inBrackets(d)}`)}`;
  const why = `The first one is the mean, ${mean}. The second one is ${second}, and the others are half of the differences ${others}.`;
  const near = [
    [a + b + c + d, a + b - c - d, a - b, c - d],
    [mean, 2 * half, a - b, c - d],
    [mean, side, left, half],
    [mean, -half, left, side],
  ];
  return vector(ask, right, withoutRows(near, right), why);
}

function prpDots(rng) {
  const c = [rng.int(4, 9), nonzero(rng, -2, 2), nonzero(rng, -2, 2), nonzero(rng, -2, 2)];
  const right = dotsOf(c);
  const [left, side] = [c[0] + c[1], c[0] - c[1]];
  const ask = `The coordinates of four dots are ${f(vecOf(c))} in the basis ${FOUR_DOTS}. How bright are the dots?`;
  const means = `The two on the left have the mean ${left}, and the two on the right ${side}.`;
  const near = [[left, left, side, side], [...right].reverse(), [right[1], right[0], right[3], right[2]], c];
  return vector(ask, right, withoutRows(near, right), `${means} The last two numbers say how far each dot is from there.`);
}

function prpError(rng) {
  const c = [rng.int(5, 9), nonzero(rng, -4, 4), nonzero(rng, -4, 4), nonzero(rng, -4, 4)];
  const [, side, p, q] = c;
  const right = 2 * (p * p + q * q);
  const start = `The coordinates of four dots are ${f(vecOf(c))} in the basis ${FOUR_DOTS}. You leave out the last two coordinates.`;
  const sum = f(`${inBrackets(p)}^2 ${DOT} 2 + ${inBrackets(q)}^2 ${DOT} 2 = ${right}`);
  const near = [p * p + q * q, 2 * right, abs(p) + abs(q), 4 * side * side, right + 4 * side * side];
  const ask = `${start} What's the square of the length of the gap?`;
  return length(ask, right, without(near, right), `With right angles, the error is what you leave out: ${sum}.`);
}

function prpTowers(rng) {
  const s = rng.pick([10, 12, 20]);
  const [x, y] = [rng.int(1, 9), rng.int(1, 9)];
  const [d, e, g] = [x * x + y * y, (s - x) ** 2 + y * y, x * x + (s - y) ** 2];
  const places = `${f('(0, 0)')}, ${f(`(${s}, 0)`)} and ${f(`(0, ${s})`)}`;
  const ask = `Towers stand at ${places}. The **squares** of your distances to them are ${d}, ${e} and ${g}. Where are you?`;
  const [one, two] = [f(`-${2 * s}x + ${s * s} = ${e - d}`), f(`-${2 * s}y + ${s * s} = ${g - d}`)];
  const near = [
    [y, x],
    [s - x, s - y],
    [x, s - y],
    [s - x, y],
  ];
  return vector(ask, [x, y], withoutRows(near, [x, y]), `Take the first equation away from the others: ${one} and ${two}.`);
}

/** Two directions in the plane whose matrix has the determinant 1 or -1, so everything stays whole. */
// prettier-ignore
const WHOLE_WAYS = [
  [[1, 1], [1, 2]], [[1, 1], [2, 1]], [[1, 0], [1, 1]], [[2, 1], [1, 1]], [[1, 2], [1, 3]], [[2, 1], [3, 1]], [[1, -1], [2, -1]], [[1, -1], [1, -2]], [[1, 2], [0, 1]], [[3, 2], [1, 1]],
  [[1, 3], [1, 2]], [[2, 3], [1, 1]], [[1, -2], [0, 1]], [[3, 1], [2, 1]],
];
const EIGEN = '\\lambda';
const OMEGA = '\\omega';

/** The matrix that stretches `u` by `p` and `v` by `q`. */
function stretching(u, v, p, q) {
  const d = u[0] * v[1] - u[1] * v[0];
  // prettier-ignore
  return [
    [d * (p * u[0] * v[1] - q * v[0] * u[1]) + 0, d * u[0] * v[0] * (q - p) + 0],
    [d * u[1] * v[1] * (p - q) + 0, d * (q * v[1] * u[0] - p * u[1] * v[0]) + 0],
  ];
}

/** Two directions and two different factors for them. */
function twoStretches(rng, most) {
  const [u, v] = rng.pick(WHOLE_WAYS);
  const p = nonzero(rng, -most, most);
  const q = nonzero(rng, -most, most - 1);
  return [u, v, p, q < p ? q : q + 1 || 1];
}

/** A factor at the start of a mix: nothing for 1, a minus for -1. */
const firstPart = (k) => (k === 1 ? '' : k === -1 ? '-' : `${k} ${DOT} `);
const signedTail = (k) => `${k < 0 ? '-' : '+'} ${abs(k)}`;
const sumOfSquares = (sizes) => sizes.map((s) => `${s}^2`).join(' + ');

function eigOwn(rng) {
  const [u, v, p, q] = twoStretches(rng, 6);
  const m = stretching(u, v, p, q);
  const w = times(rng.pick([1, 1, 2, -1]), u);
  const why = `The matrix sends it to ${f(vecOf(times(p, w)))}, and that's ${p} times the vector.`;
  return length(`${f(vecOf(w))} is an eigenvector of ${f(gridTex(m))}. What's its eigenvalue?`, p, without([q, -p, p + q, p * q, m[0][0]], p), why);
}

function eigMix(rng) {
  const [u, v, p, q] = twoStretches(rng, 5);
  const [c, d] = someRow(rng, 2, 4);
  const [w, right] = [mixed(c, u, d, v), mixed(c * p, u, d * q, v)];
  const shown = f(`${vecOf(w)} = ${firstPart(c)}${vecOf(u)} ${plusPart(d, vecOf(v))}`);
  const ask = `A machine stretches ${f(vecOf(u))} by ${p} and ${f(vecOf(v))} by ${q}. What does it make of ${shown}?`;
  const why = `Stretch each part by its own number: ${f(`${firstPart(c * p)}${vecOf(u)} ${plusPart(d * q, vecOf(v))}`)}.`;
  return vector(ask, right, withoutRows([mixed(c * q, u, d * p, v), times(p, w), times(q, w), mixed(p, u, q, v)], right), why);
}

function eigPoly(rng) {
  const m = [someRow(rng, 2, 7), someRow(rng, 2, 7)];
  const [[a, b], [c, d]] = m;
  const [total, product] = [a + d, a * d - b * c];
  const right = [-total + 0, product];
  const ask = `For ${f(`A = ${gridTex(m)}`)}, ${f(`\\det(A - ${EIGEN} I)`)} is ${f(`${EIGEN}^2 + b${EIGEN} + c`)}. What's ${f('(b, c)')}?`;
  const why = `The trace is ${total}, and it comes with a minus. The determinant is ${product}.`;
  const near = [
    [total, product],
    [product, -total],
    [-total, a * d + b * c],
    [total, -product],
  ];
  return vector(ask, right, withoutRows(near, right), why);
}

function eigLarger(rng) {
  const [u, v, p, q] = twoStretches(rng, 6);
  const [m, right, least] = [stretching(u, v, p, q), Math.max(p, q), Math.min(p, q)];
  const why = `The sum is ${p + q} and the product is ${p * q}, so the eigenvalues are ${p} and ${q}.`;
  const near = [least, p + q, -least, Math.max(m[0][0], m[1][1]), p * q];
  return length(`What's the larger eigenvalue of ${f(gridTex(m))}?`, right, without(near, right), why);
}

function eigOther(rng) {
  const [u, v, p, q] = twoStretches(rng, 9);
  const m = stretching(u, v, p, q);
  const why = `The eigenvalues add up to the trace: ${f(`${m[0][0]} ${signedTail(m[1][1])} = ${p + q}`)}.`;
  return length(`One eigenvalue of ${f(gridTex(m))} is ${p}. What's the other one?`, q, without([-q, p + q, p * q, q + 1, m[1][1]], q), why);
}

function eigSum(rng) {
  const [p, q] = [rng.int(3, 12), nonzero(rng, -8, 2)];
  const [one, two] = [f(`${p} ${signedTail(q)} = ${p + q}`), f(`${p} ${DOT} ${inBrackets(q)} = ${p * q}`)];
  const ask = `A 2 × 2 matrix has the trace ${p + q} and the determinant ${p * q}. What's its larger eigenvalue?`;
  return length(ask, p, without([q, -q, p + q, p + 1, p - 1], p), `Which two numbers have this sum and this product? ${one} and ${two}.`);
}

function eigTriangle(rng) {
  const own = someRow(rng, 3, 9);
  const [a, b, c] = own;
  const [p, q, r] = someRow(rng, 3, 9);
  const m = rng.int(0, 1)
    ? [
        [a, 0, 0],
        [p, b, 0],
        [q, r, c],
      ]
    : [
        [a, p, q],
        [0, b, r],
        [0, 0, c],
      ];
  const right = Math.max(...own);
  const near = [Math.min(...own), totalOf(own), Math.max(p, q, r), [...own].sort((x, y) => x - y)[1], a * b * c];
  const why = `It's a triangle, so the eigenvalues stand on the diagonal: ${a}, ${b} and ${c}.`;
  return length(`What's the largest eigenvalue of ${f(gridTex(m))}?`, right, without(near, right), why);
}

function eigSecond(rng) {
  const [u, v, p, q] = twoStretches(rng, 5);
  const m = stretching(u, v, p, q);
  const k = rng.pick([1, 2, 3]);
  const [x, right] = [k * u[0], k * u[1]];
  const top = [m[0][0] - p, m[0][1]];
  const line = top.some(Boolean) ? top : [m[1][0], m[1][1] - p];
  const ask = `${p} is an eigenvalue of ${f(gridTex(m))}. For which ${f('y')} is ${f(`(${x}, y)`)} an eigenvector for it?`;
  const why = `Take ${p} away on the diagonal. Then ${f(`${vecOf(line)} ${DOT} (${x}, y)`)} has to be 0.`;
  return length(ask, right, without([-right + 0, k * v[1], x, right + k, right - k], right), why);
}

function eigRebuild(rng) {
  const [u, v, p, q] = twoStretches(rng, 5);
  const right = stretching(u, v, p, q);
  const ask = `A machine stretches ${f(vecOf(u))} by ${p} and ${f(vecOf(v))} by ${q}. What's its matrix?`;
  const near = [
    stretching(u, v, q, p),
    [
      [p, 0],
      [0, q],
    ],
    flipped(right),
    [
      [p * u[0], q * v[0]],
      [p * u[1], q * v[1]],
    ],
  ];
  const why = `It's ${f('PDP^{-1}')} with ${f(`P = ${gridTex(flipped([u, v]))}`)} and ${f(
    `D = ${gridTex([
      [p, 0],
      [0, q],
    ])}`,
  )}.`;
  return tables(ask, right, near, why);
}

function eigDet(rng) {
  const [a, b, c] = someRow(rng, 3, 6);
  const right = a * b * c;
  const ask = `A 3 × 3 matrix has the eigenvalues ${a}, ${b} and ${c}. What's its determinant?`;
  const why = `It's the product of the eigenvalues: ${f(`${a} ${DOT} ${inBrackets(b)} ${DOT} ${inBrackets(c)} = ${right}`)}.`;
  return length(ask, right, without([a + b + c, -right, a * b, b * c, right + a], right), why);
}

function eigAgain(rng) {
  const [first, n] = [nonzero(rng, -5, 5), rng.int(2, 4)];
  const p = abs(first) === 1 ? 6 * first : first;
  const right = p ** n;
  const ask = `${f(`A\\vec{v} = ${p}\\vec{v}`)}. By which number does ${f(`A^${n}`)} stretch ${f('\\vec{v}')}?`;
  const why = `Each use multiplies by ${p}: ${f(`${inBrackets(p)}^${n} = ${right}`)}.`;
  return length(ask, right, without([n * p, -right, p, p ** (n - 1), p + n], right), why);
}

function eigSteps(rng) {
  const [u, v] = rng.pick(WHOLE_WAYS);
  // prettier-ignore
  const [p, q] = rng.pick([[2, 1], [3, 1], [2, -1], [3, -1], [3, 2], [1, 2], [-1, 2], [-2, 1], [1, -2], [4, 1], [1, 0], [2, 0]]);
  const n = rng.int(3, 4);
  const [c, d] = someRow(rng, 2, 3);
  const [w, right] = [mixed(c, u, d, v), mixed(c * p ** n, u, d * q ** n, v)];
  const shown = f(`${vecOf(w)} = ${firstPart(c)}${vecOf(u)} ${plusPart(d, vecOf(v))}`);
  const ask = `${f('A')} stretches ${f(vecOf(u))} by ${p} and ${f(vecOf(v))} by ${q}, and ${shown}. What's ${f(`A^${n}${vecOf(w)}`)}?`;
  const [one, two] = [p, q].map((k) => f(`${inBrackets(k)}^${n} = ${k ** n}`));
  const why = `The powers are ${one} and ${two}. Multiply each part by its own one, and add.`;
  const near = [mixed(c * q ** n, u, d * p ** n, v), mixed(c * p * n, u, d * q * n, v), mixed(c * p, u, d * q, v), times(p ** n, w)];
  return vector(ask, right, withoutRows(near, right), why);
}

function eigSequence(rng) {
  const [p, q] = [rng.int(2, 7), nonzero(rng, -6, 1)];
  const [b, c] = [p + q, -p * q];
  const rule = b ? `${lead(b)}a_n${tailTerm(c, 'a_{n-1}')}` : `${inFront(c)}a_{n-1}`;
  const square = b ? `${EIGEN}^2 = ${lead(b)}${EIGEN}${tailTerm(c, '')}` : `${EIGEN}^2 = ${c}`;
  const ask = `A sequence follows ${f(`a_{n+1} = ${rule}`)}. What's its larger eigenvalue?`;
  return length(ask, p, without([q, b, c, p + 1, -p], p), `${f(square)} has the solutions ${p} and ${q}.`);
}

function eigWeights(rng) {
  const [p, q] = rng.pick([
    [2, -1],
    [3, 1],
    [3, -1],
    [2, 1],
    [3, 2],
    [4, 1],
    [5, 2],
    [4, -1],
    [3, -2],
  ]);
  const right = someRow(rng, 2, 5);
  const [c, d] = right;
  const [start, following] = [c + d, c * p + d * q];
  const form = f(`a_n = c ${DOT} ${inBrackets(p)}^n + d ${DOT} ${inBrackets(q)}^n`);
  const ask = `A sequence has the form ${form}. It starts with ${f(`a_0 = ${start}`)} and ${f(`a_1 = ${following}`)}. What's ${f('(c, d)')}?`;
  const why = `Solve ${f(`c + d = ${start}`)} and ${f(`${p}c${tailTerm(q, 'd')} = ${following}`)}.`;
  return vector(
    ask,
    right,
    withoutRows(
      [
        [d, c],
        [start, following],
        [-c, -d],
        [following, start],
      ],
      right,
    ),
    why,
  );
}

/** Percent that leave each of two places, and how many things there are, so that the end comes out whole. */
// prettier-ignore
const SHARED_MOVES = [[10, 20, 30], [20, 30, 50], [10, 40, 50], [30, 10, 40], [20, 40, 60], [5, 15, 80], [10, 30, 80], [25, 15, 40], [20, 5, 100], [40, 10, 100], [15, 45, 80], [30, 20, 100], [12, 8, 100], [6, 14, 60]];

function eigSettle(rng) {
  const [a, b, few] = rng.pick(SHARED_MOVES);
  const whole = few * rng.int(1, 5);
  const right = (whole * b) / (a + b);
  const ask = `A town has ${whole} bikes. Every day, ${a}% of the bikes at A go to B, and ${b}% of those at B go to A. How many are at A in the long run?`;
  const why = `As many leave as come, so ${a} times the bikes at A is ${b} times the bikes at B. That's a share of ${f(frac(b, a + b))}.`;
  const near = [whole - right, Math.floor(whole / 2), Math.floor((whole * b) / 100), right + 1, whole];
  return length(ask, right, without(near, right), why);
}

function eigLeft(rng) {
  const [a, b] = [rng.int(3, 40), rng.int(3, 40)];
  const right = 100 - a - b;
  const moves = `Every day, ${a}% of the bikes at A go to B, and ${b}% of those at B go to A.`;
  const sum = `The eigenvalues add up to the trace, ${100 - a}% and ${100 - b}% together, and one of them is 100%.`;
  const ask = `${moves} How many percent of the distance to the steady state are left after one day?`;
  return length(ask, right, without([a + b, 100 - a, 100 - b, abs(a - b), 100], right), `${sum} So the other one is ${right}%.`);
}

function eigDay(rng) {
  const [a, b] = [10 * rng.int(1, 5), 10 * rng.int(1, 5)];
  const [x, y] = [10 * rng.int(1, 12), 10 * rng.int(1, 12)];
  const [leave, come] = [(a * x) / 100, (b * y) / 100];
  const right = [x - leave + come, y + leave - come];
  const moves = `Every day, ${a}% of the bikes at A go to B, and ${b}% of those at B go to A.`;
  const near = [
    [x - leave, y - come],
    [right[1], right[0]],
    [x + leave - come, y - leave + come],
    [x, y],
  ];
  const why = `${leave} go from A to B, and ${come} from B to A.`;
  return vector(`${moves} Today, there are ${x} at A and ${y} at B. How many are there tomorrow?`, right, withoutRows(near, right), why);
}

function eigVotes(rng) {
  const [m, n] = [rng.int(2, 5), rng.int(2, 5)];
  const [a, b] = [rng.int(2, 7), rng.int(2, 7)];
  const [right, all] = [a + b, a * m + b * n];
  const pages = `Page A has ${a * m}% of all visits and links to ${m} pages. Page B has ${b * n}% and links to ${n} pages.`;
  const ask = `${pages} C is linked from both, and from nowhere else. How many percent does C get, without random jumps?`;
  const why = `Each page shares its visits among its links: ${f(`${over(a * m, m)} + ${over(b * n, n)} = ${right}`)}.`;
  return length(ask, right, without([all, Math.max(a, b), right + 1, a * m, Math.floor(all / 2)], right), why);
}

function eigStretch(rng) {
  const [p, q, h] = rng.pick(EVEN_LENGTHS.slice(0, 5));
  const k = rng.int(1, 3);
  const [a, b, right] = [k * p, k * q * rng.pick([-1, 1]), k * h];
  const ask = `${f(
    gridTex([
      [a, -b],
      [b, a],
    ]),
  )} turns every arrow and stretches it. By which factor does it stretch?`;
  const why = `The eigenvalues are ${f(`${a} \\pm ${abs(b)}i`)}, and their size is ${f(`${ROOT}{${a * a} + ${b * b}} = ${right}`)}.`;
  return length(ask, right, without([a + abs(b), right * right, a, abs(b), right + 1], right), why);
}

function eigComplex(rng) {
  const right = [rng.int(-6, 6), rng.int(1, 6)];
  const [a, b] = right;
  const [total, product] = [2 * a, a * a + b * b];
  const start = `A real 2 × 2 matrix has the trace ${total} and the determinant ${product}.`;
  const ask = `${start} Its eigenvalues are ${f('a \\pm bi')} with a positive ${f('b')}. What's ${f('(a, b)')}?`;
  const why = `${f('a')} is half of the trace, and ${f(`a^2 + b^2 = ${product}`)}.`;
  return vector(
    ask,
    right,
    withoutRows(
      [
        [total, b],
        [a, b * b],
        [b, a],
        [-a, b],
      ],
      right,
    ),
    why,
  );
}

function eigSpring(rng) {
  const [p, next] = [rng.int(1, 5), rng.int(1, 5)];
  const q = p === next ? next + 5 : next;
  const right = -Math.min(p, q);
  const start = `A spring with a brake follows ${f(`x'' = -${inFront(p * q)}x - ${p + q}x'`)}.`;
  const ask = `${start} Its matrix is ${f(
    gridTex([
      [0, 1],
      [-p * q, -p - q],
    ]),
  )}. What's the larger eigenvalue?`;
  const square = f(`${EIGEN}^2 + ${p + q}${EIGEN} + ${p * q} = 0`);
  const why = `${square} has the solutions ${-p} and ${-q}. Both are negative, so the spring comes to rest.`;
  return length(ask, right, without([-Math.max(p, q), -right, -p - q, right - 1, -p * q], right), why);
}

function eigSwing(rng) {
  const [r, b] = [rng.int(1, 6), rng.int(1, 9)];
  const a = r * r + b;
  const start = `Two weights on springs follow ${f("\\vec{x}'' = -K\\vec{x}")} with ${f(
    `K = ${gridTex([
      [a, -b],
      [-b, a],
    ])}`,
  )}.`;
  const ask = `${start} In the slow mode, both move together, along ${f('(1, 1)')}. What's its ${f(OMEGA)}?`;
  const why = `${f('(1, 1)')} has the eigenvalue ${f(`${a} - ${b} = ${r * r}`)}, and ${f(OMEGA)} is the root of it.`;
  return length(ask, r, without([r * r, a, a + b, b, r + 1], r), why);
}

function eigShrink(rng) {
  const [p, q, r, s] = [rng.int(5, 12), rng.int(3, 4), rng.pick([-2, -1, 1, 2]), rng.pick([-1, 1])];
  const start = `A matrix has the eigenvalues ${s * p}, ${-s * q} and ${r}.`;
  const small = abs(r);
  return {
    prompt: `${start} By which factor does the unwanted rest shrink in each step of the power method, in the long run?`,
    right: f(frac(q, p)),
    accept: [slash(q, p)],
    match: 'math',
    wrong: without([frac(p, q), frac(small, p), frac(small, q), frac(1, p)], frac(q, p)).map(f),
    more: [1, 2, 3].map((k) => f(frac(q, p + k))),
    why: `The largest size is ${p} and the second largest ${q}, so it's ${f(over(q, p))}.`,
  };
}

function eigTarget(rng) {
  const [a, b, c, first] = [rng.int(-6, -1), rng.int(1, 4), rng.int(5, 9), nonzero(rng, -9, 12)];
  const s = 2 * first === a + c ? first + 1 : first;
  const right = c - s < s - a ? a : c;
  const machine = abs(s) > 1 ? `A ${signedTail(-s)}I` : `A ${s > 0 ? '-' : '+'} I`;
  const start = `${f('A')} has the eigenvalues ${a}, ${b} and ${c}. You use the power method with ${f(machine)}.`;
  const why = `The new eigenvalues are ${a - s}, ${b - s} and ${c - s}, and ${right - s} has the largest size.`;
  return length(`${start} Which eigenvalue of ${f('A')} does it lead to?`, right, without([a, b, c, right - s, s], right), why);
}

function eigPartner(rng) {
  const [a, b, k] = [rng.int(1, 9), nonzero(rng, -9, 9), rng.pick([1, 1, 2])];
  const right = -k * a;
  const ask = `${f(vecOf([a, b]))} is an eigenvector of a symmetric matrix, and ${f(`(${k * b}, k)`)} is one for another eigenvalue. What's ${f('k')}?`;
  const why = `The directions are perpendicular, so ${f(`${a} ${DOT} ${inBrackets(k * b)}${tailTerm(b, 'k')} = 0`)}.`;
  return length(ask, right, without([-right, k * b, a, -b, right - 1], right), why);
}

function eigSymmetric(rng) {
  const [a, b] = [rng.int(-6, 6), nonzero(rng, -6, 6)];
  const [p, q] = [a + b, a - b];
  const ask = `A symmetric matrix stretches ${f('(1, 1)')} by ${p} and ${f('(1, -1)')} by ${q}. What's the matrix?`;
  const near = [
    [
      [p, 0],
      [0, q],
    ],
    [
      [a, -b],
      [-b, a],
    ],
    [
      [p, q],
      [q, p],
    ],
    [
      [b, a],
      [a, b],
    ],
  ];
  const why = `The diagonal is half of the sum, ${a}, and the other two numbers are half of the difference, ${b}.`;
  return tables(
    ask,
    [
      [a, b],
      [b, a],
    ],
    near,
    why,
  );
}

/** `ax^2 + bxy + cy^2`, and a isn't 0. */
const formOf = (a, b, c) => `${lead(a)}x^2${tailTerm(b, 'xy')}${tailTerm(c, 'y^2')}`;

function eigForm(rng) {
  const [a, b, c] = someRow(rng, 3, 8);
  const near = [
    [
      [a, 2 * b],
      [2 * b, c],
    ],
    [
      [a, 2 * b],
      [0, c],
    ],
    [
      [c, b],
      [b, a],
    ],
    [
      [a, -b],
      [-b, c],
    ],
  ];
  const why = `The squares go on the diagonal, and ${2 * b} is split into two halves.`;
  return tables(
    `What's the symmetric matrix of ${f(formOf(a, 2 * b, c))}?`,
    [
      [a, b],
      [b, c],
    ],
    near,
    why,
  );
}

function eigValue(rng) {
  const [[a, b, c], [x, y]] = [someRow(rng, 3, 6), someRow(rng, 2, 4)];
  const [one, two, three] = [a * x * x, 2 * b * x * y, c * y * y];
  const right = one + two + three;
  const ask = `What's ${f('\\vec{x}^T S \\vec{x}')} for ${f(
    `S = ${gridTex([
      [a, b],
      [b, c],
    ])}`,
  )} and ${f(`\\vec{x} = ${vecOf([x, y])}`)}?`;
  const why = `It's ${f(formOf(a, 2 * b, c))}, so ${f(`${one} ${signedTail(two)} ${signedTail(three)} = ${right}`)}.`;
  return length(ask, right, without([one + b * x * y + three, one + three, a * x + 2 * b + c * y, -right + 0, right + 2], right), why);
}

function eigMost(rng) {
  const [a, b] = someRow(rng, 2, 9);
  const least = rng.int(0, 1);
  const right = least ? a - abs(b) : a + abs(b);
  const ask = `What's the **${least ? 'smallest' : 'largest'}** value of ${f(formOf(a, 2 * b, a))} on the unit circle?`;
  const start = `The matrix is ${f(
    gridTex([
      [a, b],
      [b, a],
    ]),
  )}, with the eigenvalues ${a + b} and ${a - b}.`;
  const near = [2 * a - right, a, 2 * a + 2 * b, a + 2 * b, b];
  return length(ask, right, without(near, right), `${start} The values on the unit circle lie between them.`);
}

function eigFloor(rng) {
  const [m, n] = [rng.int(1, 7), rng.int(1, 7)];
  const right = 2 * m * n;
  const shown = f(`${inFront(m * m)}x^2 + kxy + ${inFront(n * n)}y^2`);
  const ask = `For which positive ${f('k')} is ${shown} a valley with a flat floor, so that one eigenvalue is 0?`;
  const why = `Then it's ${f(`(${inFront(m)}x + ${inFront(n)}y)^2`)}, and the mixed term of this square is ${f(`${right}xy`)}.`;
  return length(ask, right, without([m * n, m * m * n * n, m * m + n * n, m + n, right + 2], right), why);
}

function eigAxis(rng) {
  const [p, first, r] = [rng.int(2, 9), rng.int(1, 6), rng.int(1, 6)];
  const q = p === first ? first + 1 : first;
  const whole = q * r * r;
  const shown = f(`${p}u^2 + ${inFront(q)}v^2 = ${whole}`);
  const ask = `In its own directions, an ellipse is ${shown}. How long is its half axis along the ${f('v')} direction?`;
  return length(ask, r, without([r * r, whole, q, 2 * r, r + 1], r), `With ${f('u = 0')}, you get ${f(`v^2 = ${over(whole, q)} = ${r * r}`)}.`);
}

function eigSigma(rng) {
  const [p, q, h] = rng.pick(EVEN_LENGTHS.slice(0, 3));
  const [a, first] = [rng.int(1, 4), rng.int(1, 4)];
  const b = a === first ? first + 1 : first;
  const s = rng.pick([-1, 1]);
  const [m, right] = [
    [
      [a * p, -s * b * q],
      [a * q, s * b * p],
    ],
    h * Math.max(a, b),
  ];
  const ask = `The columns of ${f(gridTex(m))} are perpendicular. What's its largest singular value?`;
  const square = f(
    gridTex([
      [a * a * h * h, 0],
      [0, b * b * h * h],
    ]),
  );
  const why = `${f('A^T A')} is ${square}. So the singular values are the lengths of the columns, ${a * h} and ${b * h}.`;
  return length(ask, right, without([h * Math.min(a, b), right * right, Math.max(a, b) * Math.max(p, q), h * (a + b), h], right), why);
}

function eigCondition(rng) {
  const [b, right] = [rng.int(2, 9), rng.int(2, 12)];
  const [a, s] = [b * right, rng.pick([-1, 1])];
  const m = rng.int(0, 1)
    ? [
        [a, 0],
        [0, s * b],
      ]
    : [
        [s * b, 0],
        [0, a],
      ];
  const ask = `What's the condition number of ${f(gridTex(m))}, the largest singular value divided by the smallest one?`;
  const why = `The singular values are ${a} and ${b}, because they're never negative: ${f(`${over(a, b)} = ${right}`)}.`;
  return length(ask, right, without([-right, a, a - b, a * b, right + 1], right), why);
}

function eigSquares(rng) {
  const sizes = [rng.int(5, 12), rng.int(3, 5), rng.int(1, 3)];
  const [a, b, c] = sizes;
  const right = dotOf(sizes, sizes);
  const ask = `A matrix has the singular values ${a}, ${b} and ${c}. What do the squares of all its numbers add up to?`;
  const why = `To the squares of the singular values: ${f(`${sumOfSquares(sizes)} = ${right}`)}.`;
  return length(ask, right, without([totalOf(sizes), totalOf(sizes) ** 2, a * a, a * b * c, right + 2], right), why);
}

function eigGap(rng) {
  const sizes = [rng.int(9, 15), rng.int(6, 9), rng.int(3, 6), rng.int(1, 3)];
  const [a, b, c, d] = sizes;
  const k = rng.int(1, 3);
  const [kept, rest] = [sizes.slice(0, k), sizes.slice(k)];
  const right = dotOf(rest, rest);
  const start = `A matrix has the singular values ${a}, ${b}, ${c} and ${d}. You take the best matrix with the rank ${k}.`;
  const why = `To the squares of the ones that you left out: ${f(`${sumOfSquares(rest)} = ${right}`)}.`;
  const near = [dotOf(kept, kept), totalOf(rest), k < 3 ? rest[0] ** 2 : d, right + c * c, right + 1];
  return length(`${start} What do the squares of the gaps add up to?`, right, without(near, right), why);
}

/** Singular values whose first piece holds a whole percentage. */
// prettier-ignore
const WHOLE_SHARES = [[3, 1], [2, 1], [7, 1], [6, 3], [6, 2], [8, 4], [5, 4, 3], [8, 4, 4, 2], [7, 5, 5, 1], [9, 3, 3, 1], [4, 2, 2, 1], [7, 4, 4, 4, 1, 1, 1], [12, 4], [9, 3]];

function eigShare(rng) {
  const sizes = rng.pick(WHOLE_SHARES);
  const [first, whole] = [sizes[0], dotOf(sizes, sizes)];
  const right = (100 * first ** 2) / whole;
  const names = `${sizes.slice(0, -1).join(', ')} and ${sizes.at(-1)}`;
  const ask = `A matrix has the singular values ${names}. How many percent of the sum of all squares does the first piece keep?`;
  const why = `It's ${f(over(first ** 2, whole))}, with ${f(`${sumOfSquares(sizes)} = ${whole}`)} at the bottom.`;
  const near = [100 - right, Math.floor((100 * first) / totalOf(sizes)), 100, right + 5, right - 5];
  return length(ask, right, without(near, right), why);
}

function eigPieces(rng) {
  const [k, m, n] = [rng.int(2, 9) * 5, rng.int(3, 20) * 100, rng.int(3, 20) * 100];
  const right = k * (m + n + 1);
  const start = `You store a photo with ${m} × ${n} dots as ${k} pieces, each with a column, a row and a singular value.`;
  const why = `${f(`${k} ${DOT} (${m} + ${n} + 1) = ${right}`)}, instead of ${m * n}.`;
  return length(`${start} How many numbers is that?`, right, without([m * n, k * (m + n), k * m * n, m + n + k, k * m + n], right), why);
}

function eigPiece(rng) {
  const [[a, b], [c, d]] = [someRow(rng, 2, 6), someRow(rng, 2, 6)];
  const ask = `What's the column ${f(vecOf([a, b]))} times the row ${f(vecOf([c, d]))}, as a matrix of rank 1?`;
  const near = [
    [
      [a * c, b * c],
      [a * d, b * d],
    ],
    [
      [a * c, 0],
      [0, b * d],
    ],
    [
      [a, c],
      [b, d],
    ],
    [
      [a * d, a * c],
      [b * d, b * c],
    ],
  ];
  const why = 'Each number of the column times each one of the row. All the rows are multiples of the same one.';
  return tables(
    ask,
    [
      [a * c, a * d],
      [b * c, b * d],
    ],
    near,
    why,
  );
}

/** Ways of three points from their mean. Everything about them stays whole. */
// prettier-ignore
const AWAY = [[-2, 0, 2], [2, 0, -2], [0, 2, -2], [-2, 2, 0], [2, -2, 0], [4, -2, -2], [-2, 4, -2], [-2, -2, 4], [2, 2, -4], [-4, 2, 2]];

function eigCovariance(rng) {
  const [xs, ys] = [rng.pick(AWAY), rng.pick(AWAY)];
  const [p, q] = [rng.int(3, 9), rng.int(3, 9)];
  const [one, two, three] = xs.map((x, i) => f(vecOf([p + x, q + ys[i]])));
  const [a, b, c] = [dotOf(xs, xs) / 2, dotOf(xs, ys) / 2, dotOf(ys, ys) / 2];
  const ask = `What's the covariance matrix of the points ${one}, ${two} and ${three}? Divide by ${f('n - 1')}.`;
  const start = `The mean is ${f(vecOf([p, q]))}. The squares of the ways from there add up to ${2 * a} and ${2 * c}, and the products to ${2 * b}.`;
  const near = [
    [
      [2 * a, 2 * b],
      [2 * b, 2 * c],
    ],
    [
      [c, b],
      [b, a],
    ],
    [
      [a, -b + 0],
      [-b + 0, c],
    ],
    [
      [a, 0],
      [0, c],
    ],
  ];
  return tables(
    ask,
    [
      [a, b],
      [b, c],
    ],
    near,
    `${start} Divide by 2.`,
  );
}

function eigWidest(rng) {
  const half = rng.pick([5, 10, 20, 25, 50]);
  const part = half > 5 ? Math.floor((rng.int(1, 9) * half) / 10) : rng.int(1, 4);
  const b = part * rng.pick([-1, 1]);
  const top = half + part;
  const right = (100 * top) / (2 * half);
  const start = `The covariance matrix of some data is ${f(
    gridTex([
      [half, b],
      [b, half],
    ]),
  )}.`;
  const why = `The eigenvalues are ${top} and ${half - part}, and together that's ${2 * half}: ${f(over(top, 2 * half))} is ${right}%.`;
  const ask = `${start} How many percent of the spread does the widest direction hold?`;
  return length(ask, right, without([100 - right, 50, top, right + 5, right - 5], right), why);
}

/** The words of logic: how they look in a formula, and how you type them. */
const LOGIC_SIGNS = { and: ['\\land', 'and'], or: ['\\lor', 'or'], to: ['\\to', '->'], same: ['\\leftrightarrow', '<->'] };
const LOGIC_ROWS = Array.from({ length: 8 }, (_, k) => ({ p: k < 4, q: k % 4 < 2, r: k % 2 < 1 }));
const TWO_ROWS = LOGIC_ROWS.filter((row) => row.r);
const isLetter = (t) => typeof t === 'string';
const notThis = (t) => ['not', t];

/** A statement such as `['and', 'p', ['not', 'q']]` as TeX, or as you type it. */
function logicText(t, typed = false) {
  if (isLetter(t)) return t;
  const parts = t.slice(1).map((x) => (Object.hasOwn(LOGIC_SIGNS, x[0]) ? `(${logicText(x, typed)})` : logicText(x, typed)));
  if (t[0] !== 'not') return parts.join(` ${LOGIC_SIGNS[t[0]][Number(typed)]} `);
  const single = isLetter(t[1]);
  return (typed ? 'not ' : single ? '\\neg ' : '\\neg') + (single ? t[1] : `(${logicText(t[1], typed)})`);
}

function holds(t, row) {
  if (isLetter(t)) return row[t];
  const [a, b] = t.slice(1).map((x) => holds(x, row));
  return { not: !a, and: a && b, or: a || b, to: !a || b, same: a === b }[t[0]];
}

const truths = (t) => LOGIC_ROWS.map((row) => holds(t, row));
const meansSame = (a, b) => sameRow(truths(a), truths(b));
const howOften = (t) => truths(t).filter(Boolean).length;
const opposed = (t) => (t[0] === 'not' ? t[1] : notThis(t));
const maybeNot = (rng, letter) => (rng.int(0, 2) === 0 ? notThis(letter) : letter);
const lettersOf = (rng, sets) => [...rng.pick(sets)].map((x) => maybeNot(rng, x));
const inLogic = (t) => f(logicText(t));

/** A question whose answer is a statement. Only wrong choices that don't mean the same are kept. */
function statement(prompt, right, wrong, why, form = '') {
  const near = wrong.filter((w) => !meansSame(w, right)).map(inLogic);
  return { prompt, right: inLogic(right), accept: [logicText(right, true)], match: 'math', wrong: near, why, ...(form && { form }) };
}

function logRows(rng) {
  const ops = ['and', 'or', 'and', 'or', 'to'];
  const [p, q, r] = [...'pqr'].map((x) => maybeNot(rng, x));
  const inner = [rng.pick(ops), p, q];
  const t = rng.int(0, 1) ? [rng.pick(ops), r, inner] : [rng.pick(ops), inner, r];
  const right = howOften(t);
  const why = `The bracket is true in ${howOften(inner)} of the 8 rows, and ${f('r')} is true in every second one. Together, that gives ${right} of the 8 rows.`;
  const ask = `A truth table for ${inLogic(t)} has 8 rows. In how many of them is the statement true?`;
  return length(ask, right, without([8 - right, right + 1, right - 1, 4], right), why);
}

function logSize(rng) {
  const n = rng.int(3, 10);
  const why = `Each letter doubles the number of cases: ${f(`2^{${n}} = ${2 ** n}`)}.`;
  const near = without([2 * n, n * n, 2 ** (n - 1), 2 ** (n + 1)], 2 ** n);
  return length(`A statement has ${n} different letters. How many rows does its truth table have?`, 2 ** n, near, why);
}

function logWhich(rng) {
  const row = rng.pick(LOGIC_ROWS);
  const [good, bad] = [[], []];
  while (!good.length || bad.length < 3) {
    const [a, b] = rng.pick(['pq', 'qr', 'pr', 'qp', 'rq']);
    const t = [rng.pick(['and', 'or', 'to', 'same']), maybeNot(rng, a), maybeNot(rng, b)];
    const where = holds(t, row) ? good : bad;
    if (!where.some((x) => logicText(x) === logicText(t))) where.push(t);
  }
  const said = [...'pqr'].map((x) => `${f(x)} is ${row[x] ? 'true' : 'false'}`);
  return {
    prompt: `${said[0]}, ${said[1]} and ${said[2]}. Which statement is true?`,
    right: inLogic(good[0]),
    wrong: bad.slice(0, 3).map(inLogic),
    why: 'An "and" needs both parts, an "or" needs one. An arrow is only false from true to false, and a double arrow is true if both sides agree.',
  };
}

function logColumn(rng) {
  const [a, b] = [maybeNot(rng, 'p'), maybeNot(rng, 'q')];
  const right = [rng.pick(['and', 'or', 'to', 'same']), a, b];
  const shown = TWO_ROWS.map((row) => (holds(right, row) ? 'T' : 'F')).join(', ');
  const wrong = ['and', 'or', 'to'].flatMap((op) => [
    [op, a, b],
    [op, opposed(a), b],
    [op, a, opposed(b)],
  ]);
  const ask = `The rows of a truth table are TT, TF, FT and FF for ${f('p')} and ${f('q')}. A statement has the column ${shown}. Which one?`;
  return statement(ask, right, rng.shuffled(wrong), 'Go through the four rows and compare. One row that differs is enough to rule a statement out.');
}

const binary = (n) => n.toString(2);

function logBinary(rng) {
  const [a, b] = [rng.int(5, 31), rng.int(5, 31)];
  const right = a + b;
  const why = `Add from the right, and carry a 1 whenever two of the three digits are 1. As a check, that's ${a} + ${b} = ${right}.`;
  const near = without([a | b, a ^ b, right + 1, right - 1, right + 2, right + 4], right);
  const prompt = `What's ${f(`${binary(a)} + ${binary(b)}`)} in binary?`;
  return { prompt, right: f(binary(right)), accept: [binary(right)], match: 'math', wrong: near.map((w) => f(binary(w))), why };
}

/** What somebody on the island can say about themselves (a) and the other one (b), who are knights if true. */
const ISLAND_WORDS = [
  ['We are both knaves.', (a, b) => !a && !b],
  ['At least one of us is a knave.', (a, b) => !a || !b],
  ['We are of the same kind.', (a, b) => a === b],
  ['We are of different kinds.', (a, b) => a !== b],
  ['Exactly one of us is a knight.', (a, b) => a !== b],
  ['The other one is a knave.', (a, b) => !b],
  ['The other one is a knight.', (a, b) => b],
  ["I'm a knave, or the other one is a knight.", (a, b) => !a || b],
  ["I'm a knight, and the other one is a knave.", (a, b) => a && !b],
];
// prettier-ignore
const ISLANDERS = [['Ada', 'Ben'], ['Cleo', 'Dan'], ['Emma', 'Finn'], ['Gina', 'Hugo'], ['Mia', 'Noah']];

function logIsland(rng) {
  const [one, two] = rng.pick(ISLANDERS);
  const pairs = TWO_ROWS.map((row) => [row.p, row.q]);
  const kindOf = (isKnight) => (isKnight ? 'knight' : 'knave');
  const words = ([a, b]) => `${one} is a ${kindOf(a)}, and ${two} is a ${kindOf(b)}.`;
  for (;;) {
    const [[first, says], [second, answers]] = [rng.pick(ISLAND_WORDS), rng.pick(ISLAND_WORDS)];
    const fits = pairs.filter(([a, b]) => a === says(a, b) && b === answers(b, a));
    if (fits.length === 1) {
      return {
        prompt: `Knights always tell the truth, and knaves always lie. ${one} says: "${first}" ${two} says: "${second}" What are they?`,
        right: words(fits[0]),
        wrong: pairs.filter((pair) => pair !== fits[0]).map(words),
        why: 'Try all four cases. What a knight says has to be true, and what a knave says has to be false. Only one case fits both sentences.',
      };
    }
  }
}

function logFits(rng) {
  const ops = ['and', 'or', 'to', 'same'];
  let [one, two, right] = [null, null, 0];
  while (!right) {
    one = [rng.pick(ops), maybeNot(rng, 'p'), maybeNot(rng, 'q')];
    two = [rng.pick(ops), maybeNot(rng, 'q'), maybeNot(rng, 'r')];
    right = howOften(['and', one, two]);
  }
  const ask = `How many of the 8 cases for ${f('p')}, ${f('q')} and ${f('r')} make both ${inLogic(one)} and ${inLogic(two)} true?`;
  const why = `The first one is true in ${howOften(one)} cases, and the second one in ${howOften(two)}. They share ${right}.`;
  return length(ask, right, without([right + 1, right - 1, 8 - right, howOften(one), howOften(two)], right), why);
}

function logNegate(rng) {
  const [a, b, c] = lettersOf(rng, ['pqr', 'qrp', 'rpq']);
  const [na, nb, nc] = [a, b, c].map(opposed);
  // prettier-ignore
  const [t, right, wrong] = rng.pick([
    [['and', a, b], ['or', na, nb], [['and', na, nb], ['or', a, b], ['or', na, b]]],
    [['or', a, b], ['and', na, nb], [['or', na, nb], ['and', a, b], ['and', na, b]]],
    [['to', a, b], ['and', a, nb], [['to', a, nb], ['and', na, nb], ['or', na, b]]],
    [['and', a, ['or', b, c]], ['or', na, ['and', nb, nc]], [['and', na, ['or', nb, nc]], ['or', na, ['or', nb, nc]], ['or', na, ['and', b, c]]]],
    [['or', a, ['and', b, c]], ['and', na, ['or', nb, nc]], [['or', na, ['and', nb, nc]], ['and', na, ['and', nb, nc]], ['and', na, ['or', b, c]]]],
    [['to', a, ['or', b, c]], ['and', a, ['and', nb, nc]], [['and', a, ['or', nb, nc]], ['to', a, ['and', nb, nc]], ['and', na, ['and', nb, nc]]]],
  ]);
  const ask = `Write ${inLogic(notThis(t))} without an arrow, and with "not" only in front of single letters.`;
  const why = '"Not" turns every part around and swaps "and" with "or". An arrow is false only if its first part is true and the second one isn\'t.';
  return statement(ask, right, wrong, why, 'inside');
}

function logOutside(rng) {
  const [x, low] = [rng.pick([...'xyn']), rng.int(-5, 4)];
  const [high, one, two] = [low + rng.int(2, 7), rng.int(0, 1), rng.int(0, 1)];
  const sign = ['<', '\\le'];
  const parts = (a, b) => `${x} ${sign[a]} ${low}${OR}${x} ${['>', '\\ge'][b]} ${high}`;
  const wrong = [parts(one, two), parts(one, 1 - two), parts(1 - one, two), `${high} ${sign[1 - two]} ${x} ${sign[1 - one]} ${low}`];
  const ends = `${f(low)} and ${f(high)} change sides`;
  return {
    prompt: `What's the opposite of ${f(`${low} ${sign[one]} ${x} ${sign[two]} ${high}`)}?`,
    right: f(parts(1 - one, 1 - two)),
    accept: [`${x} ${['<', '<='][1 - one]} ${low} or ${x} ${['>', '>='][1 - two]} ${high}`],
    match: 'math',
    wrong: wrong.map(f),
    why: `The double inequality is an "and", so its opposite is an "or". And an end that counted before doesn't count now: ${ends}.`,
  };
}

const TWO_LETTERS = ['pq', 'qp', 'pr', 'qr'];

function logArrow(rng) {
  const [a, b] = lettersOf(rng, TWO_LETTERS);
  const [na, nb] = [opposed(a), opposed(b)];
  const ask = `Write ${inLogic(['to', a, b])} without an arrow, and with "not" only in front of single letters.`;
  // prettier-ignore
  const near = [['or', a, nb], ['and', na, b], ['or', a, b], ['and', a, nb]];
  return statement(ask, ['or', na, b], near, 'The arrow is kept if the first part is false or the second one is true.', 'inside');
}

const RELATIVE_WHY = {
  converse: 'The converse only swaps both ends.',
  inverse: 'The inverse keeps the order and turns both ends over.',
  contrapositive: 'Swap both ends and turn them over. It means the same as the arrow itself.',
};

function logRelative(rng) {
  const [a, b] = lettersOf(rng, TWO_LETTERS);
  const [na, nb] = [opposed(a), opposed(b)];
  const forms = { converse: ['to', b, a], inverse: ['to', na, nb], contrapositive: ['to', nb, na] };
  const name = rng.pick(['contrapositive', 'contrapositive', 'converse', 'inverse']);
  const others = Object.keys(forms).filter((n) => n !== name);
  const wrong = [...others.map((n) => forms[n]), ['to', a, nb]].map(inLogic);
  return { prompt: `What's the ${name} of ${inLogic(['to', a, b])}?`, right: inLogic(forms[name]), wrong, why: RELATIVE_WHY[name] };
}

function logShort(rng) {
  const [a, b] = lettersOf(rng, ['pq', 'qp', 'pr', 'rq']);
  const [na, nb] = [opposed(a), opposed(b)];
  const [both, either] = [
    ['and', a, b],
    ['or', a, b],
  ];
  // prettier-ignore
  const [t, right, why] = rng.pick([
    [['or', both, ['and', a, nb]], a, "The two brackets differ only in one letter, so it doesn't matter."],
    [['and', either, ['or', a, nb]], a, 'If this letter were false, both parts of the other one would have to be true at once.'],
    [['and', a, either], a, 'If the first part is true, the bracket is true anyway.'],
    [['or', a, both], a, 'The bracket is only true if the first part is, so it adds nothing.'],
    [['or', a, ['and', na, b]], either, 'If the first part is false, only the second letter in the bracket counts.'],
    [['and', a, ['or', na, b]], both, 'The first part is true, so the bracket needs its second letter.'],
    [['and', ['to', a, b], a], both, 'If the first letter is true, the arrow leads to the second one.'],
  ]);
  const pool = [a, b, both, either, ['or', na, b], ['and', a, nb], nb].filter((x) => !meansSame(x, right));
  const wrong = rng.shuffled(pool).slice(0, 3).map(inLogic);
  return { prompt: `What's the shortest way to write ${inLogic(t)}?`, right: inLogic(right), wrong, why };
}

function logArgument(rng) {
  const [a, b, c] = lettersOf(rng, ['pqr', 'qrp', 'rqp']);
  const [na, nb, nc] = [a, b, c].map(opposed);
  const [ab, bc, ac] = [
    ['to', a, b],
    ['to', b, c],
    ['to', a, c],
  ];
  // prettier-ignore
  const [known, right, why] = rng.pick([
    [[ab, a], b, 'The first part of the arrow is true, so the second one is, too.'],
    [[ab, nb], na, "If the first part were true, the second one would be, too. But it isn't."],
    [[['or', a, b], na], b, 'One of the two has to be true, and only one is left.'],
    [[ab, bc, a], c, 'The arrows make a chain, and its first part is true.'],
    [[ab, bc, nc], na, 'Go through the chain backwards: the end is false, so everything before it is false.'],
    [[ab, bc], ac, 'The two arrows make a chain.'],
    [[['or', a, b], ac, bc], c, 'One of the two is true, and both lead to the same end.'],
    [[['or', a, b], ac, nc], b, 'The end is false, so the first part of the arrow is false, too. Then only one of the two is left.'],
  ]);
  const left = LOGIC_ROWS.filter((row) => known.every((k) => holds(k, row)));
  const names = known.map(inLogic);
  const openEnds = [a, na, b, nb, c, nc, ['to', c, a], ['to', b, a], ['and', a, c]].filter(
    (t) => !left.every((row) => holds(t, row)) && !names.includes(inLogic(t)),
  );
  const wrong = rng.shuffled(openEnds).slice(0, 3).map(inLogic);
  const prompt = `You know that ${names.slice(0, -1).join(', ')} and ${names.at(-1)} are true. What follows?`;
  return { prompt, right: inLogic(right), wrong, why };
}

function logExample(rng) {
  const r = rng.int(3, 15);
  const s = rng.int(1, r - 1);
  const ask = `There is a positive whole number with ${f(`n^2 = ${poly([r - s, r * s], 'n')}`)}. Which one?`;
  const why = `One example is enough: ${f(`${r}^2 = ${r * r}`)}, and the right side is ${r * r}, too.`;
  return length(ask, r, without([s, r - s, r * s, r + 1, r - 1], r), why);
}

function logBreak(rng) {
  let [a, b, right] = [0, 0, 0];
  while (right <= 2) {
    [a, b] = [rng.int(2, 11), rng.int(1, 25)];
    right = 1;
    while (right * right < a * right + b) right += 1;
  }
  const before = right - 1;
  const fine = `For ${before}, it's still fine: ${before * before} and ${a * before + b}.`;
  const why = `For ${right}, the left side is ${right * right} and the right side is ${a * right + b}. ${fine}`;
  const ask = `Somebody claims: ${f(`n^2 < ${poly([a, b], 'n')}`)} for all positive whole numbers. What's the smallest counterexample?`;
  return length(ask, right, without([right - 1, right + 1, a, a + b, b], right), why);
}

function logTurn(rng) {
  const words = ['\\forall', '\\exists'];
  const [one, two] = [rng.int(0, 1), rng.int(0, 1)];
  // prettier-ignore
  const [sign, turned] = rng.pick([['<', '\\ge'], ['>', '\\le'], ['=', '\\ne'], ['\\le', '>'], ['\\ge', '<'], ['\\ne', '=']]);
  const [left, k] = [rng.pick(['x + y', 'xy', 'x - y', 'x^2 + y', '2x - y']), rng.int(0, 9)];
  const line = (p, q, s) => f(`${words[p]} x \\, ${words[q]} y: ${left} ${s} ${k}`);
  return {
    prompt: `What's the opposite of ${line(one, two, sign)}?`,
    right: line(1 - one, 1 - two, turned),
    wrong: [line(one, two, turned), line(1 - one, 1 - two, sign), line(1 - one, two, turned), line(one, 1 - two, turned)],
    why: 'Turn over each of the two signs in front, and then the sentence at the end.',
  };
}

/** A question whose answer is a polynomial in one letter. */
function formula(prompt, right, wrong, letter, why) {
  const text = poly(right, letter);
  return { prompt, right: f(text), accept: [text], match: 'math', wrong: withoutRows(wrong, right).map((w) => f(poly(w, letter))), why };
}

function logInside(rng) {
  const isOdd = rng.int(0, 2) > 0;
  const [a, b, c] = [rng.int(1, 3), nonzero(rng, -5, 5), rng.int(0, 5)];
  const whole = isOdd ? [4 * a, 4 * a + 2 * b, a + b + c] : [4 * a, 2 * b, c];
  const left = mod(whole[2], 2);
  const [p, q, r] = [whole[0], whole[1], whole[2] - left].map((v) => v / 2 + 0);
  // prettier-ignore
  const near = [[p, q, r + 1], whole, [p, q + b, r], [a, q, r], [p, q + 1, r], [p, q, r - 1]];
  const line = f(`${poly([a, b, c], 'n')} = 2 ${DOT} (\\ldots)${left ? ' + 1' : ''}`);
  const ask = `Let ${f(isOdd ? 'n = 2k + 1' : 'n = 2k')}. Then ${line}. What's in the brackets?`;
  const why = `Put it in and multiply out: ${f(poly(whole, 'k'))}. Then take out 2. So the number is always ${left ? 'odd' : 'even'}.`;
  return formula(ask, [p, q, r], near, 'k', why);
}

function logRemainder(rng) {
  const m = rng.int(3, 9);
  const [r, a, b] = [rng.int(1, m - 1), nonzero(rng, -4, 6), rng.int(0, 9)];
  const value = r * r + a * r + b;
  const right = mod(value, m);
  const ask = `${f('n')} leaves the rest ${r} when you divide it by ${m}. Which rest does ${f(poly([1, a, b], 'n'))} leave?`;
  const near = [r, (right + 1) % m, (right + 2) % m, (r * r) % m, (right + m - 1) % m];
  return length(ask, right, without(near, right), `Only the rest counts, so put in ${r}: ${f(value)}. Dividing by ${m} leaves ${right}.`);
}

function logSocks(rng) {
  const [what, box] = rng.pick([
    [(n) => `socks of the same color, from a drawer with ${n} colors`, 'colors'],
    [(n) => `people with their birthday in the same one of ${n} months`, 'months'],
    [(n) => `students with the same one of ${n} grades`, 'grades'],
    [(n) => `cards of the same one of ${n} suits`, 'suits'],
    [(n) => `letters in the same one of ${n} mailboxes`, 'mailboxes'],
  ]);
  const boxes = { months: 12, suits: 4 }[box] ?? rng.int(3, 9);
  const k = rng.int(2, 6);
  const most = boxes * (k - 1);
  const ask = `You want to be sure of ${k} ${what(boxes)}. What's the smallest number that is always enough?`;
  const why = `With ${most}, each of the ${boxes} ${box} could have only ${k - 1}. One more, and that's impossible.`;
  return length(ask, most + 1, without([boxes * k, most, boxes + 1, boxes * k + 1, boxes + k], most + 1), why);
}

function logPartners(rng) {
  const n = rng.int(4, 25);
  const ask = `How many different whole numbers from 1 to ${2 * n} do you have to take until two of them have the sum ${2 * n + 1} for sure?`;
  const pairs = `${f(`(1, ${2 * n})`)}, ${f(`(2, ${2 * n - 1})`)} and so on`;
  const why = `The boxes are the ${n} pairs ${pairs}. With ${n + 1} numbers, two are in the same box.`;
  return length(ask, n + 1, without([n, 2 * n, n + 2, 2 * n - 1, 3], n + 1), why);
}

function logOdds(rng) {
  const n = rng.int(6, 30);
  const near = without([n * (n + 1), (n + 1) ** 2, (n - 1) ** 2, (n * (n + 1)) / 2, (2 * n - 1) * n], n * n);
  const why = `These are the first ${n} odd numbers, and their sum is ${f(`${n}^2`)}.`;
  return length(`What's ${f(`1 + 3 + 5 + \\ldots + ${2 * n - 1}`)}?`, n * n, near, why);
}

function logGauss(rng) {
  const [k, n] = [rng.pick([1, 1, 2, 3, 5]), rng.int(8, 40)];
  const whole = (n * (n + 1)) / 2;
  const near = without([k * n * (n + 1), k * n * n, (k * n * (n - 1)) / 2, whole, whole + n + 1], k * whole);
  const why = `${f(`${k === 1 ? '' : `${k} ${DOT} `}\\frac{${n} ${DOT} ${n + 1}}{2} = ${k * whole}`)}.`;
  return length(`What's ${f(`${k} + ${2 * k} + ${3 * k} + \\ldots + ${k * n}`)}?`, k * whole, near, why);
}

const longSum = (a, b) => f(`${a + b} + ${2 * a + b} + ${3 * a + b} + \\ldots + (${poly([a, b], 'n')})`);

function logNext(rng) {
  const a = rng.int(2, 9);
  const start = rng.int(-4, 5);
  const b = a + start < 0 ? -start : start;
  const steps = `to get from ${f('n')} to ${f('n + 1')}`;
  const ask = `You prove a formula for ${longSum(a, b)} by induction. What do you add on both sides ${steps}?`;
  const why = `The next term. Put ${f('n + 1')} into ${f(poly([a, b], 'n'))}: ${f(`${a}(n + 1)${b ? ` ${signedTail(b)}` : ''}`)}.`;
  // prettier-ignore
  return formula(ask, [a, a + b], [[a, b], [a, b + 1], [1, 1], [a, 2 * a + b], [a + 1, b]], 'n', why);
}

function logClosed(rng) {
  const [half, b] = [rng.int(1, 5), rng.int(-1, 5)];
  const a = 2 * half;
  const ask = `Which formula gives ${longSum(a, b)} for every ${f('n')} from 1 on?`;
  const grows = `And from ${f('n')} to ${f('n + 1')} it grows by exactly the next term.`;
  const why = `For 1 it gives ${a + b}, and for 2 it gives ${3 * a + 2 * b}. ${grows}`;
  // prettier-ignore
  const near = [[half, half, b], [a, b, 0], [half, b, 0], [half, half + b, 1], [half, -half - b, 0], [half + 1, half + b - 1, 0]];
  return formula(ask, [half, half + b, 0], near, 'n', why);
}

function logStamps(rng) {
  // prettier-ignore
  const [a, b] = rng.pick([[3, 5], [3, 7], [3, 8], [3, 10], [3, 11], [4, 5], [4, 7], [4, 9], [4, 11], [5, 6], [5, 7], [5, 8], [5, 9], [6, 7], [2, 9], [2, 11], [6, 11], [7, 8]]);
  const right = a * b - a - b;
  const ask = `You have ${a}-cent and ${b}-cent stamps. What's the largest amount in cents that you can't pay with them?`;
  const why = `From ${right + 1} on, there are ${a} amounts in a row that work, and adding ${a}-cent stamps gives all the others.`;
  return length(ask, right, without([a * b, a + b, right + 1, a * b - a, right - 1], right), why);
}

function logTiles(rng) {
  const n = rng.int(2, 6);
  const [side, squares] = [2 ** n, 4 ** n];
  const right = (squares - 1) / 3;
  const start = `A board has ${side} × ${side} squares, and one of them is missing.`;
  const ask = `${start} You cover the rest with L-shaped tiles of three squares. How many do you need?`;
  const near = without([squares - 1, right + 1, squares / 4, side, right - 1], right);
  return length(ask, right, near, `${f(`${side}^2 - 1 = ${squares - 1}`)} squares are left, and each tile covers 3.`);
}

function logBreaks(rng) {
  if (rng.int(0, 1)) {
    const n = rng.int(9, 90);
    const ask = `${n} players are in a tournament. Whoever loses a game is out. How many games are played until one is left?`;
    const why = `Each game throws out exactly one player, and ${n - 1} have to go.`;
    return length(ask, n - 1, without([n, Math.floor(n / 2), n + 1, 2 * n], n - 1), why);
  }
  const [a, b] = [rng.int(3, 9), rng.int(4, 12)];
  const [all, start] = [a * b, `You break a bar of chocolate with ${a} × ${b} pieces, always one part along a line.`];
  const ask = `${start} How many breaks until all the pieces are single?`;
  const why = `Each break makes one part more. You start with 1 part and end with ${all}.`;
  return length(ask, all - 1, without([all, a + b, a + b - 2, (a - 1) * (b - 1), all + 1], all - 1), why);
}

function logSubtract(rng) {
  const k = rng.int(1, 9);
  // prettier-ignore
  const [a, b] = rng.pick([[5, 3], [7, 4], [8, 5], [9, 4], [7, 3], [11, 4], [9, 7], [10, 3], [8, 3], [13, 5]]);
  const step = 'In each step, take the smaller number away from the larger one, until both are the same.';
  const ask = `Start with ${f(`(${a * k}, ${b * k})`)}. ${step} Which number is that?`;
  const near = without([k + 1, a * k - b * k, b * k, 2 * k, 1], k);
  return length(ask, k, near, 'The common divisors never change, so it stops at the largest one.');
}

function logReach(rng) {
  const [m, start] = [rng.int(3, 9), rng.int(1, 9)];
  const right = start + m * rng.int(5, 15);
  const wrong = [right + 1, right - 1, right + m + 1, right + 2 * m - 1, right + 2];
  return {
    prompt: `You start at ${start}. Each move adds ${m} or takes ${m} away. Which of these numbers can you reach?`,
    right: f(right),
    wrong: wrong.filter((w) => (w - start) % m).map(f),
    why: `The rest after dividing by ${m} never changes. It's ${start % m}, and only ${right} has the same one.`,
  };
}

function logWipe(rng) {
  const [n, d] = [rng.int(5, 20), rng.pick([0, 0, 1, -1])];
  const [whole, moves] = [(n * (n + 1)) / 2, n - 1];
  const right = whole + d * moves;
  const how = ['their sum minus 1', 'their sum', 'their sum plus 1'][d + 1];
  const change = d ? `each one makes the sum ${d > 0 ? 'larger' : 'smaller'} by 1` : 'none of them changes the sum';
  const why = `The sum of all the numbers is ${whole} at the start. There are ${moves} moves, and ${change}.`;
  const start = `The numbers from 1 to ${n} are on a board. In each move, you wipe out two of them and write down ${how}.`;
  return length(`${start} Which number is left at the end?`, right, without([whole, right + 1, right - 1, whole - d * moves, n * n], right), why);
}

/** The signs that join two sets, for the words of logic in `setText`. */
const SET_SIGNS = { and: '\\cap', or: '\\cup', minus: '\\setminus' };

/** Sets joined by signs, such as `['and', 'A', ['not', 'B']]`, as TeX. */
function setText(t) {
  if (isLetter(t)) return t;
  if (t[0] === 'not') return `\\overline{${setText(t[1])}}`;
  const part = (x) => (isLetter(x) || x[0] === 'not' ? setText(x) : `(${setText(x)})`);
  return `${part(t[1])} ${SET_SIGNS[t[0]]} ${part(t[2])}`;
}

/** Which of the eight parts of a drawing with A, B and C are in the set, as text. */
function setCells(t) {
  const inside = (x, row) => {
    if (isLetter(x)) return row[x];
    const [a, b] = x.slice(1).map((y) => inside(y, row));
    return { not: !a, and: a && b, or: a || b, minus: a && !b }[x[0]];
  };
  return upTo(8, (k) => (inside(t, { A: Boolean(k & 1), B: Boolean(k & 2), C: Boolean(k & 4) }) ? '1' : '0')).join('');
}

const setTex = (values) => (values.length ? `\\{${values.join(', ')}\\}` : '\\varnothing');
/** Whole numbers without doubles, from small to large. */
const tidy = (values) => [...new Set(values)].sort((a, b) => a - b);
const uniqueBy = (list, name) => list.filter((v, i) => list.findIndex((w) => name(w) === name(v)) === i);
const pairsTex = (pairs) => setTex(pairs.map(([a, b]) => `(${a}, ${b})`));

/** A question whose answer is a set of numbers. */
function setOf(ask, answer, near, why) {
  const right = tidy(answer);
  const others = uniqueBy(near.map(tidy), setTex).filter((w) => setTex(w) !== setTex(right));
  const top = Math.max(...right, 0);
  const more = uniqueBy([[...right, top + 1], [...right, top + 2], right.slice(1), right.slice(0, -1)], setTex);
  return {
    prompt: `${ask} Answer with a set such as {1, 2}.`,
    right: f(setTex(right)),
    accept: [`{${right.join(', ')}}`],
    match: 'math',
    wrong: others.map((w) => f(setTex(w))),
    more: more.filter((m) => ![...others, right].some((w) => setTex(w) === setTex(m))).map((w) => f(setTex(w))),
    why,
  };
}

/** A few of these values, in their old order. */
function someOf(rng, values, count) {
  const chosen = rng.shuffled(values).slice(0, count);
  return values.filter((v) => chosen.includes(v));
}

const inSteps = (low, high, by) => range(0, Math.floor((high - low) / by)).map((k) => low + k * by);
const divisorsOf = (n) => range(1, n).filter((d) => n % d === 0);

function setMembers(rng) {
  const [kind, k] = [rng.int(0, 4), rng.int(2, 6)];
  const made = (rule, right, wrong, why) => setOf(`Write down all the members of ${f(`\\{${rule}\\}`)}.`, right, wrong, why);
  if (kind === 0) {
    const most = k * k + rng.int(1, 2 * k);
    const why = `${f(`${k}^2 = ${k * k}`)} is still below ${most}, but ${f(`${k + 1}^2 = ${(k + 1) ** 2}`)} isn't. And 0 is a natural number here.`;
    return made(`x \\in \\mathbb{N} \\mid x^2 < ${most}`, range(0, k), [range(1, k), range(0, k - 1), range(0, k + 1)], why);
  }
  if (kind === 1)
    return made(`x \\in \\mathbb{Z} \\mid x^2 = ${k * k}`, [-k, k], [[k], [-k], [-k, 0, k]], `Both ${f(k)} and ${f(-k)} have the square ${k * k}.`);
  if (kind === 2) {
    const n = rng.pick([6, 8, 10, 12, 14, 15, 16, 18, 20, 21]);
    const all = divisorsOf(n);
    return made(`x \\in \\mathbb{N} \\mid x \\text{ divides } ${n}`, all, [all.slice(1, -1), all.slice(0, -1), all.slice(1)], `1 and ${n} divide ${n}, too.`);
  }
  if (kind === 3) {
    const low = rng.int(-4, 1);
    const high = low + k;
    const why = `${f(high)} counts, because of the sign ${f('\\le')}. ${f(low)} doesn't.`;
    return made(
      `x \\in \\mathbb{Z} \\mid ${low} < x \\le ${high}`,
      range(low + 1, high),
      [range(low, high), range(low + 1, high - 1), range(low, high - 1)],
      why,
    );
  }
  const most = k * rng.int(3, 4) + rng.int(1, k - 1);
  const rule = `x \\in \\mathbb{N} \\mid x < ${most} \\text{ and } x \\text{ is a multiple of } ${k}`;
  const wrong = [inSteps(k, most - 1, k), inSteps(0, most + k - 1, k), inSteps(k, most + k - 1, k)];
  return made(rule, inSteps(0, most - 1, k), wrong, `0 is a multiple of every number, because ${f(`0 ${DOT} ${k} = 0`)}.`);
}

function setSize(rng) {
  const values = upTo(rng.int(5, 8), () => rng.int(1, 9));
  if (new Set(values).size === values.length) values.push(values[0]);
  const right = new Set(values).size;
  const near = without([values.length, right + 1, right - 1, total(values)], right);
  return length(`How many members does ${f(setTex(values))} have?`, right, near, "A set can't have a member twice. Count each number only once.");
}

function setSubsets(rng) {
  const [n, kind] = [rng.int(3, 9), rng.int(0, 2)];
  const all = 2 ** n;
  const line = f(`2^${n} = ${all}`);
  if (kind === 0) {
    const near = without([2 * n, n * n, all - 1, all / 2], all);
    return length(`A set has ${n} members. How many subsets does it have?`, all, near, `Each member is in or out, so it's ${line}.`);
  }
  if (kind === 1) {
    const near = without([all, all - 2, 2 * n, n], all - 1);
    const why = `It has ${line} subsets. Only the set itself isn't proper.`;
    return length(`A set has ${n} members. How many proper subsets does it have?`, all - 1, near, why);
  }
  return length(`A set has ${all} subsets. How many members does it have?`, n, without([n + 1, n - 1, all / 2, 2 * n], n), `${line}.`);
}

const SET_JOINS = [
  ['A \\cap B', 'in both', (a, b) => a && b],
  ['A \\cup B', 'in at least one of them', (a, b) => a || b],
  ['A \\setminus B', 'in the first one, but not in the second one', (a, b) => a && !b],
  ['B \\setminus A', 'in the second one, but not in the first one', (a, b) => b && !a],
  ['A \\mathbin{\\triangle} B', 'in exactly one of them', (a, b) => a !== b],
];
/** The numbers from 1 to n that a test on "in A" and "in B" lets through. */
const picked = (n, a, b, test) => range(1, n).filter((v) => test(a.includes(v), b.includes(v)));

function setCombine(rng) {
  const both = someOf(rng, range(1, 9), rng.int(5, 7));
  const cut = rng.int(1, 2);
  const first = rng.shuffled(both);
  const [a, b] = [tidy(first.slice(cut)), tidy(first.slice(0, -2))];
  const which = rng.int(0, 4);
  const results = SET_JOINS.map(([, , test]) => picked(9, a, b, test));
  const ask = `${f(`A = ${setTex(a)}`)} and ${f(`B = ${setTex(b)}`)}. What is ${f(SET_JOINS[which][0])}?`;
  const wrong = results.filter((_, i) => i !== which);
  return setOf(ask, results[which], wrong, `Take everything that's ${SET_JOINS[which][1]}.`);
}

function setOutside(rng) {
  const n = rng.int(7, 9);
  const a = someOf(rng, range(1, n), rng.int(3, 4));
  const b = someOf(rng, range(1, n), rng.int(3, 4));
  const tests = [(x) => !x, (x, y) => !x && !y, (x, y) => !(x && y), (x, y) => !x && y, (x, y) => x || !y, (x) => x, (x, y) => x || y];
  const results = tests.map((test) => picked(n, a, b, test));
  const [sign, right, why] = rng.pick([
    ['\\overline{A}', results[0], "Take everything that isn't in the first set."],
    ['\\overline{A \\cup B}', results[1], "Take everything that's in neither of them."],
    ['\\overline{A \\cap B}', results[2], "Leave out only what's in both of them."],
    ['\\overline{A} \\cap B', results[3], "Take what's in the second set, but not in the first one."],
    ['A \\cup \\overline{B}', results[4], "Leave out only what's in the second set and not in the first one."],
  ]);
  const start = `Everything is in ${f(`U = ${setTex(range(1, n))}`)}.`;
  return setOf(`${start} Let ${f(`A = ${setTex(a)}`)} and ${f(`B = ${setTex(b)}`)}. What is ${f(sign)}?`, right, results, why);
}

function setSame(rng) {
  const [a, b, c] = rng.pick(['ABC', 'BCA', 'CAB', 'BAC']);
  const [na, nb, nc] = [a, b, c].map(notThis);
  const [and, or, minus] = ['and', 'or', 'minus'].map((op) => (x, y) => [op, x, y]);
  const [t, right, why] = rng.pick([
    [notThis(or(a, b)), and(na, nb), 'Not in the union means: not in the one and not in the other.'],
    [notThis(and(a, b)), or(na, nb), 'Not in both means: missing in at least one of them.'],
    [minus(a, b), and(a, nb), 'Minus is the same as "and not".'],
    [and(a, or(b, c)), or(and(a, b), and(a, c)), 'The cut is shared out, like a factor in front of a bracket.'],
    [or(a, and(b, c)), and(or(a, b), or(a, c)), 'The union is shared out over both sets in the bracket.'],
    [or(a, and(a, b)), a, 'The bracket is a part of the first set already.'],
    [and(a, or(a, b)), a, 'The first set is a part of the bracket.'],
    [minus(a, minus(a, b)), and(a, b), "Take away what isn't in the second set, and what's in both is left."],
    [minus(or(a, b), b), minus(a, b), 'The second set is gone completely, also the part that it shares.'],
    [minus(a, or(b, c)), minus(minus(a, b), c), 'It must be in neither of the two, so you can take them away one after the other.'],
    [notThis(minus(a, b)), or(na, b), 'Not (in the first and not in the second) means: not in the first, or in the second.'],
    [notThis(and(na, nb)), or(a, b), '"Not" turns each part around and swaps the signs.'],
    [minus(a, nc), and(a, c), "What's left is what isn't outside of the third set, so it's in it."],
  ]);
  // prettier-ignore
  const pool = [and(a, b), or(a, b), and(na, nb), or(na, nb), minus(a, b), minus(b, a), or(na, b), and(a, c), and(a, and(b, c)), or(and(a, b), c), a, b];
  const wrong = pool.filter((w) => setCells(w) !== setCells(right));
  const inSets = (x) => f(setText(x));
  return { prompt: `Which set is always the same as ${inSets(t)}?`, right: inSets(right), wrong: rng.shuffled(wrong).slice(0, 3).map(inSets), why };
}

function setTrue(rng) {
  const [a, b] = someOf(rng, range(1, 9), 2);
  const c = rng.pick(range(1, 9).filter((v) => v !== a && v !== b));
  const s = setTex([a, b]);
  const nested = `\\{${a}, \\{${b}\\}\\}`;
  // prettier-ignore
  const yes = [`${a} \\in ${s}`, `\\{${a}\\} \\subseteq ${s}`, `${c} \\notin ${s}`, `\\varnothing \\subseteq ${s}`, `${s} \\subseteq ${s}`, `\\{${b}\\} \\in ${nested}`, `${s} = \\{${b}, ${a}, ${b}\\}`];
  // prettier-ignore
  const no = [`\\{${a}\\} \\in ${s}`, `\\varnothing \\in ${s}`, `${c} \\in ${s}`, `\\{${a}, ${c}\\} \\subseteq ${s}`, `${b} \\in ${nested}`, `${s} = ${nested}`, `${b} \\notin ${s}`];
  return {
    prompt: 'Which one is true?',
    right: f(rng.pick(yes)),
    wrong: rng.shuffled(no).slice(0, 3).map(f),
    why: `${f('\\in')} asks if something lies in the bag. ${f('\\subseteq')} asks if everything from the first bag is in the second one.`,
  };
}

function setUnion(rng) {
  const [a, b] = [rng.int(8, 40), rng.int(8, 40)];
  const both = rng.int(2, Math.min(a, b) - 2);
  const whole = a + b - both;
  const sizes = `${f(`|A| = ${a}`)}, ${f(`|B| = ${b}`)}`;
  if (rng.int(0, 1)) {
    const why = `The ${both} are counted twice, so take them away once: ${f(`${a} + ${b} - ${both} = ${whole}`)}.`;
    const near = without([a + b, whole - both, a + b + both, whole + 1], whole);
    return length(`${sizes} and ${f(`|A \\cap B| = ${both}`)}. What is ${f('|A \\cup B|')}?`, whole, near, why);
  }
  const why = `Both sizes together count the overlap twice: ${f(`${a} + ${b} - ${whole} = ${both}`)}.`;
  const near = without([whole - a, whole - b, abs(a - b), both + 1, a + b], both);
  return length(`${sizes} and ${f(`|A \\cup B| = ${whole}`)}. What is ${f('|A \\cap B|')}?`, both, near, why);
}

const SET_CLUBS = [
  ['play an instrument', 'do a sport'],
  ['have a dog', 'have a cat'],
  ['speak Spanish', 'speak French'],
  ['like tea', 'like coffee'],
  ['read comics', 'read novels'],
];

function setNeither(rng) {
  const [one, two] = rng.pick(SET_CLUBS);
  const [only, other, both, none] = [rng.int(4, 15), rng.int(4, 15), rng.int(2, 9), rng.int(2, 9)];
  const [a, b, n] = [only + both, other + both, only + other + both + none];
  const ask = `Of ${n} people, ${a} ${one}, ${b} ${two}, and ${both} do both.`;
  const kind = rng.int(0, 2);
  if (kind === 0) {
    const why = `At least one: ${f(`${a} + ${b} - ${both} = ${n - none}`)}. The rest is ${f(`${n} - ${n - none} = ${none}`)}.`;
    return length(`${ask} How many do neither?`, none, without([abs(n - a - b), n - a, n - b, none + both, only], none), why);
  }
  if (kind === 1) {
    const right = only + other;
    const why = `${f(`${a} - ${both} = ${only}`)} and ${f(`${b} - ${both} = ${other}`)}, together ${right}.`;
    return length(`${ask} How many do exactly one of the two?`, right, without([n - none, a + b, n - both, only, other], right), why);
  }
  const why = `Take away those who do both: ${f(`${a} - ${both} = ${only}`)}.`;
  return length(`${ask} How many ${one}, but don't ${two}?`, only, without([a, other, n - b, a - none, none], only), why);
}

function setDivisible(rng) {
  // prettier-ignore
  const [a, b] = rng.pick([[2, 3], [2, 5], [3, 4], [3, 5], [2, 7], [4, 6], [3, 7], [4, 5], [6, 9], [4, 10], [5, 6]]);
  const n = 10 * rng.int(5, 20);
  const c = (a * b) / gcd(a, b);
  const [x, y, z, every] = [a, b, c, a * b].map((d) => Math.floor(n / d));
  const right = x + y - z;
  const start = `There are ${x} multiples of ${a} and ${y} multiples of ${b}.`;
  const why = `${start} ${z} are both, because they're multiples of ${c}: ${f(`${x} + ${y} - ${z} = ${right}`)}.`;
  const near = without([x + y, right - z, n - right, z, every], right);
  return length(`How many whole numbers from 1 to ${n} are divisible by ${a} or by ${b}?`, right, near, why);
}

function setThree(rng) {
  const [a, b, c, ab, ac, bc] = upTo(6, () => rng.int(2, 9));
  const every = rng.int(1, 5);
  const [one, two, three] = [a + ab + ac + every, b + ab + bc + every, c + ac + bc + every];
  const [right, sum] = [a + b + c + ab + ac + bc + every, one + two + three];
  const shared = [
    ['A', 'B', ab],
    ['A', 'C', ac],
    ['B', 'C', bc],
  ].map(([p, q, n]) => f(`|${p} \\cap ${q}| = ${n + every}`));
  const start = `${f(`|A| = ${one}, |B| = ${two}, |C| = ${three}`)}. Two at a time, they share ${shared[0]}, ${shared[1]} and ${shared[2]}.`;
  const ask = `${start} ${every} ${every === 1 ? 'member is' : 'members are'} in all three. How many are in at least one of the sets?`;
  const line = f(`${sum} - ${ab + ac + bc + 3 * every} + ${every} = ${right}`);
  const why = `${line}. The ones in all three are added three times, taken away three times, and added again.`;
  return length(ask, right, without([right - every, sum, right - 2 * every, sum - every, right + every], right), why);
}

function setProduct(rng) {
  const [a, b, kind] = [rng.int(3, 12), rng.int(3, 12), rng.int(0, 2)];
  const all = a * b;
  if (kind === 0) {
    const ask = `${f(`|A| = ${a}`)} and ${f(`|B| = ${b}`)}. How many pairs are in ${f('A \\times B')}?`;
    return length(ask, all, without([a + b, 2 * all, a ** 2, 2 ** Math.min(a, b)], all), `The pairs fill a rectangle: ${f(`${a} ${DOT} ${b} = ${all}`)}.`);
  }
  if (kind === 1) {
    const ask = `${f('A \\times B')} has ${all} pairs, and ${f('A')} has ${a} members. How many members does ${f('B')} have?`;
    return length(ask, b, without([all - a, a + b, a, b + 1], b), `${f(`${a} ${DOT} ${b} = ${all}`)}.`);
  }
  const n = rng.int(3, 9);
  const [right, row] = [(n * (n - 1)) / 2, `\\{1, 2, \\ldots, ${n}\\}`];
  const ask = `How many pairs ${f('(a, b)')} with ${f('a < b')} are there in ${f(`${row} \\times ${row}`)}?`;
  const why = `There are ${n * n} pairs. ${n} of them have equal parts, and the other ${n * n - n} are split in half.`;
  return length(ask, right, without([n * n, n * (n - 1), (n * (n + 1)) / 2, 2 * n], right), why);
}

function setFunctions(rng) {
  // prettier-ignore
  const [a, b] = rng.pick([[2, 3], [3, 2], [2, 4], [4, 2], [3, 4], [4, 3], [2, 5], [5, 2], [3, 5], [5, 3], [2, 6], [6, 2], [3, 3], [2, 7]]);
  const right = b ** a;
  const ask = `How many functions are there from a set with ${a} members to a set with ${b} members?`;
  const why = `Each of the ${a} members has ${b} choices for its arrow: ${f(`${b}^${a} = ${right}`)}.`;
  return length(ask, right, without([a ** b, a * b, a + b, 2 ** (a * b), right - 1], right), why);
}

const ONE_TO_THREE = [1, 2, 3];
const byText = (pairs) => [...pairs].sort((p, q) => (String(p) < String(q) ? -1 : 1));
const hasPair = (pairs, [a, b]) => pairs.some(([x, y]) => x === a && y === b);

function setArrows(rng) {
  const goals = ['a', 'b', 'c'];
  const some = () => ONE_TO_THREE.map((k) => [k, rng.pick(goals)]);
  const good = some();
  const gone = rng.int(0, 2);
  const twice = (pairs, at) => byText([...pairs, [at, rng.pick(goals.filter((g) => !hasPair(pairs, [at, g])))]]);
  const wrong = [good.filter((_, i) => i !== gone), twice(good, rng.int(1, 3))];
  const other = some();
  const left = other.filter(([k]) => k !== 1 + gone);
  wrong.push(twice(left, 1 + ((gone + 1) % 3)));
  return {
    prompt: `Which one is a function from ${f(setTex(ONE_TO_THREE))} to ${f(setTex(goals))}?`,
    right: f(pairsTex(good)),
    wrong: wrong.map((w) => f(pairsTex(w))),
    why: 'Each of 1, 2 and 3 needs exactly one pair. Not zero, and not two.',
  };
}

const KINDS_OF_ARROWS = [
  ['injective and surjective', "Each goal is hit exactly once, so it's bijective."],
  ['injective, but not surjective', 'No goal is hit twice, but one is missed.'],
  ['surjective, but not injective', 'Each goal is hit, but one of them twice.'],
  ['neither injective nor surjective', 'One goal is hit twice, and another one is missed.'],
];

function setKind(rng) {
  const kind = rng.int(0, 3);
  const goals = [...['abc', 'abcd', 'ab', 'abc'][kind]];
  let ends;
  if (kind < 2) ends = rng.shuffled(goals).slice(0, 3);
  else ends = [...rng.pick(kind === 2 ? ['aab', 'aba', 'baa', 'abb', 'bab', 'bba'] : ['aab', 'aca', 'baa', 'abb', 'ccb', 'bcc'])];
  const [right, why] = KINDS_OF_ARROWS[kind];
  const pairs = ONE_TO_THREE.map((k, i) => [k, ends[i]]);
  const prompt = `What is the function ${f(pairsTex(pairs))} from ${f(setTex(ONE_TO_THREE))} to ${f(setTex(goals))}?`;
  return { prompt, right, wrong: KINDS_OF_ARROWS.map(([words]) => words).filter((w) => w !== right), why };
}

function setImage(rng) {
  const low = -rng.int(1, 3);
  const start = range(low, rng.int(1, 3));
  const [a, b] = [rng.pick([1, 1, 2, -1]), rng.int(-3, 5)];
  const rule = (x) => a * x * x + b;
  const ask = `What is the image of ${f(`f(x) = ${poly([a, 0, b])}`)} with the domain ${f(setTex(start))}?`;
  const wrong = [start.map((x) => a * x + b), start.filter((x) => x > 0).map(rule), start.filter((x) => x).map(rule), start.map((x) => b - a * x * x)];
  return setOf(ask, start.map(rule), wrong, `Work out all the values. ${f(-1)} and ${f(1)} give the same one, and it counts once.`);
}

function setRound(rng) {
  const kind = rng.int(0, 2);
  if (kind === 2) {
    const [size, full] = [rng.int(4, 12), rng.int(3, 9)];
    const n = size * full + rng.int(1, size - 1);
    const near = without([full, full + 2, size, n - size * full], full + 1);
    const why = `${f(`${full} ${DOT} ${size} = ${size * full}`)} isn't enough for everybody, so round up.`;
    return length(`${n} guests sit at tables for ${size}. How many tables do you need?`, full + 1, near, why);
  }
  const [whole, tenth] = [rng.int(-6, 6), rng.int(1, 9)];
  const tenths = 10 * whole + tenth;
  const shown = `${tenths < 0 ? '-' : ''}${Math.floor(abs(tenths) / 10)}.${abs(tenths) % 10}`;
  const right = whole + kind;
  const line = kind ? `\\lceil ${shown} \\rceil` : `\\lfloor ${shown} \\rfloor`;
  const why = `${kind ? 'Up means to the right' : 'Down means to the left'} on the number line, also for negative numbers.`;
  return length(`What is ${f(line)}?`, right, without([whole + 1 - kind, -right || 0, right - 1, right + 1], right), why);
}

function setChain(rng) {
  const [a, b, c, d, x] = [rng.int(2, 5), nonzero(rng, -6, 6), rng.int(2, 5), nonzero(rng, -6, 6), rng.int(-3, 5)];
  const [first, second] = [(v) => a * v + b, (v) => c * v + d];
  const isSwapped = rng.int(0, 1);
  const [one, two, names] = isSwapped ? [second, first, 'gf'] : [first, second, 'fg'];
  const [middle, right, other] = [one(x), two(one(x)), one(two(x))];
  const ask = `${f(`f(x) = ${poly([a, b])}`)} and ${f(`g(x) = ${poly([c, d])}`)}. What is ${f(`(${names[1]} \\circ ${names[0]})(${x})`)}?`;
  const near = without([other, first(x) + second(x), first(x) * second(x) || 0, middle, right + 1], right);
  const why = `The one next to the number is done first: ${f(`${names[0]}(${x}) = ${middle}`)}, and then ${f(`${names[1]}(${middle}) = ${right}`)}.`;
  return length(ask, right, near, why);
}

function setSteps(rng) {
  const letters = ['a', 'b', 'c'];
  const ends = rng.shuffled(letters);
  const goals = letters.map(() => rng.pick(['x', 'y', 'z']));
  if (new Set(goals).size === 1) goals[0] = goals[0] === 'x' ? 'y' : 'x';
  const numbered = (values) => ONE_TO_THREE.map((k, i) => [k, values[i]]);
  const values = ends.map((v) => goals[letters.indexOf(v)]);
  const [first, second, right] = [numbered(ends), letters.map((v, i) => [v, goals[i]]), numbered(values)];
  const isNew = (list) => uniqueBy(list, pairsTex).filter((w) => pairsTex(w) !== pairsTex(right));
  const wrong = isNew([numbered(goals), numbered([values[1], values[2], values[0]]), numbered([...values].reverse())]);
  // prettier-ignore
  const other = [[1, 'x'], [2, 'y'], [3, 'z'], [1, 'y'], [2, 'z'], [3, 'x']].map(([at, y]) => right.map(([k, v]) => [k, k === at ? y : v]));
  return {
    prompt: `${f(`f = ${pairsTex(first)}`)} and ${f(`g = ${pairsTex(second)}`)}. What is ${f('g \\circ f')}? Write down its pairs.`,
    right: f(pairsTex(right)),
    accept: [`{${right.map(([a, b]) => `(${a}, ${b})`).join(', ')}}`],
    match: 'math',
    wrong: wrong.map((w) => f(pairsTex(w))),
    more: isNew(other)
      .filter((w) => !wrong.some((x) => pairsTex(x) === pairsTex(w)))
      .map((w) => f(pairsTex(w))),
    why: `Walk on from where the first arrow ends. For example, 1 goes to ${f(ends[0])}, and from there to ${f(values[0])}.`,
  };
}

function setShift(rng) {
  const n = rng.pick([7, 10, 12, 24, 26]);
  const [k, x] = [rng.int(2, n - 1), rng.int(0, n - 1)];
  const y = (x + k) % n;
  if (rng.int(0, 1)) {
    const near = without([x + k, (y + 1) % n, abs(x - k), mod(y - 1, n)], y);
    return length(`What is ${f(`(${x} + ${k}) \\bmod ${n}`)}?`, y, near, `Divide ${x + k} by ${n}, and take the rest.`);
  }
  const start = `${f(`f(x) = (x + ${k}) \\bmod ${n}`)} moves the numbers from 0 to ${n - 1} in a circle.`;
  const near = without([(y + k) % n, abs(y - k), y, (x + 1) % n, mod(x - 1, n)], x);
  const why = `Go back by ${k}, and start again at the end if you fall below 0. Check it: ${f(`(${x} + ${k}) \\bmod ${n} = ${y}`)}.`;
  return length(`${start} What is ${f(`f^{-1}(${y})`)}?`, x, near, why);
}

/** All the pairs that you get by walking on, too. */
function reachable(pairs) {
  let now = pairs;
  for (;;) {
    const all = now;
    const found = all.flatMap(([a, b]) => all.filter(([c]) => c === b).map(([, d]) => [a, d]));
    now = uniqueBy([...all, ...found], String);
    if (now.length === all.length) return now;
  }
}

const RELATION_TESTS = [
  ['reflexive', (r) => ONE_TO_THREE.every((x) => hasPair(r, [x, x])), 'Each of 1, 2 and 3 needs a pair with itself.'],
  ['symmetric', (r) => r.every(([a, b]) => hasPair(r, [b, a])), 'Each pair needs its mirror image.'],
  ['transitive', (r) => reachable(r).length === r.length, 'Two pairs in a row always need the shortcut.'],
  ['antisymmetric', (r) => r.every(([a, b]) => a === b || !hasPair(r, [b, a])), 'No pair of two different numbers may come with its mirror image.'],
];

function setProperty(rng) {
  const [name, test, why] = rng.pick(RELATION_TESTS);
  const [good, bad] = [[], []];
  while (!good.length || bad.length < 3) {
    const hasLoops = rng.int(0, 1) === 1;
    const isTaken = ([a, b]) => (hasLoops && a === b) || (rng.int(0, 2) === 0 && (a !== b || !hasLoops));
    const links = ONE_TO_THREE.flatMap((a) => ONE_TO_THREE.map((b) => [a, b])).filter(isTaken);
    const where = test(links) ? good : bad;
    if (links.length >= 2 && links.length <= 5 && !where.includes(pairsTex(links))) where.push(pairsTex(links));
  }
  return { prompt: `Which relation on ${f(setTex(ONE_TO_THREE))} is ${name}?`, right: f(good[0]), wrong: bad.slice(0, 3).map(f), why };
}

function setMissing(rng) {
  const [a, b, c, d] = rng.shuffled([1, 2, 3, 4]);
  const links = byText([
    [a, b],
    [b, c],
    [d, c],
  ]);
  const [ask, right] = [`Which pair do you have to add to make ${f(pairsTex(links))} transitive?`, `(${a}, ${c})`];
  const wrong = [`(${c}, ${a})`, `(${a}, ${d})`, `(${b}, ${d})`, `(${b}, ${a})`].map(f);
  const why = `${f(`(${a}, ${b})`)} and ${f(`(${b}, ${c})`)} are two steps in a row, so you need the shortcut. No other two pairs follow each other.`;
  return { prompt: ask, right: f(right), accept: [right], match: 'math', wrong, why };
}

function setClass(rng) {
  const [m, n] = [rng.int(3, 7), rng.int(18, 30)];
  const a = rng.int(1, m - 1) + m * rng.int(0, 1);
  const rest = a % m;
  const second = rest > 2 ? inSteps(rest, n, rest) : inSteps(rest + 1, n, m);
  const wrong = [inSteps(m, n, m), second, inSteps(rest + m, n, m), inSteps((rest + 1) % m || m, n, m)];
  const why = `They all leave the rest ${rest} when you divide by ${m}. So start at ${rest}, and go on in steps of ${m}.`;
  return setOf(`Which whole numbers from 1 to ${n} are congruent to ${a} modulo ${m}?`, inSteps(rest, n, m), wrong, why);
}

function setCongruent(rng) {
  const [m, a] = [rng.int(3, 12), rng.int(10, 40)];
  const good = a + m * rng.pick([-2, -1, 1, 2, 3]);
  const gaps = rng.shuffled(range(1 - m, m - 1).filter((d) => d)).slice(0, 3);
  const line = (b) => f(`${a} \\equiv ${b} \\pmod{${m}}`);
  const [low, high] = [Math.min(a, good), Math.max(a, good)];
  return {
    prompt: 'Which one is true?',
    right: line(good),
    wrong: gaps.map((d) => line(good + d)),
    why: `The difference has to be divisible by ${m}: ${f(`${high} - ${inBrackets(low)} = ${high - low}`)}.`,
  };
}

const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

function setWeekday(rng) {
  const [start, n] = [rng.int(0, 6), rng.int(20, 200)];
  const right = WEEKDAYS[(start + n) % 7];
  const wrong = rng.shuffled(WEEKDAYS.filter((d) => d !== right)).slice(0, 3);
  const rest = `${n % 7} day${n % 7 === 1 ? '' : 's'}`;
  return {
    prompt: `Today is ${WEEKDAYS[start]}. Which day of the week is it in ${n} days?`,
    right,
    accept: [right, right.slice(0, 3)],
    wrong,
    why: `Only the rest after dividing by 7 counts: ${f(`${n} = ${Math.floor(n / 7)} ${DOT} 7 + ${n % 7}`)}. So go on by ${rest}.`,
  };
}

function setClasses(rng) {
  const [kind, n] = [rng.int(0, 2), rng.int(4, 12)];
  if (kind === 0) {
    const ask = `On the whole numbers from ${f(-n)} to ${f(n)}, two numbers count as the same if they have the same square. How many classes are there?`;
    const why = `0 is alone, and each of the numbers from 1 to ${n} shares a class with its opposite.`;
    return length(ask, n + 1, without([n, 2 * n + 1, 2 * n, n + 2], n + 1), why);
  }
  if (kind === 1) {
    const ask = `On all the whole numbers, two numbers count as the same if their difference is divisible by ${n}. How many classes are there?`;
    return length(ask, n, without([n - 1, n + 1, 2 * n, 2], n), `There's one class for each rest: 0, 1, 2 and so on up to ${n - 1}.`);
  }
  const digits = rng.int(2, 5);
  const start = `On the whole numbers from 1 to ${10 ** digits - 1}, two numbers count as the same if they have equally many digits.`;
  const why = `There's one class for each number of digits, from 1 to ${digits}.`;
  return length(`${start} How many classes are there?`, digits, without([digits + 1, digits - 1, 9, 10], digits), why);
}

function setClosure(rng) {
  const isCircle = rng.int(0, 1) === 1;
  let n = rng.int(3, 7);
  if (isCircle) n = rng.int(3, 5);
  const names = [...'abcdfgh'].slice(0, n);
  const links = names.slice(1).map((b, i) => [names[i], b]);
  if (isCircle) links.push([names.at(-1), names[0]]);
  const right = isCircle ? n * n : (n * (n - 1)) / 2;
  const why = isCircle
    ? `You can get everywhere from everywhere, also back to the start: ${f(`${n} ${DOT} ${n} = ${right}`)}.`
    : `Each letter leads to all the later ones: ${f(
        `${range(1, n - 1)
          .reverse()
          .join(' + ')} = ${right}`,
      )}.`;
  const near = without([links.length, n * n - n, (n * (n - 1)) / 2, n * n, right + 1], right);
  return length(`How many pairs does the transitive closure of ${f(pairsTex(links))} have?`, right, near, why);
}

function setOrder(rng) {
  const names = rng.shuffled(['a', 'b', 'c', 'd', 'f']);
  // prettier-ignore
  const links = rng.pick([['01', '13', '23', '34'], ['02', '12', '23', '24'], ['01', '02', '13', '24'], ['03', '13', '24', '34']]).map((p) => [...p].map((i) => names[i]));
  const fits = (order) => links.every(([a, b]) => order.indexOf(a) < order.indexOf(b));
  const row = (order) => f(order.join(', '));
  const wrong = [];
  while (wrong.length < 3) {
    const order = rng.shuffled(names);
    if (!fits(order) && !wrong.includes(row(order))) wrong.push(row(order));
  }
  const said = byText(links).map(([a, b]) => `${f(a)} before ${f(b)}`);
  const why = 'Check each rule one after the other. A single broken one is enough to throw an order out.';
  return { prompt: `These have to be done in the right order: ${said.join(', ')}. Which order works?`, right: row(names), wrong, why };
}

function setHasse(rng) {
  const divisors = divisorsOf(rng.pick([6, 8, 10, 12, 15, 16, 18, 20, 24, 27, 28, 30, 32, 42]));
  const isBelow = (a, b) => a < b && b % a === 0;
  const below = divisors.flatMap((a) => divisors.filter((b) => isBelow(a, b)).map((b) => [a, b]));
  const right = below.filter(([a, b]) => !divisors.some((c) => isBelow(a, c) && isBelow(c, b))).length;
  const ask = `"Divides" is an order on ${f(setTex(divisors))}. How many lines does its Hasse diagram have?`;
  const near = without([below.length, divisors.length, right + 1, right - 1, below.length + divisors.length], right);
  const why = "Draw a line only if nothing lies between the two numbers. That's when the larger one is a prime number times the smaller one.";
  return length(ask, right, near, why);
}

function setList(rng) {
  const [kind, k] = [rng.int(0, 2), rng.int(6, 60)];
  const start = `The list ${f('0, 1, -1, 2, -2, 3, -3, \\ldots')} has all the whole numbers. The 0 is at place 0.`;
  if (kind === 0) {
    const why = `The positive numbers have the odd places: 1 is at 1, 2 is at 3, and ${k} is at ${f(`2 ${DOT} ${k} - 1`)}.`;
    return length(`${start} At which place is ${f(k)}?`, 2 * k - 1, without([2 * k, 2 * k + 1, k, 2 * k - 2], 2 * k - 1), why);
  }
  if (kind === 1) {
    const why = `The negative numbers have the even places: ${f(-1)} is at 2, ${f(-2)} is at 4, and ${f(-k)} is at ${f(`2 ${DOT} ${k}`)}.`;
    return length(`${start} At which place is ${f(-k)}?`, 2 * k, without([2 * k - 1, 2 * k + 1, k, -2 * k], 2 * k), why);
  }
  const right = k % 2 ? (k + 1) / 2 : -k / 2;
  const why = `${k} is ${k % 2 ? 'odd, so the number is positive' : 'even, so the number is negative'}.`;
  return length(`${start} Which number is at place ${k}?`, right, without([-right, k, right + 1, right - 1], right), why);
}

function setDiagonal(rng) {
  const rows = upTo(4, () => upTo(4, () => rng.pick([0, 1, 2, 3, 4, 4, 5, 6, 7, 8, 9])));
  const digits = (ds) => `0.${ds.join('')}`;
  const flip = (ds) => ds.map((d) => (d === 4 ? 5 : 4));
  const diagonal = rows.map((r, i) => r[i]);
  const right = flip(diagonal);
  const wrong = [diagonal, flip(rows[0]), flip(rows.map((r) => r[0])), flip(rows.map((r, i) => r[3 - i]))];
  const others = without(wrong.map(digits), digits(right));
  const shown = rows.map((r) => f(digits(r)));
  const start = `A list of numbers starts with ${shown.slice(0, 3).join(', ')} and ${shown[3]}.`;
  const ask = `${start} Build a new number from the diagonal: a 4 becomes a 5, and everything else becomes a 4. How does it start?`;
  const more = right.map((_, i) => digits(right.map((d, j) => (i === j ? 9 - d : d)))).filter((w) => !others.includes(w));
  return {
    prompt: ask,
    right: f(digits(right)),
    accept: [digits(right)],
    match: 'math',
    wrong: others.map(f),
    more: more.map(f),
    why: `The diagonal is ${diagonal.join(', ')}: the first digit of the first number, the second digit of the second one, and so on.`,
  };
}

const COUNTABLE = [
  'the whole numbers',
  'the fractions',
  'the even numbers',
  'all the texts that can be written with 26 letters',
  'all pairs of whole numbers',
  'the prime numbers',
  'all the computer programs',
  'the multiples of 1000',
];
const UNCOUNTABLE = [
  'the real numbers',
  'the real numbers between 0 and 1',
  'all the subsets of the natural numbers',
  'all the endless rows of 0 and 1',
  "the numbers that aren't fractions",
  'the points of a plane',
];

function setCountable(rng) {
  const [word, one, three, why] = rng.int(0, 1)
    ? ['uncountable', UNCOUNTABLE, COUNTABLE, 'No list can hold all of them, not even an endless one. The other three fit into a list.']
    : ['countable', COUNTABLE, UNCOUNTABLE, 'You can put them in a list so that each one comes up at some point. For the other three, no list is enough.'];
  return { prompt: `Which of these sets is ${word}?`, right: rng.pick(one), wrong: rng.shuffled(three).slice(0, 3), why };
}

/** A counting question. A wrong answer that isn't above 0 is left out. */
const sure = (ask, right, wrong, why) =>
  length(
    ask,
    right,
    without(wrong, right).filter((w) => w > 0),
    why,
  );
const productText = (values) => values.join(` ${DOT} `);
const overText = (top, bottom) => `\\frac{${top}}{${bottom}}`;
const chooseText = (n, k) => `\\binom{${n}}{${k}}`;
/** The k whole numbers from n down. */
const countDown = (n, k) => upTo(k, (i) => n - i);
const perm = (n, k) => product(countDown(n, k));

function cntMenu(rng) {
  const [a, b, c] = [rng.int(2, 6), rng.int(3, 8), rng.int(2, 5)];
  const right = a * b * c;
  const ask = `A menu has ${a} starters, ${b} main dishes and ${c} desserts. How many meals with one of each can you put together?`;
  return sure(ask, right, [a + b + c, a * b + c, a * b, right * 2], `One step after the other, so multiply: ${f(`${productText([a, b, c])} = ${right}`)}.`);
}

function cntShelf(rng) {
  const [a, b, both] = [rng.int(5, 20), rng.int(4, 15), rng.int(0, 1)];
  const ask = `A shelf has ${a} novels and ${b} comics. `;
  if (both) {
    const why = `"And" multiplies: ${f(`${a} ${DOT} ${b} = ${a * b}`)}.`;
    return sure(`${ask}You take one novel and one comic. How many ways are there?`, a * b, [a + b, a * b - 1, 2 * a * b, a * (b - 1)], why);
  }
  return sure(`${ask}You take one book. How many ways are there?`, a + b, [a * b, a + b - 1, 2 * (a + b), a], `"Or" adds: ${f(`${a} + ${b} = ${a + b}`)}.`);
}

function cntCode(rng) {
  const [size, n, twice] = [rng.int(4, 9), rng.int(3, 4), rng.int(0, 1)];
  const [every, once] = [size ** n, perm(size, n)];
  const ask = `A code has ${n} places, and each one is a digit from 1 to ${size}.`;
  if (twice) {
    const why = `There are ${size} choices for each place: ${f(`${size}^${n} = ${every}`)}.`;
    return sure(`${ask} How many codes are there?`, every, [once, size * n, n ** size, size ** (n - 1)], why);
  }
  const why = `There's one choice less for each place: ${f(`${productText(countDown(size, n))} = ${once}`)}.`;
  return sure(`${ask} No digit comes twice. How many codes are there?`, once, [every, size * n, choose(size, n), once * 2], why);
}

function cntRoads(rng) {
  const [a, b, c] = [rng.int(2, 7), rng.int(2, 7), rng.int(1, 5)];
  const right = a * b + c;
  const straight = c === 1 ? 'is 1 road' : `are ${c} roads`;
  const ask = `There are ${a} roads from Ash to Birch and ${b} from Birch to Cedar. There ${straight} straight from Ash to Cedar. In how many ways can you get from Ash to Cedar, without going back?`;
  return sure(ask, right, [a + b + c, a * b * c, a * b, a * (b + c)], `Through Birch or straight: ${f(`${a} ${DOT} ${b} + ${c} = ${right}`)}.`);
}

function cntRest(rng) {
  const [size, n] = [rng.int(4, 10), rng.int(2, 4)];
  const last = size - 1;
  const digit = rng.int(0, last);
  const [every, none] = [size ** n, last ** n];
  const ask = `A code has ${n} places, and each one is a digit from 0 to ${last}. How many codes have at least one ${digit}?`;
  const why = `Take the codes without it away from all of them: ${f(`${size}^${n} - ${last}^${n} = ${every} - ${none}`)}.`;
  return sure(ask, every - none, [none, n * size ** (n - 1), n * last ** (n - 1), every - none - 1], why);
}

function cntApart(rng) {
  const n = rng.int(4, 7);
  const [every, beside] = [factorial(n), 2 * factorial(n - 1)];
  const ask = `${n} people stand in a row, and two of them don't want to stand side by side. In how many ways can they stand?`;
  const why = `Glue the two together to count the bad rows: ${f(`${n}! - 2 ${DOT} ${n - 1}! = ${every} - ${beside}`)}.`;
  return sure(ask, every - beside, [every, beside, every - beside / 2, every - 2], why);
}

function cntOrder(rng) {
  const n = rng.int(3, 8);
  const right = factorial(n);
  const thing = rng.pick(['songs', 'books', 'photos', 'flags', 'cards']);
  const why = `${f(`${n}! = ${productText(countDown(n, n))} = ${right}`)}.`;
  return sure(`In how many orders can you put ${n} different ${thing}?`, right, [n * n, (n * (n + 1)) / 2, right / n, 2 ** n], why);
}

function cntPodium(rng) {
  const [n, k] = [rng.int(6, 12), rng.int(2, 3)];
  const right = perm(n, k);
  const jobs = k === 2 ? 'a chair and a deputy' : 'a chair, a deputy and a treasurer';
  const ask = `A club with ${n} members needs ${jobs}, all of them different people. How many ways are there?`;
  const why = `There's one choice less for each job: ${f(`${productText(countDown(n, k))} = ${right}`)}.`;
  return sure(ask, right, [n ** k, choose(n, k), n * k, right / (n - k + 1)], why);
}

function cntGlue(rng) {
  const [a, b] = [rng.int(2, 4), rng.int(2, 4)];
  const right = factorial(a) * factorial(b + 1);
  const ask = `${a} cats and ${b} dogs stand in a row, and all the cats stand together. How many ways are there?`;
  const why = `The cats are one block with ${f(`${a}!`)} orders inside, and with the dogs there are ${b + 1} things in a row: ${f(`${a}! ${DOT} ${b + 1}! = ${right}`)}.`;
  return sure(ask, right, [factorial(a + b), factorial(a) * factorial(b), factorial(b + 1), 2 * right], why);
}

function cntGaps(rng) {
  const b = rng.int(2, 5);
  const a = rng.int(2, Math.min(3, b + 1));
  const [dogs, gaps] = [factorial(b), perm(b + 1, a)];
  const ask = `${a} cats and ${b} dogs stand in a row, and no two cats stand side by side. How many ways are there?`;
  const chosen = f(`${productText(countDown(b + 1, a))} = ${gaps}`);
  const why = `The dogs have ${f(`${b}! = ${dogs}`)} orders and make ${b + 1} gaps. The cats choose gaps: ${chosen}. Multiply.`;
  const every = factorial(a + b);
  return sure(ask, dogs * gaps, [every, dogs * choose(b + 1, a), dogs * factorial(a), every - factorial(a) * factorial(b + 1)], why);
}

const COUNT_WORDS =
  'BOOK KAYAK BANANA PEPPER COFFEE LETTER CHEESE TATTOO BALLOON SUCCESS BUBBLE PUZZLE TOMATO COCOA RADAR EERIE MUMMY BAMBOO POPPY APPLE ROTOR CANAL HAMMER KITTEN'.split(
    ' ',
  );

function cntWord(rng) {
  const word = rng.pick(COUNT_WORDS);
  const n = word.length;
  const kinds = [...new Set(word)];
  const sizes = kinds.map((c) => word.split(c).length - 1).filter((k) => k > 1);
  const right = factorial(n) / product(sizes.map(factorial));
  const over = overText(`${n}!`, productText(sizes.map((k) => `${k}!`)));
  const wrong = [factorial(n), div(factorial(n), total(sizes)), right * 2, div(right, 2), factorial(kinds.length)];
  const ask = `How many different words can you make from the letters of ${word}? They don't have to mean anything.`;
  return sure(ask, right, wrong, `Divide by the orders of the equal letters: ${f(`${over} = ${right}`)}.`);
}

function cntRound(rng) {
  const [ring, n] = [rng.int(0, 1), rng.int(4, 8)];
  const seats = factorial(n - 1);
  const over = overText(`${n}!`, ring ? `${n} ${DOT} 2` : n);
  if (ring) {
    const ask = `${n} different beads are on a ring, and you can turn the ring over. How many different rings are there?`;
    const why = `Turning gives ${n} equal ones and the mirror doubles that: ${f(`${over} = ${seats / 2}`)}.`;
    return sure(ask, seats / 2, [seats, factorial(n), factorial(n) / 2, div(seats, 4)], why);
  }
  const ask = `${n} people sit down at a round table. Only who sits next to whom on which side counts. How many ways are there?`;
  const why = `All ${n} turns of the table are the same: ${f(`${over} = ${n - 1}! = ${seats}`)}.`;
  return sure(ask, seats, [factorial(n), seats / 2, n * n, factorial(n - 2)], why);
}

function cntPartners(rng) {
  const n = rng.int(2, 5);
  const odd = upTo(n, (i) => 2 * (n - i) - 1);
  const right = product(odd);
  const why = `The first one has ${2 * n - 1} possible partners, the next one that's left has two less, and so on: ${f(`${productText(odd)} = ${right}`)}.`;
  const wrong = [choose(2 * n, 2), factorial(2 * n) / 2 ** n, factorial(n), right * 2, right + n];
  return sure(`In how many ways can you split ${2 * n} people into ${n} pairs?`, right, wrong, why);
}

function cntTeam(rng) {
  const n = rng.int(5, 12);
  const k = rng.int(2, Math.min(4, n - 2));
  const right = choose(n, k);
  const over = overText(productText(countDown(n, k)), productText(countDown(k, k)));
  const why = `${f(`${chooseText(n, k)} = ${over} = ${right}`)}.`;
  return sure(`How many teams of ${k} can you choose from ${n} people?`, right, [perm(n, k), n * k, choose(n, k - 1), choose(n - 1, k)], why);
}

function cntOnes(rng) {
  const n = rng.int(5, 10);
  const k = rng.int(2, n - 2);
  const right = choose(n, k);
  const why = `Choose the places for the ones: ${f(`${chooseText(n, k)} = ${right}`)}.`;
  const wrong = [2 ** n, n * k, 2 ** k, choose(n, k - 1), choose(n - 1, k)];
  return sure(`How many rows of ${n} digits, each 0 or 1, have exactly ${k} ones?`, right, wrong, why);
}

function cntCity(rng) {
  const [a, b] = [rng.int(3, 6), rng.int(2, 4)];
  const every = choose(a + b, b);
  const ask = `You go ${a} blocks to the right and ${b} blocks up, and never back.`;
  if (rng.int(0, 1)) {
    const why = `A way is a word with ${a} R and ${b} U: ${f(`${chooseText(a + b, b)} = ${every}`)}.`;
    return sure(`${ask} How many ways are there?`, every, [a * b, 2 ** (a + b), choose(a + b, b - 1), every - 1, (a + 1) * (b + 1)], why);
  }
  const [c, d] = [rng.int(1, a - 1), rng.int(1, b - 1)];
  const [first, then] = [choose(c + d, d), choose(a + b - c - d, b - d)];
  const right = first * then;
  const line = `${chooseText(c + d, d)} ${DOT} ${chooseText(a + b - c - d, b - d)} = ${first} ${DOT} ${then} = ${right}`;
  const wrong = [every, first + then, every - right, first * every];
  return sure(
    `${ask} You have to pass the corner that's ${c} to the right and ${d} up. How many ways are there?`,
    right,
    wrong,
    `To the corner and then on: ${f(line)}.`,
  );
}

function cntCommittee(rng) {
  const [a, b] = [rng.int(4, 8), rng.int(4, 8)];
  const [i, j] = [rng.int(1, 3), rng.int(1, 3)];
  const [one, two] = [choose(a, i), choose(b, j)];
  const why = `Two steps, so multiply: ${f(`${chooseText(a, i)} ${DOT} ${chooseText(b, j)} = ${one} ${DOT} ${two} = ${one * two}`)}.`;
  const wrong = [one + two, choose(a + b, i + j), perm(a, i) * perm(b, j), i * a * j * b];
  return sure(`You choose ${i} of ${a} women and ${j} of ${b} men for a team. How many teams are there?`, one * two, wrong, why);
}

function cntOneTeacher(rng) {
  const [a, b, k] = [rng.int(2, 5), rng.int(4, 7), rng.int(2, 3)];
  const [every, none] = [choose(a + b, k), choose(b, k)];
  const why = `Take the teams with no teacher away: ${f(`${chooseText(a + b, k)} - ${chooseText(b, k)} = ${every} - ${none}`)}.`;
  const wrong = [a * choose(a + b - 1, k - 1), every, none, a * choose(b, k - 1)];
  return sure(`A team of ${k} is chosen from ${a} teachers and ${b} students. How many teams have at least one teacher?`, every - none, wrong, why);
}

function cntTwoAbove(rng) {
  const n = rng.int(6, 12);
  const k = rng.int(1, n - 2);
  const [a, b] = [choose(n, k), choose(n, k + 1)];
  const ask = `${f(`${chooseText(n, k)} = ${a}`)} and ${f(`${chooseText(n, k + 1)} = ${b}`)}. What is ${f(chooseText(n + 1, k + 1))}?`;
  const why = `Each number in the triangle is the sum of the two above it: ${f(`${a} + ${b} = ${a + b}`)}.`;
  return sure(ask, a + b, [a * b, abs(a - b), 2 * b, 2 * a, a + b + 1], why);
}

function cntFront(rng) {
  const [c, n] = [rng.int(1, 4), rng.int(4, 7)];
  const k = rng.int(1, n - 1);
  const some = choose(n, k);
  const right = some * c ** (n - k);
  const why = `Take the x from ${k} of the ${n} brackets, and the ${c} from the others: ${f(`${chooseText(n, k)} ${DOT} ${c}^${n - k} = ${right}`)}.`;
  const ask = `Which number stands in front of ${f(k === 1 ? 'x' : `x^${k}`)} in ${f(`(x + ${c})^${n}`)}?`;
  return sure(ask, right, [some, some * c, some * c ** k, c ** (n - k), right + some], why);
}

function cntShakes(rng) {
  let [n, each] = [rng.int(5, 14), rng.int(2, 4)]; // prettier-ignore
  if ((n * each) % 2) n += 1;
  const sum = n * each;
  const why = `The sum ${f(`${n} ${DOT} ${each} = ${sum}`)} counts each handshake twice.`;
  const ask = `At a party with ${n} people, each one shook exactly ${each} hands. How many handshakes were there?`;
  return sure(ask, sum / 2, [sum, choose(n, 2), sum - 1, n + each], why);
}

function cntScoops(rng) {
  const [kinds, k] = [rng.int(3, 7), rng.int(2, 6)];
  const right = choose(kinds + k - 1, k);
  const ask = `A shop has ${kinds} kinds of donuts. How many different boxes of ${k} are there, if you may take a kind several times?`;
  const why = `${k} stars and ${kinds - 1} bars: ${f(`${chooseText(kinds + k - 1, k)} = ${right}`)}.`;
  return sure(ask, right, [kinds ** k, choose(kinds + k, k), kinds * k, k ** kinds, right + 1], why);
}

function cntEquation(rng) {
  const [letters, least] = [rng.int(3, 4), rng.int(0, 1)];
  const n = rng.int(5, 12);
  const left = n - least * letters;
  const right = choose(left + letters - 1, letters - 1);
  const other = least ? choose(n + letters - 1, letters - 1) : choose(n - 1, letters - 1);
  const why = `${left} stars and ${letters - 1} bars: ${f(`${chooseText(left + letters - 1, letters - 1)} = ${right}`)}.`;
  const names = [...'xyzw'].slice(0, letters).join(' + ');
  const ask = `How many solutions with whole numbers from ${least} up does ${f(`${names} = ${n}`)} have?`;
  const wrong = [other, n < 6 ? letters ** n : n * letters, choose(n, letters), right + letters];
  return sure(ask, right, wrong, least ? `First give 1 to each letter. Then ${why}` : why);
}

function cntSocks(rng) {
  const [colors, same] = [rng.int(3, 8), rng.int(2, 4)];
  const right = colors * (same - 1) + 1;
  const ask = `A drawer has many socks in ${colors} colors. How many do you have to take without looking to be sure of ${same} with the same color?`;
  const why = `In the worst case, you have ${same - 1} of each color, and that's ${colors * (same - 1)}. The next one decides it.`;
  return sure(ask, right, [colors * same, right - 1, colors + same, same, colors + 1], why);
}

function cntFullest(rng) {
  const [holes, things] = [rng.int(3, 12), rng.int(20, 100)];
  const right = Math.ceil(things / holes);
  const why = `With at most ${right - 1} in each box, there would be room for only ${holes * (right - 1)}.`;
  const ask = `${things} letters go into ${holes} boxes. How many letters does the fullest box have at least?`;
  return sure(ask, right, [div(things, holes), right + 1, right - 1, things - holes, holes], why);
}

const WRONG_HATS = [1, 0, 1, 2, 9, 44, 265, 1854];

function cntHats(rng) {
  const n = rng.int(4, 7);
  const k = rng.int(0, 2);
  const [some, rest] = [choose(n, k), WRONG_HATS[n - k]];
  const right = some * rest;
  const words = ['nobody gets', 'exactly one person gets', 'exactly two people get'][k];
  const both = f(`${some} ${DOT} D_${n - k} = ${some} ${DOT} ${rest} = ${right}`);
  const why = k ? `Choose who is right in ${some} ways, and all the others are wrong: ${both}.` : `There are ${f(`D_${n} = ${rest}`)} such orders.`;
  const wrong = [factorial(n) - right, some * factorial(n - k), WRONG_HATS[n - 1], factorial(n - 1), rest];
  return sure(`${n} people take their hats back without looking. In how many ways does it happen that ${words} the right hat?`, right, wrong, why);
}

const ontoCount = (n, k) => total(upTo(k + 1, (j) => (j % 2 ? -1 : 1) * choose(k, j) * (k - j) ** n));

function cntNobodyEmpty(rng) {
  const k = rng.int(2, 4);
  const n = rng.int(k + 1, 6);
  const right = ontoCount(n, k);
  const why = `Take away the ways that miss one child, and put back what you took away twice. It's ${f(right)} of the ${f(`${k}^${n} = ${k ** n}`)} ways.`;
  const ask = `${n} different toys go to ${k} children, and each child gets at least one. How many ways are there?`;
  return sure(ask, right, [k ** n, right / factorial(k), k ** n - k, perm(n, k), n ** k], why);
}

function cntGroups(rng) {
  const [n, most] = [rng.int(4, 8), rng.int(2, 4)];
  const k = Math.min(most, n - 1);
  const [joins, alone] = [k, k - 1].map((j) => ontoCount(n - 1, j) / factorial(j));
  const right = k * joins + alone;
  const before = `${n - 1} people can split into ${k - 1} group${plural(k - 1)} in ${alone} way${plural(alone)}, and into ${k} groups in ${joins} way${plural(joins)}.`;
  const why = `The last person is alone, or joins one of the ${k} groups: ${f(`${alone} + ${k} ${DOT} ${joins} = ${right}`)}.`;
  const wrong = [joins + alone, k * (joins + alone), joins + k * alone, k * joins];
  return sure(`${before} In how many ways can ${n} people split into ${k} groups?`, right, wrong, why);
}

/** Ways to write n as a sum of k parts, in any order. */
const splitCount = (n, k) => (n <= 0 || k <= 0 ? Number(n === 0 && k === 0) : splitCount(n - 1, k - 1) + splitCount(n - k, k));

function cntSums(rng) {
  const [kind, n] = [rng.int(0, 2), rng.int(5, 9)];
  const unordered = total(range(1, n).map((k) => splitCount(n, k)));
  const start = `In how many ways can you write ${n} as a sum of`;
  if (kind === 0) {
    const right = 2 ** (n - 1);
    const ask = `${start} whole numbers from 1 up, if the order counts? The number alone counts, too.`;
    const why = `There are ${n - 1} gaps between ${n} ones, and each one gets a plus or not: ${f(`2^{${n - 1}} = ${right}`)}.`;
    return sure(ask, right, [unordered, 2 ** n, right - 1, n * n], why);
  }
  if (kind === 1) {
    const k = rng.int(2, 4);
    const right = choose(n - 1, k - 1);
    const why = `Choose ${k - 1} of the ${n - 1} gaps for a plus: ${f(`${chooseText(n - 1, k - 1)} = ${right}`)}.`;
    const wrong = [splitCount(n, k), choose(n, k), 2 ** (n - 1), choose(n + k - 1, k - 1)];
    return sure(`${start} ${k} whole numbers from 1 up, if the order counts?`, right, wrong, why);
  }
  const k = rng.int(2, 3);
  const right = splitCount(n, k);
  const ask = `${start} ${k} whole numbers from 1 up, if the order doesn't count?`;
  return sure(ask, right, [choose(n - 1, k - 1), unordered, right + 1, right + 2], 'Write the largest part first, and go through them one by one.');
}

const numbered = (c, x) => (c === 1 ? x : `${c}${x}`);

function cntFollow(rng) {
  const [p, q] = [rng.int(1, 3), rng.int(1, 3)];
  const values = [rng.int(0, 3), rng.int(1, 4)];
  while (values.length < 6) values.push(p * values.at(-1) + q * values.at(-2));
  const rule = `a_n = ${numbered(p, 'a_{n-1}')} + ${numbered(q, 'a_{n-2}')}`;
  const last = rng.int(4, 5);
  const [before, earlier] = [values[last - 1], values[last - 2]];
  const right = values[last];
  const ask = `${f(rule)} with ${f(`a_0 = ${values[0]}`)} and ${f(`a_1 = ${values[1]}`)}. What is ${f(`a_${last}`)}?`;
  const why = `Step by step: ${values.slice(0, last + 1).join(', ')}.`;
  return sure(ask, right, [before, right + 1, p * earlier + q * before, before + earlier, right + p], why);
}

function cntStairs(rng) {
  const steps = rng.pick([[1, 2], [1, 3], [1, 2, 3], [2, 3], [1, 4]]); // prettier-ignore
  const n = rng.int(5, 9);
  const some = [1];
  for (let i = 1; i <= n; i += 1) some.push(total(steps.filter((s) => s <= i).map((s) => some[i - s])));
  const words = steps.length === 2 ? steps.join(' or ') : '1, 2 or 3';
  const ask = `You go up ${n} stairs. With each step, you take ${words} of them. How many ways are there?`;
  const why = `Look at the last step: the ways to stair n are the sum of the ways ${steps.join(' and ')} stairs before. That gives ${some.slice(1).join(', ')}.`;
  return sure(ask, some[n], [some[n - 1], some[n] + 1, 2 ** (n - 1), n, some[n] + some[n - 1]], why);
}

function cntFormula(rng) {
  const r = rng.int(2, 6);
  const s = rng.int(1, r - 1);
  const [a, b] = [rng.int(1, 3), rng.int(1, 3)];
  const part = (c, x) => (x === 1 ? String(c) : `${c === 1 ? '' : `${c} ${DOT} `}${x}^n`);
  const shown = (c, d, x, y) => `${part(c, x)} + ${part(d, y)}`;
  const right = shown(a, b, r, s);
  const wrong = without([shown(b, a, r, s), shown(a, b, r + 1, s), shown(a + 1, b, r, s), shown(a, b + 1, r, s)], right);
  const [p, q] = [r + s, r * s];
  const start = `${f(`a_0 = ${a + b}`)} and ${f(`a_1 = ${a * r + b * s}`)}`;
  return {
    prompt: `${f(`a_n = ${p}a_{n-1} - ${q}a_{n-2}`)} with ${start}. What's the formula for ${f('a_n')}?`,
    right: f(right),
    accept: [right.replaceAll(DOT, '*')],
    match: 'math',
    wrong: wrong.slice(0, 3).map(f),
    why: `${f(`x^2 = ${p}x - ${q}`)} has the solutions ${r} and ${s}. The start gives the numbers in front.`,
  };
}

function cntGrowth(rng) {
  const r = rng.int(2, 9);
  const s = rng.pick(range(-r + 1, r - 1).filter((v) => v));
  const [p, q] = [r + s, -r * s];
  const middle = `${numbered(p, 'a_{n-1}')} `;
  const rule = `${middle}${q < 0 ? '- ' : '+ '}${numbered(abs(q), 'a_{n-2}')}`;
  const why = `The solutions are ${f(r)} and ${f(s)}, because their sum is ${f(p)} and their product is ${f(r * s)}.`;
  const ask = `What is the largest solution of the characteristic equation of ${f(`a_n = ${rule}`)}?`;
  return sure(ask, r, [abs(s), r + 1, p, abs(q), r + 2], why);
}

function cntCoins(rng) {
  const coins = rng.pick([[1, 2], [1, 2, 5], [1, 5, 10], [2, 5], [1, 3], [1, 2, 3], [2, 3], [1, 5], [1, 2, 4]]); // prettier-ignore
  const amount = rng.int(6, 20);
  const some = [1, ...upTo(amount, () => 0)];
  for (const coin of coins) for (let i = coin; i <= amount; i += 1) some[i] += some[i - coin];
  const right = some[amount];
  const last = coins.at(-1);
  const ask = `In how many ways can you pay ${amount} with coins of ${coins.slice(0, -1).join(', ')} and ${last}? The order doesn't count.`;
  const why = `Go through the number of coins of ${last}, and count what's possible for the rest.`;
  return sure(ask, right, [right + 1, right - 1, div(amount, last), right * 2, amount], why);
}

function cntBowl(rng) {
  const [a, b] = [rng.int(2, 5), rng.int(2, 5)];
  const k = rng.int(2, a + b - 1);
  const right = range(0, a).filter((i) => k - i >= 0 && k - i <= b).length;
  const bracket = (m) => `(1 + x${range(2, m).map((i) => ` + x^${i}`).join('')})`; // prettier-ignore
  const ask = `Which number stands in front of ${f(`x^${k}`)} in ${f(bracket(a) + bracket(b))}?`;
  return sure(ask, right, [k, k + 1, right + 1, right - 1, a * b], `Count the ways to reach the exponent ${k} with one power from each bracket.`);
}

const CATALAN = [1, 1, 2, 5, 14, 42, 132, 429];

function cntMatch(rng) {
  const [n, kind] = [rng.int(2, 6), rng.int(0, 2)];
  const right = CATALAN[n];
  const ask = [
    `In how many ways can you write ${n} pairs of brackets so that they match?`,
    `In how many ways can you cut a polygon with ${n + 2} corners into triangles, without cuts that cross?`,
    `In how many ways can you put brackets into a product of ${n + 1} factors, without changing their order?`,
  ][kind];
  const why = `It's the Catalan number ${f(`C_${n} = ${overText(1, n + 1)}${chooseText(2 * n, n)} = ${right}`)}.`;
  return sure(ask, right, [CATALAN[n - 1], choose(2 * n, n), CATALAN[n + 1], 2 ** n, right + n], why);
}

const RINGS = {
  4: ['-1.2, 1.2', '1.2, 1.2', '1.2, -1.2', '-1.2, -1.2'],
  5: ['0, 1.6', '1.52, 0.49', '0.94, -1.29', '-0.94, -1.29', '-1.52, 0.49'],
  6: ['0, 1.6', '1.39, 0.8', '1.39, -0.8', '0, -1.6', '-1.39, -0.8', '-1.39, 0.8'],
  7: ['0, 1.6', '1.25, 1', '1.56, -0.36', '0.69, -1.44', '-0.69, -1.44', '-1.56, -0.36', '-1.25, 1'],
};
const MAP = ['-3, 0', '-1.2, 1.3', '-1.2, -1.3', '1.2, 1.3', '1.2, -1.3', '3, 0'];
/** From, to, and where the number stands. */
const ROADS = [
  [0, 1, '-2.24, 0.85'],
  [0, 2, '-2.24, -0.85'],
  [1, 2, '-1.44, 0'],
  [1, 3, '0, 1.54'],
  [2, 3, '0.35, -0.05'],
  [2, 4, '0, -1.54'],
  [3, 4, '1.44, 0'],
  [3, 5, '2.24, 0.85'],
  [4, 5, '2.24, -0.85'],
];
const DOTS = 'abcdefg';

function drawing(spots, lines, alt, wide = '-2.3..2.3') {
  const dots = spots.map((spot, i) => `point (${spot}) "${DOTS[i]}"`);
  return [`alt: ${alt}`, 'grid: none', `x: ${wide}`, 'y: -2.1..2.1', ...lines, ...dots].join('\n');
}

const pairText = ([a, b, ...size]) => `(${[DOTS[a], DOTS[b], ...size].join(', ')})`;
const byPlace = (a, b) => a[0] - b[0] || a[1] - b[1];

/** A network with its drawing: n dots on a ring, with these lines. */
class Picture {
  constructor(n, lines) {
    this.lines = [...lines].sort(byPlace);
    this.net = new nets.Net(
      [...DOTS.slice(0, n)],
      this.lines.map(([a, b]) => [a, b, 1]),
    );
    this.text = `A network has the dots a to ${DOTS[n - 1]} and the lines ${this.lines.map(pairText).join(', ')}.`;
    const drawn = this.lines.map(([a, b]) => `segment (${RINGS[n][a]}) (${RINGS[n][b]})`);
    this.graph = drawing(RINGS[n], drawn, this.text);
  }

  ask(question, right, wrong, why) {
    return { ...sure(`${this.text} ${question}`, right, wrong, why), graph: this.graph };
  }
}

const everyPair = (n) => range(0, n - 1).flatMap((a) => range(a + 1, n - 1).map((b) => [a, b]));
const someNet = (rng, n, low, high) => {
  const pairs = rng.shuffled(everyPair(n));
  return new Picture(n, pairs.slice(0, rng.int(low, high)));
};
const steps2 = (way) => way.slice(1).map((b, i) => [way[i], b]);

function netLines(rng) {
  const n = rng.int(4, 7);
  const degrees = someNet(rng, n, n - 1, 2 * n - 2)
    .net.next.map((near) => near.length)
    .sort((a, b) => b - a);
  const sum = total(degrees);
  const ask = `The dots of a network have the degrees ${degrees.join(', ')}. How many lines does it have?`;
  return sure(ask, sum / 2, [sum, n, sum / 2 + 1, sum / 2 - 1], `The sum is ${sum}, and it counts each line twice.`);
}

function netDegree(rng) {
  const n = rng.int(5, 7);
  const shown = someNet(rng, n, n, 2 * n - 1);
  const d = rng.int(0, n - 1);
  const near = shown.net.next[d];
  const many = near.length;
  const why = many ? `The lines at ${DOTS[d]} go to ${shown.net.few(near)}.` : 'No line ends there.';
  return shown.ask(`What is the degree of ${DOTS[d]}?`, many, [many + 1, many - 1, many + 2, shown.lines.length], why);
}

function netRegular(rng) {
  const k = rng.int(3, 6);
  let n = rng.int(k + 2, 14);
  if ((n * k) % 2) n += 1;
  const right = (n * k) / 2;
  const ask = `In a network with ${n} dots, each dot has the degree ${k}. How many lines are there?`;
  return sure(ask, right, [n * k, choose(n, 2), n + k, right - 1], `The degrees add up to ${f(`${n} ${DOT} ${k} = ${n * k}`)}, twice the number of lines.`);
}

function netMissing(rng) {
  const n = rng.int(5, 12);
  const most = choose(n, 2);
  const m = rng.int(3, most - 2);
  const over = overText(`${n} ${DOT} ${n - 1}`, 2);
  const ask = `A network has ${n} dots and ${m} lines. How many lines does its complement have?`;
  const why = `There are ${f(`${over} = ${most}`)} pairs of dots, and ${m} of them are taken.`;
  return sure(ask, most - m, [most, m, n * n - m, most - m + n], why);
}

function netFamily(rng) {
  let [kind, n, m] = [rng.int(0, 4), rng.int(4, 9), rng.int(2, 6)];
  if (kind === 4) n = rng.int(3, 6);
  const [name, right, why] = [
    [`K_${n}`, choose(n, 2), 'Every two dots have a line.'],
    [`K_{${m},${n}}`, m * n, `Each of the ${m} dots on one side is linked to all ${n} on the other side.`],
    [`C_${n}`, n, 'A ring has as many lines as dots.'],
    [`P_${n}`, n - 1, 'A path has one line less than dots.'],
    [`Q_${n}`, n * 2 ** (n - 1), `There are ${f(`2^${n}`)} dots with the degree ${n}, and each line is counted twice.`],
  ][kind];
  const wrong = [n * n, n * (n - 1), choose(n + 1, 2), m + n, 2 ** n, right + 1, right - 1];
  return sure(`How many lines does ${f(name)} have?`, right, wrong.slice(kind % 3), why);
}

function netMatrix(rng) {
  const [n, zeros] = [rng.int(5, 12), rng.int(0, 1)];
  const m = rng.int(n - 1, choose(n, 2) - 1);
  const ask = `A network has ${n} dots and ${m} lines. How many entries of its adjacency matrix are ${zeros ? '0' : '1'}?`;
  if (zeros) {
    const why = `The matrix has ${f(`${n}^2 = ${n * n}`)} entries, and each line makes two of them 1.`;
    return sure(ask, n * n - 2 * m, [n * n - m, 2 * m, n * (n - 1) - 2 * m, choose(n, 2) - m], why);
  }
  return sure(ask, 2 * m, [m, n * n - 2 * m, 2 * m + n, n * m], 'Each line is in the matrix twice, once in each direction.');
}

function netWalks(rng) {
  const [n, steps] = [rng.int(4, 5), rng.int(2, 3)];
  const shown = someNet(rng, n, n, n + 2);
  const [a, b] = rng.shuffled(range(0, n - 1));
  const [ways, , , table] = nets.walks(shown.net, a, b, steps);
  const right = Number(ways);
  if (!right) return netWalks(rng);
  const before = table.rows[steps - 1].slice(1).join(', ');
  const why = `After ${steps - 1} step${steps > 2 ? 's' : ''}, the numbers of ways to ${shown.net.names.join(', ')} are ${before}. Add up the ones next to ${DOTS[b]}.`;
  const ask = `How many walks with exactly ${steps} steps go from ${DOTS[a]} to ${DOTS[b]}? A walk may come back to the same dot.`;
  return shown.ask(ask, right, [right + 1, right - 1, right + 2, right * 2], why);
}

function netFar(rng) {
  const n = rng.int(6, 7);
  const shown = someNet(rng, n, n - 1, n + 1);
  const [far] = nets.hops(shown.net, 0);
  const [last, right] = far.reduce((best, now) => (now[1] > best[1] ? now : best));
  if (right < 2) return netFar(rng);
  const [way] = nets.hops(shown.net, 0, last);
  const ask = `How many steps is ${DOTS[last]} away from a, on a way with as few steps as possible?`;
  return shown.ask(ask, right, [right + 1, right - 1, right + 2, n - 1], `For example: ${shown.net.way(way)}.`);
}

function netParts(rng) {
  const n = rng.int(6, 7);
  const shown = someNet(rng, n, 2, 5);
  const [parts] = nets.components(shown.net);
  const many = parts.length;
  const why = `The parts: ${parts.map((p) => `{${shown.net.few(p)}}`).join(', ')}. A dot without a line counts, too.`;
  return shown.ask('How many components does it have?', many, [many + 1, many - 1, n - shown.lines.length + 1, shown.lines.length], why);
}

function netBridges(rng) {
  const n = rng.int(5, 7);
  const shown = someNet(rng, n, n - 1, n + 1);
  const [found] = nets.bridges(shown.net);
  const [many, all] = [found.length, shown.lines.length];
  if (!many) return netBridges(rng);
  const why = `The bridges: ${found.map(pairText).join(', ')}.${many < all ? ' The other lines are part of a circle.' : ''}`;
  return shown.ask('How many bridges does it have?', many, [many + 1, many - 1, all, all - many], why);
}

function netLeast(rng) {
  const n = rng.int(8, 40);
  if (rng.int(0, 1)) {
    const why = "Without lines, there's one part for each dot. Each line makes at most one part less.";
    return sure(`How many lines does a connected network with ${n} dots have at least?`, n - 1, [n, n + 1, div(n, 2), choose(n, 2)], why);
  }
  const m = rng.int(2, n - 3);
  const why = `Without lines, there are ${n} parts. Each line makes at most one part less: ${f(`${n} - ${m} = ${n - m}`)}.`;
  return sure(`A network has ${n} dots and ${m} lines. How many components does it have at least?`, n - m, [n - m + 1, n - m - 1, 1, m], why);
}

const STROKES = [
  'Yes, and you end where you started',
  'Yes, but you end at another dot',
  'No, too many dots have an odd degree',
  "No, the lines aren't all connected",
];

function netStroke(rng) {
  const [kind, n] = [rng.int(0, 2), rng.int(5, 6)];
  for (;;) {
    const shown = someNet(rng, n, n, n + 4);
    const degrees = shown.net.next.map((near) => near.length);
    const odd = shown.net.dots.filter((d) => degrees[d] % 2);
    if (!Math.min(...degrees) || nets.components(shown.net)[0].length > 1 || Math.min(odd.length, 3) !== [0, 2, 3][kind]) continue;
    const rule = kind === 1 ? 'They have to be the start and the end' : 'Only two are allowed';
    return {
      prompt: `${shown.text} Can you draw it in one stroke, with every line exactly once?`,
      right: STROKES[kind],
      wrong: STROKES.filter((s) => s !== STROKES[kind]),
      why: odd.length ? `The dots with an odd degree are ${shown.net.few(odd)}. ${rule}.` : `All the degrees are even: ${degrees.join(', ')}.`,
      graph: shown.graph,
    };
  }
}

function netRepair(rng) {
  const [odd, even] = [2 * rng.int(2, 6), rng.int(1, 9)];
  const back = rng.int(0, 1);
  const half = odd / 2;
  const end = back ? 'comes back to its start' : 'starts and ends anywhere';
  const ask = `A connected network has ${odd} dots with an odd degree and ${even} with an even one. How many lines do you have to add at least, so that there's a walk over every line exactly once that ${end}? Two dots may get more than one line.`;
  const why = `Each new line repairs two odd dots. ${back ? 'None may be left' : 'Two may be left, the start and the end'}.`;
  return sure(ask, back ? half : half - 1, [odd, half, half - 1, odd - 2, half + 1], why);
}

function netTrips(rng) {
  const n = rng.int(4, 9);
  const right = factorial(n - 1) / 2;
  const ask = `There's a road between every two of ${n} towns. How many different round trips go through every town once? The start and the direction don't matter.`;
  const why = `There are ${f(`${n - 1}! = ${2 * right}`)} orders after the first town, and each trip was counted in both directions.`;
  return sure(ask, right, [2 * right, factorial(n), factorial(n) / 2, choose(n, 2)], why);
}

function netTree(rng) {
  const [kind, n] = [rng.int(0, 3), rng.int(6, 60)];
  if (kind === 0)
    return sure(`How many lines does a tree with ${n} dots have?`, n - 1, [n, n + 1, div(n, 2), 2 * n - 2], 'A tree always has one line less than dots.');
  if (kind === 1) {
    const why = `It has ${n - 1} lines, and each one counts for two dots.`;
    return sure(`What do all the degrees of a tree with ${n} dots add up to?`, 2 * n - 2, [n - 1, 2 * n, n, 2 * n - 1], why);
  }
  if (kind === 2) {
    const ask = `In a knockout tournament, the loser of each game is out. ${n} teams start. How many games are there until one team is left?`;
    return sure(ask, n - 1, [n, div(n, 2), n + 1, 2 * n], `${n - 1} teams have to lose, and each game has one loser.`);
  }
  const parts = rng.int(2, 5);
  const ask = `A network has ${n} dots, no circle and ${parts} components. How many lines does it have?`;
  return sure(ask, n - parts, [n - 1, n - parts + 1, n + parts, n - parts - 1], 'Each component is a tree, with one line less than dots.');
}

function netLeaves(rng) {
  const inner = upTo(rng.int(2, 5), () => rng.int(2, 5)).sort((a, b) => b - a);
  const sum = total(inner);
  const right = 2 + sum - 2 * inner.length;
  const n = inner.length + right;
  const ask = `In a tree, the dots that aren't leaves have the degrees ${inner.join(', ')}. How many leaves does it have?`;
  const why = `With ${right} leaves, there are ${n} dots and ${n - 1} lines, and the degrees add up to ${f(`${sum} + ${right} = ${2 * n - 2}`)}, twice as many.`;
  return sure(ask, right, [right - 1, right + 1, right - 2, sum], why);
}

function netCayley(rng) {
  const n = rng.int(3, 7);
  const right = n ** (n - 2);
  const why = n > 3 ? `Cayley's formula: ${f(`${n}^${n - 2} = ${right}`)}.` : 'Leave out any one of the three lines.';
  return sure(`How many spanning trees does ${f(`K_${n}`)} have?`, right, [n ** (n - 1), factorial(n - 1), choose(n, 2), 2 ** n, right + n], why);
}

/** Six towns, and roads with lengths that are all different. */
function mapNet(rng) {
  const sizes = rng.shuffled(range(1, 12));
  const lines = ROADS.map(([a, b], i) => [a, b, sizes[i]]);
  const text = `The roads between six towns, each one with its length: ${lines.map(pairText).join(', ')}.`;
  const drawn = [...ROADS.map(([a, b]) => `segment (${MAP[a]}) (${MAP[b]})`), ...ROADS.map(([, , spot], i) => `text (${spot}) "${sizes[i]}"`)];
  return { net: new nets.Net([...'abcdef'], lines), text, graph: drawing(MAP, drawn, text, '-3.6..3.6') };
}

const farAlong = (net, way) => steps2(way).map(([a, b]) => net.far(a, b));

function netCheapest(rng) {
  const { net, text, graph } = mapNet(rng);
  const upward = (a, b) => a - b;
  const sizes = nets
    .spantree(net)[0]
    .map(([a, b]) => net.far(a, b))
    .sort(upward);
  const right = total(sizes);
  const every = net.lines.map(([, , w]) => w).sort(upward);
  const ask = `${text} Choose roads that connect all the towns, with the smallest sum. What's the sum?`;
  const why = `Take the shortest roads first, and leave out what closes a circle: ${f(`${sizes.join(' + ')} = ${right}`)}.`;
  return { ...sure(ask, right, [total(every.slice(0, 5)), right + 1, right + 2, right - 1, total(every)], why), graph };
}

function netRoute(rng) {
  const { net, text, graph } = mapNet(rng);
  const [way] = nets.route(net, 0, 5);
  const sizes = farAlong(net, way);
  const right = total(sizes);
  const simple = total(farAlong(net, nets.hops(net, 0, 5)[0]));
  const why = `It's ${net.way(way)}, with ${f(`${sizes.join(' + ')} = ${right}`)}.`;
  return { ...sure(`${text} How long is the shortest way from a to f?`, right, [simple, right + 1, right + 2, right - 1, right + 3], why), graph };
}

/** From, to, where the number stands, and the two ends of the arrow. */
const PIPES = [
  [0, 1, '-2.24, 0.85', '-2.88, 0.08', '-1.32, 1.22'],
  [0, 2, '-2.24, -0.85', '-2.88, -0.08', '-1.32, -1.22'],
  [1, 2, '-1.5, 0', '-1.2, 1.15', '-1.2, -1.15'],
  [1, 3, '0, 1.56', '-1.05, 1.3', '1.05, 1.3'],
  [2, 3, '0.3, -0.1', '-1.1, -1.19', '1.1, 1.19'],
  [2, 4, '0, -1.56', '-1.05, -1.3', '1.05, -1.3'],
  [3, 5, '2.24, 0.85', '1.32, 1.22', '2.88, 0.08'],
  [4, 5, '2.24, -0.85', '1.32, -1.22', '2.88, -0.08'],
];

function netFlow(rng) {
  const lines = PIPES.map(([a, b]) => [a, b, rng.int(1, 9)]);
  const sizes = lines.map(([, , size]) => size);
  const [right, steps] = nets.maxflow([...'abcdef'], lines, 0, 5);
  const text = `One-way pipes, each one with its limit: ${lines.map(pairText).join(', ')}.`;
  const drawn = [...PIPES.map(([, , , start, end]) => `vector (${start}) (${end})`), ...PIPES.map(([, , spot], i) => `text (${spot}) "${sizes[i]}"`)];
  const why = steps.at(-1)[0].replace('Now every way is blocked. ', '');
  const wrong = [sizes[0] + sizes[1], sizes[6] + sizes[7], right + 1, right - 1, right + 2];
  return { ...sure(`${text} How much can flow from a to f at most?`, right, wrong, why), graph: drawing(MAP, drawn, text, '-3.6..3.6') };
}

function netSides(rng) {
  const n = rng.int(6, 25);
  const a = div(n, 2);
  const b = n - a;
  const why = `Make the teams as equal as possible: ${f(`${a} ${DOT} ${b} = ${a * b}`)}.`;
  return sure(
    `A bipartite network has ${n} dots. How many lines can it have at most?`,
    a * b,
    [choose(n, 2), div(n * n, 2), a * b - 1, (a - 1) * (b + 1), n],
    why,
  );
}

function netColors(rng) {
  const n = rng.int(5, 6);
  const shown = someNet(rng, n, n, 2 * n);
  const [right, steps, , table] = nets.colors(shown.net);
  const rows = table.rows.map(([, dots]) => `{${dots}}`).join(' and ');
  const reason = steps
    .slice(0, -1)
    .map(([said]) => said)
    .join(' ');
  const ask = 'How many colors do you need, so that no line joins two dots of the same color?';
  return shown.ask(ask, right, [right + 1, right - 1, right + 2, n], `This works: ${rows}. ${reason}`);
}

function netChi(rng) {
  const [kind, n, m] = [rng.int(0, 4), rng.int(5, 15), rng.int(2, 7)];
  const odd = n % 2;
  const ring = f(`C_{${n}}`);
  const [ask, right, why] = [
    [`the ring ${ring}`, 2 + odd, `The ring has an ${odd ? 'odd' : 'even'} length.`],
    [f(`K_{${n}}`), n, 'Every two dots are linked, so all colors are different.'],
    [f(`K_{${m},${n}}`), 2, 'Give each side one color.'],
    [`a tree with ${n} dots`, 2, "A tree has no circles, so it's bipartite."],
    [
      `a wheel: the ring ${ring} and one dot in the middle that's linked to all of them`,
      3 + odd,
      `The ring needs ${2 + odd}, and the middle needs one of its own.`,
    ],
  ][kind];
  return sure(`What's the chromatic number of ${ask}?`, right, [2, 3, 4, n, n - 1, m].slice(kind % 2), why);
}

function netPairs(rng) {
  const lines = rng
    .shuffled(range(0, 3).flatMap((a) => range(0, 3).map((b) => [a, b])))
    .slice(0, rng.int(5, 7))
    .sort(byPlace);
  const names = [...'1234abcd'];
  const net = new nets.Net(
    names,
    lines.map(([a, b]) => [a, b + 4, 1]),
  );
  if (net.next.some((near) => !near.length)) return netPairs(rng);
  const pairs = nets
    .matching(net)[0]
    .map(([a, b]) => (a < b ? [a, b] : [b, a]))
    .sort(byPlace);
  const right = pairs.length;
  const text = `Who can do which job? ${lines.map(([a, b]) => `${names[a]} ${names[b + 4]}`).join(', ')}.`;
  const spots = ['-2', '2'].flatMap((side) => ['1.5', '0.5', '-0.5', '-1.5'].map((y) => `${side}, ${y}`));
  const drawn = [...lines.map(([a, b]) => `segment (${spots[a]}) (${spots[b + 4]})`), ...spots.map((spot, i) => `point (${spot}) "${names[i]}"`)];
  const graph = [`alt: Four people 1 to 4 and four jobs a to d. ${text}`, 'grid: none', 'x: -2.7..2.7', 'y: -2.1..2.1', ...drawn].join('\n');
  const found = `For example: ${pairs.map(([a, b]) => `${names[a]} ${names[b]}`).join(', ')}.`;
  const ask = `${text} Nobody gets two jobs, and no job goes to two people. How many people can get a job at the same time at most?`;
  const why = right === 4 ? found : `${found} Some group has fewer jobs than people, so one more isn't possible.`;
  return { ...sure(ask, right, [4, 3, 2, 1, 5], why), graph };
}

function netFaces(rng) {
  const [v, kind] = [rng.int(5, 20), rng.int(0, 2)];
  const faces = rng.int(3, v < 8 ? 2 * v - 6 : 12);
  const e = v + faces - 2;
  const ask = 'A connected network is drawn without crossings. It has';
  const why = `Euler's formula: ${f(`${v} - ${e} + ${faces} = 2`)}.`;
  if (kind === 0)
    return sure(`${ask} ${v} dots and ${e} lines. How many faces are there, with the one outside?`, faces, [faces - 1, faces + 1, e - v, faces + 2], why);
  if (kind === 1) return sure(`${ask} ${v} dots and ${faces} faces, with the one outside. How many lines are there?`, e, [e + 2, e - 1, e + 1, v + faces], why);
  return sure(`${ask} ${e} lines and ${faces} faces, with the one outside. How many dots are there?`, v, [v + 1, v - 1, v - 2, e - faces], why);
}

function netRoom(rng) {
  const [n, sides] = [rng.int(5, 25), rng.int(0, 1)];
  const right = sides ? 2 * n - 4 : 3 * n - 6;
  if (sides) {
    const ask = `How many lines can a **bipartite** network with ${n} dots have at most, if you can draw it without crossings?`;
    return sure(ask, right, [3 * n - 6, 2 * n, right - 1, right + 1], `Each face has at least 4 lines around it: ${f(`2 ${DOT} ${n} - 4 = ${right}`)}.`);
  }
  const ask = `How many lines can a network with ${n} dots have at most, if you can draw it without crossings?`;
  return sure(ask, right, [choose(n, 2), 3 * n, 2 * n - 4, right + 1], `Each face has at least 3 lines around it: ${f(`3 ${DOT} ${n} - 6 = ${right}`)}.`);
}

const WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const MIDDLE_PRIMES = [7, 11, 13, 17, 19, 23];

/** A question with a whole number from 0 up as its answer. */
const restIs = (ask, right, wrong, why) =>
  length(
    ask,
    right,
    without(wrong, right).filter((w) => w >= 0),
    why,
  );
const sameRest = (a, b, n) => `${a} \\equiv ${b} \\pmod{${n}}`;
const modulo = (a, n) => ((a % n) + n) % n;
const quotient = (a, n) => Math.floor(a / n);

/** The primes of a number, each with its exponent. */
function primesOf(n) {
  const found = [];
  let left = n;
  for (let p = 2; left > 1; p += 1) {
    let k = 0;
    for (; left % p === 0; k += 1) left /= p;
    if (k) found.push([p, k]);
  }
  return found;
}
const inPrimes = (n) =>
  primesOf(n)
    .map(([p, k]) => (k === 1 ? p : `${p}^${k}`))
    .join(` ${DOT} `);

/** The rests of a, a^2, a^3 and so on, until they start again. */
function cycle(a, n) {
  const row = [a % n];
  for (let now = (a * a) % n; now !== row[0]; now = (now * a) % n) row.push(now);
  return row;
}

/** Two numbers, the larger one first, neither of them a multiple of the other, and their gcd. */
function twoWithGcd(rng, low, high, most) {
  const [g, p, q] = [rng.int(low, high), rng.int(2, most), rng.int(2, most)];
  if (p === q || gcd(p, q) > 1) return twoWithGcd(rng, low, high, most);
  return [g * Math.max(p, q), g * Math.min(p, q), g];
}
/** The number that undoes multiplying by a, by trying. */
const undoes = (a, n) => range(1, n - 1).find((x) => (a * x) % n === 1);

function whlRest(rng) {
  const [n, q] = [rng.int(6, 19), rng.int(4, 30)];
  const r = rng.int(0, n - 1);
  const a = q * n + r;
  return restIs(`What rest does ${a} leave when you divide it by ${n}?`, r, [q, n - r, r + n, a % 10, r + 2, r - 1], f(`${a} = ${q} ${DOT} ${n} + ${r}`));
}

function whlBelow(rng) {
  const [n, a] = [rng.int(4, 12), rng.int(5, 70)];
  if (a % n === 0) return whlBelow(rng);
  const r = modulo(-a, n);
  const why = `The rest is never negative, so go down to the next multiple: ${f(`-${a} = -${(a + r) / n} ${DOT} ${n} + ${r}`)}.`;
  return restIs(`What's ${f(`-${a} \\bmod ${n}`)}?`, r, [a % n, n + r, quotient(a, n), n], why);
}

function whlDay(rng) {
  const [d, days] = [rng.int(0, 6), rng.int(20, 400)];
  const r = days % 7;
  const [right, ...wrong] = [0, 1, 6, 2, 5].map((i) => WEEK[(d + r + i) % 7]);
  const later = r ? `So it's ${r} day${r > 1 ? 's' : ''} later in the week.` : "So it's the same day.";
  const why = `The days repeat every 7, and ${f(`${days} = ${quotient(days, 7)} ${DOT} 7 + ${r}`)}. ${later}`;
  return { prompt: `Today is ${WEEK[d]}. Which day is it in ${days} days?`, right, wrong, why };
}

function whlDigit(rng) {
  const digits = [rng.int(1, 9), rng.int(0, 9), rng.int(0, 9)];
  const [place, s] = [rng.int(1, 3), total(digits)];
  if (s % 9 === 0) return whlDigit(rng);
  const right = modulo(-s, 9);
  const shown = [...digits.slice(0, place), '?', ...digits.slice(place)].join('');
  const why = `The other digits add up to ${s}, and the next multiple of 9 is ${s + right}.`;
  return restIs(
    `In ${shown}, one digit is missing. Which one is it, if the number is divisible by 9?`,
    right,
    [s % 9, right + 1, right - 1, right + 3, 0],
    why,
  );
}

function whlSmaller(rng) {
  const [n, k] = [rng.int(3, 9), rng.int(2, 6)];
  const big = n * k;
  const r = rng.int(n, big - 1);
  const right = r % n;
  const q = quotient(r, n);
  const ask = `A number leaves the rest ${r} when you divide it by ${big}. What rest does it leave for ${n}?`;
  return restIs(
    ask,
    right,
    [r, q, n - right, k, right + 1],
    `${big} is a multiple of ${n}, so only the ${r} counts: ${f(`${r} = ${q} ${DOT} ${n} + ${right}`)}.`,
  );
}

const digitsIn = (v, b) => [...v.toString(b)].map(Number);

function whlFrom(rng) {
  const b = rng.pick([2, 2, 2, 3, 5, 6, 7, 8]);
  const v = b === 2 ? rng.int(17, 100) : rng.int(b * b, Math.min(b ** 3 - 1, 300));
  const digits = digitsIn(v, b);
  const places = digits.map((d, i) => d && `${d} ${DOT} ${b ** (digits.length - 1 - i)}`).filter(Boolean);
  const turned = total(digits.map((d, i) => d * b ** i));
  const why = `The places are worth 1, ${b}, ${b * b} and so on: ${f(`${places.join(' + ')} = ${v}`)}.`;
  return restIs(`What's ${f(`${digits.join('')}_${b}`)} in base 10?`, v, [turned, v + b, v - b, v - 1, 2 * v], why);
}

function whlTo(rng) {
  const b = rng.pick([2, 2, 2, 3, 4, 5, 8]);
  const v = b === 2 ? rng.int(9, 63) : rng.int(b * b, Math.min(b ** 3 - 1, 300));
  const [right, more, less, nextPlace] = [v, v + 1, v - 1, v + b].map((n) => Number(n.toString(b)));
  const back = digitsIn(v, b).reverse();
  const why = `Divide by ${b} again and again. The rests are ${back.join(', ')}, and you read them from the last one to the first one.`;
  return restIs(`Write ${v} in base ${b}.`, right, [Number(back.join('')), more, nextPlace, less], why);
}

function whlHex(rng) {
  const v = rng.int(26, 255);
  const [one, two] = [quotient(v, 16), v % 16];
  if (one < 10 && two < 10) return whlHex(rng);
  const named = [...new Set([one, two])].filter((d) => d > 9).map((d) => `${'ABCDEF'[d - 10]} is ${d}`);
  const why = `${named.join(' and ')}, so it's ${f(`${one} ${DOT} 16 + ${two} = ${v}`)}.`;
  return restIs(`What's ${f(`\\text{${v.toString(16).toUpperCase()}}_{16}`)} in base 10?`, v, [10 * one + two, 16 * two + one, one + two, v + 16, v - 16], why);
}

function whlGcd(rng) {
  const [a, b, g] = twoWithGcd(rng, 2, 15, 12);
  const rests = [];
  for (let [one, two] = [a, b]; two; [one, two] = [two, one % two]) rests.push(one % two);
  const why = `Divide, and go on with the rest. The rests are ${rests.join(', ')}, and the last divisor is ${g}.`;
  return restIs(`What's ${f(`\\gcd(${a}, ${b})`)}?`, g, [2 * g, 3 * g, a - b, 1, g % 2 === 0 ? g / 2 : g + 2, a / g], why);
}

function whlLcm(rng) {
  const [a, b, g] = twoWithGcd(rng, 2, 8, 9);
  const right = (a * b) / g;
  const ask = `One lamp blinks every ${a} seconds, and another one every ${b} seconds. Both blink now. After how many seconds do they blink together again?`;
  return restIs(ask, right, [a * b, a + b, g, 2 * right, right - a], `The gcd is ${g}, so the lcm is ${f(`${overText(`${a} ${DOT} ${b}`, g)} = ${right}`)}.`);
}

function whlOther(rng) {
  let [a, b, g] = twoWithGcd(rng, 2, 9, 9);
  if (rng.int(0, 1)) [a, b] = [b, a];
  const m = (a * b) / g;
  const why = `gcd times lcm is the product of both numbers: ${f(`${overText(`${g} ${DOT} ${m}`, a)} = ${b}`)}.`;
  return restIs(`Two numbers have the gcd ${g} and the lcm ${m}. One of them is ${a}. What's the other one?`, b, [m / a, m / g, b + g, 2 * b, a + g], why);
}

function whlMix(rng) {
  const [a, b] = [rng.int(3, 13), rng.int(4, 13)];
  if (a === b || gcd(a, b) > 1) return whlMix(rng);
  const x = undoes(a, b);
  const m = (a * x - 1) / b;
  const why = `${f(`${a} ${DOT} ${x} = ${a * x} = ${m} ${DOT} ${b} + 1`)}, so ${f(`y = ${-m}`)}.`;
  return restIs(`${f(`${a}x + ${b}y = 1`)} has solutions in whole numbers. What's the smallest ${f('x')} from 0 up?`, x, [b - x, m, x + b, a - m, x + 1], why);
}

const listedOr = (values) => (values.length > 1 ? `${values.slice(0, -1).join(', ')} or ${values.at(-1)}` : String(values[0]));

function whlPay(rng) {
  const [a, b] = [rng.int(2, 7), rng.int(5, 11)];
  const s = rng.int(30, 110);
  if (a >= b || gcd(a, b) > 1 || s < a * b) return whlPay(rng);
  const ways = range(0, quotient(s, b)).filter((y) => (s - b * y) % a === 0);
  const right = ways.length;
  const ask = `You have many coins of ${a} and of ${b}. In how many ways can you pay exactly ${s}? You may use only one kind.`;
  const why = `The number of coins of ${b} can be ${listedOr(ways)}. From one way to the next, ${a} coins of ${b} take the place of ${b} coins of ${a}.`;
  return restIs(ask, right, [right + 1, right - 1, quotient(s, a + b), quotient(s, b), 0], why);
}

const isPrime = (n) => n > 1 && range(2, n).every((d) => d * d > n || n % d);

function whlPrime(rng) {
  const odd = range(49, 249).filter((n) => n % 2 && n % 3 && n % 5);
  const right = rng.pick(odd.filter(isPrime));
  const wrong = rng.shuffled(odd.filter((n) => !isPrime(n))).slice(0, 3);
  const said = wrong.map((n) => f(`${n} = ${inPrimes(n)}`)).join(', ');
  return { prompt: 'Which of these numbers is a prime?', right: String(right), wrong: wrong.map(String), why: `The others can be split: ${said}.` };
}

function whlLargest(rng) {
  const i = rng.int(0, 5);
  const p = MIDDLE_PRIMES[i];
  const n = 2 ** rng.int(1, 3) * 3 ** rng.int(0, 2) * p;
  return restIs(
    `What's the largest prime that divides ${n}?`,
    p,
    [MIDDLE_PRIMES[(i + 1) % 6], 3, MIDDLE_PRIMES[(i + 2) % 6], n / p, 2 * p],
    f(`${n} = ${inPrimes(n)}`),
  );
}

function whlExponent(rng) {
  const p = rng.pick([2, 2, 3, 5]);
  const k = rng.int(2, { 2: 6, 3: 4, 5: 3 }[p]);
  const n = p ** k * rng.pick([1, 7, 11, 13]);
  return restIs(`You write ${n} as a product of primes. How often is ${p} in it?`, k, [k + 1, k - 1, k + 2, p * k, p], f(`${n} = ${inPrimes(n)}`));
}

function whlDivisors(rng) {
  const n = 2 ** rng.int(1, 4) * 3 ** rng.int(0, 2) * rng.pick([1, 5, 7]);
  const powers = primesOf(n).map(([, k]) => k);
  const right = product(powers.map((k) => k + 1));
  const said = powers.map((k) => `(${k} + 1)`).join(` ${DOT} `);
  const why = `${f(`${n} = ${inPrimes(n)}`)}, so it's ${f(`${said} = ${right}`)}.`;
  return restIs(`How many positive divisors does ${n} have?`, right, [total(powers), right - 1, right - 2, right + 2, 2 * right], why);
}

function whlSum(rng) {
  const n = rng.int(6, 60);
  if (isPrime(n)) return whlSum(rng);
  const found = range(1, n).filter((d) => n % d === 0);
  const right = total(found);
  const ask = `What do all positive divisors of ${n} add up to, with ${n} itself?`;
  return restIs(ask, right, [right - n, right - 1, right + n, n + 1, 2 * n], `The divisors are ${found.join(', ')}.`);
}

function whlSquare(rng) {
  const [s, k] = [rng.pick([2, 3, 5, 6, 7, 10, 14, 15]), rng.int(2, 6)];
  const n = s * k * k;
  const why = `${f(`${n} = ${inPrimes(n)}`)}, and all the exponents have to be even. ${f(`${n} ${DOT} ${s} = ${s * k}^2`)}`;
  return restIs(`What's the smallest positive number that you can multiply ${n} by to get a square?`, s, [n, k, s * k, 2 * s, s + 2], why);
}

function whlZeros(rng) {
  const n = rng.int(10, 140);
  const [one, two, three] = [5, 25, 125].map((d) => quotient(n, d));
  const right = one + two + three;
  let why = `There are more than enough factors 2, so count the fives. ${one} of the numbers up to ${n} are divisible by 5`;
  if (two) why += `, ${two} of them by 25`;
  if (three) why += `, and ${three} by 125`;
  why += two ? '. Each power of 5 brings one more.' : '.';
  return restIs(`In how many zeros does ${f(`${n}!`)} end?`, right, [one, quotient(n, 10), right + 1, right - 1, right + 2], why);
}

function whlProduct(rng) {
  const [a, b, n] = [rng.int(20, 99), rng.int(20, 99), rng.int(5, 13)];
  const [r, s] = [a % n, b % n];
  if (r < 2 || s < 2) return whlProduct(rng);
  const right = (r * s) % n;
  const why = `The rests of the two numbers are ${r} and ${s}. ${f(`${r} ${DOT} ${s} = ${r * s} = ${quotient(r * s, n)} ${DOT} ${n} + ${right}`)}`;
  return restIs(`What rest does ${f(`${a} ${DOT} ${b}`)} leave for ${n}?`, right, [(r + s) % n, r * s, n - right, right + 1, right - 1], why);
}

function around(row, e) {
  const k = row.length;
  const r = e % k;
  const where = r ? `so it's number ${r} in this row` : "so it's the last one in this row";
  return `The powers leave the rests ${row.join(', ')}, and then it starts again. ${f(`${e} = ${quotient(e, k)} ${DOT} ${k} + ${r}`)}, ${where}.`;
}

function whlPower(rng) {
  const [a, n, e] = [rng.int(2, 9), rng.int(5, 13), rng.int(20, 200)];
  if (gcd(a, n) > 1 || a % n === 1) return whlPower(rng);
  const row = cycle(a, n);
  const at = (i) => row[i % row.length];
  const right = at(e - 1);
  return restIs(`What rest does ${f(`${a}^{${e}}`)} leave for ${n}?`, right, [at(e), at(e + 1), n - right, at(e - 2), 0, right + 1], around(row, e));
}

function whlLast(rng) {
  const [a, e] = [rng.int(2, 19), rng.int(20, 2030)];
  if ([0, 1, 5, 6].includes(a % 10)) return whlLast(rng);
  const row = cycle(a, 10);
  return restIs(`What's the last digit of ${f(`${a}^{${e}}`)}?`, row[(e - 1) % row.length], a % 2 ? [1, 3, 7, 9] : [2, 4, 6, 8], around(row, e));
}

function whlInverse(rng) {
  const [n, a] = [rng.int(5, 20), rng.int(2, 19)];
  if (a >= n || gcd(a, n) > 1) return whlInverse(rng);
  const x = undoes(a, n);
  const why = f(`${a} ${DOT} ${x} = ${a * x} = ${quotient(a * x, n)} ${DOT} ${n} + 1`);
  return restIs(`What's the inverse of ${a} modulo ${n}? Take the one from 1 to ${n - 1}.`, x, [n - x, n - a, a, x + 1, x - 1], why);
}

function whlSolve(rng) {
  const [n, a, b] = [rng.int(5, 15), rng.int(2, 12), rng.int(2, 14)];
  if (a >= n || b >= n || gcd(a, n) > 1) return whlSolve(rng);
  const undo = undoes(a, n);
  const x = (undo * b) % n;
  const why = `The inverse of ${a} is ${undo}, so ${f(`x \\equiv ${undo} ${DOT} ${b} = ${undo * b} = ${quotient(undo * b, n)} ${DOT} ${n} + ${x}`)}.`;
  return restIs(`${f(sameRest(`${a}x`, b, n))}. What's the smallest ${f('x')} from 0 up?`, x, [undo, (a * b) % n, n - x, x + 1, b], why);
}

function whlMany(rng) {
  const [d, m, some] = [rng.int(2, 6), rng.int(2, 6), rng.int(0, 3)];
  const [k, j] = [rng.int(1, m), rng.int(0, m - 1)];
  if (gcd(k, m) > 1) return whlMany(rng);
  const [a, n] = [d * k, d * m];
  const b = d * j + (some ? 0 : rng.int(1, d - 1));
  const why = `${f(`\\gcd(${a}, ${n}) = ${d}`)}, and ${d} ${some ? `divides ${b}.` : `doesn't divide ${b}, so there are none.`}`;
  return restIs(`How many solutions does ${f(sameRest(`${a}x`, b, n))} have among 0 to ${n - 1}?`, some ? d : 0, [1, 0, d, m, d + 1, k], why);
}

function whlClocks(rng) {
  const [m, n] = [rng.int(3, 8), rng.int(4, 11)];
  if (m >= n || gcd(m, n) > 1) return whlClocks(rng);
  const x = rng.int(n, m * n - 1);
  const [r, s] = [x % m, x % n];
  const row = upTo(quotient(x, n) + 1, (i) => s + i * n).join(', ');
  const why = `Go on from ${s} in steps of ${n} until the rest for ${m} is ${r}: ${row}.`;
  return restIs(
    `${f(sameRest('x', r, m))} and ${f(sameRest('x', s, n))}. What's the smallest ${f('x')} from 0 up?`,
    x,
    [x + m, x - m, x + n, r * s, m * n - x],
    why,
  );
}

function whlCheck(rng) {
  const digits = [rng.int(1, 9), ...upTo(11, () => rng.int(0, 9))];
  const s = total(digits.map((d, i) => (i % 2 ? 3 * d : d)));
  const right = modulo(-s, 10);
  const ask = `The first 12 digits of a bar code are ${digits.join('')}. From the left, they count 1, 3, 1, 3 and so on. What's the check digit?`;
  const why = `With their factors, the digits add up to ${s}, and ${f(`${s} + ${right} = ${s + right}`)} ends in 0.`;
  return restIs(ask, right, [s % 10, (right + 5) % 10, (right + 1) % 10, (right + 9) % 10], why);
}

function whlFermat(rng) {
  const [p, a, q, j] = [rng.pick(MIDDLE_PRIMES), rng.int(2, 9), rng.int(2, 20), rng.int(1, 3)];
  if (a >= p) return whlFermat(rng);
  const e = q * (p - 1) + j;
  const right = a ** j % p;
  const why = `By Fermat, ${f(`${a}^{${p - 1}}`)} leaves the rest 1, and ${f(`${e} = ${q} ${DOT} ${p - 1} + ${j}`)}. So only ${f(`${a}^${j} = ${a ** j}`)} counts.`;
  return restIs(`${p} is a prime. What rest does ${f(`${a}^{${e}}`)} leave for ${p}?`, right, [1, (a * right) % p, p - right, a, j, right + 1], why);
}

function whlPhi(rng) {
  const n = rng.int(10, 99);
  const primes = primesOf(n).map(([p]) => p);
  const right = primes.reduce((left, p) => (left / p) * (p - 1), n);
  const said = [n, ...primes.map((p) => overText(p - 1, p))].join(` ${DOT} `);
  const why = right === n - 1 ? `${n} is a prime, so everything below it is coprime to it.` : `${f(`${n} = ${inPrimes(n)}`)}, so it's ${f(said)}.`;
  return restIs(
    `What's ${f(`\\varphi(${n})`)}, the number of numbers from 1 to ${n} that are coprime to ${n}?`,
    right,
    [n - 1, right + 2, right - 2, n - right, quotient(n, 2)],
    why,
  );
}

const CODE_LETTERS = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'];
const SMALL_PRIMES = [7, 11, 13, 17, 19, 23];
const RSA_PRIMES = [3, 5, 7, 11, 13];
/** Primes for curves with numbers that are small enough to work with on paper. */
const CURVE_PRIMES = [7, 11, 13, 17];

const asDivision = (x, n) => `${quotient(x, n)} ${DOT} ${n} + ${x % n}`;
const bitsOf = (v, size) => v.toString(2).padStart(size, '0');
/** The rest of a power, with one multiplication after the other. */
const powerMod = (a, k, n) => range(1, k).reduce((now) => (now * a) % n, 1);

/** How to get the rest of a power, step by step. */
const powerRest = (a, k, n) => `Multiply by ${a} again and again, and keep the rest for ${n}: ${cycle(a, n).slice(0, k).join(', ')}.`;

function encShift(rng) {
  const [x, k] = [rng.int(0, 25), rng.int(2, 24)];
  const to = (x + k) % 26;
  const right = CODE_LETTERS[to];
  const wrong = [...new Set([x - k, to + 1, to - 1, to + 2].map((i) => CODE_LETTERS[modulo(i, 26)]))].filter((c) => c !== right);
  const over = x + k > 25 ? `, and that's ${to} after Z` : '';
  const why = `${CODE_LETTERS[x]} is number ${x}, if A is 0. ${f(`${x} + ${k} = ${x + k}`)}${over}. Number ${to} is ${right}.`;
  return { prompt: `Every letter is shifted ${k} places on, and after Z comes A. What does ${CODE_LETTERS[x]} become?`, right, wrong, why };
}

const affineKey = (rng) => [rng.pick([3, 5, 7, 9, 11]), rng.int(1, 20)];
const affineRule = (a, b) => `A letter with the number x becomes ${f(`(${a}x + ${b}) \\bmod 26`)}.`;

function encAffine(rng) {
  const [[a, b], x] = [affineKey(rng), rng.int(3, 25)];
  const v = a * x + b;
  if (v < 26) return encAffine(rng);
  const right = v % 26;
  const wrong = [(a * x) % 26, quotient(v, 26), right + 1, (x + b) % 26, 26 - right];
  return restIs(`${affineRule(a, b)} Which number does ${x} become?`, right, wrong, f(`${a} ${DOT} ${x} + ${b} = ${v} = ${asDivision(v, 26)}`));
}

function encBack(rng) {
  const [[a, b], x] = [affineKey(rng), rng.int(2, 25)];
  const [y, undo] = [(a * x + b) % 26, undoes(a, 26)];
  const t = modulo(y - b, 26);
  const why = `Take away ${b}, so ${t} is left modulo 26. The inverse of ${a} is ${undo}, and ${f(`${undo} ${DOT} ${t} = ${undo * t} = ${asDivision(undo * t, 26)}`)}.`;
  return restIs(`${affineRule(a, b)} Now it's ${y}. What was it before, from 0 to 25?`, x, [t, undo, (a * y) % 26, 26 - x, x + 1], why);
}

function encKeys(rng) {
  const n = rng.int(20, 40);
  const many = range(1, n - 1).filter((a) => gcd(a, n) === 1).length;
  const ask = `An alphabet has ${n} letters. How many keys does ${f(`(ax + b) \\bmod ${n}`)} have, if every message must open again?`;
  const why = `${many} of the numbers below ${n} are coprime to it, so they work as ${f('a')}. ${f('b')} can be anything: ${f(`${many} ${DOT} ${n} = ${many * n}`)}.`;
  return restIs(ask, many * n, [n * n, many, (n - 1) * n, many * (n - 1), many + n], why);
}

function encXor(rng) {
  const [a, b] = [rng.int(5, 31), rng.int(3, 31)];
  const c = a ^ b;
  if (a === b || c === a + b) return encXor(rng);
  const size = digitsIn(Math.max(a, b), 2).length;
  const why = `In binary, that's ${bitsOf(a, size)} and ${bitsOf(b, size)}. The places that differ give ${bitsOf(c, size)}.`;
  return restIs(`What's the XOR of ${a} and ${b}?`, c, [a + b, a | b, a & b, Math.abs(a - b), c + 1], why);
}

function encKey(rng) {
  const [m, k] = [rng.int(33, 63), rng.int(9, 63)];
  const c = m ^ k;
  if (c === 0 || c === m || k === m) return encKey(rng);
  const why = `XOR the message and the result: ${bitsOf(m, 6)} and ${bitsOf(c, 6)} differ in the places of ${bitsOf(k, 6)}.`;
  return restIs(`The message ${m} was locked with XOR, and ${c} came out. What was the key?`, k, [m + c, Math.abs(m - c), m | c, k + 1, k - 1], why);
}

function encOdd(rng) {
  const [s, d] = [rng.int(2, 6), rng.pick([3, 5, 7, 9, 11, 13, 15])];
  const even = 2 ** s * d;
  const ask = `For the Miller–Rabin test of ${even + 1}, you write ${f(`${even} = 2^s ${DOT} d`)} with an odd ${f('d')}. What's ${f('d')}?`;
  return restIs(ask, d, [2 * d, 4 * d, s, d + 2, even / 2], `Halve ${even} until it's odd: ${f(`${even} = 2^${s} ${DOT} ${d}`)}.`);
}

function encStart(rng) {
  const [s, d, a] = [rng.int(2, 5), rng.pick([3, 5, 7]), rng.int(2, 5)];
  const n = 2 ** s * d + 1;
  const v = a ** d;
  if (v < n || gcd(a, n) > 1) return encStart(rng);
  const right = v % n;
  const why = `${f(`${n - 1} = 2^${s} ${DOT} ${d}`)}, so it starts with the rest of ${f(`${a}^${d} = ${v} = ${asDivision(v, n)}`)}.`;
  const wrong = [d, (right * right) % n, a ** 2 % n, n - right, right + 1];
  return restIs(`What does the row of the Miller–Rabin test for ${n} with the number ${a} start with?`, right, wrong, why);
}

function encOrder(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const a = rng.int(2, p - 1);
  const row = cycle(a, p);
  const k = row.length;
  const why = `The powers leave the rests ${row.join(', ')}. The order is the first exponent that gives 1.`;
  return restIs(`What's the order of ${a} modulo ${p}?`, k, [p - 1, k + 1, 2 * k, p, k - 1, (p - 1) / 2], why);
}

/** A primitive root modulo p, one of the small ones. */
const rootOf = (rng, p) =>
  rng.pick(
    range(2, p - 1)
      .filter((g) => cycle(g, p).length === p - 1)
      .slice(0, 3),
  );

function encLog(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const [g, x] = [rootOf(rng, p), rng.int(3, p - 2)];
  const h = powerMod(g, x, p);
  return restIs(`${f(sameRest(`${g}^x`, h, p))}. What's the smallest ${f('x')} from 0 up?`, x, [x + 1, x - 1, p - 1 - x, h, x + 2], powerRest(g, x, p));
}

function encSend(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const [g, a] = [rootOf(rng, p), rng.int(3, p - 2)];
  const right = powerMod(g, a, p);
  const ask = `In a Diffie–Hellman key exchange, ${f(`p = ${p}`)} and ${f(`g = ${g}`)}. Your secret is ${a}. Which number do you send?`;
  return restIs(ask, right, [(g * a) % p, a, p - right, (right * g) % p, right + 1], powerRest(g, a, p));
}

function encAgree(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const [b, a] = [rng.int(2, p - 2), rng.int(3, 9)];
  if (cycle(b, p).length < a) return encAgree(rng);
  const right = powerMod(b, a, p);
  const ask = `In a Diffie–Hellman key exchange modulo ${p}, your secret is ${a}, and you get the number ${b}. What's the key?`;
  const wrong = [(a * b) % p, p - right, (right * b) % p, a, powerMod(a, b, p), right + 1];
  return restIs(ask, right, wrong, `It's ${f(`${b}^${a}`)}. ${powerRest(b, a, p)}`);
}

function encBreak(rng) {
  const p = rng.pick([7, 11, 13]);
  const [g, a, b] = [rootOf(rng, p), rng.int(2, p - 2), rng.int(2, p - 2)];
  const [one, two, right] = [a, b, a * b].map((k) => powerMod(g, k, p));
  if (one === two || right === 1) return encBreak(rng);
  const e = (a * b) % (p - 1);
  const ask = `You listen to a Diffie–Hellman key exchange with ${f(`p = ${p}`)} and ${f(`g = ${g}`)}. One side sends ${one}, the other one ${two}. What's the key?`;
  const found = `The powers of ${g} leave the rests ${cycle(g, p).join(', ')}. So the secrets are ${a} and ${b}.`;
  const why = `${found} ${f(`${a} ${DOT} ${b} = ${a * b} = ${asDivision(a * b, p - 1)}`)}, and number ${e} in this row is ${right}.`;
  return restIs(ask, right, [(one * two) % p, (one + two) % p, p - right, (a * b) % p, right + 1], why);
}

function twoPrimes(rng) {
  const [i, j] = [rng.int(0, 4), rng.int(0, 4)];
  const [p, q] = [RSA_PRIMES[Math.min(i, j)], RSA_PRIMES[Math.max(i, j)]];
  return p < q && p * q > 20 ? [p, q] : twoPrimes(rng);
}

function encSecretSize(rng) {
  const [p, q] = twoPrimes(rng);
  const right = (p - 1) * (q - 1);
  const ask = `An RSA key is made of the primes ${p} and ${q}. What's ${f('\\varphi(n)')}?`;
  return restIs(ask, right, [p * q, p * q - 1, (p - 1) * q, p + q, right + 1], f(`${p - 1} ${DOT} ${q - 1} = ${right}`));
}

/** Two primes, the public exponent and the secret one. */
function rsaKey(rng) {
  const [p, q] = twoPrimes(rng);
  const size = (p - 1) * (q - 1);
  const e = rng.pick([3, 5, 7, 11].filter((k) => gcd(k, size) === 1 && k < size));
  return [p, q, e, undoes(e, size)];
}

function encPrivate(rng) {
  const [p, q, e, d] = rsaKey(rng);
  const size = (p - 1) * (q - 1);
  const ask = `An RSA key is made of the primes ${p} and ${q}, and ${f(`e = ${e}`)}. What's the secret ${f('d')}, from 1 to ${size - 1}?`;
  const why = `${f(`\\varphi(n) = ${p - 1} ${DOT} ${q - 1} = ${size}`)}, and ${f(`${e} ${DOT} ${d} = ${e * d} = ${asDivision(e * d, size)}`)}.`;
  return restIs(ask, d, [size - d, d + 2, size - e, d - 2, p * q - d], why);
}

function encLock(rng) {
  const [p, q, e] = rsaKey(rng);
  const [n, m] = [p * q, rng.int(2, 9)];
  const v = m ** e;
  if (v < n || e > 5 || [0, 1, m].includes(v % n)) return encLock(rng);
  const right = v % n;
  const wrong = [(m * e) % n, n - right, quotient(v, n), right + 1, right - 1];
  return restIs(`An RSA key has ${f(`n = ${n}`)} and ${f(`e = ${e}`)}. Lock the message ${m}.`, right, wrong, f(`${m}^${e} = ${v} = ${asDivision(v, n)}`));
}

function encOpen(rng) {
  const [p, q, e, d] = rsaKey(rng);
  const [n, m] = [p * q, rng.int(2, 9)];
  const v = m ** e;
  const c = v % n;
  if (e > 5 || v < n || c < 2 || c === m || m % p === 0) return encOpen(rng);
  const check = `Check it with ${f(`e = ${e}`)}: ${f(`${m}^${e} = ${v} = ${asDivision(v, n)}`)}.`;
  const why = `Work out ${f(`${c}^{${d}}`)} with squares, and keep the rest for ${n}. ${check}`;
  return restIs(
    `An RSA key has ${f(`n = ${n}`)} and the secret ${f(`d = ${d}`)}. Open the locked message ${c}.`,
    m,
    [(c * d) % n, n - m, m + 1, m + 3, d],
    why,
  );
}

function encPrimes(rng) {
  const primes = range(5, 59).filter(isPrime);
  const [p, q] = [rng.pick(primes), rng.pick(primes)];
  if (p >= q) return encPrimes(rng);
  const [n, size] = [p * q, (p - 1) * (q - 1)];
  const ask = `An RSA key has ${f(`n = ${n}`)}, and you find out that ${f(`\\varphi(n) = ${size}`)}. What's the larger prime?`;
  const why = `${f(`p + q = ${n} - ${size} + 1 = ${p + q}`)}, and the two primes with this sum and the product ${n} are ${p} and ${q}.`;
  return restIs(ask, q, [p, q + 2, p + q, q - 2, q + 4], why);
}

function encSigned(rng) {
  const [p, q, e] = rsaKey(rng);
  const [n, s] = [p * q, rng.int(2, 12)];
  const v = s ** e;
  if (v < n || e > 5 || [0, 1, s].includes(v % n)) return encSigned(rng);
  const right = v % n;
  const ask = `The public RSA key is ${f(`n = ${n}`)} and ${f(`e = ${e}`)}. The signature is ${s}. Which message does it belong to?`;
  return restIs(ask, right, [s, n - right, (s * e) % n, right + 1, right + 2], `Check it with the public key: ${f(`${s}^${e} = ${v} = ${asDivision(v, n)}`)}.`);
}

function encHash(rng) {
  const bits = 8 * rng.int(2, 64);
  const ask = `A hash has ${bits} bits. It takes about ${f('2^k')} tries to find two messages with the same hash. What's ${f('k')}?`;
  const why = `By the birthday paradox, it's about the root of ${f(`2^{${bits}}`)}. That halves the exponent.`;
  return restIs(ask, bits / 2, [bits, bits - 1, bits / 4, 2 * bits, bits / 2 + 1], why);
}

function encSquare(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const squares = [...new Set(range(1, p - 1).map((x) => (x * x) % p))].sort((a, b) => a - b);
  const x = p > 7 ? rng.int(4, p - 1) : rng.int(3, 4);
  const right = (x * x) % p;
  const wrong = rng
    .shuffled(range(2, p - 1).filter((a) => !squares.includes(a)))
    .slice(0, 3)
    .map(String);
  if ([1, 4, 9, 16].includes(right)) return encSquare(rng);
  const why = `${f(`${x}^2 = ${x * x} = ${asDivision(x * x, p)}`)}. The squares modulo ${p} are ${squares.join(', ')}.`;
  return { prompt: `Which of these numbers is a square modulo ${p}?`, right: String(right), wrong, why };
}

function encRoot(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const x = rng.int(2, (p - 1) / 2);
  if (x * x < p) return encRoot(rng);
  const a = (x * x) % p;
  const why = `${f(`${x}^2 = ${x * x} = ${asDivision(x * x, p)}`)}. The other solution is ${p - x}.`;
  return restIs(`${f(sameRest('x^2', a, p))}. What's the smallest ${f('x')} from 0 up?`, x, [p - x, a, x + 1, x - 1, p - a], why);
}

function encSplit(rng) {
  const [x, y] = [rng.int(8, 60), rng.int(1, 9)];
  const n = x * x - y * y;
  if (n % 2 === 0 || y > x - 5 || y * y >= 2 * x - 1) return encSplit(rng);
  const [a, b] = [x - y, x + y];
  const found = `The first square above ${n} is ${f(`${x}^2 = ${x * x}`)}, and ${f(`${x * x} - ${n} = ${y * y} = ${y}^2`)}.`;
  const why = `${found} So it's ${f(`(${x} - ${y})(${x} + ${y}) = ${a} ${DOT} ${b}`)}.`;
  return restIs(`Split ${n} with Fermat's method. What's the smaller of the two factors?`, a, [b, x, a - 2, a + 2, y], why);
}

function encRunners(rng) {
  const primes = range(11, 59).filter(isPrime);
  const [p, q, k] = [rng.pick(primes), rng.pick(primes), rng.int(2, 9)];
  const n = p * q;
  if (p === q || p * k >= n - 10 || k === q) return encRunners(rng);
  const one = rng.int(2, n - p * k - 1);
  const two = one + p * k;
  const ask = `Pollard's method splits ${n}. The two runners are at ${one} and ${two}. Which prime divisor of ${n} does that show?`;
  const why = `The difference is ${f(`${two} - ${one} = ${p * k} = ${k} ${DOT} ${p}`)}, and its gcd with ${n} is ${p}.`;
  return restIs(ask, p, [q, p * k, k, p + 2, p - 2], why);
}

function encGroup(rng) {
  const n = rng.int(6, 60);
  const found = range(1, n).filter((d) => n % d === 0);
  const right = found.length;
  const ask = `A group has ${n} elements. How many different sizes can its subgroups have at most, by Lagrange's theorem?`;
  return restIs(ask, right, [n, right - 1, right + 1, right + 2, right - 2], `The size of a subgroup divides ${n}: ${found.join(', ')}.`);
}

/** The binary digits of a number as a polynomial. */
const inPowers = (w) => ['x^4', 'x^3', 'x^2', 'x', '1'].filter((_, i) => (w >> (4 - i)) & 1).join(' + ');

function encField(rng) {
  const [a, b] = [rng.int(2, 7), rng.int(2, 7)];
  const v = [0, 1, 2].reduce((sum, k) => sum ^ ((a << k) * ((b >> k) & 1)), 0);
  if (v < 8) return encField(rng);
  const right = [1, 0].reduce((left, k) => left ^ ((11 << k) * ((left >> (3 + k)) & 1)), v);
  const names = [...new Set([a, b])].map((w) => `${w} is ${f(inPowers(w))}`).join(' and ');
  const rule = f('x^3 = x + 1');
  const ask = `In the field with 8 elements, a number stands for a polynomial, and ${rule}. What's ${a} times ${b}?`;
  const why = `${names}. With ${f('1 + 1 = 0')}, the product is ${f(inPowers(v))}. Put in ${rule}, and ${f(inPowers(right))} is left. That's ${right}.`;
  return restIs(ask, right, [a * b, v, a ^ b, (a * b) % 8, right + 1, right - 1], why);
}

function curveWithPoints(rng) {
  const [p, a, b] = [rng.pick(CURVE_PRIMES), rng.int(1, 5), rng.int(1, 6)];
  const all = range(0, p - 1);
  const points = all.flatMap((x) => all.filter((y) => (y * y - x * x * x - a * x - b) % p === 0).map((y) => [x, y]));
  return (4 * a * a * a + 27 * b * b) % p && points.length > 3 ? [p, a, b, points] : curveWithPoints(rng);
}
const onCurve = (a, b, p) => `On the curve ${f(sameRest('y^2', `x^3 + ${a > 1 ? a : ''}x + ${b}`, p))},`;

function encMirror(rng) {
  const [p, a, b, points] = curveWithPoints(rng);
  const [x, y] = rng.pick(points);
  if (y === 0) return encMirror(rng);
  const ask = `${onCurve(a, b, p)} there's the point ${f(`P = (${x}, ${y})`)}. What's the second number of ${f('-P')}, from 0 to ${p - 1}?`;
  return restIs(ask, p - y, [y, x, p - x, p - y + 1, p - y - 1], `It's the mirror image, so ${f(`-${y} \\equiv ${p - y}`)}.`);
}

function encCurve(rng) {
  const [p, a, b, points] = curveWithPoints(rng);
  const [[x1, y1], [x2, y2]] = [rng.pick(points), rng.pick(points)];
  if (x1 >= x2) return encCurve(rng);
  const m = modulo((y2 - y1) * undoes(x2 - x1, p), p);
  const v = m * m - x1 - x2;
  const x = modulo(v, p);
  const ask = `${onCurve(a, b, p)} you add ${f(`(${x1}, ${y1})`)} and ${f(`(${x2}, ${y2})`)}. What's the first number of the result, from 0 to ${p - 1}?`;
  const end = v === x ? '.' : `, and the rest is ${x}.`;
  const why = `The slope is ${f(overText(y2 - y1, x2 - x1))}, and modulo ${p}, that's ${m}. ${f(`${m}^2 - ${x1} - ${x2} = ${v}`)}${end}`;
  return restIs(ask, x, [(x1 + x2) % p, m, p - x, (m * m) % p, x + 1], why);
}

function encLine(rng) {
  const [s, m] = [rng.int(2, 40), rng.int(2, 12)];
  const [i, j] = [rng.int(1, 4), rng.int(2, 6)];
  if (i >= j) return encLine(rng);
  const [y, z] = [s + m * i, s + m * j];
  const ask = `A secret is the height of a line at 0. The pieces are ${f(`(${i}, ${y})`)} and ${f(`(${j}, ${z})`)}. What's the secret?`;
  const why = `The slope is ${f(`${overText(`${z} - ${y}`, `${j} - ${i}`)} = ${m}`)}, so the height at 0 is ${f(`${y} - ${m} ${DOT} ${i} = ${s}`)}.`;
  return restIs(ask, s, [m, y - 1, s + m, s - m, s + 1], why);
}

function encPieces(rng) {
  const p = rng.pick(SMALL_PRIMES);
  const [s, m, j] = [rng.int(1, p - 1), rng.int(1, p - 1), rng.int(2, 4)];
  const [y, z] = [(s + m) % p, (s + m * j) % p];
  const clear = j === 2 && z - y === m;
  const how = `The slope is ${f(overText(z - y, j - 1))}${clear ? '' : `, and that's ${m} modulo ${p}`}`;
  const ask = `A secret is the value of a line at 0, modulo ${p}. The pieces are ${f(`(1, ${y})`)} and ${f(`(${j}, ${z})`)}. What's the secret, from 0 to ${p - 1}?`;
  const end = y < m ? `, and the rest is ${s}.` : '.';
  return restIs(ask, s, [m, p - s, y, (s + 1) % p, (y + m) % p], `${how}. So the secret is ${f(`${y} - ${m} = ${y - m}`)}${end}`);
}

function encProof(rng) {
  const q = rng.pick(SMALL_PRIMES);
  const [x, r, c] = [rng.int(2, q - 1), rng.int(1, q - 1), rng.int(2, q - 1)];
  const v = r + c * x;
  if (v < q) return encProof(rng);
  const right = v % q;
  const known = `In a proof without telling, the order is ${q}, the secret ${f(`x = ${x}`)}, and the random number ${f(`r = ${r}`)}.`;
  const ask = `${known} The question is ${f(`c = ${c}`)}. What's the answer ${f('s = r + cx')}, from 0 to ${q - 1}?`;
  return restIs(ask, right, [(c * x) % q, (r + x) % q, q - right, right + 1, (r + c) % q], f(`${r} + ${c} ${DOT} ${x} = ${v} = ${asDivision(v, q)}`));
}

const TIMES = '\\times';
const SMALL_WORDS = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(
  ' ',
);
const TEN_WORDS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const withComma = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ',');
const UNIT_NAMES = { 10: 'ten', 100: 'hundred', 1000: 'thousand' };

/** A number below a million, in words. */
function inWords(n) {
  if (n >= 1000) return `${inWords(div(n, 1000))} thousand${n % 1000 ? ` ${inWords(n % 1000)}` : ''}`;
  if (n >= 100) return `${SMALL_WORDS[div(n, 100)]} hundred${n % 100 ? ` ${inWords(n % 100)}` : ''}`;
  return n < 20 ? SMALL_WORDS[n] : TEN_WORDS[div(n, 10)] + (n % 10 ? `-${SMALL_WORDS[n % 10]}` : '');
}
const roundTo = (n, unit) => div(n + unit / 2, unit) * unit;

function opsWorth(rng) {
  const shuffled = rng.shuffled(range(0, 9));
  let digits = shuffled.slice(0, rng.int(4, 6));
  if (!digits[0]) digits = digits.reverse();
  const at = rng.int(0, digits.length - 2);
  const [d, zeros] = [digits[at], digits.length - 1 - at];
  if (!d) return opsWorth(rng);
  const n = Number(digits.join(''));
  const right = d * 10 ** zeros;
  const why = `Count the places from the right: 1, 10, 100 and so on. The ${d} stands where each one counts ${withComma(10 ** zeros)}.`;
  return restIs(`What's the ${d} worth in ${withComma(n)}?`, right, [d, right / 10, right * 10, div(n, 10 ** zeros)], why);
}

function opsWords(rng) {
  const front = rng.int(1, 99);
  const back = rng.pick([rng.int(1, 9), rng.int(10, 99), rng.int(1, 9) * 100, rng.int(1, 9) * 100 + rng.int(1, 9)]);
  const n = front * 1000 + back;
  const near = [Number(`${front}${back}`), front * 10000 + back, Number(`${front}${String(back).padStart(2, '0')}`), front * 100 + back, n * 10];
  const why = `There are ${front} thousands, and the group behind them always has three digits: ${String(back).padStart(3, '0')}.`;
  return restIs(`Write with digits: ${inWords(n)}.`, n, near, why);
}

function opsLargest(rng) {
  const [a, b, c] = rng
    .shuffled(range(1, 9))
    .slice(0, 3)
    .sort((x, y) => y - x);
  const front = rng.int(1, 9);
  const [right, ...wrong] = [
    [a, 0, b],
    [b, a, c],
    [c, a, b],
    [0, a, b],
  ].map((ds) => withComma(front * 1000 + Number(ds.join(''))));
  const why = `They all start with ${front} thousand, so the hundreds decide, and ${a} is the largest one.`;
  return { prompt: 'Which of these numbers is the largest?', right, wrong, why };
}

function opsRound(rng) {
  const unit = rng.pick([10, 100, 100, 1000]);
  const n = rng.int(unit + 1, 99 * unit);
  if (n % unit === 0) return opsRound(rng);
  const [right, down] = [roundTo(n, unit), div(n, unit) * unit];
  const digit = div(n, unit / 10) % 10;
  const near = [down, down + unit, unit > 10 ? roundTo(n, unit / 10) : down + 5, right + unit, div(right, 10)];
  const why = `Look at the digit to the right of that place: ${digit}. So it goes ${digit > 4 ? 'up' : 'down'}.`;
  return restIs(`Round ${withComma(n)} to the nearest ${UNIT_NAMES[unit]}.`, right, near, why);
}

function opsSmallest(rng) {
  const unit = rng.pick([10, 100, 1000]);
  const n = rng.int(2, 60) * unit;
  const right = n - unit / 2;
  const ask = `What's the smallest whole number that gives ${withComma(n)} when you round it to the nearest ${UNIT_NAMES[unit]}?`;
  const why = `The middle between ${withComma(n - unit)} and ${withComma(n)} is ${withComma(right)}, and it goes up.`;
  return restIs(ask, right, [right + 1, right - 1, n - unit, n], why);
}

function opsTen(rng) {
  const [a, b] = [rng.int(1, 9) * 10 + rng.int(5, 9), rng.int(5, 9)];
  if ((a % 10) + b <= 10) return opsTen(rng);
  const [to, s] = [10 - (a % 10), a + b];
  return restIs(f(`${a} + ${b}`), s, [s - 10, s + 10, s + 1, s - 1], `${to} to the next ten, ${a + to}, and ${b - to} more.`);
}

function opsAdd(rng) {
  const [a, b] = [rng.int(125, 989), rng.int(125, 989)];
  const [ones, rest, s] = [(a % 10) + (b % 10), (a % 100) + (b % 100), a + b];
  if (ones < 10 && rest < 100) return opsAdd(rng);
  const carry = (over) => (over ? ', so carry 1' : '');
  const why = `The ones make ${ones}${carry(ones > 9)}. The tens make ${div(rest, 10)}${carry(rest > 99)}. The hundreds make ${div(s, 100)}.`;
  return restIs(f(`${a} + ${b}`), s, [s - 10, s - 100, s + 10, s - 110], why);
}

function opsFriends(rng) {
  const [a, b] = [rng.int(1, 9), rng.int(1, 9)];
  if (a === b || a + b === 10) return opsFriends(rng);
  const [p, q] = [rng.int(1, 4) * 10, rng.int(1, 4) * 10];
  const row = [p + a, q + b, 10 - a, 10 - b];
  const s = total(row);
  const why = `Look for friends: ${f(`${row[0]} + ${row[2]} = ${p + 10}`)} and ${f(`${row[1]} + ${row[3]} = ${q + 10}`)}.`;
  return restIs(f(row.join(' + ')), s, [s - 10, s + 10, s - 1, s + 2], why);
}

function opsGap(rng) {
  const goal = rng.pick([100, 1000]);
  const a = goal === 100 ? rng.int(11, 89) : rng.int(101, 989);
  if (a % 10 === 0) return opsGap(rng);
  const [right, up] = [goal - a, 10 - (a % 10)];
  const why = `Go up in steps: first ${up} to ${a + up}, then on to ${withComma(goal)}.`;
  return restIs(`How far is it from ${a} to ${withComma(goal)}?`, right, [right + 10, right + goal / 10, right - 10, right + 1], why);
}

function opsClose(rng) {
  const middle = rng.int(2, 20) * 100;
  const [up, down] = [rng.int(1, 9), rng.int(1, 9)];
  const near = [abs(up - down), up + down + 10, 100 + up - down, up + down + 100];
  const why = `They're close together, so count up: ${down} to ${withComma(middle)}, and ${up} more.`;
  return restIs(f(`${middle + up} - ${middle - down}`), up + down, near, why);
}

function opsSubtract(rng) {
  const [a, b] = [rng.int(301, 989), rng.int(118, 689)];
  const [d, p, q] = [a - b, a % 10, b % 10];
  if (d < 20 || p >= q || p === 9) return opsSubtract(rng);
  const turned = total([1, 10, 100].map((u) => abs((div(a, u) % 10) - (div(b, u) % 10)) * u));
  const why = `${p} is less than ${q}, so take a ten apart: ${f(`${p + 10} - ${q} = ${d % 10}`)}. Check it with ${f(`${d} + ${b} = ${a}`)}.`;
  return restIs(f(`${a} - ${b}`), d, [turned, d + 10, d + 100, d - 10], why);
}

function opsMissing(rng) {
  const [a, x, shape] = [rng.int(12, 89), rng.int(12, 89), rng.int(0, 2)];
  const s = x + a;
  const [asked, right, near, why] = [
    [`\\square + ${a} = ${s}`, x, s + a, `Plus is undone by minus: ${f(`${s} - ${a}`)}.`],
    [`\\square - ${a} = ${x}`, s, abs(x - a), `Minus is undone by plus: ${f(`${x} + ${a}`)}.`],
    [`${s} - \\square = ${x}`, a, x + s, `It's the distance from ${x} to ${s}.`],
  ][shape];
  return restIs(`Which number is missing? ${f(asked)}`, right, [near, right + 10, right - 10, right + 1], why);
}

function opsDigit(rng) {
  const [d, a, b, c] = [rng.int(1, 8), rng.int(1, 9), rng.int(1, 9), rng.int(1, 9)];
  if (a + b < 10) return opsDigit(rng);
  const s = 10 * d + a + 10 * c + b;
  const tens = div(s, 10);
  const why = `The ones make ${a + b}, so 1 is carried. The tens have to make ${tens}, and ${f(`${tens} - ${c} - 1 = ${d}`)}.`;
  return restIs(`Which digit is missing? ${f(`\\square${a} + ${10 * c + b} = ${s}`)}`, d, [d + 1, d - 1, abs(tens - 2 * c), s % 10], why);
}

function opsTable(rng) {
  const [a, b] = [rng.pick([3, 4, 6, 7, 8, 9]), rng.pick([4, 6, 7, 8, 9])];
  const [low, high, p] = [Math.min(a, b), Math.max(a, b), a * b];
  let why = `Double ${2 * low}.`;
  if (high === 9) why = `Ten times less one: ${f(`${10 * low} - ${low}`)}.`;
  else if (high > 5) why = `Start with five: ${f(`5 ${TIMES} ${low} + ${high - 5} ${TIMES} ${low} = ${5 * low} + ${(high - 5) * low}`)}.`;
  return restIs(f(`${a} ${TIMES} ${b}`), p, [p + a, p - b, (a + 1) * (b + 1), p + 2, a + b], why);
}

function opsNeighbor(rng) {
  const [a, b, up] = [rng.int(12, 48), rng.int(3, 9), rng.int(0, 1)];
  const [p, c] = [a * b, up ? a + 1 : a - 1];
  const ask = `${f(`${a} ${TIMES} ${b} = ${p}`)}. What's ${f(`${c} ${TIMES} ${b}`)}?`;
  const near = [up ? p + 1 : p - 1, 2 * p - c * b, p + a, c * b + 10];
  return restIs(ask, c * b, near, `One ${b} ${up ? 'more' : 'less'}: ${f(`${p} ${up ? '+' : '-'} ${b}`)}.`);
}

function opsZeros(rng) {
  const [a, b, i, j] = [rng.int(2, 9), rng.int(2, 9), rng.int(1, 3), rng.int(1, 2)];
  const all = 10 ** (i + j);
  const right = a * b * all;
  const why = `${f(`${a} ${TIMES} ${b} = ${a * b}`)}, and ${i + j} zeros come on top.`;
  return restIs(f(`${a * 10 ** i} ${TIMES} ${b * 10 ** j}`), right, [right / 10, right * 10, (a + b) * all, right * 100], why);
}

function opsAlmost(rng) {
  const [around, off, b] = [rng.pick([20, 30, 50, 100, 100]), rng.pick([-2, -1, 1]), rng.int(3, 19)];
  const right = (around + off) * b;
  const near = [around * b + off, around * b, around * b - off * b, right + 10];
  const why = `Take the round number and correct it: ${f(`${around} ${TIMES} ${b} ${off > 0 ? '+' : '-'} ${abs(off) * b} = ${right}`)}.`;
  return restIs(f(`${around + off} ${TIMES} ${b}`), right, near, why);
}

function opsMultiply(rng) {
  const [a, b] = [rng.int(13, 79), rng.int(13, 79)];
  if (a % 10 === 0 || b % 10 === 0) return opsMultiply(rng);
  const [ones, tens, p] = [a * (b % 10), a * (b - (b % 10)), a * b];
  const near = [div(a, 10) * div(b, 10) * 100 + (a % 10) * (b % 10), ones + tens / 10, p + 10, p - 100];
  const why = `${f(`${a} ${TIMES} ${b % 10} = ${ones}`)} and ${f(`${a} ${TIMES} ${b - (b % 10)} = ${tens}`)}. Add them.`;
  return restIs(f(`${a} ${TIMES} ${b}`), p, near, why);
}

function opsBox(rng) {
  const [a, b, c, d] = [rng.int(2, 9), rng.int(2, 9), rng.int(2, 9), rng.int(2, 9)];
  const parts = [
    [10 * a, 10 * c],
    [b, 10 * c],
    [10 * a, d],
    [b, d],
  ];
  const at = rng.int(0, 3);
  const [one, two] = parts[at];
  const right = one * two;
  const shown = parts.filter((_, i) => i !== at).map(([x, y]) => withComma(x * y));
  const ask = `You cut ${f(`${10 * a + b} ${TIMES} ${10 * c + d}`)} into four boxes at the tens. Three of them are ${shown.join(', ')}. What's the fourth one?`;
  const why = `It's ${f(`${one} ${TIMES} ${two}`)}. Every part of one number meets every part of the other.`;
  return restIs(ask, right, [right * 10, div(right, 10), one + two, right + 10], why);
}

function opsDivide(rng) {
  const [a, b] = [rng.int(3, 9), rng.int(6, 24)];
  const n = a * b;
  const split = `Split it: ${f(`${10 * a} ${OVER} ${a} = 10`)}, and ${f(`${n - 10 * a} ${OVER} ${a} = ${b - 10}`)}.`;
  return restIs(f(`${n} ${OVER} ${a}`), b, [b + 1, b - 1, b + 10, n - a], b > 10 ? split : `Because ${f(`${a} ${TIMES} ${b} = ${n}`)}.`);
}

function opsRest(rng) {
  const [b, q] = [rng.int(4, 9), rng.int(4, 12)];
  const r = rng.int(1, b - 1);
  const n = b * q + r;
  const why = `${f(`${b} ${TIMES} ${q} = ${b * q}`)}, and ${r} ${r === 1 ? 'is' : 'are'} left.`;
  return restIs(`What's the rest of ${f(`${n} ${OVER} ${b}`)}?`, r, [q, b - r, r + b, n % 10, 0], why);
}

function opsLong(rng) {
  const [b, q] = [rng.int(3, 9), rng.pick([rng.int(102, 109), rng.int(113, 498)])];
  const dropped = String(q).includes('0') ? Number(String(q).replaceAll('0', '')) : q + 10;
  const why = `Digit by digit, from the left. Check: ${f(`${q} ${TIMES} ${b} = ${b * q}`)}.`;
  return restIs(f(`${b * q} ${OVER} ${b}`), q, [dropped, q * 10, q - 1, q + 100], why);
}

function opsGroups(rng) {
  const [size, q] = [rng.int(4, 12), rng.int(4, 12)];
  const [r, up] = [rng.int(1, size - 1), rng.int(0, 1)];
  const n = size * q + r;
  const near = [q + 1 - up, r, q + 2, q - 1];
  if (up) {
    const ask = `${n} people want to cross a river, and the boat takes ${size} at a time. How many trips does it need?`;
    return restIs(ask, q + 1, near, `${q} trips take only ${size * q} people, so it needs one more.`);
  }
  const why = `${q} pieces are ${size * q} meters. The other ${r} ${r === 1 ? 'is' : 'are'} too short for one more.`;
  return restIs(`A rope is ${n} meters long. How many pieces of ${size} meters can you cut from it?`, q, near, why);
}

function opsBack(rng) {
  const [b, q] = [rng.int(4, 12), rng.int(5, 20)];
  const r = rng.int(1, b - 1);
  const ask = `You divide a number by ${b} and get ${q}, with the rest ${r}. What's the number?`;
  return restIs(ask, b * q + r, [b * q, b * q - r, (q + r) * b, b + q + r], `Multiply back and add the rest: ${f(`${b} ${TIMES} ${q} + ${r}`)}.`);
}

function opsOrder(rng) {
  let [a, b, c, shape] = [rng.int(2, 9), rng.int(3, 9), rng.int(2, 9), rng.int(0, 3)]; // prettier-ignore
  const p = b * c;
  let made;
  if (shape === 0) made = [`${a} + ${b} ${TIMES} ${c}`, a + p, [(a + b) * c, a * b + c, a + b + c], `${b} ${TIMES} ${c} = ${p}`];
  else if (shape === 1) {
    a += p;
    made = [`${a} - ${b} ${TIMES} ${c}`, a - p, [(a - b) * c, a - b - c, a - b + c], `${b} ${TIMES} ${c} = ${p}`];
  } else if (shape === 2) {
    a += b;
    made = [`${a} + ${p} ${OVER} ${c}`, a + b, [div(a + p, c), a + p - c, a + p], `${p} ${OVER} ${c} = ${b}`];
  } else {
    const d = rng.int(2, 9);
    made = [`${a} ${TIMES} ${b} + ${c} ${TIMES} ${d}`, a * b + c * d, [(a * b + c) * d, a * (b + c) * d, a + b + c + d], `${a} ${TIMES} ${b} = ${a * b}`];
  }
  const [tex, right, wrong, first] = made;
  return restIs(f(tex), right, [...wrong, right + 10], `Times and divided by come before plus and minus: ${f(first)} first.`);
}

function opsBrackets(rng) {
  const [a, b, c, d] = [rng.int(2, 9), rng.int(3, 12), rng.int(2, 9), rng.int(2, 20)];
  const [inside, p] = [b + c, a * (b + c)];
  const n = p + d;
  const why = `The brackets are ${inside}, and ${f(`${a} ${TIMES} ${inside} = ${p}`)}.`;
  if (rng.int(0, 1)) return restIs(f(`${a} ${TIMES} (${b} + ${c}) + ${d}`), n, [a * b + c + d, a * (b + c + d), a * b + a * c, n + 10], why);
  return restIs(f(`${n} - ${a} ${TIMES} (${b} + ${c})`), d, [(n - a) * inside, n - a * b + c, n - a * b, d + 10], `${why} Only then comes the minus.`);
}

function opsLeft(rng) {
  const [a, b, c] = [rng.int(3, 9), rng.int(2, 6), rng.int(2, 6)];
  const why = (first) => `Both are equally strong, so go from left to right: ${f(first)} first.`;
  if (rng.int(0, 1)) {
    const [n, right] = [a * b * c, a * c * c];
    return restIs(f(`${n} ${OVER} ${b} ${TIMES} ${c}`), right, [a, a * c, a * c + c, right + 10], why(`${n} ${OVER} ${b} = ${a * c}`));
  }
  const [n, p, q] = [rng.int(40, 90), rng.int(11, 29), rng.int(3, 10)];
  return restIs(f(`${n} - ${p} + ${q}`), n - p + q, [n - p - q, n + p + q, n - p, n - p + q + 10], why(`${n} - ${p} = ${n - p}`));
}

function opsPower(rng) {
  const [a, b, k, shape] = [rng.int(2, 6), rng.int(2, 5), rng.int(2, 3), rng.int(0, 2)];
  const p = b ** k;
  if (shape === 0) {
    const written = f(Array(k).fill(b).join(` ${TIMES} `));
    return restIs(f(`${b}^${k}`), p, [b * k, b + k, k ** b, p * b], `The exponent counts the factors: ${written}.`);
  }
  if (shape === 1) {
    return restIs(f(`${a} ${TIMES} ${b}^${k}`), a * p, [(a * b) ** k, a * b * k, a + p, a * p + 10], `The power comes first: ${f(`${b}^${k} = ${p}`)}.`);
  }
  const s = a + b;
  return restIs(f(`(${a} + ${b})^2`), s * s, [a * a + b * b, 2 * s, a + b * b, a * a + b], `The brackets come first: ${f(`${s}^2`)}.`);
}

function opsRoot(rng) {
  const [a, b] = [rng.int(3, 12), rng.int(2, 9)];
  const n = a * a;
  return restIs(f(`${ROOT}{${n}} + ${b}`), a + b, [n + b, div(n, 2) + b, a, a * b], `${a} times ${a} is ${n}, so the root is ${a}.`);
}

function opsStory(rng) {
  const [k, p, x, shape] = [rng.int(3, 12), rng.int(4, 15), rng.int(5, 30), rng.int(0, 2)];
  const [cost, n] = [k * p, k * p + x];
  const all = f(`${k} ${TIMES} ${p} = ${cost}`);
  if (shape === 0) {
    const ask = `You buy ${k} tickets for ${p} euros each and snacks for ${x} euros. How many euros do you pay?`;
    return restIs(ask, n, [k + p + x, k * (p + x), cost, cost - x], `The tickets first: ${all}. The snacks come on top.`);
  }
  if (shape === 1) {
    const ask = `You have ${n} euros and buy ${k} books for ${p} euros each. How many euros are left?`;
    return restIs(ask, x, [n - p, n - k - p, cost, x + 10], `The books cost ${all} euros.`);
  }
  const boat = `${k} friends rent a boat. It costs ${n} euros, and they have a voucher for ${x} euros.`;
  const ask = `${boat} They share the rest equally. How many euros does each one pay?`;
  return restIs(ask, p, [div(n, k), p + x, p + 1, p + 10], f(`(${n} - ${x}) ${OVER} ${k} = ${cost} ${OVER} ${k}`));
}

function opsTime(rng) {
  const begin = rng.int(7, 19) * 60 + rng.int(1, 11) * 5;
  const long = rng.int(8, 40) * 5;
  const end = begin + long;
  const [h, hours] = [div(begin, 60), div(end, 60)];
  if (hours === h) return opsTime(rng);
  const clock = (t) => `${div(t, 60)}:${String(t % 60).padStart(2, '0')}`;
  const first = 60 - (begin % 60);
  const asNumbers = hours * 100 + (end % 60) - h * 100 - (begin % 60);
  const why = `${first} minutes to ${h + 1}:00, and ${long - first} more. An hour has 60 minutes, not 100.`;
  const ask = `A train leaves at ${clock(begin)} and arrives at ${clock(end)}. How many minutes does it take?`;
  return restIs(ask, long, [asNumbers, long + 60, long - 10, long + 10], why);
}

function opsPosts(rng) {
  const [gap, k, ends] = [rng.int(2, 12), rng.int(5, 20), rng.int(0, 1)];
  const way = gap * k;
  const near = [k + 1 - ends, k - 1, k + 2, way - 1];
  if (ends) {
    const ask = `Trees stand along a path of ${way} meters, one every ${gap} meters, also at both ends. How many trees are there?`;
    return restIs(ask, k + 1, near, `There are ${k} gaps, and one tree more than gaps.`);
  }
  const ask = `Trees stand around a round lake, one every ${gap} meters. The way around is ${way} meters long. How many trees are there?`;
  return restIs(ask, k, near, `There are ${k} gaps, and in a circle, there are as many trees as gaps.`);
}

function opsTwo(rng) {
  const [small, more, asked] = [rng.int(8, 45), rng.int(2, 19), rng.int(0, 1)];
  const [s, right] = [2 * small + more, small + asked * more];
  const ask = `Two numbers add up to ${s}, and one is ${more} more than the other. What's the ${asked ? 'larger' : 'smaller'} one?`;
  const why = `Take the ${more} away, and two equal parts are left: ${f(`${s - more} ${OVER} 2 = ${small}`)}.`;
  const near = [small + (1 - asked) * more, div(s, 2), s - more, right + more];
  return restIs(ask, right, near, why + (asked ? ` The larger one has the ${more} on top.` : ''));
}

const SHORT = 'Work it out, and shorten the result if you can:';
const BOX = '\\square';
const CAKES = ['cake', 'pizza', 'chocolate bar', 'melon'];
const boxOver = (low) => `\\frac{${BOX}}{${low}}`;
const lcm = (...ns) => ns.reduce((a, b) => (a * b) / gcd(a, b));
const arePieces = (n) => (n === 1 ? 'is' : 'are');
const positive = (pairs) => pairs.filter(([a, b]) => a > 0 && b > 0);

/** A question with a fraction, as short as possible, as its answer. */
function part(ask, top, low, wrong, why) {
  const right = f(frac(top, low));
  return {
    prompt: ask,
    right,
    accept: [slash(top, low)],
    match: 'math',
    form: 'simplest',
    wrong: without(
      positive(wrong).map((w) => f(frac(...w))),
      right,
    ),
    more: [1, 2, 3, 4].map((k) => f(frac(top + k, low))),
    why,
  };
}

/** 7/4 as 1 3/4, as short as possible. */
function mixedTex(top, low) {
  [top, low] = lowest(top, low);
  const [whole, more] = [div(top, low), top % low];
  return more ? `${whole || ''}${over(more, low)}` : String(whole);
}

/** A question with a mixed number as its answer. Typed as a fraction, it counts as well. */
function mixedPart(ask, top, low, wrong, why) {
  const right = f(mixedTex(top, low));
  return {
    prompt: ask,
    right,
    accept: [slash(top, low)],
    match: 'math',
    wrong: without(
      positive(wrong).map((w) => f(mixedTex(...w))),
      right,
    ),
    more: [1, 2, 3, 4].map((k) => f(mixedTex(top + k * low, low))),
    why,
  };
}

/** The last step, if there is one. */
const shorter = (top, low) => (lowest(top, low)[1] === low ? '' : ` Shortened, that's ${f(frac(top, low))}.`);

/** Two fractions below 1 that can't be shortened, with different bottoms. */
function twoParts(rng, most = 9) {
  const [a, b] = [rng.int(1, most - 1), rng.int(2, most)];
  const [c, d] = [rng.int(1, most - 1), rng.int(2, most)];
  const fine = a < b && c < d && b !== d && gcd(a, b) === 1 && gcd(c, d) === 1;
  return fine ? [a, b, c, d] : twoParts(rng, most);
}

function fraLeft(rng) {
  const [n, cake] = [rng.int(5, 12), rng.pick(CAKES)];
  const k = rng.int(2, n - 1);
  const ask = `A ${cake} is cut into ${n} equal pieces, and you eat ${k} of them. Which part of the ${cake} is left?`;
  const near = [
    [k, n],
    [n - k, k],
    [1, n - k],
    [k, n + k],
  ];
  return part(ask, n - k, n, near, `${n - k} of the ${n} pieces ${arePieces(n - k)} left: ${f(over(n - k, n))}.${shorter(n - k, n)}`);
}

function fraUnit(rng) {
  const lows = rng.shuffled(range(2, 12)).slice(0, 4);
  const low = Math.min(...lows);
  return {
    prompt: 'Which of these fractions is the largest?',
    right: f(over(1, low)),
    wrong: lows.filter((d) => d !== low).map((d) => f(over(1, d))),
    why: `It's one piece each time, and pieces are largest if the whole is cut into only ${low}.`,
  };
}

function fraShare(rng) {
  const [k, n] = [rng.int(2, 9), rng.int(3, 12)];
  if (k >= n) return fraShare(rng);
  const thing = rng.pick(['liters of juice', 'pizzas', 'kg of rice', 'meters of ribbon']);
  const ask = `${n} friends share ${k} ${thing} equally. How many ${thing.split(' ')[0]} does each one get?`;
  const near = [
    [n, k],
    [1, n],
    [1, k],
    [k, n + k],
  ];
  return part(ask, k, n, near, `${f(`${k} ${OVER} ${n} = ${over(k, n)}`)}, because the bar means divided by.${shorter(k, n)}`);
}

function fraWholes(rng) {
  const [low, whole] = [rng.int(3, 9), rng.int(2, 9)];
  const more = rng.int(1, low - 1);
  const top = whole * low + more;
  const why = `${f(`${whole} ${TIMES} ${low} = ${whole * low}`)}, and ${more} ${arePieces(more)} left. So it's ${f(`${whole}${over(more, low)}`)}.`;
  return restIs(`How many whole ones are in ${f(over(top, low))}?`, whole, [whole + 1, more, top - low, low], why);
}

function fraMixed(rng) {
  const [low, whole] = [rng.int(3, 9), rng.int(1, 9)];
  const more = rng.int(1, low - 1);
  if (whole === more || gcd(more, low) > 1) return fraMixed(rng);
  const top = whole * low + more;
  const near = [
    [more * low + whole, low],
    [whole * low + low - more, low],
    [(whole + 1) * low + more, low],
  ];
  const why = `${low} goes into ${top} ${whole} time${whole === 1 ? '' : 's'}, and the rest is ${more}. The bottom stays.`;
  return mixedPart(`Which mixed number is ${f(over(top, low))}?`, top, low, near, why);
}

function fraTop(rng) {
  const [low, whole] = [rng.int(3, 9), rng.int(2, 9)];
  const more = rng.int(1, low - 1);
  const why = `The whole ones are ${f(`${whole} ${TIMES} ${low} = ${whole * low}`)} pieces, and there ${arePieces(more)} ${more} more.`;
  const near = [whole + more, whole * more, whole * more + low, whole * low];
  return restIs(`Which number is missing? ${f(`${whole}${over(more, low)} = ${boxOver(low)}`)}`, whole * low + more, near, why);
}

function fraSame(rng) {
  const [low, k] = [rng.int(2, 9), rng.int(2, 9)];
  const top = rng.int(1, low - 1);
  const why = `From ${low} to ${low * k}, it's times ${k}. So the top needs times ${k}, too: ${f(`${top} ${TIMES} ${k}`)}.`;
  const near = [top, top + low * k - low, low * k - low + top + 1, top * k + k, k];
  return restIs(`Which number is missing? ${f(`${over(top, low)} = ${boxOver(low * k)}`)}`, top * k, near, why);
}

function fraBelow(rng) {
  const [low, k] = [rng.int(3, 9), rng.int(2, 9)];
  const top = rng.int(2, low);
  if (top === low) return fraBelow(rng);
  const why = `From ${top} to ${top * k}, it's times ${k}. So the bottom needs times ${k}, too: ${f(`${low} ${TIMES} ${k}`)}.`;
  const near = [low, low + top * k - top, low * k + k, top * k * low];
  return restIs(`Which number is missing? ${f(`${over(top, low)} = ${over(top * k, BOX)}`)}`, low * k, near, why);
}

function fraShorten(rng) {
  const [low, k] = [rng.int(3, 12), rng.pick([2, 3, 4, 5, 6, 8, 9, 10, 12])];
  const top = rng.int(1, low - 1);
  if (gcd(top, low) > 1) return fraShorten(rng);
  const near = [
    [top + 1, low + 1],
    [top, low + 1],
    [low - top, low],
    [top + 1, low],
  ];
  const [one, two] = [top, low].map((n) => f(`${n * k} ${OVER} ${k} = ${n}`));
  const why = `The largest number that divides both is ${k}: ${one} and ${two}.`;
  return part(`Shorten ${f(over(top * k, low * k))} as much as possible.`, top, low, near, why);
}

function fraDivisor(rng) {
  const [g, a, b] = [rng.int(3, 15), rng.int(2, 8), rng.int(2, 8)];
  if (a >= b || gcd(a, b) > 1) return fraDivisor(rng);
  const small = [2, 3, 5, 7, 11, 13].find((p) => g % p === 0);
  const near = [small < g ? small : 1, b - a > 1 ? (b - a) * g : g * a, g * 2, g + 1, a];
  const why = `${f(`${g * a} = ${a} ${TIMES} ${g}`)} and ${f(`${g * b} = ${b} ${TIMES} ${g}`)}, and ${a} and ${b} have nothing in common.`;
  return restIs(`What's the largest number that divides both ${g * a} and ${g * b}?`, g, near, why);
}

function fraDigits(rng) {
  const by = rng.pick([3, 9]);
  const row = [rng.int(12, 109) * by];
  while (row.length < 4) row.push(rng.int(12, 109) * by + rng.int(1, by - 1));
  if (new Set(row).size < 4) return fraDigits(rng);
  const digits = [...String(row[0])].map(Number);
  const why = `Add the digits: ${f(`${digits.join(' + ')} = ${sum(digits)}`)}, and ${by} goes into that.`;
  const [right, ...wrong] = row.map((n) => f(String(n)));
  return { prompt: `Which of these numbers can be divided by ${by}?`, right, wrong, why };
}

function fraMinutes(rng) {
  const low = rng.pick([2, 3, 4, 5, 6, 10, 12, 15, 20]);
  const top = rng.int(1, low - 1);
  if (gcd(top, low) > 1) return fraMinutes(rng);
  const one = 60 / low;
  const why = `An hour has 60 minutes, so one part is ${f(`60 ${OVER} ${low} = ${one}`)}.`;
  const near = [60 - top * one, one, low, top * one + 5, top * 10 + low];
  return restIs(`How many minutes are ${f(over(top, low))} of an hour?`, top * one, near, why);
}

function fraLarger(rng) {
  const row = [];
  while (row.length < 4) {
    const low = rng.int(3, 12);
    const top = rng.int(1, low - 1);
    if (gcd(top, low) === 1 && row.every(([n, d]) => top * d !== n * low)) row.push([top, low]);
  }
  const common = lcm(...row.map(([, d]) => d));
  if (common > 120) return fraLarger(rng);
  const sorted = [...row].sort(([a, b], [c, d]) => a / b - c / d);
  const best = sorted.at(-1);
  return {
    prompt: `Which of these fractions is the largest? They all have the common bottom ${common}.`,
    right: f(over(...best)),
    wrong: row.filter((v) => v !== best).map((v) => f(over(...v))),
    why: `With the bottom ${common}, the tops are ${sorted.map(([n, d]) => (n * common) / d).join(', ')}, from the smallest to the largest.`,
  };
}

function fraHalf(rng) {
  const more = rng.int(0, 1);
  const row = [];
  while (row.length < 4) {
    const low = rng.int(5, 25);
    const off = rng.int(1, 2);
    const up = Boolean(more) !== row.length > 0;
    const top = up ? div(low + off, 2) + (low % 2 === 0 && off === 1 ? 1 : 0) : div(low - off, 2);
    if (2 * top !== low && 2 * top > low === up && row.every(([n, d]) => d !== low && n * low !== top * d)) row.push([top, low]);
  }
  const [n, d] = row[0];
  const word = more ? 'more' : 'less';
  const [right, ...wrong] = row.map((v) => f(over(...v)));
  const why = `Twice the top is ${2 * n}, and that's ${word} than ${d}. For the others, it's the other way around.`;
  return { prompt: `Which of these fractions is ${word} than a half?`, right, wrong, why };
}

function fraCommon(rng) {
  const [a, b] = [rng.int(2, 15), rng.int(2, 15)];
  const m = lcm(a, b);
  if (a >= b || (a * b === m && a * b > 60)) return fraCommon(rng);
  const why = `Go through the table of ${b}, until ${a} fits: ${f(`${m} = ${m / b} ${TIMES} ${b} = ${m / a} ${TIMES} ${a}`)}.`;
  return restIs(`What's the smallest common bottom of ${f(over(1, a))} and ${f(over(1, b))}?`, m, [a * b, a + b, 2 * m, b, m + b], why);
}

function fraTogether(rng) {
  const [a, b, shape] = [rng.int(4, 20), rng.int(4, 24), rng.int(0, 1)];
  const m = lcm(a, b);
  if (a >= b || m === b || m > 180) return fraTogether(rng);
  const ask = shape
    ? `One bus leaves every ${a} minutes, another one every ${b} minutes. Now they leave together. After how many minutes does that happen again?`
    : `One light blinks every ${a} seconds, another one every ${b} seconds. Now they blink together. After how many seconds does that happen again?`;
  const why = `It's the smallest number in both tables: ${f(`${m} = ${m / a} ${TIMES} ${a} = ${m / b} ${TIMES} ${b}`)}.`;
  return restIs(ask, m, [a * b, a + b, 2 * m, b, m + b], why);
}

function fraCount(rng) {
  const [n, isMinus] = [rng.int(5, 15), rng.int(0, 1)];
  const [a, b] = [rng.int(2, n - 1), rng.int(1, n - 1)];
  if (isMinus && a <= b) return fraCount(rng);
  const [top, sign] = isMinus ? [a - b, '-'] : [a + b, '+'];
  const near = [[top, 2 * n], [a * b, n], [top + 1, n], isMinus ? [a + b, n] : [top, n - 1]];
  const why = `The pieces are the same, so only count: ${f(over(top, n))}. The bottom stays.${shorter(top, n)}`;
  return part(`${SHORT} ${f(`${over(a, n)} ${sign} ${over(b, n)}`)}`, top, n, near, why);
}

function fraOne(rng) {
  const [whole, low] = [rng.int(1, 6), rng.int(3, 12)];
  const a = rng.int(1, low - 1);
  if (gcd(a, low) > 1) return fraOne(rng);
  const before = `${whole === 1 ? '' : whole - 1}${over(low, low)}`;
  const near = [
    [whole * low + low - a, low],
    [(whole - 1) * low + a, low],
    [whole * low + a, low],
    [whole * low - 1, low],
  ];
  const why = `Cut a whole one into ${low} pieces: ${f(`${before} - ${over(a, low)}`)}.`;
  return mixedPart(`Work it out: ${f(`${whole} - ${over(a, low)}`)}`, whole * low - a, low, near, why);
}

function fraAdd(rng) {
  const [a, b, c, d] = twoParts(rng);
  const m = lcm(b, d);
  const [p, q] = [(a * m) / b, (c * m) / d];
  const near = [
    [a + c, b + d],
    [a + c, m],
    [a + c, b * d],
    [a * c, b * d],
  ];
  const why = `Equal pieces first: ${f(`${over(p, m)} + ${over(q, m)} = ${over(p + q, m)}`)}.${shorter(p + q, m)}`;
  return part(`${SHORT} ${f(`${over(a, b)} + ${over(c, d)}`)}`, p + q, m, near, why);
}

function fraSubtract(rng) {
  const [a, b, c, d] = twoParts(rng);
  const m = lcm(b, d);
  const [p, q] = [(a * m) / b, (c * m) / d];
  if (p <= q) return fraSubtract(rng);
  const near = [
    [abs(a - c), abs(b - d)],
    [abs(a - c), m],
    [p + q, m],
    [p - q, b + d],
  ];
  const why = `Equal pieces first: ${f(`${over(p, m)} - ${over(q, m)} = ${over(p - q, m)}`)}.${shorter(p - q, m)}`;
  return part(`${SHORT} ${f(`${over(a, b)} - ${over(c, d)}`)}`, p - q, m, near, why);
}

function fraMixadd(rng) {
  const [[a, b, c, d], w, v] = [twoParts(rng, 6), rng.int(1, 6), rng.int(1, 6)];
  const m = lcm(b, d);
  const [p, q] = [(a * m) / b, (c * m) / d];
  const top = (w + v) * m + p + q;
  let more = '';
  if (p + q > m) more = ` The parts are more than a whole, so 1 goes to the ${w + v}.`;
  else if (p + q === m) more = " That's one more whole.";
  const near = [
    [(w + v) * (b + d) + a + c, b + d],
    [top - m, m],
    [top + 1, m],
    [w * v * m + p + q, m],
    [top - 1, m],
  ];
  const why = `The whole ones are ${w + v}, and the parts are ${f(`${over(p, m)} + ${over(q, m)} = ${over(p + q, m)}`)}.${more}`;
  return mixedPart(`Work it out: ${f(`${w}${over(a, b)} + ${v}${over(c, d)}`)}`, top, m, near, why);
}

function fraMixsub(rng) {
  const [n, w, v] = [rng.int(3, 9), rng.int(3, 9), rng.int(1, 7)];
  const [a, b] = [rng.int(1, n - 2), rng.int(2, n - 1)];
  if (a >= b || w - v < 2 || gcd(a, n) > 1 || gcd(b, n) > 1) return fraMixsub(rng);
  const top = (w - v) * n + a - b;
  const near = [
    [(w - v) * n + b - a, n],
    [top + n, n],
    [(w - v - 1) * n + b - a, n],
    [top - n, n],
    [top + 1, n],
  ];
  const last = shorter(a + n - b, n) ? ' Shorten at the end.' : '';
  const why = `There aren't enough pieces, only ${a}, so break up a whole one: ${f(`${w - 1}${over(a + n, n)} - ${v}${over(b, n)}`)}.${last}`;
  return mixedPart(`Work it out: ${f(`${w}${over(a, n)} - ${v}${over(b, n)}`)}`, top, n, near, why);
}

function fraOf(rng) {
  const [low, one] = [rng.int(3, 10), rng.int(3, 15)];
  const top = rng.int(2, low - 1);
  const n = low * one;
  if (gcd(top, low) > 1) return fraOf(rng);
  const near = [one, n - top * one, n - top, n % top ? top * one + top : n / top, (top + 1) * one];
  return restIs(`What's ${f(over(top, low))} of ${n}?`, top * one, near, `One part is ${f(`${n} ${OVER} ${low} = ${one}`)}, and you need ${top} of them.`);
}

function fraTimes(rng) {
  const [a, b, c, d] = twoParts(rng);
  const near = [
    [a * d, b * c],
    [a + c, b + d],
    [a * c, b + d],
    [a * c, lcm(b, d)],
  ];
  const why = `Top times top, bottom times bottom: ${f(over(a * c, b * d))}.${shorter(a * c, b * d)}`;
  return part(`${SHORT} ${f(`${over(a, b)} ${TIMES} ${over(c, d)}`)}`, a * c, b * d, near, why);
}

function fraWhole(rng) {
  const [k, low] = [rng.int(2, 9), rng.int(3, 11)];
  const top = rng.int(1, low - 1);
  if (gcd(top, low) > 1) return fraWhole(rng);
  const near = [
    [k * top, k * low],
    [k + top, low],
    [top, k * low],
    [k * low + top, low],
  ];
  const why = `Only the top is multiplied: ${f(over(k * top, low))}. ${k} times as many pieces of the same size.${shorter(k * top, low)}`;
  return part(`${SHORT} ${f(`${k} ${TIMES} ${over(top, low)}`)}`, k * top, low, near, why);
}

function fraBack(rng) {
  const [low, one] = [rng.int(3, 10), rng.int(3, 12)];
  const top = rng.int(2, low - 1);
  if (gcd(top, low) > 1) return fraBack(rng);
  const n = top * one;
  const why = `${n} is ${top} parts, so one part is ${one}. The whole number has ${low} of them.`;
  const near = [one, div(top * n, low), n + low, top * n, low * one + one];
  return restIs(`${f(over(top, low))} of a number is ${n}. What's the number?`, low * one, near, why);
}

function fraMixtimes(rng) {
  const [w, v, b, d] = [rng.int(1, 4), rng.int(1, 4), rng.int(2, 6), rng.int(2, 6)];
  const [a, c] = [rng.int(1, b - 1), rng.int(1, d - 1)];
  if (gcd(a, b) > 1 || gcd(c, d) > 1) return fraMixtimes(rng);
  const [p, q] = [w * b + a, v * d + c];
  const near = [
    [w * v * b * d + a * c, b * d],
    [p * q + b * d, b * d],
    [p * d + q * b, b * d],
    [p * q + 1, b * d],
  ];
  const why = `Turn both into fractions: ${f(`${over(p, b)} ${TIMES} ${over(q, d)} = ${over(p * q, b * d)}`)}.`;
  return mixedPart(`Work it out: ${f(`${w}${over(a, b)} ${TIMES} ${v}${over(c, d)}`)}`, p * q, b * d, near, why);
}

function fraFits(rng) {
  const [k, low] = [rng.int(2, 9), rng.int(2, 9)];
  const why = `${f(`${k} ${OVER} ${over(1, low)} = ${k} ${TIMES} ${low}`)}, because it fits ${low} times into each whole one.`;
  return restIs(`How often does ${f(over(1, low))} fit into ${k}?`, k * low, [low, k + low, k * low + k, k * low - 1], why);
}

function fraDivide(rng) {
  const [a, b, c, d] = twoParts(rng);
  const near = [
    [a * c, b * d],
    [b * c, a * d],
    [a + d, b + c],
    [b * d, a * c],
  ];
  const why = `Turn the second one around: ${f(`${over(a, b)} ${TIMES} ${over(d, c)} = ${over(a * d, b * c)}`)}.${shorter(a * d, b * c)}`;
  return part(`${SHORT} ${f(`${over(a, b)} ${OVER} ${over(c, d)}`)}`, a * d, b * c, near, why);
}

function fraReciprocal(rng) {
  const [low, shape] = [rng.int(2, 9), rng.int(0, 2)];
  const top = shape === 0 ? 1 : rng.int(1, low - 1);
  if (gcd(top, low) > 1 || (shape === 1 && top === 1)) return fraReciprocal(rng);
  const ask = (tex) => `What's the reciprocal of ${tex}?`;
  if (shape === 0) {
    const near = [
      [low, 1],
      [low - 1, low],
      [2, low],
      [1, low + 1],
    ];
    return part(ask(low), 1, low, near, `${low} is ${f(over(low, 1))}. Turned around, it's ${f(over(1, low))}.`);
  }
  if (shape === 1) {
    const near = [
      [top, low],
      [low - top, low],
      [1, low],
      [1, top],
    ];
    return part(ask(f(over(top, low))), low, top, near, `Turn it around. ${f(`${over(top, low)} ${TIMES} ${over(low, top)} = 1`)}`);
  }
  const w = rng.int(1, 5);
  const n = w * low + top;
  const near = [
    [n, low],
    [w * top + low, top],
    [low, top],
    [top, n],
  ];
  return part(ask(f(`${w}${over(top, low)}`)), low, n, near, `Write it as a fraction first: ${f(over(n, low))}. Then turn it around.`);
}

function fraGlasses(rng) {
  const [k, low, thing] = [rng.int(2, 9), rng.int(3, 8), rng.int(0, 1)];
  const top = rng.int(2, low - 1);
  if (gcd(top, low) > 1 || (k * low) % top === 0) return fraGlasses(rng);
  const ask = thing
    ? `You have ${k} meters of ribbon, and a bow takes ${f(over(top, low))} meter. How many bows can you make?`
    : `You have ${k} liters of juice, and a glass holds ${f(over(top, low))} liter. How many glasses can you fill to the top?`;
  const n = div(k * low, top);
  const line = f(`${k} ${OVER} ${over(top, low)} = ${k} ${TIMES} ${over(low, top)} = ${mixedTex(k * low, top)}`);
  return restIs(ask, n, [n + 1, k * low, div(k * top, low), n - 1], `${line}, and only the full ones count.`);
}

function fraFactor(rng) {
  const [a, b, c, d] = twoParts(rng, 7);
  const near = [[a * c, b * d], [a * d, b * c], c > a ? [c, a] : [a, c], [b, d]];
  const why = `Undo the times: ${f(`${over(c, d)} ${OVER} ${over(a, b)} = ${over(c, d)} ${TIMES} ${over(b, a)}`)}.`;
  return part(`Which number is missing? ${f(`${over(a, b)} ${TIMES} ${BOX} = ${over(c, d)}`)}`, c * b, d * a, near, why);
}

function fraRest(rng) {
  const [a, b, one] = [rng.int(2, 6), rng.int(2, 6), rng.int(2, 12)];
  const n = a * b * one;
  const left = (a - 1) * (b - 1) * one;
  const rest = n - n / a;
  const ask = `You have ${n} euros. You spend ${f(over(1, a))} of it on a present, and ${f(over(1, b))} of the rest on lunch. How many euros are left?`;
  const why = `After the present, ${rest} euros are left. Lunch costs ${f(over(1, b))} of these ${rest}, and that's ${rest / b}.`;
  return restIs(ask, left, [n - n / a - n / b, rest, rest / b, n / a, left + one], why);
}

function fraWay(rng) {
  const [low, one] = [rng.int(4, 9), rng.int(2, 15)];
  const top = rng.int(1, low - 2);
  if (gcd(top, low) > 1) return fraWay(rng);
  const left = (low - top) * one;
  const ask = `After ${f(over(top, low))} of a trip, there are ${left} km left. How many km long is the trip?`;
  const why = `The ${left} km are the other ${low - top} of ${low} parts. One part is ${one} km.`;
  return restIs(ask, low * one, [top * one, left + top, left * low, one, low * one + left], why);
}

function fraTaps(rng) {
  const [a, b] = [rng.int(2, 9), rng.int(3, 12)];
  if (a >= b) return fraTaps(rng);
  const near = [
    [1, a + b],
    [2, a + b],
    [1, a * b],
    [a * b, a + b],
  ];
  const [one, two] = [over(1, a), over(1, b)];
  const ask = `One tap fills a tub in ${a} hours, another one in ${b} hours. Both are open. Which part of the tub do they fill in one hour?`;
  const why = `The first one fills ${f(one)} in an hour, the second one ${f(two)}: ${f(`${one} + ${two} = ${frac(a + b, a * b)}`)}.`;
  return part(ask, a + b, a * b, near, why);
}

function fraAmount(rng) {
  const [kg, low, share] = [rng.int(2, 6), rng.int(3, 8), rng.int(0, 1)];
  const top = rng.int(1, low - 1);
  if (gcd(top, low) > 1) return fraAmount(rng);
  const both = [kg * low - top, kg * (low - top)];
  const [right, wrong] = share ? both.reverse() : both;
  const what = over(top, low);
  const why = share ? `It's a share: ${f(`${what} ${TIMES} ${kg} = ${frac(top * kg, low)}`)} kg are gone.` : `It's an amount: ${f(`${kg} - ${what}`)}.`;
  const near = [
    [wrong, low],
    [kg * top, low],
    [right + 1, low],
    [low - top, low],
  ];
  return mixedPart(`A bag holds ${kg} kg of flour, and you use ${f(what)} ${share ? 'of it' : 'kg'}. How many kg are left?`, right, low, near, why);
}
const PLACE_NAMES = ['ones', 'tenths', 'hundredths', 'thousandths'];
const WARES = ['apples', 'cherries', 'cheese', 'olives', 'tomatoes'];

/** n tenths, hundredths and so on as a decimal, without zeros at its end. */
function decimal(n, places) {
  const [whole, rest] = [div(n, 10 ** places), n % 10 ** places];
  const tail = rest ? String(rest).padStart(places, '0').replace(/0+$/, '') : '';
  return tail ? `${whole}.${tail}` : String(whole);
}

/** An amount of money, always with two digits after the point. */
const money = (cents) => `${div(cents, 100)}.${String(cents % 100).padStart(2, '0')}`;

/** A question with a decimal as its answer. */
function decimalIs(ask, n, places, wrong, why) {
  const right = decimal(n, places);
  return {
    prompt: ask,
    right: f(right),
    accept: [right],
    match: 'math',
    wrong: without(
      wrong.filter(([k]) => k > 0).map((w) => f(decimal(...w))),
      f(right),
    ),
    more: [1, 2, 3, 4].map((k) => f(decimal(n + k, places))),
    why,
  };
}

/** A whole number that doesn't end in 0, so that all its digits after the point count. */
function noZeroEnd(rng, low, high) {
  const n = rng.int(low, high);
  return n % 10 ? n : noZeroEnd(rng, low, high);
}

function dcmWorth(rng) {
  const digits = rng.shuffled(range(1, 9)).slice(0, 5);
  const at = rng.int(1, 3);
  const [d, n] = [digits[at + 1], Number(digits.join(''))];
  const near = [
    [d, 0],
    [d, at + 1],
    [d, at - 1],
    [d, (at % 3) + 1],
    [d * 10, 0],
  ];
  return decimalIs(`What's the ${d} worth in ${decimal(n, 3)}?`, d, at, near, `It's at place ${at} after the point, so it counts ${PLACE_NAMES[at]}.`);
}

function dcmRead(rng) {
  const [whole, places] = [rng.int(0, 19), rng.int(2, 3)];
  const tail = noZeroEnd(rng, 1, 10 ** places - 1);
  const text = String(tail).padStart(places, '0');
  const said = [...text].map((c) => SMALL_WORDS[Number(c)]).join(' ');
  const n = whole * 10 ** places + tail;
  const near = [
    [n, places - 1],
    [n, places + 1],
    [whole * 10 ** places + Number([...text].reverse().join('')), places],
    [whole * 10 ** (places + 1) + tail, places + 1],
    [n + 1, places],
  ];
  return decimalIs(`Write it with digits: ${SMALL_WORDS[whole]} point ${said}.`, n, places, near, "After the point, there's one digit for each word.");
}

function dcmSame(rng) {
  const [whole, tail] = [rng.int(1, 9), rng.int(1, 9)];
  const zeros = rng.int(1, 2);
  const right = `${whole}.${tail}`;
  return {
    prompt: `Which of these is the same number as ${right}?`,
    right: f(right + '0'.repeat(zeros)),
    wrong: [f(`${whole}.0${tail}`), f(`${whole}0.${tail}`), f(`${whole}.${tail}0${tail}`)],
    why: 'Zeros at the end, after the point, change nothing. Everywhere else, they push digits to another place.',
  };
}

function dcmCents(rng) {
  const [euros, cents] = [rng.int(2, 40), rng.int(1, 9)];
  const near = [
    [euros * 10 + cents, 1],
    [euros * 1000 + cents, 3],
    [euros * 100 + cents * 11, 2],
    [euros + cents, 0],
  ];
  const ask = `${euros} euros and ${cents} cent${plural(cents)}: how many euros is that, written with a point?`;
  const why = `${cents} cent${cents === 1 ? ' is' : 's are'} ${cents} hundredth${plural(cents)} of a euro, and there are no tenths.`;
  return decimalIs(ask, euros * 100 + cents, 2, near, why);
}

function dcmJoin(rng) {
  const [a, b, c, gap] = [rng.int(1, 9), rng.int(1, 9), rng.int(1, 9), rng.int(0, 1)];
  const ask = `Work it out: ${f(`${a} + ${decimal(b, 1 + gap)} + ${decimal(c, 3)}`)}`;
  if (gap) {
    const near = [
      [a * 100 + b * 10 + c, 2],
      [a * 1000 + b * 100 + c, 3],
      [a * 100 + b + c, 2],
      [a * 1000 + c * 10 + b, 3],
    ];
    return decimalIs(ask, a * 1000 + b * 10 + c, 3, near, 'There are no tenths, so a 0 comes first after the point.');
  }
  const near = [
    [a * 100 + b * 10 + c, 2],
    [a * 1000 + b * 10 + c, 3],
    [a * 10 + b + c, 1],
    [a * 1000 + c * 100 + b, 3],
  ];
  return decimalIs(ask, a * 1000 + b * 100 + c, 3, near, 'There are no hundredths, so a 0 holds their place.');
}

function dcmParts(rng) {
  const [n, places] = [noZeroEnd(rng, 11, 99), rng.int(1, 2)];
  const right = places === 1 ? n * 10 : n * 100;
  const unit = ['tenths', 'hundredths', 'thousandths'][places];
  const near = [n, right * 10, places === 1 ? n * 1000 : n * 10, div(n, 10), right + 1];
  const why = `Write it with ${places + 1} digits after the point: ${div(n, 10)}.${n % 10}${'0'.repeat(places)}.`;
  return restIs(`How many ${unit} are the same as ${decimal(n, 1)}?`, right, near, why);
}

function dcmLargest(rng) {
  const [whole, small] = [rng.int(0, 9), rng.int(0, 1)];
  const top = rng.int(3, 7);
  const row = [
    [whole * 10 + top, 1],
    [whole * 100 + top, 2],
    [(whole * 10 + top - 1) * 100 + rng.int(51, 99), 3],
    [(whole * 10 + top - 2) * 100 + rng.int(11, 99), 3],
  ].map((v) => f(decimal(...v)));
  if (small) {
    return {
      prompt: 'Which of these numbers is the smallest?',
      right: row[1],
      wrong: [row[0], row[2], row[3]],
      why: 'The whole numbers are the same, so the tenths decide, and only this one has 0 of them.',
    };
  }
  return {
    prompt: 'Which of these numbers is the largest?',
    right: row[0],
    wrong: row.slice(1),
    why: `The whole numbers are the same, so the tenths decide, and only this one has ${top} of them. How many digits there are doesn't matter.`,
  };
}

function dcmMiddle(rng) {
  const [n, places] = [rng.int(1, 98), rng.int(1, 2)];
  const unit = 10 ** (places + 1);
  const long = (k) => `${div(k, unit)}.${String(k % unit).padStart(places + 1, '0')}`;
  const near = [
    [n * 10 + 5, places],
    [n * 100 + 5, places + 2],
    [n * 10 + 1, places + 1],
    [n * 10 + 15, places + 1],
  ];
  const ask = `Which number is exactly in the middle between ${decimal(n, places)} and ${decimal(n + 1, places)}?`;
  return decimalIs(ask, n * 10 + 5, places + 1, near, `With one more digit, they are ${long(n * 10)} and ${long(n * 10 + 10)}.`);
}

function dcmRound(rng) {
  const [n, places] = [noZeroEnd(rng, 1001, 99999), rng.int(1, 2)];
  const unit = 10 ** (4 - places);
  const rounded = div(n + unit / 2, unit);
  if (rounded % 10 === 0) return dcmRound(rng);
  const digit = div(n, unit / 10) % 10;
  const down = div(n, unit);
  const near = [
    [rounded === down ? down + 1 : down, places],
    [rounded + 1, places],
    [div(n + unit * 5, unit * 10), places - 1],
    [div(n + unit / 20, unit / 10), places + 1],
  ];
  const why = `The next digit is ${digit === 8 ? 'an' : 'a'} ${digit}, so it ${digit < 5 ? 'stays as it is' : 'goes up'}.`;
  return decimalIs(`Round ${decimal(n, 4)} to ${places} digit${plural(places)} after the point.`, rounded, places, near, why);
}

function dcmRibbon(rng) {
  const [piece, long] = [noZeroEnd(rng, 11, 95), rng.int(3, 9)];
  const count = div(long * 100, piece);
  if ((long * 100) % piece === 0) return dcmRibbon(rng);
  const ask = `A ribbon is ${long} m long. How many whole pieces of ${decimal(piece, 2)} m can you cut from it?`;
  const why = `${f(`${long * 100} ${OVER} ${piece}`)} is ${count}, and ${long * 100 - count * piece} cm are left. That's too short for another piece.`;
  return restIs(ask, count, [count + 1, count - 1, count * 10, div(long * piece, 100)], why);
}

function dcmFraction(rng) {
  const places = rng.int(1, 3);
  const n = noZeroEnd(rng, 2, 10 ** Math.min(places, 2) - 1) * (places === 3 ? 5 : 1);
  if (n >= 10 ** places || n % 10 === 0) return dcmFraction(rng);
  const low = 10 ** places;
  const near = [
    [n, low / 10],
    [n, low * 10],
    [1, n],
    [low - n, low],
  ];
  const why = `${places} digit${plural(places)} after the point, so these are ${PLACE_NAMES[places]}: ${f(over(n, low))}.${shorter(n, low)}`;
  return part(`Write ${decimal(n, places)} as a fraction, as short as possible.`, n, low, near, why);
}

function dcmPoint(rng) {
  const [low, places] = rng.pick([
    [2, 1],
    [4, 2],
    [5, 1],
    [8, 3],
    [20, 2],
    [25, 2],
    [40, 3],
    [50, 2],
  ]);
  const [top, whole] = [rng.int(1, low - 1), rng.int(0, 3)];
  if (gcd(top, low) > 1) return dcmPoint(rng);
  const unit = 10 ** places;
  const [n, k] = [((whole * low + top) * unit) / low, unit / low];
  const joined = (v) => [whole * 10 ** String(v).length + v, String(v).length];
  const near = [[n, places + 1], joined(low), joined(top), [whole * 100 + top * 10 + low, 2], [n + 1, places]];
  const why = `Make the bottom ${unit}, with times ${k}: ${f(`${over(top, low)} = ${over(top * k, unit)}`)}.`;
  const { match: _, ...made } = decimalIs(`Write ${f(`${whole || ''}${over(top, low)}`)} as a decimal.`, n, places, near, why);
  const right = decimal(n, places);
  return { ...made, accept: right[0] === '0' ? [right, right.slice(1)] : [right] };
}

function dcmEnds(rng) {
  const fine = rng.pick([8, 16, 20, 25, 40, 50]);
  const other = rng.shuffled([3, 6, 7, 9, 11, 12, 13, 14, 15, 18]).slice(0, 3);
  if (rng.int(0, 1)) {
    return {
      prompt: 'Which of these fractions is a decimal that ends?',
      right: f(over(1, fine)),
      wrong: other.map((d) => f(over(1, d))),
      why: `${fine} is made only of 2s and 5s, so the fraction can get a bottom such as 100 or 1000. The others have another prime number in the bottom.`,
    };
  }
  const row = rng.shuffled([4, 5, 8, 10, 16, 20, 25, 40, 50]).slice(0, 3);
  return {
    prompt: 'Which of these fractions is a decimal that never ends?',
    right: f(over(1, other[0])),
    wrong: row.map((d) => f(over(1, d))),
    why: `${other[0]} isn't made only of 2s and 5s. So the rests of the division come again and again.`,
  };
}

function dcmRepeat(rng) {
  const two = rng.int(0, 1);
  const n = two ? rng.int(1, 98) : rng.int(1, 8);
  if (two && n % 11 === 0) return dcmRepeat(rng);
  const [group, low] = [String(n).padStart(1 + two, '0'), two ? 99 : 9];
  const near = [
    [n, low + 1],
    [n, (low + 1) * 10],
    [n, two ? 9 : 99],
    [n + 1, low],
  ];
  const why = `${two ? 'Two digits repeat' : 'One digit repeats'}, so it's ${n} above ${low}.${shorter(n, low)}`;
  return part(`Which fraction is 0.${group.repeat(3)}…? Write it as short as possible.`, n, low, near, why);
}

function dcmAdd(rng) {
  const [a, b] = [noZeroEnd(rng, 11, 299), noZeroEnd(rng, 101, 1999)];
  const n = a * 10 + b;
  const near = [
    [a + b, 2],
    [a + b, 1],
    [n - 100, 2],
    [n + 10, 2],
    [n - 10, 2],
  ];
  const why = `Points below each other: ${f(`${div(a, 10)}.${a % 10}0 + ${decimal(b, 2)}`)}.`;
  return decimalIs(`Work it out: ${f(`${decimal(a, 1)} + ${decimal(b, 2)}`)}`, n, 2, near, why);
}

function dcmTenths(rng) {
  const [a, b] = [rng.int(3, 9), rng.int(3, 9)];
  if (a + b < 11) return dcmTenths(rng);
  const near = [
    [a + b, 2],
    [a + b + 1, 1],
    [a * b, 1],
    [a + b, 3],
  ];
  const why = `${a} tenths and ${b} tenths are ${a + b} tenths, and 10 of them are a whole.`;
  return decimalIs(`Work it out: ${f(`0.${a} + 0.${b}`)}`, a + b, 1, near, why);
}

function dcmSubtract(rng) {
  const [a, b] = [noZeroEnd(rng, 21, 199), noZeroEnd(rng, 101, 1899)];
  const n = a * 10 - b;
  if (n < 11 || n % 10 === 0) return dcmSubtract(rng);
  const near = [
    [n + 100, 2],
    [n + 10, 2],
    [abs(a - b), 2],
    [n + 2 * (b % 10), 2],
    [n - 10, 2],
  ];
  const why = `Fill up with a zero, so that there's something to take away from: ${f(`${div(a, 10)}.${a % 10}0 - ${decimal(b, 2)}`)}.`;
  return decimalIs(`Work it out: ${f(`${decimal(a, 1)} - ${decimal(b, 2)}`)}`, n, 2, near, why);
}

function dcmWhole(rng) {
  const [k, places] = [rng.int(1, 20), rng.int(1, 2)];
  const unit = 10 ** places;
  const b = noZeroEnd(rng, 1, k * unit - 1);
  const n = k * unit - b;
  const near = [
    [n + unit, places],
    [n + unit / 10, places],
    [k * unit + b, places],
    [abs(k - b), places],
    [n + 1, places],
  ];
  const why = `Write ${k} as ${k}.${'0'.repeat(places)}. Check it: ${f(`${decimal(n, places)} + ${decimal(b, places)} = ${k}`)}.`;
  return decimalIs(`Work it out: ${f(`${k} - ${decimal(b, places)}`)}`, n, places, near, why);
}

function dcmChange(rng) {
  const bill = rng.pick([10, 20, 50]);
  const cents = noZeroEnd(rng, 101, bill * 100 - 101);
  const n = bill * 100 - cents;
  const [more, euros] = [100 - (cents % 100), div(cents, 100) + 1];
  const near = [
    [n + 100, 2],
    [n + 10, 2],
    [n - 100, 2],
    [bill * 100 + cents, 2],
    [n + 1, 2],
  ];
  const ask = `You buy something for ${money(cents)} euros and pay with a ${bill} euro bill. How many euros do you get back?`;
  return decimalIs(ask, n, 2, near, `Count up: ${more} cent${plural(more)} to ${euros} euros, and ${bill - euros} to ${bill}.`);
}

function dcmMissing(rng) {
  const [a, n] = [noZeroEnd(rng, 11, 99), noZeroEnd(rng, 11, 99)];
  const near = [
    [2 * a + n, 1],
    [n + 10, 1],
    [n - 1, 1],
    [n, 2],
  ];
  const [one, two] = [decimal(a, 1), decimal(a + n, 1)];
  return decimalIs(`Which number is missing? ${f(`${BOX} + ${one} = ${two}`)}`, n, 1, near, `Undo the plus: ${f(`${two} - ${one} = ${decimal(n, 1)}`)}.`);
}

function dcmUp(rng) {
  const [n, places, zeros] = [noZeroEnd(rng, 11, 999), rng.int(1, 3), rng.int(1, 3)];
  if (n < 10 ** (places - 1)) return dcmUp(rng);
  const right = n * 10 ** zeros;
  const near = [
    [right * 10, places],
    [right, places + 1],
    [n, places],
    [right, places + 2],
  ];
  const why = `The number gets larger, so the point moves ${zeros} place${plural(zeros)} to the right.`;
  return decimalIs(`Work it out: ${f(`${10 ** zeros} ${TIMES} ${decimal(n, places)}`)}`, right, places, near, why);
}

function dcmDown(rng) {
  const [n, places, zeros] = [noZeroEnd(rng, 11, 999), rng.int(0, 2), rng.int(1, 3)];
  const near = [
    [n, places + zeros + 1],
    [n, places + zeros - 1],
    [n * 10 ** zeros, places],
    [n, places + zeros + 2],
  ];
  const why = `The number gets smaller, so the point moves ${zeros} place${plural(zeros)} to the left.`;
  return decimalIs(`Work it out: ${f(`${decimal(n, places)} ${OVER} ${10 ** zeros}`)}`, n, places + zeros, near, why);
}

function dcmTimes(rng) {
  const [a, b, p, q] = [noZeroEnd(rng, 2, 29), rng.int(2, 9), rng.int(1, 2), rng.int(1, 2)];
  if (p + q > 3) return dcmTimes(rng);
  const near = [
    [a * b, p + q - 1],
    [a * b, p + q + 1],
    [a + b, p + q],
    [a * b + a, p + q],
  ];
  const why = `${f(`${a} ${TIMES} ${b} = ${a * b}`)}, and there are ${p + q} digits after the points.`;
  return decimalIs(`Work it out: ${f(`${decimal(a, p)} ${TIMES} ${decimal(b, q)}`)}`, a * b, p + q, near, why);
}

function dcmDigits(rng) {
  const [a, b, p, q] = [noZeroEnd(rng, 12, 99), noZeroEnd(rng, 12, 99), rng.int(1, 2), rng.int(0, 2)];
  const [n, k] = [a * b, p + q];
  if (n % 10 === 0) return dcmDigits(rng);
  const near = [
    [n, k + 1],
    [n, k - 1],
    [n, k + 2],
    [n * 10, 0],
  ];
  const ask = `You know that ${f(`${a} ${TIMES} ${b} = ${n}`)}. Use it to work out ${f(`${decimal(a, p)} ${TIMES} ${decimal(b, q)}`)}.`;
  const why = `There ${k === 1 ? 'is 1 digit' : `are ${k} digits`} after the points together, so the answer has ${k}, too.`;
  return decimalIs(ask, n, k, near, why);
}

function dcmKilo(rng) {
  const [cost, grams] = [noZeroEnd(rng, 12, 99), rng.pick([2, 3, 4, 6, 7, 8, 9, 12, 14, 15, 18, 25])];
  const ware = rng.pick(WARES);
  const [n, kg] = [cost * grams, decimal(grams, 1)];
  const near = [
    [n, 1],
    [n, 3],
    [cost + grams, 1],
    [n + cost, 2],
  ];
  const line = f(`${kg} ${TIMES} ${decimal(cost, 1)} = ${decimal(n, 2)}`);
  const why = `${line}. For ${kg} kg, it has to be ${grams < 10 ? 'less' : 'more'} than the price of a kilo.`;
  return decimalIs(`A kilo of ${ware} costs ${money(cost * 10)} euros. How many euros do ${kg} kg cost?`, n, 2, near, why);
}

function dcmUnits(rng) {
  const [big, small, zeros] = rng.pick([
    ['m', 'cm', 2],
    ['km', 'm', 3],
    ['kg', 'g', 3],
    ['liters', 'ml', 3],
    ['cm', 'mm', 1],
    ['m', 'mm', 3],
  ]);
  const [n, places, up] = [noZeroEnd(rng, 11, 999), rng.int(1, 2), rng.int(0, 1)];
  const [unit, isLiter] = [10 ** zeros, big === 'liters'];
  if (up) {
    const k = n * unit;
    const near = [
      [k * 10, places],
      [k, places + 1],
      [n, places + zeros],
      [k, places + 2],
    ];
    const why = `${isLiter ? 'Each liter has' : `1 ${big} has`} ${unit} ${small}, and you need more of the smaller unit. So it's times ${unit}.`;
    return decimalIs(`How many ${small} are ${decimal(n, places)} ${big}?`, k, places, near, why);
  }
  const near = [
    [n, zeros + 1],
    [n, zeros - 1],
    [n * unit, 0],
    [n, zeros + 2],
  ];
  const why = `${isLiter ? 'A liter takes' : `1 ${big} takes`} ${unit} ${small}, and you need fewer of the larger unit. So it's divided by ${unit}.`;
  return decimalIs(`How many ${big} are ${n} ${small}?`, n, zeros, near, why);
}

function dcmShare(rng) {
  const [b, n, places] = [rng.int(2, 9), noZeroEnd(rng, 12, 199), rng.int(1, 2)];
  const a = b * n;
  if (a % 10 === 0) return dcmShare(rng);
  const near = [
    [n, places + 1],
    [n, places - 1],
    [n + 1, places],
    [n + 10, places],
    [n * 10 + 5, places + 1],
  ];
  const why = `Divide as always, and write the point when you get to it. Check it: ${f(`${b} ${TIMES} ${decimal(n, places)} = ${decimal(a, places)}`)}.`;
  return decimalIs(`Work it out: ${f(`${decimal(a, places)} ${OVER} ${b}`)}`, n, places, near, why);
}

function dcmDivisor(rng) {
  const [b, n, p, q] = [rng.int(2, 12), noZeroEnd(rng, 2, 60), rng.int(1, 2), rng.int(0, 1)];
  const a = b * n;
  if (b === 10 || a % 10 === 0) return dcmDivisor(rng);
  const near = [
    [n, q + 1],
    [n * 10, q],
    [n, q + 2],
    [n + 1, q],
  ];
  const why = `Move both points by ${p} place${plural(p)}: ${f(`${decimal(a, q)} ${OVER} ${b} = ${decimal(n, q)}`)}.`;
  return decimalIs(`Work it out: ${f(`${decimal(a, p + q)} ${OVER} ${decimal(b, p)}`)}`, n, q, near, why);
}

function dcmFits(rng) {
  const [size, name] = rng.pick([
    [25, 'a quarter'],
    [5, 'a twentieth'],
    [20, 'a fifth'],
    [50, 'a half'],
    [10, 'a tenth'],
  ]);
  const whole = rng.int(2, 15);
  const each = 100 / size;
  const n = whole * each;
  const why = `It's ${name}, so it fits ${each} times into each whole one: ${f(`${whole} ${TIMES} ${each} = ${n}`)}.`;
  return restIs(`How often does ${decimal(size, 2)} fit into ${whole}?`, n, [div(whole * size, 100), n * 10, whole, n + whole, whole + size], why);
}

function dcmOne(rng) {
  const [count, cents] = [rng.pick([4, 5, 6, 8, 10, 12]), rng.int(5, 39) * 5];
  const all = count * cents;
  const near = [
    [cents, 1],
    [cents, 3],
    [cents + 10, 2],
    [all * count, 2],
    [cents - 5, 2],
  ];
  const why = `${f(`${decimal(all, 2)} ${OVER} ${count} = ${decimal(cents, 2)}`)}, or ${cents} cents.`;
  return decimalIs(`${count} cans cost ${money(all)} euros. How many euros does one can cost?`, cents, 2, near, why);
}

function dcmCheaper(rng) {
  const [a, b] = [rng.pick([3, 4, 5, 6]), rng.pick([7, 8, 9, 10, 12])];
  const [one, off, large] = [rng.int(40, 180), rng.int(2, 15), rng.int(0, 1)];
  const [p, q] = large ? [one + off, one] : [one, one + off];
  const near = [
    [Math.max(p, q), 2],
    [one, 1],
    [off, 2],
    [p + q, 2],
  ];
  const packs = `${a} rolls cost ${money(a * p)} euros, and ${b} rolls of the same kind cost ${money(b * q)} euros.`;
  const why = `One roll costs ${money(p)} euros in the small pack and ${money(q)} euros in the large one.`;
  return decimalIs(`${packs} How many euros does one roll cost in the cheaper pack?`, one, 2, near, why);
}

function dcmMillion(rng) {
  const [n, places] = [noZeroEnd(rng, 11, 99), rng.int(1, 2)];
  const [word, zeros] = rng.pick([
    ['thousand', 3],
    ['million', 6],
    ['billion', 9],
  ]);
  const right = n * 10 ** (zeros - places);
  const why = `One ${word} has ${zeros} zeros, so the point moves ${zeros} places to the right: ${withComma(right)}.`;
  return restIs(`Write ${decimal(n, places)} ${word} with all its digits.`, right, [right * 10, right / 10, right * 100, n], why);
}

function dcmExponent(rng) {
  const [n, power, small] = [noZeroEnd(rng, 11, 99), rng.int(2, 9), rng.int(0, 1)];
  if (small) {
    const [d, k] = [n % 10, Math.min(power, 6)];
    const ask = `Which number is missing? ${f(`${decimal(d, k)} = ${d} ${TIMES} 10^{-${BOX}}`)}`;
    return restIs(ask, k, [k - 1, k + 1, k + 2, k + 3], `The ${d} is at place ${k} after the point.`);
  }
  const ask = `Which exponent is missing? ${f(`${n * 10 ** (power - 1)} = ${decimal(n, 1)} ${TIMES} 10^{${BOX}}`)}`;
  const why = `From behind the ${div(n, 10)} to the end, the point moves ${power} places.`;
  return restIs(ask, power, [power - 1, power + 1, power + 2, power - 2], why);
}

function dcmMinutes(rng) {
  const [tenths, back] = [noZeroEnd(rng, 1, 49), rng.int(0, 1)];
  const [right, hours] = [tenths * 6, decimal(tenths, 1)];
  if (back) {
    const near = [
      [right, 2],
      [tenths, 2],
      [right, 1],
      [tenths + 5, 1],
    ];
    return decimalIs(
      `How many hours are ${right} minutes? Give a decimal.`,
      tenths,
      1,
      near,
      `An hour has 60 minutes: ${f(`${right} ${OVER} 60 = ${hours}`)}.`,
    );
  }
  const near = [tenths * 10, tenths, div(tenths, 10) * 60 + (tenths % 10), right + 10];
  return restIs(`How many minutes are ${hours} hours?`, right, near, `An hour has 60 minutes, not 100: ${f(`${hours} ${TIMES} 60 = ${right}`)}.`);
}

function dcmTrip(rng) {
  const [tenths, speed, ask] = [rng.pick([5, 15, 25, 35, 12, 14, 18, 22]), rng.int(3, 12) * 10, rng.int(0, 1)];
  const [way, hours] = [(tenths * speed) / 10, decimal(tenths, 1)];
  const start = `A car goes ${speed} km in an hour.`;
  if (ask) {
    const near = [
      [tenths, 2],
      [tenths + 5, 1],
      [tenths, 0],
      [way > speed ? way - speed : speed, 1],
    ];
    const why = `How often do ${speed} km fit into ${way} km? ${f(`${way} ${OVER} ${speed} = ${hours}`)}`;
    return decimalIs(`${start} How many hours does it need for ${way} km?`, tenths, 1, near, why);
  }
  const near = [speed * tenths, speed + tenths, way + speed / 2, way + 10];
  return restIs(`${start} How many km does it go in ${hours} hours?`, way, near, f(`${hours} ${TIMES} ${speed} = ${way}`));
}

function dcmShop(rng) {
  const [count, each, pen, bill] = [rng.int(2, 5), rng.int(11, 39) * 5, rng.int(5, 39) * 10, rng.pick([10, 20])];
  const cost = count * each + pen;
  const n = bill * 100 - cost;
  if (n < 50 || n % 100 === 0) return dcmShop(rng);
  const near = [
    [cost, 2],
    [bill * 100 - each - pen, 2],
    [n + pen, 2],
    [n + 100, 2],
    [n + 10, 2],
  ];
  const ask = `You buy ${count} notebooks for ${money(each)} euros each and a pen for ${money(pen)} euros. You pay with a ${bill} euro bill.`;
  const why = `The notebooks cost ${money(count * each)} euros, and with the pen it's ${money(cost)} euros.`;
  return decimalIs(`${ask} How many euros do you get back?`, n, 2, near, why);
}

function dcmFuel(rng) {
  const [use, hundreds] = [noZeroEnd(rng, 41, 95), noZeroEnd(rng, 12, 59)];
  const n = use * hundreds;
  const near = [
    [n, 1],
    [n, 3],
    [use + hundreds, 1],
    [n + use * 10, 2],
  ];
  const [liters, times100] = [decimal(use, 1), decimal(hundreds, 1)];
  const ask = `A car uses ${liters} liters of fuel for 100 km. How many liters does it use for ${hundreds * 10} km?`;
  return decimalIs(ask, n, 2, near, `${hundreds * 10} km are ${times100} times 100 km: ${f(`${times100} ${TIMES} ${liters}`)}.`);
}

/** A question with a whole number as its answer, also below zero. */
function signedIs(ask, n, wrong, why) {
  return {
    prompt: ask,
    right: f(String(n)),
    accept: [String(n)],
    match: 'math',
    wrong: without(
      wrong.map((w) => f(String(w))),
      f(String(n)),
    ),
    more: [1, -1, 2, -2, 3].map((k) => f(String(n + k))),
    why,
  };
}

function negColder(rng) {
  const [a, b] = [rng.int(1, 9), rng.int(3, 20)];
  if (b <= a) return negColder(rng);
  const ask = `In the evening, it's ${a} degree${plural(a)}. During the night, it gets ${b} degrees colder. How many degrees is it then?`;
  return signedIs(ask, a - b, [b - a, -a - b, a + b, a - b - 1], `${a} down to 0, and the other ${b - a} below zero.`);
}

function negLevel(rng) {
  const [a, b] = [-rng.int(1, 5), rng.int(1, 9)];
  if (a + b === 0) return negLevel(rng);
  const ask = `The ground floor is 0, and parking level 1 is ${f('-1')}. You get into the elevator at ${f(String(a))} and go up ${b} floor${plural(b)}. Where are you?`;
  return signedIs(ask, a + b, [b - a, -a - b, a + b + 1, a - b], `Up is plus: ${f(`${a} + ${b} = ${a + b}`)}.`);
}

function negLargest(rng) {
  const row = rng
    .shuffled(range(1, 30))
    .slice(0, 4)
    .map((n) => -n)
    .sort((a, b) => a - b);
  const isSmall = rng.int(0, 1);
  const right = isSmall ? row[0] : row.at(-1);
  const [ask, side, word] = isSmall ? ['smallest', 'left', 'coldest'] : ['largest', 'right', 'warmest'];
  return {
    prompt: `Which of these numbers is the ${ask}?`,
    right: f(String(right)),
    wrong: row.filter((n) => n !== right).map((n) => f(String(n))),
    why: `It's the one furthest to the ${side} on the number line. Think of temperatures: ${f(String(right))} is the ${word}.`,
  };
}

function negNext(rng) {
  const [n, up] = [-rng.int(2, 40), rng.int(0, 1)];
  const right = up ? n + 1 : n - 1;
  const why = up ? 'After is one step to the right.' : 'Before is one step to the left.';
  const ask = `Which whole number comes right ${up ? 'after' : 'before'} ${f(String(n))} when you count up?`;
  return signedIs(ask, right, [2 * n - right, -right, n + (up ? 2 : -2), -n], why);
}

function negMiddle(rng) {
  const [a, half] = [-rng.int(1, 20), rng.int(2, 12)];
  const b = a + 2 * half;
  const why = `They are ${2 * half} apart, so go ${half} to the right from ${f(String(a))}.`;
  return signedIs(
    `Which number is exactly in the middle between ${f(String(a))} and ${f(String(b))}?`,
    a + half,
    [half, b - a, a + half + 1, -a - half, a + b],
    why,
  );
}

function negSize(rng) {
  const [a, b] = [rng.int(1, 15), rng.int(1, 15)];
  if (a >= b) return negSize(rng);
  const why = `Inside the bars, it's ${f(String(a - b))}, and its distance from 0 is ${b - a}.`;
  return signedIs(`Work it out: ${f(`|${a} - ${b}|`)}`, b - a, [a - b, a + b, -a - b, b - a + 1], why);
}

function negOpposite(rng) {
  const [n, shape] = [rng.int(2, 50), rng.int(0, 2)];
  const why = "It's just as far from 0, on the other side.";
  if (shape === 0) return signedIs(`What's the opposite of ${f(String(-n))}?`, n, [-n, 0, -n - 1, n + 1], why);
  if (shape === 1) return signedIs(`What's the opposite of ${n}?`, -n, [n, 0, 1 - n, -n - 1], why);
  const turns = `Every minus turns you around to the other side of 0. After three of them, you're at ${f(String(-n))}.`;
  return signedIs(`Work it out: ${f(`-(-(-${n}))`)}`, -n, [n, -3 * n, 0, 3 * n], turns);
}

function negFurthest(rng) {
  const sizes = rng.shuffled(range(1, 24)).slice(0, 4);
  const row = sizes.map((n) => (rng.int(0, 1) ? n : -n));
  if (Math.max(...row) < 0 || Math.min(...row) > 0) return negFurthest(rng);
  const right = row.find((n) => abs(n) === Math.max(...sizes));
  return {
    prompt: 'Which of these numbers is the furthest away from 0?',
    right: f(String(right)),
    wrong: row.filter((n) => n !== right).map((n) => f(String(n))),
    why: `Leave out the signs, and compare the distances. The largest one is ${abs(right)}.`,
  };
}

function negAdd(rng) {
  const [a, b, turn] = [rng.int(2, 60), rng.int(2, 60), rng.int(0, 1)];
  if (a === b) return negAdd(rng);
  const n = b - a;
  const why = `The signs are different, so take the difference, ${abs(n)}. The ${n < 0 ? 'minus' : 'plus'} has the larger amount.`;
  return signedIs(`Work it out: ${f(turn ? `${b} + (-${a})` : `-${a} + ${b}`)}`, n, [-n, a + b, -a - b, n + 10], why);
}

function negBoth(rng) {
  const [a, b, turn] = [rng.int(2, 60), rng.int(2, 60), rng.int(0, 1)];
  const n = -a - b;
  const why = `Both go to the left, so the amounts add up: ${f(`${a} + ${b} = ${a + b}`)}. The minus stays.`;
  return signedIs(`Work it out: ${f(turn ? `-${a} - ${b}` : `-${a} + (-${b})`)}`, n, [a + b, b - a, a - b, n + 10], why);
}

function negMissing(rng) {
  const [a, x] = [-rng.int(2, 20), rng.int(-20, 20)];
  if (x === 0 || abs(x) === abs(a)) return negMissing(rng);
  const why = `From ${f(String(a))} to ${f(String(a + x))}, it's ${abs(x)} to the ${x < 0 ? 'left' : 'right'}.`;
  return signedIs(`Which number is missing? ${f(`${a} + ${BOX} = ${a + x}`)}`, x, [-x, 2 * a + x, a + x, x + 1], why);
}

function negPast(rng) {
  const [a, b] = [rng.int(1, 60), rng.int(5, 99)];
  if (a >= b) return negPast(rng);
  const why = `Swap them, subtract, and put a minus in front: ${f(`${b} - ${a} = ${b - a}`)}.`;
  return signedIs(`Work it out: ${f(`${a} - ${b}`)}`, a - b, [b - a, -a - b, a + b, a - b - 1], why);
}

function negDebt(rng) {
  const [a, b] = [rng.int(-30, 30), rng.int(2, 30)];
  if (a === 0 || abs(a) === b) return negDebt(rng);
  return signedIs(`Work it out: ${f(`${a} - (-${b})`)}`, a + b, [a - b, -a - b, b - a, a + b + 1], `Taking away a debt is a plus: ${f(`${a} + ${b}`)}.`);
}

function negSame(rng) {
  const [a, b, shape] = [rng.int(2, 9), rng.int(2, 9), rng.int(0, 2)];
  if (a === b) return negSame(rng);
  const [plus, minus] = [f(`${a} + ${b}`), f(`${a} - ${b}`)];
  const [ask, right, wrong] = [
    [`${a} - (-${b})`, plus, minus],
    [`${a} + (-${b})`, minus, plus],
    [`-${a} - (-${b})`, f(`-${a} + ${b}`), f(`-${a} - ${b}`)],
  ][shape];
  const others = shape < 2 ? [f(`${b} - ${a}`), f(`-${a} - ${b}`)] : [plus, minus];
  const why = shape === 1 ? 'Adding a debt is a minus.' : 'Two minus signs next to each other are a plus.';
  return { prompt: `Which calculation is the same as ${f(ask)}?`, right, wrong: [wrong, ...others], why };
}

function negApart(rng) {
  const [a, b] = [-rng.int(1, 30), rng.int(-29, 30)];
  if (a >= b || !b) return negApart(rng);
  const why = b < 0 ? `They are on the same side of 0, so take ${-b} from ${-a}.` : `${-a} to zero, and ${b} on the other side.`;
  const near = [abs(a + b), a - b, b - a + 1, b - a - 1];
  return signedIs(`How far are ${f(String(a))} and ${f(String(b))} apart on the number line?`, b - a, near, why);
}

function negChange(rng) {
  const [old, now] = [rng.int(-15, 15), rng.int(-15, 15)];
  if (old === now || Math.min(old, now) >= 0 || !old || !now) return negChange(rng);
  const n = now - old;
  const ask = `The temperature goes from ${f(String(old))} to ${f(String(now))} degrees. How large is the change? Write a minus if it gets colder.`;
  return signedIs(ask, n, [-n, now + old, -now - old, n + 1], `New minus old: ${f(`${now} - ${inBrackets(old)} = ${n}`)}.`);
}

function negRow(rng) {
  const [a, b, c, d] = [rng.int(2, 20), rng.int(2, 20), rng.int(2, 20), rng.int(2, 20)];
  const n = -a + b - c + d;
  if (new Set([a, b, c, d]).size < 4) return negRow(rng);
  const near = [-n, a + b - c + d, -a + b - c - d, n + 2 * c, n + 1];
  const piles = `Plus: ${f(`${b} + ${d} = ${b + d}`)}. Minus: ${f(`${a} + ${c} = ${a + c}`)}.`;
  return signedIs(`Work it out: ${f(`-${a} + ${b} - ${c} + ${d}`)}`, n, near, `${piles} Together: ${f(`${b + d} - ${a + c} = ${n}`)}.`);
}

function negGone(rng) {
  const [a, b, c] = [rng.int(21, 99), rng.int(2, 20), rng.int(2, 20)];
  if (b === c) return negGone(rng);
  const why = `The ${a} and the ${f(String(-a))} are opposites, so they are gone. What's left is ${f(`-${b} + ${c}`)}.`;
  return signedIs(`Work it out: ${f(`${a} - ${b} - ${a} + ${c}`)}`, c - b, [b - c, -b - c, b + c, 2 * a - b + c], why);
}

function negTimes(rng) {
  const [a, b, turn] = [rng.int(2, 12), rng.int(2, 12), rng.int(0, 1)];
  const n = -a * b;
  const line = f(turn ? `(-${a}) ${TIMES} ${b}` : `${a} ${TIMES} (-${b})`);
  return signedIs(`Work it out: ${line}`, n, [-n, -a - b, a - b, n + a], `Different signs give a minus, and ${f(`${a} ${TIMES} ${b} = ${a * b}`)}.`);
}

function negProduct(rng) {
  const [a, b] = [rng.int(2, 12), rng.int(2, 12)];
  const n = a * b;
  const why = `Minus times minus is plus, and ${f(`${a} ${TIMES} ${b} = ${n}`)}.`;
  return signedIs(`Work it out: ${f(`(-${a}) ${TIMES} (-${b})`)}`, n, [-n, -a - b, a + b, n + a], why);
}

function negThree(rng) {
  const row = [];
  for (let i = 0; i < 3; i += 1) {
    const size = rng.int(2, 6);
    row.push(size * rng.pick([-1, -1, 1]));
  }
  const count = row.filter((n) => n < 0).length;
  if (count < 2) return negThree(rng);
  const n = row[0] * row[1] * row[2];
  const why = `There are ${count} minus signs, so the result is ${count === 2 ? 'positive' : 'negative'}.`;
  return signedIs(`Work it out: ${f(row.map(inBrackets).join(` ${TIMES} `))}`, n, [-n, sum(row), n + row[0], -n + row[1]], why);
}

function negWhich(rng) {
  const [a, b, c, isMinus] = [rng.int(2, 9), rng.int(2, 9), rng.int(2, 9), rng.int(0, 1)];
  const even = [`(-${a}) ${TIMES} (-${b})`, `(-${c}) ${TIMES} ${b} ${TIMES} (-${a})`, `${b} ${TIMES} (-${a}) ${TIMES} (-1)`];
  const odd = [`(-${a}) ${TIMES} ${b}`, `(-${c}) ${TIMES} (-${b}) ${TIMES} (-${a})`, `${b} ${TIMES} ${c} ${TIMES} (-${a})`];
  return {
    prompt: `Which of these products is ${isMinus ? 'negative' : 'positive'}?`,
    right: f(rng.pick(isMinus ? odd : even)),
    wrong: (isMinus ? even : odd).map(f),
    why: `It has an ${isMinus ? 'odd' : 'even'} number of minus signs. You don't have to multiply.`,
  };
}

function negFactor(rng) {
  const signed = () => {
    const size = rng.int(2, 12);
    return size * rng.pick([-1, 1]);
  };
  const [a, x] = [signed(), signed()];
  if (a > 0 && x > 0) return negFactor(rng);
  const why = `${abs(a * x)} divided by ${abs(a)} is ${abs(x)}, and ${x < 0 ? 'different signs give a minus' : 'same signs give a plus'}.`;
  return signedIs(`Which number is missing? ${f(`${inBrackets(a)} ${TIMES} ${BOX} = ${a * x}`)}`, x, [-x, a * x - a, x + 1, x - 1], why);
}

function negDivide(rng) {
  const [b, q] = [rng.int(2, 12), rng.int(2, 12)];
  const [s, t] = rng.pick([
    [-1, 1],
    [1, -1],
    [-1, -1],
  ]);
  const n = q * s * t;
  const why = `${f(`${b * q} ${OVER} ${b} = ${q}`)}, and ${s === t ? 'same signs give a plus' : 'different signs give a minus'}.`;
  return signedIs(`Work it out: ${f(`${inBrackets(s * b * q)} ${OVER} ${inBrackets(t * b)}`)}`, n, [-n, n + 1, s * b * q - t * b, -n - 1], why);
}

function negMean(rng) {
  const [mean, a, b] = [rng.int(-8, 3), rng.int(-9, 9), rng.int(-9, 9)];
  const c = 3 * mean - a - b;
  const row = [a, b, c];
  if (abs(c) > 12 || new Set(row).size < 3 || row.includes(0) || Math.min(...row) > 0 || !mean) return negMean(rng);
  const size = sum(row.map(abs));
  const [x, y, z] = row.map((n) => f(String(n)));
  const why = `Together, they are ${f(String(3 * mean))}, and there are 3 of them: ${f(`${inBrackets(3 * mean)} ${OVER} 3 = ${mean}`)}.`;
  return signedIs(`What's the mean of ${x}, ${y} and ${z}?`, mean, [-mean, 3 * mean, div(size, 3), mean + 1, mean - 1], why);
}

function negPower(rng) {
  const [base, k] = rng.pick([
    [2, 3],
    [2, 4],
    [2, 5],
    [3, 2],
    [3, 3],
    [3, 4],
    [4, 2],
    [4, 3],
    [5, 2],
    [5, 3],
    [6, 2],
    [7, 2],
    [8, 2],
    [9, 2],
    [10, 2],
    [10, 3],
    [10, 5],
  ]);
  const n = (-base) ** k;
  const why = `That's ${k} minus signs, an ${k % 2 ? 'odd' : 'even'} number. So the result is ${n > 0 ? 'positive' : 'negative'}.`;
  return signedIs(`Work it out: ${f(`(-${base})^${k}`)}`, n, [-n, -base * k, base * k, n + base], why);
}

function negSquare(rng) {
  const a = rng.int(3, 12);
  const why = `Without brackets, the exponent belongs only to the ${a}. So square first, and then put the minus in front.`;
  return signedIs(`Work it out: ${f(`-${a}^2`)}`, -a * a, [a * a, -2 * a, 2 * a, -a * a + a], why);
}

function negOnes(rng) {
  const [k, more] = [rng.int(11, 99), rng.int(2, 9)];
  const n = k % 2 ? -more : more;
  const why = `${k} is an ${k % 2 ? 'odd' : 'even'} number, so the power is ${f(k % 2 ? '-1' : '1')}.`;
  return signedIs(`Work it out: ${f(`${more} ${TIMES} (-1)^{${k}}`)}`, n, [-n, -k * more, 0, k * more], why);
}

function negOrder(rng) {
  const [a, b, c] = [rng.int(2, 15), rng.int(2, 9), rng.int(2, 9)];
  const n = a + b * c;
  const why = `Times comes first: ${f(`${b} ${TIMES} (-${c}) = -${b * c}`)}. Then ${f(`${a} - (-${b * c}) = ${n}`)}.`;
  return signedIs(`Work it out: ${f(`${a} - ${b} ${TIMES} (-${c})`)}`, n, [a - b * c, (a - b) * -c, -n, n + 1], why);
}

function negInside(rng) {
  const [a, b, c] = [rng.int(1, 9), rng.int(2, 15), rng.int(2, 9)];
  if (a >= b) return negInside(rng);
  const n = (b - a) * c;
  const why = `The brackets first: ${f(`${a} - ${b} = ${a - b}`)}. Then minus times minus is plus.`;
  return signedIs(`Work it out: ${f(`(${a} - ${b}) ${TIMES} (-${c})`)}`, n, [-n, a + b * c, a - b - c, n + c], why);
}

function negLetter(rng) {
  const [x, b] = [-rng.int(2, 9), rng.int(2, 9)];
  if (x + b === 0) return negLetter(rng);
  const [square, more] = [x * x, b * x];
  const why = `With brackets: ${f(`(${x})^2 + ${b} ${TIMES} (${x}) = ${square} - ${-more}`)}.`;
  const near = [-square + more, square - more, -square - more, square + more + 1];
  return signedIs(`How much is ${f(`x^2 + ${b}x`)} if ${f('x')} is ${f(String(x))}?`, square + more, near, why);
}

function negBar(rng) {
  const [a, b, q] = [rng.int(1, 9), rng.int(2, 9), rng.int(2, 6)];
  const low = rng.int(1, 5);
  const [top, bottom] = [-b * q, b * rng.pick([-1, 1])];
  const n = top / bottom;
  const line = f(`\\frac{${a} - ${a - top}}{${low} - ${inBrackets(low - bottom)}}`);
  return signedIs(`Work it out: ${line}`, n, [-n, n + 1, top - bottom, top + bottom], `First the top, then the bottom: ${f(`\\frac{${top}}{${bottom}}`)}.`);
}

function negDecimal(rng) {
  const [a, b, isMinus] = [noZeroEnd(rng, 2, 99), noZeroEnd(rng, 2, 99), rng.int(0, 1)];
  const n = isMinus ? -a - b : b - a;
  if (n >= 0 || n % 10 === 0) return negDecimal(rng);
  const show = (w) => `${w < 0 ? '-' : ''}${decimal(abs(w), 1)}`;
  const near = [-n, ...(isMinus ? [a - b, b - a] : [-a - b, a + b]), n - 10].map((w) => f(show(w)));
  const why = isMinus ? 'Both go to the left, so add the amounts.' : 'The signs are different, so take the difference. The minus has the larger amount.';
  return {
    prompt: `Work it out: ${f(`-${decimal(a, 1)} ${isMinus ? '-' : '+'} ${decimal(b, 1)}`)}`,
    right: f(show(n)),
    accept: [show(n)],
    match: 'math',
    wrong: without(near, f(show(n))),
    more: [1, 2, 3].map((k) => f(show(n - k))),
    why,
  };
}

function negFraction(rng) {
  const [a, b, c, d] = twoParts(rng, 8);
  const low = lcm(b, d);
  const [p, q] = [(a * low) / b, (c * low) / d];
  if (p <= q) return negFraction(rng);
  const show = ([top, below]) => f(`${top < 0 ? '-' : ''}${frac(abs(top), below)}`);
  const right = show([q - p, low]);
  const near = [
    [p - q, low],
    [-p - q, low],
    [-a - c, b + d],
  ];
  const more = [
    [q - p - 1, low + 1],
    [q - p, low + 1],
    [q - p, low + 2],
  ];
  const line = f(`-${over(p, low)} + ${over(q, low)}`);
  return {
    prompt: `${SHORT} ${f(`-${over(a, b)} + ${over(c, d)}`)}`,
    right,
    accept: [`-${slash(p - q, low)}`],
    match: 'math',
    form: 'simplest',
    wrong: without(near.map(show), right),
    more: more.map(show),
    why: `With the bottom ${low}, it's ${line}. The minus is stronger, and the difference is ${f(over(p - q, low))}.`,
  };
}

function negAccount(rng) {
  const [a, b, c] = [rng.int(2, 20) * 5, rng.int(5, 40) * 5, rng.int(5, 40) * 5];
  const n = -a + b - c;
  if (b === c || n >= 0 || b <= a) return negAccount(rng);
  const ask = `Your account shows ${f(String(-a))} euros. You put ${b} euros in and pay a bill of ${c} euros. What does it show then?`;
  return signedIs(ask, n, [-n, a + b - c, -a - b + c, -a - b - c, n + 10], f(`-${a} + ${b} - ${c} = ${n}`));
}

function negDive(rng) {
  const [deep, up, down] = [rng.int(5, 30) * 10, rng.int(1, 20) * 5, rng.int(1, 20) * 5];
  if (up === down || up >= deep) return negDive(rng);
  const n = -deep + up - down;
  const ask = `A submarine is at a depth of ${deep} m, so at ${f(String(-deep))} m. It rises ${up} m and then dives ${down} m. At which height is it now? The surface is 0.`;
  const near = [-n, -deep - up + down, deep + up - down, -deep - up - down, n + 10];
  return signedIs(ask, n, near, `Up is plus, and down is minus: ${f(`-${deep} + ${up} - ${down} = ${n}`)}.`);
}

function negPoints(rng) {
  const [good, bad, gain, loss] = [rng.int(2, 9), rng.int(3, 12), rng.int(2, 5), rng.int(1, 4)];
  const n = good * gain - bad * loss;
  if (!n || good === bad) return negPoints(rng);
  const rule = `A quiz gives ${gain} points for a right answer and takes ${loss} point${plural(loss)} for a wrong one.`;
  const why = f(`${good} ${TIMES} ${gain} - ${bad} ${TIMES} ${loss} = ${good * gain} - ${bad * loss}`);
  const near = [-n, good * gain + bad * loss, good - bad, bad * gain - good * loss, n + 1];
  return signedIs(`${rule} You have ${good} right and ${bad} wrong answers. How many points is that?`, n, near, why);
}

function negHourly(rng) {
  const [hours, step, start] = [rng.int(2, 9), rng.int(2, 6), rng.int(1, 15)];
  const end = start - hours * step;
  if (end >= 0) return negHourly(rng);
  const fall = end - start;
  const ask = `In ${hours} hours, the temperature in a freezer falls from ${start} to ${f(String(end))} degrees, by the same amount every hour. What's the change in one hour?`;
  const why = `The change is ${f(`${end} - ${start} = ${fall}`)} degrees, and ${f(`${inBrackets(fall)} ${OVER} ${hours} = -${step}`)}.`;
  return signedIs(ask, -step, [step, end, -step - 1, -hours, 1 - step], why);
}

const SCALES = [25000, 50000, 100000, 200000, 300000];
/** A change in percent, and the one that takes it back. */
const UNDO = [
  [25, -20],
  [-50, 100],
  [-20, 25],
  [-60, 150],
  [-75, 300],
  [100, -50],
  [300, -75],
  [-80, 400],
  [-90, 900],
];
const percentText = (n) => f(`${n}\\%`);

/** A question with whole percents as its answer. Typed with or without the sign, it counts. */
function percentIs(ask, n, wrong, why) {
  const right = percentText(n);
  return {
    prompt: ask,
    right,
    accept: [`${n}%`, String(n)],
    match: 'math',
    wrong: without(wrong.map(percentText), right),
    more: [1, -1, 5, 2, 10].map((k) => percentText(n + k)),
    why,
  };
}

/** A question with a ratio as its answer. */
function ratioIs(ask, a, b, wrong, why) {
  const right = f(`${a} : ${b}`);
  const accept = [`${a}:${b}`, `${a} : ${b}`, `${a}: ${b}`, `${a} to ${b}`, `${a}/${b}`];
  return {
    prompt: ask,
    right,
    accept,
    wrong: without(
      wrong.map(([x, y]) => f(`${x} : ${y}`)),
      right,
    ),
    more: [1, 2, 3, 4].map((k) => f(`${a} : ${b + k}`)),
    why,
  };
}

/** Two different numbers that have no common divisor. */
function twoInRatio(rng, most = 9) {
  const [a, b] = [rng.int(1, most), rng.int(1, most)];
  return a !== b && gcd(a, b) === 1 ? [a, b] : twoInRatio(rng, most);
}

function pctShortest(rng) {
  const [[a, b], k] = [twoInRatio(rng), rng.int(2, 12)];
  return ratioIs(
    `Write the ratio ${f(`${a * k} : ${b * k}`)} as short as possible.`,
    a,
    b,
    [
      [b, a],
      [a + 1, b],
      [a, b + 1],
    ],
    `Divide both by ${k}.`,
  );
}

function pctTidy(rng) {
  const [[a, b], k] = [twoInRatio(rng), rng.int(1, 8)];
  const ask = `Write the ratio ${f(`${decimal(a * k, 1)} : ${decimal(b * k, 1)}`)} with whole numbers, as short as possible.`;
  const then = k > 1 ? `Then divide both by ${k}.` : "That's as short as possible.";
  return ratioIs(
    ask,
    a,
    b,
    [
      [b, a],
      [a, 10 * b],
      [10 * a, b],
    ],
    `Multiply both by 10: ${f(`${a * k} : ${b * k}`)}. ${then}`,
  );
}

function pctPiece(rng) {
  const [a, b] = twoInRatio(rng);
  const [one, two] = rng.shuffled(['red', 'blue', 'green', 'yellow']);
  const ask = `In a bag, the ratio of ${one} to ${two} marbles is ${f(`${a} : ${b}`)}, and there are no others. Which part of the marbles is ${one}?`;
  return part(
    ask,
    a,
    a + b,
    [
      [a, b],
      [b, a + b],
      [1, a],
    ],
    `There are ${f(`${a} + ${b} = ${a + b}`)} parts altogether.`,
  );
}

function pctSame(rng) {
  const [[a, b], k] = [twoInRatio(rng, 7), rng.int(2, 6)];
  const rows = [
    [a + k, b + k],
    [b * k, a * k],
    [a * k + 1, b * k],
    [a * k, b * k + 1],
    [a * k + 2, b * k + 1],
  ].filter(([x, y]) => x * b !== y * a);
  return {
    prompt: `Which ratio is the same as ${f(`${a} : ${b}`)}?`,
    right: f(`${a * k} : ${b * k}`),
    wrong: rows.map(([x, y]) => f(`${x} : ${y}`)),
    why: `Both numbers were multiplied by ${k}.`,
  };
}

function pctMissing(rng) {
  const [[a, b], k] = [twoInRatio(rng), rng.int(2, 9)];
  const isFirst = rng.int(0, 1);
  const ask = isFirst ? `\\square : ${b * k}` : `${a * k} : \\square`;
  const [known, right, other] = isFirst ? [b, a * k, b * k] : [a, b * k, a * k];
  const why = `From ${known} to ${other} is times ${k}, so do the same with the other number.`;
  return signedIs(`Which number is missing? ${f(`${a} : ${b} = ${ask}`)}`, right, [right + k, abs(right - k), div(right, k) + other - known, other], why);
}

function pctUnits(rng) {
  const picked = rng.pick([
    ['m', 'cm', 100],
    ['kg', 'g', 1000],
    ['km', 'm', 1000],
    ['euros', 'cents', 100],
  ]);
  const [name, small, many] = picked;
  const [n, whole] = [div(rng.int(1, 19) * many, 20), rng.int(1, 4)];
  const g = gcd(n, whole * many);
  const [a, b] = [n / g, (whole * many) / g];
  const big = name === 'euros' && whole === 1 ? 'euro' : name;
  const why = `Use the same unit first: ${n} ${small} to ${whole * many} ${small}.`;
  return ratioIs(
    `Write the ratio of ${n} ${small} to ${whole} ${big} with whole numbers, as short as possible.`,
    a,
    b,
    [
      [b, a],
      [n, whole],
      [a, b + a],
    ],
    why,
  );
}

function pctShare(rng) {
  const [[a, b], one] = [twoInRatio(rng, 7), rng.int(2, 12)];
  const total = (a + b) * one;
  const why = `There are ${a + b} parts, and one part is ${f(`${total} \\div ${a + b} = ${one}`)}. Mia gets ${a} of them.`;
  return signedIs(
    `Mia and Ben share ${total} euros in the ratio ${f(`${a} : ${b}`)}. How many euros does Mia get?`,
    a * one,
    [b * one, div(total, 2), one, a * one + one],
    why,
  );
}

function pctOther(rng) {
  const [[a, b], one] = [twoInRatio(rng), rng.int(2, 15)];
  const are = (n) => (n === 1 ? 'is' : 'are');
  const why = `${a} part${plural(a)} ${are(a)} ${a * one} euros, so one part is ${one} euros, and ${b} part${plural(b)} ${are(b)} ${b * one}.`;
  const ask = `Two friends share a prize in the ratio ${f(`${a} : ${b}`)}. The first one gets ${a * one} euros. How many euros does the second one get?`;
  return signedIs(ask, b * one, [(a + b) * one, a * one + b - a, one, b * one + one], why);
}

function pctGap(rng) {
  const [[a, b], one] = [twoInRatio(rng, 8), rng.int(2, 12)];
  const [more, less] = a > b ? [a, b] : [b, a];
  if (more - less < 2) return pctGap(rng);
  const all = a + b;
  const ask = `Two sisters share stickers in the ratio ${f(`${more} : ${less}`)}. The older one gets ${(more - less) * one} more than the younger one. How many stickers are there altogether?`;
  return signedIs(
    ask,
    all * one,
    [more * one, all * (more - less), all * one + one, less * one],
    `The difference is ${more - less} parts, so one part is ${one}. Altogether, there are ${all} parts.`,
  );
}

function pctThree(rng) {
  const [a, b, c] = rng
    .shuffled(range(1, 7))
    .slice(0, 3)
    .sort((x, y) => x - y);
  const one = rng.int(2, 12);
  const ask = `Share ${(a + b + c) * one} in the ratio ${f(`${a} : ${b} : ${c}`)}. What's the largest share?`;
  return signedIs(ask, c * one, [b * one, a * one, one, (c + 1) * one], `There are ${a + b + c} parts, and one part is ${one}.`);
}

function pctOne(rng) {
  const [n, cents] = [rng.int(3, 9), 5 * rng.int(5, 90)];
  const ware = rng.pick(['pens', 'eggs', 'rolls', 'tickets', 'candles']);
  const why = `Divide by ${n}: ${f(`${money(n * cents)} \\div ${n} = ${money(cents)}`)}.`;
  return decimalIs(
    `${n} ${ware} cost ${money(n * cents)} euros. How many euros does one cost?`,
    cents,
    2,
    [
      [cents + 10, 2],
      [cents, 1],
      [cents - 5, 2],
      [cents, 3],
    ],
    why,
  );
}

function pctSpeed(rng) {
  const [hours, pace] = [rng.int(2, 6), rng.int(8, 26) * 5];
  const ask = `A train goes ${hours * pace} km in ${hours} hours. How many kilometers per hour is that, on average?`;
  return signedIs(ask, pace, [pace + 5, pace - 5, pace * 2, hours * pace - hours], `Per hour means for one hour, so divide by ${hours}.`);
}

function pctCheaper(rng) {
  const [[n, m], p, q] = [rng.shuffled([2, 3, 4, 5, 6, 8, 10]), rng.int(11, 80), rng.int(11, 80)];
  if (p === q || n * p === m * q) return pctCheaper(rng);
  const [low, high] = p < q ? [p, q] : [q, p];
  const ask = `${n} rolls cost ${money(n * p)} euros in one shop, and ${m} rolls cost ${money(m * q)} euros in another. How many euros does one roll cost where it's cheaper?`;
  return decimalIs(
    ask,
    low,
    2,
    [
      [high, 2],
      [low, 1],
      [low + 3, 2],
      [low - 2, 2],
    ],
    `One roll costs ${money(p)} euros in the first shop, and ${money(q)} in the second.`,
  );
}

function pctSeven(rng) {
  const [a, b, price] = [rng.int(2, 9), rng.int(2, 12), rng.int(3, 15)];
  if (a === b) return pctSeven(rng);
  const why = `One costs ${f(`${a * price} \\div ${a} = ${price}`)} euros, and ${b} cost ${f(`${b} \\times ${price}`)}.`;
  return signedIs(
    `${a} pizzas cost ${a * price} euros. How many euros do ${b} pizzas cost?`,
    b * price,
    [a * price + b - a, b * price + price, a * price * b, abs(b - a) * price],
    why,
  );
}

function pctRecipe(rng) {
  const [per, a, b] = [5 * rng.int(1, 6), 4 * rng.int(2, 6), 4 * rng.int(2, 12)];
  if (a === b) return pctRecipe(rng);
  const grams = (n) => (n * per) / 2;
  const why = `One cookie needs ${f(decimal(per * 5, 1))} g, or go over 4 cookies with ${2 * per} g.`;
  return signedIs(
    `${grams(a)} g of flour make ${a} cookies. How many grams do you need for ${b} cookies?`,
    grams(b),
    [abs(grams(a) + b - a), b * per, grams(b + 4), grams(b - 4)],
    why,
  );
}

function pctFewer(rng) {
  const work = rng.pick([12, 18, 20, 24, 30, 36, 40, 48, 60]);
  const [a, b] = rng.shuffled(range(2, 12).filter((n) => work % n === 0));
  const [days, right] = [work / a, work / b];
  const near = days + a - b;
  const why = `The work stays the same: ${f(`${a} \\times ${days} = ${work}`)} days for one painter. Then divide by ${b}.`;
  return signedIs(
    `${a} painters need ${days} day${plural(days)} for a school. How many days do ${b} painters need?`,
    right,
    [right + 1, right + 2, near > 0 ? near : 3 * right, right + 3],
    why,
  );
}

function pctFaster(rng) {
  const way = rng.pick([120, 240, 360, 480, 600]);
  const [a, b] = rng.shuffled([40, 60, 80, 100, 120].filter((v) => way % v === 0));
  const [before, right] = [way / a, way / b];
  const ask = `At ${a} km per hour, a trip takes ${before} hour${plural(before)}. How many hours does it take at ${b} km per hour?`;
  return signedIs(
    ask,
    right,
    [right + 1, right + 2, right + 3, 2 * right],
    `The way stays the same: ${f(`${a} \\times ${before} = ${way}`)} km. Then divide by ${b}.`,
  );
}

function pctOutside(rng) {
  const [scale, cm] = [rng.pick(SCALES), rng.int(2, 12)];
  const n = (cm * scale) / 1000;
  const ask = `The scale of a map is ${f(`1 : ${scale}`)}. A path is ${cm} cm long on the map. How many kilometers is it really?`;
  return decimalIs(
    ask,
    n,
    2,
    [
      [n, 1],
      [n, 3],
      [n + scale / 1000, 2],
      [2 * n, 2],
    ],
    `1 cm is ${f(String(scale))} cm outside, so ${scale / 100} m or ${decimal(scale / 1000, 2)} km.`,
  );
}

function pctPaper(rng) {
  const [scale, cm] = [rng.pick(SCALES), rng.int(2, 12)];
  const km = decimal((cm * scale) / 1000, 2);
  const ask = `The scale of a map is ${f(`1 : ${scale}`)}. A lake is ${km} km long. How many centimeters is that on the map?`;
  return signedIs(ask, cm, [cm + 1, 10 * cm, 2 * cm, cm + 2], `1 cm on the map is ${decimal(scale / 1000, 2)} km, so divide ${km} by that.`);
}

function pctHundred(rng) {
  const low = rng.pick([4, 5, 10, 20, 25, 50]);
  const [top, k] = [rng.int(1, low - 1), 100 / low];
  const why = `100 is ${k} times ${low}, so it's ${f(`${k} \\times ${top} = ${k * top}`)} out of 100.`;
  return percentIs(`How many percent are ${top} out of ${low}?`, top * k, [top, 100 - top * k, top * k + k, low - top], why);
}

function pctPoint(rng) {
  const n = rng.pick([rng.int(1, 9), rng.int(11, 99), rng.int(101, 250)]);
  return decimalIs(
    `Write ${n}% as a decimal.`,
    n,
    2,
    [
      [n, 1],
      [n, 3],
      [n, 0],
      [n + 1, 2],
    ],
    'Percent means hundredths, so the point moves two places to the left.',
  );
}

function pctBack(rng) {
  const n = rng.pick([rng.int(1, 9), 10 * rng.int(1, 9), rng.int(11, 250)]);
  return percentIs(
    `Write ${f(decimal(n, 2))} as a percentage.`,
    n,
    [10 * n, n + 10, n + 1, n + 100],
    'Multiply by 100, so the point moves two places to the right.',
  );
}

function pctFraction(rng) {
  const n = rng.pick([2, 4, 5, 8, 12, 15, 16, 24, 28, 30, 35, 36, 40, 45, 48, 55, 60, 64, 65, 70, 72, 80, 84, 85, 90, 95]);
  const g = gcd(n, 100);
  const [top, low] = [n / g, 100 / g];
  return part(
    `Write ${n}% as a fraction, as short as possible.`,
    top,
    low,
    [
      [1, n],
      [n, 10],
      [low - top, low],
      [top + 1, low],
    ],
    `It's ${f(over(n, 100))}, and both can be divided by ${g}.`,
  );
}

function pctLeft(rng) {
  const [a, b] = [rng.int(11, 48), rng.int(11, 48)];
  const ask = `${a}% of the cars in a street are black, ${b}% are white, and the rest has other colors. What percentage has other colors?`;
  return percentIs(ask, 100 - a - b, [a + b, 100 - a, 100 - b, 110 - a - b], `Everything is 100%: ${f(`100 - ${a} - ${b}`)}.`);
}

function pctLargest(rng) {
  const n = 5 * rng.int(3, 17);
  const g = gcd(n, 100);
  const shown = rng.shuffled([n, n + 2, n - 3, n - 1]).map((k, i) => {
    if (k === n) return [k, over(n / g, 100 / g)];
    return [k, i % 2 ? `${k}\\%` : decimal(k, 2)];
  });
  const [right, wrong] = [shown.find(([k]) => k === n + 2), shown.filter(([k]) => k !== n + 2)];
  return {
    prompt: 'Which of these numbers is the largest?',
    right: f(right[1]),
    wrong: wrong.map(([, tex]) => f(tex)),
    why: `Write all of them in percent. The largest one is ${n + 2}%.`,
  };
}

function pctOf(rng) {
  const [p, whole] = [5 * rng.int(1, 19), 20 * rng.int(2, 25)];
  const n = (p * whole) / 100;
  const one = decimal(whole, 2);
  return signedIs(
    `How much is ${p}% of ${whole}?`,
    n,
    [whole - n, 10 * n, n + whole / 20, abs(whole - p)],
    `1% is ${f(one)}, so ${p}% are ${f(`${p} \\times ${one} = ${n}`)}.`,
  );
}

function pctTurned(rng) {
  const [whole, k] = rng.pick([
    [25, 4],
    [50, 2],
  ]);
  const n = rng.int(3, 24);
  const p = n * k;
  if (p === whole || p === 100) return pctTurned(rng);
  return signedIs(
    `How much is ${p}% of ${whole}?`,
    n,
    [2 * n, p, n + 1, n + 5],
    `Turn it around: ${whole}% of ${p} is ${k === 4 ? 'a quarter' : 'half'} of ${p}.`,
  );
}

function pctTip(rng) {
  const [euros, p] = [2 * rng.int(8, 45), rng.pick([5, 10, 15, 20])];
  const n = euros * (100 + p);
  const ask = `A meal costs ${euros} euros, and you add a tip of ${p}%. How many euros do you pay altogether?`;
  return decimalIs(
    ask,
    n,
    2,
    [
      [euros * p, 2],
      [euros * 100 + p * 100, 2],
      [euros * (100 - p), 2],
      [n + 100, 2],
    ],
    `The tip is ${f(decimal(euros * p, 2))} euros.`,
  );
}

function pctSmall(rng) {
  const [p, hundreds] = [rng.int(1, 9), rng.int(2, 20)];
  const [whole, n] = [100 * hundreds, p * hundreds];
  return signedIs(
    `${p}% of the ${whole} students of a school are ill today. How many are that?`,
    n,
    [10 * n, div(whole, p), n + hundreds, whole - n],
    `1% is ${hundreds}, and ${p}% are ${p} times as many.`,
  );
}

function pctWhich(rng) {
  const whole = rng.pick([20, 25, 40, 50, 60, 80, 200, 300]);
  const p = 5 * rng.int(1, 19);
  if ((p * whole) % 100) return pctWhich(rng);
  const got = (p * whole) / 100;
  return percentIs(
    `You got ${got} of ${whole} points. How many percent is that?`,
    p,
    [got, 100 - p, p + 5, whole - got],
    `Divide the part by the whole: ${f(`${got} \\div ${whole} = ${decimal(p, 2)}`)}.`,
  );
}

function pctGroup(rng) {
  const whole = rng.pick([20, 25, 40, 50]);
  const a = rng.int(2, whole - 2);
  if ((a * 100) % whole || 2 * a === whole) return pctGroup(rng);
  const p = (a * 100) / whole;
  const why = `The whole is ${f(`${a} + ${whole - a} = ${whole}`)} marbles. ${f(`${a} \\div ${whole} = ${decimal(p, 2)}`)}.`;
  return percentIs(`There are ${a} red and ${whole - a} blue marbles in a bag. What percentage is red?`, p, [100 - p, a, p + 4, p + 10], why);
}

function pctWhole(rng) {
  const [p, one] = [rng.pick([2, 3, 4, 5, 15, 20, 30, 40, 60, 75, 80, 120]), rng.int(1, 9)];
  const got = p * one;
  return signedIs(
    `${p}% of a number is ${got}. What's the number?`,
    100 * one,
    [10 * one, got + p, 100 * one + 100, got * 10],
    `1% is ${f(`${got} \\div ${p} = ${one}`)}, and the whole is 100%.`,
  );
}

function pctBefore(rng) {
  const [p, k] = [rng.pick([10, 20, 25, 30, 40, 50, 60, 75]), rng.int(1, 12)];
  const old = 20 * k;
  if ((old * p) % 100) return pctBefore(rng);
  const now = (old * (100 - p)) / 100;
  const why = `${now} euros are what's left: ${100 - p}% of the old price. ${f(`${now} \\div ${decimal(100 - p, 2)} = ${old}`)}.`;
  return signedIs(
    `After ${p}% off, a jacket costs ${now} euros. How many euros did it cost before?`,
    old,
    [now + div(now * p, 100), now + p, old + 10, old - 5],
    why,
  );
}

/** A percentage as a decimal, also below zero. */
const dot = (p) => `${p < 0 ? '-' : ''}${decimal(abs(p), 2)}`;

function pctChange(rng) {
  const [old, p] = [20 * rng.int(1, 20), 5 * rng.int(-15, 20)];
  if (!p || (abs(p) === 5 && old % 40)) return pctChange(rng);
  const change = (old * p) / 100;
  const why = `The change is ${f(String(change))}. Compare it with the old number: ${f(`${change} \\div ${old} = ${dot(p)}`)}.`;
  return percentIs(`How many percent is the change from ${old} to ${old + change}? Write a minus if it gets less.`, p, [-p, change, p + 5, p - 10], why);
}

function pctMore(rng) {
  const [n, p, up] = [20 * rng.int(2, 30), 5 * rng.int(1, 12), rng.int(0, 1)];
  const change = (n * p) / 100;
  const [right, turned, near, left, word] = up ? [n + change, n - change, n + p, 100 + p, 'more'] : [n - change, n + change, abs(n - p), 100 - p, 'less'];
  return signedIs(
    `What's ${p}% ${word} than ${n}?`,
    right,
    [turned, near, change, right + 10],
    `${p}% ${word} leaves ${left}%, so multiply by ${f(decimal(left, 2))}.`,
  );
}

function pctFactor(rng) {
  const [p, up] = [rng.pick([rng.int(1, 9), 5 * rng.int(2, 18)]), rng.int(0, 1)];
  const n = up ? 100 + p : 100 - p;
  const ask = `A price goes ${up ? 'up' : 'down'} by ${p}%. Which number do you multiply it by, to get the new price?`;
  return decimalIs(ask, n, 2, [[p, 2], [200 - n, 2], up ? [100 + 10 * p, 2] : [p, 1], [100 + p, 1]], `The old price is 100%, and the new one is ${n}%.`);
}

function pctRow(rng) {
  const [n, p, q] = [100 * rng.int(1, 9), 10 * rng.int(1, 5), 10 * rng.int(1, 5)];
  const middle = (n * (100 + p)) / 100;
  const right = (middle * (100 - q)) / 100;
  const why = `First ${f(`${n} \\times ${decimal(100 + p, 2)} = ${middle}`)}, then ${f(`${middle} \\times ${decimal(100 - q, 2)} = ${right}`)}.`;
  const ask = `A price of ${n} euros goes up by ${p}%, and then down by ${q}%. How many euros is it now?`;
  return signedIs(ask, right, [(n * (100 + p - q)) / 100, middle, (n * (100 - q)) / 100, right + 10], why);
}

function pctTogether(rng) {
  const change = () => 10 * rng.int(1, 6) * rng.pick([1, -1]);
  const [p, q] = [change(), change()];
  const left = ((100 + p) * (100 + q)) / 100;
  if (left === 100) return pctTogether(rng);
  const way = (v) => `${v > 0 ? 'up' : 'down'} by ${abs(v)}%`;
  const ask = `A price goes ${way(p)}, and then ${way(q)}. How many percent is that altogether? Write a minus if it's less than before.`;
  const why = `${f(`${decimal(100 + p, 2)} \\times ${decimal(100 + q, 2)} = ${decimal(left, 2)}`)}, so it's ${left}% of the old price.`;
  return percentIs(ask, left - 100, [p + q, 100 - left, left, left - 90], why);
}

function pctUndo(rng) {
  const [[p, back], euros] = [rng.pick(UNDO), 100 * rng.int(1, 9)];
  const now = (euros * (100 + p)) / 100;
  const [way, home] = p > 0 ? ['up', 'down'] : ['down', 'up'];
  const [size, right] = [abs(p), abs(back)];
  const ask = `A price goes ${way} by ${size}%, from ${euros} to ${now} euros. By how many percent does it have to go ${home}, to be back where it was?`;
  return percentIs(
    ask,
    right,
    [size, right + 10, size < 100 ? 100 - size : 100, right * 2],
    `Now ${now} euros are the 100%, and the change is ${abs(euros - now)} euros.`,
  );
}

function pctYear(rng) {
  const [hundreds, p] = [rng.int(2, 40), rng.int(1, 6)];
  const [euros, n] = [100 * hundreds, hundreds * p];
  const ask = `You save ${euros} euros at ${p}% interest a year. How many euros of interest do you get after one year?`;
  return signedIs(ask, n, [10 * n, euros + n, n + hundreds, 12 * n], `1% is ${hundreds} euros.`);
}

function pctSecond(rng) {
  const [euros, p] = [400 * rng.int(1, 10), rng.pick([5, 10, 20])];
  const one = (euros * (100 + p)) / 100;
  const n = (one * (100 + p)) / 100;
  const ask = `You save ${euros} euros at ${p}% a year, with interest on the interest. How many euros do you have after 2 years?`;
  return signedIs(
    ask,
    n,
    [euros + 2 * (one - euros), one, n + 10, euros + n],
    `After one year, it's ${one} euros. The second year brings ${p}% of that: ${n - one} euros.`,
  );
}

function pctRate(rng) {
  const [hundreds, p] = [rng.int(2, 30), rng.int(1, 8)];
  const [euros, n] = [100 * hundreds, hundreds * p];
  return percentIs(
    `After one year, you get ${n} euros of interest for ${euros} euros. How many percent is that?`,
    p,
    [n, 10 * p, p + 1, p + 2],
    f(`${n} \\div ${euros} = ${decimal(p, 2)}`),
  );
}

function pctPoints(rng) {
  const [a, more] = [10 * rng.int(1, 5), rng.int(1, 5)];
  const b = a + 2 * more;
  const ask = `A party had ${a}% of the votes, and now it has ${b}%. How many percentage points more is that?`;
  return signedIs(ask, 2 * more, [(200 * more) % a ? 2 * more + 3 : (200 * more) / a, a + b, b, more], 'For percentage points, just subtract.');
}

function pctRare(rng) {
  const [n, many] = [noZeroEnd(rng, 1, 60), rng.pick([1000, 10000])];
  const right = decimal(n, many === 1000 ? 1 : 2);
  const show = (text) => f(`${text}\\%`);
  return {
    prompt: `${n} in ${many} people have a rare blood type. How many percent is that?`,
    right: show(right),
    accept: [`${right}%`, right],
    match: 'math',
    wrong: without(
      [0, 1, 2, 3].map((k) => show(decimal(n, k))),
      show(right),
    ),
    more: [],
    why: `1% of ${many} is ${many / 100}, so divide ${n} by ${many / 100}.`,
  };
}

const NABLA = '\\nabla f';
const SURFACES = ['bowl', 'dome', 'saddle', 'plane', 'trough'];

/** `3x^2y - y` from [3, 2, 1] and [-1, 0, 1]: a number and the power of each letter. */
function ofLetters(letters, terms) {
  let out = '';
  for (const [k, ...powers] of terms) {
    if (!k) continue;
    const name = powers.map((n, i) => (n ? (n === 1 ? letters[i] : `${letters[i]}^${n}`) : '')).join('');
    const start = out ? (k < 0 ? ' - ' : ' + ') : k < 0 ? '-' : '';
    out += start + (abs(k) === 1 && name ? '' : abs(k)) + name;
  }
  return out || '0';
}
const ofTwo = (...terms) => ofLetters('xy', terms);
const ofThree = (...terms) => ofLetters('xyz', terms);
const ruleOfTwo = (...terms) => f(`f(x, y) = ${ofTwo(...terms)}`);

/** A question whose answer is a formula, with the formulas of the question in the sentence. */
const formulaIs = (ask, right, wrong, why, accept = right) => ({
  prompt: ask,
  right: f(right),
  accept: [accept],
  match: 'math',
  wrong: without(wrong, right).map(f),
  why,
});

const signedDecimal = (tenths) => (tenths < 0 ? '-' : '') + decimal(abs(tenths), 1);

/** A question with tenths as its answer, also below zero. */
const tenthsIs = (ask, n, wrong, why) => ({
  prompt: ask,
  right: f(signedDecimal(n)),
  accept: [signedDecimal(n)],
  match: 'math',
  wrong: without(wrong, n).map((w) => f(signedDecimal(w))),
  more: [1, -1, 2, -2, 5].map((k) => f(signedDecimal(n + k))),
  why,
});

/** A question with a fraction as its answer. */
function partIs(ask, n, d, wrong, why) {
  const right = frac(n, d);
  const others = wrong.filter((w) => w[1]).map((w) => frac(...w));
  return {
    prompt: ask,
    right: f(right),
    accept: [slash(n, d)],
    match: 'math',
    form: 'simplest',
    wrong: without(others, right).map(f),
    more: [1, -1, 2, -2].map((k) => f(frac(n + k * d, d))),
    why,
  };
}
const withoutPoint = (points, right) => {
  const seen = new Set([String(right)]);
  return points.map((p) => p.map((v) => v + 0)).filter((p) => !seen.has(String(p)) && seen.add(String(p)));
};
/** Whole numbers that aren't 0, one for each limit. */
const nonzeros = (rng, ...limits) => limits.map((n) => nonzero(rng, -n, n));
const eitherSign = (rng, ...values) => values.map((v) => v * rng.pick([1, -1]));

function srfValue(rng) {
  const [a, b, c, p, q] = nonzeros(rng, 3, 4, 6, 3, 4);
  const right = a * p * p + b * p * q + c * q;
  const wrong = [a * q * q + b * p * q + c * p, -a * p * p + b * p * q + c * q, a * p * p - b * p * q + c * q, a * p * p + c * q];
  const why = `Put ${f(p)} in for ${f('x')} and ${f(q)} for ${f('y')}: ${f(`${a * p * p}${tailTerm(b * p * q, '')}${tailTerm(c * q, '')} = ${right}`)}.`;
  return signedIs(`${ruleOfTwo([a, 2, 0], [b, 1, 1], [c, 0, 1])}. What's ${f(`f(${p}, ${q})`)}?`, right, wrong, why);
}

function srfMiddle(rng) {
  const [p, q, c] = nonzeros(rng, 6, 6, 9);
  const down = rng.int(0, 1);
  if (p === q) return srfMiddle(rng);
  const squares = `(x${tailTerm(-p, '')})^2 ${down ? '-' : '+'} (y${tailTerm(-q, '')})^2`;
  const tex = down ? `z = ${c} - ${squares}` : `z = ${squares}${tailTerm(c, '')}`;
  const wrong = withoutPoint([[-p, -q], [q, p], [p, -q], [-p, q]], [p, q]); // prettier-ignore
  const ask = `Above which point does ${f(tex)} have its ${down ? 'highest' : 'lowest'} point?`;
  return point(ask, [p, q], wrong, `There, both squares are 0. The height is ${c}.`);
}

function srfCut(rng) {
  const [a, b, c, p] = nonzeros(rng, 4, 4, 4, 3);
  const last = a * p * p;
  const curve = (k, end) => `z = ${ofTwo([c, 0, 2], [k, 0, 1], [end, 0, 0])}`;
  const wrong = [curve(-b * p, last), curve(b * p, -last), curve(b, p !== 1 ? last : 0), curve(0, last)];
  const ask = `You cut ${f(`z = ${ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2])}`)} at ${f(`x = ${p}`)}. Which curve do you see?`;
  return formulaIs(ask, curve(b * p, last), wrong, `Put ${f(p)} in for ${f('x')}. Only ${f('y')} and ${f('z')} are left.`);
}

function srfRing(rng) {
  const [top, r, up] = [rng.int(2, 40), rng.int(2, 9), rng.int(0, 1)];
  const height = up ? top + r * r : top - r * r;
  const rule = up ? `x^2 + y^2 + ${top}` : `${top} - x^2 - y^2`;
  const ask = `The level curve of ${f(`z = ${rule}`)} at the height ${f(height)} is a circle. What's its radius?`;
  return length(ask, r, without([r * r, 2 * r, abs(height), top], r), `${f(`x^2 + y^2 = ${r * r}`)}, and that's the square of the radius.`);
}

function srfShape(rng) {
  const [kind, a, b, c] = [rng.pick(SURFACES), rng.int(1, 5), rng.int(1, 5), rng.int(-9, 9)];
  const [s, xFirst] = [rng.pick([1, -1]), rng.int(0, 1)];
  // prettier-ignore
  const [terms, why] = {
    bowl: [[[a, 2, 0], [b, 0, 2]], 'It opens up along both axes.'],
    dome: [[[-a, 2, 0], [-b, 0, 2]], 'It opens down along both axes.'],
    saddle: [[[s * a, 2, 0], [-s * b, 0, 2]], 'It opens up along one axis, and down along the other one.'],
    plane: [[[s * a, 1, 0], [b, 0, 1]], 'There are no powers and no products of the letters.'],
    trough: [[xFirst ? [a, 2, 0] : [a, 0, 2]], `${f(xFirst ? 'y' : 'x')} is missing, so the same parabola runs along that axis.`],
  }[kind];
  const prompt = `What does the surface ${f(`z = ${ofTwo(...terms, [c, 0, 0])}`)} look like?`;
  return { prompt, right: `A ${kind}`, wrong: SURFACES.filter((k) => k !== kind).map((k) => `A ${k}`), why };
}

function srfPath(rng) {
  const [a, b, m] = nonzeros(rng, 5, 5, 3);
  if (a === b) return srfPath(rng);
  const [line, bottom, top] = [`y = ${lead(m)}x`, 1 + m * m, a + b * m * m];
  const ask = `You walk to the origin along the line ${f(line)}. Which value does ${f(tall(ofTwo([a, 2, 0], [b, 0, 2]), 'x^2 + y^2'))} go to?`;
  const wrong = [[a, 1], [b, 1], [a + b * m, 1 + m], [a + b, 2], [a - b * m * m, bottom]]; // prettier-ignore
  const left = f(tall(`${a}${tailTerm(b * m * m, '')}`, bottom));
  return partIs(
    ask,
    top,
    bottom,
    wrong,
    `Put in ${f(line)}, and cancel ${f('x^2')}: ${left}. Another line gives another number, so there's no limit at the origin.`,
  );
}

function srfPartial(rng) {
  const [a, b, c] = nonzeros(rng, 6, 9, 9);
  const [n, m, k, byX] = [rng.int(2, 4), rng.int(2, 4), rng.int(2, 4), rng.int(0, 1)];
  const [rule, moved] = [[a, n, m], byX ? [a * n, n - 1, m] : [a * m, n, m - 1]];
  const [first, last] = [[b, k, 0], [c, 0, k]]; // prettier-ignore
  const [ofFirst, ofLast] = [[b * k, k - 1, 0], [c * k, 0, k - 1]]; // prettier-ignore
  const [ofX, ofY] = [ofTwo([a * n, n - 1, m], ofFirst), ofTwo([a * m, n, m - 1], ofLast)];
  const [right, other, still] = byX ? [ofX, ofY, last] : [ofY, ofX, first];
  const allIn = byX ? ofTwo(moved, ofFirst, last) : ofTwo(moved, first, ofLast);
  const both = ofTwo([a * n * m, n - 1, m - 1], byX ? ofFirst : ofLast);
  const why = `${f(byX ? 'y' : 'x')} stands still, like a number. ${f(ofTwo(still))} doesn't change, so it disappears.`;
  return formulaIs(`${ruleOfTwo(rule, first, last)}. What's ${f(byX ? 'f_x' : 'f_y')}?`, right, [other, allIn, both], why);
}

function srfSlope(rng) {
  const [a, b, c, p, q] = nonzeros(rng, 4, 5, 4, 3, 3);
  const byX = rng.int(0, 1);
  const [ofX, ofY] = [2 * a * p + b * q, b * p + 2 * c * q];
  const [right, other] = byX ? [ofX, ofY] : [ofY, ofX];
  const [name, rule] = byX ? ['f_x', ofTwo([2 * a, 1, 0], [b, 0, 1])] : ['f_y', ofTwo([b, 1, 0], [2 * c, 0, 1])];
  const ask = `${ruleOfTwo([a, 2, 0], [b, 1, 1], [c, 0, 2])}. What's ${f(`${name}(${p}, ${q})`)}?`;
  return signedIs(ask, right, [other, a * p * p + b * p * q + c * q * q, 0 - right, ofX + ofY], `${f(`${name} = ${rule}`)}. Then put in the point.`);
}

function srfCompass(rng) {
  const [a, b, p, q] = nonzeros(rng, 5, 5, 4, 4);
  const [top, way] = [10 * rng.int(20, 90), rng.pick(['east', 'west', 'north', 'south'])];
  const [flat, sign] = [way === 'east' || way === 'west', way === 'east' || way === 'north' ? 1 : -1];
  const [along, across] = flat ? [2 * a * p, 2 * b * q] : [2 * b * q, 2 * a * p];
  const right = sign * along;
  const ask =
    `The height of a hill in meters is ${f(`h = ${ofTwo([top, 0, 0], [a, 2, 0], [b, 0, 2])}`)}. ${f('x')} points to the east and ${f('y')} to the north, both in kilometers. ` +
    `How many meters per kilometer does it go up toward the ${way} at ${f(`(${p}, ${q})`)}? (Down is negative.)`;
  const why = `${f(`${flat ? 'h_x' : 'h_y'} = ${along}`)} there${sign < 0 ? `, and toward the ${way} it's the opposite.` : '.'}`;
  return signedIs(ask, right, [-right, across, sign * across, right / 2], why);
}

function srfGrowth(rng) {
  const [a, b] = nonzeros(rng, 6, 6);
  const [k, byX] = [rng.int(2, 6), rng.int(0, 1)];
  if (a === b || a === 1 || b === 1) return srfGrowth(rng);
  const up = ofTwo([a, 1, 0], [b, 0, 1]);
  const power = `e^{${up}}`;
  const [d, other] = byX ? [a, b] : [b, a];
  const wrong = [`${k * other}${power}`, `${k}${power}`, `${k * d}e^{${ofTwo([d, byX, 1 - byX])}}`, `${-k * d}${power}`];
  const ask = `${f(`f(x, y) = ${k}${power}`)}. What's ${f(`f_${byX ? 'x' : 'y'}`)}?`;
  return formulaIs(ask, `${k * d}${power}`, wrong, `The chain rule: the power stays, and the inside gives the factor ${f(d)}.`, `${k * d}e^(${up})`);
}

function srfWave(rng) {
  const [a, b, cosine, byX] = [rng.int(2, 9), nonzero(rng, -9, 9), rng.int(0, 1), rng.int(0, 1)];
  if (abs(b) === 1 || abs(b) === a) return srfWave(rng);
  const inside = ofTwo([a, 1, 0], [b, 0, 1]);
  const [d, other] = byX ? [a, b] : [b, a];
  const [name, slope, k] = cosine ? ['cos', 'sin', -1] : ['sin', 'cos', 1];
  const show = (size, wave) => `${lead(size)}\\${wave}(${inside})`;
  const wrong = [show(-k * d, slope), show(k * other, slope), show(k, slope), show(d, name)];
  const why = `The outside gives ${f(show(k, slope))}, and the inside gives the factor ${f(d)}.`;
  return formulaIs(`${f(`f(x, y) = ${show(1, name)}`)}. What's ${f(`f_${byX ? 'x' : 'y'}`)}?`, show(k * d, slope), wrong, why, `${k * d}${slope}(${inside})`);
}

function srfMixed(rng) {
  const [a, n, m] = [nonzero(rng, -5, 5), rng.int(2, 5), rng.int(2, 5)];
  const [b, c] = nonzeros(rng, 9, 9);
  const mixed = [a * n * m, n - 1, m - 1];
  const wrong = [ofTwo(mixed, [b * n, n - 1, 0]), ofTwo([a * n * (n - 1), n - 2, m]), ofTwo([a * m * (m - 1), n, m - 2]), ofTwo([a * n * m, n, m])];
  const why = `${f(`f_x = ${ofTwo([a * n, n - 1, m], [b * n, n - 1, 0])}`)}. Now ${f('x')} stands still, and ${f('y')} moves.`;
  return formulaIs(`${ruleOfTwo([a, n, m], [b, n, 0], [c, 0, m])}. What's ${f('f_{xy}')}?`, ofTwo(mixed), wrong, why);
}

function srfSecond(rng) {
  const [a, n, m, b, byX] = [nonzero(rng, -5, 5), rng.int(3, 5), rng.int(3, 5), nonzero(rng, -9, 9), rng.int(0, 1)];
  const [ofX, ofY] = [[a * n * (n - 1), n - 2, m], [a * m * (m - 1), n, m - 2]]; // prettier-ignore
  const [right, other] = byX ? [ofX, ofY] : [ofY, ofX];
  const first = byX ? ofTwo([a * n, n - 1, m], [b, 0, 1]) : ofTwo([a * m, n, m - 1], [b, 1, 0]);
  const letter = byX ? 'x' : 'y';
  const wrong = [ofTwo(other), ofTwo([a * n * m, n - 1, m - 1], [b, 0, 0]), first, ofTwo(right, [b, 0, 0])];
  const why = `${f(`f_${letter} = ${first}`)}. Take the derivative for ${f(letter)} once more.`;
  return formulaIs(`${ruleOfTwo([a, n, m], [b, 1, 1])}. What's ${f(`f_{${letter}${letter}}`)}?`, ofTwo(right), wrong, why);
}

function srfFits(rng) {
  const [c, n, m] = [nonzero(rng, -6, 6), rng.int(2, 5), rng.int(2, 5)];
  if (n === m) return srfFits(rng);
  const k = c * m;
  const ask = `A function has the slopes ${f(`f_x = ${ofTwo([c * n, n - 1, m])}`)} and ${f(`f_y = k${ofTwo([1, n, m - 1])}`)}. Which number is ${f('k')}?`;
  const why = `Both orders have to give the same: ${f(`f_{xy} = ${ofTwo([c * n * m, n - 1, m - 1])}`)} and ${f(`f_{yx} = ${n}k${ofTwo([1, n - 1, m - 1])}`)}.`;
  return signedIs(ask, k, [c * n, c * n * m, c, -k], why);
}

function srfTouch(rng) {
  const [a, b, p, q] = nonzeros(rng, 3, 3, 3, 3);
  const [h, u, v] = [a * p * p + b * q * q, 2 * a * p, 2 * b * q];
  const plane = (r, s, t) => `z = ${ofTwo([r, 1, 0], [s, 0, 1], [t, 0, 0])}`;
  const steps = tailTerm(u, `(x${tailTerm(-p, '')})`) + tailTerm(v, `(y${tailTerm(-q, '')})`);
  const wrong = [plane(u, v, h), plane(-u, -v, h), plane(a * p, b * q, 0), plane(u, v, 0), plane(-u, v, -h)];
  const ask = `Which plane touches ${f(`z = ${ofTwo([a, 2, 0], [b, 0, 2])}`)} above ${f(`(${p}, ${q})`)}?`;
  return formulaIs(ask, plane(u, v, -h), wrong, `The height is ${h}, and the slopes are ${u} and ${v}: ${f(`z = ${h}${steps}`)}.`);
}

const heightAndSlopes = (p, q, h, u, v) => f(said(`f(${p}, ${q}) = ${h}`, `f_x(${p}, ${q}) = ${u}`, `f_y(${p}, ${q}) = ${v}`));

function srfPlane(rng) {
  const [p, q, h] = [rng.int(-4, 4), rng.int(-4, 4), rng.int(-9, 20)];
  const [u, v, i, j] = nonzeros(rng, 5, 5, 3, 3);
  const [us, vs, is, js] = [u, v, i, j].map(inBrackets);
  const ask = `You know ${heightAndSlopes(p, q, h, u, v)}. How high is the tangent plane above ${f(`(${p + i}, ${q + j})`)}?`;
  const wrong = [h + u * j + v * i, h - u * i - v * j, h + u + v, h + u * (p + i) + v * (q + j)];
  return signedIs(ask, h + u * i + v * j, wrong, `Go ${i} in ${f('x')} and ${j} in ${f('y')}: ${f(`${h} + ${us} ${DOT} ${is} + ${vs} ${DOT} ${js}`)}.`);
}

function srfNearby(rng) {
  const [p, q, h] = [rng.int(1, 9), rng.int(1, 9), rng.int(5, 40)];
  const [u, v, i, j] = nonzeros(rng, 5, 5, 3, 3);
  const change = u * i + v * j;
  if (!change) return srfNearby(rng);
  const step = (n) => (n > 0 ? signedDecimal(n) : `(${signedDecimal(n)})`);
  const ask = `You know ${heightAndSlopes(p, q, h, u, v)}. About how large is ${f(`f(${signedDecimal(10 * p + i)}, ${signedDecimal(10 * q + j)})`)}?`;
  const wrong = [10 * h - change, 10 * (h + change), 10 * h + u * j + v * i, 10 * h + u + v];
  const why = `The change is about ${f(`${inBrackets(u)} ${DOT} ${step(i)} + ${inBrackets(v)} ${DOT} ${step(j)} = ${signedDecimal(change)}`)}.`;
  return tenthsIs(ask, 10 * h + change, wrong, why);
}

function srfError(rng) {
  const [a, b, i, j] = [rng.int(4, 30), rng.int(4, 30), rng.int(1, 5), rng.int(1, 5)];
  if (a === b) return srfError(rng);
  const right = b * i + a * j;
  const [first, second] = [decimal(i, 1), decimal(j, 1)];
  const ask =
    `A rectangle is ${a} cm long and ${b} cm wide. The length can be off by ${first} cm, and the width by ${second} cm. ` +
    `By about how many cm² can the area be off, at worst?`;
  return tenthsIs(
    ask,
    right,
    [a * i + b * j, i + j, b * i, a * j, 2 * right],
    `Slope times error, for both sides: ${f(`${b} ${DOT} ${first} + ${a} ${DOT} ${second}`)}.`,
  );
}

function srfPercent(rng) {
  const [n, m, i, j] = [rng.int(1, 4), rng.int(1, 3), rng.int(1, 5), rng.int(1, 5)];
  if (n === 1 && m === 1) return srfPercent(rng);
  const ask = `${f(`f = ${ofTwo([1, n, m])}`)}. ${f('x')} can be off by ${i}%, and ${f('y')} by ${j}%. By about how many percent can ${f('f')} be off, at worst?`;
  const why = `In a product, the errors in percent add up, and each one counts as often as its letter: ${f(`${n} ${DOT} ${i} + ${m} ${DOT} ${j}`)}.`;
  return signedIs(ask, n * i + m * j, [i + j, m * i + n * j, i * j, n * i, (n + m) * (i + j)], why);
}

function srfNormal(rng) {
  const [a, b, c, p, q] = nonzeros(rng, 3, 4, 3, 3, 3);
  const [u, v, h] = [2 * a * p + b * q, b * p + 2 * c * q, a * p * p + b * p * q + c * q * q];
  const right = [u, v, -1];
  const wrong = withoutPoint([[p, q, -1], [v, u, -1], [u, v, h], [-u, -v, -1]], right); // prettier-ignore
  const ask = `An arrow is perpendicular to the surface ${f(`z = ${ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2])}`)} above ${f(`(${p}, ${q})`)}, and its last number is ${f(-1)}. Which arrow is it?`;
  return vector(ask, right, wrong, 'Its first two numbers are the slopes in both directions.');
}

function srfArrow(rng) {
  const [a, b, c, p, q] = nonzeros(rng, 4, 4, 4, 3, 3);
  const down = rng.int(0, 1);
  const [u, v] = [2 * a * p + b * q, b * p + 2 * c * q];
  if (!u && !v) return srfArrow(rng);
  const rule = ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2]);
  const why = f(`${NABLA} = (${ofTwo([2 * a, 1, 0], [b, 0, 1])}, ${ofTwo([b, 1, 0], [2 * c, 0, 1])})`);
  if (down) {
    const right = [0 - u, 0 - v];
    const ask = `The height of the ground is ${f(rule)}. At ${f(`(${p}, ${q})`)}, a ball starts to roll the steepest way down. Which arrow is that, as long as the gradient?`;
    return point(ask, right, withoutPoint([[u, v], [-v, -u], [-p, -q], [-u, v]], right), `${why}. The ball rolls against it.`); // prettier-ignore
  }
  const wrong = withoutPoint([[v, u], [-u, -v], [2 * a * p, 2 * c * q], [u, -v]], [u, v]); // prettier-ignore
  return point(`${f(`f(x, y) = ${rule}`)}. What's the gradient at ${f(`(${p}, ${q})`)}?`, [u, v], wrong, `${why}. Then put in the point.`);
}

function srfThree(rng) {
  const [a, b, p, q, r] = nonzeros(rng, 4, 4, 3, 3, 3);
  const right = [a * q, a * p + 2 * b * q * r, b * q * q];
  const slopes = [ofTwo([a, 0, 1]), ofThree([a, 1, 0, 0], [2 * b, 0, 1, 1]), ofTwo([b, 0, 2])].join(', ');
  // prettier-ignore
  const wrong = [[a * p, a * q + 2 * b * q * r, b * q * q], [a * q, a * p, b * q * q], [a * q, 2 * b * q * r, b * q * q], right.map((t) => -t)];
  const ask = `${f(`f(x, y, z) = ${ofThree([a, 1, 1, 0], [b, 0, 2, 1])}`)}. What's the gradient at ${f(`(${p}, ${q}, ${r})`)}?`;
  return vector(ask, right, withoutPoint(wrong, right), `${f(`${NABLA} = (${slopes})`)}. Then put in the point.`);
}

function srfSteepest(rng) {
  const [s, t, c] = triple(rng, 60);
  const [u, v] = eitherSign(rng, s, t);
  const ask = `At a point, the slopes are ${f(`f_x = ${u}`)} and ${f(`f_y = ${v}`)}. How large is the steepest slope there, in any direction?`;
  const wrong = without([s + t, Math.max(s, t), abs(u + v), c * c], c);
  return length(ask, c, wrong, `The length of the gradient: ${f(`${ROOT}{${u * u} + ${v * v}} = ${c}`)}.`);
}

function srfToward(rng) {
  const [u, v] = nonzeros(rng, 9, 9);
  const [s, t, c] = triple(rng, 13);
  const [a, b] = eitherSign(rng, s, t);
  const [us, vs, as, bs] = [u, v, a, b].map(inBrackets);
  const top = u * a + v * b;
  const wrong = [[top, 1], [u * b + v * a, c], [u * a - v * b, c], [top, c * c]]; // prettier-ignore
  const ask = `The gradient at a point is ${f(`(${u}, ${v})`)}. How steep is it there in the direction ${f(`(${a}, ${b})`)}?`;
  return partIs(ask, top, c, wrong, `The direction is ${c} long, so divide by it: ${f(tall(`${us} ${DOT} ${as} + ${vs} ${DOT} ${bs}`, c))}.`);
}

function srfClimb(rng) {
  const [a, b, p, q] = nonzeros(rng, 3, 3, 3, 3);
  const [s, t, c] = triple(rng, 5);
  const [d, e] = eitherSign(rng, s, t);
  const [u, v] = [2 * a * p, 2 * b * q];
  const top = u * d + v * e;
  const wrong = [[top, 1], [a * p * p + b * q * q, 1], [p * d + q * e, c], [u * e + v * d, c], [-top, c]]; // prettier-ignore
  const ask = `${ruleOfTwo([a, 2, 0], [b, 0, 2])}. How steep is it at ${f(`(${p}, ${q})`)} in the direction ${f(`(${d}, ${e})`)}?`;
  return partIs(ask, top, c, wrong, `The gradient is ${f(`(${u}, ${v})`)}, and the direction is ${c} long: ${f(tall(`${u * d}${tailTerm(v * e, '')}`, c))}.`);
}

function srfAngle(rng) {
  const [half, angle] = [rng.int(1, 20), rng.pick([60, 90, 120, 180])];
  const size = 2 * half;
  const right = { 60: half, 90: 0, 120: -half, 180: -size }[angle];
  const ask = `The gradient is ${size} long. How steep is it in a direction that's ${angle}° away from the gradient?`;
  return signedIs(ask, right, [size, half, -half, 0, -size], f(`${size} ${DOT} \\cos ${angle}^\\circ`));
}

function srfFlat(rng) {
  const [a, b, p, q] = nonzeros(rng, 4, 4, 6, 6);
  const c = rng.int(-9, 9);
  if (p === q) return srfFlat(rng);
  const rule = ofTwo([a, 2, 0], [b, 0, 2], [-2 * a * p, 1, 0], [-2 * b * q, 0, 1], [c, 0, 0]);
  const why = `${f(`${ofTwo([2 * a, 1, 0], [-2 * a * p, 0, 0])} = 0`)} and ${f(`${ofTwo([2 * b, 0, 1], [-2 * b * q, 0, 0])} = 0`)}`;
  const wrong = withoutPoint([[-p, -q], [q, p], [2 * p, 2 * q], [0, 0]], [p, q]); // prettier-ignore
  return point(`At which point is the gradient of ${f(rule)} zero?`, [p, q], wrong, why);
}

function srfLevel(rng) {
  const [u, v, k] = nonzeros(rng, 7, 7, 3);
  const [a, b] = lowest(u, v);
  if (abs(u) === abs(v)) return srfLevel(rng);
  const [first, right] = [b * k, -a * k];
  const ask = `The gradient at a point is ${f(`(${u}, ${v})`)}. In the direction ${f(`(${first}, n)`)}, it stays level. Which number is ${f('n')}?`;
  return signedIs(ask, right, [-right, u, v, first, -first], `The dot product has to be 0: ${f(`${u * first}${tailTerm(v, 'n')} = 0`)}.`);
}

function srfTangent(rng) {
  const a = rng.int(1, 4);
  const [b, p, q] = nonzeros(rng, 4, 4, 4);
  const c = a * p * p + b * q * q;
  if (!c) return srfTangent(rng);
  const line = (u, v, w) => `${ofTwo([u, 1, 0], [v, 0, 1])} = ${w}`;
  const wrong = [line(a * p, b * q, 2 * c), line(b * q, a * p, c), line(a * p, -b * q, c), line(a * p, b * q, -c)];
  const ask = `Which line touches ${f(`${ofTwo([a, 2, 0], [b, 0, 2])} = ${c}`)} at ${f(`(${p}, ${q})`)}?`;
  return formulaIs(ask, line(a * p, b * q, c), wrong, `The gradient ${f(`(${2 * a * p}, ${2 * b * q})`)} is perpendicular to it, and half of it is enough.`);
}

function srfBall(rng) {
  const [p, q, r] = nonzeros(rng, 5, 5, 5);
  const s = p * p + q * q + r * r;
  const plane = (u, v, w, k) => `${ofThree([u, 1, 0, 0], [v, 0, 1, 0], [w, 0, 0, 1])} = ${k}`;
  const same = p === q && q === r;
  const wrong = [plane(p, q, r, 2 * s), plane(p, q, -r, s), plane(p, q, r, -s), plane(1, 1, 1, same ? 0 : p + q + r)];
  const ask = `Which plane touches the sphere ${f(`x^2 + y^2 + z^2 = ${s}`)} at ${f(`(${p}, ${q}, ${r})`)}?`;
  return formulaIs(ask, plane(p, q, r, s), wrong, 'The radius is perpendicular to it, so the numbers of the point go in front of the letters.');
}

function srfWalk(rng) {
  const [u, v, i, j] = nonzeros(rng, 7, 7, 7, 7);
  const [us, vs, is, js] = [u, v, i, j].map(inBrackets);
  const given = f(said(`f_x = ${u}`, `f_y = ${v}`, `x'(t) = ${i}`, `y'(t) = ${j}`));
  const why = `Multiply along each way, and add: ${f(`${us} ${DOT} ${is} + ${vs} ${DOT} ${js}`)}.`;
  return signedIs(
    `At one moment, ${given}. How fast does ${f('f')} change with ${f('t')}?`,
    u * i + v * j,
    [u * j + v * i, u * i - v * j, u + v + i + j, (u + v) * (i + j)],
    why,
  );
}

function srfTime(rng) {
  const [a, b] = nonzeros(rng, 4, 4);
  const [c, d] = [rng.int(2, 4), rng.int(1, 3)];
  const [first, last] = [2 * a * c * c, 4 * b * d * d];
  const show = (p, q, n = 3) => ofLetters('t', [[q, n], [p, 1]]); // prettier-ignore
  const wrong = [show(first, last / 2), show(first / c, d > 1 ? last / d : -last), show(-first, last), show(first, last, 2)];
  const ask = `${f(`z = ${ofTwo([a, 2, 0], [b, 0, 2])}`)} with ${f(`x = ${c}t`)} and ${f(`y = ${inFront(d)}t^2`)}. What's ${f(tall('dz', 'dt'))}?`;
  const why = `${f(`${ofTwo([2 * a, 1, 0])} ${DOT} ${c}${tailTerm(2 * b, 'y')} ${DOT} ${2 * d}t`)}, and then put in ${f('x')} and ${f('y')}.`;
  return formulaIs(ask, show(first, last), wrong, why);
}

function srfSides(rng) {
  const [a, b] = [rng.int(3, 20), rng.int(3, 20)];
  const [i, j] = nonzeros(rng, 3, 3);
  if (a === b) return srfSides(rng);
  const move = (k) => `${k > 0 ? 'grows' : 'shrinks'} by ${abs(k)} cm`;
  const ask = `A rectangle is ${a} cm long and ${b} cm wide. Each minute, the length ${move(i)}, and the width ${move(j)}. How fast does the area change right now, in cm² per minute?`;
  return signedIs(ask, b * i + a * j, [a * i + b * j, i * j, b * i - a * j, 2 * (i + j)], f(`${b} ${DOT} ${inBrackets(i)} + ${a} ${DOT} ${inBrackets(j)}`));
}

function srfCurve(rng) {
  const a = rng.int(1, 4);
  const [b, c, p, q] = nonzeros(rng, 4, 4, 3, 3);
  const [u, v, k] = [2 * a * p + b * q, b * p + 2 * c * q, a * p * p + b * p * q + c * q * q];
  if (!v) return srfCurve(rng);
  const wrong = [[u, v], [-v, u], [v, u], [-p, q], [2 * a * p, 2 * c * q]]; // prettier-ignore
  const ask = `How steep is the curve ${f(`${ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2])} = ${k}`)} at ${f(`(${p}, ${q})`)}?`;
  return partIs(ask, -u, v, wrong, `${f(`F_x = ${u}`)} and ${f(`F_y = ${v}`)}, so it's ${f(`-${tall(u, v)}`)}.`);
}

function srfImplicit(rng) {
  const [a, b, c] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)];
  const [p, q, r] = nonzeros(rng, 4, 4, 4);
  const byX = rng.int(0, 1);
  const k = a * p * p + b * q * q + c * r * r;
  const [top, other, letter] = byX ? [a * p, b * q, 'x'] : [b * q, a * p, 'y'];
  const slope = f(tall('\\partial z', `\\partial ${letter}`));
  const rule = f(`${ofThree([a, 2, 0, 0], [b, 0, 2, 0], [c, 0, 0, 2])} = ${k}`);
  const wrong = [[top, c * r], [-c * r, top], [-other, c * r], [-top, r]]; // prettier-ignore
  const why = `${f(`F_${letter} = ${2 * top}`)} and ${f(`F_z = ${2 * c * r}`)}, so it's ${f(`-${tall(2 * top, 2 * c * r)}`)}.`;
  return partIs(`${rule} ties ${f('z')} to ${f('x')} and ${f('y')}. What's ${slope} at ${f(`(${p}, ${q}, ${r})`)}?`, -top, c * r, wrong, why);
}

function srfStep(rng) {
  const [a, b, part] = [rng.int(1, 3), rng.int(1, 3), rng.pick([2, 4, 10])];
  const [p, q] = nonzeros(rng, 5, 5).map((v) => part * v);
  const [u, v] = [(2 * a * p) / part, (2 * b * q) / part];
  const size = { 2: '0.5', 4: '0.25', 10: '0.1' }[part];
  const right = [p - u, q - v];
  const wrong = withoutPoint([[p + u, q + v], [u, v], [p - 2 * a * p, q - 2 * b * q], [-u, -v], [p, q]], right); // prettier-ignore
  const ask =
    `You look for the lowest point of ${f(`f = ${ofTwo([a, 2, 0], [b, 0, 2])}`)} with small steps against the gradient: ` +
    `${f(`(x, y) \\to (x, y) - ${size} ${DOT} ${NABLA}`)}. Where do you get from ${f(`(${p}, ${q})`)} with one step?`;
  return point(ask, right, wrong, `The gradient is ${f(`(${2 * a * p}, ${2 * b * q})`)}, so the step is ${f(`(${-u}, ${-v})`)}.`);
}

const LAMBDA = '\\lambda';
const LEVEL_KINDS = ['A peak', 'A valley', 'A pass', "The test can't tell"];
const kindIs = (ask, right, why) => ({ prompt: ask, right: LEVEL_KINDS[right], wrong: LEVEL_KINDS.filter((_, i) => i !== right), why });
/** Which of the LEVEL_KINDS it is. */
const verdictOf = (d, first) => (d === 0 ? 3 : d < 0 ? 2 : first > 0 ? 1 : 0);

/** `ax^2 + bxy + cy^2` and more, so that it's level at (p, q). `height` is the number at the end. */
const quadraticAt = (a, b, c, p, q, height = 0) =>
  ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2], [-2 * a * p - b * q, 1, 0], [-b * p - 2 * c * q, 0, 1], [height, 0, 0]);
const isZeroAt = (...terms) => f(`${ofTwo(...terms)} = 0`);

function pksCoupled(rng) {
  const [a, b, c, p, q] = nonzeros(rng, 3, 3, 3, 5, 5);
  if (p === q || 4 * a * c === b * b) return pksCoupled(rng);
  const [u, v] = [-2 * a * p - b * q, -b * p - 2 * c * q];
  const wrong = withoutPoint([[q, p], [-p, -q], [p, -q], [u, v]], [p, q]); // prettier-ignore
  const why = `${isZeroAt([2 * a, 1, 0], [b, 0, 1], [u, 0, 0])} and ${isZeroAt([b, 1, 0], [2 * c, 0, 1], [v, 0, 0])}`;
  return point(`Where's the critical point of ${f(quadraticAt(a, b, c, p, q))}?`, [p, q], wrong, why);
}

function pksProduct(rng) {
  const [a, b] = nonzeros(rng, 9, 9);
  const k = rng.int(1, 5);
  if (a === b) return pksProduct(rng);
  const wrong = withoutPoint([[-a, -b], [a, b], [b, a], [0, 0]], [-b, -a]); // prettier-ignore
  const why = `${f(`f_x = ${ofTwo([k, 0, 1], [k * a, 0, 0])}`)} and ${f(`f_y = ${ofTwo([k, 1, 0], [k * b, 0, 0])}`)}`;
  return point(`Where's the critical point of ${f(ofTwo([k, 1, 1], [k * a, 1, 0], [k * b, 0, 1]))}?`, [-b, -a], wrong, why);
}

function pksCubes(rng) {
  const p = rng.int(1, 12) * rng.pick([1, -1]);
  const ask = `${f(ofTwo([1, 3, 0], [1, 0, 3], [-3 * p, 1, 1]))} has two critical points. One of them is the origin. Where's the other one?`;
  const wrong = withoutPoint([[-p, -p], [3 * p, 3 * p], [p, -p], [p * p, p * p]], [p, p]); // prettier-ignore
  return point(ask, [p, p], wrong, `${f(`x^2 = ${lead(p)}y`)} and ${f(`y^2 = ${lead(p)}x`)}. Both letters have to be the same.`);
}

function pksCount(rng) {
  const parts = ['x', 'y'].map((letter) => {
    const [kind, a, s] = [rng.int(0, 3), rng.int(1, 5), rng.pick([1, -1])];
    // prettier-ignore
    const terms = [[[s, 3], [-3 * s * a * a, 1]], [[s, 3], [-3 * s * a, 2]], [[s * a, 2], [2 * s * a * a, 1]], [[s, 4], [-2 * s * a * a, 2]]][kind];
    return [[2, 2, 1, 3][kind], terms.map(([k, n]) => (letter === 'x' ? [k, n, 0] : [k, 0, n]))];
  });
  const [[m, first], [n, last]] = parts;
  const right = m * n;
  const why = `${f('f_x = 0')} has ${m} solution${plural(m)} and ${f('f_y = 0')} has ${n}. Each ${f('x')} goes with each ${f('y')}.`;
  return length(`How many critical points does ${f(ofTwo(...first, ...last))} have?`, right, without([m + n, m, n, right + 1, right + 2], right), why);
}

function pksHeight(rng) {
  const [a, b] = [rng.int(1, 3), rng.int(1, 3)];
  const [p, q] = nonzeros(rng, 4, 4);
  const [c, s] = [rng.int(-9, 20), rng.pick([1, -1])];
  const drop = s * (a * p * p + b * q * q);
  const ask = `How high is ${f(quadraticAt(s * a, 0, s * b, p, q, c))} at its critical point?`;
  return signedIs(ask, c - drop, [c, c + drop, -drop, c - drop - 1], `It's level at ${f(`(${p}, ${q})`)}. Put this point in.`);
}

function pksThree(rng) {
  const [p, q, r] = nonzeros(rng, 6, 6, 6);
  if (p === q && q === r) return pksThree(rng);
  const rule = ofThree([1, 2, 0, 0], [1, 0, 2, 0], [1, 0, 0, 2], [-2 * p, 1, 0, 0], [-2 * q, 0, 1, 0], [-2 * r, 0, 0, 1]);
  const wrong = withoutPoint([[-p, -q, -r], [2 * p, 2 * q, 2 * r], [r, q, p], [q, p, r]], [p, q, r]); // prettier-ignore
  return vector(`Where's the critical point of ${f(rule)}?`, [p, q, r], wrong, 'Three letters, three slopes, and each of them has to be 0.');
}

const bends = (a, b, c) => f(said(`f_{xx} = ${a}`, `f_{yy} = ${b}`, `f_{xy} = ${c}`));

function pksNumber(rng) {
  const [a, b, c] = nonzeros(rng, 9, 9, 9);
  const right = a * b - c * c;
  const why = f(`${inBrackets(a)} ${DOT} ${inBrackets(b)} - ${inBrackets(c)}^2`);
  return signedIs(
    `At a critical point, ${bends(a, b, c)}. How large is ${f('D')}?`,
    right,
    [a * b + c * c, a * b - c, a * b - 2 * c, c * c - a * b, a + b - c],
    why,
  );
}

function pksVerdictOf(rng) {
  const [want, m, n] = [rng.int(0, 3), rng.int(1, 4), rng.int(1, 4)];
  const s = rng.pick([1, -1]);
  const mixed = rng.int(1, 9);
  const second = () => {
    if (want === 3) return [s * m * m, s * n * n, m * n * rng.pick([1, -1])];
    if (want === 2) return [s * m, rng.pick([1, -1]) * n, mixed + 4];
    return [(m + 3) * (want ? 1 : -1), (n + 3) * (want ? 1 : -1), rng.int(-3, 3)];
  };
  const [a, b, c] = second();
  const d = a * b - c * c;
  const why = [
    'It bends the same way in every direction: down.',
    'It bends the same way in every direction: up.',
    'It goes up in some directions and down in others.',
    'Look at the values around the point instead.',
  ][want];
  const first = want < 2 ? ` and ${f(`f_{xx} = ${a}`)}` : '';
  return kindIs(`At a critical point, ${bends(a, b, c)}. What is it?`, verdictOf(d, a), `${f(`D = ${d}`)}${first}. ${why}`);
}

function pksQuadratic(rng) {
  const [a, c] = nonzeros(rng, 5, 5);
  const b = rng.int(-9, 9);
  const d = 4 * a * c - b * b;
  if (d === 0) return pksQuadratic(rng);
  const why = f(`D = ${inBrackets(2 * a)} ${DOT} ${inBrackets(2 * c)} - ${inBrackets(b)}^2 = ${d}`);
  const ask = `What's at the origin of ${f(`z = ${ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2])}`)}?`;
  return kindIs(ask, verdictOf(d, a), why + (d > 0 ? `, and ${f(`f_{xx} = ${2 * a}`)}.` : '.'));
}

function pksWhich(rng) {
  const [a, b, top] = [rng.int(1, 6), rng.int(1, 6), rng.int(0, 1)];
  if (a === b) return pksWhich(rng);
  const s = top ? -1 : 1;
  const rule = f(ofTwo([1, 3, 0], [1, 0, 3], [-3 * a * a, 1, 0], [-3 * b * b, 0, 1]));
  const ask = `${rule} has four critical points. Which one is the ${top ? 'peak' : 'valley'}?`;
  const why = `${f('f_{xx} = 6x')} and ${f('f_{yy} = 6y')} both have to be ${top ? 'below' : 'above'} 0.`;
  return point(ask, [s * a, s * b], [[-s * a, -s * b], [a, -b], [-a, b]], why); // prettier-ignore
}

function pksSpot(rng) {
  const [a, b, c, p, q] = nonzeros(rng, 3, 5, 3, 3, 3);
  const right = 12 * a * p * c - b * b;
  const wrong = [12 * a * p * c + b * b, 6 * a * p + 2 * c - b * b, 12 * a * p * c - b, 12 * a * q * c - b * b, 6 * a * p * c - b * b];
  const ask = `${ruleOfTwo([a, 3, 0], [b, 1, 1], [c, 0, 2])}. How large is ${f('D')} at ${f(`(${p}, ${q})`)}?`;
  return signedIs(ask, right, wrong, `${f(`f_{xx} = ${6 * a}x`)}, ${f(`f_{yy} = ${2 * c}`)} and ${f(`f_{xy} = ${b}`)}.`);
}

function pksBorder(rng) {
  const [m, n] = [rng.int(1, 7), rng.int(1, 7)];
  const right = 2 * m * n;
  const rule = f(`z = ${ofTwo([m * m, 2, 0])} + kxy${tailTerm(n * n, 'y')}^2`);
  const ask = `${rule} has a valley at the origin for small ${f('k')}. At which positive ${f('k')} does that end?`;
  const wrong = without([m * n, m + n, m * m * n * n, m * m + n * n], right);
  return length(ask, right, wrong, `There, ${f(`D = ${2 * m * m} ${DOT} ${2 * n * n} - k^2`)} is 0.`);
}

function pksDiagonal(rng) {
  const [a, c, b, m] = nonzeros(rng, 4, 4, 9, 3);
  const size = a + b * m + c * m * m;
  if (size === 0) return pksDiagonal(rng);
  const show = (k) => `z = ${ofTwo([k, 2, 0])}`;
  const others = without([a - b * m + c * m * m, a + b * m + c * m, a + b + c, a + c, 2 * size, -size, size + 1, 3 * size], size);
  const rule = f(`z = ${ofTwo([a, 2, 0], [b, 1, 1], [c, 0, 2])}`);
  const ask = `You walk through the origin along the line ${f(`y = ${lead(m)}x`)}. What does ${rule} look like on this way?`;
  const why = `Put in ${f(`${lead(m)}x`)} for ${f('y')}. So it goes ${size > 0 ? 'up' : 'down'} on this line.`;
  return formulaIs(ask, show(size), others.filter((k) => k).map(show), why);
}

function pksLeftover(rng) {
  const [b, c] = [nonzero(rng, -7, 7), rng.int(-9, 60)];
  const right = c - b * b;
  if (c === 0 || right === 0) return pksLeftover(rng);
  const ask = `${f(`${ofTwo([1, 2, 0], [2 * b, 1, 1], [c, 0, 2])} = (x${tailTerm(b, 'y')})^2 + ky^2`)}. Which number is ${f('k')}?`;
  const why = `The square has ${f(ofTwo([b * b, 0, 2]))} in it already. What's missing is ${f(`${c} - ${b * b}`)}.`;
  return signedIs(ask, right, [c, c + b * b, c - 2 * b, -b * b, c - 4 * b * b], why);
}

function pksLowest(rng) {
  const [b, q] = nonzeros(rng, 4, 6);
  const [c, down] = [rng.int(-9, 9), rng.int(0, 1)];
  const s = down ? -1 : 1;
  const whole = ofTwo([s, 2, 0], [s * 2 * b, 1, 1], [s * (b * b + 1), 0, 2], [-2 * s * q, 0, 1], [c + s * q * q, 0, 0]);
  const [first, last] = [`(x${tailTerm(b, 'y')})^2`, `(y${tailTerm(-q, '')})^2`];
  const squares = (down ? `-${first} - ${last}` : `${first} + ${last}`) + tailTerm(c, '');
  const ask = `What's the ${down ? 'highest' : 'lowest'} value of ${f(whole)}?`;
  return signedIs(ask, c, [c + s * q * q, c - s * q * q, -s * q * q, q], `With squares, it's ${f(squares)}.`);
}

function pksZeros(rng) {
  const [b, q] = nonzeros(rng, 5, 6);
  const [k, c, p] = [rng.int(1, 5), rng.int(1, 20), -b * q];
  if (p === q) return pksZeros(rng);
  const ask = `Where's the lowest point of ${f(`(x${tailTerm(b, 'y')})^2 + ${inFront(k)}(y${tailTerm(-q, '')})^2 + ${c}`)}?`;
  const wrong = withoutPoint([[-p, q], [q, p], [0, q], [-p, -q], [-b, q]], [p, q]); // prettier-ignore
  return point(ask, [p, q], wrong, `Both squares have to be 0. First ${f(`y = ${q}`)}, and then ${f(`x = ${lead(-b)}y`)}.`);
}

function pksStandin(rng) {
  const [h, u, v, a, b, c] = nonzeros(rng, 9, 6, 6, 4, 6, 4);
  const show = (p, q, r) => ofTwo([h, 0, 0], [u, 1, 0], [v, 0, 1], [p, 2, 0], [q, 1, 1], [r, 0, 2]);
  const slopes = f(said(`f = ${h}`, `f_x = ${u}`, `f_y = ${v}`));
  const more = f(said(`f_{xx} = ${2 * a}`, `f_{xy} = ${b}`, `f_{yy} = ${2 * c}`));
  const wrong = [show(2 * a, b, 2 * c), show(2 * a, 2 * b, 2 * c), show(a, 2 * b, c), show(c, b, a), show(a, -b, c)];
  const why = 'Half of the pure second derivatives goes with the squares. The mixed one counts in full.';
  return formulaIs(`At the origin, ${slopes}, and ${more}. What's the stand-in of second degree?`, show(a, b, c), wrong, why);
}

function pksExponential(rng) {
  const [a, b] = nonzeros(rng, 6, 6);
  const which = rng.int(0, 2);
  const [n, d, part] = [[a * a, 2, 'x^2'], [a * b, 1, 'xy'], [b * b, 2, 'y^2']][which]; // prettier-ignore
  const inside = ofTwo([a, 1, 0], [b, 0, 1]);
  const ask = `Which number stands in front of ${f(part)} in the stand-in of second degree for ${f(`e^{${inside}}`)} at the origin?`;
  const why = `${f('e^u')} is about ${f(`1 + u + ${tall('u^2', 2)}`)}, with ${f(`u = ${inside}`)}.`;
  return partIs(ask, n, d, [[n, 3 - d], [-n, d], [a + b, 1], [a, 1], [2 * n, d]], why); // prettier-ignore
}

function pksMean(rng) {
  const [m, i, j] = [rng.int(3, 20), ...nonzeros(rng, 7, 7)];
  const all = [m + i, m + j, m - i - j];
  if (new Set(all).size < 3) return pksMean(rng);
  const [a, b, c] = all;
  const squares = all.map((v) => (v ? `(c${tailTerm(-v, '')})^2` : 'c^2')).join(' + ');
  const [small, middle, large] = [...all].sort((x, y) => x - y);
  const why = `It's the mean: ${f(tall(`${a}${tailTerm(b, '')}${tailTerm(c, '')}`, 3))}.`;
  return signedIs(`Which number ${f('c')} makes ${f(squares)} as small as possible?`, m, [middle, a + b + c, small, large], why);
}

function pksOrigin(rng) {
  const [p, q, a, b] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 12), rng.int(1, 12)];
  if (p === q || a * q === b * p) return pksOrigin(rng);
  const [top, bottom] = [p * a + q * b, p * p + q * q];
  const points = `${f(`(${p}, ${a})`)} and ${f(`(${q}, ${b})`)}`;
  const ask = `The line ${f('y = mx')} should fit the points ${points} as well as possible. Which ${f('m')} has the smallest sum of squares?`;
  const why = `${f(tall(`${p} ${DOT} ${a} + ${q} ${DOT} ${b}`, `${p}^2 + ${q}^2`))}: the sum of ${f('xy')}, divided by the sum of ${f('x^2')}.`;
  return partIs(ask, top, bottom, [[a + b, p + q], [b - a, q - p], [p * b + q * a, bottom], [bottom, top]], why); // prettier-ignore
}

function pksLine(rng) {
  const [m, b, e] = [nonzero(rng, -5, 5), rng.int(-5, 9), nonzero(rng, -3, 3)];
  const [u, v, w] = [b + e, m + b - 2 * e, 2 * m + b + e];
  const [right, other, what] = rng.int(0, 1) ? [m, b, 'm'] : [b, m, 'b'];
  const points = `${f(`(0, ${u})`)}, ${f(`(1, ${v})`)} and ${f(`(2, ${w})`)}`;
  const ask = `Which ${f(what)} does the line ${f('y = mx + b')} have that fits ${points} best?`;
  const why = `${f(`5m + 3b = ${v + 2 * w}`)} and ${f(`3m + 3b = ${u + v + w}`)}`;
  return signedIs(ask, right, [v - u, u, w - v, other, w - u, right + 1], why);
}

function pksPlane(rng) {
  const [a, b, c] = nonzeros(rng, 4, 4, 4);
  const t = rng.int(1, 4);
  const n = a * a + b * b + c * c;
  const right = [a * t, b * t, c * t];
  const wrong = [[a, b, c].map((v) => v * (t + 1)), right.map((v) => -v), [c * t, b * t, a * t], [a * t, b * t, -c * t], [n * t, 0, 0]];
  const ask = `Which point of the plane ${f(`${ofThree([a, 1, 0, 0], [b, 0, 1, 0], [c, 0, 0, 1])} = ${n * t}`)} is closest to the origin?`;
  const why = `Walk along ${f(`(${a}, ${b}, ${c})`)}, straight into the plane. After ${t} step${plural(t)}, you're there.`;
  return vector(ask, right, withoutPoint(wrong, right), why);
}

function pksFar(rng) {
  const [p, q, r, n] = rng.pick(TRIOS);
  const [a, b, c] = eitherSign(rng, p, q, r);
  const t = rng.int(2, 12);
  const ask = `How far is the plane ${f(`${ofThree([a, 1, 0, 0], [b, 0, 1, 0], [c, 0, 0, 1])} = ${n * t}`)} from the origin?`;
  return length(ask, t, without([n * t, n, n * n, t * t], t), `The arrow ${f(`(${a}, ${b}, ${c})`)} is ${n} long, so divide ${n * t} by ${n}.`);
}

function pksHouses(rng) {
  const [p, q] = [rng.int(1, 9), rng.int(1, 9)];
  const [i, j, k, m] = nonzeros(rng, 5, 5, 5, 5);
  if (p === q) return pksHouses(rng);
  const all = [[p + i, q + k], [p + j, q + m], [p - i - j, q - k - m]]; // prettier-ignore
  if (new Set(all.map(String)).size < 3) return pksHouses(rng);
  const [a, b, c] = all.map(([x, y]) => f(`(${x}, ${y})`));
  const wrong = withoutPoint([[q, p], [3 * p, 3 * q], all[0], all[1]], [p, q]); // prettier-ignore
  const ask = `Where's the sum of the squares of the distances to ${a}, ${b} and ${c} as small as possible?`;
  return point(ask, [p, q], wrong, "Take the mean of the x's and the mean of the y's.");
}

function pksShare(rng) {
  const n = rng.int(2, 20);
  const ask = `Three positive numbers have the sum ${3 * n}. How large can their product be?`;
  return length(ask, n ** 3, without([3 * n, n * n, 3 * n * n, 9 * n], n ** 3), `All three are ${n}: ${f(`${n}^3`)}.`);
}

function pksBox(rng) {
  const [h, ask] = [rng.int(1, 9), rng.int(0, 2)];
  const [side, volume, area] = [2 * h, 4 * h ** 3, 12 * h * h];
  const what = ['How long is a side of the bottom, in dm?', 'How high is it, in dm?', 'How much material does it need, in dm²?'][ask];
  const right = [side, h, area][ask];
  const wrong = without([side, h, area, 4 * h, 6 * h * h, 4 * h * h], right).slice(0, 4);
  const why = `The best box is ${side} by ${side}, and ${h} high. That's half as high as it's wide.`;
  return length(`An open box should hold ${volume} dm³ with as little material as possible. ${what}`, right, wrong, why);
}

function pksProfit(rng) {
  const [p, q, a, b] = [rng.int(1, 9), rng.int(1, 9), rng.int(1, 3), rng.int(1, 3)];
  const right = a * p * p + b * q * q;
  if (p === q) return pksProfit(rng);
  const rule = f(`P = ${ofTwo([2 * a * p, 1, 0], [2 * b * q, 0, 1], [-a, 2, 0], [-b, 0, 2])}`);
  const wrong = without([p + q, 2 * right, p * p + q * q, a * p + b * q], right);
  return length(`A shop makes the profit ${rule}. How large can it get?`, right, wrong, `Both slopes are 0 at ${f(`(${p}, ${q})`)}.`);
}

function pksCorner(rng) {
  const [a, b] = nonzeros(rng, 6, 6);
  const [c, m, n, low] = [rng.int(-9, 9), rng.int(1, 8), rng.int(1, 8), rng.int(0, 1)];
  const corners = [[0, 0], [m, 0], [0, n], [m, n]]; // prettier-ignore
  const values = corners.map(([x, y]) => a * x + b * y + c);
  const [least, most] = [Math.min(...values), Math.max(...values)];
  const right = low ? least : most;
  const [x, y] = corners[values.indexOf(right)];
  const box = `in the rectangle from ${f('(0, 0)')} to ${f(`(${m}, ${n})`)}`;
  const ask = `What's the ${low ? 'smallest' : 'largest'} value of ${f(ofTwo([a, 1, 0], [b, 0, 1], [c, 0, 0]))} ${box}?`;
  return signedIs(ask, right, [...values, low ? most : least], `A plane has it at a corner. Here it's ${f(`(${x}, ${y})`)}.`);
}

function pksOutside(rng) {
  const [s, i, j, k] = [rng.int(2, 6), rng.int(1, 6), rng.int(-6, 6), rng.int(0, 1)];
  let [p, q] = [s + i, j < 0 ? j : rng.int(0, s)];
  if (k) [p, q] = [q, p];
  const [x, y] = [p, q].map((v) => Math.min(Math.max(v, 0), s));
  const right = (p - x) ** 2 + (q - y) ** 2;
  const square = (name, v) => (v ? `(${name}${tailTerm(-v, '')})^2` : `${name}^2`);
  const box = `in the square from ${f('(0, 0)')} to ${f(`(${s}, ${s})`)}`;
  const wrong = without([0, i, p * p + q * q, right + 1, s * s], right);
  const why = `The level place ${f(`(${p}, ${q})`)} is outside. The closest point of the square is ${f(`(${x}, ${y})`)}.`;
  return length(`What's the smallest value of ${f(`${square('x', p)} + ${square('y', q)}`)} ${box}?`, right, wrong, why);
}

function pksDot(rng) {
  const [u, v, c] = triple(rng, 30);
  const [a, b] = eitherSign(rng, u, v);
  const [r, low] = [rng.int(1, 6), rng.int(0, 1)];
  const right = low ? -c * r : c * r;
  const ask = `What's the ${low ? 'smallest' : 'largest'} value of ${f(ofTwo([a, 1, 0], [b, 0, 1]))} on the circle ${f(`x^2 + y^2 = ${r * r}`)}?`;
  const where = low
    ? 'The smallest value is where both arrows point in opposite directions'
    : 'The largest value is where both arrows point in the same direction';
  return signedIs(ask, right, [-right, (u + v) * r, c, c * r * r, a + b], `${f(`(${a}, ${b})`)} is ${c} long, and the radius is ${r}. ${where}.`);
}

function pksCircle(rng) {
  const [c, k] = [rng.int(1, 40), rng.int(1, 4)];
  const right = k * c;
  const ask = `What's the largest value of ${f(`${inFront(k)}xy`)} on the circle ${f(`x^2 + y^2 = ${2 * c}`)}?`;
  return length(ask, right, without([2 * k * c, 2 * c, k * c * c, 4 * k * c], right), `There, ${f('x = y')}, so ${f('xy')} is half of ${2 * c}.`);
}

function pksRim(rng) {
  const [a, r, byX] = [nonzero(rng, -5, 5), rng.int(2, 9), rng.int(0, 1)];
  const size = 2 * abs(a) * r;
  const end = a > 0 ? r : -r;
  const rule = f(ofTwo([1, 2, 0], [1, 0, 2], [2 * a, byX, 1 - byX]));
  const ask = `What's the largest value of ${rule} in the disk ${f(`x^2 + y^2 \\le ${r * r}`)}?`;
  const where = f(byX ? `(${end}, 0)` : `(0, ${end})`);
  const why = `It's at the edge, at ${where}: ${f(`${r * r} + ${size}`)}. The level place inside is a valley.`;
  return signedIs(ask, r * r + size, [r * r - size, r * r, -a * a, r * r + abs(a) * r, 2 * r * r], why);
}

function pksRope(rng) {
  const [a, b, m] = [rng.int(1, 5), rng.int(1, 5), rng.int(1, 6)];
  const [x, y, c] = [b * m, a * m, 2 * a * b * m];
  const right = x * y;
  const ask = `What's the largest value of ${f('xy')} with ${f(`${ofTwo([a, 1, 0], [b, 0, 1])} = ${c}`)}?`;
  const why = `${f(`y = ${lead(a)}${LAMBDA}`)} and ${f(`x = ${lead(b)}${LAMBDA}`)} give ${f(`(${x}, ${y})`)}.`;
  return length(ask, right, without([c, c * c, 2 * right, x + y, right + 1], right), why);
}

function pksNearest(rng) {
  const [a, b, m] = [rng.int(1, 5), rng.int(1, 5), nonzero(rng, -4, 4)];
  if (a === b || gcd(a, b) > 1) return pksNearest(rng);
  const [x, y] = [b * m, a * m];
  const wrong = withoutPoint([[y, x], [-x, -y], [x + y, 0], [0, x + y]], [x, y]); // prettier-ignore
  const ask = `At which point of the line ${f(`x + y = ${x + y}`)} is ${f(ofTwo([a, 2, 0], [b, 0, 2]))} as small as possible?`;
  const why = `${f(`${2 * a}x = ${LAMBDA}`)} and ${f(`${2 * b}y = ${LAMBDA}`)}, so ${f(`${inFront(a)}x = ${inFront(b)}y`)}.`;
  return point(ask, [x, y], wrong, why);
}

function pksTouch(rng) {
  const [a, b] = nonzeros(rng, 5, 5);
  const t = rng.int(1, 4);
  if (abs(a) === abs(b)) return pksTouch(rng);
  const [x, y] = [a * t, b * t];
  const wrong = withoutPoint([[-x, -y], [y, x], [x, -y], [t, t]], [x, y]); // prettier-ignore
  const ask = `Where on the circle ${f(`x^2 + y^2 = ${x * x + y * y}`)} does ${f(ofTwo([a, 1, 0], [b, 0, 1]))} have its largest value?`;
  return point(ask, [x, y], wrong, `There, the point lies in the direction of ${f(`(${a}, ${b})`)}.`);
}

function pksPrice(rng) {
  const [best, k, more] = [10 * rng.int(4, 60), rng.int(2, 12), nonzero(rng, -5, 5)];
  const start = `The best value under a rule ${f('g = c')} is ${best}, and ${f(`${LAMBDA} = ${k}`)}.`;
  const ask = `${start} About how large do you expect it to be if ${f('c')} ${more > 0 ? 'grows' : 'falls'} by ${abs(more)}?`;
  const why = `${f(LAMBDA)} is the change for each step of 1: ${f(`${best}${tailTerm(k * more, '')}`)}.`;
  return signedIs(ask, best + k * more, [best - k * more, best + more, best + k, best * k], why);
}

function pksLambda(rng) {
  const [a, b, m] = [rng.int(1, 5), rng.int(1, 5), rng.int(2, 9)];
  const c = 2 * a * b * m;
  const rule = f(`${ofTwo([a, 1, 0], [b, 0, 1])} = ${c}`);
  const ask = `${f('xy')} should be as large as possible with ${rule}. How large is the multiplier ${f(LAMBDA)}?`;
  const wrong = without([a * m, b * m, a * b * m, c, 2 * m, a * b * m * m], m);
  const found = `${f(`y = ${lead(a)}${LAMBDA}`)} and ${f(`x = ${lead(b)}${LAMBDA}`)}`;
  return length(ask, m, wrong, `${found}. In the rule, that's ${f(`${2 * a * b}${LAMBDA} = ${c}`)}.`);
}

function pksSphere(rng) {
  const [p, q, s, n] = rng.pick(TRIOS);
  const [a, b, c] = eitherSign(rng, p, q, s);
  const r = rng.int(2, 9);
  const rule = f(ofThree([a, 1, 0, 0], [b, 0, 1, 0], [c, 0, 0, 1]));
  const ask = `What's the largest value of ${rule} on the sphere ${f(`x^2 + y^2 + z^2 = ${r * r}`)}?`;
  const wrong = [a + b + c, n * r * r, n, (p + q + s) * r, n * n * r];
  return signedIs(ask, n * r, wrong, `The arrow ${f(`(${a}, ${b}, ${c})`)} is ${n} long, and the radius is ${r}.`);
}

function pksEquations(rng) {
  const [n, m, ask] = [rng.int(3, 12), rng.int(1, 5), rng.int(0, 1)];
  if (m >= n) return pksEquations(rng);
  const right = ask ? m : n + m;
  const what = ask ? 'multipliers do you need' : 'equations does it give you in all';
  const why = ask ? 'One multiplier for each rule.' : 'One equation for each letter, and the rules themselves.';
  const start = `You use Lagrange's way for a function of ${n} letters with ${m} rule${plural(m)}.`;
  return length(`${start} How many ${what}?`, right, without([n, n + m, m, n * m, n - m], right), why);
}

const downhill = (rule) => `You go down ${f(`z = ${rule}`)} with gradient descent`;

function pksStep(rng) {
  const [a, b, p, q] = [rng.int(1, 9), rng.int(1, 9), ...nonzeros(rng, 4, 4)];
  if (a === b) return pksStep(rng);
  const [x, y, u, v] = [5 * p, 5 * q, p * (5 - a), q * (5 - b)];
  const wrong = withoutPoint([[p * (5 + a), q * (5 + b)], [p * a, q * b], [4 * p, 4 * q], [-u, -v]], [u, v]); // prettier-ignore
  const start = `${downhill(ofTwo([a, 2, 0], [b, 0, 2]))}, with the step size 0.1. You're at ${f(`(${x}, ${y})`)}.`;
  const why = `The gradient is ${f(`(${2 * a * x}, ${2 * b * y})`)}. Take a tenth of it away.`;
  return point(`${start} Where are you after one step?`, [u + 0, v + 0], wrong, why);
}

function pksFactor(rng) {
  const [a, s] = [rng.int(1, 14), rng.pick([1, 2])];
  const right = 10 - 2 * a * s;
  if (right === 0) return pksFactor(rng);
  const ask = `${downhill(`${inFront(a)}x^2`)}, with the step size ${decimal(s, 1)}. By which number does each step multiply ${f('x')}?`;
  const end = right < 0 ? ". It's below 0, so you jump over the valley." : '.';
  return tenthsIs(ask, right, [10 + 2 * a * s, 2 * a * s, 10 - a * s, -right], f(`x - ${decimal(s, 1)} ${DOT} ${2 * a}x`) + end);
}

function pksLimit(rng) {
  const [a, b] = [rng.int(1, 5), rng.int(6, 30)];
  const start = downhill(ofTwo([a, 2, 0], [b, 0, 2]));
  const ask = `${start}. At which step size does ${f('y')} only jump from side to side, without getting closer to 0?`;
  const why = `Each step multiplies ${f('y')} by ${f(`1 - ${2 * b}s`)}. That has to be ${f('-1')}.`;
  return partIs(ask, 1, b, [[1, a], [1, 2 * b], [2, b], [1, a + b]], why); // prettier-ignore
}

function pksHalves(rng) {
  const [k, n, a, b, m] = [rng.int(1, 9), rng.int(2, 5), rng.pick([1, -1]), rng.pick([1, -1]), rng.int(1, 9)];
  if (k === m) return pksHalves(rng);
  const [size, x, y] = [2 ** n, a * k, b * m];
  const wrong = withoutPoint([[2 * x, 2 * y], [0, 0], [-x, -y], [4 * x, 4 * y]], [x, y]); // prettier-ignore
  const start = `You go down ${f('z = x^2 + y^2')} from ${f(`(${x * size}, ${y * size})`)} with gradient descent, with the step size 0.25.`;
  return point(`${start} Where are you after ${n} steps?`, [x, y], wrong, 'Each step cuts the way to the middle in half.');
}

const VOLUME_WAYS = ['Polar coordinates', 'Cylindrical coordinates', 'Spherical coordinates', 'The letters x and y, with straight strokes'];
const LE = '\\le';
const RHO = '\\rho';

/** A positive number in front of a letter: nothing at all for 1. */
const beforeLetter = (top, bottom = 1) => (top === bottom ? '' : frac(top, bottom));

/** The wrong fractions in lowest terms, without the right one, and with a few more in case some are the same. */
function wrongParts(right, wrong) {
  const [n, d] = lowest(...right);
  const more = [[2 * n, d], [n, 2 * d], [n + d, d], [3 * n, d], [n + 2 * d, d]]; // prettier-ignore
  const seen = new Map([...wrong, ...more].filter(([top, low]) => top && low).map((w) => [slash(...w), lowest(...w)]));
  seen.delete(slash(n, d));
  return [...seen.values()].slice(0, 5);
}

/** A question whose answer is a fraction, and the same with a pi in it. */
const volIs = (ask, right, wrong, why) => ({
  prompt: ask,
  right: f(frac(...right)),
  accept: [slash(...right)],
  match: 'math',
  wrong: wrongParts(right, wrong).map((w) => f(frac(...w))),
  why,
});
const volPi = (ask, right, wrong, why) => ({
  prompt: ask,
  right: f(ofPi(...right)),
  accept: [typedPi(...right)],
  match: 'math',
  wrong: wrongParts(right, wrong).map((w) => f(ofPi(...w))),
  why,
});
const volFormula = (ask, right, accept, wrong, why) => ({
  prompt: ask,
  right: f(right),
  accept: [accept],
  match: 'math',
  wrong: without(wrong, right).map(f),
  why,
});

const integralFrom = (low, high) => `\\int_{${low}}^{${high}} `;
/** Two integral signs, a function, and the letters with the inner one first. */
const twice = (outer, inner, tex, names = 'yx') => `${integralFrom(...outer)}${integralFrom(...inner)}${tex} \\, d${names[0]} \\, d${names[1]}`;
const isBetween = (low, name, high) => f(`${low} ${LE} ${name} ${LE} ${high}`);

function volBox(rng) {
  const [a, b, m, n, c] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 3), rng.int(1, 3), rng.int(0, 5)];
  const height = a * m + b * n + c;
  const area = 4 * m * n;
  const place = `above the rectangle from ${f('(0, 0)')} to ${f(`(${2 * m}, ${2 * n})`)}`;
  const ask = `One box stands for the space under ${f(`f = ${ofTwo([a, 1, 0], [b, 0, 1], [c, 0, 0])}`)}, ${place}. It's as high as the surface above the middle. How large is its volume?`;
  const wrong = [[height, 1], [area * (2 * height - c), 1], [area * c, 1], [height * (m + n), 1]]; // prettier-ignore
  return volIs(ask, [height * area, 1], wrong, `The height at ${f(`(${m}, ${n})`)} is ${height}, and the bottom has the area ${area}.`);
}

function volFour(rng) {
  const [k, c, s] = [rng.int(1, 4), rng.int(0, 6), rng.int(1, 3)];
  const heights = [1, 3].flatMap((x) => [1, 3].map((y) => k * x * y * s * s + c));
  const total = heights.reduce((p, q) => p + q);
  const area = 4 * s * s;
  const place = `above the square from ${f('(0, 0)')} to ${f(`(${4 * s}, ${4 * s})`)}`;
  const ask = `Four boxes stand for the space under ${f(`f = ${ofTwo([k, 1, 1], [c, 0, 0])}`)}, ${place}. Each one is as high as the surface above its middle. How large is their volume together?`;
  const wrong = [[total, 1], [total * area, 4], [4 * total * area, 1], [heights[3] * area, 1]]; // prettier-ignore
  const why = `The heights are ${heights.slice(0, 3).join(', ')} and ${heights[3]}, and each bottom has the area ${area}.`;
  return volIs(ask, [total * area, 1], wrong, why);
}

function volInner(rng) {
  const [a, b, h] = [rng.int(1, 9), rng.int(1, 6), rng.int(1, 5)];
  const [first, last] = [a * h, b * h * h];
  const line = (p, q) => ofTwo([p, 1, 0], [q, 0, 0]);
  const right = line(first, last);
  const ask = `What is ${f(`${integralFrom(0, h)}(${ofTwo([a, 1, 0], [2 * b, 0, 1])}) \\, dy`)}? The letter ${f('x')} is a number here.`;
  const wrong = [line(first, 2 * last), line(a, last), line(first, b), line(first + 1, last), line(first, last + 1), line(first + 2, last)];
  return volFormula(ask, right, right, wrong, `${f(`${lead(a)}xy + ${lead(b)}y^2`)} at ${f(`y = ${h}`)}, minus 0`);
}

function volRect(rng) {
  const [a, b, p, q] = [rng.int(1, 5), rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)];
  const top = a * p * p * q + b * p * q * q;
  const tex = twice([0, p], [0, q], `(${ofTwo([a, 1, 0], [b, 0, 1])})`);
  const wrong = [[top, 1], [a * p + b * q, 1], [a * p + b * q, 2], [p * q, 1]]; // prettier-ignore
  return volIs(`What is ${f(tex)}?`, [top, 2], wrong, `Inside: ${f(`${lead(a * q)}x + ${frac(b * q * q, 2)}`)}. Then integrate that from 0 to ${p}.`);
}

function volPowers(rng) {
  const [m, n, p, q] = [rng.int(1, 3), rng.int(1, 3), rng.int(1, 3), rng.int(1, 3)];
  const k = rng.pick([1, 2, 3, 6]);
  const [top, bottom] = [k * p ** (m + 1) * q ** (n + 1), (m + 1) * (n + 1)];
  const wrong = [[top, m * n], [top, 1], [k * p ** m * q ** n, 1], [top, m + n + 2]]; // prettier-ignore
  const why = `It's a product over a rectangle: ${k} times ${f(frac(p ** (m + 1), m + 1))} times ${f(frac(q ** (n + 1), n + 1))}.`;
  return volIs(`What is ${f(twice([0, p], [0, q], ofTwo([k, m, n])))}?`, [top, bottom], wrong, why);
}

function volZero(rng) {
  const [a, b, c, k] = [rng.int(1, 4), rng.int(1, 4), nonzero(rng, -5, 5), rng.int(1, 6)];
  const odd = rng.pick([[3, 0], [1, 0], [0, 1], [0, 3], [1, 2]]); // prettier-ignore
  const right = 4 * a * b * c;
  const wrong = [[4 * a * b * (c + k), 1], [0, 1], [a * b * c, 1], [-right, 1], [2 * right, 1]]; // prettier-ignore
  const why = `${f(ofTwo([k, ...odd]))} gives 0, because one half cancels the other. What's left is ${c} times the area ${4 * a * b}.`;
  return volIs(`What is ${f(twice([-a, a], [-b, b], `(${ofTwo([k, ...odd], [c, 0, 0])})`))}?`, [right, 1], wrong, why);
}

function volSplit(rng) {
  const [a, b, p, q] = [rng.int(2, 9), rng.int(2, 9), rng.int(1, 5), rng.int(1, 5)];
  const [one, two] = [f(`${integralFrom(0, p)}g(x) \\, dx = ${a}`), f(`${integralFrom(0, q)}h(y) \\, dy = ${b}`)];
  const wrong = without([a + b, a * b * p * q, 2 * a * b, a * b + 1], a * b);
  return length(
    `${one} and ${two}. What is ${f(twice([0, p], [0, q], 'g(x) h(y)'))}?`,
    a * b,
    wrong,
    'A product over a rectangle: multiply the two integrals.',
  );
}

function volTriangle(rng) {
  const [a, k, c, up] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 6), rng.int(0, 1)];
  const [top, bottom] = up ? [c * k * k * a ** 3, 6] : [c * k * a ** 3, 3];
  const wrong = [[top, 1], [top, 2], [top * 2, bottom], [c * k * a * a, 2]]; // prettier-ignore
  const inside = f(`${up ? beforeLetter(c * k * k, 2) : beforeLetter(c * k)}x^2`);
  const ask = `What is ${f(twice([0, a], [0, `${lead(k)}x`], ofTwo(up ? [c, 0, 1] : [c, 1, 0])))}?`;
  return volIs(ask, [top, bottom], wrong, `Inside, it's ${inside}. Then integrate from 0 to ${a}.`);
}

function volBetween(rng) {
  const [a, k, up] = [rng.int(1, 4), rng.int(1, 6), rng.int(0, 1)];
  const [top, bottom] = up ? [k * a ** 5, 15] : [k * a ** 4, 12];
  const wrong = [[top, bottom / 3], [top, bottom - 5], [top * 7, bottom], [k * a ** 3, 6]]; // prettier-ignore
  const ask = `What is ${f(twice([0, a], ['x^2', `${lead(a)}x`], ofTwo(up ? [k, 0, 1] : [k, 1, 0])))}?`;
  const why = `Inside: put in ${f(`${lead(a)}x`)} and ${f('x^2')} for ${f('y')}, and subtract. Then integrate from 0 to ${a}.`;
  return volIs(ask, [top, bottom], wrong, why);
}

function volArea(rng) {
  const [a, k] = [rng.int(1, 8), rng.int(1, 3)];
  const top = k * a ** 3;
  const wrong = [[top, 3], [top, 2], [k * a * a, 2], [5 * top, 6]]; // prettier-ignore
  const why = `The curves meet at 0 and ${a}. ${f(`${integralFrom(0, a)}(${lead(k * a)}x - ${lead(k)}x^2) \\, dx = ${frac(top, 6)}`)}`;
  return volIs(`How large is the area between ${f(`y = ${lead(k)}x^2`)} and ${f(`y = ${lead(k * a)}x`)}?`, [top, 6], wrong, why);
}

function volBorder(rng) {
  const [down, p] = [rng.int(1, 6), rng.int(1, 9)];
  const high = down * p;
  const line = (start, slope) => ofTwo([start, 0, 0], [slope, 1, 0]);
  const right = line(high, -down);
  const wrong = [line(high, down), line(p === high ? 2 * high : p, -down), line(0, down), line(high, -down - 1)];
  const corners = `${f('(0, 0)')}, ${f(`(${p}, 0)`)} and ${f(`(0, ${high})`)}`;
  const ask = `A triangle has the corners ${corners}. A stroke goes upward at a fixed ${f('x')}. Where does it leave the triangle?`;
  return volFormula(ask, right, right, wrong, `The slanted side starts at ${high} and goes down by ${down} with every step.`);
}

function volPyramid(rng) {
  const [a, b, c] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)];
  const [p, q, h] = [12 / a, 12 / b, 12 / c];
  const plane = f(`${ofThree([a, 1, 0, 0], [b, 0, 1, 0], [c, 0, 0, 1])} = 12`);
  const wrong = [[p * q * h, 1], [p * q * h, 3], [p * q * h, 2], [p + q + h, 1]]; // prettier-ignore
  const ask = `The plane ${plane} cuts a solid off from the corner where ${f('x')}, ${f('y')} and ${f('z')} are positive. How large is its volume?`;
  return volIs(ask, [p * q * h, 6], wrong, `It meets the axes at ${p}, ${q} and ${h}: ${f(`${frac(1, 6)} ${DOT} ${p} ${DOT} ${q} ${DOT} ${h}`)}.`);
}

function volSwapLine(rng) {
  const [a, k, below] = [rng.int(1, 6), rng.int(2, 9), rng.int(0, 1)];
  const inner = below ? [0, `${k}x`] : [`${k}x`, k * a];
  const ask = `${f(twice([0, a], inner, 'f'))} gets turned around, so that ${f('dx')} is inside. What's the ${below ? 'lower' : 'upper'} limit for ${f('x')}?`;
  const wrong = [`${k}y`, below ? String(a) : '0', `\\frac{${k}}{y}`, String(k * a), 'y'];
  const why = `The slanted border is ${f(`y = ${k}x`)}. Solve it for ${f('x')}. The other limit is ${below ? a : 0}.`;
  return volFormula(ask, `\\frac{y}{${k}}`, `y/${k}`, wrong, why);
}

function volSwapCurve(rng) {
  const [a, n, k] = [rng.int(1, 4), rng.pick([2, 3]), rng.pick([1, 1, 2, 3])];
  const inside = k === 1 ? 'y' : `\\frac{y}{${k}}`;
  const right = n === 2 ? `\\sqrt{${inside}}` : `\\sqrt[3]{${inside}}`;
  const typed = `${n === 2 ? 'sqrt' : 'cbrt'}(y${k === 1 ? '' : `/${k}`})`;
  const ask = `${f(twice([0, a], [0, `${lead(k)}x^${n}`], 'f'))} gets turned around, so that ${f('dx')} is inside. What's the lower limit for ${f('x')}?`;
  const wrong = [`${lead(k)}y^${n}`, '0', String(a), `\\sqrt{${k + 1}y}`, `\\frac{y}{${n + k}}`];
  return volFormula(ask, right, typed, wrong, `The border is ${f(`y = ${lead(k)}x^${n}`)}. Solve it for ${f('x')}. The upper limit is ${a}.`);
}

function volSwapDone(rng) {
  const [a, k] = [rng.int(1, 3), rng.int(1, 9)];
  const high = a > 1 ? `e^{${a * a}}` : 'e';
  const typed = a > 1 ? `e^${a * a}` : 'e';
  const front = inFront(k);
  const bracket = (s) => (k === 1 ? s : `(${s})`);
  const ask = `What is ${f(twice([0, a], ['x', a], `${2 * k}e^{y^2}`))}? Turn it around first.`;
  const wrong = [`${front}${high}`, `${2 * k}(${high} - 1)`, `${front}${bracket(`${high} + 1`)}`, `${k + 1}(${high} - 1)`];
  const left = f(`${integralFrom(0, a)}${2 * k}y e^{y^2} \\, dy`);
  const why = `The strokes to the side have the length ${f('y')}, so ${left} is left, and ${f(`${front}e^{y^2}`)} is an antiderivative.`;
  return volFormula(ask, `${front}${bracket(`${high} - 1`)}`, `${k}*(${typed} - 1)`, wrong, why);
}

function volAverage(rng) {
  const [p, q, m] = [rng.int(2, 9), rng.int(2, 9), rng.int(2, 12)];
  const ask = `The double integral of a function over a rectangle of ${p} by ${q} is ${p * q * m}. What's the average of the function?`;
  const wrong = without([p * q * m, p * q, m * p, m * q, m + 1], m).slice(0, 4);
  return length(ask, m, wrong, `Divide by the area: ${f(`${p * q * m} ${OVER} ${p * q} = ${m}`)}.`);
}

function volPlane(rng) {
  const [a, b, c, m, n] = [nonzero(rng, -4, 4), nonzero(rng, -4, 4), rng.int(-9, 9), rng.int(1, 6), rng.int(1, 6)];
  const right = a * m + b * n + c;
  const rule = f(`f = ${ofTwo([a, 1, 0], [b, 0, 1], [c, 0, 0])}`);
  const ask = `What's the average of ${rule} over the rectangle from ${f('(0, 0)')} to ${f(`(${2 * m}, ${2 * n})`)}?`;
  const wrong = without(
    [right + a * m + b * n, c, right - c, 4 * m * n * right].map((v) => v + 0),
    right,
  );
  return length(ask, right, wrong, `For a plane, it's the value in the middle, at ${f(`(${m}, ${n})`)}.`);
}

function volMeanProduct(rng) {
  const [k, m, n, p, q] = [rng.int(1, 5), rng.int(1, 2), rng.int(1, 2), rng.int(1, 4), rng.int(1, 4)];
  const [top, bottom] = [k * p ** m * q ** n, (m + 1) * (n + 1)];
  const wrong = [[top * p * q, bottom], m + n > 2 ? [top, 2 ** (m + n)] : [top, 2], [top, 1], [top, bottom + 1]]; // prettier-ignore
  const ask = `What's the average of ${f(`f = ${ofTwo([k, m, n])}`)} over the rectangle from ${f('(0, 0)')} to ${f(`(${p}, ${q})`)}?`;
  return volIs(ask, [top, bottom], wrong, `The integral is ${f(frac(top * p * q, bottom))}, and the area is ${p * q}.`);
}

function volMass(rng) {
  const [p, q, a, c, up] = [rng.int(1, 6), rng.int(1, 6), rng.int(1, 4), rng.int(0, 5), rng.int(0, 1)];
  const side = up ? q : p;
  const rule = ofTwo(up ? [a, 0, 1] : [a, 1, 0], [c, 0, 0]);
  const ask = `A plate covers ${isBetween(0, 'x', p)}, ${isBetween(0, 'y', q)} and has the density ${f(`${RHO} = ${rule}`)}. How large is its mass?`;
  const wrong = [[p * q * (a * side + c), 1], [a * side + 2 * c, 2], [p * q, 1], [p * q * a * side + p * q, 2]]; // prettier-ignore
  const why = `The average density is the one in the middle, ${f(frac(a * side + 2 * c, 2))}, and the area is ${p * q}.`;
  return volIs(ask, [p * q * (a * side + 2 * c), 2], wrong, why);
}

function volCorners(rng) {
  const [[a, b], [c, d], [x, y]] = Array.from({ length: 3 }, () => [rng.int(-6, 9), rng.int(-6, 9)]);
  const [p, q] = [3 * x - a - c, 3 * y - b - d];
  if ((c - a) * (q - b) === (d - b) * (p - a) || Math.max(abs(p), abs(q)) > 20) return volCorners(rng);
  const corners = `${f(`(${a}, ${b})`)}, ${f(`(${c}, ${d})`)} and ${f(`(${p}, ${q})`)}`;
  const wrong = withoutPoint([[3 * x, 3 * y], [y, x], [x + 1, y], [x, y - 1], [x - 1, y + 1]], [x, y]).slice(0, 4); // prettier-ignore
  const ask = `A triangle has the same density everywhere, and its corners are ${corners}. Where does it balance?`;
  return point(ask, [x, y], wrong, "It's the mean of the three corners.");
}

function volHeavy(rng) {
  const [a, b, n] = [rng.int(1, 9), rng.int(1, 9), rng.int(1, 4)];
  const power = n === 1 ? 'x' : `x^${n}`;
  const ask = `A plate goes from ${f('(0, 0)')} to ${f(`(${a}, ${b})`)} and has the density ${f(`${RHO} = ${power}`)}. What's the ${f('x')} of its center of mass?`;
  const wrong = [[a, 2], [a, n + 2], [a * n, n + 1], [a, 1]]; // prettier-ignore
  const why = `The integral of ${f(`x^${n + 1}`)}, divided by the one of ${f(power)}: ${f(`${frac(n + 1, n + 2)} ${DOT} ${a}`)}.`;
  return volIs(ask, [a * (n + 1), n + 2], wrong, why);
}

function volSpin(rng) {
  const [m, r, ring] = [rng.int(1, 12), rng.int(1, 9), rng.int(0, 1)];
  const what = ring ? 'thin ring' : 'disk, the same everywhere,';
  const ask = `A ${what} has a mass of ${m} kg and a radius of ${r} m. What's its moment of inertia around the middle, in kg m²?`;
  const wrong = [[m * r * r, ring ? 2 : 1], [m * r, 1], [m * m * r, 1], [m * r * r, 4]]; // prettier-ignore
  const why = `It's ${f(ring ? 'MR^2' : `${frac(1, 2)}MR^2`)}${ring ? ', because all of its mass is at the edge' : ''}.`;
  return volIs(ask, [m * r * r, ring ? 1 : 2], wrong, why);
}

function volAxis(rng) {
  const [i, m, d] = [rng.int(2, 40), rng.int(1, 9), rng.int(1, 9)];
  const right = i + m * d * d;
  const plate = `A plate with a mass of ${m} kg has a moment of inertia of ${i} kg m² around its center of mass.`;
  const wrong = without([i + m * d, i * d * d, m * d * d, i + d * d], right);
  return length(`${plate} How large is it around an axis ${d} m next to it, in kg m²?`, right, wrong, f(`I + Md^2 = ${i} + ${m} ${DOT} ${d * d}`));
}

function volPolar(rng) {
  const [k, c] = nonzeros(rng, 9, 9);
  const line = (a, n, end) => `${lead(a)}r${n > 1 ? `^${n}` : ''} ${end > 0 ? '+' : '-'} ${abs(end)}`;
  const right = line(k, 2, c);
  const wrong = [line(k, 1, c), line(2 * k, 2, c), line(-k, 2, c), line(k, 2, -c)];
  return volFormula(`What is ${f(ofTwo([k, 2, 0], [k, 0, 2], [c, 0, 0]))} in polar coordinates?`, right, right, wrong, f('x^2 + y^2 = r^2'));
}

function volDisk(rng) {
  const [k, n, r] = [rng.int(1, 6), rng.int(1, 4), rng.int(1, 4)];
  const rule = `${lead(k)}r${n === 1 ? '' : `^${n}`}`;
  const top = 2 * k * r ** (n + 1);
  const wrong = [[top, 2 * n + 2], [top * r, n + 2], [top, 1], [2 * k * r ** n, 1]]; // prettier-ignore
  const why = `Inside, it's ${f(frac(k * r ** (n + 1), n + 1))}, and that times ${f(`2${PI}`)}. The factor ${f('r')} is in there already.`;
  return volPi(`What is ${f(twice([0, `2${PI}`], [0, r], rule, 'rt'))}?`, [top, n + 1], wrong, why);
}

function volHill(rng) {
  const [a, k] = [rng.int(1, 6), rng.pick([1, 1, 2, 3])];
  const top = k * a ** 4;
  const hill = f(`z = ${ofTwo([k * a * a, 0, 0], [-k, 2, 0], [-k, 0, 2])}`);
  const wrong = [[top, 1], [top, 4], [k * a ** 3, 3], [2 * top, 1]]; // prettier-ignore
  const why = `It ends at ${f(`r = ${a}`)}: ${f(`2${PI}${integralFrom(0, a)}(${k * a * a} - ${lead(k)}r^2) r \\, dr`)}.`;
  return volPi(`How much space is between the ground and the hill ${hill}?`, [top, 2], wrong, why);
}

function volRing(rng) {
  const [a, k] = [rng.int(1, 4), rng.int(1, 4)];
  const b = a + rng.int(1, 3);
  const top = k * (b ** 4 - a ** 4);
  const wrong = [[top, 1], [2 * k * (b ** 3 - a ** 3), 3], [k * b ** 4, 2], [k * (b * b - a * a), 1]]; // prettier-ignore
  const ask = `What's the double integral of ${f(ofTwo([k, 2, 0], [k, 0, 2]))} over the ring ${isBetween(a, 'r', b)}?`;
  return volPi(ask, [top, 2], wrong, `${f(`2${PI}${integralFrom(a, b)}${lead(k)}r^3 \\, dr`)}, with the factor ${f('r')}`);
}

function volSlice(rng) {
  const [m, r, k] = [rng.pick([2, 3, 4, 6]), rng.int(1, 6), rng.int(1, 5)];
  const ask = `What's the double integral of ${f(k)} over the part of a disk with ${isBetween(0, 'r', r)} and ${isBetween(0, 't', ofPi(1, m))}?`;
  const wrong = [[k * r * r, m], [k * r, m], [k * r * r, 1], [r * r, 2 * m + 1]]; // prettier-ignore
  return volPi(ask, [k * r * r, 2 * m], wrong, `${f(frac(r * r, 2))} from ${f('r')}, times the angle, times ${k}`);
}

function volEdge(rng) {
  const [a, up] = [rng.int(1, 9), rng.int(0, 1)];
  const [wave, other] = up ? ['sin', 'cos'] : ['cos', 'sin'];
  const wrong = [`r = ${2 * a}\\${other} t`, `r = ${inFront(a)}\\${wave} t`, `r = ${2 * a}`, `r = ${4 * a * a}\\${wave} t`];
  const ask = `What's the edge of the circle ${f(`x^2 + y^2 = ${2 * a}${up ? 'y' : 'x'}`)} in polar coordinates?`;
  return volFormula(ask, `r = ${2 * a}\\${wave} t`, `r = ${2 * a}${wave}(t)`, wrong, `${f(`r^2 = ${2 * a}r\\${wave} t`)}, and then divide by ${f('r')}.`);
}

function volBell(rng) {
  const [k, c, half] = [rng.int(2, 9), rng.int(0, 5), rng.int(0, 1)];
  const inside = c === 0 || half ? `-${k * k}x^2` : `-${k * k}(x - ${c})^2`;
  const bottom = half ? 2 * k : k;
  const root = `\\sqrt{${PI}}`;
  const known = f(`${integralFrom(`-${INF}`, INF)}e^{-x^2} \\, dx = ${root}`);
  const ask = `What is ${f(`${integralFrom(half ? 0 : `-${INF}`, INF)}e^{${inside}} \\, dx`)}? You know that ${known}.`;
  const under = (n) => `\\frac{${root}}{${n}}`;
  const wrong = [`${k}${root}`, under(k * k), `\\frac{${PI}}{${bottom}}`, root, under(k * k + k)];
  return volFormula(ask, under(bottom), `sqrt(pi)/${bottom}`, wrong, `The curve is ${k} times as narrow${half ? ', and this is only its right half' : ''}.`);
}

function volPetal(rng) {
  const [a, n] = [rng.int(1, 6), rng.int(2, 6)];
  const end = ofPi(1, 2 * n);
  const ask = `The curve ${f(`r = ${inFront(a)}\\cos ${n}t`)} has a petal from ${f(`t = -${end}`)} to ${f(`t = ${end}`)}. How large is its area?`;
  const wrong = [[a * a, 2 * n], [a * a, n], [a * a, 4], [a, 4 * n + 1]]; // prettier-ignore
  const why = `${f(`${frac(1, 2)}\\int r^2 \\, dt`)}, and the square of the cosine is ${f(frac(1, 2))} on average.`;
  return volPi(ask, [a * a, 4 * n], wrong, why);
}

function volBrick(rng) {
  const [a, b, c, k] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 4), rng.pick([1, 2, 4, 8])];
  const size = a * a * b * b * c * c;
  const tex = `${integralFrom(0, a)}${integralFrom(0, b)}${integralFrom(0, c)}${inFront(k)}xyz \\, dz \\, dy \\, dx`;
  const wrong = [[k * size, 1], [k * a * b * c, 1], [k * size, 4], [k * size, 2]]; // prettier-ignore
  const product = [k, ...[a, b, c].map((v) => frac(v * v, 2))].join(` ${DOT} `);
  return volIs(`What is ${f(tex)}?`, [k * size, 8], wrong, `Each letter gives half of the square of its limit: ${f(product)}.`);
}

function volBowl(rng) {
  const [k, h] = [rng.int(1, 5), rng.int(1, 5)];
  const top = k * h ** 4;
  const ask = `How much fits into the bowl ${f(`z = ${ofTwo([k, 2, 0], [k, 0, 2])}`)}, up to the height ${k * h * h}?`;
  const wrong = [[top, 1], [top, 4], [top, 3], [k * h ** 3, 1]]; // prettier-ignore
  const inside = f(`2${PI}${integralFrom(0, h)}(${k * h * h} - ${lead(k)}r^2) r \\, dr`);
  return volPi(ask, [top, 2], wrong, `The lid is a disk with the radius ${h}: ${inside}. It's half of a can.`);
}

function volCan(rng) {
  const [a, h, k] = [rng.int(1, 5), rng.int(1, 6), rng.int(1, 4)];
  const rule = f(`${RHO} = ${inFront(k)}z`);
  const ask = `A can has a radius of ${a} and a height of ${h}. Its density is ${rule}, where ${f('z')} is the height above its bottom. How large is its mass?`;
  const top = k * a * a * h * h;
  const wrong = [[top, 1], [k * a * a * h, 1], [k * a * h * h, 1], [top, 3]]; // prettier-ignore
  const layer = f(`${integralFrom(0, h)}${inFront(k)}z \\, dz = ${frac(k * h * h, 2)}`);
  return volPi(ask, [top, 2], wrong, `The bottom has the area ${f(`${inFront(a * a)}${PI}`)}, and ${layer}.`);
}

function volDrill(rng) {
  const [h, r] = [2 * rng.int(1, 9), rng.int(2, 30)];
  if (2 * r <= h) return volDrill(rng);
  const ask = `A hole is drilled through the middle of a ball with a radius of ${r} cm. The ring that's left is ${h} cm high. How large is its volume, in cm³?`;
  const wrong = [[4 * h ** 3, 3], [h * r * r, 1], [h ** 3, 3], [4 * r ** 3, 3]]; // prettier-ignore
  return volPi(ask, [h ** 3, 6], wrong, `It's ${f(`\\frac{${PI} h^3}{6}`)}, no matter how large the ball was.`);
}

function volShell(rng) {
  const a = rng.int(0, 4);
  const b = a + rng.int(1, 4);
  const what = a ? `the space between two spheres around the origin, with the radius ${a} and the radius ${b}` : `the volume of a ball with a radius of ${b}`;
  const top = 4 * (b ** 3 - a ** 3);
  const wrong = [[top, 1], [4 * (b - a) ** 3 + 4, 3], [4 * (b * b - a * a), 1], [top, 6]]; // prettier-ignore
  return volPi(`How large is ${what}?`, [top, 3], wrong, f(`4${PI}${integralFrom(a, b)}r^2 \\, dr`));
}

function volLayers(rng) {
  const [k, n, r] = [rng.int(1, 5), rng.pick([-2, -1, 1, 2, 3]), rng.int(1, 3)];
  const rule = n > 0 ? `${lead(k)}r${n === 1 ? '' : `^${n}`}` : `\\frac{${k}}{r${n === -1 ? '' : '^2'}}`;
  const [top, bottom] = [4 * k * r ** (n + 3), n + 3];
  const under = n === -2 ? k : `${lead(k)}r${n === -1 ? '' : `^${n + 2}`}`;
  const ask = `A ball has a radius of ${r}. At the distance ${f('r')} from its middle, its density is ${f(rule)}. How large is its mass?`;
  const wrong = [[top, 2 * bottom], [2 * top, 1], [top * 2, bottom + 2], [4 * k * r ** 3, 3]]; // prettier-ignore
  return volPi(ask, [top, bottom], wrong, `Layer by layer: ${f(`4${PI}${integralFrom(0, r)}${under} \\, dr`)}.`);
}

function volScoop(rng) {
  const [r, m] = [rng.int(1, 6), rng.pick([2, 3])];
  const top = (m === 2 ? 2 : 1) * r ** 3;
  const third = m === 3 ? [2 * top, 3] : [r ** 3, 3];
  const ask = `How large is the part of the ball ${f(`r ${LE} ${r}`)} where the angle from the z-axis is at most ${f(ofPi(1, m))}?`;
  const why = f(`2${PI} ${DOT} \\left(1 - \\cos ${ofPi(1, m)}\\right) ${DOT} ${frac(r ** 3, 3)}`);
  return volPi(ask, [top, 3], [[top, 1], [4 * r ** 3, 3], third, [top, 6]], why); // prettier-ignore
}

function volFar(rng) {
  const [p, q, s, r] = rng.pick(TRIOS);
  const [a, b, c] = [p, q, s].map((v) => v * rng.pick([1, -1]));
  const wrong = without([r * r, p + q + s, p * p + q * q, s], r);
  const why = f(`\\sqrt{${p * p} + ${q * q} + ${s * s}}`);
  return length(`How large is ${f('r')} in spherical coordinates, for the point ${f(`(${a}, ${b}, ${c})`)}?`, r, wrong, why);
}

function volJacobian(rng) {
  const [a, b, c, d] = nonzeros(rng, 5, 5, 5, 5);
  const right = a * d - b * c;
  if (right === 0) return volJacobian(rng);
  const line = (p, q) => ofLetters('uv', [[p, 1, 0], [q, 0, 1]]); // prettier-ignore
  const wrong = without([abs(a * d + b * c), abs(a * b - c * d), abs(a * d), abs(right) + 3], abs(right));
  const sum = f(`${a} ${DOT} ${inBrackets(d)} - ${inBrackets(b)} ${DOT} ${inBrackets(c)} = ${right}`);
  const why = `${sum}${right < 0 ? '. An area is never negative, so take away the sign.' : ''}`;
  return length(`${f(`x = ${line(a, b)}`)} and ${f(`y = ${line(c, d)}`)}. How many times larger does a small area get?`, abs(right), wrong, why);
}

function volEllipse(rng) {
  const [a, b] = [rng.int(2, 12), rng.int(2, 12)];
  if (a === b) return volEllipse(rng);
  const ellipse = f(`\\frac{x^2}{${a * a}} + \\frac{y^2}{${b * b}} ${LE} 1`);
  const wrong = [[a * a * b * b, 1], [a + b, 1], [2 * a * b, 1], [a * b, 4]]; // prettier-ignore
  return volPi(`How large is the area of the ellipse ${ellipse}?`, [a * b, 1], wrong, `It's a disk with the radius 1, stretched by ${a} and by ${b}.`);
}

function volBent(rng) {
  const [k, m, n] = [rng.int(1, 5), rng.int(1, 5), rng.pick([2, 3])];
  const size = n * k * m;
  const wrong = [`${lead(k * m)}u^${n}`, `${size}uv`, `${size + 1}u^${n}`, `${size}u^${n + 1}`];
  const why = f(`${n * k}u${n === 2 ? '' : '^2'} ${DOT} ${lead(m)}u - 0 ${DOT} ${lead(m)}v`);
  const ask = `${f(`x = ${lead(k)}u^${n}`)} and ${f(`y = ${lead(m)}uv`)}. What's the determinant for these new letters?`;
  return volFormula(ask, `${size}u^${n}`, `${size}u^${n}`, wrong, why);
}

function volUndo(rng) {
  const [a, b, c, d] = [rng.int(1, 5), nonzero(rng, -4, 4), rng.int(1, 5), nonzero(rng, -4, 4)];
  const size = abs(a * d - b * c);
  if (size < 2) return volUndo(rng);
  const fresh = `${f(`u = ${ofTwo([a, 1, 0], [b, 0, 1])}`)} and ${f(`v = ${ofTwo([c, 1, 0], [d, 0, 1])}`)}`;
  const ask = `The new letters are ${fresh}. Then ${f('dx \\, dy')} is ${f('du \\, dv')} times which number?`;
  const why = `The determinant of ${f('u')} and ${f('v')} has the size ${size}. That's the way back, so divide by it.`;
  return volIs(ask, [1, size], [[size, 1], [1, size + 1], [1, size * size], [2, size]], why); // prettier-ignore
}

function volWhich(rng) {
  const [r, k] = [rng.int(2, 9), rng.int(2, 9)];
  const corners = `${f('(0, 0)')}, ${f(`(${r}, 0)`)} and ${f(`(${r}, ${k})`)}`;
  const [right, what, why] = rng.pick([
    [0, `the function ${f(`e^{${k}x^2 + ${k}y^2}`)} over a disk around the origin with the radius ${r}`, 'The function and the region are both round.'],
    [0, `the function ${f(`x + ${k}`)} over the ring between the radius ${r} and the radius ${r + k}`, 'The ring becomes a rectangle.'],
    [1, `a solid that's above the bowl ${f(`z = ${k}x^2 + ${k}y^2`)} and below ${f(`z = ${r * k}`)}`, "It's round around an axis."],
    [1, `a can with the radius ${r} and the height ${k}, with a density that depends on the height`, "It's round around an axis."],
    [2, `a ball with the radius ${r}, with a density that depends on the distance from the middle`, 'Only the distance from the middle counts.'],
    [
      2,
      `the space between two spheres around the origin, with the radius ${r} and the radius ${r + k}`,
      'The distance from the middle goes from one number to another.',
    ],
    [3, `the function ${f(`${k}xy`)} over the triangle with the corners ${corners}`, 'All the sides are straight, and nothing is round.'],
    [3, `the function ${f(`x + ${k}y`)} over the region between ${f('y = x^2')} and ${f(`y = ${r}x`)}`, 'The borders are graphs of functions.'],
  ]);
  const start = right === 1 || right === 2 ? 'You integrate over' : 'You integrate';
  return { prompt: `${start} ${what}. What's the easiest choice?`, right: VOLUME_WAYS[right], wrong: VOLUME_WAYS.filter((_, i) => i !== right), why };
}

const [COS, SIN, INT, VEC, DEL] = ['\\cos', '\\sin', '\\int', '\\vec', '\\nabla'];
const FIELD_LEGS = [[3, 4, 5], [4, 3, 5], [5, 12, 13], [12, 5, 13], [8, 6, 10], [6, 8, 10], [8, 15, 17], [15, 8, 17]]; // prettier-ignore
/** [a, b, c] so that the curve (at, bt^2, ct^3) has the speed a + 3ct^2. */
const FIELD_CUBICS = [[6, 3, 1], [3, 3, 2], [2, 3, 3], [1, 3, 6], [6, 6, 4], [12, 6, 2], [24, 6, 1]]; // prettier-ignore
/** A height in meters, and how fast you are after it, with g = 10. */
const FIELD_DROPS = [['0.2', 2], ['0.8', 4], ['1.8', 6], ['3.2', 8], ['5', 10], ['7.2', 12], ['9.8', 14], ['12.8', 16], ['16.2', 18], ['20', 20], ['45', 30]]; // prettier-ignore
const FIELD_SIGNS = [
  ['divergence', 1, 'A source'],
  ['divergence', -1, 'A sink'],
  ['curl', 1, 'A whirl that turns counterclockwise'],
  ['curl', -1, 'A whirl that turns clockwise'],
];

const inTime = (...terms) => ofLetters('t', terms);
const tuple = (...parts) => `(${parts.join(', ')})`;
/** The integral along the path C. */
const alongC = `${INT}_C`;

/** A question whose answer is a list of two or three numbers. */
function fldAt(ask, right, wrong, why) {
  const bumped = right.map((_, i) => right.map((v, j) => v + (i === j ? 1 : 0)));
  const more = [...bumped, right.map((v) => v + 1), right.map((v) => v - 1)];
  return {
    prompt: `${ask} Answer as ${right.length === 2 ? '(x, y)' : '(x, y, z)'}.`,
    right: f(tuple(...right)),
    accept: [tuple(...right)],
    match: 'math',
    wrong: withoutPoint(wrong, right).map((w) => f(tuple(...w))),
    more: more.map((w) => f(tuple(...w))),
    why,
  };
}

function fldPlace(rng) {
  const [a, b, c, d, t] = [rng.int(1, 5), rng.int(2, 9), rng.int(1, 4), rng.int(1, 3), rng.int(2, 4)];
  const curve = tuple(inTime([a, 1]), inTime([b, 0], [-c, 1]), inTime([d, 2]));
  const wrong = [[a * t, b - c * t, 2 * d * t], [a, -c, 2 * d * t], [a * t, b + c * t, d * t * t], [a + t, b - c, d * t]]; // prettier-ignore
  return fldAt(
    `A drone is at ${f(curve)}. Where is it at ${f(`t = ${t}`)}?`,
    [a * t, b - c * t, d * t * t],
    wrong,
    `You put in ${t} for ${f('t')} in all three places.`,
  );
}

function fldVelocity(rng) {
  const [a, b, c, t] = [rng.int(1, 4), nonzero(rng, -6, 6), rng.int(1, 2), rng.int(1, 3)];
  const curve = tuple(inTime([a, 2]), inTime([b, 1]), inTime([c, 3]));
  const wrong = [[a * t * t, b * t, c * t ** 3], [2 * a, 0, 6 * c * t], [2 * a * t, b * t, 3 * c * t * t], [a * t, b, c * t * t]]; // prettier-ignore
  const why = `The derivative of each place: ${f(tuple(inTime([2 * a, 1]), b, inTime([3 * c, 2])))}`;
  return fldAt(`A point is at ${f(curve)}. What's its velocity at ${f(`t = ${t}`)}?`, [2 * a * t, b, 3 * c * t * t], wrong, why);
}

function fldAccel(rng) {
  const [a, b, c, t] = [rng.int(1, 3), rng.int(1, 6), nonzero(rng, -7, 7), rng.int(1, 3)];
  const curve = tuple(inTime([a, 3]), inTime([b, 2]), inTime([c, 1]));
  const wrong = [[3 * a * t * t, 2 * b * t, c], [6 * a * t, 2 * b, c], [3 * a * t, b, 0], [6 * a, 2 * b, 0]]; // prettier-ignore
  const why = `You take the derivative twice: ${f(tuple(inTime([6 * a, 1]), 2 * b, 0))}`;
  return fldAt(`A point is at ${f(curve)}. What's its acceleration at ${f(`t = ${t}`)}?`, [6 * a * t, 2 * b, 0], wrong, why);
}

function fldSpeed(rng) {
  const all = rng.pick(TRIOS);
  const [trio, size] = [all.slice(0, 3), all[3]];
  const k = rng.int(1, 3);
  const parts = trio.map((v) => k * v * rng.pick([1, -1]));
  const total = k * trio.reduce((p, q) => p + q);
  const wrong = [[total, 1], [k * k * size * size, 1], [k * size + 1, 1], [k * size - 1, 1]]; // prettier-ignore
  return volIs(
    `The velocity of a point is ${f(tuple(...parts))}. How fast is it?`,
    [k * size, 1],
    wrong,
    f(`${ROOT}{${parts.map((v) => v ** 2).join(' + ')}}`),
  );
}

function fldHelix(rng) {
  const legs = rng.pick(FIELD_LEGS);
  const k = rng.int(1, 3);
  const [r, h, s] = legs.map((v) => k * v);
  const ask = `How fast is a point on the helix ${f(`(${r}${COS} t, ${r}${SIN} t, ${h}t)`)}?`;
  return volIs(ask, [s, 1], [[r + h, 1], [r, 1], [h, 1], [s * s, 1]], `${f(`${ROOT}{${r}^2 + ${h}^2}`)}, at every time`); // prettier-ignore
}

function fldLine(rng) {
  const n = rng.int(2, 5);
  const a = [0, 0, 0].map(() => rng.int(-4, 4));
  const d = a.map(() => nonzero(rng, -3, 3));
  const b = a.map((v, i) => v + n * d[i]);
  const plus = (p, q, k = 1) => p.map((v, i) => v + k * q[i]);
  const ask = `A straight path goes from ${f(tuple(...a))} at ${f('t = 0')} to ${f(tuple(...b))} at ${f(`t = ${n}`)}. Where is it at ${f('t = 1')}?`;
  return fldAt(ask, plus(a, d), [d, plus(b, d, -1), plus(b, a, -1), plus(a, d, -1)], `One step is ${f(tuple(...d))}, and it's added to the start.`);
}

function fldSquare(rng) {
  const [t, p, k] = [rng.int(1, 6), rng.int(1, 6), rng.int(1, 3)];
  const b = 2 * k * t + p;
  const ask = `A point is at ${f(tuple('t', inTime([k, 2], [-b, 1])))}. At which time is its velocity at a right angle to the arrow ${f(`(${p}, 1)`)}?`;
  return volIs(ask, [t, 1], [[b, 2 * k], [b + p, 2 * k], [t + 1, 1], [b, k]], `The dot product has to be 0: ${f(`${p} + (${2 * k}t - ${b}) = 0`)}`); // prettier-ignore
}

function fldWay(rng) {
  const [x, y, z, size] = rng.pick(TRIOS);
  const t = rng.int(2, 9);
  const ask = `A point has the velocity ${f(tuple(x, y, z))} all the time. How long is its path from ${f('t = 0')} to ${f(`t = ${t}`)}?`;
  const wrong = [[(x + y + z) * t, 1], [size, 1], [size + t, 1], [size * size * t, 1]]; // prettier-ignore
  return volIs(ask, [size * t, 1], wrong, `The speed is ${size}, and it goes on for ${t} units of time.`);
}

function fldTurns(rng) {
  const [r, h, s] = rng.pick(FIELD_LEGS);
  const n = rng.int(1, 4);
  const ask = `How long is the helix ${f(`(${r}${COS} t, ${r}${SIN} t, ${h}t)`)} from ${f('t = 0')} to ${f(`t = ${2 * n}${PI}`)}?`;
  const wrong = [[2 * n * r, 1], [n * s, 1], [2 * n * (r + h), 1], [2 * n * h, 1]]; // prettier-ignore
  return volPi(ask, [2 * n * s, 1], wrong, `The speed is ${f(`${ROOT}{${r}^2 + ${h}^2} = ${s}`)} all the time.`);
}

function fldCubic(rng) {
  const [a, b, c] = rng.pick(FIELD_CUBICS);
  const t = rng.int(1, 3);
  const ask = `How long is the curve ${f(tuple(inTime([a, 1]), inTime([b, 2]), inTime([c, 3])))} from ${f('t = 0')} to ${f(`t = ${t}`)}?`;
  const wrong = [[a + 3 * c * t * t, 1], [a * t + b * t * t + c * t ** 3, 1], [a * t + 3 * c * t ** 3, 1], [a * t, 1]]; // prettier-ignore
  return volIs(ask, [a * t + c * t ** 3, 1], wrong, `Below the root there's a square, so the speed is ${f(inTime([a, 0], [3 * c, 2]))}.`);
}

function fldThread(rng) {
  const [a, b, c] = rng.pick(FIELD_LEGS);
  const [n, k] = [rng.int(1, 4), rng.int(1, 3)];
  const [around, up, right] = [a * k, b * k * n, c * k * n];
  const turns = n === 1 ? 'once' : `${n} times`;
  const tube = `A thread winds around a tube ${turns} and climbs ${up} cm evenly on the way. The tube has a circumference of ${around} cm.`;
  const wrong = [[around * n + up, 1], [around * n, 1], [right + n, 1], [right - 1, 1]]; // prettier-ignore
  return volIs(`${tube} How long is the thread, in cm?`, [right, 1], wrong, `You roll it out flat: a right triangle with the sides ${around * n} and ${up}`);
}

function fldCircle(rng) {
  const [a, b] = [rng.int(2, 9), rng.int(1, 6)];
  const wrong = [[a, b], [2 * b, a], [b * b, a * a], [b, 2 * a]]; // prettier-ignore
  return volIs(`A circle has the radius ${f(frac(a, b))}. What's its curvature?`, [b, a], wrong, "It's 1 divided by the radius.");
}

function fldBend(rng) {
  const [a, h, k] = [nonzero(rng, -6, 6), nonzero(rng, -5, 5), rng.int(-5, 5)];
  const inside = `(x ${h > 0 ? '-' : '+'} ${abs(h)})^2`;
  const tail = k === 0 ? '' : ` ${k < 0 ? '-' : '+'} ${abs(k)}`;
  const size = abs(a);
  const ask = `What's the curvature of ${f(`y = ${lead(a)}${inside}${tail}`)} at the point ${f(tuple(h, k))}?`;
  return volIs(ask, [2 * size, 1], [[size, 1], [1, 2 * size], [4 * size, 1], [size, 2]], `The slope is 0 there, so only ${f(`|y''| = ${2 * size}`)} is left.`); // prettier-ignore
}

function fldCoil(rng) {
  const [r, h] = [rng.int(1, 6), rng.int(1, 6)];
  const below = r * r + h * h;
  const ask = `What's the curvature of the helix ${f(`(${lead(r)}${COS} t, ${lead(r)}${SIN} t, ${lead(h)}t)`)}?`;
  const why = `The acceleration has the length ${r} and points to the axis, and the speed squared is ${f(`${r}^2 + ${h}^2 = ${below}`)}.`;
  return volIs(ask, [r, below], [[1, r], [h, below], [1, r + h], [below, r]], why); // prettier-ignore
}

function fldSide(rng) {
  const [v, a, k] = [rng.pick([10, 12, 15, 20, 24, 30]), rng.int(2, 9), rng.int(1, 3)];
  const radius = 10 * a * k;
  const ask = `A car goes through a bend with a radius of ${radius} m, at ${v} m/s. How large is its acceleration to the side, in m/s²?`;
  const wrong = [[v, radius], [radius, v], [v * v, 2 * radius], [2 * v, radius]]; // prettier-ignore
  return volIs(ask, [v * v, radius], wrong, f(`\\frac{v^2}{R} = \\frac{${v * v}}{${radius}}`));
}

function fldAlong(rng) {
  const [p, q, s] = rng.pick(FIELD_LEGS);
  const [a, b] = [rng.int(1, 9), rng.int(1, 9)];
  const [dot, cross] = [p * a + q * b, abs(p * b - q * a)];
  const ask = `At one moment, the velocity is ${f(tuple(p, q))} and the acceleration is ${f(tuple(a, b))}. By how much does the speed grow per unit of time?`;
  const why = `It's the part along the way: ${f(`\\frac{${p} ${DOT} ${a} + ${q} ${DOT} ${b}}{${s}}`)}`;
  return volIs(ask, [dot, s], [[dot, 1], [cross, s], [a + b, 1], [dot, s * s]], why); // prettier-ignore
}

function fldWire(rng) {
  const [p, q, s] = rng.pick(FIELD_LEGS.slice(0, 6));
  const [a, b] = [rng.int(1, 5), rng.int(1, 5)];
  const end = a * p + b * q;
  const ask = `What is ${f(`${alongC} (${ofTwo([a, 1, 0], [b, 0, 1])}) \\, ds`)} along the straight way from ${f('(0, 0)')} to ${f(tuple(p, q))}?`;
  const why = `With ${f(`(${p}t, ${q}t)`)}, it's ${f(`${integralFrom(0, 1)}${end}t ${DOT} ${s} \\, dt`)}.`;
  return volIs(ask, [end * s, 2], [[end, 2], [end * s, 1], [end, 1], [(a + b) * s, 2]], why); // prettier-ignore
}

function fldArch(rng) {
  const [k, r] = [rng.int(1, 6), rng.int(1, 6)];
  const ask = `C is the upper half of the circle around the origin with the radius ${r}. What is ${f(`${alongC} ${lead(k)}y \\, ds`)}?`;
  const wrong = [[2 * k * r, 1], [k * r * r, 1], [4 * k * r * r, 1], [k * r, 1]]; // prettier-ignore
  return volIs(ask, [2 * k * r * r, 1], wrong, `${f(`${integralFrom(0, PI)}${lead(k * r)}${SIN} t ${DOT} ${r} \\, dt`)}, and the integral of the sine is 2.`);
}

function fldMean(rng) {
  const [a, b, c] = [nonzero(rng, -4, 4), rng.int(1, 5), rng.int(12, 25)];
  const [m, n, d, e] = [rng.int(-2, 2), rng.int(-1, 3), rng.int(1, 3), rng.int(1, 3)];
  const at = ([x, y]) => a * x + b * y + c;
  const [start, end] = [[m - d, n - e], [m + d, n + e]]; // prettier-ignore
  const way = `A straight wire goes from ${f(tuple(...start))} to ${f(tuple(...end))}.`;
  const ask = `${way} Its temperature is ${f(ofTwo([a, 1, 0], [b, 0, 1], [c, 0, 0]))}, in degrees. What's the average temperature on the wire?`;
  const wrong = [[at(start), 1], [at(end), 1], [at(start) + at(end), 1], [c, 1]]; // prettier-ignore
  return volIs(ask, [at([m, n]), 1], wrong, `It grows evenly, so it's the value in the middle, at ${f(tuple(m, n))}.`);
}

function fldArrow(rng) {
  const [a, b, x, y] = [nonzero(rng, -5, 5), nonzero(rng, -4, 4), nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const field = tuple(ofTwo([1, 1, 1], [a, 0, 0]), ofTwo([b, 1, 0], [-1, 0, 1]));
  const wrong = [[b * x - y, x * y + a], [x + y + a, b * x - y], [x * y + a, b * x + y], [x * y - a, b * y - x]]; // prettier-ignore
  const why = `You put in ${x} for ${f('x')} and ${y} for ${f('y')}.`;
  return fldAt(`Which arrow does the field ${f(field)} have at the point ${f(tuple(x, y))}?`, [x * y + a, b * x - y], wrong, why);
}

function fldUphill(rng) {
  const [a, b, x, y] = [rng.int(1, 4), nonzero(rng, -4, 4), nonzero(rng, -4, 4), nonzero(rng, -4, 4)];
  const slope = 2 * a * x + b * y;
  const ask = `Which arrow does the gradient field of ${f(`f = ${ofTwo([a, 2, 0], [b, 1, 1])}`)} have at the point ${f(tuple(x, y))}?`;
  const wrong = [[b * x, slope], [2 * a * x, b * x], [2 * a * x + b, b], [a * x * x, b * x * y]]; // prettier-ignore
  return fldAt(ask, [slope, b * x], wrong, f(`(${ofTwo([2 * a, 1, 0], [b, 0, 1])}, ${lead(b)}x)`));
}

function fldSteady(rng) {
  const [p, q, x, y] = [nonzero(rng, -6, 6), rng.int(1, 6), rng.int(-3, 3), rng.int(-3, 3)];
  const dx = nonzero(rng, -5, 5);
  let dy = p * dx > 0 ? rng.int(1, 5) : 7;
  if (p * dx + q * dy === 0) dy += 1;
  const work = p * dx + q * dy;
  const way = `the straight way from ${f(tuple(x, y))} to ${f(tuple(x + dx, y + dy))}`;
  const wrong = [[p * dx - q * dy, 1], [p * dy + q * dx, 1], [p * (x + dx) + q * (y + dy), 1], [dx + dy, 1], [-work, 1]]; // prettier-ignore
  const why = `The way is ${f(tuple(dx, dy))}, so it's ${f(`${p} ${DOT} ${inBrackets(dx)} + ${q} ${DOT} ${dy}`)}.`;
  return volIs(`The force is ${f(tuple(p, q))} everywhere. How much work does it do on ${way}?`, [work, 1], wrong, why);
}

function fldCurved(rng) {
  const [a, b, t] = [rng.int(1, 6), rng.int(1, 6), rng.int(1, 3)];
  const cube = t ** 3;
  const ask = `How much work does the field ${f(`(${lead(a)}y, ${lead(b)}x)`)} do along ${f('(t, t^2)')} from ${f('t = 0')} to ${f(`t = ${t}`)}?`;
  const wrong = [[(a + b) * cube, 3], [(a + b) * cube, 1], [(a + 2 * b) * cube, 1], [(2 * a + b) * cube, 3]]; // prettier-ignore
  return volIs(ask, [(a + 2 * b) * cube, 3], wrong, `The velocity is ${f('(1, 2t)')}, so it's ${f(`${integralFrom(0, t)}${a + 2 * b}t^2 \\, dt`)}.`);
}

function fldWhirl(rng) {
  const [k, r] = [rng.int(1, 6), rng.int(1, 6)];
  const way = rng.pick([1, -1]);
  const word = way > 0 ? 'counterclockwise' : 'clockwise';
  const ask = `What does the field ${f(`(-${lead(k)}y, ${lead(k)}x)`)} give along the circle around the origin with the radius ${r}, once ${word}?`;
  const wrong = [[-way * 2 * k * r * r, 1], [way * 2 * k * r, 1], [way * k * r * r, 1], [way * 4 * k * r * r, 1]]; // prettier-ignore
  const why = `The arrows lie along the circle and have the length ${k * r}, and the way is ${f(ofPi(2 * r, 1))} long.${way > 0 ? '' : ' You go against them.'}`;
  return volPi(ask, [way * 2 * k * r * r, 1], wrong, why);
}

function fldCorner(rng) {
  let [a, x, y] = [rng.int(1, 6), rng.int(1, 6), rng.int(1, 6)];
  let b = a + rng.int(1, 5);
  if (rng.int(0, 1)) [a, b] = [b, a];
  const ground = rng.int(0, 1) === 0;
  const [right, other] = ground ? [b, a] : [a, b];
  const [first, then] = ground ? [y, x] : [x, y];
  const way = `straight from ${f('(0, 0)')} to ${f(ground ? tuple(x, 0) : tuple(0, y))} and then straight to ${f(tuple(x, y))}`;
  const wrong = [[other * x * y, 1], [(a + b) * x * y, 1], [(a + b) * x * y, 2], [right * (x + y), 1]]; // prettier-ignore
  const why = `The first piece gives nothing. On the second one, it's ${f(`${right} ${DOT} ${first} ${DOT} ${then}`)}.`;
  return volIs(`What is ${f(`${alongC} ${lead(a)}y \\, dx + ${lead(b)}x \\, dy`)}, ${way}?`, [right * x * y, 1], wrong, why);
}

function fldLoop(rng) {
  const a = nonzero(rng, -9, 12);
  let b = nonzero(rng, -9, 12);
  if (a === b) b = a === -3 ? 2 : a + 3;
  const ask = `A field gives ${a} along one way from A to B, and ${b} along another one. What does it give if you go to B on the first way and come back on the second one?`;
  return volIs(ask, [a - b, 1], [[a + b, 1], [b - a, 1], [a * b, 1], [a, 1], [b, 1]], `Backward, the sign changes: ${f(`${a} - ${inBrackets(b)}`)}`); // prettier-ignore
}

function fldEnds(rng) {
  const [a, b] = [rng.int(1, 3), nonzero(rng, -5, 5)];
  let [x, y] = [rng.int(0, 3), rng.int(0, 3)];
  const [u, v] = [rng.int(1, 4), rng.int(1, 4)];
  const at = (p, q) => a * p * p * q + b * p;
  if (at(u, v) === at(x, y)) [x, y] = [u, v + 1];
  const [start, end] = [at(x, y), at(u, v)];
  const path = `along a winding path from ${f(tuple(x, y))} to ${f(tuple(u, v))}`;
  const ask = `The height is ${f(`f = ${ofTwo([a, 2, 1], [b, 1, 0])}`)}. What is ${f(`${alongC} ${DEL} f ${DOT} d${VEC}{r}`)} ${path}?`;
  const wrong = [[start - end, 1], [end + start, 1], [end, 1], [end - start + b, 1]]; // prettier-ignore
  return volIs(ask, [end - start, 1], wrong, `Only the ends count: ${f(`${end} - ${inBrackets(start)}`)}`);
}

function fldWhich(rng) {
  const [a, b, c] = [rng.int(2, 6), rng.int(1, 5), rng.int(1, 5)];
  const n = rng.int(1, 3);
  const good = [
    tuple(ofTwo([a, 0, 1], [b, 1, 0]), ofTwo([a, 1, 0], [c, 0, 1])),
    tuple(ofTwo([n + 1, n, 1]), ofTwo([1, n + 1, 0], [c, 0, 0])),
    tuple(ofTwo([b, 0, 2]), ofTwo([2 * b, 1, 1])),
  ];
  const bad = [
    tuple(ofTwo([-a, 0, 1]), ofTwo([a, 1, 0])),
    tuple(ofTwo([a, 0, 1], [b, 1, 0]), ofTwo([a + 1, 1, 0])),
    tuple(ofTwo([b, 0, 2]), ofTwo([b, 1, 1])),
    tuple(ofTwo([c, 1, 1]), ofTwo([c, 0, 1])),
  ];
  const why = `You compare crosswise: ${f('P_y')} and ${f('Q_x')} have to be the same.`;
  return { prompt: 'Which of these fields has a potential?', right: f(rng.pick(good)), wrong: bad.map(f), why };
}

function fldMatch(rng) {
  const [m, k, c] = [rng.int(1, 3), rng.int(1, 6), nonzero(rng, -5, 5)];
  const a = k * (m + 1);
  const field = tuple(ofTwo([a, m, 1]), `k${ofTwo([1, m + 1, 0])} ${c < 0 ? '-' : '+'} ${ofTwo([abs(c), 0, 1])}`);
  const why = `${f(`P_y = ${ofTwo([a, m, 0])}`)} has to be the same as ${f(`Q_x = ${m + 1}k${ofTwo([1, m, 0])}`)}.`;
  return volIs(`For which ${f('k')} does the field ${f(field)} have a potential?`, [k, 1], [[a, 1], [a * (m + 1), 1], [a, m + 2], [k + 1, 1]], why); // prettier-ignore
}

function fldHill(rng) {
  const [a, b, c] = [nonzero(rng, -4, 4), nonzero(rng, -6, 6), nonzero(rng, -4, 4)];
  const field = tuple(ofTwo([2 * a, 1, 0], [b, 0, 1]), ofTwo([b, 1, 0], [2 * c, 0, 1]));
  const hill = (p, q, r) => ofTwo([p, 2, 0], [q, 1, 1], [r, 0, 2]);
  const wrong = [hill(a, 2 * b, c), hill(2 * a, b, 2 * c), hill(a, -b, c), hill(a, b, 0), hill(a, b, -c)];
  const why = `The first part gives ${f(ofTwo([a, 2, 0], [b, 1, 1]))}, and ${f(ofTwo([c, 0, 2]))} is still missing.`;
  return volFormula(`Which potential does the field ${f(field)} have, if it's 0 at the origin?`, hill(a, b, c), hill(a, b, c), wrong, why);
}

function fldHillSpace(rng) {
  const [a, b, c] = [rng.int(1, 5), nonzero(rng, -4, 4), nonzero(rng, -5, 5)];
  const field = tuple(ofThree([a, 0, 1, 1], [c, 0, 0, 0]), ofThree([a, 1, 0, 1], [2 * b, 0, 1, 0]), ofThree([a, 1, 1, 0]));
  const hill = (p, q, r) => ofThree([p, 1, 1, 1], [q, 0, 2, 0], [r, 1, 0, 0]);
  const wrong = [hill(3 * a, b, c), hill(a, 2 * b, c), hill(a, b, 0), hill(a, -b, c), hill(a, b, -c)];
  const why = `${f(ofThree([a, 1, 1, 1]))} is behind all three parts, but it counts only once.`;
  return volFormula(`Which potential does the field ${f(field)} have, if it's 0 at the origin?`, hill(a, b, c), hill(a, b, c), wrong, why);
}

function fldSlide(rng) {
  const [height, v] = rng.pick(FIELD_DROPS);
  const word = rng.pick(['slide', 'track', 'ramp']);
  const start = `You start from rest and go down a ${word} that's ${height} m high, without friction.`;
  const ask = `${start} How fast are you at the bottom, in m/s? Use ${f('g = 10')} m/s².`;
  const why = `${f(`v = ${ROOT}{2gh} = ${ROOT}{${v * v}}`)}, whatever the ${word} looks like`;
  return volIs(ask, [v, 1], [[v * v, 2], [v, 2], [v * v, 1], [v + 2, 1]], why); // prettier-ignore
}

function fldSpring(rng) {
  const [k, x] = [rng.int(1, 12), rng.int(2, 6)];
  const start = `A spring pulls back with the force ${f(`-${lead(k)}x`)}, in newtons, with ${f('x')} in meters.`;
  const ask = `${start} How much energy, in joules, is in it at ${f(`x = ${x}`)}?`;
  return volIs(ask, [k * x * x, 2], [[k * x, 1], [k * x * x, 1], [k * x, 2], [k * k * x, 2]], f(`${integralFrom(0, x)}${lead(k)}x \\, dx`)); // prettier-ignore
}

function fldForce(rng) {
  const [a, b, x, y] = [nonzero(rng, -3, 3), nonzero(rng, -4, 4), nonzero(rng, -3, 3), nonzero(rng, -3, 3)];
  const [p, q] = [2 * a * x + b * y, b * x];
  const ask = `The potential energy is ${f(`U = ${ofTwo([a, 2, 0], [b, 1, 1])}`)}. Which force acts at the point ${f(tuple(x, y))}?`;
  const wrong = [[p, q], [-q, -p], [-p, q], [-2 * a * x, -q]]; // prettier-ignore
  return fldAt(ask, [0 - p, 0 - q], wrong, `The force is ${f(`-${DEL} U`)}, so it points to where the energy is smaller.`);
}

/** The four numbers of a field (ax + by, cx + dy) whose divergence and curl aren't 0. */
function fourOf(rng) {
  const [a, b, c, d] = [0, 0, 0, 0].map(() => nonzero(rng, -7, 7));
  const other = (n, not) => (n !== not ? n : n + (n === -1 ? 2 : 1));
  return [a, b, other(c, b), other(d, -a)];
}
const evenField = (a, b, c, d) => tuple(ofTwo([a, 1, 0], [b, 0, 1]), ofTwo([c, 1, 0], [d, 0, 1]));

function fldDiv(rng) {
  const [a, b, c, d] = fourOf(rng);
  const wrong = [[c - b, 1], [b + c, 1], [a - d, 1], [a + b + c + d, 1], [a * d, 1]]; // prettier-ignore
  return volIs(`What's the divergence of ${f(evenField(a, b, c, d))}?`, [a + d, 1], wrong, `${f('P_x + Q_y')}: ${f(`${a} + ${inBrackets(d)}`)}`);
}

function fldCurl(rng) {
  const [a, b, c, d] = fourOf(rng);
  const wrong = [[a + d, 1], [b - c, 1], [b + c, 1], [a - d, 1]]; // prettier-ignore
  return volIs(`What's the curl of ${f(evenField(a, b, c, d))}, as a number?`, [c - b, 1], wrong, `${f('Q_x - P_y')}: ${f(`${c} - ${inBrackets(b)}`)}`);
}

function fldDivAt(rng) {
  const [a, b, c, x, y, z] = [0, 0, 0, 0, 0, 0].map(() => rng.int(1, 5));
  const field = tuple(ofThree([a, 1, 1, 0]), ofThree([b, 0, 1, 1]), ofThree([c, 1, 0, 1]));
  const wrong = [[a * x + b * y + c * z, 1], [a * x * y + b * y * z + c * x * z, 1], [a + b + c, 1], [a * y + b * z, 1]]; // prettier-ignore
  const why = f(ofThree([a, 0, 1, 0], [b, 0, 0, 1], [c, 1, 0, 0]));
  return volIs(`What's the divergence of ${f(field)} at the point ${f(tuple(x, y, z))}?`, [a * y + b * z + c * x, 1], wrong, why);
}

function fldDivRule(rng) {
  const [a, b] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  const answer = (p, q) => ofTwo([p, 1, 1], [q, 0, 1]);
  const right = answer(2 * a, 2 * b);
  const wrong = [answer(a, b), answer(2 * a, b), answer(2 * a, -2 * b), ofTwo([-a, 2, 0]), ofTwo([a, 2, 0], [2 * b, 0, 1])];
  const why = `${f(ofTwo([2 * a, 1, 1]))} from the first part, and ${f(ofTwo([2 * b, 0, 1]))} from the second one`;
  return volFormula(`What's the divergence of ${f(tuple(ofTwo([a, 2, 1]), ofTwo([b, 0, 2])))}?`, right, right, wrong, why);
}

function fldCurlAt(rng) {
  let [a, b, c] = [rng.int(1, 6), rng.int(1, 6), rng.int(1, 6)];
  if (a === b && b === c) c = a + 1;
  const [x, y, z] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)];
  const field = tuple(ofThree([a, 0, 1, 1]), ofThree([b, 1, 0, 1]), ofThree([c, 1, 1, 0]));
  const right = [(c - b) * x, (a - c) * y, (b - a) * z];
  const wrong = [right.map((v) => 0 - v), [right[0], -right[1], right[2]], [(c + b) * x, (a + c) * y, (b + a) * z], [c - b, a - c, b - a]]; // prettier-ignore
  const why = `${f('(R_y - Q_z, P_z - R_x, Q_x - P_y)')}, where the first part is ${f(`${c}x - ${b}x`)}.`;
  return fldAt(`What's the curl of ${f(field)} at the point ${f(tuple(x, y, z))}?`, right, wrong, why);
}

function fldWheel(rng) {
  const w = rng.int(1, 25);
  const way = rng.pick([1, -1]);
  const field = way > 0 ? `(-${lead(w)}y, ${lead(w)}x)` : `(${lead(w)}y, -${lead(w)}x)`;
  const wrong = [[way * w, 1], [-2 * way * w, 1], [w * w, 1], [-way * w, 1]]; // prettier-ignore
  const why = "It's twice the angular speed, with a minus if it turns clockwise.";
  return volIs(`The velocity field of a turning disk is ${f(field)}. What's its curl, as a number?`, [2 * way * w, 1], wrong, why);
}

function fldSign(rng) {
  const [name, sign, right] = rng.pick(FIELD_SIGNS);
  const n = sign * rng.int(1, 40);
  const why =
    name === 'divergence'
      ? "The divergence says how much is added there: with a plus it's a source, and with a minus it's a sink."
      : 'The curl says how a small wheel turns there: with a plus counterclockwise, and with a minus clockwise.';
  const wrong = FIELD_SIGNS.map(([, , text]) => text).filter((text) => text !== right);
  return { prompt: `The ${name} of a field in the plane is ${f(String(n))} at a point. What's there for sure?`, right, wrong, why };
}

const OINT = '\\oint';
const ANGLE_FIELD = '\\left(\\frac{-y}{x^2 + y^2}, \\frac{x}{x^2 + y^2}\\right)';
/** [a, b, s] so that the plane z = ax + by is s times as large as the floor below it. */
const FLOW_ROOFS = [[2, 2, 3], [4, 8, 9], [8, 4, 9], [12, 12, 17], [6, 18, 19], [18, 6, 19]]; // prettier-ignore
const FLOW_THEOREMS = ["Green's theorem", "Stokes' theorem", "Gauss's theorem", 'The theorem about gradients'];
const FLOW_JOBS = [
  [0, 'a loop in the plane into an integral over the flat region inside'],
  [0, 'a walk around a flat field on the ground into a sum of all the small wheels in it'],
  [0, 'the area of a flat region into an integral along its edge'],
  [1, 'a loop in space into an integral over a surface that has this loop as its edge'],
  [1, 'the flux of a curl through a dome into an integral along the edge of the dome'],
  [1, 'the way around a bent wire into a flux through the soap film in it'],
  [2, 'the flux out of a closed surface into an integral over the solid inside'],
  [2, 'the flux through all six sides of a box into one integral over the box'],
  [2, 'a sum of all the sources in a ball into what flows out of the sphere around it'],
  [3, 'the way along a curve through the field of a hill into a difference of two heights'],
  [3, 'the work of a field with a potential into the values at the two ends'],
];
const ofUV = (...terms) => ofLetters('uv', terms);

function wayRound(rng) {
  const way = rng.pick([1, 1, -1]);
  return [way, way > 0 ? 'counterclockwise' : 'clockwise'];
}

function flwWind(rng) {
  const [p, q, a] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6), rng.int(1, 6)];
  let b = rng.int(0, 6);
  if (p * b === q * a) b += 1;
  const ask = `The wind is ${f(tuple(p, q))} everywhere, and you walk along a straight fence from ${f('(0, 0)')} to ${f(tuple(a, b))}. How much wind crosses it from your left to your right?`;
  const wrong = [[q * a - p * b, 1], [p * a + q * b, 1], [p * b + q * a, 1], [p + q, 1]]; // prettier-ignore
  return volIs(ask, [p * b - q * a, 1], wrong, f(`P \\, dy - Q \\, dx = ${p} ${DOT} ${b} - ${inBrackets(q)} ${DOT} ${a}`));
}

function flwTurn(rng) {
  const [a, b] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const side = rng.pick(['right', 'left']);
  const right = side === 'right' ? [b, -a] : [-b, a];
  const why = `To the ${side}, ${f('(dx, dy)')} becomes ${f(side === 'right' ? '(dy, -dx)' : '(-dy, dx)')}.`;
  return fldAt(`You turn the arrow ${f(tuple(a, b))} by a quarter to the ${side}. What comes out?`, right, [[-right[0], -right[1]], [b, a], [-a, -b], [a, -b]], why); // prettier-ignore
}

function flwRound(rng) {
  const [k, r] = [rng.int(1, 6), rng.int(1, 6)];
  const ask = `How much of the field ${f(`(${lead(k)}x, ${lead(k)}y)`)} flows out of the circle around the origin with the radius ${r}?`;
  const why = `The arrows point straight out and have the length ${k * r}, and the circle is ${f(ofPi(2 * r, 1))} long.`;
  return volPi(ask, [2 * k * r * r, 1], [[2 * k * r, 1], [k * r * r, 1], [4 * k * r * r, 1], [k * r, 1]], why); // prettier-ignore
}

function flwInside(rng) {
  const a = rng.int(1, 6);
  let b = rng.int(1, 6);
  const [x, y] = [nonzero(rng, -4, 4), rng.int(1, 4)];
  if (2 * b === a) b += 1;
  const ask = `Which number does Green's theorem add up at the point ${f(tuple(x, y))} for the field ${f(tuple(ofTwo([a, 1, 1]), ofTwo([b, 2, 0])))}?`;
  const wrong = [[(2 * b + a) * x, 1], [(a - 2 * b) * x, 1], [(b - a) * x, 1], [a * y, 1]]; // prettier-ignore
  return volIs(ask, [(2 * b - a) * x, 1], wrong, f(`Q_x - P_y = ${2 * b}x - ${lead(a)}x`));
}

function flwBox(rng) {
  const a = nonzero(rng, -6, 6);
  let b = nonzero(rng, -6, 6);
  const [w, h] = [rng.int(1, 6), rng.int(1, 6)];
  if (a === b) b = -a;
  const [way, word] = wayRound(rng);
  const total = way * (b - a) * w * h;
  const ask = `What does the field ${f(`(${lead(a)}y, ${lead(b)}x)`)} give once around the rectangle from ${f('(0, 0)')} to ${f(tuple(w, h))}, ${word}?`;
  const wrong = [[-total, 1], [way * (a + b) * w * h, 1], [way * (b - a) * (w + h), 1], [way * (b - a), 1]]; // prettier-ignore
  const why = `The curl is ${f(`${b} - ${inBrackets(a)} = ${b - a}`)} everywhere, and the area is ${w * h}.${way > 0 ? '' : ' Clockwise, the sign changes.'}`;
  return volIs(ask, [total, 1], wrong, why);
}

function flwDisk(rng) {
  const a = nonzero(rng, -5, 5);
  let b = nonzero(rng, -5, 5);
  const r = rng.int(1, 6);
  if (a === b) b = -a;
  const [way, word] = wayRound(rng);
  const total = way * (b - a) * r * r;
  const ask = `What does the field ${f(`(${lead(a)}y, ${lead(b)}x)`)} give along the circle around the origin with the radius ${r}, once ${word}?`;
  const wrong = [[-total, 1], [way * (a + b) * r * r, 1], [2 * way * (b - a) * r, 1], [way * (b - a), 1]]; // prettier-ignore
  const why = `The curl is ${f(`${b} - ${inBrackets(a)} = ${b - a}`)} everywhere, and the area is ${f(ofPi(r * r, 1))}.${way > 0 ? '' : ' Clockwise, the sign changes.'}`;
  return volPi(ask, [total, 1], wrong, why);
}

function flwRing(rng) {
  const [k, r, d] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 3)];
  const big = r + d;
  const part = big * big - r * r;
  const ring = `A ring around the origin has the inner radius ${r} and the outer radius ${big}. You walk along its whole edge, with the ring always on your left.`;
  const wrong = [[2 * k * (big * big + r * r), 1], [2 * k * big * big, 1], [k * part, 1], [2 * k * d * d, 1]]; // prettier-ignore
  const why = `The curl is ${2 * k}, and the area of the ring is ${f(`${big * big}${PI} - ${lead(r * r)}${PI}`)}.`;
  return volPi(`${ring} What does the field ${f(`(-${lead(k)}y, ${lead(k)}x)`)} give?`, [2 * k * part, 1], wrong, why);
}

function flwWinding(rng) {
  const m = rng.int(1, 6);
  let n = rng.int(1, 6);
  if (m === n) n = m + 1;
  const times = (k) => (k === 1 ? 'once' : `${k} times`);
  const loop = `A loop runs ${times(m)} around the origin counterclockwise and then ${times(n)} clockwise.`;
  const wrong = [[2 * (m + n), 1], [m - n, 1], [2 * (n - m), 1], [2 * m, 1]]; // prettier-ignore
  return volPi(
    `${loop} What does the field ${f(ANGLE_FIELD)} give along it?`,
    [2 * (m - n), 1],
    wrong,
    `Each time around gives ${f(ofPi(2, 1))}, with a minus if it's clockwise.`,
  );
}

function flwGrow(rng) {
  const a = rng.int(1, 5);
  let b = rng.int(1, 5);
  const [w, h] = [rng.int(1, 4), rng.int(1, 5)];
  if (2 * b === a) b += 1;
  const k = 2 * b - a;
  const curl = ofTwo([k, 1, 0]);
  const ask = `What does the field ${f(tuple(ofTwo([a, 1, 1]), ofTwo([b, 2, 0])))} give once around the rectangle from ${f('(0, 0)')} to ${f(tuple(w, h))}, counterclockwise?`;
  const wrong = [[k * w * w * h, 1], [k * w * h, 1], [(2 * b + a) * w * w * h, 2], [-k * w * w * h, 2]]; // prettier-ignore
  return volIs(ask, [k * w * w * h, 2], wrong, `The curl is ${f(curl)}, so it's ${f(`${h} ${DOT} ${integralFrom(0, w)}${curl} \\, dx`)}.`);
}

function flwCorners(rng) {
  const [a, b, c] = [rng.int(1, 8), rng.int(0, 5), rng.int(0, 6)];
  let d = rng.int(2, 8);
  if (a * d <= b * c) d += b * c;
  const size = a * d - b * c;
  const ask = `What's the area of the triangle with the corners ${f('(0, 0)')}, ${f(tuple(a, b))} and ${f(tuple(c, d))}?`;
  const wrong = [[size, 1], [a * d + b * c, 2], [a * d, 2], [a * c + b * d, 2]]; // prettier-ignore
  return volIs(ask, [size, 2], wrong, f(`\\frac{1}{2}(${a} ${DOT} ${d} - ${c} ${DOT} ${b})`));
}

function flwKite(rng) {
  const [a, b, c, d] = [rng.int(1, 5), rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)];
  const [x, y] = [rng.int(-2, 3), rng.int(-2, 3)];
  const area = (a + c) * (b + d);
  const points = [[x - a, y], [x, y - b], [x + c, y], [x, y + d]].map((p) => f(tuple(...p))); // prettier-ignore
  const ask = `What's the area of the region with the corners ${points[0]}, ${points[1]}, ${points[2]} and ${points[3]}, in this order?`;
  const why = 'The shoelace formula: from corner to corner, you multiply crosswise, and take half of the sum.';
  return volIs(ask, [area, 2], [[area, 1], [a + b + c + d, 1], [area, 4], [a * b + c * d, 1]], why); // prettier-ignore
}

function flwEllipse(rng) {
  const a = rng.int(1, 9);
  let b = rng.int(1, 9);
  if (a === b) b = a + 1;
  const ask = `Which area does the curve ${f(`(${lead(a)}${COS} t, ${lead(b)}${SIN} t)`)} enclose, with ${f('t')} from 0 to ${f(ofPi(2, 1))}?`;
  const why = f(`${OINT} x \\, dy = ${lead(a * b)}${integralFrom(0, ofPi(2, 1))}${COS}^2 t \\, dt`);
  return volPi(ask, [a * b, 1], [[2 * a * b, 1], [a + b, 1], [a * a, 1], [b * b, 1]], why); // prettier-ignore
}

function flwSprings(rng) {
  const [a, b, c, d] = fourOf(rng);
  const size = rng.int(2, 12);
  const wrong = [[(c - b) * size, 1], [a + d, 1], [(a - d) * size, 1], [-(a + d) * size, 1]]; // prettier-ignore
  const why = `The divergence is ${f(`${a} + ${inBrackets(d)} = ${a + d}`)} everywhere.`;
  return volIs(
    `A region in the plane has the area ${size}. How much of the field ${f(evenField(a, b, c, d))} flows out of it?`,
    [(a + d) * size, 1],
    wrong,
    why,
  );
}

function flwPond(rng) {
  const [a, b, w, h] = [rng.int(1, 4), rng.int(1, 6), rng.int(1, 4), rng.int(1, 5)];
  const spread = ofTwo([2 * a, 1, 0], [b, 0, 0]);
  const ask = `How much of the field ${f(tuple(ofTwo([a, 2, 0]), ofTwo([b, 0, 1])))} flows out of the rectangle from ${f('(0, 0)')} to ${f(tuple(w, h))}?`;
  const wrong = [[h * (2 * a * w * w + b * w), 1], [h * a * w * w, 1], [(2 * a + b) * w * h, 1], [h * b * w, 1]]; // prettier-ignore
  const why = `The divergence is ${f(spread)}, so it's ${f(`${h} ${DOT} ${integralFrom(0, w)}(${spread}) \\, dx`)}.`;
  return volIs(ask, [h * (a * w * w + b * w), 1], wrong, why);
}

function flwBalance(rng) {
  const [a, b, c] = [nonzero(rng, -9, 9), nonzero(rng, -7, 7), nonzero(rng, -7, 7)];
  const field = `(kx ${b < 0 ? '-' : '+'} ${ofTwo([abs(b), 0, 1])}, ${ofTwo([c, 1, 0], [a, 0, 1])})`;
  const ask = `For which ${f('k')} does the field ${f(field)} flow out of each region as much as in?`;
  return volIs(ask, [-a, 1], [[a, 1], [-b, 1], [c, 1], [-a - 1, 1]], `The divergence ${f(`k + ${inBrackets(a)}`)} has to be 0.`); // prettier-ignore
}

function flwSpot(rng) {
  const [a, b, u, v] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 5), rng.int(1, 5)];
  const surface = `(${ofUV([a, 1, 0], [1, 0, 1])}, ${ofUV([1, 1, 0], [-b, 0, 1])}, uv)`;
  const wrong = [[a * u + v, u + b * v, u * v], [a * v + u, v - b * u, u * v], [a * u + v, u - b * v, u + v], [a + u + v, u - b - v, u * v]]; // prettier-ignore
  const ask = `Which point of the surface ${f(surface)} belongs to ${f(`u = ${u}`)} and ${f(`v = ${v}`)}?`;
  return fldAt(ask, [a * u + v, u - b * v, u * v], wrong, `You put in ${u} for ${f('u')} and ${v} for ${f('v')}.`);
}

function flwNormal(rng) {
  const [a, b, x, y] = [nonzero(rng, -3, 3), nonzero(rng, -3, 3), nonzero(rng, -3, 3), nonzero(rng, -3, 3)];
  const [p, q] = [2 * a * x, 2 * b * y];
  const point = tuple(x, y, a * x * x + b * y * y);
  const ask = `Which normal does the graph ${f(`z = ${ofTwo([a, 2, 0], [b, 0, 2])}`)} have at the point ${f(point)}, if its last number is 1?`;
  const why = `${f('(-f_x, -f_y, 1)')} with ${f(`f_x = ${ofTwo([2 * a, 1, 0])}`)} and ${f(`f_y = ${ofTwo([2 * b, 0, 1])}`)}`;
  return fldAt(ask, [-p, -q, 1], [[p, q, 1], [-q, -p, 1], [-a * x, -b * y, 1], [p, -q, 1]], why); // prettier-ignore
}

function flwCross(rng) {
  const [a, b, u, v] = [rng.int(1, 4), nonzero(rng, -5, 5), rng.int(1, 4), rng.int(1, 4)];
  const [alongU, alongV] = [a * v + b, a * u];
  const height = ofUV([a, 1, 1], [b, 1, 0]);
  const ask = `A surface is ${f(`${VEC}{r} = (u, v, ${height})`)}. What's ${f(`${VEC}{r}_u ${TIMES} ${VEC}{r}_v`)} at ${f(`u = ${u}`)}, ${f(`v = ${v}`)}?`;
  const wrong = [[alongU, alongV, 1], [alongU, alongV, -1], [-alongV, 0 - alongU, 1], [0, 0, alongU * alongV]]; // prettier-ignore
  return fldAt(ask, [0 - alongU, -alongV, 1], wrong, f(`(1, 0, ${alongU}) ${TIMES} (0, 1, ${alongV})`));
}

function flwBall(rng) {
  const r = rng.int(1, 15);
  const wrong = [[r * r, 1], [4 * r ** 3, 3], [2 * r, 1], [2 * r * r, 1]]; // prettier-ignore
  return volPi(`What's the area of a sphere with the radius ${r}?`, [4 * r * r, 1], wrong, f(`4${PI} R^2 = 4${PI} ${DOT} ${r * r}`));
}

function flwRoof(rng) {
  const [a, b, s] = rng.pick(FLOW_ROOFS);
  const [w, h] = [rng.int(1, 6), rng.int(1, 6)];
  const ask = `How large is the part of the plane ${f(`z = ${a}x + ${b}y`)} above the rectangle from ${f('(0, 0)')} to ${f(tuple(w, h))}?`;
  const wrong = [[(a + b) * w * h, 1], [w * h, 1], [(a + b + 1) * w * h, 1], [s * s * w * h, 1]]; // prettier-ignore
  return volIs(ask, [s * w * h, 1], wrong, `The factor is ${f(`${ROOT}{1 + ${a * a} + ${b * b}} = ${s}`)} everywhere.`);
}

function flwPipe(rng) {
  const [r, h] = [rng.int(1, 9), rng.int(2, 12)];
  const ask = `A tube has the radius ${r} cm and the height ${h} cm. How large is its side, without the two lids, in cm²?`;
  const wrong = [[r * h, 1], [r * r * h, 1], [2 * r * h + 2 * r * r, 1], [2 * (r + h), 1]]; // prettier-ignore
  return volPi(ask, [2 * r * h, 1], wrong, `Rolled out flat, it's a rectangle with the sides ${f(ofPi(2 * r, 1))} and ${h}.`);
}

function flwBand(rng) {
  const r = rng.int(3, 15);
  const h = rng.int(1, r - 1);
  const ask = `You cut a band with the height ${h} out of a sphere with the radius ${r}, with two parallel cuts. How large is the area of the band?`;
  return volPi(ask, [2 * r * h, 1], [[4 * r * h, 1], [r * h, 1], [2 * h * h, 1], [r * r * h, 1]], `${f(`2${PI} R h`)}, wherever the band is`); // prettier-ignore
}

function flwCoat(rng) {
  const [r, k] = [rng.int(1, 8), rng.int(2, 9)];
  const ask = `A thin shell has the shape of a sphere with the radius ${r} m, and each square meter weighs ${k} kg. How many kilograms does the shell weigh?`;
  const wrong = [[4 * k * r ** 3, 3], [k * r * r, 1], [4 * r * r, 1], [2 * k * r, 1]]; // prettier-ignore
  return volPi(ask, [4 * k * r * r, 1], wrong, `Its area is ${f(ofPi(4 * r * r, 1))} m².`);
}

function flwHeight(rng) {
  const r = rng.int(4, 15);
  let low = rng.int(-r, r - 2);
  const high = rng.int(low + 1, r);
  if (low + high === 0) low += 1;
  const ask = `S is the part of the sphere around the origin with the radius ${r} between ${f(`z = ${low}`)} and ${f(`z = ${high}`)}. What's the average of ${f('z')} on S?`;
  const why = 'Bands of the same height have the same area, so the average is in the middle.';
  return volIs(ask, [low + high, 2], [[low + high, 1], [high - low, 2], [r, 2], [high, 1]], why); // prettier-ignore
}

function flwNet(rng) {
  const [p, q, s, size] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(2, 12)];
  const way = rng.pick([1, 1, -1]);
  const flow = `A flat net with the area ${size} lies on the ground, in a flow of ${f(tuple(p, q, s))}.`;
  const wrong = [[-way * s * size, 1], [way * (p + q + s) * size, 1], [way * s, 1], [way * p * size, 1]]; // prettier-ignore
  const why = 'Only the upright part of the flow goes through the net.';
  return volIs(`${flow} How much goes through it, if you count ${way > 0 ? 'up' : 'down'} as positive?`, [way * s * size, 1], wrong, why);
}

function flwSlope(rng) {
  const [a, b, w, h] = [nonzero(rng, -3, 3), nonzero(rng, -3, 3), rng.int(1, 4), rng.int(1, 4)];
  const [p, q] = [nonzero(rng, -5, 5), nonzero(rng, -5, 5)];
  let s = rng.int(1, 9);
  if (s === a * p + b * q) s += 1;
  const each = s - a * p - b * q;
  const plane = `the part of the plane ${f(`z = ${ofTwo([a, 1, 0], [b, 0, 1])}`)} above the rectangle from ${f('(0, 0)')} to ${f(tuple(w, h))}`;
  const wrong = [[(s + a * p + b * q) * w * h, 1], [s * w * h, 1], [each, 1], [-each * w * h, 1]]; // prettier-ignore
  const why = `With the normal ${f(tuple(-a, -b, 1))}, the dot product is ${each} everywhere, and the floor has the area ${w * h}.`;
  return volIs(`How much of the steady flow ${f(tuple(p, q, s))} goes up through ${plane}?`, [each * w * h, 1], wrong, why);
}

function flwGlobe(rng) {
  const [k, r] = [rng.int(1, 6), rng.int(1, 5)];
  const ask = `How much of the field ${f(`(${lead(k)}x, ${lead(k)}y, ${lead(k)}z)`)} flows out of the sphere around the origin with the radius ${r}?`;
  const wrong = [[4 * k * r * r, 1], [4 * k * r ** 3, 3], [3 * k * r ** 3, 1], [2 * k * r * r, 1]]; // prettier-ignore
  const why = `The arrows point straight out and have the length ${k * r}, and the area is ${f(ofPi(4 * r * r, 1))}.`;
  return volPi(ask, [4 * k * r ** 3, 1], wrong, why);
}

function flwSide(rng) {
  const [k, r, h] = [rng.int(1, 5), rng.int(1, 5), rng.int(1, 6)];
  const ask = `How much of the field ${f(`(${lead(k)}x, ${lead(k)}y, 0)`)} flows out through the side of the tube around the z-axis with the radius ${r} and the height ${h}?`;
  const wrong = [[2 * k * r * h, 1], [k * r * r * h, 1], [4 * k * r * r * h, 1], [2 * k * r * r, 1]]; // prettier-ignore
  const why = `The arrows point straight out and have the length ${k * r}, and the side has the area ${f(ofPi(2 * r * h, 1))}.`;
  return volPi(ask, [2 * k * r * r * h, 1], wrong, why);
}

function flwFilm(rng) {
  const [a, b, c, r] = [nonzero(rng, -7, 7), nonzero(rng, -7, 7), nonzero(rng, -7, 7), rng.int(1, 6)];
  const ask = `The curl of a field is ${f(tuple(a, b, c))} everywhere. What does the field give along a flat circle on the ground with the radius ${r}, once counterclockwise?`;
  const wrong = [[(a + b + c) * r * r, 1], [2 * c * r, 1], [-c * r * r, 1], [a * r * r, 1]]; // prettier-ignore
  return volPi(ask, [c * r * r, 1], wrong, `Only the upright part of the curl counts, times the area ${f(ofPi(r * r, 1))}.`);
}

function flwDome(rng) {
  const [k, r] = [rng.int(1, 6), rng.int(1, 6)];
  const ask = `How much of the curl of ${f(`(-${lead(k)}y, ${lead(k)}x, z)`)} flows up through the dome ${f(`z = ${r * r} - x^2 - y^2`)} above the ground?`;
  const wrong = [[k * r * r, 1], [2 * k * r ** 4, 1], [2 * k * r, 1], [4 * k * r * r, 1]]; // prettier-ignore
  const why = `The curl is ${f(`(0, 0, ${2 * k})`)}, and the flat disk with the radius ${r} has the same edge as the dome.`;
  return volPi(ask, [2 * k * r * r, 1], wrong, why);
}

function flwWire(rng) {
  const [a, b, c] = [rng.int(1, 5), rng.int(1, 5), rng.int(1, 5)];
  const [p, q, s] = [rng.int(1, 6), rng.int(1, 6), rng.int(1, 6)];
  const total = p * b * c + q * c * a + s * a * b;
  const way = `from ${f(tuple(a, 0, 0))} over ${f(tuple(0, b, 0))} and ${f(tuple(0, 0, c))} back to the start`;
  const wrong = [[total, 1], [s * a * b, 2], [p * a + q * b + s * c, 2], [(p + q + s) * a * b * c, 6]]; // prettier-ignore
  const why = `The dot product of the curl and ${f(`\\frac{1}{2}${tuple(b * c, c * a, a * b)}`)}, the normal that's as long as the area`;
  return volIs(`The curl of a field is ${f(tuple(p, q, s))} everywhere. What does the field give along the triangle ${way}?`, [total, 2], wrong, why);
}

function flwSource(rng) {
  const a = nonzero(rng, -9, 9);
  let b = nonzero(rng, -9, 9);
  const c = rng.int(1, 6);
  if (a + b === 0) b += b === -1 ? 2 : 1;
  const field = `(${ofTwo([a, 1, 0], [c, 0, 1])}, ${lead(b)}y, kz)`;
  const wrong = [[a + b, 1], [-a - b - c, 1], [a - b, 1], [-a * b, 1]]; // prettier-ignore
  return volIs(
    `For which ${f('k')} can the field ${f(field)} be the curl of another one?`,
    [-a - b, 1],
    wrong,
    `The divergence ${f(`${a} + ${inBrackets(b)} + k`)} has to be 0.`,
  );
}

function flwSolid(rng) {
  const [a, b] = [nonzero(rng, -6, 6), nonzero(rng, -6, 6)];
  let [c, size] = [nonzero(rng, -6, 6), rng.int(2, 12)];
  if (a + b + c === 0) [size, c] = [size + 1, c + (c === -1 ? 2 : 1)];
  const each = a + b + c;
  const ask = `A stone has the volume ${size}. How much of the field ${f(`(${lead(a)}x, ${lead(b)}y, ${lead(c)}z)`)} flows out of it?`;
  const wrong = [[-each * size, 1], [each, 1], [3 * size, 1], [a * b * c * size, 1]]; // prettier-ignore
  return volIs(ask, [each * size, 1], wrong, `The divergence is ${f(`${a} + ${inBrackets(b)} + ${inBrackets(c)} = ${each}`)} everywhere.`);
}

function flwBrick(rng) {
  const [a, b, c] = [rng.int(1, 4), rng.int(1, 5), rng.int(1, 5)];
  const [x, y, z] = [rng.int(1, 4), rng.int(1, 4), rng.int(1, 4)];
  const room = x * y * z;
  const field = `(${ofTwo([a, 2, 0])}, ${lead(b)}y, ${lead(c)}z)`;
  const wrong = [[(2 * a * x + b + c) * room, 1], [(2 * a + b + c) * room, 1], [(a + b + c) * room, 1], [a * x * room, 1]]; // prettier-ignore
  const why = `The divergence is ${f(ofTwo([2 * a, 1, 0], [b + c, 0, 0]))}. On average it's ${a * x + b + c}, and the volume is ${room}.`;
  return volIs(
    `How much of the field ${f(field)} flows out of the box from ${f('(0, 0, 0)')} to ${f(tuple(x, y, z))}?`,
    [(a * x + b + c) * room, 1],
    wrong,
    why,
  );
}

function flwCubes(rng) {
  const [k, r] = [rng.int(1, 6), rng.int(1, 3)];
  const ask = `How much of the field ${f(`(${lead(k)}x^3, ${lead(k)}y^3, ${lead(k)}z^3)`)} flows out of the sphere around the origin with the radius ${r}?`;
  const wrong = [[4 * k * r ** 5, 1], [12 * k * r ** 4, 4], [4 * k * r ** 5, 5], [12 * k * r ** 5, 1]]; // prettier-ignore
  return volPi(ask, [12 * k * r ** 5, 5], wrong, f(`${integralFrom(0, r)}${3 * k}r^2 ${DOT} 4${PI} r^2 \\, dr`));
}

function flwCharges(rng) {
  const a = nonzero(rng, -9, 9);
  let b = nonzero(rng, -9, 9);
  const [c, d] = [nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  if (a + b === 0) b += b === -1 ? 2 : 1;
  const start = `Each unit of charge sends a flux of 1 out of a closed surface around it. The charges ${a} and ${b} are inside, and ${c} and ${d} are outside.`;
  const wrong = [[a + b + c + d, 1], [c + d, 1], [a - b, 1], [a + b - c - d, 1]]; // prettier-ignore
  return volIs(`${start} What's the flux out of the surface?`, [a + b, 1], wrong, "Only what's inside counts.");
}

function flwPlanet(rng) {
  const [n, k] = [rng.int(2, 6), rng.int(1, 6)];
  if (rng.int(0, 1)) {
    const pull = k * n;
    const start = `A planet has the same density everywhere, and its pull at the surface is ${pull} m/s².`;
    const wrong = [[k, n], [pull * n, 1], [pull, 1], [pull * n * n, 1]]; // prettier-ignore
    const why = `Only ${f(frac(1, n ** 3))} of the mass is left below you, but you're ${n} times as close.`;
    return volIs(`${start} How strong is it in a tunnel, at ${f(frac(1, n))} of the radius from the middle, in m/s²?`, [k, 1], wrong, why);
  }
  const pull = k * n * n;
  const ask = `The pull at the surface of a planet is ${pull} m/s². How strong is it at ${n} times the distance from the middle, in m/s²?`;
  return volIs(ask, [k, 1], [[k * n, 1], [pull, 1], [k, n], [pull - n, 1]], `The same flux goes through a sphere that's ${n * n} times as large.`); // prettier-ignore
}

function flwLap(rng) {
  const a = nonzero(rng, -8, 8);
  let b = nonzero(rng, -8, 8);
  const c = nonzero(rng, -8, 8);
  if (a + b === 0) b += b === -1 ? 2 : 1;
  const wrong = [[a + b, 1], [2 * (a + b) + c, 1], [2 * (a - b), 1], [4 * a * b, 1]]; // prettier-ignore
  const why = `${f('f_{xx} + f_{yy}')}: ${f(`${2 * a} + ${inBrackets(2 * b)}`)}`;
  return volIs(`What's the Laplacian of ${f(`f = ${ofTwo([a, 2, 0], [c, 1, 1], [b, 0, 2])}`)}?`, [2 * (a + b), 1], wrong, why);
}

function flwLapAt(rng) {
  const a = nonzero(rng, -3, 3);
  let b = nonzero(rng, -5, 5);
  const [x, y] = [nonzero(rng, -4, 4), nonzero(rng, -4, 4)];
  if (3 * a + b === 0) b += 1;
  const each = 6 * a + 2 * b;
  const wrong = [[6 * a * x, 1], [each * y, 1], [(3 * a + b) * x, 1], [(6 * a - 2 * b) * x, 1]]; // prettier-ignore
  const why = f(`f_{xx} + f_{yy} = ${ofTwo([6 * a, 1, 0])} + ${inBrackets(2 * b)}x`);
  return volIs(`What's the Laplacian of ${f(`f = ${ofTwo([a, 3, 0], [b, 1, 2])}`)} at the point ${f(tuple(x, y))}?`, [each * x, 1], wrong, why);
}

function flwTheorem(rng) {
  const [which, job] = rng.pick(FLOW_JOBS);
  const right = FLOW_THEOREMS[which];
  return {
    prompt: `Which theorem turns ${job}?`,
    right,
    wrong: FLOW_THEOREMS.filter((name) => name !== right),
    why: "A derivative, added up inside, gives what's on the edge.",
  };
}

const EPSILON = '\\varepsilon';
const ROUND_NOUNS = [
  'A town has {t} people, and a map says {v}.',
  'A rope is {t} cm long, and somebody measures {v} cm.',
  'A box weighs {t} g, and a scale shows {v} g.',
  'A tank holds {t} liters, and its sign says {v}.',
];
const ORDINALS = ['second', 'third', 'fourth', 'fifth', 'sixth', 'seventh'];
const CALM_FACTORS = ['0.5', '-0.9', '0.99', '-0.1', '0.2', '-0.75'];
const WILD_FACTORS = ['1.5', '-2', '-1.01', '1.1', '3', '-1.25'];
const aDigit = (d) => `${d === 8 ? 'an' : 'a'} ${d}`;

/** A whole number from 0 up, rounded to k digits that count. */
function toDigits(n, k) {
  const unit = 10 ** Math.max(0, String(n).length - k);
  return div(n + div(unit, 2), unit) * unit;
}

/** So many sixteenths in base 2. */
function inTwo(v) {
  const tail = (v % 16).toString(2).padStart(4, '0').replace(/0+$/, '');
  return div(v, 16).toString(2) + (tail ? `.${tail}` : '');
}

function rndAbs(rng) {
  const [truth, places, gap, way] = [rng.int(101, 9999), rng.int(1, 3), rng.int(1, 60), rng.pick([1, -1])];
  const near = truth + way * gap;
  const wrong = [[gap, places - 1], [gap, places + 1], [near + truth, places], [2 * gap, places]]; // prettier-ignore
  return decimalIs(`A value is ${decimal(near, places)}, and the true one is ${decimal(truth, places)}. What's the absolute error?`, gap, places, wrong, "It's the distance between the two."); // prettier-ignore
}

function rndRel(rng) {
  const [p, truth, way] = [rng.int(1, 12), 100 * rng.int(1, 40), rng.pick([1, -1])];
  const gap = div(p * truth, 100);
  const story = rng
    .pick(ROUND_NOUNS)
    .replace('{t}', truth)
    .replace('{v}', truth + way * gap);
  return restIs(`${story} What's the relative error, in percent?`, p, [gap, 10 * p, 100 - p, 2 * p], f(`${over(gap, truth)} = ${decimal(p, 2)}`)); // prettier-ignore
}

function rndBound(rng) {
  const [p, t] = [rng.int(1, 9), 10 * rng.int(2, 50)];
  const wrong = [[p * t, 1], [p * t, 3], [p, 0], [2 * p * t, 2]]; // prettier-ignore
  return decimalIs(`A scale is right up to ${p}%. It should show ${t} g. By how many grams can it be off at most?`, p * t, 2, wrong, f(`${decimal(p, 2)} ${DOT} ${t}`)); // prettier-ignore
}

function rndCount(rng) {
  const [front, mid, tail] = [rng.int(0, 3), noZeroEnd(rng, 11, 9999), rng.int(0, 2)];
  const n = String(mid).length;
  const why = "Start at the first digit that isn't 0. From there on, each one counts, the zeros at the end as well.";
  const ask = `How many significant digits does 0.${'0'.repeat(front)}${mid}${'0'.repeat(tail)} have?`;
  return restIs(ask, n + tail, [n, front + n + tail, front + n + tail + 1, front + n], why);
}

function rndSmall(rng) {
  const [n, more, k] = [noZeroEnd(rng, 10001, 99999), rng.int(0, 3), rng.int(2, 3)];
  const unit = 10 ** (5 - k);
  const [right, down] = [toDigits(n, k), div(n, unit) * unit];
  if (div(right, unit) % 10 === 0) return rndSmall(rng);
  const wrong = [
    [right === down ? down + unit : down, 5 + more],
    [toDigits(n, k + 1), 5 + more],
    [toDigits(n, k - 1), 5 + more],
    [right, 4 + more],
  ];
  const why = `The first ${k} digits that count are ${div(n, unit)}, and the next one is ${aDigit(div(n, div(unit, 10)) % 10)}.`;
  return decimalIs(`Round ${decimal(n, 5 + more)} to ${k} significant digits.`, right, 5 + more, wrong, why);
}

function rndLarge(rng) {
  const [n, k] = [noZeroEnd(rng, 10001, 999999), rng.int(2, 3)];
  const unit = 10 ** (String(n).length - k);
  const [right, down] = [toDigits(n, k), div(n, unit) * unit];
  const wrong = [right === down ? down + unit : down, toDigits(n, k + 1), toDigits(n, k - 1), div(right, unit)];
  const why = `The first ${k} digits are ${div(n, unit)}, and the next one is ${aDigit(div(n, div(unit, 10)) % 10)}. Fill up with zeros.`;
  return restIs(`Round ${n} to ${k} significant digits.`, right, wrong, why);
}

function rndRead(rng) {
  const [whole, rest] = [rng.int(1, 15), rng.int(1, 15)];
  const v = 16 * whole + rest;
  const tail = inTwo(v).split('.')[1];
  const wrong = [
    [whole * 10000 + parseInt(tail, 2) * 1000, 4],
    [whole * 10000 + rest * 1250, 4],
    [v * 1250, 4],
    [v * 625 + 625, 4],
  ];
  const why = `In front of the point is ${whole}. After it, the places are worth a half, a quarter, an eighth and a sixteenth.`;
  return decimalIs(`How much is \`${inTwo(v)}\` in base 2, as a decimal?`, v * 625, 4, wrong, why);
}

function rndWrite(rng) {
  const v = 16 * rng.int(0, 7) + rng.int(1, 15);
  const text = (w) => f(inTwo(w));
  return {
    prompt: `Write ${decimal(v * 625, 4)} in base 2, with a point.`,
    right: text(v),
    accept: [inTwo(v)],
    match: 'math',
    wrong: [...new Set([v + 1, 2 * v, v + 16])].map(text),
    more: [v + 2, v + 3].map(text),
    why: `It's ${f(over(v, 16))}. Double what's after the point, again and again, and take what's in front.`,
  };
}

function rndEnds(rng) {
  const some = (low) => {
    let top = rng.int(1, low - 1);
    while (gcd(top, low) > 1) top = (top % (low - 1)) + 1;
    return f(over(top, low));
  };
  const low = rng.pick([4, 8, 16, 32, 64]);
  const right = some(low);
  const others = rng.shuffled([3, 5, 6, 7, 9, 10, 12, 20, 24, 40]).slice(0, 3);
  const why = `${low} is a power of 2, and the other bottoms aren't.`;
  return { prompt: 'Which of these fractions has digits that end in base 2?', right, wrong: others.map(some), why };
}

function rndPlace(rng) {
  const k = rng.int(2, 7);
  const ask = `What's the ${ORDINALS[k - 2]} place after the point worth in base 2, as a fraction?`;
  const wrong = [[1, 2 * k + 1], [1, 2 ** (k - 1)], [1, 2 ** (k + 1)], [1, 10 ** k]]; // prettier-ignore
  return part(ask, 1, 2 ** k, wrong, 'Each place is worth half as much as the one before, and the first one is a half.');
}

function rndExponent(rng) {
  const e = rng.int(1, 10);
  const n = rng.int(2 ** e, 2 ** (e + 1) - 1);
  const why = `${f(`2^{${e}} = ${2 ** e}`)} is the largest power of two that fits into ${n}.`;
  return restIs(`Write ${n} as a number from 1 to 2, times a power of two. What's the exponent?`, e, [e + 1, e - 1, 2 ** e, e + 2], why);
}

function rndFront(rng) {
  const [e, eighths] = [rng.int(3, 8), rng.int(9, 15)];
  const n = eighths * 2 ** (e - 3);
  const wrong = [[eighths * 250, 3], [eighths * 625, 4], [eighths * 125 - 1000, 3], [e, 0]]; // prettier-ignore
  const why = f(`${n} = ${decimal(eighths * 125, 3)} ${DOT} ${2 ** e}`);
  return decimalIs(`Write ${n} as a number from 1 to 2, times a power of two. What's in front of the power?`, eighths * 125, 3, wrong, why);
}

function rndBias(rng) {
  const e = nonzero(rng, -60, 60);
  const ask = `A number in a computer has the exponent ${f(String(e))}. It's stored with 1023 added. Which number is stored?`;
  return restIs(ask, 1023 + e, [1023 - e, 1024 + e, 1022 + e, abs(e)], f(`${e} + 1023`));
}

function rndGap(rng) {
  const e = rng.int(1, 9);
  const n = rng.int(2 ** e, 2 ** (e + 1) - 1);
  const ask = `In a computer, the gap after 1 is ${f(EPSILON)}. How many ${f(EPSILON)} is the gap after ${n}?`;
  const why = `The gap doubles at 2, 4, 8 and so on, and ${2 ** e} is the last of these numbers up to ${n}.`;
  return restIs(ask, 2 ** e, [2 ** (e + 1), 2 ** (e - 1), n, e], why);
}

function rndToyGap(rng) {
  const [k, d, a] = [rng.int(2, 5), rng.int(1, 4), rng.int(1, 9)];
  const right = 10 ** (6 + d - k);
  const ask = `A machine keeps ${k} significant digits in base 10. How large is the gap after ${a * 10 ** (d - 1)}?`;
  const wrong = [[right * 10, 6], [div(right, 10), 6], [right * 100, 6], [right * 5, 6]]; // prettier-ignore
  return decimalIs(ask, right, 6, wrong, `The last of the ${k} digits goes up by one.`);
}

function rndAdd(rng) {
  const [a, b] = [rng.int(100, 999), rng.int(100, 999)];
  const exact = 10 * a + b;
  const right = toDigits(exact, 3);
  const unit = 10 ** (String(exact).length - 3);
  const down = div(exact, unit) * unit;
  if (right === exact || 2 * (exact - down) === unit) return rndAdd(rng);
  const ask = `A machine keeps 3 significant digits. What's ${f(`${decimal(a, 1)} + ${decimal(b, 2)}`)} for it?`;
  const wrong = [[exact, 2], [right === down ? down + unit : down, 2], [toDigits(exact, 2), 2], [right + 2 * unit, 2]]; // prettier-ignore
  return decimalIs(ask, right, 2, wrong, `The exact sum is ${decimal(exact, 2)}, and then it's rounded.`);
}

function rndLost(rng) {
  const [big, s, m] = [100 * rng.int(1, 9) + rng.int(0, 99), rng.int(1, 4), rng.int(3, 8)];
  const ask = `A machine keeps 3 significant digits. It starts with ${big} and adds 0.${s} to it ${m} times, one after the other. What does it get?`;
  const wrong = [[10 * big + s * m, 1], [big + 1, 0], [big + m, 0], [10 * big + s, 1]]; // prettier-ignore
  return decimalIs(ask, big, 0, wrong, `Each time, ${big}.${s} is rounded back to ${big}.`);
}

function rndFirst(rng) {
  const [big, s] = [100 * rng.int(1, 9) + rng.int(0, 90), rng.int(1, 4)];
  let m = rng.int(3, 8);
  if ((s * m) % 10 === 5) m += 1;
  const right = big + div(s * m + 5, 10);
  const exact = 10 * big + s * m;
  const ask = `A machine keeps 3 significant digits. It takes 0.${s} ${m} times first, and adds ${big} at the end. What does it get?`;
  const wrong = [[exact, 1], [right === big ? big + 1 : big, 0], [right + 1, 0], [big + m, 0]]; // prettier-ignore
  const why = `${f(`${decimal(s * m, 1)} + ${big} = ${decimal(exact, 1)}`)}, and only now, something is rounded.`;
  return decimalIs(ask, right, 0, wrong, why);
}

function rndMul(rng) {
  const [a, b] = [noZeroEnd(rng, 12, 99), noZeroEnd(rng, 12, 99)];
  const exact = a * b;
  const right = toDigits(exact, 2);
  const unit = 10 ** (String(exact).length - 2);
  const down = div(exact, unit) * unit;
  if (right === exact || 2 * (exact - down) === unit) return rndMul(rng);
  const ask = `A machine keeps 2 significant digits. What's ${f(`${decimal(a, 1)} ${DOT} ${decimal(b, 1)}`)} for it?`;
  const wrong = [[exact, 2], [right === down ? down + unit : down, 2], [right + 2 * unit, 2], [right, 1]]; // prettier-ignore
  return decimalIs(ask, right, 2, wrong, `The exact product is ${decimal(exact, 2)}, and then it's rounded.`);
}

function rndEven(rng) {
  const n = rng.int(2, 60);
  const right = n + (n % 2);
  const other = 2 * n + 1 - right;
  const ask = `A computer rounds halves to the even neighbor. What does it make of ${n}.5?`;
  return restIs(ask, right, [other, n - 1, n + 2, 10 * n], `${right} is even, and ${other} isn't.`);
}

function rndCancel(rng) {
  const n = rng.int(6, 16);
  const same = rng.int(2, n - 2);
  const ask = `You know two numbers to ${n} digits, and their first ${same} digits are the same. About how many good digits does their difference have?`;
  return restIs(ask, n - same, [same, n, n - same + 1, n - same - 1, n + same], 'The digits that are the same cancel.');
}

function rndClever(rng) {
  const [n, c] = [rng.int(3, 30), rng.int(2, 9)];
  const root = `${ROOT}{${n * n + c}}`;
  const why = f(`(${root} - ${n})(${root} + ${n}) = ${n * n + c} - ${n * n}`);
  if (rng.int(0, 1)) return restIs(`${f(`${root} - ${n} = \\frac{${c}}{${root} + a}`)}. What's a?`, n, [n * n, c, n + c, n * n + c], why);
  return restIs(`${f(`${root} - ${n} = \\frac{b}{${root} + ${n}}`)}. What's b?`, c, [n, n * n + c, 1, 2 * n], why);
}

function rndSquares(rng) {
  const [d, a] = [rng.int(1, 3), rng.int(100, 9999)];
  const wrong = [d * d, d > 1 ? 2 * a + d : 2 * a, d * 2 * a, d * (2 * a + d) + d];
  const why = f(`(${a + d} - ${a})(${a + d} + ${a})`);
  return restIs(`Work this out without squaring: ${f(`${a + d}^2 - ${a}^2`)}`, d * (2 * a + d), wrong, why);
}

function rndVieta(rng) {
  const [a, p, s] = [rng.int(1, 5), rng.int(1, 9), 10 * rng.int(3, 9)];
  const [b, c] = [a * s, a * p];
  const why = "It's the last number, divided by the first one. With it, you get the tiny solution without any cancellation.";
  const ask = `${f(`${poly([a, -b, c])} = 0`)} has one large and one tiny solution. What do you get if you multiply them?`;
  return restIs(ask, p, [a > 1 ? c : c + 1, s, c * a + 2, b], why);
}

function rndHorner(rng) {
  const [a, b, c, d] = [rng.int(1, 4), nonzero(rng, -6, 6), nonzero(rng, -6, 6), nonzero(rng, -9, 9)];
  const x = rng.int(2, 4);
  const second = a * x + b;
  const third = second * x + c;
  const last = third * x + d;
  const wrong = [[last - 2 * d, 1], [third, 1], [last + x, 1], [last - x, 1]]; // prettier-ignore
  const why = `In Horner's way, the sums are ${a}, ${second}, ${third} and ${last}.`;
  return volIs(`What's ${f(poly([a, b, c, d]))} at ${f(`x = ${x}`)}?`, [last, 1], wrong, why);
}

function rndHornerStep(rng) {
  const [a, b, c, x] = [rng.int(2, 9), nonzero(rng, -9, 9), nonzero(rng, -9, 9), rng.int(2, 6)];
  const ask = `You work out ${f(poly([a, b, c]))} at ${f(`x = ${x}`)} in Horner's way. What's the second sum, after the ${a}?`;
  const wrong = [[a * x, 1], [(a + b) * x, 1], [a * x - b, 1], [a * x + b + c, 1]]; // prettier-ignore
  return volIs(ask, [a * x + b, 1], wrong, f(`${a} ${DOT} ${x} + ${inBrackets(b)}`));
}

function rndWork(rng) {
  if (rng.int(0, 1)) {
    const n = rng.int(5, 90);
    const ask = `How many multiplications does Horner's way take for a polynomial with the power ${n}?`;
    return restIs(ask, n, [(n * (n + 1)) / 2, 2 * n, n + 1, n - 1], `Times ${f('x')}, plus the next number, and that ${n} times`);
  }
  const n = rng.int(4, 20);
  const ask = `Somebody works out every power on its own. How many multiplications does a polynomial with the power ${n} take?`;
  return restIs(ask, (n * (n + 1)) / 2, [n, n * n, (n * (n - 1)) / 2, 2 * n], f(`\\frac{${n} ${DOT} ${n + 1}}{2}`));
}

function rndBag(rng) {
  const [big, s] = [100 * rng.int(1, 9), rng.int(1, 4)];
  let t = rng.int(1, 4);
  if (s + t === 5) t = (t % 4) + 1;
  const right = big + div(s + t + 5, 10);
  const exact = 10 * big + s + t;
  const ask = `A machine keeps 3 significant digits and uses Kahan's trick. The sum is ${big}, there's 0.${s} in the bag, and the next number is 0.${t}. What's the new sum?`;
  const wrong = [[2 * big + 1 - right, 0], [exact, 1], [10 * big + t, 1], [big + 2, 0]]; // prettier-ignore
  const why = `With the bag, it adds ${decimal(s + t, 1)}, and ${f(`${big} + ${decimal(s + t, 1)} = ${decimal(exact, 1)}`)} is rounded.`;
  return decimalIs(ask, right, 0, wrong, why);
}

function rndPower(rng) {
  const n = rng.int(3, 12);
  if (rng.int(0, 1)) {
    const wrong = [[1, n], [n - 1, 1], [n + 1, 1], [1, 1]]; // prettier-ignore
    return volIs(`What's the condition number of ${f(`x^{${n}}`)}?`, [n, 1], wrong, "For a power, it's the exponent.");
  }
  const wrong = [[n, 1], [n - 1, n], [1, 1], [1, n + 1]]; // prettier-ignore
  const why = `It's ${f(`x^{1/${n}}`)}, and for a power, the condition number is the exponent.`;
  return volIs(`What's the condition number of ${f(`${ROOT}[${n}]{x}`)}?`, [1, n], wrong, why);
}

function rndDiff(rng) {
  const [a, m] = [rng.int(1, 12), rng.pick([2, 4, 5, 10, 20, 25, 50, 100])];
  const x = decimal(100 * a + div(100, m), 2);
  const ask = `What's the condition number of ${f(`x - ${a}`)} at ${f(`x = ${x}`)}?`;
  return restIs(ask, a * m + 1, [a * m, m, (a + 1) * m, a * m - 1], f(`\\frac{${x}}{${decimal(div(100, m), 2)}}`));
}

function rndLose(rng) {
  const e = rng.int(1, 8);
  const n = rng.int(e + 2, 16);
  const size = f(`10^${e}`);
  const ask = `A question has the condition number ${size}, and you know the input to ${n} digits. About how many good digits does the answer have?`;
  return restIs(ask, n - e, [n, e, n - e + 1, n - e - 1, n + e], `A condition number of ${size} costs ${e} digit${plural(e)}.`);
}

function rndGrow(rng) {
  const [err, places, q, s] = [rng.int(1, 9), rng.int(3, 6), rng.int(2, 5), rng.int(3, 5)];
  const right = err * q ** s;
  const ask = `A method multiplies the error by ${q} at each step. It starts with ${decimal(err, places)}. How large is it after ${s} steps?`;
  const wrong = [[err * q * s, places], [err * q ** (s - 1), places], [right * q, places], [right, places + 1]]; // prettier-ignore
  return decimalIs(ask, right, places, wrong, f(`${decimal(err, places)} ${DOT} ${q}^${s}`));
}

function rndStable(rng) {
  const right = f(rng.pick(CALM_FACTORS));
  const wrong = rng.shuffled(WILD_FACTORS).slice(0, 3).map(f);
  const prompt = 'Four methods multiply the error by a number at each step. Which number belongs to a stable method?';
  return { prompt, right, wrong, why: "Without its sign, it's below 1, so the error shrinks." };
}

function rndSlope(rng) {
  const [c, a, p] = [rng.int(1, 4), rng.int(1, 9), rng.int(1, 3)];
  const [unit, slope] = [10 ** p, 2 * c * a];
  const ask = `For ${f(`f(x) = ${poly([c, 0, 0])}`)}, what's ${f(`\\frac{f(${a} + h) - f(${a})}{h}`)} with ${f(`h = ${decimal(1, p)}`)}?`;
  const wrong = [[slope, 0], [slope * unit - c, p], [slope * unit + 2 * c, p], [slope * unit + 10 * c, p]]; // prettier-ignore
  return decimalIs(ask, slope * unit + c, p, wrong, `It's ${f(`${slope} + ${inFront(c)}h`)}, and the true slope is ${slope}.`);
}

function rndBest(rng) {
  const [m, p] = [rng.int(1, 9), rng.int(1, 3)];
  const ask = `A method has the total error ${f(`h + \\frac{${decimal(m * m, 2 * p)}}{h}`)}. Which step ${f('h')} is best?`;
  const why = 'The two parts have to be equal, so take the square root of the number on the top.';
  return decimalIs(ask, m, p, [[m * m, 2 * p], [m, p + 1], [m, p - 1], [2 * m, p]], why); // prettier-ignore
}

function rndOrder(rng) {
  const [p, err] = [rng.int(1, 6), rng.int(1, 9)];
  const ask = `With half the step, an error goes from ${decimal(err * 2 ** p, 4)} to ${decimal(err, 4)}. What's the order of the method?`;
  return restIs(ask, p, [2 ** p, p + 1, p - 1, 2 * p], `It got ${2 ** p} times smaller, and ${f(`${2 ** p} = 2^${p}`)}.`);
}

function rndFaster(rng) {
  const [p, k] = [rng.int(2, 4), rng.int(2, 10)];
  const ask = `A method has order ${p}. You make the step ${k} times smaller. How many times smaller does the error get?`;
  return restIs(ask, k ** p, [k * p, k, k ** (p + 1), k + p, k ** (p - 1)], f(`${k}^${p}`));
}

const PRIMED = "f'";
const KEPT_ROWS = [[5, 2, -1], [-7, 3, 3], [4, -1, 2], [9, 4, -4], [-6, -2, 1], [8, 0, 7], [3, 1, -1]]; // prettier-ignore
const LOST_ROWS = [[3, 2, -2], [-5, 4, 1], [2, 1, 1], [6, -3, 5], [1, 0, -4], [-4, -4, 2], [7, 5, 3]]; // prettier-ignore
const powerOfTen = (k) => f(`10^{-${k}}`);

function slvValue(rng) {
  const [a, b, c, k] = [rng.int(1, 3), nonzero(rng, -6, 6), nonzero(rng, -9, 9), rng.int(2, 4)];
  const v = a * k ** 3 + b * k + c;
  const why = f(`${a > 1 ? `${a} ${DOT} ` : ''}${k}^3 ${nextNumber(b * k)} ${nextNumber(c)}`);
  const wrong = [[a * k ** 3 - b * k + c, 1], [3 * a * k + b * k + c, 1], [a * k ** 2 + b * k + c, 1], [v - 2 * c, 1]]; // prettier-ignore
  return volIs(`You make a table of signs for ${f(`f(x) = ${poly([a, 0, b, c])}`)}. What's ${f(`f(${k})`)}?`, [v, 1], wrong, why);
}

function slvBetween(rng) {
  const [p, k] = [rng.int(2, 3), rng.int(2, 9)];
  const n = rng.int(k ** p + 1, (k + 1) ** p - 1);
  const why = `${f(`${k}^${p} = ${k ** p}`)} is below ${n}, and ${f(`${k + 1}^${p} = ${(k + 1) ** p}`)} is above it.`;
  const ask = `${f(`x^${p} = ${n}`)} has a solution between two neighboring positive whole numbers. What's the smaller one?`;
  return restIs(ask, k, [k - 1, k + 1, div(n, p), k + 2], why);
}

function slvChanges(rng) {
  const ways = upTo(6, () => rng.pick([1, -1]));
  const values = ways.map((w) => w * rng.int(1, 9));
  const right = ways.slice(1).filter((w, i) => w !== ways[i]).length;
  const minus = ways.filter((w) => w < 0).length;
  const ask = `A function without jumps has these values at 0, 1, 2, 3, 4 and 5: ${values.map((v) => f(String(v))).join(', ')}. How many zeros do you find by the changes of the sign?`;
  return restIs(ask, right, [minus, 5 - right, right + 1, right - 1], 'Count how often a plus stands next to a minus.');
}

function slvMiddle(rng) {
  const [a, w] = [rng.int(1, 80), rng.pick([1, 2, 3, 5, 6])];
  const right = 2 * a + w;
  const [low, high] = [decimal(a, 1), decimal(a + w, 1)];
  const wrong = [[5 * w, 2], [right, 1], [5 * right + 5, 2], [5 * right - 5, 2]]; // prettier-ignore
  return decimalIs(`A bracket goes from ${low} to ${high}. Where does bisection look next?`, 5 * right, 2, wrong, f(`\\frac{${low} + ${high}}{2}`));
}

function slvHalf(rng) {
  const [a, w, up, first] = [rng.int(-6, 6), 2 * rng.int(1, 4), rng.pick([1, -1]), rng.int(0, 1)];
  const [m, b] = [a + w / 2, a + w];
  const [fa, fb, fm] = [-up * rng.int(1, 9), up * rng.int(1, 9), (first ? up : -up) * rng.int(1, 9)];
  const parts = [`From ${a} to ${m}`, `From ${m} to ${b}`, `From ${a} to ${b}`, `From ${m} to ${m + w}`];
  const [right] = parts.splice(first ? 0 : 1, 1);
  const prompt = `${f(`f(${a}) = ${fa}`)}, ${f(`f(${m}) = ${fm}`)} and ${f(`f(${b}) = ${fb}`)}. Which bracket does bisection keep?`;
  return { prompt, right, wrong: parts, why: 'It keeps the half where the sign changes.' };
}

function slvCuts(rng) {
  const [size, m] = [rng.int(1, 9), rng.pick([10, 20, 50, 100, 200, 500, 1000])];
  let n = 0;
  while (size * m > 2 ** n) n += 1;
  const need = size > 1 ? `${size} ${DOT} ${m} = ${size * m}` : String(m);
  const ask = `A bracket is ${size} long. How often do you have to cut it in half until it's at most ${decimal(1000 / m, 3)} long?`;
  return restIs(ask, n, [n - 1, n + 1, 2 * n, n + 2], `${f(`2^{${n}} = ${2 ** n}`)} is the first power of 2 that's at least ${f(need)}.`);
}

function slvLength(rng) {
  const [size, n] = [rng.int(1, 12), rng.int(3, 7)];
  const wrong = [[size, 2 * n], [size, 2 ** (n - 1)], [size, 2 ** (n + 1)], [size, n]]; // prettier-ignore
  return volIs(`A bracket is ${size} long. How long is it after ${n} cuts in half?`, [size, 2 ** n], wrong, f(over(size, `2^${n}`)));
}

function slvLine(rng) {
  const [a, w, p, some] = [rng.int(-3, 4), rng.int(1, 4), rng.int(1, 9), rng.int(1, 9)];
  const b = a + w;
  const q = a * some + b * p ? some : some + 1;
  const ask = `${f(`f(${a}) = ${-p}`)} and ${f(`f(${b}) = ${q}`)}. Where does the line through these two points meet the axis?`;
  const wrong = [[a * p + b * q, p + q], [a + b, 2], [a * q + b * p, p + q + 1], [b * p - a * q, p + q]]; // prettier-ignore
  const why = f(`\\frac{${inBrackets(a)} ${DOT} ${q} - ${inBrackets(b)} ${DOT} (${-p})}{${q} - (${-p})}`);
  return volIs(ask, [a * q + b * p, p + q], wrong, why);
}

function slvRoot(rng) {
  const s = rng.int(2, 9);
  let n = rng.int(s * s - s + 1, s * s + s);
  if (n === s * s) n += 1;
  const ask = `You look for ${f(`${ROOT}{${n}}`)} with Newton's method and start at ${s}. What's the next guess?`;
  const wrong = [[s * s + n, s], [n, s], [s * s + n, 4 * s], [s * s + n + 1, 2 * s]]; // prettier-ignore
  return volIs(ask, [s * s + n, 2 * s], wrong, `The mean of ${s} and ${f(over(n, s))}`);
}

function slvTangent(rng) {
  const [x, v, m] = [rng.int(-5, 9), nonzero(rng, -8, 8), nonzero(rng, -6, 6)];
  const ask = `${f(`f(${x}) = ${v}`)} and ${f(`${PRIMED}(${x}) = ${m}`)}. Where does Newton's method go next?`;
  const wrong = [[x * m + v, m], [x * v - m, v], [v, m], [x * m - 2 * v, m]]; // prettier-ignore
  return volIs(ask, [x * m - v, m], wrong, f(`${x} - \\frac{${v}}{${m}}`));
}

function slvCube(rng) {
  const s = rng.int(1, 4);
  let n = rng.int(2, 70);
  if (n === s ** 3) n += 1;
  const top = 2 * s ** 3 + n;
  const ask = `One step of Newton's method for ${f(`x^3 - ${n} = 0`)}, starting at ${s}: where does it lead?`;
  const wrong = [[4 * s ** 3 - n, 3 * s * s], [n, s * s], [s ** 3 + n, 2 * s], [top + 1, 3 * s * s]]; // prettier-ignore
  return volIs(ask, [top, 3 * s * s], wrong, f(`${s} - \\frac{${s}^3 - ${n}}{3 ${DOT} ${s}^2}`));
}

function slvDivide(rng) {
  const n = rng.int(3, 9);
  const p = div(100, n) + rng.int(-2, 2);
  const right = p * (200 - n * p);
  const ask = `A chip works out ${f(frac(1, n))} with the rule ${f(`x ${DOT} (2 - ${n}x)`)}. It starts at ${decimal(p, 2)}. What comes next?`;
  const wrong = [[p * 200 + n * p * p, 4], [p * (100 - n * p) + 1, 4], [right + 100, 4], [2 * right, 4]]; // prettier-ignore
  return decimalIs(ask, right, 4, wrong, f(`${decimal(p, 2)} ${DOT} (2 - ${decimal(n * p, 2)})`));
}

function slvSecant(rng) {
  const [a, w, p, d] = [rng.int(0, 5), rng.int(1, 3), nonzero(rng, -6, 6), nonzero(rng, -5, 5)];
  const [b, old] = [a + w, p + d];
  const ask = `The last two guesses are ${a} and ${b}, with ${f(`f(${a}) = ${old}`)} and ${f(`f(${b}) = ${p}`)}. What's the next guess of the secant method?`;
  const wrong = [[-b * d + p * w, -d], [a + b, 2], [-a * d - p * w, -d], [b * d - p, d]]; // prettier-ignore
  return volIs(ask, [-b * d - p * w, -d], wrong, f(`${b} - ${inBrackets(p)} ${DOT} \\frac{${b} - ${a}}{${p} - ${inBrackets(old)}}`));
}

function slvSecantRoot(rng) {
  const [a, w] = [rng.int(1, 6), rng.int(1, 2)];
  const b = a + w;
  const n = rng.int(a * a + 1, b * b - 1);
  const ask = `One step of the secant method for ${f(`x^2 - ${n} = 0`)}, with the guesses ${a} and ${b}: where does it lead?`;
  const wrong = [[a * a + n, 2 * a], [b * b + n, 2 * b], [a * b - n, a + b], [a + b, 2]]; // prettier-ignore
  return volIs(ask, [a * b + n, a + b], wrong, `The values are ${f(String(a * a - n))} and ${f(String(b * b - n))}.`);
}

function slvLevel(rng) {
  const [a, h, c] = [rng.int(1, 4), nonzero(rng, -9, 9), nonzero(rng, -9, 9)];
  const ask = `Newton's method for ${f(`${poly([a, -2 * a * h, c])} = 0`)} can't start at one place, because the tangent is level there. Which place is it?`;
  const wrong = [[-h, 1], [2 * h, 1], [a * h, 1], [c, 1]]; // prettier-ignore
  return volIs(ask, [h, 1], wrong, `The slope is ${f(poly([2 * a, -2 * a * h]))}, and there it's 0.`);
}

function slvDouble(rng) {
  const [p, gap] = [rng.int(-5, 6), 2 * nonzero(rng, -5, 5)];
  const s = p + gap;
  const rule = p ? `${bracket(1, -p)}^2` : 'x^2';
  const wrong = [[p, 1], [s - 2 * gap, 1], [s + gap / 2, 1], [s - 1, 1]]; // prettier-ignore
  const why = 'At a zero where the curve only touches the axis, it goes only half of the way.';
  return volIs(`Newton's method looks for the zero of ${f(rule)}, and it starts at ${s}. What's the next guess?`, [p + gap / 2, 1], wrong, why);
}

function slvDigits(rng) {
  const [d, n] = [rng.int(1, 5), rng.int(1, 3)];
  const ask = `A guess of Newton's method has ${d} good digit${plural(d)} and is close to a simple zero. About how many does it have after ${n} more step${plural(n)}?`;
  return restIs(ask, d * 2 ** n, [d + n, 2 * d * n + 1, d ** 2 + n, d * 2 ** (n + 1)], 'They double with each step.');
}

function slvSquare(rng) {
  const [k, n] = [rng.int(1, 5), rng.int(1, 3)];
  const ask = `Each step squares the error. It's ${powerOfTen(k)} now, and ${powerOfTen('m')} after ${n} step${plural(n)}. What's m?`;
  return restIs(ask, k * 2 ** n, [k + n, 2 * k * n + 1, k * 2 ** (n + 1), k * 2 ** n + 1], 'Squaring doubles the exponent.');
}

function slvOrder(rng) {
  const [k, p] = [rng.int(1, 3), rng.int(2, 4)];
  const ask = `Three errors in a row are ${powerOfTen(k)}, ${powerOfTen(k * p)} and ${powerOfTen(k * p * p)}. What's the order of the method?`;
  return restIs(ask, p, [k, 1, k * p, p + 1, p + 2], `Each time, the exponent gets ${p} times as large.`);
}

function slvPart(rng) {
  const [e, places, q, n] = [rng.int(1, 9), rng.int(1, 3), rng.int(2, 9), rng.int(2, 3)];
  const right = e * q ** n;
  const ask = `A linear method leaves ${decimal(q, 1)} of the error at each step. The error is ${decimal(e, places)}. How large is it after ${n} steps?`;
  const wrong = [[e * q * n, places + 1], [e * q, places + 1], [right * q, places + n + 1], [right, places + n - 1]]; // prettier-ignore
  return decimalIs(ask, right, places + n, wrong, f(`${decimal(e, places)} ${DOT} ${decimal(q, 1)}^${n}`));
}

function slvSteps(rng) {
  const [q, k] = [rng.pick([2, 3, 4, 5, 10]), rng.int(1, 5)];
  let n = 0;
  while (q ** n < 10 ** k) n += 1;
  const ask = `A method leaves ${f(frac(1, q))} of the error at each step. How many steps make the error at least ${10 ** k} times smaller?`;
  return restIs(ask, n, [n - 1, n + 1, n + 2, 2 * n + 1], `${f(`${q}^{${n}} = ${q ** n}`)} is the first power that's large enough.`);
}

function slvRound(rng) {
  const [a, b, s] = [rng.int(2, 5), rng.int(1, 6), rng.int(0, 5)];
  const ask = `You go round and round with ${f(`g(x) = \\frac{x}{${a}} + ${b}`)}, starting at ${s}. Which number do you have after two rounds?`;
  const wrong = [[s + a * b, a], [s + 2 * a * b, a * a], [s + a * a * b, a * a], [s + a * b + a * a * b, a]]; // prettier-ignore
  return volIs(ask, [s + a * b + a * a * b, a * a], wrong, `After one round, it's ${f(frac(s + a * b, a))}.`);
}

function slvFixed(rng) {
  const [a, b] = [rng.int(2, 6), rng.int(1, 9)];
  const top = a > 2 ? rng.int(1, a - 1) : 1;
  const rule = `${beforeLetter(top, a)}x + ${b}`;
  const wrong = [[a * b, a + top], [b, a], [a * b, top], [top * b, a - top]]; // prettier-ignore
  const why = `${f(`x = ${rule}`)} says ${f(`${beforeLetter(a - top, a)}x = ${b}`)}.`;
  return volIs(`What's the fixed point of ${f(`g(x) = ${rule}`)}?`, [a * b, a - top], wrong, why);
}

function slvSettles(rng) {
  const calm = rng.int(0, 1) === 1;
  const right = f(rng.pick(calm ? CALM_FACTORS : WILD_FACTORS));
  const wrong = rng
    .shuffled(calm ? WILD_FACTORS : CALM_FACTORS)
    .slice(0, 3)
    .map(f);
  const prompt = `Four rules have the same fixed point, but different slopes there. With which slope do the steps ${calm ? 'settle' : 'run away'}?`;
  return { prompt, right, wrong, why: "They settle if the slope is between -1 and 1, and they run away if it's outside." };
}

function slvOtherWay(rng) {
  const [first, b] = [rng.int(3, 19), rng.int(2, 12)];
  const way = rng.pick([1, -1]);
  const size = Math.max(first, b + 1);
  const ask = `A rule runs away, because its slope at the fixed point is ${f(frac(way * size, b))}. You use its inverse function instead. Which slope does that one have there?`;
  const wrong = [[-way * b, size], [-way * size, b], [way * size, b * 2], [size - b, size]]; // prettier-ignore
  return volIs(ask, [way * b, size], wrong, "It's the reciprocal, and now its size is below 1.");
}

function slvDamp(rng) {
  const k = rng.int(11, 29);
  const slope = f(`-${decimal(k, 1)}`);
  const ask = `A rule has the slope ${slope} at its fixed point, so it runs away. You go only half of the way at each step. Which slope does the new rule have? Give a fraction.`;
  const wrong = [[-k, 20], [10 + k, 20], [k - 10, 20], [10 - k, 10]]; // prettier-ignore
  return volIs(ask, [10 - k, 20], wrong, `It's the mean of 1 and ${slope}.`);
}

function slvJump(rng) {
  const [a, s, m, way] = [rng.int(0, 20), nonzero(rng, -6, 6), rng.int(2, 5), rng.pick([1, -1])];
  const [b, c] = [a + s * m, a + s * m + way * s];
  const ask = `A chain goes ${[a, b, c].map((v) => f(String(v))).join(', ')}, and each step is the same part of the one before. Where does it end?`;
  const wrong = [[c + way * s, 1], [a * (m + way) + s * m * m, m + way], [a + b + c, 3], [c * m + s, m]]; // prettier-ignore
  const why = `The steps are ${f(String(s * m))} and ${f(String(way * s))}, so each one is ${f(frac(way, m))} of the one before.`;
  return volIs(ask, [a * (m - way) + s * m * m, m - way], wrong, why);
}

function slvRest(rng) {
  const [q, s, places] = [rng.pick([5, 6, 8, 9]), rng.int(1, 9), rng.int(2, 4)];
  const [top, low] = { 5: [1, 1], 6: [3, 2], 8: [4, 1], 9: [9, 1] }[q];
  const n = div(10 * s * top, low);
  const ask = `A slow method leaves ${decimal(q, 1)} of the error at each step. The last step was ${decimal(s, places)} long. About how large is the error that's left?`;
  const wrong = [[s * q, places + 1], [10 * s, places], [n * 10, places + 1], [n + 10 * s, places + 1]]; // prettier-ignore
  return decimalIs(ask, n, places + 1, wrong, f(`\\frac{${decimal(q, 1)}}{${decimal(10 - q, 1)}} ${DOT} ${decimal(s, places)}`));
}

function slvGolden(rng) {
  const b = rng.int(2, 9);
  const a = b + rng.int(1, 9);
  const ask = `You go round and round with ${f('x = 1 + \\frac{1}{x}')}, and you're at ${f(frac(a, b))}. What comes next?`;
  const wrong = [[a + b, b], [a, a + b], [b, a], [a + 1, b]]; // prettier-ignore
  return volIs(ask, [a + b, a], wrong, f(`1 + ${frac(b, a)}`));
}

function slvDeflate(rng) {
  const [r, p, q] = [nonzero(rng, -4, 4), nonzero(rng, -6, 6), nonzero(rng, -9, 9)];
  const wrong = [[1, -p, q], [1, p, -q], [1, p + r, q], [1, p - r, q], [1, p, q + 1]].map((cs) => poly(cs)); // prettier-ignore
  const ask = `${f(poly([1, p - r, q - r * p, -r * q]))} has the zero ${f(String(r))}. Divide by ${f(bracket(1, -r))}. What's left?`;
  return formulaIs(ask, poly([1, p, q]), wrong, `The sums in Horner's way are 1, ${p}, ${q} and 0.`);
}

function slvOtherZero(rng) {
  const [a, r, s] = [rng.int(1, 4), nonzero(rng, -7, 7), nonzero(rng, -9, 9)];
  const ask = `${f(poly([a, -(a * r + s), r * s]))} has the zero ${f(String(r))}. What's the other one?`;
  const wrong = [[-s, a], [a, s], [s + r, a], [s, a + 1]]; // prettier-ignore
  return volIs(ask, [s, a], wrong, `What's left after the division is ${f(poly([a, -s]))}.`);
}

function slvRemainder(rng) {
  const [a, b, c, r] = [rng.int(1, 5), nonzero(rng, -9, 9), nonzero(rng, -9, 9), nonzero(rng, -4, 4)];
  const v = a * r * r + b * r + c;
  const wrong = [[a * r * r - b * r + c, 1], [a * r + b, 1], [c, 1], [v + r, 1]]; // prettier-ignore
  return volIs(`You divide ${f(poly([a, b, c]))} by ${f(bracket(1, -r))}. What's the remainder?`, [v, 1], wrong, `It's the value at ${f(String(r))}.`);
}

function slvPivot(rng) {
  const column = rng
    .shuffled(upTo(12, (i) => i + 1))
    .slice(0, 4)
    .map((v) => v * rng.pick([1, -1]));
  const size = Math.max(...column.map(abs));
  const right = rng.int(0, 2) ? -size : size;
  column[column.findIndex((v) => abs(v) === size)] = right;
  const ask = `The first column of a system is ${column.map((v) => f(String(v))).join(', ')}. Which number does partial pivoting take?`;
  return formulaIs(ask, String(right), column.map(String), "It's the one with the largest size, whatever its sign is.");
}

function slvFactor(rng) {
  const [a, b] = [nonzero(rng, -12, 12), nonzero(rng, -9, 9)];
  const ask = `The pivot is ${f(String(a))}, and the number below it is ${f(String(b))}. How many times the pivot's row do you take away from the row below?`;
  const wrong = [[a, b], [-b, a], [b, 1], [b, a + 13]]; // prettier-ignore
  return volIs(ask, [b, a], wrong, f(`\\frac{${b}}{${a}}`));
}

function slvWork(rng) {
  const [n, k, t] = [100 * rng.int(1, 9), rng.pick([2, 3, 4, 5, 10]), rng.int(1, 9)];
  const ask = `Elimination takes ${t} second${plural(t)} for ${n} equations. About how many seconds does it take for ${k * n}?`;
  const why = `The work grows with the third power: ${f(`${k}^3 = ${k ** 3}`)}`;
  return restIs(ask, t * k ** 3, [t * k, t * k * k, t + k ** 3, t * k ** 3 + k], why);
}

function slvSystem(rng) {
  const [a, b, d, e, c, g] = [rng.int(3, 9), rng.int(1, 2), rng.int(1, 2), rng.int(3, 9), rng.int(5, 30), rng.int(5, 30)];
  const said = `${f(`${a}x + ${inFront(b)}y = ${c}`)} and ${f(`${inFront(d)}x + ${e}y = ${g}`)}, starting with zeros.`;
  return [said, a, b, c, d, e, g];
}

function slvJacobi(rng) {
  const [said, a, b, c, , e, g] = slvSystem(rng);
  const wrong = [[c, a], [c * e + b * g, a * e], [c - b * g, a], [c * e - b * g, a * e + 1]]; // prettier-ignore
  const why = `After the first round, ${f(`y = ${frac(g, e)}`)}. Put it into the first equation.`;
  return volIs(`Jacobi's method solves ${said} What's ${f('x')} after the second round?`, [c * e - b * g, a * e], wrong, why);
}

function slvSeidel(rng) {
  const [said, a, , c, d, e, g] = slvSystem(rng);
  const wrong = [[g, e], [g * a + d * c, a * e], [g - d * c, e], [g * a - d * c, a * e + 1]]; // prettier-ignore
  const why = `First, ${f(`x = ${frac(c, a)}`)}, and it's used at once.`;
  return volIs(`The Gauss-Seidel method solves ${said} What's ${f('y')} after the first round?`, [g * a - d * c, a * e], wrong, why);
}

function slvStrong(rng) {
  const row = (r) => f(`(${r.join(', ')})`);
  const right = row(rng.pick(KEPT_ROWS));
  const wrong = rng.shuffled(LOST_ROWS).slice(0, 3).map(row);
  const prompt = "In four rows of a system, the first number is the one on the diagonal. Which row passes the test for Jacobi's method?";
  const why = 'The size of the number on the diagonal has to be larger than the sizes of all the others together.';
  return { prompt, right, wrong, why };
}

function slvTolerance(rng) {
  const [k, n] = [rng.int(2, 5), rng.int(2, 90) * 10];
  const ask = `The relative tolerance is ${powerOfTen(k)}, and the solution is near ${n}. How short does a step have to be, so that the program stops?`;
  return decimalIs(ask, n, k, [[n, k + 1], [n, k - 1], [1, k], [2 * n, k]], f(`${n} ${DOT} 10^{-${k}}`)); // prettier-ignore
}

function slvFlat(rng) {
  const [e, places, m] = [rng.int(1, 9), rng.int(2, 4), rng.pick([2, 3, 4, 5, 20, 30, 50])];
  const height = decimal(e * m, places);
  const ask = `The value at your guess is ${height}, and the slope there is ${m}. About how far are you from the zero?`;
  const wrong = [[e * m * m, places], [e * m, places], [e, places + 1], [e, places - 1]]; // prettier-ignore
  return decimalIs(ask, e, places, wrong, f(`\\frac{${height}}{${m}}`));
}

/** Triangles with whole sides a < b, and an angle between them of 60° or 120°: a, b and the side across. */
// prettier-ignore
const SIXTY = [[3, 8, 7], [5, 8, 7], [7, 15, 13], [8, 15, 13], [5, 21, 19], [16, 21, 19]];
// prettier-ignore
const WIDE = [[3, 5, 7], [7, 8, 13], [5, 16, 19], [11, 24, 31], [7, 33, 37], [9, 15, 21]];
/** Parallelograms with whole diagonals: the sides, then the diagonals. */
// prettier-ignore
const FRAMES = [[4, 7, 7, 9], [6, 7, 7, 11], [6, 13, 11, 17], [7, 9, 8, 14], [7, 11, 12, 14], [8, 9, 11, 13], [8, 11, 9, 17], [9, 13, 10, 20],
  [10, 11, 9, 19], [11, 13, 16, 18], [11, 17, 12, 26]];
/** Triangles with whole sides and a whole area. */
// prettier-ignore
const HERONIAN = [[5, 5, 6, 12], [5, 5, 8, 12], [4, 13, 15, 24], [9, 10, 17, 36], [7, 15, 20, 42], [10, 13, 13, 60], [13, 13, 24, 60], [6, 25, 29, 60],
  [11, 13, 20, 66], [13, 14, 15, 84], [10, 17, 21, 84], [12, 17, 25, 90], [13, 20, 21, 126]];
/** Twice the sine of an angle is the root of this number. */
const SINE_ROOTS = { 30: 1, 45: 2, 60: 3, 90: 4, 120: 3, 135: 2, 150: 1 };

/** A question whose answer is a number times a root. Roots of 1 and 4 are written as numbers. */
function timesRoot(ask, k, root, wrong, why) {
  const short = ([n, r]) => (r === 1 || r === 4 ? [r === 4 ? 2 * n : n, 1] : [n, r]);
  const tex = ([n, r]) => (r === 1 ? String(n) : `${inFront(n)}${ROOT}{${r}}`);
  const right = short([k, root]);
  const near = (list) => list.map(short).filter(([n, r]) => n !== right[0] || r !== right[1]);
  return {
    prompt: `${ask} Give the exact value.`,
    right: f(tex(right)),
    accept: [right[1] === 1 ? String(right[0]) : `${inFront(right[0])}sqrt(${right[1]})`],
    match: 'math',
    form: 'simplest',
    wrong: near(wrong).map((w) => f(tex(w))),
    more: near([1, 2, 3, 4].map((n) => [k + n, root])).map((w) => f(tex(w))),
    why,
  };
}

const except = (list, right) => list.filter((w) => w !== right);

/** Two sides, the side across, and whether the angle between them is 120° instead of 60°. */
function legsAndAngle(rng) {
  const [wide, k] = [rng.int(0, 1) === 1, rng.int(1, 3)];
  const [a, b, c] = rng.pick(wide ? WIDE : SIXTY).map((v) => v * k);
  return rng.int(0, 1) ? [b, a, c, wide] : [a, b, c, wide];
}

// prettier-ignore
const ANGLE_PAIRS = [[30, 45], [30, 60], [30, 90], [30, 120], [30, 135], [45, 30], [45, 60], [45, 90], [45, 120], [60, 30], [60, 45], [60, 90], [120, 30],
  [120, 45], [135, 30], [90, 45], [90, 60]];
const PRODUCT_ROOTS = { 1: [1, 1], 2: [1, 2], 3: [1, 3], 4: [1, 4], 6: [1, 6], 8: [2, 2], 9: [3, 1], 12: [2, 3] };

function triSines(rng) {
  const [first, second] = rng.pick(ANGLE_PAIRS);
  const [p, q, m] = [SINE_ROOTS[first], SINE_ROOTS[second], rng.int(1, 6)];
  const given = p * m; // b = given * sqrt(q/p) = m * sqrt(p*q)
  const [k, root] = PRODUCT_ROOTS[p * q];
  const wrong = [
    [given, q],
    [m, q === 4 ? 3 : q],
    [given, 1],
    [2 * m * k, root],
  ];
  const why = `By the law of sines, it's ${f(`\\frac{${given}\\sin ${second}^\\circ}{\\sin ${first}^\\circ}`)}.`;
  return timesRoot(`In a triangle, a = ${given}, A = ${first}° and B = ${second}°. How long is b?`, m * k, root, wrong, why);
}

function triSineOf(rng) {
  const d = rng.int(3, 9);
  const [n, long, b] = [rng.int(1, d - 1), rng.int(4, 15), rng.int(2, 12)];
  const a = Math.max(long, b + 1);
  const near = [
    [n * a, d * b],
    [n, d],
    [b, a],
    [n * b, d * (a + b)],
  ];
  const why = `The sines go with the sides: ${f(`\\sin B = ${over(b, a)} ${DOT} ${frac(n, d)}`)}.`;
  return fractionOf(`In a triangle, a = ${a} and b = ${b}. What is ${f('\\sin B')}?`, `\\sin A = ${frac(n, d)}`, n * b, d * a, near, why);
}

function triCount(rng) {
  const [h, which] = [rng.int(3, 12), rng.int(0, 4)];
  const b = 2 * h;
  const sizes = [rng.int(1, h - 1), h, rng.int(h + 1, b - 1), rng.int(b, b + 9), rng.int(b, b + 9) + 1];
  const a = sizes[which];
  const height = `The height is ${f(`${b}\\sin 30^\\circ = ${h}`)}`;
  const count = [0, 1, 2, 1, 1][which];
  return {
    prompt: `How many different triangles have a = ${a}, b = ${b} and A = ${which === 4 ? 150 : 30}°?`,
    right: f(String(count)),
    accept: [String(count)],
    match: 'math',
    wrong: except([0, 1, 2, 3], count).map((n) => f(String(n))),
    why: [
      `${height}, and ${a} is too short to reach the third side.`,
      `${height}, so the side just reaches, at a right angle.`,
      `${height}. ${a} is between the height and ${b}, so there are two places.`,
      "The side across from the angle isn't the shorter one, so there's only one place.",
      'Across from an obtuse angle is the longest side, and that fits here.',
    ][which],
  };
}

function triAcross(rng) {
  const [a, b, c, wide] = legsAndAngle(rng);
  const why = `By the law of cosines, ${f(`${a}^2 + ${b}^2 ${wide ? '+' : '-'} ${a * b} = ${c * c}`)}. The cosine is ${f(frac(wide ? -1 : 1, 2))}.`;
  const near = except([a + b, Math.max(a, b), abs(a - b), c + 1], c);
  return length(`In a triangle, a = ${a}, b = ${b} and C = ${wide ? 120 : 60}°. How long is c?`, c, near, why);
}

const cosineOf = (a, b, c) => `\\frac{${a}^2 + ${b}^2 - ${c}^2}{2 ${DOT} ${a} ${DOT} ${b}}`;

function triAngle(rng) {
  const [a, b, c, wide] = legsAndAngle(rng);
  const right = wide ? 120 : 60;
  const why = f(`\\cos C = ${cosineOf(a, b, c)} = ${frac(wide ? -1 : 1, 2)}`);
  return degrees(`In a triangle, a = ${a}, b = ${b} and c = ${c}. How large is C?`, right, except([30, 45, 60, 90, 120, 150], right), why);
}

function triCosine(rng) {
  const [a, b] = [rng.int(2, 9), rng.int(2, 9)];
  const c = rng.int(abs(a - b) + 1, a + b - 1);
  const [n, d] = [a * a + b * b - c * c, 2 * a * b];
  const near = [
    [-n, d],
    [n, a * b],
    [a * a + c * c - b * b, 2 * a * c],
    [b * b + c * c - a * a, 2 * b * c],
  ];
  const why = `The law of cosines, turned around: ${f(cosineOf(a, b, c))}. The side across from C is subtracted.`;
  return fractionOf('What is the cosine of C?', `a = ${a}, b = ${b}, c = ${c}`, n, d, near, why);
}

function triArea(rng) {
  const [angleThere, m, n] = [rng.pick([30, 45, 60, 90, 120, 135, 150]), rng.int(1, 6), rng.int(3, 12)];
  const root = SINE_ROOTS[angleThere];
  const [a, b] = rng.int(0, 1) ? [n, 4 * m] : [4 * m, n];
  const wrong = [
    [2 * m * n, root],
    [m * n, { 1: 3, 2: 3, 3: 1, 4: 3 }[root]],
    [2 * m * n, 4],
    [4 * m * n, root],
  ];
  const line = f(`${frac(1, 2)} ${DOT} ${a} ${DOT} ${b} ${DOT} \\sin ${angleThere}^\\circ`);
  const why = `Half the product of the two sides, times the sine of the angle between them: ${line}.`;
  return timesRoot(`In a triangle, a = ${a}, b = ${b} and C = ${angleThere}°. How large is its area?`, m * n, root, wrong, why);
}

function triHeron(rng) {
  const sides = rng.pick(HERONIAN);
  const k = rng.int(1, 2);
  const [a, b, c] = sides.map((v) => v * k);
  const area = sides[3] * k * k;
  const s = (a + b + c) / 2;
  const line = f(`${ROOT}{${s} ${DOT} ${s - a} ${DOT} ${s - b} ${DOT} ${s - c}} = ${area}`);
  const near = except([Math.floor((a * b) / 2), 2 * area, a + b + c, Math.floor((b * c) / 2)], area);
  return length(
    `A triangle has the sides ${a}, ${b} and ${c}. How large is its area?`,
    area,
    near,
    `Half of the perimeter is ${s}. Heron's formula gives ${line}.`,
  );
}

function triCircle(rng) {
  const [angleThere, r, back] = [rng.pick([30, 45, 60, 90, 120, 135, 150]), rng.int(2, 15), rng.int(0, 1)];
  const root = SINE_ROOTS[angleThere];
  if (back && (root === 1 || root === 4)) {
    const side = root === 1 ? r : 2 * r;
    const given = `A side of a triangle is ${side} long, and the angle across from it is ${angleThere}°.`;
    const why = `The side divided by the sine of its angle is the diameter, ${2 * r}.`;
    return length(`${given} How large is the radius of the circle through the corners?`, r, except([2 * r, side, 4 * r, r + 1], r), why);
  }
  const wrong = [
    [2 * r, root],
    [r, { 1: 2, 2: 3, 3: 2, 4: 3 }[root]],
    [r, 1],
    [r, 4],
  ];
  const ask = `The circle through the corners of a triangle has the radius ${r}. One angle is ${angleThere}°. How long is the side across from it?`;
  return timesRoot(ask, r, root, wrong, `It's the diameter times the sine: ${f(`${2 * r}\\sin ${angleThere}^\\circ`)}.`);
}

const bearing = (d) => `${String(d % 360).padStart(3, '0')}°`;

function triBearing(rng) {
  const [first, turn] = [5 * rng.int(0, 71), 5 * rng.int(3, 33)];
  if (rng.int(0, 1)) {
    const back = (first + 180) % 360;
    const near = except([(360 - first) % 360, (first + 90) % 360, first, (first + 270) % 360], back);
    const why = `Back is half a turn further, ${f(`${first} ${first < 180 ? '+' : '-'} 180 = ${back}`)}.`;
    return degrees(`A ship leaves the harbor on a bearing of ${bearing(first)}. Which bearing leads straight back?`, back, near, why);
  }
  const right = 180 - turn;
  const ask = `A ship changes its bearing from ${bearing(first)} to ${bearing(first + turn)}. How large is the angle in the triangle at the turning point?`;
  const why = `The ship turns by ${turn}°. Straight on would be 180°, so the angle is ${f(`180 - ${turn} = ${right}`)} degrees.`;
  return degrees(ask, right, except([turn, 360 - turn, 180 + turn, abs(90 - turn)], right), why);
}

function triCourse(rng) {
  const [a, b, c, wide] = legsAndAngle(rng);
  const [first, turn] = [10 * rng.int(0, 35), wide ? 60 : 120];
  const trip = `A ship sails ${a} km on a bearing of ${bearing(first)}, and then ${b} km on a bearing of ${bearing(first + turn)}.`;
  const line = f(`${a}^2 + ${b}^2 ${wide ? '+' : '-'} ${a * b} = ${c * c}`);
  const why = `It turns by ${turn}°, so the angle in the triangle is ${180 - turn}°. By the law of cosines, ${line}.`;
  return length(`${trip} How many kilometers is it from the start?`, c, except([a + b, Math.max(a, b), abs(a - b), c + 1], c), why);
}

function triFrame(rng) {
  const [frame, k] = [rng.pick(FRAMES), rng.int(1, 3)];
  const [a, b, one, two] = frame.map((v) => v * k);
  const [e, g] = rng.int(0, 1) ? [two, one] : [one, two];
  const squares = f(`2(${a}^2 + ${b}^2) = ${2 * (a * a + b * b)}`);
  const why = `The squares of both diagonals together are ${squares}. Take away ${f(`${e}^2 = ${e * e}`)}, and ${g * g} is left.`;
  const near = except([e, a + b, abs(b - a), 2 * a, g + 1], g);
  return length(`A parallelogram has the sides ${a} and ${b}, and one diagonal is ${e} long. How long is the other one?`, g, near, why);
}

function angleLetter(rng) {
  const [x, a, b] = [rng.int(10, 25), rng.int(2, 4), rng.int(2, 20)];
  if (rng.int(0, 1)) {
    const c = 180 - (a + 1) * x - b;
    return xIs(
      'Two angles make a straight line. Their sizes in degrees are in this equation. Solve for x.',
      `(${poly([1, c])}) + (${poly([a, b])}) = 180`,
      x,
      1,
      [
        [180, a + 1],
        [90 - b - c, a + 1],
        [x + b, 1],
      ],
      `Add like terms: ${f(`${poly([a + 1, b + c])} = 180`)}. ${undo(b + c)} both sides: ${f(`${poly([a + 1, 0])} = ${180 - b - c}`)}. ` +
        `Then divide by ${f(a + 1)}: ${f(`x = ${x}`)}.`,
    );
  }
  const d = a + rng.int(1, 4);
  const c = b - (d - a) * x;
  return xIs(
    'Two lines cross, and these are the sizes of two opposite angles, in degrees. Solve for x.',
    `${poly([a, b])} = ${poly([d, c])}`,
    x,
    1,
    [
      [180 - b - c, a + d],
      [b + c, d - a],
      [x + b, 1],
    ],
    `Opposite angles are equal. Subtract ${f(poly([a, 0]))} from both sides: ${f(`${b} = ${poly([d - a, c])}`)}. ` +
      `${undo(c)} both sides: ${f(`${b - c} = ${poly([d - a, 0])}`)}. So ${f(`x = ${x}`)}.`,
  );
}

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
  'order-ops': kind('arithmetic', 'Order of operations', 'entry', orderOps),
  negatives: kind('arithmetic', 'Negative numbers', 'entry', negatives),
  'percent-of': kind('arithmetic', 'Percentages', 'entry', percentOf),
  'percent-change': kind('arithmetic', 'Percentages', 'intermediate', percentChange),
  'fraction-add': kind('arithmetic', 'Fractions', 'intermediate', fractionAdd),
  'fraction-times': kind('arithmetic', 'Fractions', 'intermediate', fractionTimes),
  'signed-power': kind('arithmetic', 'Powers', 'intermediate', signedPower),
  'power-rules': kind('arithmetic', 'Powers', 'advanced', powerRules),
  'eq-one': kind('equations', 'One and two steps', 'entry', eqOne),
  'eq-two': kind('equations', 'One and two steps', 'entry', eqTwo),
  'eq-paren': kind('equations', 'Parentheses and fractions', 'intermediate', eqParen),
  'eq-fraction': kind('equations', 'Parentheses and fractions', 'intermediate', eqFraction),
  'eq-both': kind('equations', 'Letters on both sides', 'intermediate', eqBoth),
  'eq-ratio': kind('equations', 'Letters on both sides', 'advanced', eqRatio),
  inequality: kind('equations', 'Inequalities', 'advanced', inequality),
  system: kind('equations', 'Two equations', 'expert', system),
  'expand-two': kind('quadratics', 'Multiplying out', 'entry', expandTwo),
  'factor-common': kind('quadratics', 'Factoring', 'entry', factorCommon),
  'factor-quad': kind('quadratics', 'Factoring', 'intermediate', factorQuad),
  'factor-squares': kind('quadratics', 'Factoring', 'intermediate', factorSquares),
  'quad-factor': kind('quadratics', 'Quadratic equations', 'intermediate', quadFactor),
  'quad-square': kind('quadratics', 'Quadratic equations', 'intermediate', quadSquare),
  'quad-lead': kind('quadratics', 'Quadratic equations', 'advanced', quadLead),
  'quad-formula': kind('quadratics', 'Quadratic equations', 'expert', quadFormula),
  'angle-pair': kind('angles', 'Angles that add up', 'entry', anglePair),
  'angle-around': kind('angles', 'Angles that add up', 'intermediate', angleAround),
  'angle-crossing': kind('angles', 'Lines that cross', 'entry', angleCrossing),
  'angle-parallel': kind('angles', 'Parallel lines', 'intermediate', angleParallel),
  'angle-triangle': kind('angles', 'Triangles', 'entry', angleTriangle),
  'angle-isosceles': kind('angles', 'Triangles', 'intermediate', angleIsosceles),
  'angle-outside': kind('angles', 'Triangles', 'advanced', angleOutside),
  'angle-polygon': kind('angles', 'Polygons', 'advanced', anglePolygon),
  'right-hypotenuse': kind('right-triangles', 'Pythagoras', 'entry', rightHypotenuse),
  'right-leg': kind('right-triangles', 'Pythagoras', 'entry', rightLeg),
  'right-distance': kind('right-triangles', 'Distances', 'intermediate', rightDistance),
  'right-altitude': kind('right-triangles', 'The altitude', 'advanced', rightAltitude),
  'right-special': kind('right-triangles', 'Special triangles', 'intermediate', rightSpecial),
  'right-ratio': kind('right-triangles', 'Sine, cosine and tangent', 'intermediate', rightRatio),
  'circle-chord': kind('circles', 'Chords', 'intermediate', circleChord),
  'circle-tangent': kind('circles', 'Tangents', 'intermediate', circleTangent),
  'circle-inscribed': kind('circles', 'Angles on a circle', 'entry', circleInscribed),
  'circle-four': kind('circles', 'Angles on a circle', 'entry', circleFour),
  'circle-cross': kind('circles', 'Lines that cross', 'advanced', circleCross),
  'circle-products': kind('circles', 'Lines that cross', 'advanced', circleProducts),
  'circle-arc': kind('circles', 'Lengths with pi', 'intermediate', circleArc),
  'area-triangle': kind('area', 'Triangles', 'entry', areaTriangle),
  'area-trapezoid': kind('area', 'Four sides', 'intermediate', areaTrapezoid),
  'area-diagonals': kind('area', 'Four sides', 'intermediate', areaDiagonals),
  'area-circle': kind('area', 'Circles', 'entry', areaCircle),
  'area-sector': kind('area', 'Circles', 'intermediate', areaSector),
  'solid-box': kind('area', 'Solids', 'entry', solidBox),
  'solid-round': kind('area', 'Solids', 'intermediate', solidRound),
  'solid-sphere': kind('area', 'Solids', 'advanced', solidSphere),
  'grid-midpoint': kind('coordinates', 'Points on a grid', 'entry', gridMidpoint),
  'grid-slope': kind('coordinates', 'Points on a grid', 'entry', gridSlope),
  'grid-circle': kind('coordinates', 'Points on a grid', 'intermediate', gridCircle),
  'move-slide': kind('coordinates', 'Slides', 'entry', moveSlide),
  'move-mirror': kind('coordinates', 'Reflections', 'entry', moveMirror),
  'move-turn': kind('coordinates', 'Turns', 'intermediate', moveTurn),
  'move-scale': kind('coordinates', 'Larger and smaller', 'entry', moveScale),
  'fn-value': kind('functions', 'Values', 'entry', fnValue),
  'fn-solve': kind('functions', 'Values', 'entry', fnSolve),
  'fn-domain': kind('functions', 'Domain and range', 'intermediate', fnDomain),
  'fn-range': kind('functions', 'Domain and range', 'intermediate', fnRange),
  'fn-slide': kind('functions', 'Moving graphs', 'intermediate', fnSlide),
  'fn-chain': kind('functions', 'One after another', 'entry', fnChain),
  'fn-rate': kind('functions', 'Average rate of change', 'entry', fnRate),
  'fn-inverse': kind('functions', 'Inverse functions', 'intermediate', fnInverse),
  'cx-sum': kind('complex', 'Adding and subtracting', 'entry', cxSum),
  'cx-product': kind('complex', 'Multiplying', 'entry', cxProduct),
  'cx-power': kind('complex', 'Powers of i', 'entry', cxPower),
  'cx-over': kind('complex', 'Dividing', 'intermediate', cxOver),
  'cx-solve': kind('complex', 'Quadratic equations', 'intermediate', cxSolve),
  'cx-size': kind('complex', 'The complex plane', 'entry', cxSize),
  'cx-turn': kind('complex', 'The complex plane', 'intermediate', cxTurn),
  'zf-remainder': kind('rational', 'Dividing', 'entry', zfRemainder),
  'zf-others': kind('rational', 'Finding zeros', 'intermediate', zfOthers),
  'zf-sign': kind('rational', 'Inequalities', 'intermediate', zfSign),
  'zf-add': kind('rational', 'Adding fractions', 'intermediate', zfAdd),
  'zf-solve': kind('rational', 'Equations with fractions', 'intermediate', zfSolve),
  'zf-level': kind('rational', 'Asymptotes', 'entry', zfLevel),
  'zf-break': kind('rational', 'Asymptotes', 'intermediate', zfBreak),
  'zf-root': kind('rational', 'Equations with roots', 'intermediate', zfRoot),
  'lg-value': kind('logarithms', 'Values', 'entry', lgValue),
  'lg-rule': kind('logarithms', 'Rules', 'intermediate', lgRule),
  'lg-undo': kind('logarithms', 'Equations with logarithms', 'entry', lgUndo),
  'lg-exponent': kind('logarithms', 'Equations with x in the exponent', 'intermediate', lgExponent),
  'lg-two': kind('logarithms', 'Equations with logarithms', 'advanced', lgTwo),
  'lg-domain': kind('logarithms', 'Graphs', 'entry', lgDomain),
  'lg-level': kind('logarithms', 'Graphs', 'entry', lgLevel),
  'lg-steps': kind('logarithms', 'Growth', 'entry', lgSteps),
  'sq-next': kind('sequences', 'Rules', 'entry', sqNext),
  'sq-place': kind('sequences', 'Terms', 'entry', sqPlace),
  'sq-rule': kind('sequences', 'Rules', 'intermediate', sqRule),
  'sq-power': kind('sequences', 'Terms', 'intermediate', sqPower),
  'sq-recursive': kind('sequences', 'Terms', 'entry', sqRecursive),
  'sq-sigma': kind('sequences', 'Sums', 'entry', sqSigma),
  'sq-ends': kind('sequences', 'Sums', 'intermediate', sqEnds),
  'sq-factor': kind('sequences', 'Sums', 'advanced', sqFactor),
  'sq-endless': kind('sequences', 'Sums', 'advanced', sqEndless),
  'sq-choose': kind('sequences', "Pascal's triangle", 'intermediate', sqChoose),
  'uc-value': kind('unit-circle', 'Exact values', 'entry', ucValue),
  'uc-tangent': kind('unit-circle', 'Exact values', 'intermediate', ucTangent),
  'uc-radians': kind('unit-circle', 'Radians', 'entry', ucRadians),
  'uc-degrees': kind('unit-circle', 'Radians', 'entry', ucDegrees),
  'uc-coterminal': kind('unit-circle', 'Angles that turn', 'entry', ucCoterminal),
  'uc-reference': kind('unit-circle', 'Angles that turn', 'entry', ucReference),
  'uc-arc': kind('unit-circle', 'Arcs and sectors', 'intermediate', ucArc),
  'uc-sector': kind('unit-circle', 'Arcs and sectors', 'intermediate', ucSector),
  'uc-other': kind('unit-circle', 'One gives the others', 'intermediate', ucOther),
  'uc-back': kind('unit-circle', 'Exact values', 'advanced', ucBack),
  'wv-height': kind('waves', 'Heights', 'entry', wvHeight),
  'wv-middle': kind('waves', 'Heights', 'entry', wvMiddle),
  'wv-period': kind('waves', 'Length', 'entry', wvPeriod),
  'wv-factor': kind('waves', 'Length', 'intermediate', wvFactor),
  'wv-shift': kind('waves', 'Shift', 'intermediate', wvShift),
  'wv-tangent': kind('waves', 'The tangent', 'intermediate', wvTangent),
  'wv-value': kind('waves', 'Formulas', 'intermediate', wvValue),
  'wv-read': kind('waves', 'Formulas', 'advanced', wvRead),
  'wv-sum': kind('waves', 'Sums and tones', 'advanced', wvSum),
  'wv-tone': kind('waves', 'Sums and tones', 'entry', wvTone),
  'id-shorten': kind('identities', 'Short forms', 'entry', idShorten),
  'id-value': kind('identities', 'Sums of angles', 'entry', idValue),
  'id-join': kind('identities', 'Sums of angles', 'intermediate', idJoin),
  'id-tangent': kind('identities', 'Sums of angles', 'intermediate', idTangent),
  'id-double': kind('identities', 'Double angles', 'entry', idDouble),
  'id-double-sine': kind('identities', 'Double angles', 'intermediate', idDoubleSine),
  'id-one': kind('identities', 'Double angles', 'intermediate', idOne),
  'id-square': kind('identities', 'Squares and products', 'intermediate', idSquare),
  'id-product': kind('identities', 'Squares and products', 'advanced', idProduct),
  'id-height': kind('identities', 'Waves together', 'advanced', idHeight),
  'id-beats': kind('identities', 'Waves together', 'entry', idBeats),
  'te-inverse': kind('trig-equations', 'Inverse functions', 'entry', teInverse),
  'te-back': kind('trig-equations', 'Inverse functions', 'intermediate', teBack),
  'te-triangle': kind('trig-equations', 'Inverse functions', 'intermediate', teTriangle),
  'te-turn': kind('trig-equations', 'Solutions', 'entry', teTurn),
  'te-all': kind('trig-equations', 'Solutions', 'intermediate', teAll),
  'te-count': kind('trig-equations', 'Solutions', 'intermediate', teCount),
  'te-linear': kind('trig-equations', 'Algebra first', 'entry', teLinear),
  'te-quadratic': kind('trig-equations', 'Algebra first', 'advanced', teQuadratic),
  'te-tangent': kind('trig-equations', 'With an identity', 'intermediate', teTangent),
  'te-double': kind('trig-equations', 'With an identity', 'advanced', teDouble),
  'te-reach': kind('trig-equations', 'With an identity', 'intermediate', teReach),
  'te-above': kind('trig-equations', 'Stretches', 'intermediate', teAbove),
  'te-time': kind('trig-equations', 'Stretches', 'advanced', teTime),
  'tri-sines': kind('triangles', 'Law of sines', 'entry', triSines),
  'tri-sine-of': kind('triangles', 'Law of sines', 'intermediate', triSineOf),
  'tri-count': kind('triangles', 'Law of sines', 'advanced', triCount),
  'tri-across': kind('triangles', 'Law of cosines', 'entry', triAcross),
  'tri-angle': kind('triangles', 'Law of cosines', 'intermediate', triAngle),
  'tri-cosine': kind('triangles', 'Law of cosines', 'intermediate', triCosine),
  'tri-area': kind('triangles', 'Areas and circles', 'entry', triArea),
  'tri-heron': kind('triangles', 'Areas and circles', 'intermediate', triHeron),
  'tri-circle': kind('triangles', 'Areas and circles', 'intermediate', triCircle),
  'tri-bearing': kind('triangles', 'Out in the world', 'entry', triBearing),
  'tri-course': kind('triangles', 'Out in the world', 'advanced', triCourse),
  'tri-frame': kind('triangles', 'Out in the world', 'advanced', triFrame),
  'vec-between': kind('vectors', 'Arrows', 'entry', vecBetween),
  'vec-length': kind('vectors', 'Arrows', 'entry', vecLength),
  'vec-mix': kind('vectors', 'Arrows', 'intermediate', vecMix),
  'vec-dot': kind('vectors', 'The dot product', 'entry', vecDot),
  'vec-right': kind('vectors', 'The dot product', 'intermediate', vecRight),
  'vec-angle': kind('vectors', 'The dot product', 'intermediate', vecAngle),
  'vec-parts': kind('vectors', 'Polar coordinates', 'intermediate', vecParts),
  'vec-direction': kind('vectors', 'Polar coordinates', 'intermediate', vecDirection),
  'vec-names': kind('vectors', 'Polar coordinates', 'entry', vecNames),
  'vec-curve': kind('vectors', 'Polar coordinates', 'intermediate', vecCurve),
  'vec-turns': kind('vectors', 'Polar form', 'entry', vecTurns),
  'vec-power': kind('vectors', 'Polar form', 'advanced', vecPower),
  'vec-roots': kind('vectors', 'Polar form', 'advanced', vecRoots),
  'conic-center': kind('conics', 'Circles', 'entry', conicCenter),
  'conic-radius': kind('conics', 'Circles', 'intermediate', conicRadius),
  'conic-focus': kind('conics', 'Parabolas', 'entry', conicFocus),
  'conic-directrix': kind('conics', 'Parabolas', 'intermediate', conicDirectrix),
  'conic-dish': kind('conics', 'Parabolas', 'intermediate', conicDish),
  'conic-axis': kind('conics', 'Ellipses', 'entry', conicAxis),
  'conic-ellipse-focus': kind('conics', 'Ellipses', 'entry', conicEllipseFocus),
  'conic-flatness': kind('conics', 'Ellipses', 'intermediate', conicFlatness),
  'conic-near': kind('conics', 'Ellipses', 'intermediate', conicNear),
  'conic-branch-focus': kind('conics', 'Hyperbolas', 'entry', conicBranchFocus),
  'conic-slope': kind('conics', 'Hyperbolas', 'entry', conicSlope),
  'conic-kind': kind('conics', 'Which curve?', 'entry', conicKind),
  'conic-meet': kind('conics', 'Where curves meet', 'advanced', conicMeet),
  'space-where': kind('space', 'Curves with a clock', 'entry', spaceWhere),
  'space-clock': kind('space', 'Curves with a clock', 'intermediate', spaceClock),
  'space-speed': kind('space', 'Curves with a clock', 'entry', spaceSpeed),
  'space-wheel': kind('space', 'Curves with a clock', 'intermediate', spaceWheel),
  'space-throw': kind('space', 'Curves with a clock', 'intermediate', spaceThrow),
  'space-far': kind('space', 'Points and spheres', 'entry', spaceFar),
  'space-center': kind('space', 'Points and spheres', 'intermediate', spaceCenter),
  'space-radius': kind('space', 'Points and spheres', 'intermediate', spaceRadius),
  'space-dot': kind('space', 'Arrows in space', 'entry', spaceDot),
  'space-right': kind('space', 'Arrows in space', 'intermediate', spaceRight),
  'space-cross': kind('space', 'Arrows in space', 'intermediate', spaceCross),
  'space-plane': kind('space', 'Planes', 'intermediate', spacePlane),
  'space-gap': kind('space', 'Planes', 'intermediate', spaceGap),
  'space-hit': kind('space', 'Planes', 'advanced', spaceHit),
  'mat-stairs': kind('matrices', 'Systems', 'entry', matStairs),
  'mat-three': kind('matrices', 'Systems', 'intermediate', matThree),
  'mat-free': kind('matrices', 'Systems', 'intermediate', matFree),
  'mat-add': kind('matrices', 'Matrices', 'entry', matAdd),
  'mat-times': kind('matrices', 'Matrices', 'intermediate', matTimes),
  'mat-move': kind('matrices', 'Matrices', 'entry', matMove),
  'mat-build': kind('matrices', 'Matrices', 'intermediate', matBuild),
  'mat-det': kind('matrices', 'Determinants and inverses', 'entry', matDet),
  'mat-det-three': kind('matrices', 'Determinants and inverses', 'intermediate', matDetThree),
  'mat-area': kind('matrices', 'Determinants and inverses', 'intermediate', matArea),
  'mat-inverse': kind('matrices', 'Determinants and inverses', 'intermediate', matInverse),
  'mat-steady': kind('matrices', 'Chances and fractions', 'advanced', matSteady),
  'mat-apart': kind('matrices', 'Chances and fractions', 'intermediate', matApart),
  'lim-value': kind('limits', 'Limits', 'entry', limValue),
  'lim-cancel': kind('limits', 'Limits', 'entry', limCancel),
  'lim-cancel-two': kind('limits', 'Limits', 'intermediate', limCancelTwo),
  'lim-root': kind('limits', 'Limits', 'intermediate', limRoot),
  'lim-side': kind('limits', 'Without end', 'entry', limSide),
  'lim-far': kind('limits', 'Without end', 'entry', limFar),
  'lim-far-root': kind('limits', 'Without end', 'intermediate', limFarRoot),
  'lim-sine': kind('limits', 'Limits', 'intermediate', limSine),
  'lim-meet': kind('limits', 'Gaps', 'intermediate', limMeet),
  'lim-quotient': kind('limits', 'Slopes and areas', 'intermediate', limQuotient),
  'lim-rate': kind('limits', 'Slopes and areas', 'intermediate', limRate),
  'lim-tangent': kind('limits', 'Slopes and areas', 'intermediate', limTangent),
  'lim-area': kind('limits', 'Slopes and areas', 'entry', limArea),
  'lim-derivative': kind('limits', 'Slopes and areas', 'intermediate', limDerivative),
  'der-power': kind('derivatives', 'Powers', 'entry', derPower),
  'der-slope': kind('derivatives', 'Powers', 'entry', derSlope),
  'der-level': kind('derivatives', 'Powers', 'entry', derLevel),
  'der-root': kind('derivatives', 'Powers', 'intermediate', derRoot),
  'der-numbers': kind('derivatives', 'Products and quotients', 'entry', derNumbers),
  'der-product': kind('derivatives', 'Products and quotients', 'intermediate', derProduct),
  'der-quotient': kind('derivatives', 'Products and quotients', 'intermediate', derQuotient),
  'der-bracket': kind('derivatives', 'Chain rule', 'intermediate', derBracket),
  'der-chain': kind('derivatives', 'Chain rule', 'intermediate', derChain),
  'der-gears': kind('derivatives', 'Chain rule', 'entry', derGears),
  'der-wave': kind('derivatives', 'Waves', 'entry', derWave),
  'der-circle': kind('derivatives', 'Curves and inverses', 'intermediate', derCircle),
  'der-inverse': kind('derivatives', 'Curves and inverses', 'advanced', derInverse),
  'der-second': kind('derivatives', 'Slopes of slopes', 'entry', derSecond),
  'der-stop': kind('derivatives', 'Slopes of slopes', 'intermediate', derStop),
  'ext-slope': kind('extremes', 'Shapes', 'entry', extSlope),
  'ext-place': kind('extremes', 'Shapes', 'entry', extPlace),
  'ext-height': kind('extremes', 'Shapes', 'intermediate', extHeight),
  'ext-inflection': kind('extremes', 'Shapes', 'entry', extInflection),
  'ext-bend': kind('extremes', 'Shapes', 'intermediate', extBend),
  'ext-ends': kind('extremes', 'Largest and smallest', 'intermediate', extEnds),
  'ext-mean': kind('extremes', 'Largest and smallest', 'intermediate', extMean),
  'ext-product': kind('extremes', 'Best shapes and prices', 'entry', extProduct),
  'ext-box': kind('extremes', 'Best shapes and prices', 'intermediate', extBox),
  'ext-price': kind('extremes', 'Best shapes and prices', 'entry', extPrice),
  'ext-grow': kind('extremes', 'Speeds that belong together', 'entry', extGrow),
  'ext-ladder': kind('extremes', 'Speeds that belong together', 'advanced', extLadder),
  'ext-estimate': kind('extremes', 'Tangents at work', 'intermediate', extEstimate),
  'ext-newton': kind('extremes', 'Tangents at work', 'intermediate', extNewton),
  'ext-fight': kind('extremes', 'Tangents at work', 'entry', extFight),
  'ext-marginal': kind('extremes', 'Money', 'entry', extMarginal),
  'ext-profit': kind('extremes', 'Money', 'intermediate', extProfit),
  'int-poly': kind('integrals', 'The way back', 'entry', intPoly),
  'int-power': kind('integrals', 'The way back', 'entry', intPower),
  'int-known': kind('integrals', 'The way back', 'entry', intKnown),
  'int-start': kind('integrals', 'Finding C', 'entry', intStart),
  'int-fall': kind('integrals', 'Finding C', 'intermediate', intFall),
  'int-strips': kind('integrals', 'Rectangles', 'entry', intStrips),
  'int-cut': kind('integrals', 'Rules for integrals', 'entry', intCut),
  'int-multiple': kind('integrals', 'Rules for integrals', 'intermediate', intMultiple),
  'int-mirror': kind('integrals', 'Rules for integrals', 'entry', intMirror),
  'int-triangles': kind('integrals', 'Rules for integrals', 'intermediate', intTriangles),
  'int-edge': kind('integrals', 'The growing area', 'intermediate', intEdge),
  'int-value': kind('integrals', 'Two values', 'entry', intValue),
  'int-log': kind('integrals', 'Two values', 'intermediate', intLog),
  'int-inside': kind('integrals', 'Substitution', 'entry', intInside),
  'int-swap': kind('integrals', 'Substitution', 'intermediate', intSwap),
  'int-limits': kind('integrals', 'Substitution', 'intermediate', intLimits),
  'int-area': kind('integrals', 'Areas and averages', 'intermediate', intArea),
  'int-average': kind('integrals', 'Areas and averages', 'entry', intAverage),
  'int-tank': kind('integrals', 'Adding up a rate', 'entry', intTank),
  'int-walk': kind('integrals', 'Adding up a rate', 'intermediate', intWalk),
  'itg-exp': kind('integration', 'By parts', 'entry', itgExp),
  'itg-wave': kind('integration', 'By parts', 'intermediate', itgWave),
  'itg-ln': kind('integration', 'By parts', 'intermediate', itgLn),
  'itg-twice': kind('integration', 'By parts', 'intermediate', itgTwice),
  'itg-odd': kind('integration', 'Powers of waves', 'intermediate', itgOdd),
  'itg-even': kind('integration', 'Powers of waves', 'entry', itgEven),
  'itg-arc': kind('integration', 'Roots and fractions', 'intermediate', itgArc),
  'itg-circle': kind('integration', 'Roots and fractions', 'entry', itgCircle),
  'itg-apart': kind('integration', 'Roots and fractions', 'intermediate', itgApart),
  'itg-trapezoid': kind('integration', 'Without a formula', 'entry', itgTrapezoid),
  'itg-simpson': kind('integration', 'Without a formula', 'intermediate', itgSimpson),
  'itg-endless': kind('integration', 'Areas without end', 'entry', itgEndless),
  'itg-fade': kind('integration', 'Areas without end', 'intermediate', itgFade),
  'itg-wall': kind('integration', 'Areas without end', 'intermediate', itgWall),
  'itg-slice': kind('integration', 'Volumes', 'entry', itgSlice),
  'itg-disc': kind('integration', 'Volumes', 'entry', itgDisc),
  'itg-ring': kind('integration', 'Volumes', 'intermediate', itgRing),
  'itg-shell': kind('integration', 'Volumes', 'intermediate', itgShell),
  'itg-long': kind('integration', 'Lengths and work', 'intermediate', itgLong),
  'itg-spring': kind('integration', 'Lengths and work', 'entry', itgSpring),
  'itg-rope': kind('integration', 'Lengths and work', 'intermediate', itgRope),
  'itg-balance': kind('integration', 'Balance and polar areas', 'intermediate', itgBalance),
  'itg-polar': kind('integration', 'Balance and polar areas', 'intermediate', itgPolar),
  'ser-partial': kind('series', 'Sums without an end', 'entry', serPartial),
  'ser-sums': kind('series', 'Sums without an end', 'entry', serSums),
  'ser-geometric': kind('series', 'Sums without an end', 'entry', serGeometric),
  'ser-telescope': kind('series', 'Sums without an end', 'intermediate', serTelescope),
  'ser-bounce': kind('series', 'Sums without an end', 'intermediate', serBounce),
  'ser-like': kind('series', 'Does it converge?', 'entry', serLike),
  'ser-ratio': kind('series', 'Does it converge?', 'entry', serRatio),
  'ser-root': kind('series', 'Does it converge?', 'entry', serRoot),
  'ser-sure': kind('series', 'Does it converge?', 'intermediate', serSure, false),
  'ser-error': kind('series', 'Does it converge?', 'intermediate', serError),
  'ser-radius': kind('series', 'Power series', 'entry', serRadius),
  'ser-interval': kind('series', 'Power series', 'intermediate', serInterval),
  'ser-function': kind('series', 'Power series', 'intermediate', serFunction),
  'ser-weighted': kind('series', 'Power series', 'intermediate', serWeighted),
  'ser-copy': kind('series', 'Taylor series', 'entry', serCopy),
  'ser-center': kind('series', 'Taylor series', 'entry', serCenter),
  'ser-back': kind('series', 'Taylor series', 'entry', serBack),
  'ser-front': kind('series', 'Taylor series', 'intermediate', serFront),
  'ser-known': kind('series', 'Taylor series', 'intermediate', serKnown),
  'ser-near': kind('series', 'What series are for', 'intermediate', serNear),
  'ser-bound': kind('series', 'What series are for', 'intermediate', serBound),
  'ser-any': kind('series', 'What series are for', 'intermediate', serAny),
  'ser-turn': kind('series', 'What series are for', 'intermediate', serTurn),
  'deq-slope': kind('differential-equations', 'Slopes and steps', 'entry', deqSlope),
  'deq-fits': kind('differential-equations', 'Slopes and steps', 'entry', deqFits),
  'deq-euler': kind('differential-equations', 'Slopes and steps', 'intermediate', deqEuler),
  'deq-double': kind('differential-equations', 'Growth and places of rest', 'entry', deqDouble),
  'deq-half': kind('differential-equations', 'Growth and places of rest', 'entry', deqHalf),
  'deq-rest': kind('differential-equations', 'Growth and places of rest', 'entry', deqRest),
  'deq-stable': kind('differential-equations', 'Growth and places of rest', 'entry', deqStable),
  'deq-gap': kind('differential-equations', 'Growth and places of rest', 'intermediate', deqGap),
  'deq-logistic': kind('differential-equations', 'Growth and places of rest', 'intermediate', deqLogistic),
  'deq-apart': kind('differential-equations', 'Each letter to its side', 'entry', deqApart),
  'deq-square': kind('differential-equations', 'Each letter to its side', 'intermediate', deqSquare),
  'deq-root': kind('differential-equations', 'Each letter to its side', 'intermediate', deqRoot),
  'deq-factor': kind('differential-equations', 'The helpful factor', 'entry', deqFactor),
  'deq-linear': kind('differential-equations', 'The helpful factor', 'intermediate', deqLinear),
  'deq-tank': kind('differential-equations', 'The helpful factor', 'intermediate', deqTank),
  'deq-zeros': kind('differential-equations', 'Two derivatives', 'entry', deqZeros),
  'deq-two': kind('differential-equations', 'Two derivatives', 'intermediate', deqTwo),
  'deq-twin': kind('differential-equations', 'Two derivatives', 'intermediate', deqTwin),
  'deq-wave': kind('differential-equations', 'Two derivatives', 'intermediate', deqWave),
  'deq-fade': kind('differential-equations', 'Two derivatives', 'intermediate', deqFade, false),
  'deq-door': kind('differential-equations', 'Two derivatives', 'entry', deqDoor, false),
  'deq-push': kind('differential-equations', 'Two derivatives', 'intermediate', deqPush),
  'deq-line': kind('differential-equations', 'Two derivatives', 'intermediate', deqLine),
  'deq-rhythm': kind('differential-equations', 'Two derivatives', 'entry', deqRhythm),
  'dat-share': kind('data', 'Counting and shares', 'entry', datShare),
  'dat-grow': kind('data', 'Counting and shares', 'intermediate', datGrow),
  'dat-table': kind('data', 'Counting and shares', 'intermediate', datTable),
  'dat-mean': kind('data', 'The middle', 'entry', datMean),
  'dat-missing': kind('data', 'The middle', 'entry', datMissing),
  'dat-next': kind('data', 'The middle', 'intermediate', datNext),
  'dat-join': kind('data', 'The middle', 'intermediate', datJoin),
  'dat-median': kind('data', 'The middle', 'entry', datMedian),
  'dat-mode': kind('data', 'The middle', 'entry', datMode),
  'dat-shape': kind('data', 'The middle', 'entry', datShape, false),
  'dat-change': kind('data', 'The middle', 'entry', datChange),
  'dat-geo': kind('data', 'The middle', 'intermediate', datGeo),
  'dat-speed': kind('data', 'The middle', 'intermediate', datSpeed),
  'dat-range': kind('data', 'Quarters and strangers', 'entry', datRange),
  'dat-quartile': kind('data', 'Quarters and strangers', 'intermediate', datQuartile),
  'dat-iqr': kind('data', 'Quarters and strangers', 'intermediate', datIqr),
  'dat-fence': kind('data', 'Quarters and strangers', 'intermediate', datFence),
  'dat-stranger': kind('data', 'Quarters and strangers', 'entry', datStranger),
  'dat-variance': kind('data', 'Spread and z-scores', 'intermediate', datVariance),
  'dat-sd': kind('data', 'Spread and z-scores', 'intermediate', datSd),
  'dat-sample': kind('data', 'Spread and z-scores', 'intermediate', datSample),
  'dat-move': kind('data', 'Spread and z-scores', 'intermediate', datMove),
  'dat-z': kind('data', 'Spread and z-scores', 'entry', datZ),
  'dat-zback': kind('data', 'Spread and z-scores', 'entry', datZback),
  'cha-sum': kind('chance', 'All the results', 'entry', chaSum),
  'cha-bag': kind('chance', 'All the results', 'entry', chaBag),
  'cha-or': kind('chance', 'All the results', 'intermediate', chaOr),
  'cha-neither': kind('chance', 'All the results', 'entry', chaNeither),
  'cha-both': kind('chance', 'More than one try', 'entry', chaBoth),
  'cha-once': kind('chance', 'More than one try', 'intermediate', chaOnce),
  'cha-pair': kind('chance', 'More than one try', 'intermediate', chaPair),
  'cha-given': kind('chance', 'What you already know', 'intermediate', chaGiven),
  'cha-turn': kind('chance', 'What you already know', 'intermediate', chaTurn),
  'cha-orders': kind('chance', 'Counting', 'entry', chaOrders),
  'cha-places': kind('chance', 'Counting', 'entry', chaPlaces),
  'cha-team': kind('chance', 'Counting', 'entry', chaTeam),
  'cha-letters': kind('chance', 'Counting', 'intermediate', chaLetters),
  'cha-heads': kind('chance', 'Counting', 'intermediate', chaHeads),
  'cha-draws': kind('chance', 'Counting', 'intermediate', chaDraws),
  'cha-expect': kind('chance', 'What to expect', 'entry', chaExpect),
  'cha-game': kind('chance', 'What to expect', 'intermediate', chaGame),
  'cha-often': kind('chance', 'What to expect', 'entry', chaOften),
  'cha-var': kind('chance', 'What to expect', 'intermediate', chaVar),
  'cha-spread': kind('chance', 'What to expect', 'intermediate', chaSpread),
  'cha-average': kind('chance', 'What to expect', 'intermediate', chaAverage),
  'dis-rest': kind('distributions', 'Lists of chances', 'entry', disRest),
  'dis-most': kind('distributions', 'Lists of chances', 'entry', disMost),
  'dis-between': kind('distributions', 'Lists of chances', 'intermediate', disBetween),
  'dis-exact': kind('distributions', 'Hits and misses', 'intermediate', disExact),
  'dis-few': kind('distributions', 'Hits and misses', 'intermediate', disFew),
  'dis-sd': kind('distributions', 'Hits and misses', 'intermediate', disSd),
  'dis-find': kind('distributions', 'Hits and misses', 'entry', disFind),
  'dis-try': kind('distributions', 'Waiting and rare events', 'entry', disTry),
  'dis-by': kind('distributions', 'Waiting and rare events', 'intermediate', disBy),
  'dis-wait': kind('distributions', 'Waiting and rare events', 'entry', disWait),
  'dis-rate': kind('distributions', 'Waiting and rare events', 'entry', disRate),
  'dis-events': kind('distributions', 'Waiting and rare events', 'entry', disEvents),
  'dis-flat': kind('distributions', 'Chances as areas', 'entry', disFlat),
  'dis-height': kind('distributions', 'Chances as areas', 'entry', disHeight),
  'dis-falling': kind('distributions', 'Chances as areas', 'intermediate', disFalling),
  'dis-rule': kind('distributions', 'Bell curves', 'entry', disRule),
  'dis-areas': kind('distributions', 'Bell curves', 'intermediate', disAreas),
  'dis-border': kind('distributions', 'Bell curves', 'intermediate', disBorder),
  'dis-total': kind('distributions', 'Bell curves', 'intermediate', disTotal),
  'dis-load': kind('distributions', 'Bell curves', 'intermediate', disLoad),
  'dis-half': kind('distributions', 'Bell curves', 'intermediate', disHalf),
  'sam-scale': kind('samples', 'Drawing samples', 'entry', samScale),
  'sam-strata': kind('samples', 'Drawing samples', 'entry', samStrata),
  'sam-weight': kind('samples', 'Drawing samples', 'intermediate', samWeight),
  'sam-means': kind('samples', 'Drawing samples', 'entry', samMeans),
  'sam-error': kind('samples', 'Standard errors', 'entry', samError),
  'sam-values': kind('samples', 'Standard errors', 'intermediate', samValues),
  'sam-factor': kind('samples', 'Standard errors', 'entry', samFactor),
  'sam-share': kind('samples', 'Standard errors', 'intermediate', samShare),
  'sam-margin': kind('samples', 'Nets for the truth', 'intermediate', samMargin),
  'sam-end': kind('samples', 'Nets for the truth', 'intermediate', samEnd),
  'sam-middle': kind('samples', 'Nets for the truth', 'entry', samMiddle),
  'sam-thumb': kind('samples', 'Nets for the truth', 'entry', samThumb),
  'sam-need': kind('samples', 'Nets for the truth', 'intermediate', samNeed),
  'sam-miss': kind('samples', 'Nets for the truth', 'entry', samMiss),
  'sam-small': kind('samples', 'Nets for the truth', 'intermediate', samSmall),
  'sam-gap': kind('samples', 'Two groups and small numbers', 'intermediate', samGap),
  'sam-apart': kind('samples', 'Two groups and small numbers', 'intermediate', samApart),
  'sam-three': kind('samples', 'Two groups and small numbers', 'entry', samThree),
  'sam-two': kind('samples', 'Two groups and small numbers', 'entry', samTwo),
  'sam-fish': kind('samples', 'Hidden numbers', 'entry', samFish),
  'sam-tanks': kind('samples', 'Hidden numbers', 'entry', samTanks),
  'sam-cut': kind('samples', 'Hidden numbers', 'intermediate', samCut),
  'tst-guess': kind('tests', 'Could it be luck?', 'entry', tstGuess),
  'tst-most': kind('tests', 'Could it be luck?', 'intermediate', tstMost),
  'tst-sign': kind('tests', 'Could it be luck?', 'intermediate', tstSign),
  'tst-deal': kind('tests', 'Could it be luck?', 'intermediate', tstDeal),
  'tst-both': kind('tests', 'Could it be luck?', 'entry', tstBoth),
  'tst-alarms': kind('tests', 'Lines and errors', 'entry', tstAlarms),
  'tst-share-line': kind('tests', 'Lines and errors', 'entry', tstShareLine),
  'tst-wrong': kind('tests', 'Lines and errors', 'intermediate', tstWrong),
  'tst-miss': kind('tests', 'Lines and errors', 'entry', tstMiss),
  'tst-line': kind('tests', 'Lines and errors', 'intermediate', tstLine),
  'tst-mean': kind('tests', 'How far off?', 'intermediate', tstMean),
  'tst-share': kind('tests', 'How far off?', 'intermediate', tstShare),
  'tst-pooled': kind('tests', 'How far off?', 'entry', tstPooled),
  'tst-two': kind('tests', 'How far off?', 'intermediate', tstTwo),
  'tst-free': kind('tests', 'How far off?', 'entry', tstFree),
  'tst-pairs': kind('tests', 'How far off?', 'entry', tstPairs),
  'tst-fit': kind('tests', 'Counts and tables', 'intermediate', tstFit),
  'tst-field': kind('tests', 'Counts and tables', 'entry', tstField),
  'tst-table': kind('tests', 'Counts and tables', 'entry', tstTable),
  'tst-part': kind('tests', 'Counts and tables', 'entry', tstPart),
  'tst-effect': kind('tests', 'Effects and sizes', 'entry', tstEffect),
  'tst-size': kind('tests', 'Effects and sizes', 'intermediate', tstSize),
  'cor-predict': kind('connections', 'Lines and predictions', 'entry', corPredict),
  'cor-points': kind('connections', 'Lines and predictions', 'intermediate', corPoints),
  'cor-more': kind('connections', 'Lines and predictions', 'entry', corMore),
  'cor-gap': kind('connections', 'Lines and predictions', 'entry', corGap),
  'cor-growth': kind('connections', 'Lines and predictions', 'intermediate', corGrowth),
  'cor-products': kind('connections', 'Covariance and correlation', 'intermediate', corProducts),
  'cor-cov': kind('connections', 'Covariance and correlation', 'entry', corCov),
  'cor-r': kind('connections', 'Covariance and correlation', 'entry', corR),
  'cor-sums': kind('connections', 'Covariance and correlation', 'intermediate', corSums),
  'cor-units': kind('connections', 'Covariance and correlation', 'intermediate', corUnits),
  'cor-ranks': kind('connections', 'Covariance and correlation', 'intermediate', corRanks),
  'cor-slope': kind('connections', 'The best line', 'entry', corSlope),
  'cor-start': kind('connections', 'The best line', 'entry', corStart),
  'cor-from-r': kind('connections', 'The best line', 'intermediate', corFromR),
  'cor-dots': kind('connections', 'The best line', 'intermediate', corDots),
  'cor-squares': kind('connections', 'The best line', 'intermediate', corSquares),
  'cor-explained': kind('connections', 'How well does it fit?', 'entry', corExplained),
  'cor-share': kind('connections', 'How well does it fit?', 'entry', corShare),
  'cor-usual': kind('connections', 'How well does it fit?', 'intermediate', corUsual),
  'cor-middle': kind('connections', 'How well does it fit?', 'intermediate', corMiddle),
  'cor-both': kind('connections', 'How well does it fit?', 'intermediate', corBoth),
  'cor-t': kind('connections', 'Luck and forecasts', 'entry', corT),
  'cor-free': kind('connections', 'Luck and forecasts', 'entry', corFree),
  'cor-error': kind('connections', 'Luck and forecasts', 'intermediate', corError),
  'cor-net': kind('connections', 'Luck and forecasts', 'entry', corNet),
  'lin-mix': kind('vector-combinations', 'Add and stretch', 'entry', linMix),
  'lin-solve': kind('vector-combinations', 'Add and stretch', 'intermediate', linSolve),
  'lin-way': kind('vector-combinations', 'Add and stretch', 'entry', linWay),
  'lin-parallel': kind('vector-combinations', 'Add and stretch', 'entry', linParallel),
  'lin-mean': kind('vector-combinations', 'Add and stretch', 'entry', linMean),
  'lin-weights': kind('vector-combinations', 'Weights', 'intermediate', linWeights),
  'lin-stairs': kind('vector-combinations', 'Weights', 'intermediate', linStairs),
  'lin-packs': kind('vector-combinations', 'Weights', 'entry', linPacks),
  'lin-react': kind('vector-combinations', 'Weights', 'intermediate', linReact),
  'lin-relation': kind('vector-combinations', 'Weights', 'advanced', linRelation),
  'lin-dimension': kind('vector-combinations', 'Span and independence', 'intermediate', linDimension),
  'lin-inside': kind('vector-combinations', 'Span and independence', 'intermediate', linInside),
  'lin-free': kind('vector-combinations', 'Span and independence', 'entry', linFree),
  'lin-most': kind('vector-combinations', 'Span and independence', 'entry', linMost),
  'lin-norm': kind('vector-combinations', 'Length and direction', 'entry', linNorm),
  'lin-distance': kind('vector-combinations', 'Length and direction', 'intermediate', linDistance),
  'lin-dot': kind('vector-combinations', 'Length and direction', 'entry', linDot),
  'lin-perpendicular': kind('vector-combinations', 'Length and direction', 'intermediate', linPerpendicular),
  'lin-cosine': kind('vector-combinations', 'Length and direction', 'intermediate', linCosine),
  'lin-limits': kind('vector-combinations', 'Length and direction', 'entry', linLimits),
  'lin-sphere': kind('vector-combinations', 'Length and direction', 'intermediate', linSphere),
  'lin-part': kind('vector-combinations', 'Points and flows', 'intermediate', linPart),
  'lin-center': kind('vector-combinations', 'Points and flows', 'entry', linCenter),
  'lin-curve': kind('vector-combinations', 'Points and flows', 'intermediate', linCurve),
  'lin-flow': kind('vector-combinations', 'Points and flows', 'entry', linFlow),
  'lin-family': kind('vector-combinations', 'Points and flows', 'entry', linFamily),
  'mac-feed': kind('matrix-machines', 'One machine', 'entry', macFeed),
  'mac-size': kind('matrix-machines', 'One machine', 'entry', macSize),
  'mac-rule': kind('matrix-machines', 'One machine', 'intermediate', macRule),
  'mac-land': kind('matrix-machines', 'One machine', 'entry', macLand),
  'mac-other': kind('matrix-machines', 'One machine', 'intermediate', macOther),
  'mac-shadow': kind('matrix-machines', 'The gallery', 'intermediate', macShadow),
  'mac-mirror': kind('matrix-machines', 'The gallery', 'intermediate', macMirror),
  'mac-shear': kind('matrix-machines', 'The gallery', 'intermediate', macShear),
  'mac-chain': kind('matrix-machines', 'Chains and rows', 'intermediate', macChain),
  'mac-chain-size': kind('matrix-machines', 'Chains and rows', 'entry', macChainSize),
  'mac-across': kind('matrix-machines', 'Chains and rows', 'intermediate', macAcross),
  'mac-symmetric': kind('matrix-machines', 'Chains and rows', 'entry', macSymmetric),
  'mac-move': kind('matrix-machines', 'Chains and rows', 'intermediate', macMove),
  'mac-split': kind('matrix-machines', 'Chains and rows', 'intermediate', macSplit),
  'mac-triangles': kind('matrix-machines', 'Chains and rows', 'advanced', macTriangles),
  'mac-flat': kind('matrix-machines', 'Undo and enlarge', 'intermediate', macFlat),
  'mac-back': kind('matrix-machines', 'Undo and enlarge', 'entry', macBack),
  'mac-product': kind('matrix-machines', 'Undo and enlarge', 'entry', macProduct),
  'mac-stretch': kind('matrix-machines', 'Undo and enlarge', 'intermediate', macStretch),
  'mac-rows': kind('matrix-machines', 'Undo and enlarge', 'intermediate', macRows),
  'mac-four': kind('matrix-machines', 'Undo and enlarge', 'advanced', macFour),
  'mac-slide': kind('matrix-machines', 'Pictures and networks', 'intermediate', macSlide),
  'mac-around': kind('matrix-machines', 'Pictures and networks', 'intermediate', macAround),
  'mac-screen': kind('matrix-machines', 'Pictures and networks', 'entry', macScreen),
  'mac-last': kind('matrix-machines', 'Pictures and networks', 'entry', macLast),
  'mac-network': kind('matrix-machines', 'Pictures and networks', 'intermediate', macNetwork),
  'mac-factory': kind('matrix-machines', 'Pictures and networks', 'intermediate', macFactory),
  'mac-make': kind('matrix-machines', 'Pictures and networks', 'intermediate', macMake),
  'mac-bend': kind('matrix-machines', 'Pictures and networks', 'intermediate', macBend),
  'bas-lost': kind('spaces-and-bases', 'Lost and reached', 'intermediate', basLost),
  'bas-gone': kind('spaces-and-bases', 'Lost and reached', 'entry', basGone),
  'bas-solutions': kind('spaces-and-bases', 'Lost and reached', 'intermediate', basSolutions),
  'bas-reach': kind('spaces-and-bases', 'Lost and reached', 'intermediate', basReach),
  'bas-rank-one': kind('spaces-and-bases', 'Lost and reached', 'entry', basRankOne),
  'bas-free': kind('spaces-and-bases', 'Lost and reached', 'intermediate', basFree),
  'bas-rooms': kind('spaces-and-bases', 'Lost and reached', 'intermediate', basRooms),
  'bas-flat': kind('spaces-and-bases', 'Bases and dimension', 'entry', basFlat),
  'bas-plane': kind('spaces-and-bases', 'Bases and dimension', 'entry', basPlane),
  'bas-keep': kind('spaces-and-bases', 'Bases and dimension', 'intermediate', basKeep),
  'bas-count': kind('spaces-and-bases', 'Bases and dimension', 'entry', basCount),
  'bas-balance': kind('spaces-and-bases', 'Bases and dimension', 'entry', basBalance),
  'bas-least': kind('spaces-and-bases', 'Bases and dimension', 'entry', basLeast),
  'bas-coords': kind('spaces-and-bases', 'Your own directions', 'intermediate', basCoords),
  'bas-usual': kind('spaces-and-bases', 'Your own directions', 'entry', basUsual),
  'bas-stairs': kind('spaces-and-bases', 'Your own directions', 'intermediate', basStairs),
  'bas-dictionary': kind('spaces-and-bases', 'Your own directions', 'intermediate', basDictionary),
  'bas-translate': kind('spaces-and-bases', 'Your own directions', 'advanced', basTranslate),
  'bas-same': kind('spaces-and-bases', 'Your own directions', 'advanced', basSame),
  'bas-trace': kind('spaces-and-bases', 'Your own directions', 'intermediate', basTrace),
  'bas-powers': kind('spaces-and-bases', 'Your own directions', 'advanced', basPowers),
  'bas-numbers': kind('spaces-and-bases', 'Functions, squares and codes', 'entry', basNumbers),
  'bas-near': kind('spaces-and-bases', 'Functions, squares and codes', 'intermediate', basNear),
  'bas-slope': kind('spaces-and-bases', 'Functions, squares and codes', 'entry', basSlope),
  'bas-parabola': kind('spaces-and-bases', 'Functions, squares and codes', 'intermediate', basParabola),
  'bas-secret': kind('spaces-and-bases', 'Functions, squares and codes', 'intermediate', basSecret),
  'bas-magic': kind('spaces-and-bases', 'Functions, squares and codes', 'entry', basMagic),
  'bas-heal': kind('spaces-and-bases', 'Functions, squares and codes', 'advanced', basHeal),
  'bas-thin': kind('spaces-and-bases', 'Functions, squares and codes', 'entry', basThin),
  'prp-angle': kind('lengths-and-right-angles', 'Shadows and nearest points', 'entry', prpAngle),
  'prp-coords': kind('lengths-and-right-angles', 'Shadows and nearest points', 'intermediate', prpCoords),
  'prp-one': kind('lengths-and-right-angles', 'Shadows and nearest points', 'intermediate', prpOne),
  'prp-long': kind('lengths-and-right-angles', 'Shadows and nearest points', 'entry', prpLong),
  'prp-nearest': kind('lengths-and-right-angles', 'Shadows and nearest points', 'intermediate', prpNearest),
  'prp-nearest-space': kind('lengths-and-right-angles', 'Shadows and nearest points', 'intermediate', prpNearestSpace),
  'prp-distance': kind('lengths-and-right-angles', 'Shadows and nearest points', 'intermediate', prpDistance),
  'prp-beside': kind('lengths-and-right-angles', 'Shadows and nearest points', 'advanced', prpBeside),
  'prp-plane': kind('lengths-and-right-angles', 'Shadows and nearest points', 'intermediate', prpPlane),
  'prp-from-plane': kind('lengths-and-right-angles', 'Shadows and nearest points', 'advanced', prpFromPlane),
  'prp-left': kind('lengths-and-right-angles', 'Straight bases', 'intermediate', prpLeft),
  'prp-third': kind('lengths-and-right-angles', 'Straight bases', 'advanced', prpThird),
  'prp-missing': kind('lengths-and-right-angles', 'Straight bases', 'entry', prpMissing),
  'prp-undo': kind('lengths-and-right-angles', 'Straight bases', 'entry', prpUndo),
  'prp-keeps': kind('lengths-and-right-angles', 'Straight bases', 'entry', prpKeeps),
  'prp-triangle': kind('lengths-and-right-angles', 'Straight bases', 'advanced', prpTriangle),
  'prp-solve': kind('lengths-and-right-angles', 'Straight bases', 'intermediate', prpSolve),
  'prp-volume': kind('lengths-and-right-angles', 'Straight bases', 'entry', prpVolume),
  'prp-mean': kind('lengths-and-right-angles', 'The best answer', 'entry', prpMean),
  'prp-scale': kind('lengths-and-right-angles', 'The best answer', 'intermediate', prpScale),
  'prp-products': kind('lengths-and-right-angles', 'The best answer', 'intermediate', prpProducts),
  'prp-goal': kind('lengths-and-right-angles', 'The best answer', 'entry', prpGoal),
  'prp-line': kind('lengths-and-right-angles', 'The best answer', 'intermediate', prpLine),
  'prp-gaps': kind('lengths-and-right-angles', 'The best answer', 'entry', prpGaps),
  'prp-origin': kind('lengths-and-right-angles', 'The best answer', 'intermediate', prpOrigin),
  'prp-shortest': kind('lengths-and-right-angles', 'The best answer', 'intermediate', prpShortest),
  'prp-waste': kind('lengths-and-right-angles', 'The best answer', 'advanced', prpWaste),
  'prp-towers': kind('lengths-and-right-angles', 'The best answer', 'intermediate', prpTowers),
  'prp-projector': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'intermediate', prpProjector),
  'prp-complement': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'entry', prpComplement),
  'prp-flip': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'intermediate', prpFlip),
  'prp-aim': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'entry', prpAim),
  'prp-functions': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'advanced', prpFunctions),
  'prp-waves': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'intermediate', prpWaves),
  'prp-blocks': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'intermediate', prpBlocks),
  'prp-dots': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'entry', prpDots),
  'prp-error': kind('lengths-and-right-angles', 'Mirrors, waves and pictures', 'intermediate', prpError),
  'eig-own': kind('eigenvalues', 'Directions and numbers', 'entry', eigOwn),
  'eig-mix': kind('eigenvalues', 'Directions and numbers', 'intermediate', eigMix),
  'eig-poly': kind('eigenvalues', 'Directions and numbers', 'intermediate', eigPoly),
  'eig-larger': kind('eigenvalues', 'Directions and numbers', 'intermediate', eigLarger),
  'eig-other': kind('eigenvalues', 'Directions and numbers', 'entry', eigOther),
  'eig-sum': kind('eigenvalues', 'Directions and numbers', 'entry', eigSum),
  'eig-triangle': kind('eigenvalues', 'Directions and numbers', 'entry', eigTriangle),
  'eig-second': kind('eigenvalues', 'Directions and numbers', 'intermediate', eigSecond),
  'eig-rebuild': kind('eigenvalues', 'Directions and numbers', 'advanced', eigRebuild),
  'eig-det': kind('eigenvalues', 'Directions and numbers', 'entry', eigDet),
  'eig-again': kind('eigenvalues', 'Directions and numbers', 'entry', eigAgain),
  'eig-steps': kind('eigenvalues', 'Steps and motion', 'advanced', eigSteps),
  'eig-sequence': kind('eigenvalues', 'Steps and motion', 'intermediate', eigSequence),
  'eig-weights': kind('eigenvalues', 'Steps and motion', 'intermediate', eigWeights),
  'eig-settle': kind('eigenvalues', 'Steps and motion', 'intermediate', eigSettle),
  'eig-left': kind('eigenvalues', 'Steps and motion', 'intermediate', eigLeft),
  'eig-day': kind('eigenvalues', 'Steps and motion', 'entry', eigDay),
  'eig-votes': kind('eigenvalues', 'Steps and motion', 'entry', eigVotes),
  'eig-stretch': kind('eigenvalues', 'Steps and motion', 'intermediate', eigStretch),
  'eig-complex': kind('eigenvalues', 'Steps and motion', 'intermediate', eigComplex),
  'eig-spring': kind('eigenvalues', 'Steps and motion', 'intermediate', eigSpring),
  'eig-swing': kind('eigenvalues', 'Steps and motion', 'intermediate', eigSwing),
  'eig-shrink': kind('eigenvalues', 'Steps and motion', 'intermediate', eigShrink),
  'eig-target': kind('eigenvalues', 'Steps and motion', 'advanced', eigTarget),
  'eig-partner': kind('eigenvalues', 'Symmetric matrices', 'entry', eigPartner),
  'eig-symmetric': kind('eigenvalues', 'Symmetric matrices', 'intermediate', eigSymmetric),
  'eig-form': kind('eigenvalues', 'Symmetric matrices', 'entry', eigForm),
  'eig-value': kind('eigenvalues', 'Symmetric matrices', 'intermediate', eigValue),
  'eig-most': kind('eigenvalues', 'Symmetric matrices', 'intermediate', eigMost),
  'eig-floor': kind('eigenvalues', 'Symmetric matrices', 'advanced', eigFloor),
  'eig-axis': kind('eigenvalues', 'Symmetric matrices', 'intermediate', eigAxis),
  'eig-sigma': kind('eigenvalues', 'Singular values and data', 'advanced', eigSigma),
  'eig-condition': kind('eigenvalues', 'Singular values and data', 'entry', eigCondition),
  'eig-squares': kind('eigenvalues', 'Singular values and data', 'entry', eigSquares),
  'eig-gap': kind('eigenvalues', 'Singular values and data', 'intermediate', eigGap),
  'eig-share': kind('eigenvalues', 'Singular values and data', 'intermediate', eigShare),
  'eig-pieces': kind('eigenvalues', 'Singular values and data', 'entry', eigPieces),
  'eig-piece': kind('eigenvalues', 'Singular values and data', 'entry', eigPiece),
  'eig-covariance': kind('eigenvalues', 'Singular values and data', 'advanced', eigCovariance),
  'eig-widest': kind('eigenvalues', 'Singular values and data', 'intermediate', eigWidest),
  'log-rows': kind('logic', 'Statements and tables', 'intermediate', logRows),
  'log-size': kind('logic', 'Statements and tables', 'entry', logSize),
  'log-which': kind('logic', 'Statements and tables', 'entry', logWhich, false),
  'log-column': kind('logic', 'Statements and tables', 'intermediate', logColumn),
  'log-binary': kind('logic', 'Statements and tables', 'entry', logBinary),
  'log-island': kind('logic', 'Statements and tables', 'intermediate', logIsland, false),
  'log-fits': kind('logic', 'Statements and tables', 'advanced', logFits),
  'log-negate': kind('logic', 'Same meaning and arguments', 'intermediate', logNegate),
  'log-outside': kind('logic', 'Same meaning and arguments', 'entry', logOutside),
  'log-arrow': kind('logic', 'Same meaning and arguments', 'entry', logArrow),
  'log-relative': kind('logic', 'Same meaning and arguments', 'entry', logRelative, false),
  'log-short': kind('logic', 'Same meaning and arguments', 'intermediate', logShort, false),
  'log-argument': kind('logic', 'Same meaning and arguments', 'entry', logArgument, false),
  'log-example': kind('logic', 'For all, there is', 'entry', logExample),
  'log-break': kind('logic', 'For all, there is', 'intermediate', logBreak),
  'log-turn': kind('logic', 'For all, there is', 'intermediate', logTurn, false),
  'log-inside': kind('logic', 'Proofs', 'intermediate', logInside),
  'log-remainder': kind('logic', 'Proofs', 'intermediate', logRemainder),
  'log-socks': kind('logic', 'Proofs', 'entry', logSocks),
  'log-partners': kind('logic', 'Proofs', 'intermediate', logPartners),
  'log-odds': kind('logic', 'Induction and invariants', 'entry', logOdds),
  'log-gauss': kind('logic', 'Induction and invariants', 'entry', logGauss),
  'log-next': kind('logic', 'Induction and invariants', 'intermediate', logNext),
  'log-closed': kind('logic', 'Induction and invariants', 'advanced', logClosed),
  'log-stamps': kind('logic', 'Induction and invariants', 'intermediate', logStamps),
  'log-tiles': kind('logic', 'Induction and invariants', 'entry', logTiles),
  'log-breaks': kind('logic', 'Induction and invariants', 'entry', logBreaks),
  'log-subtract': kind('logic', 'Induction and invariants', 'entry', logSubtract),
  'log-reach': kind('logic', 'Induction and invariants', 'intermediate', logReach, false),
  'log-wipe': kind('logic', 'Induction and invariants', 'advanced', logWipe),
  'set-members': kind('sets', 'Sets', 'entry', setMembers),
  'set-size': kind('sets', 'Sets', 'entry', setSize),
  'set-subsets': kind('sets', 'Sets', 'entry', setSubsets),
  'set-combine': kind('sets', 'Sets', 'entry', setCombine),
  'set-outside': kind('sets', 'Sets', 'intermediate', setOutside),
  'set-same': kind('sets', 'Sets', 'intermediate', setSame, false),
  'set-true': kind('sets', 'Sets', 'entry', setTrue, false),
  'set-union': kind('sets', 'Counting with sets', 'entry', setUnion),
  'set-neither': kind('sets', 'Counting with sets', 'entry', setNeither),
  'set-divisible': kind('sets', 'Counting with sets', 'intermediate', setDivisible),
  'set-three': kind('sets', 'Counting with sets', 'intermediate', setThree),
  'set-product': kind('sets', 'Counting with sets', 'entry', setProduct),
  'set-functions': kind('sets', 'Counting with sets', 'intermediate', setFunctions),
  'set-arrows': kind('sets', 'Functions', 'entry', setArrows, false),
  'set-kind': kind('sets', 'Functions', 'intermediate', setKind, false),
  'set-image': kind('sets', 'Functions', 'entry', setImage),
  'set-round': kind('sets', 'Functions', 'entry', setRound),
  'set-chain': kind('sets', 'Functions', 'entry', setChain),
  'set-steps': kind('sets', 'Functions', 'intermediate', setSteps),
  'set-shift': kind('sets', 'Functions', 'intermediate', setShift),
  'set-property': kind('sets', 'Relations', 'intermediate', setProperty, false),
  'set-missing': kind('sets', 'Relations', 'intermediate', setMissing),
  'set-class': kind('sets', 'Relations', 'entry', setClass),
  'set-congruent': kind('sets', 'Relations', 'entry', setCongruent, false),
  'set-weekday': kind('sets', 'Relations', 'entry', setWeekday),
  'set-classes': kind('sets', 'Relations', 'intermediate', setClasses),
  'set-closure': kind('sets', 'Relations', 'advanced', setClosure),
  'set-order': kind('sets', 'Relations', 'intermediate', setOrder, false),
  'set-hasse': kind('sets', 'Relations', 'advanced', setHasse),
  'set-list': kind('sets', 'Endless sets', 'intermediate', setList),
  'set-diagonal': kind('sets', 'Endless sets', 'advanced', setDiagonal),
  'set-countable': kind('sets', 'Endless sets', 'intermediate', setCountable, false),
  'cnt-menu': kind('counting', 'Multiply and add', 'entry', cntMenu),
  'cnt-shelf': kind('counting', 'Multiply and add', 'entry', cntShelf),
  'cnt-code': kind('counting', 'Multiply and add', 'entry', cntCode),
  'cnt-roads': kind('counting', 'Multiply and add', 'entry', cntRoads),
  'cnt-rest': kind('counting', 'Multiply and add', 'intermediate', cntRest),
  'cnt-apart': kind('counting', 'Multiply and add', 'intermediate', cntApart),
  'cnt-order': kind('counting', 'Orders and doubles', 'entry', cntOrder),
  'cnt-podium': kind('counting', 'Orders and doubles', 'entry', cntPodium),
  'cnt-glue': kind('counting', 'Orders and doubles', 'intermediate', cntGlue),
  'cnt-gaps': kind('counting', 'Orders and doubles', 'advanced', cntGaps),
  'cnt-word': kind('counting', 'Orders and doubles', 'intermediate', cntWord),
  'cnt-round': kind('counting', 'Orders and doubles', 'intermediate', cntRound),
  'cnt-partners': kind('counting', 'Orders and doubles', 'intermediate', cntPartners),
  'cnt-team': kind('counting', 'Choices', 'entry', cntTeam),
  'cnt-ones': kind('counting', 'Choices', 'entry', cntOnes),
  'cnt-city': kind('counting', 'Choices', 'intermediate', cntCity),
  'cnt-committee': kind('counting', 'Choices', 'intermediate', cntCommittee),
  'cnt-one-teacher': kind('counting', 'Choices', 'intermediate', cntOneTeacher),
  'cnt-two-above': kind('counting', 'Choices', 'entry', cntTwoAbove),
  'cnt-front': kind('counting', 'Choices', 'intermediate', cntFront),
  'cnt-shakes': kind('counting', 'Choices', 'entry', cntShakes),
  'cnt-scoops': kind('counting', 'Choices', 'intermediate', cntScoops),
  'cnt-equation': kind('counting', 'Choices', 'intermediate', cntEquation),
  'cnt-socks': kind('counting', 'Boxes and pigeons', 'entry', cntSocks),
  'cnt-fullest': kind('counting', 'Boxes and pigeons', 'entry', cntFullest),
  'cnt-hats': kind('counting', 'Boxes and pigeons', 'advanced', cntHats),
  'cnt-nobody-empty': kind('counting', 'Boxes and pigeons', 'advanced', cntNobodyEmpty),
  'cnt-groups': kind('counting', 'Boxes and pigeons', 'intermediate', cntGroups),
  'cnt-sums': kind('counting', 'Boxes and pigeons', 'intermediate', cntSums),
  'cnt-follow': kind('counting', 'Rules and powers', 'entry', cntFollow),
  'cnt-stairs': kind('counting', 'Rules and powers', 'intermediate', cntStairs),
  'cnt-formula': kind('counting', 'Rules and powers', 'advanced', cntFormula),
  'cnt-growth': kind('counting', 'Rules and powers', 'intermediate', cntGrowth),
  'cnt-coins': kind('counting', 'Rules and powers', 'intermediate', cntCoins),
  'cnt-bowl': kind('counting', 'Rules and powers', 'intermediate', cntBowl),
  'cnt-match': kind('counting', 'Rules and powers', 'advanced', cntMatch),
  'net-lines': kind('networks', 'Dots and lines', 'entry', netLines),
  'net-degree': kind('networks', 'Dots and lines', 'entry', netDegree),
  'net-regular': kind('networks', 'Dots and lines', 'entry', netRegular),
  'net-missing': kind('networks', 'Dots and lines', 'intermediate', netMissing),
  'net-family': kind('networks', 'Dots and lines', 'entry', netFamily),
  'net-matrix': kind('networks', 'Dots and lines', 'intermediate', netMatrix),
  'net-walks': kind('networks', 'Ways', 'advanced', netWalks),
  'net-far': kind('networks', 'Ways', 'entry', netFar),
  'net-parts': kind('networks', 'Ways', 'entry', netParts),
  'net-bridges': kind('networks', 'Ways', 'intermediate', netBridges),
  'net-least': kind('networks', 'Ways', 'intermediate', netLeast),
  'net-stroke': kind('networks', 'Ways', 'intermediate', netStroke, false),
  'net-repair': kind('networks', 'Ways', 'advanced', netRepair),
  'net-trips': kind('networks', 'Ways', 'intermediate', netTrips),
  'net-tree': kind('networks', 'Trees', 'entry', netTree),
  'net-leaves': kind('networks', 'Trees', 'advanced', netLeaves),
  'net-cayley': kind('networks', 'Trees', 'intermediate', netCayley),
  'net-cheapest': kind('networks', 'Trees', 'intermediate', netCheapest),
  'net-sides': kind('networks', 'Teams and colors', 'intermediate', netSides),
  'net-colors': kind('networks', 'Teams and colors', 'intermediate', netColors),
  'net-chi': kind('networks', 'Teams and colors', 'intermediate', netChi),
  'net-pairs': kind('networks', 'Teams and colors', 'intermediate', netPairs),
  'net-route': kind('networks', 'Lengths, limits and faces', 'intermediate', netRoute),
  'net-flow': kind('networks', 'Lengths, limits and faces', 'advanced', netFlow),
  'net-faces': kind('networks', 'Lengths, limits and faces', 'entry', netFaces),
  'net-room': kind('networks', 'Lengths, limits and faces', 'intermediate', netRoom),
  'whl-rest': kind('whole-numbers', 'Divisors and rests', 'entry', whlRest),
  'whl-below': kind('whole-numbers', 'Divisors and rests', 'entry', whlBelow),
  'whl-day': kind('whole-numbers', 'Divisors and rests', 'entry', whlDay, false),
  'whl-digit': kind('whole-numbers', 'Divisors and rests', 'intermediate', whlDigit),
  'whl-smaller': kind('whole-numbers', 'Divisors and rests', 'intermediate', whlSmaller),
  'whl-from': kind('whole-numbers', 'Bases', 'entry', whlFrom),
  'whl-to': kind('whole-numbers', 'Bases', 'entry', whlTo),
  'whl-hex': kind('whole-numbers', 'Bases', 'intermediate', whlHex),
  'whl-gcd': kind('whole-numbers', 'Euclid', 'entry', whlGcd),
  'whl-lcm': kind('whole-numbers', 'Euclid', 'entry', whlLcm),
  'whl-other': kind('whole-numbers', 'Euclid', 'intermediate', whlOther),
  'whl-mix': kind('whole-numbers', 'Euclid', 'intermediate', whlMix),
  'whl-pay': kind('whole-numbers', 'Euclid', 'advanced', whlPay),
  'whl-prime': kind('whole-numbers', 'Primes and divisors', 'entry', whlPrime, false),
  'whl-largest': kind('whole-numbers', 'Primes and divisors', 'entry', whlLargest),
  'whl-exponent': kind('whole-numbers', 'Primes and divisors', 'entry', whlExponent),
  'whl-divisors': kind('whole-numbers', 'Primes and divisors', 'intermediate', whlDivisors),
  'whl-sum': kind('whole-numbers', 'Primes and divisors', 'intermediate', whlSum),
  'whl-square': kind('whole-numbers', 'Primes and divisors', 'intermediate', whlSquare),
  'whl-zeros': kind('whole-numbers', 'Primes and divisors', 'advanced', whlZeros),
  'whl-product': kind('whole-numbers', 'Around the clock', 'entry', whlProduct),
  'whl-power': kind('whole-numbers', 'Around the clock', 'intermediate', whlPower),
  'whl-last': kind('whole-numbers', 'Around the clock', 'intermediate', whlLast),
  'whl-inverse': kind('whole-numbers', 'Around the clock', 'intermediate', whlInverse),
  'whl-solve': kind('whole-numbers', 'Around the clock', 'intermediate', whlSolve),
  'whl-many': kind('whole-numbers', 'Around the clock', 'advanced', whlMany),
  'whl-clocks': kind('whole-numbers', 'Around the clock', 'intermediate', whlClocks),
  'whl-check': kind('whole-numbers', 'Around the clock', 'intermediate', whlCheck),
  'whl-fermat': kind('whole-numbers', 'Around the clock', 'advanced', whlFermat),
  'whl-phi': kind('whole-numbers', 'Around the clock', 'intermediate', whlPhi),
  'enc-shift': kind('encryption', 'Secret writing', 'entry', encShift, false),
  'enc-affine': kind('encryption', 'Secret writing', 'entry', encAffine),
  'enc-back': kind('encryption', 'Secret writing', 'intermediate', encBack),
  'enc-keys': kind('encryption', 'Secret writing', 'intermediate', encKeys),
  'enc-xor': kind('encryption', 'Secret writing', 'entry', encXor),
  'enc-key': kind('encryption', 'Secret writing', 'intermediate', encKey),
  'enc-odd': kind('encryption', 'Primes and powers', 'entry', encOdd),
  'enc-start': kind('encryption', 'Primes and powers', 'intermediate', encStart),
  'enc-order': kind('encryption', 'Primes and powers', 'entry', encOrder),
  'enc-log': kind('encryption', 'Primes and powers', 'intermediate', encLog),
  'enc-send': kind('encryption', 'Keys in public', 'entry', encSend),
  'enc-agree': kind('encryption', 'Keys in public', 'intermediate', encAgree),
  'enc-break': kind('encryption', 'Keys in public', 'advanced', encBreak),
  'enc-secret-size': kind('encryption', 'RSA and signatures', 'entry', encSecretSize),
  'enc-private': kind('encryption', 'RSA and signatures', 'intermediate', encPrivate),
  'enc-lock': kind('encryption', 'RSA and signatures', 'entry', encLock),
  'enc-open': kind('encryption', 'RSA and signatures', 'advanced', encOpen),
  'enc-primes': kind('encryption', 'RSA and signatures', 'advanced', encPrimes),
  'enc-signed': kind('encryption', 'RSA and signatures', 'intermediate', encSigned),
  'enc-hash': kind('encryption', 'RSA and signatures', 'entry', encHash),
  'enc-square': kind('encryption', 'Squares and splitting', 'intermediate', encSquare, false),
  'enc-root': kind('encryption', 'Squares and splitting', 'intermediate', encRoot),
  'enc-split': kind('encryption', 'Squares and splitting', 'intermediate', encSplit),
  'enc-runners': kind('encryption', 'Squares and splitting', 'intermediate', encRunners),
  'enc-group': kind('encryption', 'Groups, curves and pieces', 'entry', encGroup),
  'enc-field': kind('encryption', 'Groups, curves and pieces', 'advanced', encField),
  'enc-mirror': kind('encryption', 'Groups, curves and pieces', 'entry', encMirror),
  'enc-curve': kind('encryption', 'Groups, curves and pieces', 'advanced', encCurve),
  'enc-line': kind('encryption', 'Groups, curves and pieces', 'entry', encLine),
  'enc-pieces': kind('encryption', 'Groups, curves and pieces', 'advanced', encPieces),
  'enc-proof': kind('encryption', 'Groups, curves and pieces', 'intermediate', encProof),
  'ops-worth': kind('four-operations', 'Places and rounding', 'entry', opsWorth),
  'ops-words': kind('four-operations', 'Places and rounding', 'entry', opsWords),
  'ops-largest': kind('four-operations', 'Places and rounding', 'entry', opsLargest, false),
  'ops-round': kind('four-operations', 'Places and rounding', 'entry', opsRound),
  'ops-smallest': kind('four-operations', 'Places and rounding', 'intermediate', opsSmallest),
  'ops-ten': kind('four-operations', 'Adding and subtracting', 'entry', opsTen),
  'ops-add': kind('four-operations', 'Adding and subtracting', 'entry', opsAdd),
  'ops-friends': kind('four-operations', 'Adding and subtracting', 'entry', opsFriends),
  'ops-gap': kind('four-operations', 'Adding and subtracting', 'entry', opsGap),
  'ops-close': kind('four-operations', 'Adding and subtracting', 'entry', opsClose),
  'ops-subtract': kind('four-operations', 'Adding and subtracting', 'entry', opsSubtract),
  'ops-missing': kind('four-operations', 'Adding and subtracting', 'entry', opsMissing),
  'ops-digit': kind('four-operations', 'Adding and subtracting', 'intermediate', opsDigit),
  'ops-table': kind('four-operations', 'Multiplying', 'entry', opsTable),
  'ops-neighbor': kind('four-operations', 'Multiplying', 'entry', opsNeighbor),
  'ops-zeros': kind('four-operations', 'Multiplying', 'entry', opsZeros),
  'ops-almost': kind('four-operations', 'Multiplying', 'intermediate', opsAlmost),
  'ops-multiply': kind('four-operations', 'Multiplying', 'intermediate', opsMultiply),
  'ops-box': kind('four-operations', 'Multiplying', 'intermediate', opsBox),
  'ops-divide': kind('four-operations', 'Dividing', 'entry', opsDivide),
  'ops-rest': kind('four-operations', 'Dividing', 'entry', opsRest),
  'ops-long': kind('four-operations', 'Dividing', 'intermediate', opsLong),
  'ops-groups': kind('four-operations', 'Dividing', 'intermediate', opsGroups),
  'ops-back': kind('four-operations', 'Dividing', 'intermediate', opsBack),
  'ops-order': kind('four-operations', 'What comes first', 'entry', opsOrder),
  'ops-brackets': kind('four-operations', 'What comes first', 'entry', opsBrackets),
  'ops-left': kind('four-operations', 'What comes first', 'entry', opsLeft),
  'ops-power': kind('four-operations', 'What comes first', 'entry', opsPower),
  'ops-root': kind('four-operations', 'What comes first', 'entry', opsRoot),
  'ops-story': kind('four-operations', 'From words to numbers', 'intermediate', opsStory),
  'ops-time': kind('four-operations', 'From words to numbers', 'intermediate', opsTime),
  'ops-posts': kind('four-operations', 'From words to numbers', 'intermediate', opsPosts),
  'ops-two': kind('four-operations', 'From words to numbers', 'advanced', opsTwo),
  'fra-left': kind('fractions', 'What a fraction is', 'entry', fraLeft),
  'fra-unit': kind('fractions', 'What a fraction is', 'entry', fraUnit, false),
  'fra-share': kind('fractions', 'What a fraction is', 'entry', fraShare),
  'fra-wholes': kind('fractions', 'What a fraction is', 'entry', fraWholes),
  'fra-mixed': kind('fractions', 'What a fraction is', 'entry', fraMixed, false),
  'fra-top': kind('fractions', 'What a fraction is', 'entry', fraTop),
  'fra-same': kind('fractions', 'The same amount', 'entry', fraSame),
  'fra-below': kind('fractions', 'The same amount', 'entry', fraBelow),
  'fra-shorten': kind('fractions', 'The same amount', 'entry', fraShorten),
  'fra-divisor': kind('fractions', 'The same amount', 'intermediate', fraDivisor),
  'fra-digits': kind('fractions', 'The same amount', 'intermediate', fraDigits, false),
  'fra-minutes': kind('fractions', 'The same amount', 'entry', fraMinutes),
  'fra-larger': kind('fractions', 'Comparing', 'intermediate', fraLarger, false),
  'fra-half': kind('fractions', 'Comparing', 'entry', fraHalf, false),
  'fra-common': kind('fractions', 'Comparing', 'entry', fraCommon),
  'fra-together': kind('fractions', 'Comparing', 'intermediate', fraTogether),
  'fra-count': kind('fractions', 'Adding and subtracting', 'entry', fraCount),
  'fra-one': kind('fractions', 'Adding and subtracting', 'entry', fraOne),
  'fra-add': kind('fractions', 'Adding and subtracting', 'entry', fraAdd),
  'fra-subtract': kind('fractions', 'Adding and subtracting', 'entry', fraSubtract),
  'fra-mixadd': kind('fractions', 'Adding and subtracting', 'intermediate', fraMixadd),
  'fra-mixsub': kind('fractions', 'Adding and subtracting', 'intermediate', fraMixsub),
  'fra-of': kind('fractions', 'Multiplying', 'entry', fraOf),
  'fra-times': kind('fractions', 'Multiplying', 'entry', fraTimes),
  'fra-whole': kind('fractions', 'Multiplying', 'entry', fraWhole),
  'fra-back': kind('fractions', 'Multiplying', 'intermediate', fraBack),
  'fra-mixtimes': kind('fractions', 'Multiplying', 'intermediate', fraMixtimes),
  'fra-fits': kind('fractions', 'Dividing', 'entry', fraFits),
  'fra-divide': kind('fractions', 'Dividing', 'entry', fraDivide),
  'fra-reciprocal': kind('fractions', 'Dividing', 'entry', fraReciprocal),
  'fra-glasses': kind('fractions', 'Dividing', 'intermediate', fraGlasses),
  'fra-factor': kind('fractions', 'Dividing', 'advanced', fraFactor),
  'fra-rest': kind('fractions', 'Fractions in words', 'intermediate', fraRest),
  'fra-way': kind('fractions', 'Fractions in words', 'intermediate', fraWay),
  'fra-taps': kind('fractions', 'Fractions in words', 'advanced', fraTaps),
  'fra-amount': kind('fractions', 'Fractions in words', 'intermediate', fraAmount),
  'dcm-worth': kind('decimals', 'What a decimal is', 'entry', dcmWorth),
  'dcm-read': kind('decimals', 'What a decimal is', 'entry', dcmRead),
  'dcm-same': kind('decimals', 'What a decimal is', 'entry', dcmSame, false),
  'dcm-cents': kind('decimals', 'What a decimal is', 'entry', dcmCents),
  'dcm-join': kind('decimals', 'What a decimal is', 'entry', dcmJoin),
  'dcm-parts': kind('decimals', 'What a decimal is', 'entry', dcmParts),
  'dcm-largest': kind('decimals', 'Comparing and rounding', 'entry', dcmLargest, false),
  'dcm-middle': kind('decimals', 'Comparing and rounding', 'entry', dcmMiddle),
  'dcm-round': kind('decimals', 'Comparing and rounding', 'entry', dcmRound),
  'dcm-ribbon': kind('decimals', 'Comparing and rounding', 'intermediate', dcmRibbon),
  'dcm-fraction': kind('decimals', 'Fractions and decimals', 'entry', dcmFraction),
  'dcm-point': kind('decimals', 'Fractions and decimals', 'intermediate', dcmPoint),
  'dcm-ends': kind('decimals', 'Fractions and decimals', 'advanced', dcmEnds, false),
  'dcm-repeat': kind('decimals', 'Fractions and decimals', 'advanced', dcmRepeat),
  'dcm-add': kind('decimals', 'Adding and subtracting', 'entry', dcmAdd),
  'dcm-tenths': kind('decimals', 'Adding and subtracting', 'entry', dcmTenths),
  'dcm-subtract': kind('decimals', 'Adding and subtracting', 'entry', dcmSubtract),
  'dcm-whole': kind('decimals', 'Adding and subtracting', 'entry', dcmWhole),
  'dcm-change': kind('decimals', 'Adding and subtracting', 'entry', dcmChange),
  'dcm-missing': kind('decimals', 'Adding and subtracting', 'entry', dcmMissing),
  'dcm-up': kind('decimals', 'Multiplying', 'entry', dcmUp),
  'dcm-down': kind('decimals', 'Multiplying', 'entry', dcmDown),
  'dcm-times': kind('decimals', 'Multiplying', 'entry', dcmTimes),
  'dcm-digits': kind('decimals', 'Multiplying', 'intermediate', dcmDigits),
  'dcm-kilo': kind('decimals', 'Multiplying', 'intermediate', dcmKilo),
  'dcm-units': kind('decimals', 'Multiplying', 'intermediate', dcmUnits),
  'dcm-share': kind('decimals', 'Dividing', 'entry', dcmShare),
  'dcm-divisor': kind('decimals', 'Dividing', 'intermediate', dcmDivisor),
  'dcm-fits': kind('decimals', 'Dividing', 'intermediate', dcmFits),
  'dcm-one': kind('decimals', 'Dividing', 'entry', dcmOne),
  'dcm-cheaper': kind('decimals', 'Dividing', 'intermediate', dcmCheaper),
  'dcm-million': kind('decimals', 'Decimals in real life', 'intermediate', dcmMillion),
  'dcm-exponent': kind('decimals', 'Decimals in real life', 'intermediate', dcmExponent),
  'dcm-minutes': kind('decimals', 'Decimals in real life', 'intermediate', dcmMinutes),
  'dcm-trip': kind('decimals', 'Decimals in real life', 'intermediate', dcmTrip),
  'dcm-shop': kind('decimals', 'Decimals in real life', 'intermediate', dcmShop),
  'dcm-fuel': kind('decimals', 'Decimals in real life', 'intermediate', dcmFuel),
  'neg-colder': kind('negative-numbers', 'Below zero', 'entry', negColder),
  'neg-level': kind('negative-numbers', 'Below zero', 'entry', negLevel),
  'neg-largest': kind('negative-numbers', 'Below zero', 'entry', negLargest, false),
  'neg-next': kind('negative-numbers', 'Below zero', 'entry', negNext),
  'neg-middle': kind('negative-numbers', 'Below zero', 'intermediate', negMiddle),
  'neg-size': kind('negative-numbers', 'Distance and opposite', 'entry', negSize),
  'neg-opposite': kind('negative-numbers', 'Distance and opposite', 'entry', negOpposite),
  'neg-furthest': kind('negative-numbers', 'Distance and opposite', 'entry', negFurthest, false),
  'neg-add': kind('negative-numbers', 'Adding', 'entry', negAdd),
  'neg-both': kind('negative-numbers', 'Adding', 'entry', negBoth),
  'neg-missing': kind('negative-numbers', 'Adding', 'entry', negMissing),
  'neg-row': kind('negative-numbers', 'Adding', 'intermediate', negRow),
  'neg-gone': kind('negative-numbers', 'Adding', 'intermediate', negGone),
  'neg-past': kind('negative-numbers', 'Subtracting', 'entry', negPast),
  'neg-debt': kind('negative-numbers', 'Subtracting', 'entry', negDebt),
  'neg-same': kind('negative-numbers', 'Subtracting', 'entry', negSame, false),
  'neg-apart': kind('negative-numbers', 'Subtracting', 'entry', negApart),
  'neg-change': kind('negative-numbers', 'Subtracting', 'intermediate', negChange),
  'neg-times': kind('negative-numbers', 'Multiplying', 'entry', negTimes),
  'neg-product': kind('negative-numbers', 'Multiplying', 'entry', negProduct),
  'neg-three': kind('negative-numbers', 'Multiplying', 'intermediate', negThree),
  'neg-which': kind('negative-numbers', 'Multiplying', 'intermediate', negWhich, false),
  'neg-factor': kind('negative-numbers', 'Multiplying', 'intermediate', negFactor),
  'neg-divide': kind('negative-numbers', 'Dividing and powers', 'entry', negDivide),
  'neg-mean': kind('negative-numbers', 'Dividing and powers', 'intermediate', negMean),
  'neg-power': kind('negative-numbers', 'Dividing and powers', 'intermediate', negPower),
  'neg-square': kind('negative-numbers', 'Dividing and powers', 'intermediate', negSquare),
  'neg-ones': kind('negative-numbers', 'Dividing and powers', 'intermediate', negOnes),
  'neg-order': kind('negative-numbers', 'Several steps', 'intermediate', negOrder),
  'neg-inside': kind('negative-numbers', 'Several steps', 'intermediate', negInside),
  'neg-letter': kind('negative-numbers', 'Several steps', 'advanced', negLetter),
  'neg-bar': kind('negative-numbers', 'Several steps', 'advanced', negBar),
  'neg-decimal': kind('negative-numbers', 'Several steps', 'intermediate', negDecimal),
  'neg-fraction': kind('negative-numbers', 'Several steps', 'advanced', negFraction),
  'neg-account': kind('negative-numbers', 'Stories with a minus', 'entry', negAccount),
  'neg-dive': kind('negative-numbers', 'Stories with a minus', 'entry', negDive),
  'neg-points': kind('negative-numbers', 'Stories with a minus', 'intermediate', negPoints),
  'neg-hourly': kind('negative-numbers', 'Stories with a minus', 'intermediate', negHourly),
  'pct-shortest': kind('ratios-and-percentages', 'Ratios', 'entry', pctShortest),
  'pct-tidy': kind('ratios-and-percentages', 'Ratios', 'intermediate', pctTidy),
  'pct-piece': kind('ratios-and-percentages', 'Ratios', 'intermediate', pctPiece),
  'pct-same': kind('ratios-and-percentages', 'Ratios', 'entry', pctSame, false),
  'pct-missing': kind('ratios-and-percentages', 'Ratios', 'entry', pctMissing),
  'pct-units': kind('ratios-and-percentages', 'Ratios', 'intermediate', pctUnits),
  'pct-share': kind('ratios-and-percentages', 'Sharing', 'entry', pctShare),
  'pct-other': kind('ratios-and-percentages', 'Sharing', 'intermediate', pctOther),
  'pct-gap': kind('ratios-and-percentages', 'Sharing', 'advanced', pctGap),
  'pct-three': kind('ratios-and-percentages', 'Sharing', 'intermediate', pctThree),
  'pct-one': kind('ratios-and-percentages', 'For one and for many', 'entry', pctOne),
  'pct-speed': kind('ratios-and-percentages', 'For one and for many', 'entry', pctSpeed),
  'pct-cheaper': kind('ratios-and-percentages', 'For one and for many', 'intermediate', pctCheaper),
  'pct-seven': kind('ratios-and-percentages', 'For one and for many', 'entry', pctSeven),
  'pct-recipe': kind('ratios-and-percentages', 'For one and for many', 'intermediate', pctRecipe),
  'pct-fewer': kind('ratios-and-percentages', 'For one and for many', 'intermediate', pctFewer),
  'pct-faster': kind('ratios-and-percentages', 'For one and for many', 'intermediate', pctFaster),
  'pct-outside': kind('ratios-and-percentages', 'Maps', 'intermediate', pctOutside),
  'pct-paper': kind('ratios-and-percentages', 'Maps', 'intermediate', pctPaper),
  'pct-hundred': kind('ratios-and-percentages', 'Out of a hundred', 'entry', pctHundred),
  'pct-point': kind('ratios-and-percentages', 'Out of a hundred', 'entry', pctPoint),
  'pct-back': kind('ratios-and-percentages', 'Out of a hundred', 'entry', pctBack),
  'pct-fraction': kind('ratios-and-percentages', 'Out of a hundred', 'intermediate', pctFraction),
  'pct-left': kind('ratios-and-percentages', 'Out of a hundred', 'entry', pctLeft),
  'pct-largest': kind('ratios-and-percentages', 'Out of a hundred', 'intermediate', pctLargest, false),
  'pct-of': kind('ratios-and-percentages', 'Percent of a number', 'entry', pctOf),
  'pct-turned': kind('ratios-and-percentages', 'Percent of a number', 'intermediate', pctTurned),
  'pct-tip': kind('ratios-and-percentages', 'Percent of a number', 'intermediate', pctTip),
  'pct-small': kind('ratios-and-percentages', 'Percent of a number', 'entry', pctSmall),
  'pct-which': kind('ratios-and-percentages', 'Which percent, which whole', 'entry', pctWhich),
  'pct-group': kind('ratios-and-percentages', 'Which percent, which whole', 'intermediate', pctGroup),
  'pct-whole': kind('ratios-and-percentages', 'Which percent, which whole', 'intermediate', pctWhole),
  'pct-before': kind('ratios-and-percentages', 'Which percent, which whole', 'advanced', pctBefore),
  'pct-change': kind('ratios-and-percentages', 'Up and down', 'intermediate', pctChange),
  'pct-more': kind('ratios-and-percentages', 'Up and down', 'entry', pctMore),
  'pct-factor': kind('ratios-and-percentages', 'Up and down', 'intermediate', pctFactor),
  'pct-row': kind('ratios-and-percentages', 'Up and down', 'intermediate', pctRow),
  'pct-together': kind('ratios-and-percentages', 'Up and down', 'advanced', pctTogether),
  'pct-undo': kind('ratios-and-percentages', 'Up and down', 'advanced', pctUndo),
  'pct-year': kind('ratios-and-percentages', 'Interest and news', 'entry', pctYear),
  'pct-second': kind('ratios-and-percentages', 'Interest and news', 'advanced', pctSecond),
  'pct-rate': kind('ratios-and-percentages', 'Interest and news', 'intermediate', pctRate),
  'pct-points': kind('ratios-and-percentages', 'Interest and news', 'intermediate', pctPoints),
  'pct-rare': kind('ratios-and-percentages', 'Interest and news', 'intermediate', pctRare),
  'srf-value': kind('surfaces-and-slopes', 'Reading a surface', 'entry', srfValue),
  'srf-middle': kind('surfaces-and-slopes', 'Reading a surface', 'entry', srfMiddle),
  'srf-cut': kind('surfaces-and-slopes', 'Reading a surface', 'entry', srfCut),
  'srf-ring': kind('surfaces-and-slopes', 'Reading a surface', 'entry', srfRing),
  'srf-shape': kind('surfaces-and-slopes', 'Reading a surface', 'entry', srfShape, false),
  'srf-path': kind('surfaces-and-slopes', 'Reading a surface', 'intermediate', srfPath),
  'srf-partial': kind('surfaces-and-slopes', 'Partial derivatives', 'entry', srfPartial),
  'srf-slope': kind('surfaces-and-slopes', 'Partial derivatives', 'entry', srfSlope),
  'srf-compass': kind('surfaces-and-slopes', 'Partial derivatives', 'intermediate', srfCompass),
  'srf-growth': kind('surfaces-and-slopes', 'Partial derivatives', 'intermediate', srfGrowth),
  'srf-wave': kind('surfaces-and-slopes', 'Partial derivatives', 'intermediate', srfWave),
  'srf-mixed': kind('surfaces-and-slopes', 'Partial derivatives', 'intermediate', srfMixed),
  'srf-second': kind('surfaces-and-slopes', 'Partial derivatives', 'intermediate', srfSecond),
  'srf-fits': kind('surfaces-and-slopes', 'Partial derivatives', 'advanced', srfFits),
  'srf-touch': kind('surfaces-and-slopes', 'Planes and errors', 'intermediate', srfTouch),
  'srf-plane': kind('surfaces-and-slopes', 'Planes and errors', 'entry', srfPlane),
  'srf-nearby': kind('surfaces-and-slopes', 'Planes and errors', 'intermediate', srfNearby),
  'srf-error': kind('surfaces-and-slopes', 'Planes and errors', 'intermediate', srfError),
  'srf-percent': kind('surfaces-and-slopes', 'Planes and errors', 'intermediate', srfPercent),
  'srf-normal': kind('surfaces-and-slopes', 'Planes and errors', 'intermediate', srfNormal),
  'srf-arrow': kind('surfaces-and-slopes', 'The gradient', 'entry', srfArrow),
  'srf-three': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfThree),
  'srf-steepest': kind('surfaces-and-slopes', 'The gradient', 'entry', srfSteepest),
  'srf-toward': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfToward),
  'srf-climb': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfClimb),
  'srf-angle': kind('surfaces-and-slopes', 'The gradient', 'entry', srfAngle),
  'srf-flat': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfFlat),
  'srf-level': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfLevel),
  'srf-tangent': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfTangent),
  'srf-ball': kind('surfaces-and-slopes', 'The gradient', 'intermediate', srfBall),
  'srf-walk': kind('surfaces-and-slopes', 'Paths and equations', 'entry', srfWalk),
  'srf-time': kind('surfaces-and-slopes', 'Paths and equations', 'intermediate', srfTime),
  'srf-sides': kind('surfaces-and-slopes', 'Paths and equations', 'intermediate', srfSides),
  'srf-curve': kind('surfaces-and-slopes', 'Paths and equations', 'intermediate', srfCurve),
  'srf-implicit': kind('surfaces-and-slopes', 'Paths and equations', 'advanced', srfImplicit),
  'srf-step': kind('surfaces-and-slopes', 'Paths and equations', 'intermediate', srfStep),
  'pks-coupled': kind('peaks-and-valleys', 'Level places', 'intermediate', pksCoupled),
  'pks-product': kind('peaks-and-valleys', 'Level places', 'entry', pksProduct),
  'pks-cubes': kind('peaks-and-valleys', 'Level places', 'intermediate', pksCubes),
  'pks-count': kind('peaks-and-valleys', 'Level places', 'intermediate', pksCount),
  'pks-height': kind('peaks-and-valleys', 'Level places', 'intermediate', pksHeight),
  'pks-three': kind('peaks-and-valleys', 'Level places', 'entry', pksThree),
  'pks-number': kind('peaks-and-valleys', 'Peak, valley or pass', 'entry', pksNumber),
  'pks-verdict-of': kind('peaks-and-valleys', 'Peak, valley or pass', 'entry', pksVerdictOf, false),
  'pks-quadratic': kind('peaks-and-valleys', 'Peak, valley or pass', 'intermediate', pksQuadratic, false),
  'pks-which': kind('peaks-and-valleys', 'Peak, valley or pass', 'intermediate', pksWhich),
  'pks-spot': kind('peaks-and-valleys', 'Peak, valley or pass', 'intermediate', pksSpot),
  'pks-border': kind('peaks-and-valleys', 'Peak, valley or pass', 'advanced', pksBorder),
  'pks-diagonal': kind('peaks-and-valleys', 'Peak, valley or pass', 'intermediate', pksDiagonal),
  'pks-leftover': kind('peaks-and-valleys', 'Squares and stand-ins', 'intermediate', pksLeftover),
  'pks-lowest': kind('peaks-and-valleys', 'Squares and stand-ins', 'intermediate', pksLowest),
  'pks-zeros': kind('peaks-and-valleys', 'Squares and stand-ins', 'entry', pksZeros),
  'pks-standin': kind('peaks-and-valleys', 'Squares and stand-ins', 'intermediate', pksStandin),
  'pks-exponential': kind('peaks-and-valleys', 'Squares and stand-ins', 'intermediate', pksExponential),
  'pks-mean': kind('peaks-and-valleys', 'Closest and best', 'entry', pksMean),
  'pks-origin': kind('peaks-and-valleys', 'Closest and best', 'intermediate', pksOrigin),
  'pks-line': kind('peaks-and-valleys', 'Closest and best', 'advanced', pksLine),
  'pks-plane': kind('peaks-and-valleys', 'Closest and best', 'intermediate', pksPlane),
  'pks-far': kind('peaks-and-valleys', 'Closest and best', 'intermediate', pksFar),
  'pks-houses': kind('peaks-and-valleys', 'Closest and best', 'entry', pksHouses),
  'pks-share': kind('peaks-and-valleys', 'Closest and best', 'entry', pksShare),
  'pks-box': kind('peaks-and-valleys', 'Closest and best', 'intermediate', pksBox),
  'pks-profit': kind('peaks-and-valleys', 'Closest and best', 'intermediate', pksProfit),
  'pks-corner': kind('peaks-and-valleys', 'Regions and rules', 'entry', pksCorner),
  'pks-outside': kind('peaks-and-valleys', 'Regions and rules', 'intermediate', pksOutside),
  'pks-dot': kind('peaks-and-valleys', 'Regions and rules', 'intermediate', pksDot),
  'pks-circle': kind('peaks-and-valleys', 'Regions and rules', 'intermediate', pksCircle),
  'pks-rim': kind('peaks-and-valleys', 'Regions and rules', 'advanced', pksRim),
  'pks-rope': kind('peaks-and-valleys', 'Regions and rules', 'intermediate', pksRope),
  'pks-nearest': kind('peaks-and-valleys', 'Regions and rules', 'intermediate', pksNearest),
  'pks-touch': kind('peaks-and-valleys', 'Regions and rules', 'intermediate', pksTouch),
  'pks-price': kind('peaks-and-valleys', 'Regions and rules', 'entry', pksPrice),
  'pks-lambda': kind('peaks-and-valleys', 'Regions and rules', 'advanced', pksLambda),
  'pks-sphere': kind('peaks-and-valleys', 'Regions and rules', 'advanced', pksSphere),
  'pks-equations': kind('peaks-and-valleys', 'Regions and rules', 'entry', pksEquations),
  'pks-step': kind('peaks-and-valleys', 'Small steps down', 'entry', pksStep),
  'pks-factor': kind('peaks-and-valleys', 'Small steps down', 'intermediate', pksFactor),
  'pks-limit': kind('peaks-and-valleys', 'Small steps down', 'advanced', pksLimit),
  'pks-halves': kind('peaks-and-valleys', 'Small steps down', 'intermediate', pksHalves),
  'vol-box': kind('double-and-triple-integrals', 'Boxes and slices', 'entry', volBox),
  'vol-four': kind('double-and-triple-integrals', 'Boxes and slices', 'intermediate', volFour),
  'vol-inner': kind('double-and-triple-integrals', 'Boxes and slices', 'entry', volInner),
  'vol-rect': kind('double-and-triple-integrals', 'Boxes and slices', 'entry', volRect),
  'vol-powers': kind('double-and-triple-integrals', 'Boxes and slices', 'intermediate', volPowers),
  'vol-zero': kind('double-and-triple-integrals', 'Boxes and slices', 'intermediate', volZero),
  'vol-split': kind('double-and-triple-integrals', 'Boxes and slices', 'entry', volSplit),
  'vol-triangle': kind('double-and-triple-integrals', 'Regions and orders', 'intermediate', volTriangle),
  'vol-between': kind('double-and-triple-integrals', 'Regions and orders', 'intermediate', volBetween),
  'vol-area': kind('double-and-triple-integrals', 'Regions and orders', 'intermediate', volArea),
  'vol-border': kind('double-and-triple-integrals', 'Regions and orders', 'entry', volBorder),
  'vol-pyramid': kind('double-and-triple-integrals', 'Regions and orders', 'intermediate', volPyramid),
  'vol-swap-line': kind('double-and-triple-integrals', 'Regions and orders', 'entry', volSwapLine),
  'vol-swap-curve': kind('double-and-triple-integrals', 'Regions and orders', 'intermediate', volSwapCurve),
  'vol-swap-done': kind('double-and-triple-integrals', 'Regions and orders', 'advanced', volSwapDone),
  'vol-average': kind('double-and-triple-integrals', 'Averages and balance', 'entry', volAverage),
  'vol-plane': kind('double-and-triple-integrals', 'Averages and balance', 'entry', volPlane),
  'vol-mean-product': kind('double-and-triple-integrals', 'Averages and balance', 'intermediate', volMeanProduct),
  'vol-mass': kind('double-and-triple-integrals', 'Averages and balance', 'intermediate', volMass),
  'vol-corners': kind('double-and-triple-integrals', 'Averages and balance', 'entry', volCorners),
  'vol-heavy': kind('double-and-triple-integrals', 'Averages and balance', 'intermediate', volHeavy),
  'vol-spin': kind('double-and-triple-integrals', 'Averages and balance', 'entry', volSpin),
  'vol-axis': kind('double-and-triple-integrals', 'Averages and balance', 'intermediate', volAxis),
  'vol-polar': kind('double-and-triple-integrals', 'Round regions', 'entry', volPolar),
  'vol-disk': kind('double-and-triple-integrals', 'Round regions', 'intermediate', volDisk),
  'vol-hill': kind('double-and-triple-integrals', 'Round regions', 'intermediate', volHill),
  'vol-ring': kind('double-and-triple-integrals', 'Round regions', 'intermediate', volRing),
  'vol-slice': kind('double-and-triple-integrals', 'Round regions', 'intermediate', volSlice),
  'vol-edge': kind('double-and-triple-integrals', 'Round regions', 'intermediate', volEdge),
  'vol-bell': kind('double-and-triple-integrals', 'Round regions', 'advanced', volBell),
  'vol-petal': kind('double-and-triple-integrals', 'Round regions', 'advanced', volPetal),
  'vol-brick': kind('double-and-triple-integrals', 'Solids', 'entry', volBrick),
  'vol-bowl': kind('double-and-triple-integrals', 'Solids', 'intermediate', volBowl),
  'vol-can': kind('double-and-triple-integrals', 'Solids', 'intermediate', volCan),
  'vol-drill': kind('double-and-triple-integrals', 'Solids', 'advanced', volDrill),
  'vol-shell': kind('double-and-triple-integrals', 'Solids', 'entry', volShell),
  'vol-layers': kind('double-and-triple-integrals', 'Solids', 'advanced', volLayers),
  'vol-scoop': kind('double-and-triple-integrals', 'Solids', 'advanced', volScoop),
  'vol-far': kind('double-and-triple-integrals', 'New coordinates', 'entry', volFar),
  'vol-jacobian': kind('double-and-triple-integrals', 'New coordinates', 'intermediate', volJacobian),
  'vol-ellipse': kind('double-and-triple-integrals', 'New coordinates', 'entry', volEllipse),
  'vol-bent': kind('double-and-triple-integrals', 'New coordinates', 'advanced', volBent),
  'vol-undo': kind('double-and-triple-integrals', 'New coordinates', 'advanced', volUndo),
  'vol-which': kind('double-and-triple-integrals', 'New coordinates', 'entry', volWhich, false),
  'fld-place': kind('curves-and-vector-fields', 'Paths in space', 'entry', fldPlace),
  'fld-velocity': kind('curves-and-vector-fields', 'Paths in space', 'entry', fldVelocity),
  'fld-accel': kind('curves-and-vector-fields', 'Paths in space', 'intermediate', fldAccel),
  'fld-speed': kind('curves-and-vector-fields', 'Paths in space', 'entry', fldSpeed),
  'fld-helix': kind('curves-and-vector-fields', 'Paths in space', 'intermediate', fldHelix),
  'fld-line': kind('curves-and-vector-fields', 'Paths in space', 'intermediate', fldLine),
  'fld-square': kind('curves-and-vector-fields', 'Paths in space', 'advanced', fldSquare),
  'fld-way': kind('curves-and-vector-fields', 'Length and bends', 'entry', fldWay),
  'fld-turns': kind('curves-and-vector-fields', 'Length and bends', 'intermediate', fldTurns),
  'fld-cubic': kind('curves-and-vector-fields', 'Length and bends', 'advanced', fldCubic),
  'fld-thread': kind('curves-and-vector-fields', 'Length and bends', 'intermediate', fldThread),
  'fld-circle': kind('curves-and-vector-fields', 'Length and bends', 'entry', fldCircle),
  'fld-bend': kind('curves-and-vector-fields', 'Length and bends', 'intermediate', fldBend),
  'fld-coil': kind('curves-and-vector-fields', 'Length and bends', 'advanced', fldCoil),
  'fld-side': kind('curves-and-vector-fields', 'Length and bends', 'intermediate', fldSide),
  'fld-along': kind('curves-and-vector-fields', 'Length and bends', 'advanced', fldAlong),
  'fld-wire': kind('curves-and-vector-fields', 'Along a wire', 'intermediate', fldWire),
  'fld-arch': kind('curves-and-vector-fields', 'Along a wire', 'intermediate', fldArch),
  'fld-mean': kind('curves-and-vector-fields', 'Along a wire', 'intermediate', fldMean),
  'fld-arrow': kind('curves-and-vector-fields', 'Fields and work', 'entry', fldArrow),
  'fld-uphill': kind('curves-and-vector-fields', 'Fields and work', 'intermediate', fldUphill),
  'fld-steady': kind('curves-and-vector-fields', 'Fields and work', 'entry', fldSteady),
  'fld-curved': kind('curves-and-vector-fields', 'Fields and work', 'intermediate', fldCurved),
  'fld-whirl': kind('curves-and-vector-fields', 'Fields and work', 'intermediate', fldWhirl),
  'fld-corner': kind('curves-and-vector-fields', 'Fields and work', 'intermediate', fldCorner),
  'fld-loop': kind('curves-and-vector-fields', 'Fields and work', 'entry', fldLoop),
  'fld-ends': kind('curves-and-vector-fields', 'Hidden hills', 'entry', fldEnds),
  'fld-which': kind('curves-and-vector-fields', 'Hidden hills', 'intermediate', fldWhich, false),
  'fld-match': kind('curves-and-vector-fields', 'Hidden hills', 'intermediate', fldMatch),
  'fld-hill': kind('curves-and-vector-fields', 'Hidden hills', 'intermediate', fldHill),
  'fld-hill-space': kind('curves-and-vector-fields', 'Hidden hills', 'advanced', fldHillSpace),
  'fld-slide': kind('curves-and-vector-fields', 'Hidden hills', 'intermediate', fldSlide),
  'fld-spring': kind('curves-and-vector-fields', 'Hidden hills', 'intermediate', fldSpring),
  'fld-force': kind('curves-and-vector-fields', 'Hidden hills', 'advanced', fldForce),
  'fld-div': kind('curves-and-vector-fields', 'Sources and whirls', 'entry', fldDiv),
  'fld-curl': kind('curves-and-vector-fields', 'Sources and whirls', 'entry', fldCurl),
  'fld-div-at': kind('curves-and-vector-fields', 'Sources and whirls', 'intermediate', fldDivAt),
  'fld-div-rule': kind('curves-and-vector-fields', 'Sources and whirls', 'intermediate', fldDivRule),
  'fld-curl-at': kind('curves-and-vector-fields', 'Sources and whirls', 'advanced', fldCurlAt),
  'fld-wheel': kind('curves-and-vector-fields', 'Sources and whirls', 'intermediate', fldWheel),
  'fld-sign': kind('curves-and-vector-fields', 'Sources and whirls', 'entry', fldSign, false),
  'flw-wind': kind('flux-and-the-big-theorems', 'Across a curve', 'entry', flwWind),
  'flw-turn': kind('flux-and-the-big-theorems', 'Across a curve', 'entry', flwTurn),
  'flw-round': kind('flux-and-the-big-theorems', 'Across a curve', 'intermediate', flwRound),
  'flw-springs': kind('flux-and-the-big-theorems', 'Across a curve', 'entry', flwSprings),
  'flw-pond': kind('flux-and-the-big-theorems', 'Across a curve', 'intermediate', flwPond),
  'flw-balance': kind('flux-and-the-big-theorems', 'Across a curve', 'intermediate', flwBalance),
  'flw-inside': kind('flux-and-the-big-theorems', 'Around the edge', 'entry', flwInside),
  'flw-box': kind('flux-and-the-big-theorems', 'Around the edge', 'entry', flwBox),
  'flw-disk': kind('flux-and-the-big-theorems', 'Around the edge', 'intermediate', flwDisk),
  'flw-ring': kind('flux-and-the-big-theorems', 'Around the edge', 'advanced', flwRing),
  'flw-winding': kind('flux-and-the-big-theorems', 'Around the edge', 'intermediate', flwWinding),
  'flw-grow': kind('flux-and-the-big-theorems', 'Around the edge', 'advanced', flwGrow),
  'flw-corners': kind('flux-and-the-big-theorems', 'Around the edge', 'entry', flwCorners),
  'flw-kite': kind('flux-and-the-big-theorems', 'Around the edge', 'intermediate', flwKite),
  'flw-ellipse': kind('flux-and-the-big-theorems', 'Around the edge', 'intermediate', flwEllipse),
  'flw-spot': kind('flux-and-the-big-theorems', 'Surfaces and normals', 'entry', flwSpot),
  'flw-normal': kind('flux-and-the-big-theorems', 'Surfaces and normals', 'intermediate', flwNormal),
  'flw-cross': kind('flux-and-the-big-theorems', 'Surfaces and normals', 'advanced', flwCross),
  'flw-ball': kind('flux-and-the-big-theorems', 'Area and weight', 'entry', flwBall),
  'flw-roof': kind('flux-and-the-big-theorems', 'Area and weight', 'intermediate', flwRoof),
  'flw-pipe': kind('flux-and-the-big-theorems', 'Area and weight', 'entry', flwPipe),
  'flw-band': kind('flux-and-the-big-theorems', 'Area and weight', 'intermediate', flwBand),
  'flw-coat': kind('flux-and-the-big-theorems', 'Area and weight', 'entry', flwCoat),
  'flw-height': kind('flux-and-the-big-theorems', 'Area and weight', 'advanced', flwHeight),
  'flw-net': kind('flux-and-the-big-theorems', 'Through a surface', 'entry', flwNet),
  'flw-slope': kind('flux-and-the-big-theorems', 'Through a surface', 'intermediate', flwSlope),
  'flw-globe': kind('flux-and-the-big-theorems', 'Through a surface', 'intermediate', flwGlobe),
  'flw-side': kind('flux-and-the-big-theorems', 'Through a surface', 'intermediate', flwSide),
  'flw-film': kind('flux-and-the-big-theorems', 'Films in a wire', 'entry', flwFilm),
  'flw-dome': kind('flux-and-the-big-theorems', 'Films in a wire', 'intermediate', flwDome),
  'flw-wire': kind('flux-and-the-big-theorems', 'Films in a wire', 'advanced', flwWire),
  'flw-source': kind('flux-and-the-big-theorems', 'Films in a wire', 'intermediate', flwSource),
  'flw-solid': kind('flux-and-the-big-theorems', 'Closed boxes', 'entry', flwSolid),
  'flw-brick': kind('flux-and-the-big-theorems', 'Closed boxes', 'intermediate', flwBrick),
  'flw-cubes': kind('flux-and-the-big-theorems', 'Closed boxes', 'advanced', flwCubes),
  'flw-charges': kind('flux-and-the-big-theorems', 'Closed boxes', 'entry', flwCharges),
  'flw-planet': kind('flux-and-the-big-theorems', 'Closed boxes', 'intermediate', flwPlanet),
  'flw-lap': kind('flux-and-the-big-theorems', 'Closed boxes', 'entry', flwLap),
  'flw-lap-at': kind('flux-and-the-big-theorems', 'Closed boxes', 'intermediate', flwLapAt),
  'flw-theorem': kind('flux-and-the-big-theorems', 'Closed boxes', 'entry', flwTheorem, false),
  'rnd-abs': kind('rounding-and-errors', 'Errors and digits', 'entry', rndAbs),
  'rnd-rel': kind('rounding-and-errors', 'Errors and digits', 'entry', rndRel),
  'rnd-bound': kind('rounding-and-errors', 'Errors and digits', 'intermediate', rndBound),
  'rnd-count': kind('rounding-and-errors', 'Errors and digits', 'entry', rndCount),
  'rnd-small': kind('rounding-and-errors', 'Errors and digits', 'intermediate', rndSmall),
  'rnd-large': kind('rounding-and-errors', 'Errors and digits', 'entry', rndLarge),
  'rnd-read': kind('rounding-and-errors', 'Base two', 'entry', rndRead),
  'rnd-write': kind('rounding-and-errors', 'Base two', 'intermediate', rndWrite),
  'rnd-ends': kind('rounding-and-errors', 'Base two', 'entry', rndEnds, false),
  'rnd-place': kind('rounding-and-errors', 'Base two', 'entry', rndPlace),
  'rnd-exponent': kind('rounding-and-errors', 'Numbers in a computer', 'entry', rndExponent),
  'rnd-front': kind('rounding-and-errors', 'Numbers in a computer', 'intermediate', rndFront),
  'rnd-bias': kind('rounding-and-errors', 'Numbers in a computer', 'intermediate', rndBias),
  'rnd-gap': kind('rounding-and-errors', 'Numbers in a computer', 'intermediate', rndGap),
  'rnd-toy-gap': kind('rounding-and-errors', 'Numbers in a computer', 'intermediate', rndToyGap),
  'rnd-add': kind('rounding-and-errors', 'The small machine', 'entry', rndAdd),
  'rnd-lost': kind('rounding-and-errors', 'The small machine', 'intermediate', rndLost),
  'rnd-first': kind('rounding-and-errors', 'The small machine', 'intermediate', rndFirst),
  'rnd-mul': kind('rounding-and-errors', 'The small machine', 'intermediate', rndMul),
  'rnd-even': kind('rounding-and-errors', 'The small machine', 'entry', rndEven),
  'rnd-cancel': kind('rounding-and-errors', 'The small machine', 'intermediate', rndCancel),
  'rnd-clever': kind('rounding-and-errors', 'Better ways', 'intermediate', rndClever),
  'rnd-squares': kind('rounding-and-errors', 'Better ways', 'entry', rndSquares),
  'rnd-vieta': kind('rounding-and-errors', 'Better ways', 'intermediate', rndVieta),
  'rnd-horner': kind('rounding-and-errors', 'Better ways', 'intermediate', rndHorner),
  'rnd-horner-step': kind('rounding-and-errors', 'Better ways', 'intermediate', rndHornerStep),
  'rnd-work': kind('rounding-and-errors', 'Better ways', 'entry', rndWork),
  'rnd-bag': kind('rounding-and-errors', 'Better ways', 'advanced', rndBag),
  'rnd-power': kind('rounding-and-errors', 'How errors grow', 'entry', rndPower),
  'rnd-diff': kind('rounding-and-errors', 'How errors grow', 'intermediate', rndDiff),
  'rnd-lose': kind('rounding-and-errors', 'How errors grow', 'intermediate', rndLose),
  'rnd-grow': kind('rounding-and-errors', 'How errors grow', 'entry', rndGrow),
  'rnd-stable': kind('rounding-and-errors', 'How errors grow', 'entry', rndStable, false),
  'rnd-slope': kind('rounding-and-errors', 'How errors grow', 'intermediate', rndSlope),
  'rnd-best': kind('rounding-and-errors', 'How errors grow', 'advanced', rndBest),
  'rnd-order': kind('rounding-and-errors', 'How errors grow', 'intermediate', rndOrder),
  'rnd-faster': kind('rounding-and-errors', 'How errors grow', 'entry', rndFaster),
  'slv-value': kind('solving-step-by-step', 'Find the bracket', 'entry', slvValue),
  'slv-between': kind('solving-step-by-step', 'Find the bracket', 'entry', slvBetween),
  'slv-changes': kind('solving-step-by-step', 'Find the bracket', 'entry', slvChanges),
  'slv-middle': kind('solving-step-by-step', 'Cut in half', 'entry', slvMiddle),
  'slv-half': kind('solving-step-by-step', 'Cut in half', 'entry', slvHalf, false),
  'slv-cuts': kind('solving-step-by-step', 'Cut in half', 'intermediate', slvCuts),
  'slv-length': kind('solving-step-by-step', 'Cut in half', 'entry', slvLength),
  'slv-line': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvLine),
  'slv-root': kind('solving-step-by-step', 'Lines and tangents', 'entry', slvRoot),
  'slv-tangent': kind('solving-step-by-step', 'Lines and tangents', 'entry', slvTangent),
  'slv-cube': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvCube),
  'slv-divide': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvDivide),
  'slv-secant': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvSecant),
  'slv-secant-root': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvSecantRoot),
  'slv-level': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvLevel),
  'slv-double': kind('solving-step-by-step', 'Lines and tangents', 'intermediate', slvDouble),
  'slv-digits': kind('solving-step-by-step', 'How fast?', 'entry', slvDigits),
  'slv-square': kind('solving-step-by-step', 'How fast?', 'intermediate', slvSquare),
  'slv-order': kind('solving-step-by-step', 'How fast?', 'intermediate', slvOrder),
  'slv-part': kind('solving-step-by-step', 'How fast?', 'intermediate', slvPart),
  'slv-steps': kind('solving-step-by-step', 'How fast?', 'intermediate', slvSteps),
  'slv-rest': kind('solving-step-by-step', 'How fast?', 'advanced', slvRest),
  'slv-tolerance': kind('solving-step-by-step', 'How fast?', 'entry', slvTolerance),
  'slv-flat': kind('solving-step-by-step', 'How fast?', 'intermediate', slvFlat),
  'slv-round': kind('solving-step-by-step', 'Round and round', 'entry', slvRound),
  'slv-fixed': kind('solving-step-by-step', 'Round and round', 'intermediate', slvFixed),
  'slv-settles': kind('solving-step-by-step', 'Round and round', 'entry', slvSettles, false),
  'slv-other-way': kind('solving-step-by-step', 'Round and round', 'intermediate', slvOtherWay),
  'slv-damp': kind('solving-step-by-step', 'Round and round', 'advanced', slvDamp),
  'slv-jump': kind('solving-step-by-step', 'Round and round', 'advanced', slvJump),
  'slv-golden': kind('solving-step-by-step', 'Round and round', 'entry', slvGolden),
  'slv-deflate': kind('solving-step-by-step', 'Polynomials and systems', 'intermediate', slvDeflate),
  'slv-other-zero': kind('solving-step-by-step', 'Polynomials and systems', 'intermediate', slvOtherZero),
  'slv-remainder': kind('solving-step-by-step', 'Polynomials and systems', 'entry', slvRemainder),
  'slv-pivot': kind('solving-step-by-step', 'Polynomials and systems', 'entry', slvPivot),
  'slv-factor': kind('solving-step-by-step', 'Polynomials and systems', 'entry', slvFactor),
  'slv-work': kind('solving-step-by-step', 'Polynomials and systems', 'intermediate', slvWork),
  'slv-jacobi': kind('solving-step-by-step', 'Polynomials and systems', 'intermediate', slvJacobi),
  'slv-seidel': kind('solving-step-by-step', 'Polynomials and systems', 'intermediate', slvSeidel),
  'slv-strong': kind('solving-step-by-step', 'Polynomials and systems', 'entry', slvStrong, false),
  'angle-letter': kind('angles', 'Angles with a letter', 'advanced', angleLetter),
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
    for (const key of ['match', 'form', 'language']) if (made[key]) question[key] = made[key];
  } else {
    const wrong = unique([...rng.shuffled(made.wrong), ...(made.more ?? [])])
      .filter((w) => w !== made.right)
      .slice(0, 3);
    const texts = rng.shuffled([made.right, ...wrong]);
    question.choices = texts.map((text, i) => ({ id: 'ABCD'[i], text }));
    question.answer = 'ABCD'[texts.indexOf(made.right)];
  }
  for (const key of ['code', 'graph']) if (made[key]) question[key] = made[key];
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
