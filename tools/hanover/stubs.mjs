// A test track instead of Hanover for bench.mjs and studio.mjs: the modules physics.js asks about the ground, replaced by whatever globalThis.TRACK says. Everything else is the game's own code.
export const STUB = {
  'ground.js': `export const pavedAt=()=>8;export const height=(x,z)=>TRACK.y(x,z),klass=()=>TRACK.klass||0;`,
  'roads.js': `export const R={edges:[],nodes:[],names:[]},surface=(x,z)=>TRACK.y(x,z),pave=()=>null,controls=()=>{},roadAt=(x,z,f)=>{if(TRACK.kind===2)return null;const e={g:TRACK.kind===1,c:2,u:1,w:12,v:80};return !f||f(e)?{e,k:0,d:0,t:0,x,z}:null};`,
  'farmlanes.js': `export const laneAt=()=>null;`, 'slabs.js': `export const slabY = ()=>undefined,slab=()=>{}; export const moundAt = () => undefined;`, 'city.js': `export const buildingsNear=()=>[],K={},C={list:[]},roofAt=()=>-1e9,roofY=()=>-1e9;`, 'knock.js': `export const flimsy=()=>false,isDown=()=>false,knock=()=>{};`,
  'power.js': `export const struck=()=>null,haze=()=>{},lit=()=>{},inst=()=>{},ribbons=()=>{},solids=()=>{},PW={};`, 'masts.js': `export const mastHit=()=>null;`, 'trees.js': `export const trunks=()=>{},T={};`, 'airport.js': `export const airSurface=()=>undefined,AIR={strips:[]};`, 'water.js': `export const BOAT = { c: null }; export const waterY=()=>-1e9;`,
};
