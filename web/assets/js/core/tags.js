/**
 * What the tags of decks, labs and Academy pages mean: the area, the system and the exam.
 *
 * Written by scripts/make_fixtures.py from src/sparkquill/tags.py and
 * scripts/tags.template.js. Do not edit the built file: change those two.
 */

/** The order the groups are shown in. A tag that isn't in TAGS is a "topic". */
export const GROUPS = Object.freeze(['area', 'system', 'exam', 'topic']);

/** Every known tag. An area has a `family`, whose own id is a tag too; an exam has its `full` name. */
export const TAGS = Object.freeze({
  networking: { group: 'area', label: 'Networking', family: 'networking' },
  'network-basics': { group: 'area', label: 'Network basics', family: 'networking' },
  addressing: { group: 'area', label: 'IP addressing', family: 'networking' },
  switching: { group: 'area', label: 'Switching', family: 'networking' },
  routing: { group: 'area', label: 'Routing', family: 'networking' },
  'network-services': { group: 'area', label: 'NAT, DHCP and DNS', family: 'networking' },
  'network-security': { group: 'area', label: 'Network security', family: 'networking' },
  'device-management': { group: 'area', label: 'Device management', family: 'networking' },
  troubleshooting: { group: 'area', label: 'Troubleshooting', family: 'networking' },
  cybersecurity: { group: 'area', label: 'Cybersecurity', family: 'cybersecurity' },
  pentest: { group: 'area', label: 'Penetration testing', family: 'cybersecurity' },
  'blue-team': { group: 'area', label: 'Security operations', family: 'cybersecurity' },
  'incident-response': { group: 'area', label: 'Incident response', family: 'cybersecurity' },
  'threat-hunting': { group: 'area', label: 'Threat hunting', family: 'cybersecurity' },
  forensics: { group: 'area', label: 'Forensics', family: 'cybersecurity' },
  hardening: { group: 'area', label: 'Hardening', family: 'cybersecurity' },
  'secure-coding': { group: 'area', label: 'Secure coding', family: 'cybersecurity' },
  'ai-security': { group: 'area', label: 'AI security', family: 'cybersecurity' },
  governance: { group: 'area', label: 'Governance and risk', family: 'cybersecurity' },
  'command-line': { group: 'area', label: 'Command line', family: 'command-line' },
  administration: { group: 'area', label: 'Administration', family: 'command-line' },
  scripting: { group: 'area', label: 'Scripting', family: 'command-line' },
  'scheduled-tasks': { group: 'area', label: 'Scheduled tasks', family: 'command-line' },
  programming: { group: 'area', label: 'Programming', family: 'programming' },
  python: { group: 'area', label: 'Python', family: 'programming' },
  csharp: { group: 'area', label: 'C#', family: 'programming' },
  rust: { group: 'area', label: 'Rust', family: 'programming' },
  java: { group: 'area', label: 'Java', family: 'programming' },
  c: { group: 'area', label: 'C', family: 'programming' },
  cpp: { group: 'area', label: 'C++', family: 'programming' },
  go: { group: 'area', label: 'Go', family: 'programming' },
  javascript: { group: 'area', label: 'JavaScript', family: 'programming' },
  web: { group: 'area', label: 'Web development', family: 'programming' },
  games: { group: 'area', label: 'Games', family: 'programming' },
  assembly: { group: 'area', label: 'Assembly', family: 'programming' },
  compilers: { group: 'area', label: 'Compilers', family: 'programming' },
  databases: { group: 'area', label: 'Databases', family: 'databases' },
  sql: { group: 'area', label: 'SQL', family: 'databases' },
  nosql: { group: 'area', label: 'NoSQL', family: 'databases' },
  kql: { group: 'area', label: 'KQL', family: 'databases' },
  math: { group: 'area', label: 'Math', family: 'math' },
  arithmetic: { group: 'area', label: 'Arithmetic', family: 'math' },
  algebra: { group: 'area', label: 'Algebra', family: 'math' },
  geometry: { group: 'area', label: 'Geometry', family: 'math' },
  'algebra-2': { group: 'area', label: 'Algebra 2', family: 'math' },
  trigonometry: { group: 'area', label: 'Trigonometry', family: 'math' },
  precalculus: { group: 'area', label: 'Precalculus', family: 'math' },
  calculus: { group: 'area', label: 'Calculus', family: 'math' },
  'multivariable-calculus': { group: 'area', label: 'Calculus with several variables', family: 'math' },
  'numerical-methods': { group: 'area', label: 'Numerical methods', family: 'math' },
  'abstract-algebra': { group: 'area', label: 'Abstract algebra', family: 'math' },
  'real-analysis': { group: 'area', label: 'Real analysis', family: 'math' },
  statistics: { group: 'area', label: 'Statistics', family: 'math' },
  'linear-algebra': { group: 'area', label: 'Linear algebra', family: 'math' },
  'discrete-math': { group: 'area', label: 'Discrete math', family: 'math' },
  'cisco-ios': { group: 'system', label: 'Cisco IOS' },
  linux: { group: 'system', label: 'Linux' },
  windows: { group: 'system', label: 'Windows' },
  macos: { group: 'system', label: 'macOS' },
  'active-directory': { group: 'system', label: 'Active Directory' },
  'web-apps': { group: 'system', label: 'Web apps' },
  cloud: { group: 'system', label: 'Cloud' },
  mobile: { group: 'system', label: 'Mobile' },
  iot: { group: 'system', label: 'IoT' },
  'ai-systems': { group: 'system', label: 'AI systems' },
  ccna: { group: 'exam', label: 'CCNA', full: 'Cisco CCNA (200-301)' },
  ccnp: { group: 'exam', label: 'CCNP', full: 'Cisco CCNP' },
  'security-plus': { group: 'exam', label: 'Security+', full: 'CompTIA Security+ (SY0-801)' },
  'cysa-plus': { group: 'exam', label: 'CySA+', full: 'CompTIA CySA+ (CS0-004)' },
  'pentest-plus': { group: 'exam', label: 'PenTest+', full: 'CompTIA PenTest+ (PT0-003)' },
  'secai-plus': { group: 'exam', label: 'SecAI+', full: 'CompTIA SecAI+ (CY0-001)' },
  ejpt: { group: 'exam', label: 'eJPT', full: 'INE eJPT' },
  ceh: { group: 'exam', label: 'CEH', full: 'EC-Council CEH (312-50, v13)' },
  oscp: { group: 'exam', label: 'OSCP+', full: 'OffSec OSCP+ (PEN-200)' },
  cpent: { group: 'exam', label: 'CPENT', full: 'EC-Council CPENT (v2)' },
});

