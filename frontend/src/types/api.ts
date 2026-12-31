export type Row={id:string;[key:string]:unknown};
export type Kind='missing_persons'|'unidentified_remains'|'missing_person_dna'|'unidentified_person_dna'|'ground_truth_mapping';
export const kinds:Kind[]=['missing_persons','unidentified_remains','missing_person_dna','unidentified_person_dna','ground_truth_mapping'];
export const label=(s:string)=>s.replaceAll('_',' ').replace(/^./,c=>c.toUpperCase());
export type Summary=Record<Kind,{records:number;versions:string[]}>;
export type Preview={columns:string[];mapping:Record<string,string>;row_count:number;valid_count?:number;invalid_count?:number;errors?:unknown[];cleaned_preview?:Record<string,unknown>[];preview:Record<string,unknown>[]};
export const show=(v:unknown):string=>v==null?'Missing data':typeof v==='object'?JSON.stringify(v):String(v);
