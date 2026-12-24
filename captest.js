(async () => {
const path = './nd_modules/node_modules/@alexaltea/capstone-js';
let M;
try { M = require(path).default || require(path); } catch(e){ console.log('req err', e.message); }
if (!M) { console.log('no M'); process.exit(0); }
const cs = await M();
console.log('has Capstone?', typeof cs.Capstone);
if (typeof cs.Capstone !== 'function') {
  console.log('keys with Capstone:', Object.keys(cs).filter(k=>/apstone/i.test(k)));
  process.exit(0);
}
const C = cs.Capstone;
console.log('C keys:', Object.keys(C));
const c = new C(cs.ARCH_ARM64, cs.MODE_THUMB);
console.log('instance?', c && typeof c.disasm);
// test disasm with some bytes
const bytes = Buffer.from('4109bf000000ea0000', 'hex');
const insns = c.disasm(bytes, 0x1129d5, true);
console.log('insns', JSON.stringify(insns, null, 1).slice(0, 2000));
})();
