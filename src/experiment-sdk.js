/* Offline reference assignment, not a production event collection service.
 * Supply a pseudonymous random unit ID; never hash names, emails or phone numbers.
 * Keep the experiment ID and allocation unchanged for a fixed experiment version.
 */
(function(root,factory){const e=factory();if(typeof module==='object'&&module.exports)module.exports=e;else root.ExperimentSDK=e})(globalThis,function(){
  'use strict';
  async function assign({experiment,unit,allocation=.5}) {
    if(typeof experiment!=='string'||!experiment||experiment.length>128||typeof unit!=='string'||!unit||unit.length>128||!(allocation>.0&&allocation<1))throw new Error('Invalid assignment input');
    if(!globalThis.crypto?.subtle)throw new Error('Web Crypto unavailable; fail closed');
    const bytes=new TextEncoder().encode(JSON.stringify([experiment,unit]));
    const hash=await crypto.subtle.digest('SHA-256',bytes);
    const bucket=new DataView(hash).getUint32(0)/4294967296;
    return {experiment,group:bucket<allocation?'A':'B',allocation};
  }
  return {assign};
});
