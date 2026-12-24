const M=require('./nd_modules/node_modules/@alexaltea/capstone-js');
(async()=>{
  const cs = await M();
  console.log('keys', Object.keys(cs).filter(k=>!k.startsWith('_cs')).join(','));
})();