const ORDER = new Map(Object.keys(TAGS).map((t, i) => [t, i]));
const known = (tag) => (Object.hasOwn(TAGS, tag) ? TAGS[tag] : null);
const isFamily = (tag) => known(tag)?.family === tag;

/** The group and label of a tag. An unknown tag is a topic labelled `#tag`. */
export const describeTag = (tag) => known(tag) ?? { group: 'topic', label: `#${tag}` };

/** Areas, systems, exams, then topics as they came. A family is left out next to a more exact area of it. */
export function sortTags(tags) {
  const all = [...new Set(tags || [])];
  const exact = new Set(all.filter((t) => known(t)?.family && !isFamily(t)).map((t) => TAGS[t].family));
  return [...all.filter((t) => known(t) && !exact.has(t)).sort((a, b) => ORDER.get(a) - ORDER.get(b)), ...all.filter((t) => !known(t))];
}

/** Whether something tagged `tags` belongs under `wanted`. A family takes in all its areas. */
export const hasTag = (tags, wanted) => (tags || []).some((t) => t === wanted || (isFamily(wanted) && known(t)?.family === wanted));

/** The full names of the exams in `tags`. */
export const examNames = (tags) =>
  sortTags(tags)
    .filter((t) => describeTag(t).group === 'exam')
    .map((t) => TAGS[t].full);

/** Whether `tags` fits every group picked in `picked`, such as `{area: 'routing', exam: 'ccna'}`. */
export const fits = (tags, picked) => GROUPS.every((g) => !picked[g] || hasTag(tags, picked[g]));

/** Text to search a deck or lab by: its tags, and their labels ("cisco-ios", "Cisco IOS"). */
export const tagWords = (tags) => (tags || []).map((t) => `${t} ${describeTag(t).label} ${describeTag(t).full ?? ''}`).join(' ');

/**
 * What can be picked in one group, given what is picked in the others:
 * `[{tag, label, family, count}]`, in table order, topics by name. `lists` is the tags of each item.
 */
export function options(lists, group, picked = {}) {
  const others = { ...picked, [group]: '' };
  const used = new Set(lists.flatMap((tags) => tags || []).filter((t) => describeTag(t).group === group));
  for (const t of [...used]) if (known(t)?.family) used.add(TAGS[t].family);
  const order = (a, b) => (group === 'topic' ? a.localeCompare(b) : ORDER.get(a) - ORDER.get(b));
  return [...used].sort(order).map((tag) => ({
    tag,
    label: describeTag(tag).full ?? describeTag(tag).label,
    family: known(tag)?.family ?? '',
    count: lists.filter((tags) => fits(tags, others) && hasTag(tags, tag)).length,
  }));
}
