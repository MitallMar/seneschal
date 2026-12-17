// Everything that changes during play is plain data. All time references are zero-based decades.
export type Mode = 'home' | 'charter' | 'iron'
export type Origin = 'ink' | 'word' | 'craft'
export type Order = 'work' | 'light' | 'seek' | 'press' | 'rest' | 'train'
export type Tactic = 'relay'|'pack'|'mentor'
export interface Maneuver { type:Tactic; rank:number }
export type Tenure = 'house' | 'guest' | 'free'
export type Filter = 'money' | 'people' | 'town' | 'road' | 'office'
export type Site = 'office' | 'inn' | 'homes' | 'market' | 'forge' | 'loom' | 'lab' | 'clinic' | 'yard' | 'bath'
export type Good = 'rope' | 'iron' | 'case' | 'cloak' | 'seal' | 'tea'
export type Axis = 0 | 1 | 2
export type Three = [number, number, number]
export type Kind = 'safe' | 'touch' | 'loss' | 'wound' | 'lost' | 'empty'
export type Feeling = 'up' | 'down' | 'note' | 'story'
export type Choice = 'none' | 'one' | 'two'
export interface Start {
  seed: string
  name: string
  portrait: number
  mode: Mode
  origin: Origin
}
export type Cmd = string
export interface Run {
  school?:{marks:string[],folded:boolean,off:boolean,previous?:number[]}
  story?:number
  version: number
  start: Start
  turns: Cmd[][]
  draft: Cmd[]
  draftSlices?: number[]
}
export type ProgressSource='visit'|'recruit'|'train'|'road'|'gear'|'success'|'craft'|'town'|'help'|'letters'|'charter'|'pacts'
export interface Master {
  history:{turn:number;from:ProgressSource;value:number}[]
  days:{turn:number;art:Origin;who:number;name:string;text:string}[]
  level: number
  xp: number
  points: number
  ink: number
  word: number
  craft: number
  talent: string
  sessions: number
  done: number
  wages: number
}
export interface Work {
  id: Site
  level: number
  xp: number
  jobs: number
  used: number
  helped: number
  served: number
  path: Choice
  path2: Choice
  began: number
  earned: number
  promoted: number
  refining: boolean
}
export type Address='orchard'|'shutters'|'oven'|'lantern'
export interface Home {
  key:Address
  who:number
  turn:number
  price:number
  help:{turn:number;text:string}[]
}
export interface PooledOrder {
  team:number
  good:Good
  start:number
  paused:boolean
  history:{
    turn:number
    serial:number
    quality:number
    life:number
    price:number
    fees:{id:number;paid:number;left:number}[]
  }[]
}
export interface Relic {
  shared?:boolean
  id: number
  good: Good
  quality: number
  left: number
  max: number
  owner: number | null
  made: number
  source: string
}
export interface Person {
  id: number
  level: number
  xp: number
  skill: Three
  focus: Axis
  power: number
  craft: number
  condition: number
  character: string
  injured: number
  hurt: number
  pull: number
  fatigue: number
  mood: number
  wait: number
  tours: number
  highest: number
  money: number
  title: string
  status: 'hired' | 'loose' | 'camp' | 'left' | 'dead' | 'away' | 'retired'
  memory: Memory[]
  available: number
  debt: number
  training: number
  grace: number
  stake?:{site:Site;turn:number;amount:number}
}
export interface Memory { turn: number; text: string }
export interface Team {
  id: number
  name: string
  type: Tenure
  members: number[]
  lead: number
  route: number
  order: Order
  via: number
  backup: boolean
  repeat: boolean
  progress: number
  fame: number
  joint: Record<number,number>
  tactic: ''|Tactic
  failures: number
  pay: number
  gross: number
  visits: number[]
  joined: number
  agency: number
  active: Journey | null
  missing: Rescue | null
  gone: string
}
export interface Rescue {
  turn: number
  route: number
  trouble: string
  patient: number
  extra: number
}
export interface Path {
  id: number
  reveal: boolean
  permanent: boolean
  reports: number
  seen: number
  richness: number
  weather: string
  since: number
  witness: string
  traced: number
  rescue: number
  sign: string
  anchor: number
  runs: number
  shifted: number
}
export type Engraver='forge'|'loom'|'lab'
export interface Emblem {
  owner:number
  site:Engraver
  route:number
  report:number
  maker:number
  turn:number
  quality:number
  uses:number
  helped:number
}
export interface Line {
  owner?: number
  item?: Good
  trace?: number
  tactic?: boolean
  aid?: boolean
  why: string
  add: Three
}
export interface Trace {
  code:'marks'|'rope'|'noise'|'pack'
  team:number
  route:number
  turn:number
  expires:number
}
export interface Echo {
  lead:number
  team:number
  turn:number
  move:'cross'|'repeat'|'answer'
  card:Danger
}
export type Discovery='steel'|'silver'|'lamp'|'islet'
export interface Resolution {
  find:Discovery
  reply:4|5
  success:boolean
  text:string
}
export interface PriceNote {
  starting:number
  richness:number
  others:number
  size:number
  demand:number
  tempo:number
  scout:number
  bonus:number
  ore:number
  mooring:number
  basic:number
  claim:number
  alone:number
  full:number
  unsold:number
}
export interface Journey {
  emblems:Emblem[]
  quote:PriceNote
  find?:Discovery
  art?: Maneuver
  trails: Trace[]
  echo?:Echo
  team: number
  members: number[]
  lead: number
  ids: number[]
  turn: number
  due: number
  route: number
  order: Order
  paid: number
  forecast: Three
  bonus: Line[]
  need: Three
  demand: Line[]
  claim: number
  caution: number
  detail: string
  supply: Good[]
  materials: Partial<Record<Good,number>>
  method: string
  aid: number
  via: number
  approach: string
  savedWeather: string
  signs: string[]
  danger: string
  base: number
  fee: number
}
export interface Danger {
  code: string
  name: string
  text: string
  mod: Three
  loot: number
  clue: string
}
export interface Trial {
  boosts: Line[]
  kind: Kind
  danger: Danger
  climate: string
  diff: Three
  gap: number
  weak: Axis
  harvest: number
  trainee: number
  guarded: boolean
  gain: number
  salvage: number
  extraLoad: number
  recovery?:number
  wagons?:number
}
export interface Preview {
  job: Journey
  trials: Trial[]
  stop: string
  hold: string
  caution: string
  clear: number
  injured: number
  risk: number
  worst: number
  best: number
  pressure: number
  rivals: string[]
}
export interface Influence {
  factor:string
  add:Three
  kind:Kind
  amount:number
  benefit:number
}
export interface Tale {
  emblems:Emblem[]
  quote:PriceNote
  bounty:number
  strain:{id:number;before:number;start:number;pull:number;fatigue:number;detail:string}[]
  find?:Discovery
  found?:Resolution
  art?: Maneuver
  lead:number
  via:number
  left?:Trace
  trails:Trace[]
  echo?:Echo
  reasons: Influence[]
  team: number
  turn: number
  route: number
  begun: number
  result: Trial
  people: number[]
  gear: string[]
  tools: Good[]
  weather: string
  base: Three
  need: Three
  bonus: Line[]
  demand: Line[]
  gross: number
  kept: number
  missed: number
  clue: string
  turnBack: string
  narrative: string
  reward: string
  receipt: number
  refining: string
  extra: number
  approach: string
  swap: string
  order: Order
}
export interface Entry {
  turn: number
  group: Filter
  tone: Feeling
  title: string
  text: string
  action?: string
}
export type Use='home'|'loot'|'sign'|'winter'|'keep'|'repair'|'upgrade'|'bed'|'bath'|'pool'|'stake'
export interface Transfer {
  turn:number
  id:number
  use:Use
  amount:number
  ref?:number
}
export interface Coin {
  turn: number
  label: string
  amount: number
  account: 'service' | 'contract' | 'grant' | 'upkeep' | 'take' | 'help' | 'kit' | 'credit'
  gross: number
}
export interface Reputation { free: number; locals: number; lord: number; guild: number }
export interface Report {
  debt:number
  wounded:number
  deaths:number
  city:{keys:number;owners:number;opened:boolean;papers:boolean}
  turn: number
  cash: number
  delta: number
  levy: number
  posted: number
  teams: number
  folk: number
  rooms: number
  fame: number
  quota: number
  stayed: number
  level: number
  top: number
  seal: string
  verdict: string
}
export interface Reply {
  id: string
  turn: number
  option: string
  line: string
}
export interface Effect {
  id: string
  until: number
  amount: number
}
export type Plot='pier'|'tower'|'street'
export interface Deed {
  plot:Plot
  ordered:number
  paid:number
  unlocked:number
  opening:number
  cost:number
  xp:number
  jobs:number
}
export interface Bid {
  id:number
  start:number
  due:number
  site:Site
  grade:number
  price:number
  source:number
  people:number[]
  proof:number
  result:''|'stay'|'terms'|'left'|'recommend'|'void'
  decided?:number
  text?:string
}
export type VowKind='guide'|'scout'|'seal'|'rope'|'deep'|'silver'|'tea'|'blade'|'garden'|'light'
export interface Vow {
  who:number
  kind:VowKind
  other:number
  origin:number
  start:number
  due:number
  result:''|'kept'|'broken'|'void'
  decided?:number
  proof?:number
  answer?:string
}
export interface State {
  emblems:Emblem[]
  homes:Home[]
  transfers:Transfer[]
  pools:PooledOrder[]
  vows:Vow[]
  names:Record<number,string>
  bid?:Bid
  deed?:Deed
  start: Start
  t: number
  cash: number
  debt: number
  overdue: number
  quota: number
  collected: number
  toll: number
  master: Master
  street: Record<Site, Work>
  folks: Person[]
  teams: Team[]
  kit: Relic[]
  serial: number
  routes: Path[]
  pairs: Record<string,number>
  trust: Reputation
  records: Entry[]
  trades: Coin[]
  reports: Report[]
  tales: Tale[]
  replies: Reply[]
  effects: Effect[]
  stamps: Record<string,number>
  policy: 'normal' | 'now' | 'audit'
  grain: number
  lost: number
  surprises: number
  wounded: number
  deaths: number
  exits: number
  weather: string
  latest: number
  end: '' | 'won' | 'lost'
  reason: string
}
