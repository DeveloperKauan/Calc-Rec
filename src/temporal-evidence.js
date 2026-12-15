/* As-of gateway: date constraints are applied before any answer leaves the engine.
 * Explicit date input is the last permitted calendar day, not an intraday timestamp.
 * Unknown publication dates are not guessed. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory(require('./engine.js'),require('./quarter.js'));else root.DSLTemporal=factory(root.DSL,root.DSLQuarter)})(globalThis,function(E,Q){
'use strict';
const norm=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const temporal=q=>/\b(?:ate|antes|depois|desde|as.of|known as|before|after|until|since|prior to|available|point.in.time|publicad[oa]|divulgad[oa]|disponivel|naquela data|ontem|hoje|ultimo|ultima|atual|current|latest|historical|historicamente|em \d{1,2} de|janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|january|february|march|april|may|june|july|august|september|october|november|december)\b|\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b|\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b/.test(norm(q));
const iso=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s;
function abstain(reason,asOf=null){return {status:'abstain',reason,intent:null,evidence:[],asOf}}
function answer(question,annual,quarter,{asOf=null,intent=null}={}){if(typeof question!=='string'||question.length>500)return abstain('Pergunta inválida.');if(asOf!==null&&!iso(asOf))return abstain('Data de corte inválida.',asOf);if(temporal(question))return abstain('Expressão temporal ambígua. Especifique exercício/trimestre na pergunta e a data de corte no campo separado.',asOf);if(intent!==null&&Q.isQuarter(question))return abstain('Intenção anual não aceita para trimestre.',asOf);
 // Always resolve against the full registry first. Never remove an undated or
 // conflicting fact just to manufacture a unique match for a retrospective query.
 let r=Q.answer(question,quarter)||E.evidenceAnswer(question,annual,intent);if(r.status!=='supported')return {...r,asOf};if(asOf!==null){for(let f of r.evidence){if(!iso(f.published_at))return abstain('Data da publicação específica não verificada para todos os operandos.',asOf);let end=f.period_end||`${f.year}-12-31`;if(!iso(end)||f.published_at<end||f.published_at>asOf)return abstain('A fonte de pelo menos um operando não estava elegível na data de corte.',asOf)}}return {...r,asOf,temporal_status:asOf===null?'NO_CUTOFF':'SOURCE_DATE_ELIGIBLE',temporal_note:asOf===null?'Consulta ao corpus congelado, não uma reconstrução point-in-time.':'Elegibilidade pelo dia de publicação da fonte específica, até o fim do dia. Não garante primeira divulgação, ausência de revisões ou disponibilidade intradiária.'}}
return {answer,temporal,iso};});
