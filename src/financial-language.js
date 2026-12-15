/* Conservative finite-scope semantic coverage for the curated financial corpus.
 * Known metric spans are consumed; every remaining token must belong to the
 * specific supported query form. This is NOT general natural-language understanding.
 */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.DSLFinancialLanguage=factory()})(globalThis,function(){
'use strict';
const base=new Set(('qual quais quanto quantos foi foram e o a os as um uma de da do das dos no na nos nas em para por favor informe diga mostre calcule calcular gostaria saber quero valor numero montante resultado reported reportado reportada was were what how much many is are the of for in on at please show tell give me value amount figure did have company empresa exercicio ano year fiscal brl usd dolar dolares dollar dollars reais bilhao bilhoes billion billions bn').split(' '));
// Words such as 'total', 'ajustado', 'maior', 'media', 'dobro', other companies,
// and arbitrary quantities are deliberately absent; a qualifier is not decoration.
const ratio=new Set(('percentual porcentagem percentage proportion proporcao ratio razao dividido divided sobre by as a of over').split(' '));
const yoy=new Set(('crescimento variacao mudanca evolucao growth change yoy ano anterior comparado comparada compared to relacao versus vs against entre from and para').split(' '));
const brl=/(?:\b(?:brl|reais)\b|(?:^|[^a-z])r\$)/;const usd=/(?:\b(?:usd|dolar(?:es)?|dollars?)\b|(?:^|[^a-z])us\$)/;const money=/(?:\b(?:brl|usd|dolar(?:es)?|dollars?|reais|real|bilhao|bilhoes|billion(?:s)?|bn)\b|(?:^|[^a-z])(?:us\$|r\$))/;
function requestedCurrency(t){const b=brl.test(t),u=usd.test(t);return b&&u?'CONFLICT':b?'BRL bn':u?'USD bn':null}
function valid(t,spans,{op='lookup',quarter=false}={}){
 if(typeof t!=='string'||!Array.isArray(spans)||!spans.length)return false;
 if(op!=='lookup'&&money.test(t))return false;
 let residue=t.split('');for(const h of spans){if(!Number.isInteger(h.start)||!Number.isInteger(h.end)||h.start<0||h.end>t.length||h.start>=h.end)return false;for(let j=h.start;j<h.end;j++)residue[j]=' '}
 let s=residue.join('').replace(/\b(?:petrobras|petr[34]|vale3?)\b/g,' ');
 if(quarter){s=s.replace(/\b[1-4]\s*[tq]\s*(?:20)?\d{2}\b/g,' ').replace(/\b20\d{2}\s*q[1-4]\b/g,' ').replace(/\b(?:primeiro|segundo|terceiro|quarto|[1-4](?:o|º|°)?)\s+trimestre\s+(?:de\s+)?20\d{2}\b/g,' ')}
 else s=s.replace(/\b20\d{2}\b/g,' ');
 // The percent sign is acceptable only on a dimensionless supported result.
 if(op!=='lookup')s=s.replace(/%/g,' ');
 if(op==='ratio')s=s.replace(/\//g,' ');
 if(op==='lookup')s=s.replace(/\bus\$|\br\$/g,' ');
 let tokens=s.split(/[\s?,.():;]+/).filter(Boolean);
 return tokens.every(x=>base.has(x)||(op==='ratio'&&ratio.has(x))||(op==='yoy'&&yoy.has(x)));
}
return {valid,requestedCurrency};});
